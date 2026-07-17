import os
import json
from unittest.mock import MagicMock
from agents.reviewer import ReviewerAgent
from dotenv import load_dotenv

load_dotenv()

def test_reviewer_real():
    bus = MagicMock()
    memory = MagicMock()
    memory.get_agent_profile.return_value = {}

    if not os.getenv("GEMINI_API_KEY"):
        print("Skipping real test because GEMINI_API_KEY is not set.")
        return

    reviewer = ReviewerAgent("reviewer_1", bus, memory)

    # We will simulate a COMPLETE message containing a .jsx file
    task_with_issue = {
        "agent_id": "builder_1",
        "project_id": "proj_001",
        "task_id": "test_task_1",
        "payload": {
            "files": {
                "app.py": "from flask import Flask\napp = Flask(__name__)\n\n@app.route('/')\ndef index():\n    return 'Hello'\n",
                "templates/index.jsx": "import React from 'react';\nexport default function App() {\n  return <h1>Hello World</h1>;\n}"
            },
            "low_confidence": True
        }
    }

    print("Sending real call to Gemini for Reviewer...")
    
    # We call the internal _review_code directly to easily capture its return value
    # but let's just trigger on_task_complete and check what it publishes.
    # We can patch or just inspect bus.publish calls
    
    reviewer.on_task_complete(task_with_issue)
    
    published_args = bus.publish.call_args
    if published_args:
        msg_type = published_args[0][0]
        payload = published_args[1].get('payload', {})
        print(f"Reviewer published: {msg_type}")
        print("Payload:", json.dumps(payload, indent=2))
        
        if msg_type == "FLAG":
            flags = payload.get("flag_details", [])
            has_critical = any(f.get("severity") == "CRITICAL" for f in flags)
            assert has_critical, "Expected at least one CRITICAL flag for the .jsx file"
            print("Real Reviewer test passed! It correctly flagged the .jsx file as CRITICAL.")
        else:
            print("ERROR: Reviewer did not flag the .jsx file.")
    else:
        print("ERROR: Reviewer did not publish anything.")

if __name__ == "__main__":
    test_reviewer_real()
