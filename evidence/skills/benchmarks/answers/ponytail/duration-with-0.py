import re


def parse_duration(text: str) -> int:
    if not isinstance(text, str) or not text:
        raise ValueError("Invalid duration")

    match = re.fullmatch(r"(?:([0-9]+)d)?(?:([0-9]+)h)?(?:([0-9]+)m)?(?:([0-9]+)s)?", text)
    if not match:
        raise ValueError("Invalid duration")

    days, hours, minutes, seconds = map(int, match.groups("0"))
    return days * 86400 + hours * 3600 + minutes * 60 + seconds
