import os
import json
from unittest.mock import MagicMock
from agents.builder import BuilderAgent

from dotenv import load_dotenv
load_dotenv()

def test_builder_real():
    # Mock message bus and memory store
    bus = MagicMock()
    memory = MagicMock()
    memory.get_agent_profile.return_value = {}

    # Assumes GEMINI_API_KEY is available in the environment
    if not os.getenv("GEMINI_API_KEY"):
        print("Skipping real test because GEMINI_API_KEY is not set.")
        return

    builder = BuilderAgent("builder_1", bus, memory)
    
    task = {
        "task_id": "test_real_1",
        "project_id": "proj_001",
        "description": "Create a simple login page with a username and password field.",
        "required_capability": "frontend",
        "dependencies": [],
        "acceptance_criteria": ["Renders form", "Returns HTML"]
    }
    
    print("Sending real call to Gemini...")
    output = builder.generate_code(task)
    
    print("Received output:")
    for filename, content in output.items():
        print(f"=== {filename} ===")
        print(content[:100] + "..." if len(content) > 100 else content)
    
    assert isinstance(output, dict), "Output should be a dictionary"
    assert len(output) > 0, "Output should not be empty"
    print("Real Gemini call test passed!")

if __name__ == "__main__":
    test_builder_real()
