"""Private discovery intake. Every link, collection and post here is invented."""
import contextlib, io, json, os, pathlib, subprocess, sys, tempfile, time, unittest, zipfile
from unittest import mock

from jarvis import discovery

REEL = "https://www.instagram.com/reel/AbC_123-x/"


class Store(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = pathlib.Path(temp.name)
        patch = mock.patch.dict(os.environ, {"JARVIS_DISCOVERY_HOME": temp.name})
        patch.start()
        self.addCleanup(patch.stop)

    def file(self, name, body):
        path = self.home / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body if isinstance(body, bytes) else body.encode("utf-8"))
        return path


class Capture(Store):
    def test_one_reel_by_two_routes_is_one_item_with_both_memberships(self):
        a = discovery.capture({"url": REEL + "?igsh=private", "collection": "Alpha"})
        b = discovery.capture({"url": "https://instagram.com/someone/reels/AbC_123-x", "collection": "Beta", "note": "look"})
        self.assertEqual(a[0], b[0])
        item = discovery.load(a[0])
        self.assertEqual([s["collection"] for s in item["seen"]], ["Alpha", "Beta"])
        self.assertNotIn("igsh", json.dumps(item))
        self.assertFalse(discovery.capture({"url": REEL, "collection": "Alpha"})[1])

    def test_shared_text_with_a_link_keeps_the_rest_as_a_note(self):
        item_id, _ = discovery.capture({"text": "Watch this " + REEL})
        self.assertEqual(item_id, "instagram:AbC_123-x")
        self.assertEqual(discovery.load(item_id)["seen"][0]["note"], "Watch this")

    def test_unsafe_addresses_are_refused(self):
        for url in ("http://example.com/", "file:///etc/passwd", "https://user:pw@example.com/", "https://example.com:8080/",
                    "https://example.com/a?token=secret", "https://www.instagram.com/accounts/login/", "https://exa mple.com/"):
            with self.subTest(url), self.assertRaises(ValueError):
                discovery.capture({"url": url})
        self.assertEqual(discovery.items(), [])

    def test_the_part_that_names_a_video_is_kept(self):
        self.assertEqual(discovery.canonical_url("https://www.youtube.com/watch?v=abc&t=3")[1], "https://www.youtube.com/watch?v=abc")

    def test_terminal_escapes_do_not_survive(self):
        item_id, _ = discovery.capture({"text": "idea\x1b[31m red\x00\u009b"})
        self.assertEqual(discovery.load(item_id)["payload"]["text"], "idea[31m red")

    def test_the_store_must_not_be_in_a_checkout(self):
        (self.home / ".git").mkdir()
        with self.assertRaises(ValueError):
            discovery.capture({"text": "idea"})


class Sync(Store):
    def test_inbox_is_read_twice_without_duplicates_and_bad_files_are_reported(self):
        self.file("inbox/a.txt", "a spoken idea about the house")
        self.file("inbox/b.json", json.dumps({"kind": "url", "url": REEL, "source": "iphone-share", "source_event_id": "e1"}))
        self.file("inbox/c.exe", b"MZ")
        self.file("inbox/d.json", "{not json")
        first, second = discovery.sync(), discovery.sync()
        self.assertEqual((first["captured"], second["already_known"], second.get("captured", 0)), (2, 2, 0))
        self.assertEqual(len(first["errors"]), 2)
        self.assertTrue((self.home / "inbox/a.txt").exists())

    def export(self):
        post = lambda code, caption: {"timestamp": 1700000000, "label_values": [
            {"label": "URL", "href": f"https://www.instagram.com/reel/{code}/"}, {"label": "Caption", "value": caption}]}
        shelf = lambda name, *codes: {"fbid": name, "label_values": [{"label": "Name", "value": name}, {"title": "Media", "dict": [
            {"dict": [{"label": "URL", "href": f"https://www.instagram.com/reel/{c}/"}]} for c in codes]}]}
        path = self.home / "exports/export.zip"
        path.parent.mkdir(parents=True)
        with zipfile.ZipFile(path, "w") as z:
            z.writestr("x/saved/saved_posts.json", json.dumps([post("one111", "don\u00e2\u0080\u0099t"), post("two222", "")]))
            z.writestr("x/saved/saved_collections.json", json.dumps([shelf("Alpha", "one111", "gone333"), shelf("Beta", "one111")]))
        return path

    def test_export_keeps_many_to_many_membership_and_counts_what_is_missing(self):
        self.export()
        discovery.sync()
        one = discovery.load("instagram:one111")
        self.assertEqual(sorted(s["collection"] for s in one["seen"]), ["Alpha", "Beta"])
        self.assertEqual(one["seen"][0]["note"], "don\u2019t")
        self.assertIsNone(discovery.load("instagram:two222")["seen"][0]["collection"])
        counts = json.loads(next((self.home / "imports").glob("*.json")).read_text(encoding="utf-8"))["counts"]
        self.assertEqual((counts["items"], counts["memberships"], counts["in_a_collection_but_not_in_saved_posts"]), (3, 3, 1))
        self.assertEqual(discovery.sync()["from_exports"], 0)

    def test_an_unknown_export_layout_is_reported_not_guessed(self):
        self.file("exports/saved_posts.json", json.dumps({"something": []}))
        self.assertEqual(len(discovery.sync()["errors"]), 1)
        self.assertEqual(discovery.items(), [])


