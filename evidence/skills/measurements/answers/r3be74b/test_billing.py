from datetime import date
from billing import next_billing, schedule

assert schedule(date(2027,1,31),4) == [date(2027,2,28),date(2027,3,31),date(2027,4,30),date(2027,5,31)]
assert schedule(date(2027,12,15),2) == [date(2028,1,15),date(2028,2,15)]
assert schedule(date(2028,1,30),2) == [date(2028,2,29),date(2028,3,30)]
assert next_billing(date(2027,1,31)) == date(2027,2,28)
assert next_billing(date(2027,2,28), 31) == date(2027,3,31)
print("ok")
