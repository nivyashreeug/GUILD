import os
from dotenv import load_dotenv
load_dotenv()

from unittest.mock import MagicMock
from agents.planner import PlannerAgent
from memory.queries import MemoryStore

def main():
    # Set up real API key
    if not os.getenv("GEMINI_API_KEY"):
        print("Error: GEMINI_API_KEY not found!")
        return

    bus = MagicMock()
    memory = MemoryStore()  # Connect to local SQLite to read seeded profiles

    planner = PlannerAgent("planner_inspector", bus, memory)
    
    prompt = "Build a task tracker where team members can create tasks, assign owners, and mark completion."
    print("Asking Planner to plan project...")
    
    # Mock bus publish to capture broadcasted tasks
    tasks = []
    def mock_publish(msg_type, agent_id, project_id, task_id, payload):
        if msg_type == "BROADCAST":
            tasks.append(payload)
            
    bus.publish = mock_publish
    
    planner.plan_project("inspector_proj", prompt)
    
    print("\n--- Planner Output Tasks ---")
    for t in tasks:
        print(f"Task ID: {t.get('task_id')}")
        print(f"Description: {t.get('description')}")
        print(f"Required Capability: {t.get('required_capability')}")
        print(f"Dependencies: {t.get('dependencies')}")
        print(f"Acceptance Criteria: {t.get('acceptance_criteria')}")
        print("-" * 30)

if __name__ == "__main__":
    main()