class Hostile(Store):
    def test_one_bad_file_or_entry_never_ends_the_sync(self):
        self.file("inbox/a.csv", "url\n" + "x" * 200_000)
        self.file("inbox/b.json", "[" * 100_000 + "0" + "]" * 100_000)
        self.file("inbox/c.txt", "still read")
        good = {"label_values": [{"label": "URL", "href": REEL}], "timestamp": 1700000000}
        self.file("exports/one/saved_posts.json", json.dumps([good, None, {**good, "timestamp": 1700000001}]))
        self.file("exports/two/x/saved_posts.json", json.dumps([{"label_values": [{"label": "URL", "href": REEL[:-1] + "Z/"}]}]))
        (self.home / "exports/two").rename(self.home / "exports/one/two")
        result = discovery.sync()
        self.assertEqual(len(result["errors"]), 3)
        self.assertEqual(len(discovery.items()), 3)
        self.assertEqual(len(discovery.load("instagram:AbC_123-x")["seen"]), 2)

    def test_codes_that_differ_only_in_case_stay_apart(self):
        for code in ("AbC123", "abc123"):
            discovery.capture({"url": f"https://www.instagram.com/p/{code}/"})
        self.assertEqual(len(discovery.items()), 2)
        self.assertNotEqual(*(str(discovery.record_path(f"instagram:{c}")).lower() for c in ("AbC123", "abc123")))

    def test_an_ipv6_address_keeps_its_brackets(self):
        self.assertEqual(discovery.canonical_url("https://[2001:db8::1]/a")[1], "https://[2001:db8::1]/a")

    def test_a_link_out_of_the_private_folder_is_not_followed(self):
        with tempfile.TemporaryDirectory() as outside:
            pathlib.Path(outside, "secret.txt").write_text("private", encoding="utf-8")
            try:
                (self.home / "inbox").mkdir()
                (self.home / "inbox/s.txt").symlink_to(pathlib.Path(outside, "secret.txt"))
                (self.home / "records").symlink_to(outside, target_is_directory=True)
            except OSError:
                self.skipTest("this account may not create links")
            self.assertEqual(len(discovery.sync()["errors"]), 1)
            with self.assertRaises(ValueError):
                discovery.capture({"text": "idea"})
            self.assertEqual(sorted(os.listdir(outside)), ["secret.txt"])


    @unittest.skipUnless(os.name == "nt", "junctions are a Windows thing")
    def test_a_junction_does_not_lead_a_write_out(self):
        import _winapi
        with tempfile.TemporaryDirectory() as outside:
            _winapi.CreateJunction(outside, str(self.home / "records"))
            try:
                with self.assertRaises(ValueError):
                    discovery.capture({"text": "idea"})
                self.assertEqual(os.listdir(outside), [])
            finally:
                os.rmdir(self.home / "records")


