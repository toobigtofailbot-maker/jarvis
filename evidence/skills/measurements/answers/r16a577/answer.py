from datetime import datetime

from dateutil.rrule import FR, MONTHLY, rrule

for day in rrule(
    MONTHLY,
    byweekday=FR(-1),
    dtstart=datetime(2027, 1, 1),
    until=datetime(2027, 3, 31),
):
    print(day.date().isoformat())
