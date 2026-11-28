"""Call OpenAI-compatible, Anthropic Messages, and Gemini generateContent APIs securely."""
from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Protocol


class SecretStore(Protocol):
    def get(self, key: str) -> str | None: ...
    def set(self, key: str, value: str) -> None: ...
    def delete(self, key: str) -> None: ...


@dataclass(frozen=True)
class ProviderConfig:
    provider_id: str
    label: str
    base_url: str
    model: str
    requires_api_key: bool = True
    timeout_seconds: int = 90
    provider_type: str = "openai_compatible"

    def validated(self) -> "ProviderConfig":
        provider_id = self.provider_id.strip()
        label = self.label.strip()
        model = self.model.strip()
        provider_type = self.provider_type.strip().lower()
        if provider_type not in {"openai_compatible", "anthropic", "gemini"}:
            raise ValueError("Choose OpenAI-compatible, Anthropic, or Gemini API format.")
        parsed = urllib.parse.urlsplit(self.base_url.strip())
        if not provider_id or len(provider_id) > 64 or any(c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_" for c in provider_id):
            raise ValueError("Provider ID must use letters, numbers, hyphens, or underscores.")
        if not label or len(label) > 80:
            raise ValueError("Provider label is required and must be at most 80 characters.")
        if not model or len(model) > 160:
            raise ValueError("Model name is required and must be at most 160 characters.")
        if parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise ValueError("Use a valid HTTP(S) base URL without embedded credentials, query, or fragment.")
        local_hosts = {"localhost", "127.0.0.1", "::1"}
        if parsed.scheme != "https" and parsed.hostname.lower() not in local_hosts:
            raise ValueError("Non-local provider endpoints must use HTTPS.")
        allowed_suffix = "/v1beta" if provider_type == "gemini" else "/v1"
        if parsed.path not in {"", "/"} and not parsed.path.rstrip("/").endswith(allowed_suffix):
            raise ValueError(f"Base URL must be an origin or end in {allowed_suffix}.")
        if not 1 <= self.timeout_seconds <= 120:
            raise ValueError("Timeout must be between 1 and 120 seconds.")
        return ProviderConfig(provider_id, label, self.base_url.strip().rstrip("/"), model, self.requires_api_key, self.timeout_seconds, provider_type)


@dataclass(frozen=True)
class ChatMessage:
    role: str
    content: str


class ProviderError(RuntimeError):
    """Sanitized provider failure; never contains request headers or response bodies."""


class OpenAICompatibleProvider:
    def __init__(self, config: ProviderConfig, secrets: SecretStore):
        self.config = config.validated()
        self.secrets = secrets

    def health(self) -> bool:
        # Avoid making an implicit network request during app startup.
        return True

    def generate(self, messages: list[ChatMessage], *, json_mode: bool = False, max_tokens: int = 2048) -> str:
        token = self.secrets.get(self.config.provider_id) if self.config.requires_api_key else None
        if self.config.requires_api_key and not token:
            raise ProviderError("No credential is saved for this provider. Add one in Settings.")
        if self.config.provider_type == "anthropic":
            endpoint, body, headers = self._anthropic_request(messages, token, json_mode, max_tokens)
        elif self.config.provider_type == "gemini":
            endpoint, body, headers = self._gemini_request(messages, token, json_mode, max_tokens)
        else:
            endpoint, body, headers = self._openai_request(messages, token, json_mode, max_tokens)
        payload = self._post_json(endpoint, body, headers)
        try:
            if self.config.provider_type == "anthropic":
                content = "".join(block.get("text", "") for block in payload["content"] if block.get("type") == "text")
            elif self.config.provider_type == "gemini":
                content = "".join(part.get("text", "") for part in payload["candidates"][0]["content"]["parts"] if isinstance(part.get("text"), str))
            else:
                content = payload["choices"][0]["message"]["content"]
        except (ValueError, KeyError, IndexError, TypeError, AttributeError):
            raise ProviderError("Provider returned an unsupported response format.") from None
        if not isinstance(content, str) or not content.strip():
            raise ProviderError("Provider returned an empty response.")
        return content.strip()

    def _openai_request(self, messages: list[ChatMessage], token: str | None, json_mode: bool, max_tokens: int):
        endpoint = self.config.base_url
        if not endpoint.endswith("/chat/completions"):
            endpoint += "/chat/completions" if endpoint.endswith("/v1") else "/v1/chat/completions"
        body: dict[str, object] = {
            "model": self.config.model,
            "messages": [{"role": item.role, "content": item.content} for item in messages],
            "temperature": 0.2,
            "max_tokens": max_tokens,
        }
        if json_mode:
            body["response_format"] = {"type": "json_object"}
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        return endpoint, body, headers

    def _anthropic_request(self, messages: list[ChatMessage], token: str | None, json_mode: bool, max_tokens: int):
        endpoint = self.config.base_url
        if not endpoint.endswith("/messages"):
            endpoint += "/messages" if endpoint.endswith("/v1") else "/v1/messages"
        system = "\n\n".join(message.content for message in messages if message.role == "system")
        if json_mode:
            system = (system + "\n\n" if system else "") + "Return only a valid JSON object. Do not include markdown fences or commentary."
        conversation = [{"role": "assistant" if message.role == "assistant" else "user", "content": message.content} for message in messages if message.role != "system"]
        body = {"model": self.config.model, "max_tokens": max_tokens, "messages": conversation}
        if system:
            body["system"] = system
        headers = {"Content-Type": "application/json", "Accept": "application/json", "anthropic-version": "2023-06-01"}
        if token:
            headers["x-api-key"] = token
        return endpoint, body, headers

    def _gemini_request(self, messages: list[ChatMessage], token: str | None, json_mode: bool, max_tokens: int):
        model = self.config.model.removeprefix("models/")
        endpoint = f"{self.config.base_url}/models/{urllib.parse.quote(model, safe='')}:generateContent"
        system_text = "\n\n".join(message.content for message in messages if message.role == "system")
        contents = [{"role": "model" if message.role == "assistant" else "user", "parts": [{"text": message.content}]} for message in messages if message.role != "system"]
        body: dict[str, object] = {"contents": contents, "generationConfig": {"maxOutputTokens": max_tokens, "temperature": 0.2}}
        if system_text:
            body["systemInstruction"] = {"parts": [{"text": system_text}]}
        if json_mode:
            body["generationConfig"]["responseMimeType"] = "application/json"
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        if token:
            headers["x-goog-api-key"] = token
        return endpoint, body, headers

    def _post_json(self, endpoint: str, body: dict[str, object], headers: dict[str, str]) -> dict:
        request = urllib.request.Request(endpoint, data=json.dumps(body).encode("utf-8"), headers=headers, method="POST")
        try:
            with urllib.request.urlopen(request, timeout=self.config.timeout_seconds) as response:
                if response.headers.get("Content-Length") and int(response.headers["Content-Length"]) > 2_000_000:
                    raise ProviderError("Provider response exceeded the 2 MB limit.")
                raw = response.read(2_000_001)
        except urllib.error.HTTPError as exc:
            if exc.code in (401, 403):
                raise ProviderError("Provider authentication failed. Check the saved credential.") from None
            if exc.code == 429:
                raise ProviderError("Provider rate limit reached. Try again later.") from None
            raise ProviderError(f"Provider returned HTTP {exc.code}.") from None
        except urllib.error.URLError as exc:
            reason = getattr(exc, "reason", None)
            if isinstance(reason, TimeoutError):
                raise ProviderError("Provider request timed out.") from None
            raise ProviderError("Could not connect to the configured provider.") from None
        except TimeoutError:
            raise ProviderError("Provider request timed out.") from None
        if len(raw) > 2_000_000:
            raise ProviderError("Provider response exceeded the 2 MB limit.")
        try:
            payload = json.loads(raw)
        except (ValueError, TypeError):
            raise ProviderError("Provider returned an unsupported response format.") from None
        if not isinstance(payload, dict):
            raise ProviderError("Provider returned an unsupported response format.")
        return payload
