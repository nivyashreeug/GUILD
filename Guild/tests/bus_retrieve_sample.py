"""Retrieve and filter message bus messages."""

from bus.message_bus import MessageBus


def main() -> None:
    bus = MessageBus()
    bus.subscribe("reviewer", ["COMPLETE", "FLAG", "APPROVE"])

    all_msgs = bus.get_all_messages()
    if not all_msgs:
        print("No messages in bus log. Run tests/bus_publish_sample.py first.")
        return

    since = all_msgs[0]["timestamp"]
    filtered = bus.get_messages("reviewer", since=since, msg_types=["COMPLETE", "FLAG"])
    print(f"Reviewer messages since {since} (COMPLETE/FLAG): {len(filtered)}")
    for msg in filtered:
        print(f"  {msg['timestamp']} {msg['type']} task={msg['task_id']}")

    typed = bus.get_all_messages(msg_types=["BROADCAST", "CLAIM"])
    print(f"\nAll BROADCAST/CLAIM messages: {len(typed)}")
    for msg in typed:
        print(f"  {msg['type']} from {msg['agent_id']}")


if __name__ == "__main__":
    main()
