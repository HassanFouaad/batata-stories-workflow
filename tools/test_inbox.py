"""Tests for the pictures that arrive on this computer: every promise at the top of inbox.py. Run: python tools/test_inbox.py

The workspace, its inbox and the browser's Downloads are folders made for each test. The real Downloads is never looked at.
"""
import contextlib, datetime, hashlib, io, json, os, sys, tempfile, time, unittest, unittest.mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import inbox
try: import cv2, numpy as np
except ImportError: cv2 = None

GEMINI = "Gemini_Generated_Image_{}.png"


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def seen(path): return cv2.imdecode(np.fromfile(str(path), np.uint8), cv2.IMREAD_UNCHANGED)


@unittest.skipUnless(cv2, "needs NumPy and OpenCV")
class Tray(unittest.TestCase):
    """The tool as a job starts it: from the record's folder, with an inbox in the workspace and a browser that saves somewhere."""
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.top = Path(self.tmp.name).resolve(); self.box, self.down, self.record = self.top / "inbox", self.top / "Downloads", self.top / "stories" / "tale" / "reel"; self.plates = self.record / "art" / "plates"
        for folder in (self.box, self.down, self.record): folder.mkdir(parents=True)
        (self.top / "stories" / "ledger.json").write_text("[]", encoding="utf-8"); self.before, self.now = Path.cwd(), int(time.time()); os.chdir(self.record)
        env = unittest.mock.patch.dict(os.environ, {"BATATA_HOME": str(self.top), "BATATA_DOWNLOADS": str(self.down)}); env.start(); self.addCleanup(env.stop)
    def tearDown(self): os.chdir(self.before); self.tmp.cleanup()
    def start(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), unittest.mock.patch.object(sys, "argv", ["inbox.py", *args]): code = inbox.main()
        return code, out.getvalue()
    def arrive(self, name, minutes, folder=None, size=(300, 400), data=None):
        """A picture that was saved so many minutes ago, and the code of its bytes: by that it is known again after it moved."""
        path = (folder or self.down) / name; path.write_bytes(data or cv2.imencode(path.suffix, np.random.default_rng(len(name) * 1000 + round(minutes * 7)).integers(0, 255, (size[1], size[0], 3), np.uint8))[1].tobytes()); at = self.now - minutes * 60; os.utime(path, (at, at)); return sha(path)
    def here(self, folder): return sorted(p.name for p in folder.glob("*"))
    def plate(self, name): return sha(self.plates / name)
    def refused(self, why, *args):
        """Asked for in vain: it says why, and every picture is still where it was."""
        before = self.here(self.down), self.here(self.box), self.here(self.plates); code, said = self.start("take", *args)
        self.assertEqual((code, (self.here(self.down), self.here(self.box), self.here(self.plates))), (1, before), said); self.assertTrue(said.startswith("Nothing moved. ") and why in said, said)

    # ---- which name gets which picture
    def test_the_newest_picture_goes_to_the_last_name(self):
        first, second, third = (self.arrive(GEMINI.format(n), m) for n, m in (("x", 9), ("x (1)", 6), ("x (2)", 3))); code, said = self.start("take", "gate", "crew"); self.assertEqual(code, 0, said)
        self.assertEqual((self.plate("gate.png"), self.plate("crew.png")), (second, third)); self.assertEqual(self.here(self.down), [GEMINI.format("x")])      # moved, not copied, and the oldest still waits
        self.assertEqual([row.split()[0] for row in said.splitlines()], ["art/plates/gate.png", "art/plates/crew.png"]); self.assertIn("300 x 400  from " + GEMINI.format("x (2)"), said)
        self.start("take", "wall"); self.assertEqual(self.plate("wall.png"), first)
    def test_both_folders_stand_in_one_line(self):
        early, late = self.arrive("scan.jpg", 8, self.box), self.arrive(GEMINI.format("x"), 5); self.start("take", "one", "two"); self.assertEqual((self.plate("one.jpg"), self.plate("two.png")), (early, late))
    def test_a_picture_keeps_its_bytes_and_a_webp_becomes_a_png(self):
        photo = self.arrive("Generated Image a.jpeg", 5); self.start("take", "photo"); self.assertEqual((self.here(self.plates), self.plate("photo.jpg")), (["photo.jpg", "photo.json"], photo))
        self.arrive("generated_image_b.webp", 4); want = seen(self.down / "generated_image_b.webp"); self.start("take", "web"); self.assertEqual((self.plates / "web.png").read_bytes()[:4], b"\x89PNG"); self.assertTrue(np.array_equal(seen(self.plates / "web.png"), want))

    # ---- which pictures count
    def test_downloads_gives_only_what_a_painter_named(self):
        for name in ("holiday.png", "invoice-gemini_generated_image.jpg", "Gemini_Generated_Image_x.pdf", "Gemini_Generated_Image_y.png.crdownload"): self.arrive(name, 2, data=b"private")
        self.assertIn("no picture arrived", self.start("waiting")[1]); self.refused("1 pictures were asked for and 0 arrived", "gate")
        self.arrive("holiday.png", 2, self.box); self.arrive("GEMINI_generated_image_z.PNG", 1); self.assertEqual([row.split("  ")[0] for row in self.start("waiting")[1].splitlines()], ["holiday.png", "GEMINI_generated_image_z.PNG"])      # in the inbox any picture counts
    def test_minutes_say_how_far_back_it_looks(self):
        old = self.arrive(GEMINI.format("old"), 45); self.arrive(GEMINI.format("new"), 5); self.refused("2 pictures were asked for and 1 arrived in the last 30 minutes", "a", "b"); self.refused("1 pictures were asked for and 0 arrived in the last 3 minutes", "a", "--minutes", "3")
        self.assertEqual(self.start("take", "a", "b", "--minutes", "60")[0], 0); self.assertEqual(self.plate("a.png"), old)
    def test_waiting_lists_them_oldest_first_and_moves_nothing(self):
        self.arrive(GEMINI.format("late"), 2); self.arrive("scan.png", 20, self.box); late, early = ((folder / name).stat().st_size for folder, name in ((self.down, GEMINI.format("late")), (self.box, "scan.png"))); code, said = self.start("waiting"); rows = [row.split("  ") for row in said.splitlines()]; self.assertEqual(code, 0)
        clock = lambda m: datetime.datetime.fromtimestamp(self.now - m * 60).strftime("%H:%M:%S"); self.assertEqual(rows, [["scan.png", f"{early:,}", clock(20), "in inbox"], [GEMINI.format("late"), f"{late:,}", clock(2), "in Downloads"]]); self.assertEqual((self.here(self.box), len(self.here(self.down))), (["scan.png"], 1))
        said = self.start("waiting", "--minutes", "1")[1]; self.assertIn("no picture arrived in the last 1 minutes", said); self.assertIn(str(self.box), said); self.assertIn(str(self.down), said)
    def test_without_the_workspace_named_it_is_found_from_the_record_up(self):
        os.environ.pop("BATATA_HOME"); self.arrive("scan.png", 2, self.box); self.assertIn("scan.png", self.start("waiting")[1])
    def test_a_folder_that_isnt_there_is_no_problem(self):
        self.box.rmdir(); self.arrive(GEMINI.format("x"), 2); self.assertIn("in Downloads", self.start("waiting")[1]); self.assertEqual(self.start("take", "gate")[0], 0)

    # ---- every name gets its picture, or nothing moves
    def test_one_bad_picture_or_name_leaves_all_of_them_where_they_are(self):
        self.arrive(GEMINI.format("good"), 9); self.arrive(GEMINI.format("fine"), 8)
        for name in ("Crew", "../crew", "crew.png", "-crew", "", "c" * 62): self.refused("small letters, digits and hyphens", "gate", name)
        self.refused("one name of its own", "gate", "gate"); self.refused("one name of its own"); self.refused("3 pictures were asked for and 2 arrived", "a", "b", "c"); self.refused("soon", "gate", "--minutes", "soon")
        self.arrive(GEMINI.format("broken"), 2, data=b"half a downl"); self.refused("broken.png isn't a picture a film can use", "gate", "crew"); self.arrive(GEMINI.format("broken"), 2, size=(400, 255)); self.refused("isn't a picture a film can use", "gate", "crew")      # too small to film
    def test_a_painting_is_never_written_over(self):
        self.plates.mkdir(parents=True)
        for kept in ("gate.png", "crew.jpg"): (self.plates / kept).write_bytes(b"the first one")
        self.arrive(GEMINI.format("x"), 3); self.arrive(GEMINI.format("y"), 2)
        for name in ("gate", "crew"): self.refused(f"art/plates/{name} exists already", "new", name)
        self.assertEqual({(self.plates / kept).read_bytes() for kept in ("gate.png", "crew.jpg")}, {b"the first one"})
    def test_a_note_is_never_written_over_either(self):
        self.plates.mkdir(parents=True); note = self.plates / "gate.json"; note.write_text('{"licence": "own"}', encoding="utf-8"); self.arrive(GEMINI.format("x"), 2); self.start("take", "gate"); self.assertEqual(json.loads(note.read_text(encoding="utf-8")), {"licence": "own"})

    # ---- what is written down about it
    def test_the_note_has_the_source_the_size_and_the_code(self):
        arrived = self.arrive(GEMINI.format("x"), 4, size=(320, 568)); self.start("take", "gate"); note = json.loads((self.plates / "gate.json").read_text(encoding="utf-8")); self.assertEqual(self.here(self.plates), ["gate.json", "gate.png"])
        self.assertEqual({k: note[k] for k in ("file", "saved_as", "size", "sha256", "licence")}, {"file": "art/plates/gate.png", "saved_as": GEMINI.format("x"), "size": [320, 568], "sha256": arrived, "licence": "ai-generated"})
        self.assertIn("painter's page", note["from"]); self.assertEqual(datetime.datetime.fromisoformat(note["arrived"]).timestamp(), self.now - 4 * 60)
    def test_a_saved_copy_that_is_held_open_is_told(self):
        self.arrive(GEMINI.format("x"), 2)
        with unittest.mock.patch.object(Path, "unlink", side_effect=PermissionError("in use")): code, said = self.start("take", "gate")
        self.assertEqual((code, self.here(self.plates), len(self.here(self.down))), (0, ["gate.json", "gate.png"], 1)); self.assertIn("remove it by hand", said)
    def test_anything_else_shows_how_it_works(self):
        for args in ((), ("bring", "gate")): code, said = self.start(*args); self.assertEqual((code, "inbox.py take NAME" in said), (2, True))


if __name__ == "__main__": unittest.main()
