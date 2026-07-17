from unittest.mock import MagicMock
from agents.observer import ObserverAgent

def test_observer_basic():
    bus = MagicMock()
    memory = MagicMock()
    
    observer = ObserverAgent("observer_1", bus, memory)
    
    # Simulate Reviewer emitting a FLAG message
    flag_msg = {
        "project_id": "proj_001",
        "task_id": "task_1",
        "payload": {
            "builder_id": "builder_1",
            "task_type": "frontend",
            "flag_details": [{"issue": "Wrong framework"}]
        }
    }
    
    observer.on_flagged(flag_msg)
    
    memory.record_observation.assert_called_with(
        project_id="proj_001",
        agent_id="builder_1",
        task_type="frontend",
        task_description="Task task_1",
        result="FLAGGED",
        flag_count=1,
        flag_details=[{"issue": "Wrong framework"}]
    )
    print("Observer successfully recorded FLAGGED observation.")
    
    # Simulate Reviewer emitting an APPROVE message
    approve_msg = {
        "project_id": "proj_001",
        "task_id": "task_2",
        "payload": {
            "builder_id": "builder_1",
            "task_type": "frontend",
            "files": {"app.py": "code"}
        }
    }
    
    observer.on_approved(approve_msg)
    
    memory.record_observation.assert_called_with(
        project_id="proj_001",
        agent_id="builder_1",
        task_type="frontend",
        task_description="Task task_2",
        result="APPROVED",
        flag_count=0,
        flag_details=[]
    )
    print("Observer successfully recorded APPROVED observation.")

if __name__ == "__main__":
    test_observer_basic()
