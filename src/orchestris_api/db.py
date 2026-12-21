"""Stockage SQLite. Requêtes toujours paramétrées."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

from .schemas import ContactRequest

SCHEMA = """
CREATE TABLE IF NOT EXISTS contact_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    name TEXT NOT NULL,
    company TEXT NOT NULL,
    email TEXT NOT NULL,
    phone TEXT NOT NULL,
    topic TEXT NOT NULL,
    message TEXT NOT NULL,
    consent_at TEXT NOT NULL
)
"""


@dataclass(frozen=True)
class ContactRecord:
    id: int
    created_at: str
    name: str
    company: str
    email: str
    phone: str
    topic: str
    message: str

    def as_dict(self) -> dict[str, object]:
        return asdict(self)


class Database:
    def __init__(self, path: str) -> None:
        self.path = path
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.execute(SCHEMA)

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.path, timeout=10)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    @staticmethod
    def _now() -> str:
        return datetime.now(UTC).isoformat(timespec="seconds")

    def insert(self, data: ContactRequest) -> ContactRecord:
        now = self._now()
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO contact_requests "
                "(created_at, name, company, email, phone, topic, message, consent_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (now, data.name, data.company, data.email, data.phone, data.topic, data.message, now),
            )
            new_id = int(cur.lastrowid or 0)
        return ContactRecord(
            new_id, now, data.name, data.company, data.email, data.phone, data.topic, data.message
        )

    def list(self, limit: int = 50, offset: int = 0) -> list[ContactRecord]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT id, created_at, name, company, email, phone, topic, message "
                "FROM contact_requests ORDER BY id DESC LIMIT ? OFFSET ?",
                (limit, offset),
            ).fetchall()
        return [ContactRecord(**dict(r)) for r in rows]

    def delete(self, request_id: int) -> bool:
        """Droit à l'effacement (Loi 25)."""
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM contact_requests WHERE id = ?", (request_id,))
            return cur.rowcount > 0

    def purge_older_than(self, days: int) -> int:
        cutoff = (datetime.now(UTC) - timedelta(days=days)).isoformat(timespec="seconds")
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM contact_requests WHERE created_at < ?", (cutoff,))
            return cur.rowcount
