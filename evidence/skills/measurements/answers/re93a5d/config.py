from copy import deepcopy

DEFAULTS = {"timeout": 5, "http": {"headers": {"accept": "json"}, "retry": {"codes": [502]}}}

def merge(base, extra):
    out = deepcopy(base)
    for key, value in deepcopy(extra).items():
        if isinstance(value, dict) and key in out:
            out[key].update(value)
        else:
            out[key] = value
    return out