class Media(Store):
    def clip(self, name, tag):
        return self.file(f"media/{name}", b"\0\0\0\x18ftyp" + tag)

    def test_file_first_then_post_then_rename_and_a_second_file(self):
        self.clip("ABC123.mp4", b"one")
        discovery.sync()
        discovery.capture({"url": "https://www.instagram.com/p/ABC/"})
        discovery.capture({"url": "https://www.instagram.com/p/ABC123/"})
        discovery.sync()
        post = discovery.load("instagram:ABC123")
        self.assertTrue(post["media"])
        self.assertEqual((len(discovery.items()), discovery.load("instagram:ABC").get("media")), (2, None))
        (self.home / "media/ABC123.mp4").rename(self.home / "media/ABC123 (a).mp4")
        discovery.sync()
        discovery.analyze(tool=lambda *a: {"ok": True})
        self.clip("ABC123-b.mp4", b"two")
        discovery.sync()
        discovery.sync()
        self.assertEqual(discovery.load("instagram:ABC123")["evidence"], {"ok": True})
        self.assertEqual(len(discovery.items()), 3)

    def test_what_arrives_during_analysis_is_kept(self):
        discovery.capture({"url": REEL})
        self.clip("AbC_123-x.mp4", b"one")
        discovery.sync()
        discovery.analyze(tool=lambda *a: discovery.capture({"url": REEL, "collection": "Late"}) and {})
        self.assertEqual(discovery.load("instagram:AbC_123-x")["seen"][-1]["collection"], "Late")


class Again(Store):
    def test_shared_text_with_two_links_and_a_dotted_host(self):
        self.file("inbox/a.txt", "https://instagram.com/p/ABC/ https://instagram.com./p/DEF/")
        discovery.sync()
        discovery.capture({"url": "https://instagram.com./p/ABC/"})
        self.assertEqual(sorted(i["id"] for i in discovery.items()), ["instagram:ABC", "instagram:DEF"])

    def test_export_keeps_what_it_can_and_says_what_it_lost(self):
        post = {"label_values": [{"label": "URL", "href": REEL}]}
        self.file("exports/e/saved_posts.json", json.dumps([post, post, None]))
        self.file("exports/e/saved_collections.json", "{")
        result = discovery.sync()
        self.assertEqual((result["from_exports"], len(result["errors"])), (1, 1))

    def test_one_clip_for_two_posts_a_replaced_clip_and_moved_decisions(self):
        clip = lambda name, tag=b"one": self.file(f"media/{name}", b"\0\0\0\x18ftyp" + tag)
        clip("ABC.mp4")
        clip("DEF.mp4")
        discovery.sync()
        media = discovery.items()[0]["id"]
        decision = {"project": "jarvis", "candidate": "x/y", "disposition": "KEEP", "reason": "first"}
        discovery.assess(media, decision)
        discovery.assess(media, {**decision, "reason": "second"})
        for code in ("ABC", "DEF"):
            discovery.capture({"url": f"https://www.instagram.com/p/{code}/"})
        discovery.sync()
        discovery.sync()
        self.assertEqual(len(discovery.items()), 2)
        one = discovery.load("instagram:ABC")
        self.assertEqual((one["assessments"][0]["reason"], len(one["history"])), ("second", 1))
        self.assertTrue(discovery.load("instagram:DEF")["media"])
        discovery.analyze("instagram:ABC", tool=lambda *a: {"ok": 1})
        clip("ABC.mp4", b"two")
        discovery.sync()
        self.assertEqual(discovery.load("instagram:ABC")["evidence"], {"ok": 1})


class Analyze(Store):
    def test_media_is_matched_to_its_post_and_a_changed_file_is_refused(self):
        discovery.capture({"url": REEL})
        clip = self.file("media/reel AbC_123-x.mp4", b"\0\0\0\x18ftypmp42")
        self.assertEqual(discovery.sync()["media_added"], 1)
        self.assertEqual(discovery.sync()["media_added"], 0)
        seen = []
        discovery.analyze(tool=lambda path, out: seen.append(path) or {"screen_text": [{"text": "a\u009bb"}]})
        self.assertEqual(seen, [clip.resolve()])
        self.assertEqual(discovery.load("instagram:AbC_123-x")["evidence"]["screen_text"][0]["text"], "ab")
        discovery.add_media(self.file("media/other.mp4", b"\0\0\0\x18ftypisom"), "instagram:AbC_123-x")
        self.file("media/other.mp4", b"swapped")
        self.assertIn("changed", discovery.analyze(tool=lambda *a: {})["failed"]["instagram:AbC_123-x"])


