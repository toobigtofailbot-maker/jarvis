import re

_DURATION_PATTERN = re.compile(
    r"(?:([0-9]+)d)?"
    r"(?:([0-9]+)h)?"
    r"(?:([0-9]+)m)?"
    r"(?:([0-9]+)s)?"
)

_UNIT_SECONDS = (86400, 3600, 60, 1)


def parse_duration(text: str) -> int:
    """Return duration in seconds, raising ValueError for invalid input."""
    if not isinstance(text, str) or not text:
        raise ValueError("Invalid duration")

    match = _DURATION_PATTERN.fullmatch(text)
    if match is None:
        raise ValueError("Invalid duration")

    return sum(
        int(value) * multiplier
        for value, multiplier in zip(match.groups(), _UNIT_SECONDS)
        if value is not None
    )
