from money import to_cents, fmt

def total(lines):
    return fmt(sum(to_cents(price) * qty for price, qty in lines))
