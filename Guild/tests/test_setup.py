"""Installation and environment verification for Guild."""

from __future__ import annotations

import os
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

from dotenv import load_dotenv

from memory.schema import DEFAULT_DB_PATH, create_database

ROOT = Path(__file__).resolve().parent.parent


def check_openswarm_import() -> tuple[bool, str]:
    try:
        import openswarm  # noqa: F401

        return True, f"OpenSwarm imported successfully ({openswarm.__file__})"
    except ImportError as exc:
        return False, f"OpenSwarm import failed: {exc}"


def check_gemini_api_key() -> tuple[bool, str]:
    load_dotenv(ROOT / ".env")
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if key:
        return True, "Gemini API key configured"
    return False, "GEMINI_API_KEY not set (add to .env or environment)"


def check_sqlite_database() -> tuple[bool, str]:
    try:
        db_path = create_database(DEFAULT_DB_PATH)
        with sqlite3.connect(db_path) as conn:
            tables = {
                row[0]
                for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            }
        required = {"agent_observations", "agent_profiles", "profile_overrides"}
        missing = required - tables
        if missing:
            return False, f"SQLite missing tables: {', '.join(sorted(missing))}"
        return True, f"SQLite database created at {db_path}"
    except Exception as exc:
        return False, f"SQLite database check failed: {exc}"


def check_docker_daemon() -> tuple[bool, str]:
    docker = shutil.which("docker")
    if not docker:
        return False, "Docker CLI not found on PATH"
    try:
        result = subprocess.run(
            [docker, "info"],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        if result.returncode == 0:
            return True, "Docker daemon running"
        return False, f"Docker daemon not reachable: {result.stderr.strip() or 'unknown error'}"
    except subprocess.TimeoutExpired:
        return False, "Docker daemon check timed out"
    except Exception as exc:
        return False, f"Docker check failed: {exc}"


CHECKS = [
    ("OpenSwarm", check_openswarm_import),
    ("Gemini API key", check_gemini_api_key),
    ("SQLite database", check_sqlite_database),
    ("Docker daemon", check_docker_daemon),
]


def run_checks() -> int:
    print("Guild setup verification\n")
    all_passed = True
    for label, fn in CHECKS:
        ok, message = fn()
        symbol = "[OK]" if ok else "[FAIL]"
        print(f"{symbol} {message}")
        if not ok:
            all_passed = False

    print()
    if all_passed:
        print("All systems ready")
        return 0
    print("Some checks failed - see messages above")
    return 1


if __name__ == "__main__":
    sys.exit(run_checks())
