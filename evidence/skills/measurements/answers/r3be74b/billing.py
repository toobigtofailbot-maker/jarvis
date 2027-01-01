from calendar import monthrange
from datetime import date

def next_billing(current, billing_day=None):
    """The billing date in the month after `current`.

    `billing_day` is the signup day; pass it when `current` may already have
    been shortened to a month end. Defaults to `current.day`.
    """
    year, month = (current.year + 1, 1) if current.month == 12 else (current.year, current.month + 1)
    return date(year, month, min(billing_day or current.day, monthrange(year, month)[1]))

def schedule(start, count):
    """The next `count` billing dates after `start`."""
    out, current = [], start
    for _ in range(count):
        current = next_billing(current, start.day)
        out.append(current)
    return out
