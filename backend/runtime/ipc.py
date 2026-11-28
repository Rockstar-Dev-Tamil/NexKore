"""Local worker IPC contract v1 (JSON Lines over stdin/stdout).

Rust launches the worker as a child process only in the AI runtime milestone.
Each request is one JSON line with {id, method, payload}; each response is
{id, ok, result} or {id, ok:false, error:{code,message}}. Stdout is protocol-only;
diagnostics go to stderr. The worker receives an explicit workspace root and
permission manifest, bounded task budget and cancellation token. It has no shell
or filesystem tools unless a future separately authorized adapter grants them.
"""
from dataclasses import dataclass
from typing import Any

IPC_VERSION = "1"
@dataclass(frozen=True)
class WorkerRequest:
    id: str
    method: str
    payload: dict[str, Any]
@dataclass(frozen=True)
class WorkerResponse:
    id: str
    ok: bool
    result: Any = None
    error: dict[str, str] | None = None
