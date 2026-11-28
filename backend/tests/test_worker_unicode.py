"""Windows pipe encoding regressions for the JSON-line runtime worker."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from backend.runtime.database import connect


def test_worker_returns_unicode_artifact_as_utf8_json(tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[2]
    output_dir = tmp_path / "artifacts"
    output_dir.mkdir()
    task_id = "task_unicode"
    artifact_path = output_dir / "report.md"
    content = "# Résumé — 日本語 🙂\n\nUnicode survives both pipes."
    artifact_path.write_text(content, encoding="utf-8")

    db = connect(tmp_path / "worker.sqlite3")
    with db:
        db.execute(
            "INSERT INTO tasks(id,title,status,priority,created_at,updated_at) VALUES(?,?,'needs_review','medium','now','now')",
            (task_id, "Unicode report"),
        )
        db.execute(
            "INSERT INTO artifacts(id,task_id,name,mime_type,path,created_at) VALUES('artifact_unicode',?,?,?,?,'now')",
            (task_id, "Résumé — 日本語", "text/markdown", str(artifact_path)),
        )
    db.close()

    env = os.environ.copy()
    env["NEXKORE_DB_PATH"] = str(tmp_path / "worker.sqlite3")
    env["NEXKORE_OUTPUT_DIR"] = str(output_dir)
    request = {"id": "unicode-test", "method": "artifact.read", "payload": {"taskId": task_id}}
    result = subprocess.run(
        [sys.executable, "-m", "backend.runtime.worker"],
        cwd=root,
        env=env,
        input=json.dumps(request, ensure_ascii=False) + "\n",
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=20,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    response = json.loads(result.stdout)
    assert response["ok"] is True
    assert response["result"]["content"] == content
    assert response["result"]["artifact"]["name"] == "Résumé — 日本語"
