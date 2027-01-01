from money import to_cents, fmt

def refund(paid, returned):
    return fmt(to_cents(paid) - sum(to_cents(p) for p in returned))
