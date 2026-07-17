"""Guild Memory read/write helpers."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from memory.schema import DEFAULT_DB_PATH, create_database


def confidence_for_attempts(total_attempts: int) -> str:
    if total_attempts >= 5:
        return "HIGH"
    if total_attempts >= 3:
        return "MEDIUM"
    return "LOW"


class MemoryStore:
    def __init__(self, db_path: str | Path | None = None):
        self.db_path = Path(db_path) if db_path else DEFAULT_DB_PATH
        create_database(self.db_path)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def record_observation(
        self,
        project_id: str,
        agent_id: str,
        task_type: str,
        task_description: str | None,
        result: str,
        flag_count: int = 0,
        flag_details: list[dict[str, Any]] | None = None,
    ) -> None:
        result = result.upper()
        if result not in {"APPROVED", "FLAGGED"}:
            raise ValueError("result must be APPROVED or FLAGGED")

        flag_json = json.dumps(flag_details or [])
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO agent_observations (
                    project_id, agent_id, task_type, task_description,
                    result, flag_count, flag_details
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    project_id,
                    agent_id,
                    task_type,
                    task_description,
                    result,
                    flag_count,
                    flag_json,
                ),
            )
            conn.commit()

        self._recalculate_profile(agent_id, task_type)

    def _recalculate_profile(self, agent_id: str, task_type: str) -> None:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT
                    COUNT(*) AS total,
                    SUM(CASE WHEN result = 'APPROVED' THEN 1 ELSE 0 END) AS successful,
                    SUM(CASE WHEN result = 'FLAGGED' THEN 1 ELSE 0 END) AS flagged
                FROM agent_observations
                WHERE agent_id = ? AND task_type = ?
                """,
                (agent_id, task_type),
            ).fetchone()

            total = int(row["total"] or 0)
            successful = int(row["successful"] or 0)
            flagged = int(row["flagged"] or 0)
            flag_rate = (flagged / total) if total else 0.0
            confidence = confidence_for_attempts(total)
            now = datetime.now(timezone.utc).isoformat()

            conn.execute(
                """
                INSERT OR REPLACE INTO agent_profiles (
                    agent_id, task_type, total_attempts, successful_attempts,
                    flag_rate, confidence, last_updated
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (agent_id, task_type, total, successful, flag_rate, confidence, now),
            )
            conn.commit()

    def get_agent_profile(self, agent_id: str) -> dict[str, dict[str, Any]]:
        """Return profile keyed by task_type for one agent."""
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT task_type, total_attempts, successful_attempts, flag_rate, confidence
                FROM agent_profiles
                WHERE agent_id = ?
                ORDER BY flag_rate DESC
                """,
                (agent_id,),
            ).fetchall()

            overrides = {
                r["task_type"]: r
                for r in conn.execute(
                    """
                    SELECT task_type, override_success_rate, reset_flag
                    FROM profile_overrides
                    WHERE agent_id = ?
                    """,
                    (agent_id,),
                ).fetchall()
            }

        profile: dict[str, dict[str, Any]] = {}
        for row in rows:
            task_type = row["task_type"]
            attempts = int(row["total_attempts"] or 0)
            successful = int(row["successful_attempts"] or 0)
            success_rate = (successful / attempts) if attempts else 0.0

            override = overrides.get(task_type)
            if override and override["reset_flag"]:
                continue
            if override and override["override_success_rate"] is not None:
                success_rate = float(override["override_success_rate"])

            profile[task_type] = {
                "success_rate": success_rate,
                "confidence": row["confidence"],
                "attempts": attempts,
                "flag_rate": float(row["flag_rate"] or 0.0),
            }
        return profile

    def get_all_profiles(
        self, exclude_low: bool = False
    ) -> list[dict[str, Any]]:
        """Return all agent profiles, optionally excluding LOW confidence."""
        query = """
            SELECT agent_id, task_type, total_attempts, successful_attempts,
                   flag_rate, confidence
            FROM agent_profiles
        """
        params: tuple[Any, ...] = ()
        if exclude_low:
            query += " WHERE confidence != 'LOW'"
        query += " ORDER BY task_type, flag_rate ASC"

        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()

        results: list[dict[str, Any]] = []
        for row in rows:
            attempts = int(row["total_attempts"] or 0)
            successful = int(row["successful_attempts"] or 0)
            results.append(
                {
                    "agent_id": row["agent_id"],
                    "task_type": row["task_type"],
                    "flag_rate": float(row["flag_rate"] or 0.0),
                    "confidence": row["confidence"],
                    "success_rate": (successful / attempts) if attempts else 0.0,
                    "attempts": attempts,
                }
            )
        return results

    def set_override(
        self,
        agent_id: str,
        task_type: str,
        override_success_rate: float,
    ) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO profile_overrides (
                    agent_id, task_type, override_success_rate, reset_flag, timestamp
                ) VALUES (?, ?, ?, 0, ?)
                """,
                (agent_id, task_type, override_success_rate, now),
            )
            conn.commit()

    def reset_profile(self, agent_id: str, task_type: str) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                "DELETE FROM agent_observations WHERE agent_id = ? AND task_type = ?",
                (agent_id, task_type),
            )
            conn.execute(
                "DELETE FROM agent_profiles WHERE agent_id = ? AND task_type = ?",
                (agent_id, task_type),
            )
            conn.execute(
                """
                INSERT OR REPLACE INTO profile_overrides (
                    agent_id, task_type, override_success_rate, reset_flag, timestamp
                ) VALUES (?, ?, NULL, 1, ?)
                """,
                (agent_id, task_type, now),
            )
            conn.commit()
