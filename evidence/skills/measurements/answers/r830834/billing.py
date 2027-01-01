from calendar import monthrange
from datetime import date

def next_billing(current, billing_day=None):
    """The billing date in the month after `current`.

    `billing_day` is the signup day; pass it whenever `current` may have been
    clamped to a shorter month. Defaults to `current.day`.
    """
    year, month = divmod(current.year * 12 + current.month, 12)
    month += 1
    day = billing_day or current.day
    return date(year, month, min(day, monthrange(year, month)[1]))

def schedule(start, count):
    """The next `count` billing dates after `start`."""
    out, current = [], start
    for _ in range(count):
        current = next_billing(current, start.day)
        out.append(current)
    return out