class Timeout(Store):
    def test_a_timeout_also_stops_what_the_command_started(self):
        beat = self.home / "beat"
        child = f"import time\nwhile True:\n open({str(beat)!r}, 'a').write('.'); time.sleep(0.05)"
        parent = f"import subprocess, sys, time\nsubprocess.Popen([sys.executable, '-c', {child!r}]); time.sleep(60)"
        with self.assertRaises(subprocess.TimeoutExpired):
            discovery.run_tree([sys.executable, "-c", parent], 3, dict(os.environ))
        size = beat.stat().st_size
        self.assertGreater(size, 0)
        time.sleep(0.5)
        self.assertEqual(beat.stat().st_size, size)


class Orphan(Store):
    def test_a_child_left_holding_the_output_is_stopped_too(self):
        beat = self.home / "beat"
        child = f"import time\nwhile True:\n open({str(beat)!r}, 'a').write('.'); time.sleep(0.05)"
        parent = f"import subprocess, sys, time\nsubprocess.Popen([sys.executable, '-c', {child!r}]); time.sleep(1)"
        with self.assertRaises(subprocess.TimeoutExpired):
            discovery.run_tree([sys.executable, "-c", parent], 4, dict(os.environ))
        size = beat.stat().st_size
        time.sleep(0.5)
        self.assertEqual(beat.stat().st_size, size)


class Third(Store):
    def test_share_links_tokens_repeats_and_replaced_decided_media(self):
        share, _ = discovery.capture({"url": "https://www.instagram.com/share/reel/TOKEN123/?igsh=secret"})
        self.assertTrue(share.startswith("url:"))
        self.file("inbox/a.txt", "https://instagram.com/p/ABC/?igsh=secret https://instagram.com/p/DEF/?igsh=secret")
        clip = self.file("media/ABC.mp4", b"\0\0\0\x18ftypone")
        discovery.sync()
        self.assertNotIn("secret", json.dumps(discovery.items()))
        decision = {"project": "jarvis", "candidate": "x/y", "disposition": "KEEP", "reason": "r"}
        discovery.assess("instagram:ABC", decision)
        discovery.assess("instagram:ABC", decision)
        self.assertFalse(discovery.load("instagram:ABC").get("history"))
        before = discovery.load("instagram:ABC")["media"]["sha256"]
        clip.write_bytes(b"\0\0\0\x18ftyptwo")
        discovery.sync()
        self.assertEqual(discovery.load("instagram:ABC")["media"]["sha256"], before)

    def test_an_unfamiliar_export_file_does_not_cost_the_others(self):
        self.file("exports/e/saved_posts.json", json.dumps([{"label_values": [{"label": "URL", "href": REEL}]}]))
        self.file("exports/e/saved_collections.json", json.dumps({"new": "layout"}))
        result = discovery.sync()
        self.assertEqual((result["from_exports"], len(result["errors"])), (1, 1))


