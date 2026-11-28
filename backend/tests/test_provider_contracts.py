import unittest
from backend.providers.contracts import GenerationRequest, ChatMessage, ModelCapabilities, ProviderKind

class ProviderContractTests(unittest.TestCase):
    def test_capabilities_are_opt_in(self):
        caps = ModelCapabilities()
        self.assertFalse(caps.tool_calling)
        self.assertFalse(caps.vision)
        self.assertIsNone(caps.context_window)
    def test_request_carries_provider_neutral_features(self):
        req = GenerationRequest(model="model-id", messages=[ChatMessage("user", "hello")], require_json=True)
        self.assertTrue(req.require_json)
        self.assertEqual(req.messages[0].content, "hello")
    def test_provider_kinds(self):
        self.assertEqual(ProviderKind.LOCAL, "local")

if __name__ == "__main__": unittest.main()
