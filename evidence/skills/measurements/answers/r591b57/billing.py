from calendar import monthrange
from datetime import date

def next_billing(current, billing_day=None):
    """The billing date in the month after `current`.

    Pass the signup day as `billing_day`, or a short month shifts all later dates.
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
