from datetime import datetime

from dateutil.rrule import FR, MONTHLY, rrule

for day in rrule(MONTHLY, dtstart=datetime(2027, 1, 1), count=3, byweekday=FR(-1)):
    print(day.date().isoformat())
