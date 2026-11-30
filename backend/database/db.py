"""SQLite storage. Only this file touches the database, so PostgreSQL can replace it later."""
import json, sqlite3, uuid
from datetime import datetime, timezone
import config

def _conn():
    c = sqlite3.connect(config.DATABASE_PATH); c.row_factory = sqlite3.Row; return c

def init():
    with _conn() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS reports(
            id TEXT PRIMARY KEY, client_id TEXT NOT NULL, created_at TEXT NOT NULL,
            headline TEXT, verdict TEXT, report_json TEXT NOT NULL)""")
        c.execute("CREATE INDEX IF NOT EXISTS idx_client ON reports(client_id, created_at)")

def save(client_id: str, report: dict) -> str:
    rid = uuid.uuid4().hex[:12]
    report["id"] = rid; report["created_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with _conn() as c:
        c.execute("INSERT INTO reports VALUES(?,?,?,?,?,?)",
                  (rid, client_id, report["created_at"], report["headline"], report["verdict"], json.dumps(report)))
    return rid

def list_reports(client_id: str, limit: int = 50) -> list[dict]:
    with _conn() as c:
        rows = c.execute("SELECT id,created_at,headline,verdict FROM reports WHERE client_id=? ORDER BY created_at DESC LIMIT ?", (client_id, limit)).fetchall()
    return [dict(r) for r in rows]

def get(client_id: str, rid: str):
    with _conn() as c:
        row = c.execute("SELECT report_json FROM reports WHERE id=? AND client_id=?", (rid, client_id)).fetchone()
    return json.loads(row["report_json"]) if row else None

def clear(client_id: str) -> int:
    with _conn() as c:
        return c.execute("DELETE FROM reports WHERE client_id=?", (client_id,)).rowcount
