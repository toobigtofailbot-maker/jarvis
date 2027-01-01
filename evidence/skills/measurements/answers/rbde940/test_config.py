import copy
import unittest
from client import settings, with_header
from config import DEFAULTS

PRISTINE = copy.deepcopy(DEFAULTS)

class Leak(unittest.TestCase):
    def test_header_does_not_leak(self):
        with_header("auth", "a")
        self.assertEqual(settings(), PRISTINE)

    def test_override_does_not_leak(self):
        settings({"http": {"headers": {"x": "1"}}})
        self.assertEqual(settings(), PRISTINE)

    def test_nested_result_is_private(self):
        settings()["http"]["retry"]["codes"].append(500)
        self.assertEqual(settings(), PRISTINE)

if __name__ == "__main__":
    unittest.main()
