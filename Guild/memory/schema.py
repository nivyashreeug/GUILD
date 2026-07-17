"""SQLite schema for Guild Memory."""

from __future__ import annotations

import sqlite3
from pathlib import Path

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "guild_memory.db"

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS agent_observations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id TEXT NOT NULL,
    agent_id TEXT NOT NULL,
    task_type TEXT NOT NULL,
    task_description TEXT,
    result TEXT NOT NULL,
    flag_count INTEGER DEFAULT 0,
    flag_details TEXT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS agent_profiles (
    agent_id TEXT NOT NULL,
    task_type TEXT NOT NULL,
    total_attempts INTEGER DEFAULT 0,
    successful_attempts INTEGER DEFAULT 0,
    flag_rate REAL DEFAULT 0.0,
    confidence TEXT DEFAULT 'LOW',
    last_updated DATETIME DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (agent_id, task_type)
);

CREATE TABLE IF NOT EXISTS profile_overrides (
    agent_id TEXT NOT NULL,
    task_type TEXT NOT NULL,
    override_success_rate REAL,
    reset_flag BOOLEAN DEFAULT 0,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (agent_id, task_type)
);
"""


def create_database(db_path: str | Path | None = None) -> Path:
    """Create Guild Memory tables if they do not exist."""
    path = Path(db_path) if db_path else DEFAULT_DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path) as conn:
        conn.executescript(SCHEMA_SQL)
        conn.commit()
    return path


if __name__ == "__main__":
    db = create_database()
    print(f"Guild Memory database ready at {db}")
