"""Provider-independent AI runtime contracts. No provider integration is active yet."""
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, AsyncIterator, Protocol

class ProviderKind(StrEnum): CLOUD = "cloud"; LOCAL = "local"; CUSTOM = "custom"
class RuntimeErrorCode(StrEnum): AUTHENTICATION = "authentication"; RATE_LIMIT = "rate_limit"; CONTEXT_LIMIT = "context_limit"; UNSUPPORTED = "unsupported"; NETWORK = "network"; UNKNOWN = "unknown"
@dataclass(frozen=True)
class ModelCapabilities:
    tool_calling: bool = False
    structured_output: bool = False
    vision: bool = False
    streaming: bool = False
    context_window: int | None = None
@dataclass(frozen=True)
class TokenUsage:
    input_tokens: int = 0
    output_tokens: int = 0
@dataclass(frozen=True)
class RuntimeError:
    code: RuntimeErrorCode
    message: str
    retryable: bool = False
@dataclass(frozen=True)
class ProviderMetadata:
    provider_id: str
    display_name: str
    kind: ProviderKind
@dataclass(frozen=True)
class ChatMessage:
    role: str
    content: str
@dataclass(frozen=True)
class GenerationRequest:
    model: str
    messages: list[ChatMessage]
    temperature: float | None = None
    max_output_tokens: int | None = None
    tools: list[dict[str, Any]] = field(default_factory=list)
    require_json: bool = False
@dataclass(frozen=True)
class GenerationResponse:
    text: str
    usage: TokenUsage
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    raw_metadata: dict[str, Any] = field(default_factory=dict)
@dataclass(frozen=True)
class StreamEvent:
    kind: str
    text_delta: str = ""
    usage: TokenUsage | None = None

class ProviderAdapter(Protocol):
    metadata: ProviderMetadata
    async def health(self) -> bool: ...
    async def generate(self, request: GenerationRequest) -> GenerationResponse: ...
    def stream(self, request: GenerationRequest) -> AsyncIterator[StreamEvent]: ...

class SecretStore(Protocol):
    """Secrets belong in OS credential storage; implementations must never log values."""
    def get(self, key: str) -> str | None: ...
    def set(self, key: str, value: str) -> None: ...
    def delete(self, key: str) -> None: ...
