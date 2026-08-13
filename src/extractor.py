import re
import dateparser


TASK_KEYWORDS = [
    "submit",
    "send",
    "review",
    "complete",
    "finish",
    "prepare",
    "approve",
    "confirm",
    "upload",
    "fill",
    "register",
    "reply",
    "respond",
]


EVENT_KEYWORDS = [
    "meeting",
    "call",
    "interview",
    "appointment",
    "webinar",
    "conference",
    "dinner",
    "lunch",
    "event",
    "catch-up",
    "catch up",
]


HIGH_PRIORITY_WORDS = [
    "urgent",
    "asap",
    "immediately",
    "critical",
]


LOW_PRIORITY_WORDS = [
    "optional",
    "whenever",
    "no rush",
]


def normalize_text(text):
    return re.sub(
        r"\s+",
        " ",
        str(text)
    ).strip()


def detect_type(text):

    lower = text.lower()

    has_task = any(
        keyword in lower
        for keyword in TASK_KEYWORDS
    )

    has_event = any(
        keyword in lower
        for keyword in EVENT_KEYWORDS
    )

    if has_task:
        return "task"

    if has_event:
        return "event"

    return None


def extract_date(text, reference_date=None):
    """
    Extract an explicitly stated or relative date.

    reference_date should be the message timestamp.
    Missing/ambiguous dates return None.
    """

    if reference_date is None:
        return None

    text = str(text)

    # Make sure reference_date is a datetime object.
    if isinstance(reference_date, str):
        reference_date = dateparser.parse(
            reference_date
        )

    if reference_date is None:
        return None

    lower = text.lower()

    # -----------------------------------------
    # Relative dates
    # -----------------------------------------

    if re.search(r"\btomorrow\b", lower):
        from datetime import timedelta

        return (
            reference_date + timedelta(days=1)
        ).strftime("%Y-%m-%d")

    if re.search(r"\btoday\b", lower):
        return reference_date.strftime(
            "%Y-%m-%d"
        )

    # -----------------------------------------
    # Explicit ISO date
    # -----------------------------------------

    match = re.search(
        r"\b(20\d{2}-\d{2}-\d{2})\b",
        text
    )

    if match:
        return match.group(1)

    # -----------------------------------------
    # Explicit numeric date
    # -----------------------------------------

    match = re.search(
        r"\b(\d{1,2}/\d{1,2}/20\d{2})\b",
        text
    )

    if match:

        parsed = dateparser.parse(
            match.group(1),
            settings={
                "DATE_ORDER": "DMY"
            }
        )

        if parsed:
            return parsed.strftime(
                "%Y-%m-%d"
            )

    # -----------------------------------------
    # Month + day
    # Example: September 10
    # -----------------------------------------

    match = re.search(
        r"\b("
        r"January|February|March|April|May|June|"
        r"July|August|September|October|November|December"
        r")\s+"
        r"(\d{1,2})"
        r"(?:st|nd|rd|th)?\b",
        text,
        re.IGNORECASE
    )

    if match:

        date_text = match.group(0)

        parsed = dateparser.parse(
            date_text,
            settings={
                "PREFER_DATES_FROM": "future",
                "RELATIVE_BASE": reference_date,
            }
        )

        if parsed:
            return parsed.strftime(
                "%Y-%m-%d"
            )

    # -----------------------------------------
    # Weekday
    # Example: Friday
    # -----------------------------------------

    weekdays = {
        "monday": 0,
        "tuesday": 1,
        "wednesday": 2,
        "thursday": 3,
        "friday": 4,
        "saturday": 5,
        "sunday": 6,
    }

    for weekday, target_day in weekdays.items():

        if re.search(
            rf"\b{weekday}\b",
            lower
        ):

            from datetime import timedelta

            current_day = reference_date.weekday()

            days_ahead = (
                target_day - current_day
            ) % 7

            # If the same weekday is mentioned,
            # interpret it as the next occurrence
            # only when the text indicates a future
            # deadline/event.
            if days_ahead == 0:
                days_ahead = 7

            result = (
                reference_date
                + timedelta(days=days_ahead)
            )

            return result.strftime(
                "%Y-%m-%d"
            )

    # -----------------------------------------
    # No reliable date found
    # -----------------------------------------

    return None

