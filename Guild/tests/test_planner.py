import os
import sqlite3
from unittest.mock import MagicMock
from agents.planner import PlannerAgent

def test_planner_basic():
    # Mock message bus
    bus = MagicMock()
    
    # Mock memory store
    memory = MagicMock()
    memory.get_all_profiles.return_value = [
        {"agent_id": "builder_1", "task_type": "frontend", "flag_rate": 0.0, "confidence": "HIGH"}
    ]
    
    # Needs GEMINI_API_KEY
    if not os.getenv("GEMINI_API_KEY"):
        os.environ["GEMINI_API_KEY"] = "dummy_key_for_test"

    planner = PlannerAgent("planner_1", bus, memory)
    
    # We can't easily mock the Gemini call unless we mock the client.
    # We will mock the `_call_gemini_with_retry` to return a canned response.
    planner._call_gemini_with_retry = MagicMock(return_value=[
        {
            "task_id": "test_task_1",
            "description": "Create login page",
            "required_capability": "frontend",
            "dependencies": [],
            "acceptance_criteria": ["Renders form", "Submits data"]
        }
    ])
    
    planner.plan_project("proj_001", "Build a login page.")
    
    # Check if broadcast was called
    bus.publish.assert_called_with(
        msg_type="BROADCAST",
        agent_id="planner_1",
        project_id="proj_001",
        task_id="test_task_1",
        payload={
            "task_id": "test_task_1",
            "description": "Create login page",
            "required_capability": "frontend",
            "dependencies": [],
            "acceptance_criteria": ["Renders form", "Submits data"]
        }
    )
    print("Planner manual test passed: emitted BROADCAST message.")

if __name__ == "__main__":
    test_planner_basic()
