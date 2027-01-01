import copy
import unittest
from client import settings, with_header
from config import DEFAULTS

PRISTINE = copy.deepcopy(DEFAULTS)

class Isolation(unittest.TestCase):
    def tearDown(self):
        self.assertEqual(DEFAULTS, PRISTINE)

    def test_header_does_not_leak(self):
        with_header("authorization", "a")
        self.assertEqual(settings()["http"]["headers"], {"accept": "json"})

    def test_override_does_not_change_defaults(self):
        settings({"http": {"headers": {"x": "1"}}})

    def test_nested_list_is_not_shared(self):
        settings()["http"]["retry"]["codes"].append(503)

    def test_caller_overrides_not_shared(self):
        mine = {"http": {"headers": {"x": "1"}}}
        settings(mine)["http"]["headers"]["y"] = "2"
        self.assertEqual(mine, {"http": {"headers": {"x": "1"}}})

if __name__ == "__main__":
    unittest.main()
