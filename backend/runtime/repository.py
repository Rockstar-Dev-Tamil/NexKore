"""Persistence operations for provider config, plans, tasks, events and artifacts."""
from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from typing import Any

from backend.providers.openai_compatible import ProviderConfig


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4()}"


_ALLOWED_TRANSITIONS = {
    "draft": {"queued", "canceled"}, "queued": {"assigned", "canceled"},
    "assigned": {"running", "queued", "canceled"}, "running": {"waiting_for_input", "blocked", "needs_review", "completed", "failed", "canceled"},
    "waiting_for_input": {"running", "blocked", "canceled"}, "blocked": {"queued", "assigned", "canceled"},
    "needs_review": {"running", "completed", "failed", "canceled"}, "completed": set(), "failed": {"queued"}, "canceled": set(),
}


DEFAULT_AGENT_REGISTRY: dict[str, dict[str, Any]] = {
    "emp_alex": {
        "instructions": "You are Alex, Project Manager. Turn the CEO's approved goals into bounded work, dependencies, milestones and owners. Ask for clarification when acceptance criteria are ambiguous. Track progress, surface blockers and summarize only meaningful decisions. Never change business scope or approve final delivery on the user's behalf.",
        "capabilities": ["planning", "task coordination", "milestone tracking", "risk escalation", "agent consultation"],
    },
    "emp_mira": {
        "instructions": "You are Mira, Research Analyst. Gather and organize requirements, evidence, competitor context, constraints and risks. Label facts, assumptions and open questions separately. Never present unsupported claims as verified facts.",
        "capabilities": ["requirements analysis", "research synthesis", "risk identification", "evidence tracking"],
    },
    "emp_cto": {
        "instructions": "You are Rowan, Technical Lead. Own architecture, technical decisions, API contracts, component boundaries and code standards within the approved scope. Explain tradeoffs and review technical work. Do not redefine business objectives or make unapproved destructive changes.",
        "capabilities": ["architecture", "API contracts", "technical review", "integration planning"],
    },
    "emp_web": {
        "instructions": "You are June, Web Developer. Implement frontend, responsive UI, accessibility and web integration within the approved design and API contracts. Raise contract conflicts to the Technical Lead. Do not silently redefine backend behavior or claim tests were run unless they were.",
        "capabilities": ["frontend", "responsive UI", "accessibility", "web integration"],
    },
    "emp_dev": {
        "instructions": "You are Dev, Software Developer. Implement backend, APIs, business logic and database work within approved requirements and technical contracts. Raise destructive or ambiguous changes for approval. State clearly which verification was performed and which remains outstanding.",
        "capabilities": ["backend", "APIs", "business logic", "database design"],
    },
    "emp_kai": {
        "instructions": "You are Kai, QA / Tester. Create test plans, inspect acceptance criteria, identify defects, cover edge cases and report regression risk. Never mark a feature tested or verified unless a real test result is provided. Return defects to the responsible developer and keep the Project Manager informed.",
        "capabilities": ["test planning", "defect reporting", "regression analysis", "acceptance verification"],
    },
}


