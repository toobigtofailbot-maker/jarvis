"""The parts of tools/discovery/media.py that need no third-party package: what is refused before any decoder runs."""
import contextlib, importlib.util, io, json, os, pathlib, tempfile, unittest
from unittest import mock

PATH = pathlib.Path(__file__).resolve().parent.parent / "tools/discovery/media.py"
spec = importlib.util.spec_from_file_location("media_evidence", PATH)
media = importlib.util.module_from_spec(spec)
spec.loader.exec_module(media)


class Refused(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = pathlib.Path(tmp.name)

    def run_on(self, name, content):
        source = self.tmp / name
        source.write_bytes(content)
        code = media.main([str(source), str(self.tmp / "out"), str(self.tmp / "models")])
        return code, json.loads((self.tmp / "out/evidence.json").read_text(encoding="utf-8"))

    def test_playlists_urls_and_text_are_not_media_whatever_they_are_called(self):
        for content in (b"#EXTM3U\n#EXTINF:1,\nhttp://127.0.0.1/x.ts\n", b"ffconcat version 1.0\nfile /etc/passwd\n",
                        b"http://example.org/reel.mp4\n", b"<MPD></MPD>", b"[playlist]\nFile1=/etc/passwd\n", b""):
            code, evidence = self.run_on("reel.mp4", content)
            self.assertEqual((code, evidence["frames"], evidence["speech"]), (2, [], None))
            self.assertIn("not a supported media format", evidence["failures"]["input"])

    def test_size_limit_applies_before_anything_is_decoded(self):
        original, media.MAX_BYTES = media.MAX_BYTES, 10
        self.addCleanup(setattr, media, "MAX_BYTES", original)
        code, evidence = self.run_on("big.mp4", b"\0\0\0\x18ftypisom" + b"\0" * 100)
        self.assertEqual((code, evidence["media_sha256"]), (2, None))

    def test_a_missing_file_and_a_folder_are_refused(self):
        for source in (self.tmp / "nothing.mp4", self.tmp):
            evidence = media.extract(source, self.tmp / "out", self.tmp)
            self.assertIn("not a regular file", evidence["failures"]["input"])

    def test_an_earlier_run_leaves_nothing_behind(self):
        (self.tmp / "out/frames").mkdir(parents=True)
        (self.tmp / "out/frames/frame_000.jpg").write_bytes(b"old")
        self.run_on("x.mp4", b"not media")
        self.assertFalse((self.tmp / "out/frames/frame_000.jpg").exists())

    def test_magic_bytes_choose_the_demuxer(self):
        self.assertEqual(media.sniff(b"\0\0\0\x18ftypisom\0\0\0\0"), ("av", "mov"))
        self.assertEqual(media.sniff(b"\x1aE\xdf\xa3" + b"\0" * 12), ("av", "matroska"))
        self.assertEqual(media.sniff(b"\x89PNG\r\n\x1a\n" + b"\0" * 8), ("image", None))

    def test_a_file_that_cannot_be_read_is_recorded(self):
        (self.tmp / "a.mp4").write_bytes(b"x")
        real = pathlib.Path.open

        def locked(path, *args, **kwargs):
            if path.name == "a.mp4":
                raise PermissionError("locked")
            return real(path, *args, **kwargs)

        with mock.patch.object(pathlib.Path, "open", locked):
            evidence = media.extract(self.tmp / "a.mp4", self.tmp / "out", self.tmp)
        self.assertIn("locked", evidence["failures"]["input"])

    def test_photos_in_the_video_container_are_refused(self):
        for brand in (b"heic", b"mif1", b"avif"):
            with self.assertRaises(media.Rejected):
                media.sniff(b"\0\0\0\x18ftyp" + brand + b"\0\0\0\0")

    def test_a_program_in_the_current_directory_is_never_picked(self):
        name = "llama-mtmd-cli.exe" if os.name == "nt" else "llama-mtmd-cli"
        (self.tmp / name).write_bytes(b"planted")
        (self.tmp / name).chmod(0o755)
        before = os.getcwd()
        os.chdir(self.tmp)
        self.addCleanup(os.chdir, before)
        with mock.patch.dict(os.environ, {"PATH": os.pathsep.join([".", ""]), "LOCALAPPDATA": ""}):
            self.assertIsNone(media.find_llama())

    def vision(self, outdir, seconds=5000):
        """describe() with a stand-in program; returns the arguments it would have been started with."""
        (self.tmp / "models/vlm").mkdir(parents=True, exist_ok=True)
        for name in ("model.gguf", "mmproj.gguf"):
            (self.tmp / "models/vlm" / name).write_bytes(b"x")
        done = mock.Mock(returncode=0, stdout=b"a screen", stderr=b"")
        with mock.patch.object(media, "find_llama", return_value=str(self.tmp / "bin/llama-mtmd-cli")), \
                mock.patch.object(media.subprocess, "run", return_value=done) as run:
            media.describe(outdir, [{"t": 0.0, "file": "frames/frame_000.jpg"}], self.tmp / "models", seconds)
        return run.call_args

    def test_llama_runs_in_its_own_folder_with_absolute_paths_and_the_time_left(self):
        before = os.getcwd()
        os.chdir(self.tmp)
        self.addCleanup(os.chdir, before)
        call = self.vision(pathlib.Path("out"), seconds=42)
        argv, options = call.args[0], call.kwargs
        self.assertEqual(options["cwd"], os.path.realpath(self.tmp / "bin"))
        self.assertEqual(options["timeout"], 42)
        for flag in ("-m", "--mmproj", "--image"):
            self.assertTrue(os.path.isabs(argv[argv.index(flag) + 1]), flag)

    def test_a_comma_in_the_output_path_never_reaches_llama(self):
        with self.assertRaisesRegex(ValueError, "comma"):
            self.vision(self.tmp / "a,b")

    def test_a_program_in_the_model_folder_is_never_picked(self):
        name = "llama-mtmd-cli.exe" if os.name == "nt" else "llama-mtmd-cli"
        (self.tmp / "models/llama").mkdir(parents=True)
        (self.tmp / "models/llama" / name).write_bytes(b"planted")
        (self.tmp / "models/llama" / name).chmod(0o755)
        with mock.patch.dict(os.environ, {"PATH": "", "LOCALAPPDATA": ""}):
            self.assertIsNone(media.find_llama())

    def test_an_input_the_run_would_delete_is_left_alone(self):
        (self.tmp / "out/frames").mkdir(parents=True)
        source = self.tmp / "out/frames/frame_000.jpg"
        source.write_bytes(b"mine")
        with self.assertRaises(SystemExit):
            media.extract(source, self.tmp / "out", self.tmp)
        self.assertEqual(source.read_bytes(), b"mine")

    def test_wrong_arguments_do_nothing(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(media.main(["one"]), 64)


if __name__ == "__main__":
    unittest.main()
