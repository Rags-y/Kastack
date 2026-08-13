
from src.classifier import classify_message


def test_classifier():
    test_messages = [
        "Please submit the report by Friday.",
        "The team meeting is tomorrow at 3 PM.",
        "Get 50% off this weekend!",
        "My home address is needed for delivery.",
        "Your OTP is 123456.",
        "The project documentation explains the new workflow.",
    ]

    for message in test_messages:
        result = classify_message(message)

        assert isinstance(result, dict)
        assert "category" in result
        assert "confidence" in result
        assert "reason" in result
