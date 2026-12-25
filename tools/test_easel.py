"""Offline tests for the local painter. Run: python -B tools/test_easel.py

Only the manifest is real. An empty set of files stands in for the installation,
and a stub returns tiny PNGs in place of the engine. No model or GPU is used.
"""
import contextlib, datetime, hashlib, io, json, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import easel
try: import cv2, numpy as np
except ImportError: cv2 = None


def png(width, height, blank=False):
    img = np.zeros((height, width, 3), np.uint8)
    img[:] = (8, 30, 90)
    if not blank: img[:height // 2] = (130, 150, 200)
    return cv2.imencode(".png", img)[1].tobytes()


class Easel(unittest.TestCase):
    def setUp(self):
        stack = contextlib.ExitStack(); self.addCleanup(stack.close)
        top = Path(stack.enter_context(tempfile.TemporaryDirectory())).resolve()
        self.folder = top / "a film"; self.plates = self.folder / "art" / "plates"
        self.plates.mkdir(parents=True)
        self.prompt = self.plates / "lamp.txt"
        self.prompt.write_text("\ufeff  A clay lamp, نور.\n", encoding="utf-8")

        rows = easel.fetch.programs()
        self.app = top / "Tools" / "sdcpp" / (rows["sdcpp"]["program"] + ".exe")
        self.models = [top / "Tools" / "klein" / f["url"].rsplit("/", 1)[1] for f in rows["klein"]["files"]]
        for path in [self.app, *self.models]:
            path.parent.mkdir(parents=True, exist_ok=True); path.touch()
        stack.enter_context(mock.patch.object(easel.fetch, "home", return_value=top))
        stack.enter_context(mock.patch.object(easel.fetch, "get", side_effect=AssertionError("unexpected download")))
        stack.enter_context(mock.patch.object(easel.fetch.urllib.request, "urlopen", side_effect=AssertionError("unexpected request")))
        self.run_engine = stack.enter_context(mock.patch.object(easel.subprocess, "run", side_effect=AssertionError("unexpected painter")))

    def start(self, *args, command="one"):
        text = io.StringIO()
        with contextlib.redirect_stdout(text), contextlib.redirect_stderr(text):
            code = easel.main([command, str(self.folder), *args])
        return code, text.getvalue()

    def engine(self, data, code=0):
        def run(cmd, **options):
            part = Path(cmd[cmd.index("-o") + 1])
            self.assertTrue(part.is_relative_to(self.folder))
            if data is not None: part.write_bytes(data)
            return subprocess.CompletedProcess(cmd, code, "", "engine failed" if code else "")
        self.run_engine.side_effect = run

    def test_every_local_file_is_required(self):
        for path in [self.app, *self.models]:
            with self.subTest(file=path.name):
                path.unlink()
                code, said = self.start("lamp")
                self.assertEqual(code, 1); self.assertIn(path.stem, said)
                path.touch()
        self.run_engine.assert_not_called()

    def test_bad_names_sizes_seeds_or_missing_words_never_start_the_painter(self):
        for args in (("../lamp",), ("Lamp",), ("lamp.png",), ("absent",), ("lamp", "--seed", "-1"),
                     ("lamp", "--size", "512"), ("lamp", "--size", "255x512"), ("lamp", "--size", "512x513"),
                     ("lamp", "--size", "2048x256")):
            with self.subTest(args=args): self.assertEqual(self.start(*args)[0], 1)
        self.prompt.write_text("\n  ", encoding="utf-8")
        self.assertIn("lamp.txt", self.start("lamp")[1])
        self.run_engine.assert_not_called()

    def test_references_must_be_local_picture_files(self):
        other = self.folder.parent / "outside.png"; other.touch()
        for ref in (str(other), "../outside.png", "art/plates/lamp.txt", "missing.jpg"):
            with self.subTest(ref=ref): self.assertEqual(self.start("lamp", "--ref", ref)[0], 1)
        self.run_engine.assert_not_called()

    def test_existing_picture_or_note_is_left_alone(self):
        for ext in (".png", ".jpg", ".jpeg", ".webp", ".json", ".png.json"):
            with self.subTest(ext=ext):
                old = self.plates / ("lamp" + ext); old.write_bytes(b"kept")
                code, said = self.start("lamp")
                self.assertEqual(code, 1); self.assertIn("exists already", said)
                self.assertEqual(old.read_bytes(), b"kept"); old.unlink()
        self.run_engine.assert_not_called()

    def test_exclusive_create_also_protects_a_picture_that_arrived_after_the_check(self):
        old = self.plates / "lamp.png"; old.write_bytes(b"kept")
        with mock.patch.object(easel, "taken", return_value=False), self.assertRaises(FileExistsError):
            easel.save(old, b"new", {"file": "lamp.png"})
        self.assertEqual(old.read_bytes(), b"kept")
        self.assertFalse(old.with_suffix(".json").exists())

    def test_missing_pixel_checker_stops_before_painting(self):
        with mock.patch.dict(sys.modules, {"cv2": None}): code, said = self.start("lamp")
        self.assertEqual(code, 1); self.assertIn("OpenCV", said)
        self.run_engine.assert_not_called()

    @unittest.skipUnless(cv2, "needs NumPy and OpenCV")
    def test_one_uses_ordered_references_and_records_the_unchanged_bytes(self):
        refs = ["art/plates/b.png", "art/plates/a.png"]
        for name in refs: (self.folder / name).write_bytes(png(256, 256))
        data = png(256, 384); self.engine(data)
        code, said = self.start("lamp", "--ref", refs[0], "--size", "256x384", "--ref", refs[1], "--seed", "23")
        self.assertEqual(code, 0, said); self.run_engine.assert_called_once()
        cmd = self.run_engine.call_args.args[0]
        self.assertEqual(cmd[0], str(self.app))
        self.assertEqual([cmd[cmd.index(flag) + 1] for flag in ("-p", "-W", "-H", "-s")], ["A clay lamp, نور.", "256", "384", "23"])
        self.assertEqual([cmd[i + 1] for i, arg in enumerate(cmd) if arg == "-r"], [str(self.folder / r) for r in refs])
        self.assertEqual((self.plates / "lamp.png").read_bytes(), data)
        note = json.loads((self.plates / "lamp.json").read_text(encoding="utf-8"))
        self.assertEqual(note["file"], "art/plates/lamp.png"); self.assertEqual(note["sha256"], hashlib.sha256(data).hexdigest())
        self.assertEqual((note["size"], note["seed"], note["refs"], note["words"]), ([256, 384], 23, refs, "A clay lamp, نور."))
        self.assertIn("Klein", note["from"]); self.assertEqual(note["licence"], "ai-generated")
        self.assertIsNotNone(datetime.datetime.fromisoformat(note["arrived"]).tzinfo)
        self.assertFalse((self.plates / "lamp.png.json").exists())

    @unittest.skipUnless(cv2, "needs NumPy and OpenCV")
    def test_failures_and_blank_or_wrong_size_results_leave_no_picture_or_note(self):
        for data, code, reason in ((b"partial", 1, "engine failed"), (None, 0, "no usable"), (b"bad", 0, "readable PNG"),
                                   (png(384, 256), 0, "Expected"), (png(256, 384, blank=True), 0, "blank")):
            with self.subTest(reason=reason):
                self.engine(data, code)
                status, said = self.start("lamp", "--size", "256x384")
                self.assertEqual(status, 1); self.assertIn(reason, said)
                self.assertEqual(list(self.plates.iterdir()), [self.prompt])

    @unittest.skipUnless(cv2, "needs NumPy and OpenCV")
    def test_time_needs_no_prompt_and_keeps_previous_tests_out_of_plates(self):
        self.prompt.unlink(); self.engine(png(512, 512))
        proofs = self.folder / "proofs"
        for n in (1, 2):
            code, said = self.start(command="time")
            self.assertEqual(code, 0, said); self.assertIn("512 x 512", said)
            self.assertTrue((proofs / f"easel-time-{n:02}.png").is_file())
            note = json.loads((proofs / f"easel-time-{n:02}.json").read_text(encoding="utf-8"))
            self.assertEqual((note["size"], note["seed"], note["refs"]), ([512, 512], 11, []))
        self.assertEqual(list(self.plates.iterdir()), [])


if __name__ == "__main__": unittest.main()