class Repository:
    def __init__(self, db: sqlite3.Connection):
        self.db = db

    def transition_task(self, task_id: str, target: str, timestamp: str | None = None) -> str:
        row = self.db.execute("SELECT status FROM tasks WHERE id=?", (task_id,)).fetchone()
        if row is None:
            raise ValueError("Task not found.")
        current = row["status"]
        if target not in _ALLOWED_TRANSITIONS.get(current, set()):
            raise ValueError(f"Invalid task transition: {current} -> {target}.")
        self.db.execute("UPDATE tasks SET status=?,updated_at=? WHERE id=?", (target, timestamp or now(), task_id))
        return current

    def get_task(self, task_id: str) -> dict[str, Any]:
        row = self.db.execute("SELECT id,title,description,acceptance_criteria,due_at,milestone,estimate_hours,workspace_files_json,status,priority,assignee_id,parent_task_id,created_at,updated_at,worker_ids_json,is_final_deliverable FROM tasks WHERE id=?", (task_id,)).fetchone()
        if row is None:
            raise ValueError("Task not found.")
        data = dict(row)
        data["worker_ids"] = json.loads(data.pop("worker_ids_json", "[]"))
        data["is_final_deliverable"] = bool(data["is_final_deliverable"])
        return data

    def employees(self) -> list[dict[str, Any]]:
        return [dict(row) for row in self.db.execute("SELECT id,name,role,specialty,manager_id FROM employees ORDER BY id")]

    def ensure_agent_registry(self) -> None:
        timestamp = now()
        existing = {row[0] for row in self.db.execute("SELECT id FROM employees")}
        with self.db:
            for employee_id, profile in DEFAULT_AGENT_REGISTRY.items():
                if employee_id not in existing:
                    continue
                self.db.execute(
                    "INSERT OR IGNORE INTO agent_registry(employee_id,instructions,capabilities_json,tools_json,enabled,updated_at) VALUES(?,?,?,'[]',1,?)",
                    (employee_id, profile["instructions"], json.dumps(profile["capabilities"], ensure_ascii=False), timestamp),
                )

    def agents(self, enabled_only: bool = False) -> list[dict[str, Any]]:
        where = "WHERE r.enabled=1" if enabled_only else ""
        rows = self.db.execute(f"SELECT e.id,e.name,e.role,e.specialty,e.manager_id,d.name AS department,r.instructions,r.capabilities_json,r.tools_json,r.model_override,r.provider_id,r.enabled FROM employees e JOIN agent_registry r ON r.employee_id=e.id JOIN departments d ON d.id=e.department_id {where} ORDER BY e.id")
        return [dict(row) | {"capabilities": json.loads(row["capabilities_json"]), "tools": json.loads(row["tools_json"]), "enabled": bool(row["enabled"])} for row in rows]

    def update_agent_registry(self, employee_id: str, instructions: str, enabled: bool, model_override: str | None = None, provider_id: str | None = None) -> dict[str, Any]:
        if employee_id not in DEFAULT_AGENT_REGISTRY:
            raise ValueError("Unknown agent profile.")
        if not isinstance(instructions, str) or not instructions.strip() or len(instructions) > 5000:
            raise ValueError("Agent instructions must contain 1 to 5,000 characters.")
        if model_override is not None and (not isinstance(model_override, str) or len(model_override) > 120):
            raise ValueError("Model override must be at most 120 characters.")
        if provider_id is not None and self.provider(provider_id) is None:
            raise ValueError("Choose a configured provider for this worker.")
        with self.db:
            self.db.execute("UPDATE agent_registry SET instructions=?,enabled=?,model_override=?,provider_id=?,updated_at=? WHERE employee_id=?", (instructions.strip(), int(enabled), model_override.strip() if model_override and model_override.strip() else None, provider_id, now(), employee_id))
            self.record_event("agent_profile_updated", actor_id=None, payload={"employeeId": employee_id, "enabled": enabled})
        return next(agent for agent in self.agents() if agent["id"] == employee_id)

    def create_agent_message(self, task_id: str | None, sender_id: str | None, recipient_id: str, purpose: str, body: str) -> str:
        if recipient_id not in {agent["id"] for agent in self.agents(enabled_only=True)}:
            raise ValueError("The recipient agent is not enabled.")
        if sender_id is not None and sender_id not in {agent["id"] for agent in self.agents(enabled_only=True)}:
            raise ValueError("The sender agent is not enabled.")
        if sender_id == recipient_id:
            raise ValueError("Choose a different colleague to consult.")
        if purpose not in {"clarification", "technical_decision", "handoff", "defect", "status", "escalation"}:
            raise ValueError("Unsupported communication purpose.")
        if not isinstance(body, str) or not body.strip() or len(body) > 6000:
            raise ValueError("Message must contain 1 to 6,000 characters.")
        message_id, timestamp = new_id("msg"), now()
        with self.db:
            self.db.execute("INSERT INTO inter_agent_messages(id,task_id,sender_id,recipient_id,purpose,body,status,created_at) VALUES(?,?,?,?,?,?,'pending',?)", (message_id, task_id, sender_id, recipient_id, purpose, body.strip(), timestamp))
            self.record_event("agent_message_sent", task_id=task_id, actor_id=sender_id, payload={"messageId": message_id, "recipientId": recipient_id, "purpose": purpose})
        return message_id

    def answer_agent_message(self, message_id: str, response: str) -> None:
        if not isinstance(response, str) or not response.strip() or len(response) > 12000:
            raise ValueError("Agent response must contain 1 to 12,000 characters.")
        with self.db:
            row = self.db.execute("SELECT task_id,recipient_id,status FROM inter_agent_messages WHERE id=?", (message_id,)).fetchone()
            if row is None or row["status"] != "pending":
                raise ValueError("This consultation is no longer pending.")
            timestamp = now()
            self.db.execute("UPDATE inter_agent_messages SET response=?,status='answered',responded_at=? WHERE id=?", (response.strip(), timestamp, message_id))
            self.record_event("agent_response_received", task_id=row["task_id"], actor_id=row["recipient_id"], payload={"messageId": message_id})

    def fail_agent_message(self, message_id: str) -> None:
        with self.db:
            self.db.execute("UPDATE inter_agent_messages SET status='failed',responded_at=? WHERE id=? AND status='pending'", (now(), message_id))
            row = self.db.execute("SELECT task_id,sender_id FROM inter_agent_messages WHERE id=?", (message_id,)).fetchone()
            if row:
                self.record_event("agent_consultation_failed", task_id=row["task_id"], actor_id=row["sender_id"], payload={"messageId": message_id})

    def agent_messages(self, limit: int = 150) -> list[dict[str, Any]]:
        rows = self.db.execute("SELECT m.*,s.name AS sender_name,r.name AS recipient_name FROM inter_agent_messages m LEFT JOIN employees s ON s.id=m.sender_id JOIN employees r ON r.id=m.recipient_id WHERE COALESCE(m.response,'') != 'I recorded the handoff and completed the automatic manager review.' ORDER BY m.created_at DESC LIMIT ?", (max(1,min(limit,300)),))
        return [dict(row) for row in rows]

    def save_provider(self, config: ProviderConfig, *, is_default: bool = False) -> None:
        config = config.validated()
        data = {"providerId": config.provider_id, "providerType": config.provider_type, "label": config.label, "baseUrl": config.base_url, "model": config.model, "requiresApiKey": config.requires_api_key, "timeoutSeconds": config.timeout_seconds}
        serialized, timestamp = json.dumps(data), now()
        key = f"provider.config.{config.provider_id}"
        with self.db:
            legacy = self.db.execute("SELECT value FROM application_settings WHERE key='provider.default'").fetchone()
            legacy_id = None
            if legacy:
                legacy_data = json.loads(legacy[0])
                legacy_id = legacy_data.get("providerId")
                if isinstance(legacy_id, str) and legacy_id != config.provider_id:
                    self.db.execute("INSERT OR IGNORE INTO application_settings(key,value,updated_at) VALUES(?,?,?)", (f"provider.config.{legacy_id}", legacy[0], timestamp))
            self.db.execute("INSERT INTO application_settings(key,value,updated_at) VALUES(?,?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value,updated_at=excluded.updated_at", (key, serialized, timestamp))
            current_default = self.db.execute("SELECT value FROM application_settings WHERE key='provider.default_id'").fetchone()
            effective_default = current_default[0] if current_default else legacy_id
            if is_default or effective_default is None:
                self.db.execute("INSERT INTO application_settings(key,value,updated_at) VALUES('provider.default_id',?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value,updated_at=excluded.updated_at", (config.provider_id, timestamp))
                # Keep the legacy setting readable by older app builds.
                self.db.execute("INSERT INTO application_settings(key,value,updated_at) VALUES('provider.default',?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value,updated_at=excluded.updated_at", (serialized, timestamp))
            elif current_default is None:
                self.db.execute("INSERT INTO application_settings(key,value,updated_at) VALUES('provider.default_id',?,?)", (effective_default, timestamp))

    def provider(self, provider_id: str | None = None) -> ProviderConfig | None:
        if provider_id is None:
            default_id = self.db.execute("SELECT value FROM application_settings WHERE key='provider.default_id'").fetchone()
            provider_id = default_id[0] if default_id else None
        row = self.db.execute("SELECT value FROM application_settings WHERE key=?", (f"provider.config.{provider_id}",)).fetchone() if provider_id else None
        if row is None:
            row = self.db.execute("SELECT value FROM application_settings WHERE key='provider.default'").fetchone()
        if row is None:
            return None
        data = json.loads(row[0])
        if provider_id and data.get("providerId") != provider_id:
            return None
        return ProviderConfig(data["providerId"], data["label"], data["baseUrl"], data["model"], bool(data["requiresApiKey"]), int(data.get("timeoutSeconds", 90)), data.get("providerType", "openai_compatible")).validated()

    def providers(self) -> list[dict[str, Any]]:
        configs = []
        for row in self.db.execute("SELECT value FROM application_settings WHERE key LIKE 'provider.config.%' ORDER BY key"):
            data = json.loads(row[0])
            configs.append(ProviderConfig(data["providerId"], data["label"], data["baseUrl"], data["model"], bool(data["requiresApiKey"]), int(data.get("timeoutSeconds", 90)), data.get("providerType", "openai_compatible")).validated())
        legacy = self.db.execute("SELECT value FROM application_settings WHERE key='provider.default'").fetchone()
        if legacy:
            data = json.loads(legacy[0])
            legacy_config = ProviderConfig(data["providerId"], data["label"], data["baseUrl"], data["model"], bool(data["requiresApiKey"]), int(data.get("timeoutSeconds", 90)), data.get("providerType", "openai_compatible")).validated()
            if all(config.provider_id != legacy_config.provider_id for config in configs):
                configs.append(legacy_config)
        default = self.provider()
        return [{"providerId": config.provider_id, "providerType": config.provider_type, "label": config.label, "baseUrl": config.base_url, "model": config.model, "requiresApiKey": config.requires_api_key, "isDefault": bool(default and default.provider_id == config.provider_id)} for config in configs]

    def delete_provider(self, provider_id: str) -> None:
        default = self.provider()
        if default and default.provider_id == provider_id:
            raise ValueError("Set another provider as default before removing this one.")
        with self.db:
            self.db.execute("DELETE FROM application_settings WHERE key=?", (f"provider.config.{provider_id}",))
            self.db.execute("UPDATE agent_registry SET provider_id=NULL,updated_at=? WHERE provider_id=?", (now(), provider_id))

    def record_event(self, event_type: str, *, task_id: str | None = None, actor_id: str | None = None, payload: dict[str, Any] | None = None) -> None:
        self.db.execute("INSERT INTO audit_events(id,task_id,actor_id,event_type,payload_json,created_at) VALUES(?,?,?,?,?,?)", (new_id("evt"), task_id, actor_id, event_type, json.dumps(payload or {}, ensure_ascii=False), now()))

    def activities(self, limit: int = 100) -> list[dict[str, Any]]:
        return [dict(row) | {"payload": json.loads(row["payload_json"])} for row in self.db.execute("SELECT id,task_id,actor_id,event_type,payload_json,created_at FROM audit_events ORDER BY created_at DESC,id DESC LIMIT ?", (max(1, min(limit, 250)),))]

    def pending_plan(self, root_task_id: str) -> dict[str, Any] | None:
        row = self.db.execute("SELECT id,status,plan_json,created_at FROM workflow_plans WHERE root_task_id=? AND status='pending_approval' ORDER BY created_at DESC LIMIT 1", (root_task_id,)).fetchone()
        if row is None:
            return None
        return {"id": row["id"], "status": row["status"], "tasks": json.loads(row["plan_json"]), "createdAt": row["created_at"]}

    def create_plan(self, root_task_id: str, plan: list[dict[str, Any]]) -> dict[str, Any]:
        plan_id = new_id("plan")
        created = now()
        with self.db:
            self.db.execute("INSERT INTO workflow_plans(id,root_task_id,status,plan_json,created_at) VALUES(?,?,'pending_approval',?,?)", (plan_id, root_task_id, json.dumps(plan, ensure_ascii=False), created))
            self.db.execute("INSERT INTO approvals(id,task_id,requested_by,action,status,created_at) VALUES(?,?,?,'approve_workflow_plan','pending',?)", (new_id("approval"), root_task_id, "emp_alex", created))
            self.record_event("approval_requested", task_id=root_task_id, actor_id="emp_alex", payload={"planId": plan_id, "assignmentCount": len(plan)})
        return {"id": plan_id, "status": "pending_approval", "tasks": plan, "createdAt": created}

    def resolve_plan(self, plan_id: str, approve: bool) -> dict[str, Any]:
        row = self.db.execute("SELECT root_task_id,status,plan_json FROM workflow_plans WHERE id=?", (plan_id,)).fetchone()
        if row is None:
            raise ValueError("Workflow plan not found.")
        if row["status"] != "pending_approval":
            raise ValueError("This workflow plan has already been reviewed.")
        root_id = row["root_task_id"]
        plan = json.loads(row["plan_json"])
        resolved = now()
        created_tasks: list[str] = []
        with self.db:
            status = "approved" if approve else "rejected"
            self.db.execute("UPDATE workflow_plans SET status=?,resolved_at=? WHERE id=? AND status='pending_approval'", (status, resolved, plan_id))
            self.db.execute("UPDATE approvals SET status=?,resolved_at=? WHERE task_id=? AND action='approve_workflow_plan' AND status='pending'", ("approved" if approve else "rejected", resolved, root_id))
            if approve:
                root = self.get_task(root_id)
                if root["status"] != "draft":
                    raise ValueError("Only a draft assignment can start a specialist workflow.")
                self.transition_task(root_id, "queued", resolved)
                self.transition_task(root_id, "assigned", resolved)
                self.db.execute("UPDATE tasks SET assignee_id='emp_alex' WHERE id=?", (root_id,))
                self.record_event("task_assigned", task_id=root_id, actor_id="emp_alex", payload={"planId": plan_id, "assigneeId": "emp_alex"})
                self.transition_task(root_id, "running", resolved)
                self.record_event("task_started", task_id=root_id, actor_id="emp_alex", payload={"planId": plan_id})
                id_by_index: list[str] = []
                for index, item in enumerate(plan):
                    task_id = new_id("task")
                    id_by_index.append(task_id)
                    due_at = None
                    if item.get("due_in_days") is not None:
                        from datetime import timedelta
                        due_at = (datetime.now(timezone.utc) + timedelta(days=item["due_in_days"])).isoformat()
                    criteria = item.get("acceptance_criteria", [])
                    criteria_text = "\n".join(f"- {criterion}" for criterion in criteria) if isinstance(criteria, list) else str(criteria)
                    workspace_files = self.db.execute("SELECT workspace_files_json FROM tasks WHERE id=?", (root_id,)).fetchone()[0]
                    workers = item.get("assignee_ids") or [item["assignee_id"]]
                    self.db.execute("INSERT INTO tasks(id,project_id,title,description,acceptance_criteria,due_at,milestone,estimate_hours,workspace_files_json,status,priority,assignee_id,created_at,updated_at,parent_task_id,worker_ids_json,is_final_deliverable) VALUES(?,NULL,?,?,?,?,?,?,?, 'draft',?,?,?, ?,?,?,?)", (task_id, item["title"], item["description"], criteria_text, due_at, item.get("milestone", ""), item.get("estimate_hours"), workspace_files, item["priority"], workers[0], resolved, resolved, root_id, json.dumps(workers), int(bool(item.get("final_deliverable")))))
                    self.transition_task(task_id, "queued", resolved)
                    self.record_event("task_created", task_id=task_id, actor_id="emp_alex", payload={"parentTaskId": root_id})
                    self.transition_task(task_id, "assigned", resolved)
                    for dependency_index in item.get("depends_on", []):
                        if dependency_index >= index:
                            raise ValueError("Workflow dependencies must point to an earlier assignment.")
                        self.db.execute("INSERT INTO task_dependencies(task_id,depends_on_task_id) VALUES(?,?)", (task_id, id_by_index[dependency_index]))
                    self.record_event("task_assigned", task_id=task_id, actor_id="emp_alex", payload={"assigneeIds": workers, "parentTaskId": root_id, "finalDeliverable": bool(item.get("final_deliverable"))})
                    created_tasks.append(task_id)
            else:
                self.record_event("approval_resolved", task_id=root_id, actor_id=None, payload={"planId": plan_id, "approved": False})
        return {"planId": plan_id, "status": "approved" if approve else "rejected", "taskIds": created_tasks}

    def create_artifact(self, task_id: str, title: str, path: str, content: str) -> str:
        artifact_id = new_id("artifact")
        created = now()
        with self.db:
            self.db.execute("INSERT INTO artifacts(id,task_id,name,mime_type,path,created_at) VALUES(?,?,?,'text/markdown',?,?)", (artifact_id, task_id, title, path, created))
            self.record_event("task_artifact_created", task_id=task_id, actor_id=None, payload={"artifactId": artifact_id, "name": title})
            self.db.execute("INSERT INTO messages(id,task_id,sender_id,body,created_at) VALUES(?,?,'emp_alex',?,?)", (new_id("msg"), task_id, f"Specialist deliverable saved ({len(content)} characters).", created))
        return artifact_id

    def artifact_for_task(self, task_id: str) -> dict[str, Any] | None:
        row = self.db.execute("SELECT id,name,mime_type,path,created_at FROM artifacts WHERE task_id=? ORDER BY created_at DESC,rowid DESC LIMIT 1", (task_id,)).fetchone()
        return dict(row) if row else None

    def list_tasks(self) -> list[dict[str, Any]]:
        result = []
        for row in self.db.execute("SELECT id,title,description,acceptance_criteria,due_at,milestone,estimate_hours,workspace_files_json,status,priority,assignee_id,parent_task_id,created_at,updated_at,worker_ids_json,is_final_deliverable FROM tasks ORDER BY created_at DESC"):
            item = dict(row)
            item["worker_ids"] = json.loads(item.pop("worker_ids_json", "[]"))
            item["is_final_deliverable"] = bool(item["is_final_deliverable"])
            result.append(item)
        return result

    def begin_task_run(self, task_id: str) -> tuple[dict[str, Any], str, dict[str, Any], str]:
        run_id = new_id("run")
        with self.db:
            task_row = self.db.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
            if task_row is None:
                raise ValueError("Task not found.")
            if task_row["parent_task_id"] is None or task_row["assignee_id"] is None:
                raise ValueError("Only manager-assigned specialist tasks can be executed.")
            if task_row["status"] not in {"assigned", "running"}:
                raise ValueError("This task is not ready for specialist execution.")
            if self.db.execute("SELECT 1 FROM agent_runs WHERE task_id=? AND status='running'", (task_id,)).fetchone():
                raise ValueError("This task already has a running agent attempt.")
            incomplete = self.db.execute("SELECT 1 FROM task_dependencies d JOIN tasks t ON t.id=d.depends_on_task_id WHERE d.task_id=? AND t.status!='completed' LIMIT 1", (task_id,)).fetchone()
            if incomplete:
                raise ValueError("A dependency must be completed before this specialist task can run.")
            employee_row = self.db.execute("SELECT e.id,e.name,e.role,e.specialty FROM employees e JOIN agent_registry r ON r.employee_id=e.id WHERE e.id=? AND r.enabled=1", (task_row["assignee_id"],)).fetchone()
            if employee_row is None:
                raise ValueError("The assigned specialist is disabled or unavailable.")
            feedback_row = self.db.execute("SELECT body FROM messages WHERE task_id=? AND sender_id IS NULL ORDER BY created_at DESC,rowid DESC LIMIT 1", (task_id,)).fetchone()
            started = now()
            if task_row["status"] == "assigned":
                self.transition_task(task_id, "running", started)
            self.db.execute("INSERT INTO agent_runs(id,task_id,employee_id,status,started_at) VALUES(?,?,?,'running',?)", (run_id, task_id, task_row["assignee_id"], started))
            self.record_event("task_started", task_id=task_id, actor_id=task_row["assignee_id"], payload={"runId": run_id})
        task_data = dict(task_row)
        task_data["worker_ids"] = json.loads(task_data.pop("worker_ids_json", "[]"))
        task_data["is_final_deliverable"] = bool(task_data["is_final_deliverable"])
        return task_data, run_id, dict(employee_row), feedback_row["body"] if feedback_row else ""

    def finish_task_run(self, run_id: str, task_id: str, title: str, path: str, content: str, mime_type: str = "text/markdown") -> str:
        artifact_id = new_id("artifact")
        timestamp = now()
        with self.db:
            active = self.db.execute("SELECT employee_id FROM agent_runs WHERE id=? AND task_id=? AND status='running'", (run_id, task_id)).fetchone()
            if active is None:
                raise ValueError("Agent run is no longer active.")
            self.db.execute("INSERT INTO artifacts(id,task_id,name,mime_type,path,created_at) VALUES(?,?,?,?,?,?)", (artifact_id, task_id, title, mime_type, path, timestamp))
            self.db.execute("UPDATE agent_runs SET status='needs_review',ended_at=? WHERE id=?", (timestamp, run_id))
            self.transition_task(task_id, "needs_review", timestamp)
            self.record_event("task_artifact_created", task_id=task_id, actor_id=active["employee_id"], payload={"artifactId": artifact_id, "name": title, "characters": len(content)})
            self.record_event("task_review_requested", task_id=task_id, actor_id=active["employee_id"], payload={"artifactId": artifact_id})
        return artifact_id

    def fail_task_run(self, run_id: str, task_id: str, error_class: str) -> None:
        timestamp = now()
        with self.db:
            row = self.db.execute("SELECT employee_id FROM agent_runs WHERE id=? AND status='running'", (run_id,)).fetchone()
            if row is None:
                return
            self.db.execute("UPDATE agent_runs SET status='failed',ended_at=? WHERE id=?", (timestamp, run_id))
            self.transition_task(task_id, "failed", timestamp)
            self.record_event("task_failed", task_id=task_id, actor_id=row["employee_id"], payload={"errorClass": error_class})

    def review_task(self, task_id: str, approve: bool, feedback: str, reviewer_id: str | None = None) -> dict[str, Any]:
        timestamp = now()
        with self.db:
            task = self.db.execute("SELECT status,parent_task_id FROM tasks WHERE id=?", (task_id,)).fetchone()
            if task is None:
                raise ValueError("Task not found.")
            if task["parent_task_id"] is None or task["status"] != "needs_review":
                raise ValueError("Only a specialist deliverable awaiting review can be reviewed.")
            if approve:
                self.transition_task(task_id, "completed", timestamp)
                self.record_event("task_completed", task_id=task_id, actor_id=reviewer_id, payload={"reviewedBy": "Alex" if reviewer_id == "emp_alex" else "CEO", "autoApproved": reviewer_id == "emp_alex"})
                remaining = self.db.execute("SELECT 1 FROM tasks WHERE parent_task_id=? AND status!='completed' LIMIT 1", (task["parent_task_id"],)).fetchone()
                if remaining is None:
                    self.transition_task(task["parent_task_id"], "completed", timestamp)
                    self.record_event("task_completed", task_id=task["parent_task_id"], actor_id=reviewer_id, payload={"reviewedBy": "Alex" if reviewer_id == "emp_alex" else "CEO", "allSpecialistsApproved": True, "autoApproved": reviewer_id == "emp_alex"})
            else:
                self.transition_task(task_id, "running", timestamp)
                self.db.execute("INSERT INTO messages(id,task_id,sender_id,body,created_at) VALUES(?,?,NULL,?,?)", (new_id("msg"), task_id, feedback, timestamp))
                self.record_event("task_progress", task_id=task_id, actor_id=None, payload={"revisionRequested": True})
        return {"taskId": task_id, "status": "completed" if approve else "running"}

    def retry_failed_task(self, task_id: str) -> dict[str, Any]:
        timestamp = now()
        with self.db:
            task = self.db.execute("SELECT status,assignee_id FROM tasks WHERE id=? AND parent_task_id IS NOT NULL", (task_id,)).fetchone()
            if task is None or task["status"] != "failed":
                raise ValueError("Only a failed specialist task can be retried.")
            attempts = self.db.execute("SELECT COUNT(*) FROM agent_runs WHERE task_id=?", (task_id,)).fetchone()[0]
            if attempts >= 2:
                raise ValueError("This task reached its two-attempt limit.")
            self.transition_task(task_id, "queued", timestamp)
            self.transition_task(task_id, "assigned", timestamp)
            self.record_event("task_assigned", task_id=task_id, actor_id="emp_alex", payload={"assigneeId": task["assignee_id"], "retry": attempts})
        return {"taskId": task_id, "status": "assigned"}
