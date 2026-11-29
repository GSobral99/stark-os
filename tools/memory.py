import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

DB_PATH = Path("data") / "memory.db"
DB_PATH.parent.mkdir(exist_ok=True)
MAX_FACTS = 15  # máximo de factos injetados no contexto


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS facts (
                                             id INTEGER PRIMARY KEY AUTOINCREMENT,
                                             text TEXT NOT NULL,
                                             created TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS messages (
                                                id INTEGER PRIMARY KEY AUTOINCREMENT,
                                                role TEXT NOT NULL,
                                                content TEXT NOT NULL,
                                                agent TEXT,
                                                created TEXT NOT NULL
        );
        """
    )
    return conn


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def list_facts(limit: int | None = None) -> list[dict]:
    """Facts in chronological order. With a limit, returns the most recent ones."""
    with closing(_connect()) as conn:
        rows = conn.execute("SELECT id, text FROM facts ORDER BY id").fetchall()
    facts = [dict(r) for r in rows]
    return facts[-limit:] if limit else facts


def add_fact(text: str) -> int | None:
    """Returns the new id, or None if the fact already exists."""
    text = text.strip()
    if any(f["text"].casefold() == text.casefold() for f in list_facts()):
        return None
    with closing(_connect()) as conn, conn:
        cur = conn.execute(
            "INSERT INTO facts (text, created) VALUES (?, ?)", (text, _now())
        )
        return cur.lastrowid


def forget(fact_id: int) -> bool:
    with closing(_connect()) as conn, conn:
        cur = conn.execute("DELETE FROM facts WHERE id = ?", (fact_id,))
        return cur.rowcount > 0


def facts_block(limit: int = MAX_FACTS) -> str:
    facts = list_facts(limit)
    if not facts:
        return ""
    lines = "\n".join(f"- {f['text']}" for f in facts)
    return (
            "\n\nKnown facts about the user (the person you are talking to). "
            "They are written from the user's point of view, so 'my' means the user's. "
            "Use them to answer questions about the user:\n" + lines
    )


def save_message(role: str, content: str, agent: str | None = None) -> None:
    with closing(_connect()) as conn, conn:
        conn.execute(
            "INSERT INTO messages (role, content, agent, created) VALUES (?, ?, ?, ?)",
            (role, content, agent, _now()),
        )


def recent_messages(n: int) -> list[dict]:
    if n <= 0:
        return []
    with closing(_connect()) as conn:
        rows = conn.execute(
            "SELECT role, content FROM messages ORDER BY id DESC LIMIT ?", (n,)
        ).fetchall()
    return [dict(r) for r in reversed(rows)]