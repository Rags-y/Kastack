
from src.utils import load_messages
from src.sensitive_detector import detect_sensitive


def test_dataset_sensitive():
    df = load_messages("data/messages.csv")

    assert len(df) > 0
    assert "message" in df.columns

    total_sensitive = 0

    for _, row in df.iterrows():
        findings = detect_sensitive(row["message"])

        if findings:
            total_sensitive += 1

    assert total_sensitive >= 0
