from decimal import Decimal

def to_cents(text):
    return int(Decimal(text) * 100)

def fmt(cents):
    sign = "-" if cents < 0 else ""
    return f"{sign}{abs(cents) // 100}.{abs(cents) % 100:02d}"
