ALTER TABLE tasks ADD COLUMN parent_task_id TEXT REFERENCES tasks(id) ON DELETE CASCADE;
CREATE INDEX IF NOT EXISTS idx_tasks_parent ON tasks(parent_task_id, created_at);
CREATE TABLE IF NOT EXISTS workflow_plans (
 id TEXT PRIMARY KEY,
 root_task_id TEXT NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
 status TEXT NOT NULL CHECK(status IN ('pending_approval','approved','rejected')),
 plan_json TEXT NOT NULL,
 created_at TEXT NOT NULL,
 resolved_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_workflow_plans_root ON workflow_plans(root_task_id, created_at DESC);
