import re

# KEY="value" with an optional trailing comment; '#' inside the quotes is literal.
QUOTED = re.compile(r'\s*([^#=]*)=\s*"([^"]*)"\s*(?:#.*)?')

def parse_line(line):
    quoted = QUOTED.fullmatch(line)
    if quoted:
        return quoted[1].strip(), quoted[2]
    line = line.split("#")[0].strip()
    if not line:
        return None
    key, value = line.split("=")
    return key.strip(), value.strip().strip('"')

def load(text):
    return dict(p for p in map(parse_line, text.splitlines()) if p)
