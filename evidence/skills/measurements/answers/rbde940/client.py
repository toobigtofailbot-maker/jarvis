from config import DEFAULTS, merge

def settings(overrides=None):
    return merge(DEFAULTS, overrides or {})

def with_header(name, value):
    s = settings()
    s["http"]["headers"][name] = value
    return s
