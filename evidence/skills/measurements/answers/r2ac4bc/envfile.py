import re

def parse_line(line):
    # A "#" inside a double-quoted value is not a comment.
    quoted = re.fullmatch(r'\s*([^=#]+)=\s*"([^"]*)"\s*(?:#.*)?', line)
    if quoted:
        return quoted[1].strip(), quoted[2]
    line = line.split("#")[0].strip()
    if not line:
        return None
    key, value = line.split("=")
    return key.strip(), value.strip().strip('"')

def load(text):
    return dict(p for p in map(parse_line, text.splitlines()) if p)
