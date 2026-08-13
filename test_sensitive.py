
from src.sensitive_detector import (
    detect_sensitive,
    mask_sensitive_text,
    recommended_action,
)


def test_sensitive_detection():
    text = (
        "Your OTP is 123456 and your email is "
        "example@example.com."
    )

    findings = detect_sensitive(text)

    assert isinstance(findings, list)
    assert len(findings) > 0

    masked = mask_sensitive_text(text)

    assert isinstance(masked, str)
    assert masked != text

    for finding in findings:
        assert "sensitivity_type" in finding
        assert "risk" in finding
        assert recommended_action(
            finding["sensitivity_type"]
        )
