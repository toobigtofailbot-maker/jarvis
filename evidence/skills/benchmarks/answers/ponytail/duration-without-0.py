def parse_duration(text: str) -> int:
    """Parse a duration with unique, descending units into seconds."""
    if not isinstance(text, str) or not text:
        raise ValueError("Invalid duration")

    units = {"d": 86400, "h": 3600, "m": 60, "s": 1}
    total = 0
    previous = 86401
    value = None

    for char in text:
        if "0" <= char <= "9":
            value = (value or 0) * 10 + int(char)
        elif char in units and value is not None:
            multiplier = units[char]
            if multiplier >= previous:
                raise ValueError("Units must be unique and in descending order")
            total += value * multiplier
            previous = multiplier
            value = None
        else:
            raise ValueError("Invalid duration")

    if value is not None:
        raise ValueError("Missing duration unit")

    return total
