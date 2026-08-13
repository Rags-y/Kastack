
from src.utils import load_messages


def test_personal_patterns():
    df = load_messages("data/messages.csv")

    assert len(df) > 0
    assert "message" in df.columns

    patterns = [
        "my birthday",
        "my family",
        "my sister",
        "my brother",
        "my parents",
        "i am traveling",
        "i'm traveling",
        "i will travel",
        "i'm working",
        "i am working",
        "my hobby",
        "my favorite",
        "i like",
        "i dislike",
        "my vacation",
        "my holiday",
    ]

    counts = {}

    for pattern in patterns:
        count = sum(
            pattern.lower() in str(message).lower()
            for message in df["message"]
        )

        if count:
            counts[pattern] = count

    assert isinstance(counts, dict)