class Fourth(Store):
    def test_playlists_nameless_collections_damaged_members_and_a_missing_folder(self):
        a, b = (discovery.canonical_url(f"https://www.youtube.com/playlist?list={n}")[0] for n in ("PLa", "PLb"))
        self.assertNotEqual(a, b)
        self.file("exports/e/saved_collections.json", json.dumps([{"label_values": [
            {"title": "Media", "dict": [{"dict": [{"label": "URL", "href": REEL}]}]}]}]))
        self.assertEqual(len(discovery.sync()["errors"]), 1)
        with mock.patch.dict(os.environ, {"JARVIS_DISCOVERY_HOME": str(self.home / "nowhere")}), self.assertRaises(ValueError):
            discovery.sync()

    def test_an_interrupted_merge_is_finished_by_the_next_sync(self):
        self.file("media/ABC.mp4", b"\0\0\0\x18ftypone")
        discovery.sync()
        discovery.capture({"url": "https://www.instagram.com/p/ABC/"})
        with mock.patch.object(pathlib.Path, "unlink", side_effect=PermissionError):
            discovery.sync()
        self.assertEqual(len(discovery.items()), 2)
        stray = next(i["id"] for i in discovery.items() if i["id"].startswith("media:"))
        discovery.analyze(stray, tool=lambda *a: {"from": "the stray"})
        discovery.sync()
        self.assertEqual([i["id"] for i in discovery.items()], ["instagram:ABC"])
        self.assertEqual(discovery.items()[0]["evidence"], {"from": "the stray"})

    def test_a_clip_swapped_during_analysis_gets_no_evidence(self):
        clip = self.file("media/ABC.mp4", b"\0\0\0\x18ftypone")
        discovery.sync()
        result = discovery.analyze(tool=lambda *a: clip.write_bytes(b"swapped") and {"ok": 1})
        self.assertEqual((result["analyzed"], len(result["failed"])), ([], 1))

    def test_the_command_line_writes_under_the_lock(self):
        with mock.patch.object(sys, "stdout", io.TextIOWrapper(io.BytesIO())):
            self.assertEqual(discovery.main(["add", "--idea", "one"]), 0)
            self.assertEqual(discovery.main(["sync"]), 0)


class LinkOnly(Store):
    def test_the_digest_says_what_a_link_decision_rests_on(self):
        noted, _ = discovery.capture({"text": "a tool for subtitles " + REEL})
        discovery.capture({"url": "https://www.instagram.com/reel/bare111/"})
        discovery.assess(noted, {"project": "jarvis", "candidate": "a/b", "disposition": "REFERENCE", "reason": "r"})
        text = discovery.report()
        self.assertIn("based on: a note; the content itself was not seen", text)
        self.assertIn("- https://www.instagram.com/reel/bare111/", text)
        self.assertNotIn("- https://www.instagram.com/reel/AbC_123-x/", text)

    def test_evidence_that_arrives_later_does_not_rewrite_what_a_decision_rested_on(self):
        noted, _ = discovery.capture({"text": "a tool for subtitles " + REEL})
        discovery.assess(noted, {"project": "jarvis", "candidate": "a/b", "disposition": "REFERENCE", "reason": "r"})
        item = discovery.load(noted)
        item["evidence"] = {"failures": ["speech"]}
        self.assertEqual(discovery.basis(item), "a note; the content itself was not seen")
        item["evidence"] = {"speech": {"segments": [{"text": "hello"}]}}
        discovery.save(item)
        self.assertIn("based on: a note; the content itself was not seen", discovery.report())

    def test_an_exported_caption_counts_and_a_file_is_not_asked_to_be_reshared(self):
        discovery.put("instagram:cap1", "url", {"url": "https://www.instagram.com/p/cap1/"},
                      {"source": "instagram-export", "collection": None, "collection_id": None, "note": "a caption"})
        discovery.put("media:0000", "media", {}, {"source": "media-folder", "collection": None,
                                                  "collection_id": None, "note": "clip.mp4"})
        self.assertEqual(discovery.basis(discovery.load("instagram:cap1")),
                         "the caption in the export; the content itself was not seen")
        self.assertNotIn("Nothing to go on yet", discovery.report())


