import re

# A "#" inside a double-quoted value is part of the value, not a comment.
QUOTED = re.compile(r'\s*([^#=]*=\s*"[^"]*")\s*(?:#.*)?$')

def parse_line(line):
    quoted = QUOTED.match(line)
    line = (quoted.group(1) if quoted else line.split("#")[0]).strip()
    if not line:
        return None
    key, value = line.split("=")
    return key.strip(), value.strip().strip('"')

def load(text):
    return dict(p for p in map(parse_line, text.splitlines()) if p)
