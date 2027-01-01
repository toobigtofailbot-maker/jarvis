import re

def parse_line(line):
    # A "#" inside a double-quoted value is part of the value, not a comment.
    quoted, rest = re.match(r'([^#=]*=\s*"[^"]*")?(.*)', line).groups(default="")
    line = (quoted + rest.split("#")[0]).strip()
    if not line:
        return None
    key, value = line.split("=")
    return key.strip(), value.strip().strip('"')

def load(text):
    return dict(p for p in map(parse_line, text.splitlines()) if p)
