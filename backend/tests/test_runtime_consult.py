"""Integration coverage for explicit colleague consultations."""
import tempfile
import unittest
from pathlib import Path

from backend.providers.openai_compatible import ProviderConfig
from backend.runtime.service import RuntimeService


class MemorySecrets:
    def get(self, key):
        return None

    def set(self, key, value):
        pass


class FakeChat:
    def __init__(self, config, secrets):
        self.config = config
        self.secrets = secrets

    def generate(self, messages, *, json_mode=False, max_tokens=2048):
        return "Use a responsive single-page layout and define the component boundary first."


class RuntimeConsultTests(unittest.TestCase):
    def test_ceo_consult_is_answered_and_recorded(self):
        with tempfile.TemporaryDirectory() as temp:
            service = RuntimeService(Path(temp) / "nexkore.sqlite3", Path(temp) / "artifacts", secrets=MemorySecrets(), provider_factory=FakeChat)
            try:
                db = service.db
                db.execute("INSERT INTO organizations(id,name,created_at) VALUES('org_nexkore','NexKore','now')")
                db.execute("INSERT INTO departments(id,organization_id,name,created_at) VALUES('dept_eng','org_nexkore','Engineering','now')")
                for employee_id, name, role, manager in [
                    ("emp_alex", "Alex", "Project Manager", None),
                    ("emp_mira", "Mira", "Research Analyst", "emp_alex"),
                    ("emp_cto", "Rowan", "Technical Lead", "emp_alex"),
                ]:
                    db.execute("INSERT INTO employees(id,organization_id,department_id,manager_id,name,role,specialty,color,created_at) VALUES(?, 'org_nexkore','dept_eng',?,?,?,?,?, 'now')", (employee_id, manager, name, role, role, "#a78bfa"))
                service.repo.ensure_agent_registry()
                db.execute("INSERT INTO tasks(id,title,description,status,priority,created_at,updated_at) VALUES('root','Portfolio site','Build a portfolio','draft','high','now','now')")
                service.repo.save_provider(ProviderConfig("local-test", "Test", "http://localhost/v1", "test-model", False, 10))
                result = service.dispatch("agents.consult", {"recipientId": "emp_cto", "purpose": "technical_decision", "taskId": "root", "body": "Propose the page architecture."})
                self.assertEqual(result["status"], "answered")
                self.assertIsNone(result["sender_name"])
                self.assertIn("responsive", result["response"])
                self.assertEqual(len(service.repo.agent_messages()), 1)
            finally:
                service.close()


if __name__ == "__main__":
    unittest.main()