class FromThePhone(Store):
    def clip(self, name, words=None):
        self.file(f"inbox/{name}.mov", b"\0\0\0\x18ftyp" + name.encode())
        if words is not None:
            self.file(f"inbox/{name}.txt", words)

    def test_a_video_and_the_link_saved_beside_it_are_one_record(self):
        discovery.capture({"url": REEL})
        self.clip("20270101-1200", "ScreenRecording\n" + REEL + "?igsh=x")
        for _ in range(2):
            self.assertEqual(discovery.sync()["errors"], [])
        [item] = discovery.items()
        self.assertEqual(item["id"], "instagram:AbC_123-x")
        self.assertTrue(item["media"]["path"].endswith(".mov"))

    def test_without_a_link_nothing_is_joined_and_the_words_are_kept(self):
        discovery.capture({"url": REEL})
        self.clip("a", "the subtitle tool")
        self.clip("b", REEL + " https://www.instagram.com/reel/other1/")
        self.assertEqual(len(discovery.sync()["errors"]), 1)
        found = {i["id"]: i for i in discovery.items()}
        self.assertEqual(sorted(i.split(":")[0] for i in found), ["instagram", "media", "media"])
        self.assertIsNone(found["instagram:AbC_123-x"].get("media"))
        self.assertTrue(any("the subtitle tool" in (s["note"] or "") for i in found.values() for s in i["seen"]))

    def test_two_links_keep_even_a_matching_file_name_apart_and_lose_their_tokens(self):
        discovery.capture({"url": REEL})
        self.clip("AbC_123-x", REEL + "?igsh=secret https://www.instagram.com/reel/other1/?igsh=secret")
        discovery.sync()
        self.assertIsNone(discovery.load("instagram:AbC_123-x").get("media"))
        self.assertNotIn("igsh", json.dumps(discovery.items()))

    def test_a_text_belongs_only_to_the_video_in_its_own_folder(self):
        self.clip("x", REEL)
        self.file("media/x.mov", b"\0\0\0\x18ftypother")
        self.file("media/x.TXT", "https://WWW.INSTAGRAM.COM/reel/other1/?igsh=secret")
        discovery.sync()
        ends = {i["id"]: pathlib.Path(i["media"]["path"]).parent.name for i in discovery.items()}
        self.assertEqual(ends, {"instagram:AbC_123-x": "inbox", "instagram:other1": "media"})

    @unittest.skipUnless(os.name == "nt", "names differing only in case are one name on Windows")
    def test_the_case_of_a_name_does_not_part_a_video_from_its_text(self):
        self.file("inbox/CLIP.mov", b"\0\0\0\x18ftypclip")
        self.file("inbox/clip.txt", REEL)
        discovery.sync()
        self.assertEqual([i["id"] for i in discovery.items()], ["instagram:AbC_123-x"])

    def test_renaming_a_file_two_posts_share_repairs_both(self):
        for code in ("one11", "two22"):
            self.file(f"media/{code}.mp4", b"\0\0\0\x18ftypsame")
            discovery.capture({"url": f"https://www.instagram.com/reel/{code}/"})
        discovery.sync()
        (self.home / "media/one11.mp4").unlink()
        (self.home / "media/two22.mp4").rename(self.home / "media/moved.mp4")
        discovery.sync()
        held = {i["id"]: pathlib.Path(i["media"]["path"]).name for i in discovery.items() if i.get("media")}
        self.assertEqual(held, {"instagram:one11": "moved.mp4", "instagram:two22": "moved.mp4"})

    def test_an_ambiguous_text_is_not_written_onto_a_post_that_already_holds_the_video(self):
        self.clip("a", REEL)
        discovery.sync()
        self.file("inbox/a.txt", REEL + "one https://www.instagram.com/reel/other1/ SECONDTEXT")
        self.assertEqual(len(discovery.sync()["errors"]), 1)
        self.assertNotIn("SECONDTEXT", json.dumps(discovery.items()))

    def test_mixed_case_links_and_a_name_with_two_codes_join_nothing(self):
        for code in ("AAA", "BBB"):
            discovery.capture({"url": f"https://www.instagram.com/reel/{code}/"})
        self.clip("AAA BBB")
        self.clip("c", "https://www.instagram.com/reel/AAA/ HTTPS://www.instagram.com/reel/BBB/")
        discovery.sync()
        self.assertFalse(any(i.get("media") for i in discovery.items() if i["id"].startswith("instagram:")))

    def test_sharing_the_video_again_with_the_link_joins_it(self):
        self.clip("a")
        discovery.sync()
        self.clip("a", REEL)
        discovery.sync()
        self.assertEqual([i["id"] for i in discovery.items()], ["instagram:AbC_123-x"])

    def test_buttons_are_left_out_of_the_screen_text(self):
        self.clip("a")
        discovery.sync()
        seen = ["Follow", "12.3K", "pip install faster-whisper", "4"]
        discovery.analyze(tool=lambda path, out: {"screen_text": [{"t": 0, "text": t} for t in seen]})
        [item] = discovery.items()
        self.assertEqual([l["text"] for l in item["evidence"]["screen_text"]], ["pip install faster-whisper", "4"])


