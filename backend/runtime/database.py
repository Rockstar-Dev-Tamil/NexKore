"""Database connections and repeat-safe migration bootstrap for the worker."""
from __future__ import annotations

import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MIGRATIONS = [(1, ROOT / "migrations" / "0001_initial.sql"), (2, ROOT / "migrations" / "0002_workflows.sql"), (3, ROOT / "migrations" / "0003_workforce.sql"), (4, ROOT / "migrations" / "0004_multi_provider_delivery.sql")]


def connect(path: str | Path) -> sqlite3.Connection:
    if str(path) == ":memory:":
        database_path = ":memory:"
    else:
        database_path = Path(path).expanduser().resolve()
        database_path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(database_path, timeout=10)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("PRAGMA busy_timeout=10000")
    migrate(db)
    return db


def migrate(db: sqlite3.Connection) -> None:
    db.execute("CREATE TABLE IF NOT EXISTS schema_migrations(version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL)")
    has_legacy_schema = db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='tasks'").fetchone() is not None
    has_record = db.execute("SELECT 1 FROM schema_migrations WHERE version=1").fetchone() is not None
    if has_legacy_schema and not has_record:
        # The pre-ledger foundation shipped with migration 0001 applied directly.
        db.execute("INSERT INTO schema_migrations(version,applied_at) VALUES(1,datetime('now'))")
        db.commit()
    for version, path in MIGRATIONS:
        if db.execute("SELECT 1 FROM schema_migrations WHERE version=?", (version,)).fetchone():
            continue
        script = path.read_text(encoding="utf-8-sig")
        try:
            db.executescript("BEGIN IMMEDIATE;\n" + script + f"\nINSERT INTO schema_migrations(version,applied_at) VALUES({version},datetime('now'));\nCOMMIT;")
        except sqlite3.Error:
            db.rollback()
            raise
