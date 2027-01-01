import unittest
from invoice import total
from refund import refund
from money import to_cents

class T(unittest.TestCase):
    def test_reported(self):
        self.assertEqual(total([("19.99", 1)]), "19.99")
    def test_refund_path(self):
        self.assertEqual(refund("19.99", []), "19.99")
    def test_all_two_decimal_amounts(self):
        bad = [c for c in range(-100000, 100001)
               if to_cents(f"{'-' if c < 0 else ''}{abs(c)//100}.{abs(c)%100:02d}") != c]
        self.assertEqual(bad[:5], [])
    def test_float_input(self):
        self.assertEqual(to_cents(19.99), 1999)

if __name__ == "__main__":
    unittest.main()
