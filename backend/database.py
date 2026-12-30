"""Optional SQLite storage.

Each browser has a random private token, so visitors of a hosted copy cannot
list each other's briefs. The original client message is not stored (the brief
does keep the short quoted evidence phrases).
"""
import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path


def _connect(path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute(
        """CREATE TABLE IF NOT EXISTS briefs (
               id INTEGER PRIMARY KEY AUTOINCREMENT,
               owner TEXT NOT NULL,
               title TEXT NOT NULL,
               data TEXT NOT NULL,
               created_at TEXT NOT NULL)"""
    )
    return connection


def save_brief(path, owner, brief):
    title = str(brief.get("project_title") or "Untitled project")[:200]
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with closing(_connect(path)) as db, db:
        cursor = db.execute(
            "INSERT INTO briefs (owner, title, data, created_at) VALUES (?, ?, ?, ?)",
            (owner, title, json.dumps(brief), now),
        )
        return cursor.lastrowid


def list_briefs(path, owner):
    with closing(_connect(path)) as db, db:
        rows = db.execute(
            "SELECT id, title, created_at FROM briefs WHERE owner = ? ORDER BY id DESC LIMIT 50",
            (owner,),
        ).fetchall()
    return [dict(row) for row in rows]


def get_brief(path, owner, brief_id):
    with closing(_connect(path)) as db, db:
        row = db.execute(
            "SELECT data FROM briefs WHERE id = ? AND owner = ?", (brief_id, owner)
        ).fetchone()
    return json.loads(row["data"]) if row else None


def delete_brief(path, owner, brief_id):
    with closing(_connect(path)) as db, db:
        cursor = db.execute("DELETE FROM briefs WHERE id = ? AND owner = ?", (brief_id, owner))
        return cursor.rowcount > 0
