ALTER TABLE tasks ADD COLUMN acceptance_criteria TEXT NOT NULL DEFAULT '';
ALTER TABLE tasks ADD COLUMN due_at TEXT;
ALTER TABLE tasks ADD COLUMN milestone TEXT NOT NULL DEFAULT '';
ALTER TABLE tasks ADD COLUMN estimate_hours REAL;
ALTER TABLE tasks ADD COLUMN workspace_files_json TEXT NOT NULL DEFAULT '[]';

CREATE TABLE IF NOT EXISTS agent_registry (
 employee_id TEXT PRIMARY KEY REFERENCES employees(id) ON DELETE CASCADE,
 instructions TEXT NOT NULL,
 capabilities_json TEXT NOT NULL DEFAULT '[]',
 tools_json TEXT NOT NULL DEFAULT '[]',
 model_override TEXT,
 enabled INTEGER NOT NULL DEFAULT 1 CHECK(enabled IN (0,1)),
 updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS inter_agent_messages (
 id TEXT PRIMARY KEY,
 task_id TEXT REFERENCES tasks(id) ON DELETE SET NULL,
 sender_id TEXT REFERENCES employees(id),
 recipient_id TEXT NOT NULL REFERENCES employees(id),
 purpose TEXT NOT NULL CHECK(purpose IN ('clarification','technical_decision','handoff','defect','status','escalation')),
 body TEXT NOT NULL,
 response TEXT,
 status TEXT NOT NULL CHECK(status IN ('pending','answered','failed')),
 created_at TEXT NOT NULL,
 responded_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_agent_messages_task ON inter_agent_messages(task_id,created_at);
CREATE INDEX IF NOT EXISTS idx_agent_messages_recipient ON inter_agent_messages(recipient_id,created_at);
CREATE INDEX IF NOT EXISTS idx_tasks_due ON tasks(due_at,status);
