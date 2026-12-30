import json


def load(text, default=None):
    try:
        return json.loads(text)
    except ValueError:
        return default
