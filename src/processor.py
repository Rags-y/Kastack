import json

from .utils import load_messages
from .classifier import classify_message
from .extractor import extract_item


def process_messages():

    df = load_messages(
        "data/messages.csv"
    )

    classifications = []
    tasks_events = []

    task_counter = 1
    event_counter = 1

    # Dataset is already chronological.
    # Sorting again makes the behavior explicit.
    df["timestamp"] = df["timestamp"].astype(str)

    df = df.sort_values(
        "timestamp"
    )

    for _, row in df.iterrows():

        message_id = row["message_id"]
        message = row["message"]
        sender = row["sender"]
        timestamp = row["timestamp"]

        # -----------------------------------------
        # Classification
        # -----------------------------------------

        prediction = classify_message(
            message
        )

        classifications.append({
            "message_id": message_id,
            "category": prediction["category"],
            "confidence": prediction["confidence"],
            "reason": prediction["reason"],
        })

        # -----------------------------------------
        # Task / Event extraction
        # -----------------------------------------

        item = extract_item(
            message_id=message_id,
            text=message,
            sender=sender,
            timestamp=timestamp,
        )

        if item is not None:

            if item["type"] == "task":

                item["item_id"] = (
                    f"TASK_{task_counter:03d}"
                )

                task_counter += 1

            else:

                item["item_id"] = (
                    f"EVENT_{event_counter:03d}"
                )

                event_counter += 1

            tasks_events.append(item)

    # -----------------------------------------
    # Save classification output
    # -----------------------------------------

    with open(
        "outputs/classifications.json",
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            classifications,
            file,
            indent=2,
            ensure_ascii=False
        )

    # -----------------------------------------
    # Save task/event output
    # -----------------------------------------

    with open(
        "outputs/tasks_events.json",
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            tasks_events,
            file,
            indent=2,
            ensure_ascii=False
        )

    print(
        f"Processed {len(df)} messages."
    )

    print(
        f"Tasks/events extracted: "
        f"{len(tasks_events)}"
    )

    print(
        f"Tasks: {task_counter - 1}"
    )

    print(
        f"Events: {event_counter - 1}"
    )


if __name__ == "__main__":
    process_messages()