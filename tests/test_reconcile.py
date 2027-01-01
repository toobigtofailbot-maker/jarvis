import unittest
from copy import deepcopy

from jarvis.reconcile import reconcile


def record(rid, lesson, at=1, project="P"):
    return dict(id=rid, project=project, lesson=lesson, at=at)


def correction(cid, target, at, lesson="updated", kind="correct", project="P"):
    row = dict(id=cid, project=project, kind=kind, target=target, at=at)
    if kind != "delete":
        row["lesson"] = lesson
    return row


class ReconcileTests(unittest.TestCase):
    def test_tied_corrections_are_order_independent(self):
        records = [record("A", "original")]
        corrections = [correction("C", "A", 2, kind="delete"), correction("C", "A", 2)]
        result = reconcile("P", records, corrections)
        self.assertEqual(result, reconcile("P", records, corrections[::-1]))
        self.assertEqual(result["rejected"], [dict(id="C", reason="duplicate")])
        self.assertIn((result["active"], result["removed"]), [
            ([], [dict(id="A", why="deleted", by="C")]),
            ([dict(id="A", lesson="updated", at=2, history=["C"])], []),
        ])

    def test_shuffled_chain_preserves_history_and_inputs(self):
        records = [record("A", "original")]
        corrections = [
            correction("C", "B", 4, "final"),
            correction("B", "A", 3, "middle", "supersede"),
            correction("first", "A", 2),
        ]
        original = deepcopy((records, corrections))
        self.assertEqual(reconcile("P", records, corrections), {
            "schema": 1,
            "active": [dict(id="B", lesson="final", at=4, history=["first", "B", "C"])],
            "removed": [dict(id="A", why="superseded", by="B")],
            "rejected": [],
        })
        self.assertEqual((records, corrections), original)

    def test_foreign_records_and_corrections_do_not_reserve_ids(self):
        records = [record("A", "local")]
        corrections = [correction("B", "A", 2, project="Q"), correction("B", "A", 3)]
        result = reconcile("P", records, corrections)
        foreign = [record("A", "foreign", 9, "Q"), record("B", "updated", 10, "Q")]
        self.assertEqual(reconcile("P", foreign + records, corrections), result)
        self.assertEqual(result["active"], [dict(id="A", lesson="updated", at=3, history=["B"])])
        self.assertEqual(result["rejected"], [dict(id="B", reason="other-project")])

    def test_rejection_precedence_and_removed_targets(self):
        records = [record("A", "old"), record("Z", "deleted marker")]
        corrections = [
            correction("z", "A", 2),
            correction("a", "A", 2, "first"),
            correction("D", "Z", 2, kind="delete"),
            correction("B", "A", 3, kind="supersede"),
            correction("a", "missing", 4),
            correction("A", "missing", 4),
            correction("A", "missing", 4, project="Q"),
            correction("A", "missing", True, project="Q"),
            correction("late", "A", 4),
            correction("gone", "Z", 4),
            correction("old", "B", 1),
            correction("missing", "none", 0),
            correction(7, "A", 5),
        ]
        result = reconcile("P", records, corrections)
        self.assertEqual(result, {
            "schema": 1,
            "active": [dict(id="B", lesson="updated", at=3, history=["a", "B"])],
            "removed": [dict(id="A", why="superseded", by="B"),
                        dict(id="Z", why="deleted", by="D")],
            "rejected": [
                dict(id=None, reason="malformed"),
                dict(id="A", reason="duplicate"),
                dict(id="A", reason="malformed"),
                dict(id="A", reason="other-project"),
                dict(id="a", reason="duplicate"),
                dict(id="gone", reason="unknown-target"),
                dict(id="late", reason="unknown-target"),
                dict(id="missing", reason="unknown-target"),
                dict(id="old", reason="unknown-target"),
                dict(id="z", reason="stale"),
            ],
        })
        self.assertNotIn("deleted marker", str(result))

    def test_invalid_records(self):
        valid = record("A", "lesson")
        for bad in (None, {}, valid, dict(valid, at=False), dict(valid, id=" "),
                    dict(valid, lesson=""), dict(valid, project=None)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                reconcile("P", [valid, bad], [])

    def test_malformed_corrections(self):
        valid = correction("c", "A", 2)
        for bad in (None, {}, dict(valid, id=" "), dict(valid, target=[]),
                    dict(valid, kind="delete"), dict(valid, kind="other"),
                    dict(valid, lesson=None), dict(valid, at=1.5), dict(valid, extra=1)):
            with self.subTest(bad=bad):
                result = reconcile("P", [record("A", "lesson")], [bad])
                cid = "c" if bad and bad.get("id") == "c" else None
                self.assertEqual(result["rejected"], [dict(id=cid, reason="malformed")])

    def test_merge_after_corrections_preserves_winning_text(self):
        records = [
            record("Z", "same lesson", 4),
            record("Y", "replaced marker"),
            record("C", "Other", 3),
            record("B", "  SAME\tlesson\n", 4),
            record("A", "other", 2),
        ]
        result = reconcile("P", records, [correction("edit", "Y", 5, "  OTHER  ")])
        self.assertEqual(result, {
            "schema": 1,
            "active": [dict(id="B", lesson="  SAME\tlesson\n", at=4, history=[]),
                       dict(id="Y", lesson="  OTHER  ", at=5, history=["edit"])],
            "removed": [dict(id="A", why="duplicate-of", by="Y"),
                        dict(id="C", why="duplicate-of", by="Y"),
                        dict(id="Z", why="duplicate-of", by="B")],
            "rejected": [],
        })
        self.assertNotIn("replaced marker", str(result))
