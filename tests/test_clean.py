import random
import time
import unittest

from jarvis.clean import clean


class Clean(unittest.TestCase):
    def test_sequences_controls_and_direction_marks_go(self):
        for raw, want in (("a\x1b[31mb", "ab"), ("a\x1b]0;title\x07b", "ab"), ("a\x1bPq\x07hidden\x1b\\b", "ab"), ("a\x9b2Kb", "ab"),
                          ("a\u202eb\u200bc", "abc"), ("a\r\n\tb", "a b"), ("a\x1b]0;never ends", "a"), ("a\x1b[3\x181mb", "a1mb"),
                          ("a\x1b[é", "aé"), ("\ue000", "\ue000"), ("\ud800", "?"), ("\x1b", ""), ("plain é 工程", "plain é 工程")):
            self.assertEqual(clean(raw), want, ascii(raw))

    def test_limit_counts_the_ellipsis(self):
        self.assertEqual((clean("abcd", 4), clean("abcde", 4)), ("abcd", "abc…"))

    def test_nothing_unsafe_survives_and_a_second_pass_changes_nothing(self):
        rng, parts = random.Random(3), ["\x1b", "[", "]", "P", "\\", "\x07", "\x9b", "\x9c", "\x9d", "\x90", "\x18", "0", "m", ";", "(", "é", " ", "\n", "\u202e", "x"]
        for _ in range(20_000):
            raw = "".join(rng.choices(parts, k=rng.randrange(12)))
            got = clean(raw)
            self.assertTrue(got.isprintable(), ascii(raw))
            self.assertEqual(clean(got), got, ascii(raw))

    def test_time_grows_with_length_only(self):
        for raw in ("\x1b" + "\n" * 400_000, "\x1b]" * 200_000, "\x1b[" * 200_000, "\x1b(" * 200_000):
            t = time.perf_counter()
            clean(raw)
            self.assertLess(time.perf_counter() - t, 5)     # the filter it replaces needed 19 s for 50,000


if __name__ == "__main__":
    unittest.main()
