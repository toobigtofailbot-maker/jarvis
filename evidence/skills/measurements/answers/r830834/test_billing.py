from datetime import date
from billing import schedule, next_billing
assert schedule(date(2027,1,31),4)==[date(2027,2,28),date(2027,3,31),date(2027,4,30),date(2027,5,31)]
assert schedule(date(2027,11,30),3)==[date(2027,12,30),date(2028,1,30),date(2028,2,29)]
assert schedule(date(2028,1,29),2)==[date(2028,2,29),date(2028,3,29)]
assert next_billing(date(2027,12,15))==date(2028,1,15)
assert next_billing(date(2027,2,28),31)==date(2027,3,31)
print("OK")
