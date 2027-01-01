import calendar
from datetime import date
from billing import schedule, next_billing

assert schedule(date(2027,1,31),4) == [date(2027,2,28),date(2027,3,31),date(2027,4,30),date(2027,5,31)]
# every signup day over leap and non-leap years
for o in range(date(2027,1,1).toordinal(), date(2029,1,1).toordinal()):
    s = date.fromordinal(o)
    y, m = s.year, s.month
    for d in schedule(s, 26):
        y, m = (y+1, 1) if m == 12 else (y, m+1)
        assert d == date(y, m, min(s.day, calendar.monthrange(y,m)[1])), (s, d)
assert next_billing(date(2027,2,28), 31) == date(2027,3,31)
assert next_billing(date(2027,3,15)) == date(2027,4,15)
print("ALL PASS")
