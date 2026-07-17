import os
import sqlite3
from unittest.mock import MagicMock
from agents.builder import BuilderAgent

def test_builder_basic():
    # Mock message bus
    bus = MagicMock()
    
    # Mock memory store
    memory = MagicMock()
    # Mock profile with high flag rate to test `should_claim`
    memory.get_agent_profile.return_value = {
        "frontend": {"flag_rate": 0.8, "confidence": "HIGH"}
    }
    
    # Needs GEMINI_API_KEY
    if not os.getenv("GEMINI_API_KEY"):
        os.environ["GEMINI_API_KEY"] = "dummy_key_for_test"

    builder = BuilderAgent("builder_1", bus, memory)
    
    # Test should_claim logic
    task = {
        "task_id": "test_task_1",
        "project_id": "proj_001",
        "description": "Create login page",
        "required_capability": "frontend",
        "dependencies": [],
        "acceptance_criteria": ["Renders form", "Submits data"]
    }
    
    builder.on_task_broadcast(task)
    
    # Since there is only one Builder, it must claim the task regardless of flag rate
    bus.publish.assert_called_with(
        "CLAIM",
        "builder_1",
        "proj_001",
        "test_task_1",
        payload=task
    )
    bus.publish.reset_mock()
    print("Builder should_claim correctly claimed the task in single-builder system.")
    
    # Test claim confirmed logic
    builder._call_gemini_with_retry = MagicMock(return_value={
        "app.py": "from flask import Flask",
        "requirements.txt": "flask"
    })
    
    builder.on_claim_confirmed(task)
    
    bus.publish.assert_called_with(
        "COMPLETE",
        "builder_1",
        "proj_001",
        "test_task_1",
        payload={
            "files": {
                "app.py": "from flask import Flask",
                "requirements.txt": "flask"
            },
            "task_type": "frontend",
            "low_confidence": True
        }
    )
    print("Builder on_claim_confirmed emitted COMPLETE with files.")
    
    # Test on flagged logic
    flag = {
        "project_id": "proj_001",
        "task_id": "test_task_1",
        "flag_details": [{"issue": "Missing validation"}]
    }
    
    builder._call_gemini_with_retry = MagicMock(return_value={
        "app.py": "from flask import Flask\n# Added validation",
        "requirements.txt": "flask"
    })
    
    builder.on_flagged(flag)
    
    bus.publish.assert_called_with(
        "COMPLETE",
        "builder_1",
        "proj_001",
        "test_task_1",
        payload={
            "files": {
                "app.py": "from flask import Flask\n# Added validation",
                "requirements.txt": "flask"
            },
            "revision": True,
            "task_type": "unknown"
        }
    )
    print("Builder on_flagged emitted COMPLETE with revised files.")

if __name__ == "__main__":
    test_builder_basic()
