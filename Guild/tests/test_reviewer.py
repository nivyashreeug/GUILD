import os
from unittest.mock import MagicMock
from agents.reviewer import ReviewerAgent

def test_reviewer_basic():
    bus = MagicMock()
    memory = MagicMock()
    memory.get_agent_profile.return_value = {}

    if not os.getenv("GEMINI_API_KEY"):
        os.environ["GEMINI_API_KEY"] = "dummy_key_for_test"

    reviewer = ReviewerAgent("reviewer_1", bus, memory)

    # Test complete message with issues
    task_with_issue = {
        "agent_id": "builder_1",
        "project_id": "proj_001",
        "task_id": "test_task_1",
        "payload": {
            "files": {
                "app.py": "from flask import Flask",
                "templates/index.jsx": "export default function App() {}"
            },
            "low_confidence": True
        }
    }

    # Mock reviewer finding an issue
    reviewer._call_gemini_with_retry = MagicMock(return_value={
        "flags": [
            {
                "issue": "Used React instead of Jinja2",
                "file": "templates/index.jsx",
                "suggested_fix": "Rewrite as standard HTML template",
                "severity": "CRITICAL"
            }
        ]
    })

    reviewer.on_task_complete(task_with_issue)

    # Assert it published a FLAG message
    bus.publish.assert_called_with(
        "FLAG",
        "reviewer_1",
        "proj_001",
        "test_task_1",
        payload={
            "flag_details": [
                {
                    "issue": "Used React instead of Jinja2",
                    "file": "templates/index.jsx",
                    "suggested_fix": "Rewrite as standard HTML template",
                    "severity": "CRITICAL"
                }
            ],
            "builder_id": "builder_1",
            "task_type": "unknown"
        }
    )
    print("Reviewer successfully emitted a FLAG message for CRITICAL issues.")

    # Test complete message with NO issues
    task_clean = {
        "agent_id": "builder_1",
        "project_id": "proj_001",
        "task_id": "test_task_2",
        "payload": {
            "files": {
                "app.py": "from flask import Flask",
                "templates/index.html": "<html></html>"
            },
            "low_confidence": False
        }
    }

    reviewer._call_gemini_with_retry = MagicMock(return_value={
        "flags": []
    })

    reviewer.on_task_complete(task_clean)

    # Assert it published an APPROVE message
    bus.publish.assert_called_with(
        "APPROVE",
        "reviewer_1",
        "proj_001",
        "test_task_2",
        payload={
            "files": {
                "app.py": "from flask import Flask",
                "templates/index.html": "<html></html>"
            },
            "warnings": [],
            "builder_id": "builder_1",
            "task_type": "unknown"
        }
    )
    print("Reviewer successfully emitted an APPROVE message for clean code.")

if __name__ == "__main__":
    test_reviewer_basic()
