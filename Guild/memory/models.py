"""Data classes for Guild Memory."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class Observation:
    project_id: str
    agent_id: str
    task_type: str
    task_description: str | None
    result: str
    flag_count: int = 0
    flag_details: list[dict[str, Any]] | None = None


@dataclass
class AgentProfileEntry:
    task_type: str
    success_rate: float
    confidence: str
    attempts: int
    flag_rate: float = 0.0