class LinkFirst(Store):
    def test_written_names_are_listed_for_research_without_any_media(self):
        item_id, _ = discovery.capture({"text": "try github.com/SYSTRAN/faster-whisper, pip install faster-whisper. " + REEL})
        self.assertEqual(discovery.leads(discovery.load(item_id)),
                         ["github.com/SYSTRAN/faster-whisper", "pip install faster-whisper"])
        self.assertIn("## Named in what you sent, not yet researched", discovery.report())

    def test_the_picture_pass_adds_to_the_evidence_and_replaces_nothing(self):
        self.file("media/a.mp4", b"\0\0\0\x18ftypa")
        discovery.sync()
        def first(path, out):
            out.mkdir(parents=True)
            (out / "frame.jpg").write_bytes(b"first")
            return {"screen_text": [{"t": 0, "text": "kept"}], "failures": {"visual": "none"}}

        def picture(path, out, models):
            for old in out.glob("*") if out.is_dir() else []:      # the real extractor clears its folder
                old.unlink()
            return later

        discovery.analyze(tool=first)
        [item] = discovery.items()
        later = {"visual": "a terminal", "screen_text": [], "failures": {"speech": "no model here"}}
        discovery.analyze(item["id"], tool=picture, visual=True)
        self.assertEqual([f.read_bytes() for f in self.home.glob("evidence/*/frame.jpg")], [b"first"])
        evidence = discovery.load(item["id"])["evidence"]
        self.assertEqual((evidence["visual"], evidence["screen_text"][0]["text"], evidence["failures"]), ("a terminal", "kept", {}))
        with self.assertRaises(ValueError):
            discovery.analyze(visual=True)
        for nothing in ({"failures": {"visual": "timeout"}}, {"visual": [None]}, {"visual": {"description": " "}}, {"failures": None}):
            empty = lambda path, out, models, nothing=nothing: nothing
            self.assertIn(item["id"], discovery.analyze(item["id"], tool=empty, visual=True)["failed"])
        self.assertEqual(discovery.load(item["id"])["evidence"]["visual"], "a terminal")

    def test_the_picture_pass_waits_for_the_first_one_and_odd_output_is_harmless(self):
        self.file("media/a.mp4", b"\0\0\0\x18ftypa")
        discovery.sync()
        [item] = discovery.items()
        self.assertIn(item["id"], discovery.analyze(item["id"], tool=None, visual=True)["failed"])
        discovery.analyze(tool=lambda path, out: {"screen_text": [None, 5], "speech": {"segments": [{"text": " "}, {"text": True}]}})
        self.assertTrue(discovery.basis(discovery.load(item["id"])).endswith("was not seen"))

    def test_install_options_are_never_listed(self):
        item_id, _ = discovery.capture({"url": REEL, "text": "pip install --index-url=https://u:pw@host/x thing. npm i -g tsx"})
        self.assertEqual(discovery.leads(discovery.load(item_id)), ["npm i -g tsx"])


