"""Publish sample messages to the Guild message bus."""

from bus.message_bus import MessageBus

SAMPLES = [
    ("BROADCAST", "planner", "proj_demo", None, {"tasks": 3}),
    ("CLAIM", "builder", "proj_demo", "task_001", {"task_type": "api"}),
    ("COMPLETE", "builder", "proj_demo", "task_001", {"files": ["app.py"]}),
    ("FLAG", "reviewer", "proj_demo", "task_001", {"severity": "CRITICAL"}),
    ("APPROVE", "reviewer", "proj_demo", "task_002", {"status": "ok"}),
]


def main() -> None:
    bus = MessageBus()
    for msg_type, agent_id, project_id, task_id, payload in SAMPLES:
        msg = bus.publish(msg_type, agent_id, project_id, task_id, payload)
        print(f"published {msg['type']} @ {msg['timestamp']}")


if __name__ == "__main__":
    main()
