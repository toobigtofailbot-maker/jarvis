import re

def parse_line(line):
    # a "#" inside a leading quoted value is not a comment
    quoted = re.match(r'[^#=]*=\s*"[^"]*"', line)
    end = quoted.end() if quoted else 0
    line = (line[:end] + line[end:].split("#")[0]).strip()
    if not line:
        return None
    key, value = line.split("=")
    return key.strip(), value.strip().strip('"')

def load(text):
    return dict(p for p in map(parse_line, text.splitlines()) if p)