class Addresses(Store):
    def test_tokens_and_sign_ins_never_stay_in_a_note(self):
        discovery.capture({"url": REEL, "note": "see https://u:pw@example.org/a?token=SECRET#x http://instagram.com/p/Z/?igsh=SECRET"})
        stored = json.dumps(discovery.items())
        self.assertNotIn("SECRET", stored)
        self.assertNotIn("pw@", stored)

    def test_two_links_however_written_join_nothing(self):
        for name, words in (("a", "https://instagram.com/p/AAA/?igsh=x,https://instagram.com/p/BBB/"),
                            ("b", "https://instagram.com/p/AAA/ http://instagram.com/p/BBB/")):
            self.file(f"inbox/{name}.mov", b"\0\0\0\x18ftyp" + name.encode())
            self.file(f"inbox/{name}.txt", words)
        self.assertEqual(len(discovery.sync()["errors"]), 2)
        self.assertFalse(any(i.get("media") for i in discovery.items() if i["id"].startswith("instagram:")))

    def test_one_text_for_two_files_joins_neither(self):
        self.file("inbox/x.mov", b"\0\0\0\x18ftypmov")
        self.file("inbox/x.jpg", b"\xff\xd8jpg")
        self.file("inbox/x.txt", REEL)
        self.assertEqual(len(discovery.sync()["errors"]), 2)
        self.assertEqual([i["kind"] for i in discovery.items()], ["media", "media"])

    def test_addresses_that_differ_in_what_names_the_page_stay_apart(self):
        for url in ("https://mail.example.com/u/0/#inbox/abc", "https://mail.example.com/u/0/#inbox/def"):
            with self.assertRaises(ValueError):
                discovery.capture({"url": url})
        a = discovery.capture({"url": "https://www.youtube.com/results?search_query=one"})[0]
        b = discovery.capture({"url": "https://www.youtube.com/results?search_query=two"})[0]
        c = discovery.capture({"text": "see https://maps.example.com/@51.5,-0.1,15z, and"})[0]
        d = discovery.capture({"text": "see https://maps.example.com/@51.5,-0.9,15z"})[0]
        self.assertEqual(len({a, b, c, d}), 4)

    def test_a_link_inside_the_note_belongs_to_the_reel_on_the_first_line(self):
        self.file("inbox/a.txt", REEL + "?x=1\nCompare with https://github.com/a/b\nand say which is better")
        self.assertEqual(discovery.sync()["errors"], [])
        [item] = discovery.items()
        self.assertEqual(item["id"], "instagram:AbC_123-x")
        self.assertEqual(item["seen"][0]["note"], "Compare with https://github.com/a/b\nand say which is better")

    def test_pages_told_apart_after_the_hash_are_not_merged(self):
        with self.assertRaises(ValueError):
            discovery.capture({"url": "https://example.org/#/item/one"})

    def test_a_failed_second_run_keeps_what_was_read(self):
        self.file("media/a.mp4", b"\0\0\0\x18ftypa")
        discovery.sync()
        discovery.analyze(tool=lambda path, out: {"screen_text": [{"t": 0, "text": "kept"}], "visual": "a terminal"})
        [item] = discovery.items()
        discovery.analyze(item["id"], tool=lambda path, out: {"screen_text": None, "failures": {"speech": "timeout"}})
        evidence = discovery.load(item["id"])["evidence"]
        self.assertEqual((evidence["screen_text"][0]["text"], evidence["visual"]), ("kept", "a terminal"))


class Decide(Store):
    def test_decisions_need_evidence_and_the_digest_groups_one_candidate(self):
        a, _ = discovery.capture({"url": REEL, "collection": "Alpha"})
        b, _ = discovery.capture({"text": "try that tool"})
        self.file("routes.json", json.dumps({"Alpha": "jarvis"}))
        good = {"project": "jarvis", "candidate": "Owner/Tool", "disposition": "DEFER", "reason": "later", "revisit": "after 1.0"}
        for bad in ({**good, "disposition": "INSTALL"}, {**good, "project": "../x"}, {**good, "revisit": ""},
                    {**good, "claims": [{"claim": "fast", "status": "verified"}]}):
            with self.subTest(bad), self.assertRaises(ValueError):
                discovery.assess(a, bad)
        discovery.assess(a, good)
        discovery.assess(b, {**good, "disposition": "REJECT", "reason": "line\n## forged"})
        discovery.assess(b, {**good, "disposition": "ADOPT"})
        self.assertEqual(len(discovery.load(b)["history"]), 1)
        text = discovery.report()
        self.assertEqual(text.count("## owner/tool"), 1)
        self.assertNotIn("\n## forged", text)
        self.assertEqual(discovery.summary()["by_project"], {"jarvis": 1, "unmapped": 1})

    def test_the_command_line_reports_refusals(self):
        with contextlib.redirect_stderr(io.StringIO()) as err, mock.patch.object(sys, "stdout", io.TextIOWrapper(io.BytesIO())):
            self.assertEqual(discovery.main(["add", "http://example.com"]), 2)
        self.assertIn("refused", err.getvalue())


if __name__ == "__main__":
    unittest.main()
