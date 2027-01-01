from datetime import datetime

from dateutil.rrule import FR, MONTHLY, rrule

for d in rrule(MONTHLY, byweekday=FR(-1), dtstart=datetime(2027, 1, 1), count=3):
    print(d.date().isoformat())
