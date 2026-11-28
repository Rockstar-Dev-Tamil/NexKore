"""Tests for the plan approval → specialist deliverable → human review path."""
import json
import tempfile
import unittest
from pathlib import Path

from backend.orchestrator.manager import ManagerWorkflow, WorkflowError
from backend.providers.openai_compatible import ProviderConfig
from backend.runtime.database import connect
from backend.runtime.repository import Repository


class MemorySecrets:
    def __init__(self): self.values = {}
    def get(self, key): return self.values.get(key)
    def set(self, key, value): self.values[key] = value
    def delete(self, key): self.values.pop(key, None)


class FakeProvider:
    def __init__(self):
        self.calls = []
        self.responses = [json.dumps({"tasks": [
            {"title": "Review requirements", "description": "Identify requirements and list acceptance criteria.", "acceptance_criteria": ["List constraints"], "assignee_id": "emp_mira", "final_deliverable": False, "priority": "medium", "milestone": "Discovery", "estimate_hours": 1, "due_in_days": 2, "depends_on": []},
            {"title": "Technical design", "description": "Create a technical plan from the requirements.", "acceptance_criteria": ["Define API contract"], "assignee_id": "emp_cto", "final_deliverable": False, "priority": "high", "milestone": "Design", "estimate_hours": 2, "due_in_days": 3, "depends_on": [0]},
            {"title": "Implement backend", "description": "Implement the bounded backend change.", "acceptance_criteria": ["Implement business logic"], "assignee_id": "emp_dev", "final_deliverable": True, "priority": "high", "milestone": "Implementation", "estimate_hours": 4, "due_in_days": 5, "depends_on": [1]},
            {"title": "Verify acceptance", "description": "Prepare verification results and identify defects.", "acceptance_criteria": ["Cover acceptance criteria"], "assignee_id": "emp_kai", "final_deliverable": False, "priority": "high", "milestone": "QA", "estimate_hours": 2, "due_in_days": 6, "depends_on": [2]},
        ]}), "## Requirement findings\n\nTwo constraints need review.", "## Revised findings\n\nThe acceptance criteria are explicit.", "## Technical plan\n\nImplement a small validated workflow.", "## Backend implementation\n\nProposed implementation details.", "## QA report\n\nTests planned; none executed."]
    def generate(self, messages, *, json_mode=False, max_tokens=2048):
        self.calls.append((messages, json_mode, max_tokens))
        return self.responses.pop(0)


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.db = connect(self.root / "nexkore.sqlite3")
        self.db.execute("INSERT INTO organizations VALUES('org_nexkore','NexKore','now')")
        self.db.execute("INSERT INTO departments VALUES('dept_ops','org_nexkore','Operations','now')")
        employees = [
            ("emp_alex", None, "Alex", "Project Manager", "Planning & coordination", "#a78bfa"),
            ("emp_dev", "emp_alex", "Dev", "Software Developer", "Software development", "#62d8e8"),
            ("emp_mira", "emp_alex", "Mira", "Research Analyst", "Research & synthesis", "#f1b96c"),
            ("emp_kai", "emp_alex", "Kai", "QA / Tester", "Quality assurance", "#ef8aa8"),
            ("emp_cto", "emp_alex", "Rowan", "Technical Lead", "Architecture", "#89a7ff"),
        ]
        for employee_id, manager_id, name, role, specialty, color in employees:
            self.db.execute("INSERT INTO employees(id,organization_id,department_id,manager_id,name,role,specialty,color,created_at) VALUES(?, 'org_nexkore','dept_ops',?,?,?,?,?, 'now')", (employee_id, manager_id, name, role, specialty, color))
        self.db.execute("INSERT INTO tasks(id,title,description,status,priority,created_at,updated_at) VALUES('root','Analyze onboarding','Review current onboarding flow','draft','high','now','now')")
        self.db.commit()
        self.repo = Repository(self.db)
        self.fake = FakeProvider()
        self.output = self.root / "deliverables"
        self.workflow = ManagerWorkflow(self.repo, lambda: self.fake, self.output)

    def tearDown(self):
        self.db.close()
        self.temp.cleanup()

    def test_plan_is_persisted_and_requires_approval_before_assignment(self):
        plan = self.workflow.create_plan("root")
        self.assertEqual(plan["status"], "pending_approval")
        self.assertEqual(self.repo.get_task("root")["status"], "draft")
        self.assertEqual(len(self.repo.list_tasks()), 1)
        self.assertEqual(self.repo.activities()[0]["event_type"], "approval_requested")
        result = self.workflow.approve_plan(plan["id"], True)
        self.assertEqual(result["status"], "approved")
        self.assertEqual(self.repo.get_task("root")["status"], "running")
        children = [task for task in self.repo.list_tasks() if task["parent_task_id"] == "root"]
        self.assertEqual(len(children), 4)
        self.assertTrue(all(task["status"] == "assigned" for task in children))
        self.assertEqual(children[0]["assignee_id"], "emp_dev" if children[0]["title"] == "Draft implementation plan" else "emp_mira")

    def test_dependencies_artifact_revision_review_and_root_completion(self):
        plan = self.workflow.create_plan("root")
        self.workflow.approve_plan(plan["id"], True)
        children = {task["title"]: task for task in self.repo.list_tasks() if task["parent_task_id"] == "root"}
        first, design, implementation, qa = (children[name] for name in ("Review requirements", "Technical design", "Implement backend", "Verify acceptance"))
        with self.assertRaisesRegex(ValueError, "dependency"):
            self.workflow.execute_task(design["id"])
        first_result = self.workflow.execute_task(first["id"])
        self.assertEqual(first_result["status"], "needs_review")
        self.assertTrue(Path(first_result["artifactPath"]).is_file())
        with self.assertRaises(WorkflowError):
            self.workflow.read_artifact("root")
        artifact = self.workflow.read_artifact(first["id"])
        self.assertIn("Requirement findings", artifact["content"])
        self.workflow.review_task(first["id"], False, "Make the acceptance criteria explicit.")
        revised = self.workflow.execute_task(first["id"])
        self.assertEqual(revised["status"], "needs_review")
        self.assertIn("acceptance criteria are explicit", self.workflow.read_artifact(first["id"])["content"])
        self.workflow.review_task(first["id"], True)
        self.assertEqual(self.repo.get_task("root")["status"], "running")
        self.workflow.execute_task(design["id"])
        self.workflow.review_task(design["id"], True)
        self.workflow.execute_task(implementation["id"])
        self.workflow.review_task(implementation["id"], True)
        self.workflow.execute_task(qa["id"])
        self.workflow.review_task(qa["id"], True)
        self.assertEqual(self.repo.get_task("root")["status"], "completed")
        events = [event["event_type"] for event in self.repo.activities()]
        self.assertIn("task_review_requested", events)
        self.assertIn("task_completed", events)

    def test_model_cannot_assign_manager_or_unregistered_specialists(self):
        invalid = json.dumps({"tasks": [{"title":"Take over", "description":"Do it.", "acceptance_criteria":["Complete the task"], "assignee_id":"emp_alex", "final_deliverable":True, "priority":"high", "depends_on":[]}]})
        with self.assertRaisesRegex(WorkflowError, "unavailable or disabled agent"):
            ManagerWorkflow._validate_plan(invalid, {"emp_mira"})
        self.assertEqual(len(self.repo.list_tasks()), 1)
        self.assertEqual(self.repo.get_task("root")["status"], "draft")

    def test_out_of_range_dependency_is_removed_from_proposal(self):
        raw = json.dumps({"tasks": [
            {"title": "First", "description": "First bounded task.", "acceptance_criteria": ["Done"], "assignee_id": "emp_mira", "final_deliverable": False, "priority": "medium", "depends_on": []},
            {"title": "Second", "description": "Second bounded task.", "acceptance_criteria": ["Done"], "assignee_id": "emp_mira", "final_deliverable": True, "priority": "medium", "depends_on": [3]},
        ]})
        validated = ManagerWorkflow._validate_plan(raw, {"emp_mira"})
        self.assertEqual(validated[1]["depends_on"], [])

    def test_implementation_may_depend_transitively_on_technical_lead_contract(self):
        plan = {"tasks": [
            {"title": "Define contract", "description": "Set the component contract.", "acceptance_criteria": ["Contract is documented"], "assignee_id": "emp_cto", "final_deliverable": False, "priority": "high", "depends_on": []},
            {"title": "Prepare content", "description": "Prepare page requirements.", "acceptance_criteria": ["Content outline exists"], "assignee_id": "emp_mira", "final_deliverable": False, "priority": "medium", "depends_on": [0]},
            {"title": "Build page", "description": "Implement the page.", "acceptance_criteria": ["Responsive page is implemented"], "assignee_id": "emp_web", "final_deliverable": True, "priority": "high", "depends_on": [1]},
            {"title": "Verify page", "description": "Check acceptance criteria.", "acceptance_criteria": ["Verification report exists"], "assignee_id": "emp_kai", "final_deliverable": False, "priority": "high", "depends_on": [2]},
        ]}
        validated = ManagerWorkflow._validate_plan(json.dumps(plan), {"emp_cto", "emp_mira", "emp_web", "emp_kai"})
        self.assertEqual(validated[2]["depends_on"], [0, 1])

    def test_one_based_and_duplicate_model_dependencies_are_normalized(self):
        raw = json.dumps({"tasks": [
            {"title": "Contract", "description": "Define the layout contract.", "acceptance_criteria": ["Contract documented"], "assignee_id": "emp_cto", "final_deliverable": False, "priority": "high", "depends_on": []},
            {"title": "Build", "description": "Build the page.", "acceptance_criteria": ["Page implemented"], "assignee_id": "emp_web", "final_deliverable": True, "priority": "high", "depends_on": [1, 1]},
            {"title": "QA", "description": "Verify the page.", "acceptance_criteria": ["Report prepared"], "assignee_id": "emp_kai", "final_deliverable": False, "priority": "medium", "depends_on": [2, 2]},
        ]})
        validated = ManagerWorkflow._validate_plan(raw, {"emp_cto", "emp_web", "emp_kai"})
        self.assertEqual(validated[1]["depends_on"], [0])
        self.assertEqual(validated[2]["depends_on"], [1])

    def test_plan_rejection_leaves_task_draft(self):
        plan = self.workflow.create_plan("root")
        result = self.workflow.approve_plan(plan["id"], False)
        self.assertEqual(result["status"], "rejected")
        self.assertEqual(self.repo.get_task("root")["status"], "draft")
        self.assertIn("approval_resolved", [event["event_type"] for event in self.repo.activities()])

    def test_alex_automatically_plans_runs_approves_and_reports_to_communications(self):
        plan = self.fake.responses[0]
        self.fake.responses = [plan] + [response for _ in range(4) for response in (
            "I checked the handoff and the acceptance criteria look clear.",
            "## Specialist output\n\nThe assigned work is complete and ready for Alex's review.",
        )]
        result = self.workflow.run_automatically("root")
        self.assertEqual(result["status"], "completed")
        self.assertEqual(len(result["specialistTasks"]), 4)
        children = [task for task in self.repo.list_tasks() if task["parent_task_id"] == "root"]
        self.assertTrue(all(task["status"] == "completed" for task in children))
        self.assertEqual(len(self.repo.agent_messages()), 4)
        self.assertTrue(all(message["recipient_id"] in {"emp_mira", "emp_cto", "emp_dev", "emp_kai"} and message["status"] == "answered" for message in self.repo.agent_messages()))
        completed_events = [event for event in self.repo.activities() if event["event_type"] == "task_completed"]
        self.assertTrue(all(event["actor_id"] == "emp_alex" for event in completed_events))

if __name__ == "__main__": unittest.main()
