ALTER TABLE agent_registry ADD COLUMN provider_id TEXT;
ALTER TABLE tasks ADD COLUMN worker_ids_json TEXT NOT NULL DEFAULT '[]';
ALTER TABLE tasks ADD COLUMN is_final_deliverable INTEGER NOT NULL DEFAULT 0 CHECK(is_final_deliverable IN (0,1));

UPDATE tasks
SET worker_ids_json='[' || char(34) || assignee_id || char(34) || ']'
WHERE assignee_id IS NOT NULL;

