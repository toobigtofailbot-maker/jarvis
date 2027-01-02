"""python -m unittest test_rules   (run from this folder)"""
import unittest

from rules import jobs, mode, steps

ME = "me"


def reel(mid, t, video=None, **more):
    return {"mid": mid, "t": t, "sender": ME, "kind": "reel", "video_id": video or mid, **more}


def note(mid, t, text, **more):
    return {"mid": mid, "t": t, "sender": ME, "kind": "text", "text": text, **more}


def run(*events, now=10_000):
    found, orphans = jobs(list(events), ME, now)
    return {j["reel"]: j for j in found}, orphans


class Association(unittest.TestCase):
    def test_note_after_its_reel(self):
        got, _ = run(reel("a", 0), note("n", 20, "transcript only"))
        self.assertEqual((got["a"]["notes"], got["a"]["mode"]), (["transcript only"], "transcript"))

    def test_note_before_its_reel(self):
        got, _ = run(note("n", 0, "analyze everything"), reel("a", 6))
        self.assertEqual(got["a"]["mode"], "full")

    def test_several_in_a_row_each_keep_their_own(self):
        got, orphans = run(reel("a", 0), note("n1", 8, "first"), reel("b", 30), note("n2", 40, "second"), reel("c", 70))
        self.assertEqual([got[k]["notes"] for k in "abc"], [["first"], ["second"], []])
        self.assertEqual((got["c"]["mode"], orphans), ("auto", []))

    def test_note_sent_with_the_next_reel_belongs_to_it(self):
        got, _ = run(reel("a", 0), note("n", 40, "for b"), reel("b", 41))
        self.assertEqual((got["a"]["notes"], got["b"]["notes"]), ([], ["for b"]))

    def test_note_between_two_reels_sent_at_once_is_asked_about(self):
        got, _ = run(reel("a", 0), note("n", 1, "which?"), reel("b", 2))
        self.assertEqual([got[k]["status"] for k in "ab"], ["ambiguous", "ambiguous"])

    def test_reply_wins_over_timing(self):
        got, _ = run(reel("a", 0), reel("b", 20), note("n", 25, "about a", reply_to="a"))
        self.assertEqual((got["a"]["notes"], got["b"]["notes"]), (["about a"], []))

    def test_one_note_for_two_reels(self):
        got, _ = run(reel("a", 0), reel("b", 20), note("n", 30, "Both: compare them"))
        self.assertEqual([got[k]["notes"] for k in "ab"], [["Both: compare them"]] * 2)

    def test_late_note_is_not_guessed(self):
        got, orphans = run(reel("a", 0), note("n", 900, "which one?"))
        self.assertEqual((got["a"]["notes"], orphans), ([], ["which one?"]))

    def test_same_reel_twice_is_one_job(self):
        got, _ = run(reel("m1", 0, "x"), reel("m2", 300, "x"), note("n", 310, "analyze everything"))
        self.assertEqual((len(got), got["x"]["mids"], got["x"]["mode"]), (1, ["m1", "m2"], "full"))

    def test_redelivery_other_senders_and_unsent(self):
        a = reel("a", 0)
        other = {**reel("z", 5), "sender": "stranger"}
        got, _ = run(a, a, other, reel("b", 10), {"mid": "u", "t": 20, "sender": ME, "kind": "unsent", "target": "b"})
        self.assertEqual((list(got), got["a"]["mids"]), (["a"], ["a"]))

    def test_nothing_runs_while_the_conversation_is_active(self):
        got, _ = run(reel("a", 0), now=30)
        self.assertEqual(got["a"]["status"], "waiting")


class Depth(unittest.TestCase):
    def test_modes(self):
        self.assertEqual(mode([]), "auto")
        self.assertEqual(mode(["Transcript first, visuals if needed"]), "transcript")
        self.assertEqual(mode(["Transcript only, ignore the visuals"]), "transcript")
        self.assertEqual(mode(["Ignore the speech and focus on the demonstrated workflow"]), "full")
        self.assertEqual(mode(["Analyze everything and assess whether we should adopt this"]), "full")
        self.assertEqual(mode(["transcript-first"]), "transcript")
        self.assertEqual(mode(["Check whether this tool can improve Polymarket"]), "auto")

    def test_transcript_first_falls_back(self):
        self.assertEqual(steps("transcript"), ["speech"])
        talk = ["we compare two libraries and explain when each one is the better choice for a team " * 3]
        self.assertEqual(steps("transcript", talk, duration=60), ["speech"])
        self.assertEqual(steps("transcript", ["look at this"], duration=30), ["speech", "screen"])
        self.assertEqual(steps("transcript", [], [], 30), ["speech", "screen", "picture"])

    def test_full_and_auto(self):
        self.assertEqual(steps("full"), ["speech", "screen", "picture"])
        self.assertEqual(steps("auto"), ["speech", "screen"])
        self.assertEqual(steps("auto", [], ["a", "b", "c"], 30), ["speech", "screen"])


if __name__ == "__main__":
    unittest.main()
