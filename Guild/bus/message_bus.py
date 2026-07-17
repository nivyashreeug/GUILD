"""In-process message bus with SQLite append-only log."""

from __future__ import annotations

import json
import sqlite3
import threading
import uuid
from collections import defaultdict, deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from memory.schema import DEFAULT_DB_PATH, create_database

BUS_DB_SUFFIX = "_bus.db"


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class MessageBus:
    """Shared message bus: in-memory queue plus SQLite log for dashboard polling."""

    def __init__(self, db_path: str | Path | None = None):
        base = Path(db_path) if db_path else DEFAULT_DB_PATH
        self.db_path = base.with_name(base.stem + BUS_DB_SUFFIX)
        self._lock = threading.RLock()
        self._queue: deque[dict[str, Any]] = deque()
        self._subscriptions: dict[str, set[str]] = defaultdict(set)
        self._init_db()

    def _init_db(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS bus_messages (
                    id TEXT PRIMARY KEY,
                    type TEXT NOT NULL,
                    agent_id TEXT NOT NULL,
                    project_id TEXT NOT NULL,
                    task_id TEXT,
                    timestamp TEXT NOT NULL,
                    payload TEXT NOT NULL
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_bus_timestamp ON bus_messages(timestamp)"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_bus_type ON bus_messages(type)"
            )
            conn.commit()

    def subscribe(self, agent_id: str, msg_types: list[str]) -> None:
        with self._lock:
            self._subscriptions[agent_id].update(msg_types)

    def publish(
        self,
        msg_type: str,
        agent_id: str,
        project_id: str,
        task_id: str | None,
        payload: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        message = {
            "id": str(uuid.uuid4()),
            "type": msg_type.upper(),
            "agent_id": agent_id,
            "project_id": project_id,
            "task_id": task_id,
            "timestamp": _utc_now_iso(),
            "payload": payload or {},
        }
        payload_json = json.dumps(message["payload"])

        with self._lock:
            self._queue.append(message)
            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    """
                    INSERT INTO bus_messages (
                        id, type, agent_id, project_id, task_id, timestamp, payload
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        message["id"],
                        message["type"],
                        message["agent_id"],
                        message["project_id"],
                        message["task_id"],
                        message["timestamp"],
                        payload_json,
                    ),
                )
                conn.commit()

        return message

    def get_messages(
        self,
        agent_id: str,
        since: str | None = None,
        msg_types: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        """Return messages relevant to an agent, optionally filtered by time and type."""
        subscribed = self._subscriptions.get(agent_id, set())
        type_filter = set(msg_types) if msg_types else subscribed

        with self._lock:
            candidates = list(self._queue)

        results: list[dict[str, Any]] = []
        for msg in candidates:
            if type_filter and msg["type"] not in type_filter:
                continue
            if since and msg["timestamp"] <= since:
                continue
            results.append(dict(msg))
        return results

    def get_all_messages(
        self,
        since: str | None = None,
        msg_types: list[str] | None = None,
        limit: int = 200,
    ) -> list[dict[str, Any]]:
        """Return recent messages for dashboard visualization."""
        query = "SELECT id, type, agent_id, project_id, task_id, timestamp, payload FROM bus_messages"
        clauses: list[str] = []
        params: list[Any] = []

        if since:
            clauses.append("timestamp > ?")
            params.append(since)
        if msg_types:
            placeholders = ",".join("?" * len(msg_types))
            clauses.append(f"type IN ({placeholders})")
            params.extend([t.upper() for t in msg_types])

        if clauses:
            query += " WHERE " + " AND ".join(clauses)
        query += " ORDER BY timestamp ASC LIMIT ?"
        params.append(limit)

        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(query, params).fetchall()

        messages: list[dict[str, Any]] = []
        for row in rows:
            messages.append(
                {
                    "id": row["id"],
                    "type": row["type"],
                    "agent_id": row["agent_id"],
                    "project_id": row["project_id"],
                    "task_id": row["task_id"],
                    "timestamp": row["timestamp"],
                    "payload": json.loads(row["payload"]),
                }
            )
        return messages
