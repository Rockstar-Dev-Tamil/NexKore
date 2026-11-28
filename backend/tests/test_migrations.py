import sqlite3
import unittest
from backend.runtime.database import connect

class InitialMigrationTests(unittest.TestCase):
    def setUp(self):
        self.db = connect(":memory:")
        self.db.execute("INSERT INTO organizations VALUES('o','Org','now')")
        self.db.execute("INSERT INTO departments VALUES('d','o','Ops','now')")
        self.db.execute("INSERT INTO employees(id,organization_id,department_id,name,role,specialty,color,created_at) VALUES('e','o','d','Alex','Manager','Planning','#a78bfa','now')")
    def tearDown(self): self.db.close()
    def test_initial_tables_exist(self):
        names = {row[0] for row in self.db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        self.assertTrue({'organizations','departments','employees','projects','tasks','task_dependencies','messages','artifacts','agent_runs','approvals','application_settings','audit_events','workflow_plans','schema_migrations'} <= names)
    def test_task_state_constraint_rejects_unknown_state(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO tasks(id,title,status,priority,created_at,updated_at) VALUES('t','bad','done','medium','now','now')")
    def test_employee_foreign_key_is_enforced(self):
        self.db.execute("PRAGMA foreign_keys=ON")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO employees(id,organization_id,department_id,name,role,specialty,color,created_at) VALUES('bad','missing','d','x','x','x','#000','now')")

if __name__ == "__main__": unittest.main()
