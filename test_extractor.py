
from datetime import datetime

from src.extractor import extract_item


def test_extractor():
    tests = [
        ("MSG_TEST_001", "Please submit the report by Friday.", "Raghav"),
        ("MSG_TEST_002", "The team meeting is tomorrow at 3 PM.", "Meera"),
        ("MSG_TEST_003", "Please review the document soon.", "Kabir"),
        ("MSG_TEST_004", "Interview with Arjun on September 10 at 10 AM.", "Aarav"),
    ]

    reference_date = datetime(2026, 9, 1, 8, 0)

    for message_id, message, sender in tests:
        result = extract_item(
            message_id,
            message,
            sender,
            reference_date,
        )

        assert isinstance(result, dict)
