import re

def parse_line(line):
    line = line.strip()
    if not line or line.startswith("#"):
        return None
    key, value = line.split("=", 1)
    value = value.strip()
    # A "#" inside quotes is part of the value, not a comment.
    quoted = re.match(r'''("[^"]*"|'[^']*')\s*(#.*)?$''', value)
    value = quoted[1] if quoted else value.split("#")[0].strip()
    return key.strip(), value.strip('"')

def load(text):
    return dict(p for p in map(parse_line, text.splitlines()) if p)
