from typing import Any, Dict

class ObserverAgent:
    def __init__(self, agent_id: str, message_bus: Any, memory_store: Any):
        self.agent_id = agent_id
        self.bus = message_bus
        self.memory = memory_store

    def on_flagged(self, flag_msg: Dict[str, Any]):
        """Called when Reviewer flags an output."""
        payload = flag_msg.get("payload", {})
        builder_id = payload.get("builder_id")
        task_type = payload.get("task_type")
        flag_details = payload.get("flag_details", [])
        
        if not builder_id or not task_type:
            print(f"[{self.agent_id}] WARNING: Missing builder_id or task_type in FLAG message.")
            return

        print(f"[{self.agent_id}] Recording FLAGGED observation for {builder_id} on {task_type}")
        self.memory.record_observation(
            project_id=flag_msg.get("project_id"),
            agent_id=builder_id,
            task_type=task_type,
            task_description=f"Task {flag_msg.get('task_id')}",
            result="FLAGGED",
            flag_count=len(flag_details),
            flag_details=flag_details
        )

    def on_approved(self, approve_msg: Dict[str, Any]):
        """Called when Reviewer approves an output."""
        payload = approve_msg.get("payload", {})
        builder_id = payload.get("builder_id")
        task_type = payload.get("task_type")
        
        if not builder_id or not task_type:
            print(f"[{self.agent_id}] WARNING: Missing builder_id or task_type in APPROVE message.")
            return
            
        print(f"[{self.agent_id}] Recording APPROVED observation for {builder_id} on {task_type}")
        self.memory.record_observation(
            project_id=approve_msg.get("project_id"),
            agent_id=builder_id,
            task_type=task_type,
            task_description=f"Task {approve_msg.get('task_id')}",
            result="APPROVED",
            flag_count=0,
            flag_details=[]
        )
