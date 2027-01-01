import calendar
from datetime import date

def next_billing(current, billing_day=None):
    """The billing date in the month after `current`.

    `billing_day` is the signup day; without it, `current.day` is used.
    """
    year, month = divmod(current.year * 12 + current.month, 12)
    month += 1
    day = min(billing_day or current.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)

def schedule(start, count):
    """The next `count` billing dates after `start`."""
    out, current = [], start
    for _ in range(count):
        current = next_billing(current, start.day)
        out.append(current)
    return out
