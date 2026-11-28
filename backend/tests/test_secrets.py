"""Credential storage adapter tests without touching the machine's real keyring."""
import sys
import types
import unittest
from unittest.mock import patch

from backend.providers.secrets import KeyringSecretStore


class Backend:
    def __init__(self, priority): self.priority=priority

class KeyringSecretStoreTests(unittest.TestCase):
    def module(self, priority=5):
        mod=types.ModuleType("keyring")
        mod.get_keyring=lambda:Backend(priority)
        mod.set_password=lambda service,user,value: setattr(mod,"last",(service,user,value))
        mod.get_password=lambda service,user: getattr(mod,"last",(None,None,None))[2]
        mod.delete_password=lambda service,user: setattr(mod,"deleted",(service,user))
        return mod
    def test_uses_secure_backend_and_namespaces_provider_key(self):
        mod=self.module()
        with patch.dict(sys.modules,{"keyring":mod}), patch("backend.providers.secrets.sys.platform", "linux"):
            store=KeyringSecretStore();store.set("provider-a","test-token")
            self.assertEqual(mod.last,("NexKore AI Providers","provider:provider-a","test-token"))
            self.assertEqual(store.get("provider-a"),"test-token")
            store.delete("provider-a")
            self.assertEqual(mod.deleted,("NexKore AI Providers","provider:provider-a"))
    def test_refuses_a_null_backend_without_plaintext_fallback(self):
        mod=self.module(priority=0)
        with patch.dict(sys.modules,{"keyring":mod}), patch("backend.providers.secrets.sys.platform", "linux"):
            with self.assertRaisesRegex(RuntimeError,"No secure OS credential store"):
                KeyringSecretStore().set("provider-a","test-token")
            self.assertFalse(hasattr(mod,"last"))

if __name__ == "__main__": unittest.main()
