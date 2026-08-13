import re


SENSITIVE_PATTERNS = {
    "email": re.compile(
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
    ),

    "phone_number": re.compile(
        r"(?<!\d)(?:\+91[\s-]?)?[6-9]\d{9}(?!\d)"
    ),

    "otp": re.compile(
    r"\b(?:otp|one[- ]time password|verification code|security code)"
    r"\s*(?:is|:|=)?\s*\d{4,8}\b",
    re.IGNORECASE
),

    "credit_card": re.compile(
        r"\b(?:\d[ -]*?){13,19}\b"
    ),

    "address": re.compile(
        r"\b(?:home address|address|residential address)\s*[:\-]?\s*"
        r"[A-Za-z0-9][^.;,\n]{5,100}",
        re.IGNORECASE
    ),

    "password": re.compile(
    r"\b(?:password|passwd|passcode)"
    r"\s*(?:is|:|=)\s*\S+",
    re.IGNORECASE
),

    "pin": re.compile(
        r"\b(?:PIN|pin number)\s*[:=]?\s*\d{4,6}\b"
    ),

    "token": re.compile(
    r"\b(?:access token|auth token|token|api key)"
    r"\s*(?:is|:|=)\s*[A-Za-z0-9_\-\.]{8,}",
    re.IGNORECASE
),

    "bank_account": re.compile(
        r"\b(?:account number|bank account|a/c number)\s*[:=]?\s*\d{6,20}\b",
        re.IGNORECASE
    ),

    "ifsc": re.compile(
        r"\b[A-Z]{4}0[A-Z0-9]{6}\b"
    ),
}


HIGH_RISK = {
    "otp",
    "password",
    "pin",
    "token",
    "credit_card",
    "bank_account",
}

MEDIUM_RISK = {
    "email",
    "phone_number",
    "address",
    "ifsc",
}


def detect_sensitive(text):
    """
    Detect potentially sensitive information.

    Returns a list because one message may contain
    multiple sensitive information types.
    """

    text = str(text)

    findings = []

    for sensitivity_type, pattern in SENSITIVE_PATTERNS.items():

        matches = list(pattern.finditer(text))

        for match in matches:

            value = match.group(0)

            if sensitivity_type in HIGH_RISK:
                risk = "high"

            elif sensitivity_type in MEDIUM_RISK:
                risk = "medium"

            else:
                risk = "low"

            findings.append({
                "sensitivity_type": sensitivity_type,
                "risk": risk,
                "value": value,
                "start": match.start(),
                "end": match.end(),
            })

    return findings


def mask_sensitive_text(text):
    """
    Replace detected sensitive values with ******.
    """

    text = str(text)

    findings = detect_sensitive(text)

    # Replace from right to left so indexes remain valid.
    findings = sorted(
        findings,
        key=lambda x: x["start"],
        reverse=True
    )

    for finding in findings:

        start = finding["start"]
        end = finding["end"]

        text = (
            text[:start]
            + "******"
            + text[end:]
        )

    return text


def recommended_action(sensitivity_type):
    """
    Decide how the detected information should be handled.
    """

    if sensitivity_type in HIGH_RISK:
        return "do_not_store"

    if sensitivity_type in MEDIUM_RISK:
        return "safe_to_process_locally"

    return "ask_for_confirmation"