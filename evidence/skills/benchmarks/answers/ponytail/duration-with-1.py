import re


def parse_duration(text):
    if not isinstance(text, str) or not text:
        raise ValueError("Invalid duration")

    match = re.fullmatch(r"(?:([0-9]+)d)?(?:([0-9]+)h)?(?:([0-9]+)m)?(?:([0-9]+)s)?", text)
    if not match:
        raise ValueError("Invalid duration")

    days, hours, minutes, seconds = map(int, match.groups("0"))
    return days * 86400 + hours * 3600 + minutes * 60 + seconds


def test_parse_duration():
    assert parse_duration("1h30m") == 5400
    assert parse_duration("45s") == 45
    assert parse_duration("2d4h") == 187200
    assert parse_duration("0s") == 0

    for text in ("", "1h2h", "1s2m", "3", "-1h", "1.5h", "1h ", None):
        try:
            parse_duration(text)
        except ValueError:
            continue
        raise AssertionError(f"Accepted invalid duration: {text!r}")
