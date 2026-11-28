"""Line-oriented Python worker. A process handles one or more independent requests."""
from __future__ import annotations

import json
import os
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from backend.runtime.service import RuntimeService


def _write_log(event: dict[str, Any]) -> None:
    """Append metadata-only diagnostics; never log prompts, replies, or credentials."""
    location = os.environ.get("NEXKORE_LOG_PATH")
    if not location:
        return
    row = {"timestamp": datetime.now(timezone.utc).isoformat(), **event}
    try:
        with Path(location).open("a", encoding="utf-8") as log:
            log.write(json.dumps(row, ensure_ascii=False) + "\n")
    except OSError as exc:
        print(f"runtime log write failed ({type(exc).__name__})", file=sys.stderr, flush=True)


def serve(service: RuntimeService | None = None) -> None:
    # Rust communicates with this worker over UTF-8 JSON lines on Windows pipes.
    if hasattr(sys.stdin, "reconfigure"):
        sys.stdin.reconfigure(encoding="utf-8")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    runtime = service or RuntimeService.from_environment()
    try:
        for line in sys.stdin:
            request: dict[str, Any] = {}
            request_id = ""
            started = time.monotonic()
            try:
                decoded = json.loads(line)
                if not isinstance(decoded, dict):
                    raise ValueError("Worker request must be an object.")
                request = decoded
                request_id = str(request.get("id") or uuid.uuid4())
                method = request.get("method")
                if not isinstance(method, str):
                    raise ValueError("Worker method is required.")
                result = runtime.dispatch(method, request.get("payload") or {})
                response = {"id": request_id, "ok": True, "result": result}
                _write_log({"requestId": request_id, "method": method, "taskId": (request.get("payload") or {}).get("taskId"), "outcome": "ok", "durationMs": round((time.monotonic() - started) * 1000)})
            except Exception as exc:
                print(f"worker request failed ({type(exc).__name__})", file=sys.stderr, flush=True)
                # Expose a safe exception class for unexpected local failures. Provider
                # exceptions sanitize their messages before reaching this boundary.
                message = str(exc) if isinstance(exc, (ValueError, RuntimeError)) else f"Worker request failed ({type(exc).__name__}). Check local runtime configuration."
                _write_log({"requestId": request_id, "method": request.get("method"), "taskId": (request.get("payload") or {}).get("taskId") if isinstance(request.get("payload") or {}, dict) else None, "outcome": "error", "errorType": type(exc).__name__, "error": message, "durationMs": round((time.monotonic() - started) * 1000)})
                response = {"id": request_id, "ok": False, "error": {"code": "request_failed", "message": message}}
            sys.stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
            sys.stdout.flush()
    finally:
        runtime.close()

if __name__ == "__main__":
    serve()
