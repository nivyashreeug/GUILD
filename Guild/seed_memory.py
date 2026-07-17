import time
import os
from memory.schema import DEFAULT_DB_PATH
from memory.queries import MemoryStore

def seed():
    print("Seeding Guild Memory with historical performance data...")
    if os.path.exists(DEFAULT_DB_PATH):
        try:
            os.remove(DEFAULT_DB_PATH)
            print("Cleaned up existing database.")
        except Exception as e:
            print(f"Could not remove database file: {e}")
            
    memory = MemoryStore()
    
    project_id = "seed_project"
    
    # 1 Approved for api
    memory.record_observation(
        project_id=project_id,
        agent_id="builder_1",
        task_type="api",
        task_description="Build a simple status endpoint",
        result="APPROVED",
        flag_count=0
    )
    
    # 5 Flagged for api
    for i in range(5):
        memory.record_observation(
            project_id=project_id,
            agent_id="builder_1",
            task_type="api",
            task_description=f"Build task creation endpoint {i+1}",
            result="FLAGGED",
            flag_count=2,
            flag_details=[
                {"issue": "Missing input validation on task creation endpoint", "severity": "CRITICAL"},
                {"issue": "Missing error handling", "severity": "WARNING"}
            ]
        )
        
    # Let's add some good history for "frontend" to show it's capable elsewhere
    for i in range(3):
        memory.record_observation(
            project_id=project_id,
            agent_id="builder_1",
            task_type="frontend",
            task_description=f"Build static page template {i+1}",
            result="APPROVED",
            flag_count=0
        )

    # Let's add some good history for "database" to show it's capable elsewhere
    for i in range(3):
        memory.record_observation(
            project_id=project_id,
            agent_id="builder_1",
            task_type="database",
            task_description=f"Setup database schema {i+1}",
            result="APPROVED",
            flag_count=0
        )
        
    print("Seeding complete!")
    
    # Verify
    profiles = memory.get_all_profiles()
    for p in profiles:
        print(f"Profile: {p['agent_id']} | Task: {p['task_type']} | Success: {p['success_rate']*100:.1f}% | Flag: {p['flag_rate']*100:.1f}% | Confidence: {p['confidence']}")

def clear_db():
    print("Clearing Guild Memory database...")
    if os.path.exists(DEFAULT_DB_PATH):
        try:
            os.remove(DEFAULT_DB_PATH)
            print("Database cleared successfully.")
        except Exception as e:
            print(f"Could not remove database file: {e}")
    else:
        print("No database file found to clear.")

if __name__ == "__main__":
    import sys
    if "--clear" in sys.argv:
        clear_db()
    else:
        seed()
