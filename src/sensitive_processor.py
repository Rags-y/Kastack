import re
import json

from .utils import load_messages
from .sensitive_detector import detect_sensitive


PATTERNS = {

    "otp": [
        re.compile(
            r"(\b(?:otp|one[- ]time password)"
            r"\s*(?:is|:)?\s*)"
            r"(\d{4,8})",
            re.IGNORECASE,
        ),
    ],

    "credit_card": [
        re.compile(
            r"\b(?:\d[ -]*?){13,19}\b"
        ),
    ],

    "bank_account": [
        re.compile(
            r"\b(?:account|a/c)"
            r"\s*(?:number|no\.?)?"
            r"\s*(?:is|:)?\s*"
            r"(\d{8,18})",
            re.IGNORECASE,
        ),
    ],

    "token": [
        re.compile(
            r"(\b(?:token|api[- ]key|"
            r"access[- ]token)"
            r"\s*(?:is|:)?\s*)"
            r"([A-Za-z0-9_\-]{8,})",
            re.IGNORECASE,
        ),
    ],

    "password": [
        re.compile(
            r"(\bpassword"
            r"\s*(?:is|:)?\s*)"
            r"(\S+)",
            re.IGNORECASE,
        ),
    ],

    "address": [
        re.compile(
            r"(\b(?:home|private|"
            r"residential)\s+address"
            r"\s*(?:is|:)?\s*)"
            r"(.+?)(?=[.!?]|$)",
            re.IGNORECASE,
        ),
    ],
}


MASKS = {
    "otp": "******",
    "credit_card": "****-****-****-****",
    "bank_account": "************",
    "token": "********",
    "password": "********",
    "address": "[REDACTED ADDRESS]",
}


def mask_message(text, sensitivity_type):
    """
    Mask sensitive values without exposing the original value.
    """

    masked = str(text)

    patterns = PATTERNS.get(
        sensitivity_type,
        []
    )

    replacement = MASKS.get(
        sensitivity_type,
        "[REDACTED]"
    )

    for pattern in patterns:

        if sensitivity_type in {
            "otp",
            "token",
            "password",
            "bank_account",
        }:

            masked = pattern.sub(
                lambda match:
                    (
                        match.group(1)
                        + replacement
                    )
                    if match.lastindex
                    and match.lastindex >= 2
                    else replacement,
                masked,
            )

        else:

            masked = pattern.sub(
                lambda match:
                    (
                        match.group(1)
                        + replacement
                    )
                    if match.lastindex
                    else replacement,
                masked,
            )

    return masked

def get_recommended_action(
    sensitivity_type,
    risk
):
    """
    Determine the safest handling recommendation
    based on the detected sensitive information.
    """

    if sensitivity_type in {
        "otp",
        "password",
        "token",
        "credit_card",
        "bank_account",
    }:
        return "do_not_store"

    if sensitivity_type == "address":
        return "safe_to_process_locally"

    if risk == "high":
        return "do_not_send_to_external_service"

    return "ask_for_confirmation"
def process_sensitive_messages():

    df = load_messages(
        "data/messages.csv"
    )

    results = []

    for _, row in df.iterrows():

        message_id = row["message_id"]
        message = row["message"]

        findings = detect_sensitive(
            message
        )

        if not findings:
            continue

        # A message may contain more than one
        # sensitive type.
        seen_types = set()

        for finding in findings:

            sensitivity_type = (
                finding["sensitivity_type"]
            )

            if sensitivity_type in seen_types:
                continue

            seen_types.add(
                sensitivity_type
            )

            masked = mask_message(
                message,
                sensitivity_type
            )

            results.append({
                "message_id": message_id,

                "sensitivity_type":
                    sensitivity_type,

                "risk":
                    finding["risk"],

                "masked_text":
                    masked,

                "recommended_action":
    get_recommended_action(
        sensitivity_type,
        finding["risk"]
    ),
            })

    with open(
        "outputs/sensitive_messages.json",
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            results,
            file,
            indent=2,
            ensure_ascii=False
        )

    print(
        "Sensitive messages processed:",
        len(results)
    )


if __name__ == "__main__":
    process_sensitive_messages()