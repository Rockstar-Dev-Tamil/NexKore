"""Credential access through the operating system keyring; no plaintext fallback."""
from __future__ import annotations

import sys


class KeyringSecretStore:
    SERVICE = "NexKore AI Providers"
    USERNAME_PREFIX = "provider:"

    @staticmethod
    def _module():
        try:
            import keyring
        except ImportError as exc:
            raise RuntimeError("Install the optional provider runtime dependencies to enable credentials.") from exc
        backend = keyring.get_keyring()
        if getattr(backend, "priority", 0) < 1:
            raise RuntimeError("No secure OS credential store is available; credentials were not saved.")
        if sys.platform == "win32" and type(backend).__module__ != "keyring.backends.Windows":
            raise RuntimeError("Windows Credential Manager is unavailable; credentials were not saved.")
        return keyring

    def get(self, key: str) -> str | None:
        return self._module().get_password(self.SERVICE, self.USERNAME_PREFIX + key)

    def set(self, key: str, value: str) -> None:
        if not value.strip():
            raise ValueError("Credential must not be empty.")
        self._module().set_password(self.SERVICE, self.USERNAME_PREFIX + key, value)

    def delete(self, key: str) -> None:
        keyring = self._module()
        username = self.USERNAME_PREFIX + key
        if keyring.get_password(self.SERVICE, username) is not None:
            keyring.delete_password(self.SERVICE, username)
