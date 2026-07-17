import os
import time
from typing import Any, Dict
from dotenv import load_dotenv

from bus.message_bus import MessageBus
from memory.queries import MemoryStore

from agents.planner import PlannerAgent
from agents.builder import BuilderAgent
from agents.reviewer import ReviewerAgent
from agents.observer import ObserverAgent
from agents.packager import PackagerAgent

load_dotenv()

def main():
    print("Starting Guild Orchestrator...")
    
    bus = MessageBus()
    memory = MemoryStore()
    
    # Initialize agents
    planner = PlannerAgent("planner_1", bus, memory)
    builder = BuilderAgent("builder_1", bus, memory)
    reviewer = ReviewerAgent("reviewer_1", bus, memory)
    observer = ObserverAgent("observer_1", bus, memory)
    packager = PackagerAgent("packager_1", bus, memory)
    
    import sys
    if len(sys.argv) > 1:
        prompt = sys.argv[1]
        print(f"App Description (arg): {prompt}")
    else:
        prompt = input("App Description: ")
        
    if prompt.lower() in ['exit', 'quit', '']:
        return
        
    project_id = "project_" + str(int(time.time()))
    print(f"\n[Orchestrator] Kicking off project {project_id}...")
    
    from datetime import datetime, timezone
    # Capture timestamp before project kickoff so we ignore older runs
    last_timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    
    # Trigger the Planner directly to start the chain
    planner.plan_project(project_id, prompt)
    
    task_tracker = {}
    print("\n[Orchestrator] Entering event loop. Press Ctrl+C to stop.")
    
    try:
        while True:
            # Poll for all new messages globally
            messages = bus.get_all_messages(since=last_timestamp, limit=50)
            
            if messages:
                for msg in messages:
                    last_timestamp = msg["timestamp"]
                    msg_type = msg["type"]
                    task_id = msg.get("task_id")
                    
                    # Create a flattened version of the message so payload fields are accessible at top level
                    flat_msg = dict(msg)
                    payload = msg.get("payload", {})
                    if isinstance(payload, dict):
                        flat_msg.update(payload)
                    
                    if msg_type == "BROADCAST":
                        if task_id and task_id not in task_tracker:
                            task_tracker[task_id] = {
                                "status": "broadcasted",
                                "last_update": time.time(),
                                "payload": payload,
                                "timeouts": 0
                            }
                        print(f"\n[Orchestrator] Task {task_id} broadcasted. Notifying builder...")
                        try:
                            builder.on_task_broadcast(flat_msg)
                        except Exception as e:
                            print(f"\n⚠️ [Orchestrator] ERROR: Builder failed on task broadcast notify for task {task_id}: {e}")
                        
                    elif msg_type == "CLAIM":
                        if task_id in task_tracker:
                            task_tracker[task_id]["status"] = "claimed"
                            task_tracker[task_id]["last_update"] = time.time()
                        print(f"\n[Orchestrator] Claim received from {flat_msg.get('agent_id')} for task {task_id}. Confirming...")
                        try:
                            # Stagger delay to protect against Gemini rate limits
                            print("[Orchestrator] Rate limit buffer: sleeping 6s before confirming claim...")
                            time.sleep(6)
                            builder.on_claim_confirmed(flat_msg)
                        except Exception as e:
                            print(f"\n⚠️ [Orchestrator] ERROR: Builder failed on claim confirmation for task {task_id}: {e}")
                            if task_id in task_tracker:
                                task_tracker[task_id]["timeouts"] += 1
                                if task_tracker[task_id]["timeouts"] >= 2:
                                    print(f"\n🚨 [Orchestrator] FATAL: Task {task_id} failed on claim confirmation {task_tracker[task_id]['timeouts']} times. Aborting orchestration.")
                                    raise RuntimeError(f"Swarm halted due to repeated failures on task {task_id}.") from e
                                else:
                                    print(f"[Orchestrator] Strike {task_tracker[task_id]['timeouts']}/2: Resetting and re-broadcasting task {task_id}...")
                                    task_tracker[task_id]["status"] = "broadcasted"
                                    task_tracker[task_id]["last_update"] = time.time()
                                    bus.publish("BROADCAST", "planner_1", project_id, task_id, payload=task_tracker[task_id]["payload"])
                        
                    elif msg_type == "COMPLETE":
                        if task_id in task_tracker:
                            task_tracker[task_id]["status"] = "completed"
                            task_tracker[task_id]["last_update"] = time.time()
                        print(f"\n[Orchestrator] Task {task_id} completed. Requesting review...")
                        try:
                            # Stagger delay to protect against Gemini rate limits
                            print("[Orchestrator] Rate limit buffer: sleeping 6s before starting review...")
                            time.sleep(6)
                            reviewer.on_task_complete(flat_msg)
                        except Exception as e:
                            print(f"\n⚠️ [Orchestrator] ERROR: Reviewer failed on task {task_id}: {e}")
                        
                    elif msg_type == "FLAG":
                        if task_id in task_tracker:
                            # Reset status to claimed/in-progress
                            task_tracker[task_id]["status"] = "claimed"
                            task_tracker[task_id]["last_update"] = time.time()
                        print(f"\n[Orchestrator] Task {task_id} flagged by reviewer. Requesting revision...")
                        try:
                            observer.on_flagged(flat_msg)
                        except Exception as e:
                            print(f"\n⚠️ [Orchestrator] ERROR: Observer failed to record flag for task {task_id}: {e}")
                        if payload.get("builder_id") == builder.agent_id:
                            try:
                                # Stagger delay to protect against Gemini rate limits
                                print("[Orchestrator] Rate limit buffer: sleeping 6s before starting revision...")
                                time.sleep(6)
                                builder.on_flagged(flat_msg)
                            except Exception as e:
                                print(f"\n⚠️ [Orchestrator] ERROR: Builder failed on flag revision for task {task_id}: {e}")
                            
                    elif msg_type == "APPROVE":
                        if task_id in task_tracker:
                            task_tracker[task_id]["status"] = "approved"
                            task_tracker[task_id]["last_update"] = time.time()
                        print(f"\n[Orchestrator] Task {task_id} approved. Deploying...")
                        try:
                            observer.on_approved(flat_msg)
                        except Exception as e:
                            print(f"\n⚠️ [Orchestrator] ERROR: Observer failed to record approval for task {task_id}: {e}")
                        try:
                            packager.on_approved(flat_msg)
                        except Exception as e:
                            print(f"\n⚠️ [Orchestrator] ERROR: Packager failed on task approval for task {task_id}: {e}")

            # Periodically check for timeouts and escalations
            now = time.time()
            for task_id, info in list(task_tracker.items()):
                status = info["status"]
                last_update = info["last_update"]
                elapsed = now - last_update
                
                if status == "broadcasted" and elapsed > 30:
                    print(f"\n[Orchestrator] Escalation: Task {task_id} unclaimed for {elapsed:.1f}s. Re-broadcasting...")
                    info["last_update"] = now
                    bus.publish("BROADCAST", "planner_1", project_id, task_id, payload=info["payload"])
                    
                elif status == "claimed" and elapsed > 120:
                    info["timeouts"] += 1
                    print(f"\n[Orchestrator] Timeout: Task {task_id} has been claimed/in-progress for {elapsed:.1f}s (Strike {info['timeouts']}/2).")
                    if info["timeouts"] >= 2:
                        print(f"\n🚨 [Orchestrator] FATAL: Task {task_id} timed out/stalled {info['timeouts']} times. Aborting orchestration.")
                        raise RuntimeError(f"Swarm halted due to repeated timeouts/stalls on task {task_id}.")
                    else:
                        print(f"[Orchestrator] Re-broadcasting task {task_id} to trigger retry...")
                        info["status"] = "broadcasted"
                        info["last_update"] = now
                        bus.publish("BROADCAST", "planner_1", project_id, task_id, payload=info["payload"])
                        
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\n[Orchestrator] Shutting down.")

if __name__ == "__main__":
    import sys
    try:
        main()
    except Exception as e:
        print(f"\n🚨 [Orchestrator] FATAL ERROR: Swarm execution halted. Reason: {e}")
        sys.exit(1)
