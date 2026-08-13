import re

from .sensitive_detector import detect_sensitive


CATEGORY_RULES = {
    "action_required": {
        "keywords": [
            "please submit",
            "please send",
            "please review",
            "please complete",
            "please confirm",
            "please approve",
            "submit",
            "send",
            "review",
            "complete",
            "confirm",
            "approve",
            "deadline",
            "due by",
            "action required",
            "need you to",
            "can you",
            "could you",
            "please reply",
            "reply to",
            "required",
            "needs to be done",
        ],
        "weight": 3,
    },

    "personal_information": {
        "keywords": [
            # Family / relationships
            "my brother",
            "my sister",
            "my mother",
            "my father",
            "my family",
            "my wife",
            "my husband",
            "my son",
            "my daughter",
            "my parents",

            # Personal preferences
            "personal note",
            "my favourite",
            "my favorite",
            "i prefer",
            "i like",
            "i dislike",
            "my preferred",

            # Personal living/location context
            "i live",
            "my location",
            "my home",
            "near the central library",
            "where i live",

            # Personal profile information
            "my profile",
            "my birthday",
            "my date of birth",
            "i was born",
        ],
        "weight": 3,
    },

    "meeting_event": {
        "keywords": [
            "meeting",
            "interview",
            "appointment",
            "webinar",
            "conference",
            "event",
            "dinner",
            "lunch",
            "catch-up",
            "catch up",
            "scheduled",
            "happens on",
            "calendar",
            "join us",
            "seminar",
            "available for",
        ],
        "weight": 3,
    },

    "promotional": {
        "keywords": [
            "sale",
            "discount",
            "offer",
            "deal",
            "coupon",
            "promo",
            "promotion",
            "limited time",
            "save",
            "special price",
            "subscribe",
            "free trial",
            "cashback",
            "% off",
            "off today",
            "buy one get one",
        ],
        "weight": 3,
    },
}


def normalize_text(text):
    """
    Normalize text before keyword matching.
    """
    text = str(text).lower()

    text = re.sub(
        r"\s+",
        " ",
        text,
    ).strip()

    return text


def keyword_matches(text, keyword):
    """
    Check whether a keyword exists in normalized text.

    Phrases are matched directly.
    Single words use word boundaries.
    """

    if (
        keyword.startswith("%")
        or " " in keyword
        or "-" in keyword
    ):
        return keyword in text

    return bool(
        re.search(
            rf"\b{re.escape(keyword)}\b",
            text,
        )
    )


def classify_message(text):
    """
    Classify one message.

    Priority:
    1. Sensitive information
    2. Normal category rules
    3. General information fallback
    """

    text = normalize_text(text)

    # -------------------------------------------------
    # 1. Sensitive information has highest priority
    # -------------------------------------------------

    sensitive_findings = detect_sensitive(text)

    if sensitive_findings:

        types = sorted(
            set(
                finding["sensitivity_type"]
                for finding in sensitive_findings
            )
        )

        return {
            "category": "sensitive_information",
            "confidence": 0.95,
            "reason": (
                "Detected sensitive information: "
                + ", ".join(types)
                + "."
            ),
        }

    # -------------------------------------------------
    # 2. Normal category matching
    # -------------------------------------------------

    scores = {}
    matched_keywords = {}

    for category, rule in CATEGORY_RULES.items():

        matches = []

        for keyword in rule["keywords"]:

            if keyword_matches(text, keyword):
                matches.append(keyword)

        if matches:

            scores[category] = (
                len(matches) * rule["weight"]
            )

            matched_keywords[category] = matches

    # -------------------------------------------------
    # 3. No strong indicators
    # -------------------------------------------------

    if not scores:

        return {
            "category": "general_information",
            "confidence": 0.60,
            "reason": (
                "No strong category-specific "
                "indicators were detected."
            ),
        }

    # -------------------------------------------------
    # 4. Select strongest category
    # -------------------------------------------------

    best_category = max(
        scores,
        key=scores.get,
    )

    matches = matched_keywords[best_category]

    confidence = min(
        0.95,
        0.70 + (0.05 * len(matches)),
    )

    reason = (
        "Matched indicators: "
        + ", ".join(matches[:3])
        + "."
    )

    return {
        "category": best_category,
        "confidence": round(
            confidence,
            2,
        ),
        "reason": reason,
    }