def extract_time(text):
    """
    Extract explicit clock times.

    Supports:
    - 3 PM
    - 3:30 PM
    - 15:00
    - 09:30
    """

    patterns = [
        r"\b\d{1,2}:\d{2}\s*(?:AM|PM|am|pm)\b",
        r"\b\d{1,2}\s*(?:AM|PM|am|pm)\b",
        r"\b(?:[01]\d|2[0-3]):[0-5]\d\b",
    ]

    for pattern in patterns:

        match = re.search(
            pattern,
            text
        )

        if match:
            return match.group(0)

    return None


def extract_person(text):
    """
    Extract an explicitly named person when the
    wording gives enough evidence.

    Returns None when a person cannot be identified
    confidently.
    """

    patterns = [
        r"\bwith\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)\b",

        r"\bfrom\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)\b",

        r"\bfor\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)\b",

        r"\bwith\s+my\s+([A-Z][a-z]+)\b",

        r"\bmeeting\s+with\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)\b",

        r"\bcall\s+with\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)\b",

        r"\binterview\s+with\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)\b",
    ]

    for pattern in patterns:

        match = re.search(
            pattern,
            text
        )

        if match:
            return match.group(1)

    return None

def determine_priority(text):

    lower = text.lower()

    if any(
        word in lower
        for word in HIGH_PRIORITY_WORDS
    ):
        return "high"

    if any(
        word in lower
        for word in LOW_PRIORITY_WORDS
    ):
        return "low"

    return "medium"


def build_title(text, item_type):

    clean = normalize_text(text)

    if item_type == "task":

        patterns = [
            r"\bsubmit\s+(?:the\s+)?(.+?)(?:\s+by\s+|\s+before\s+|\s+on\s+|[.!?,]|$)",
            r"\bsend\s+(?:the\s+)?(.+?)(?:\s+by\s+|\s+before\s+|\s+on\s+|[.!?,]|$)",
            r"\breview\s+(?:the\s+)?(.+?)(?:\s+by\s+|\s+before\s+|\s+on\s+|[.!?,]|$)",
            r"\bcomplete\s+(?:the\s+)?(.+?)(?:\s+by\s+|\s+before\s+|\s+on\s+|[.!?,]|$)",
            r"\bprepare\s+(?:the\s+)?(.+?)(?:\s+by\s+|\s+before\s+|\s+on\s+|[.!?,]|$)",
            r"\bconfirm\s+(?:the\s+)?(.+?)(?:\s+by\s+|\s+before\s+|\s+on\s+|[.!?,]|$)",
            r"\bapprove\s+(?:the\s+)?(.+?)(?:\s+by\s+|\s+before\s+|\s+on\s+|[.!?,]|$)",
        ]

    else:

        patterns = [
            r"\b(team\s+)?meeting\b",
            r"\binterview\b",
            r"\bappointment\b",
            r"\bwebinar\b",
            r"\bconference\b",
            r"\bdinner\b",
            r"\blunch\b",
            r"\bcall\b",
            r"\bcatch[- ]up\b",
            r"\bevent\b",
        ]

    for pattern in patterns:

        match = re.search(
            pattern,
            clean,
            re.IGNORECASE
        )

        if not match:
            continue

        if item_type == "task":

            title = match.group(1).strip()

            if title:
                return title.capitalize()

        else:

            matched = match.group(0).strip()

            return matched.capitalize()

    return "Unresolved item"

def extract_item(
    message_id,
    text,
    sender=None,
    timestamp=None
):

    text = normalize_text(text)

    item_type = detect_type(text)

    if item_type is None:
        return None

    return {
        "item_id": None,
        "type": item_type,

        "title": build_title(
            text,
            item_type
        ),

        "description": text,

        "deadline": extract_date(
            text,
            timestamp
        ),

        "time": extract_time(text),

        "person": extract_person(
            text
        ),

        "priority": determine_priority(
            text
        ),

        "source_message_id": message_id,
    }