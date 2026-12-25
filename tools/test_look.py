"""Tests for look.py's export names, picture grids and film sheets. Run: python tools/test_look.py"""
import contextlib, io, os, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import look
try: import cv2, numpy as np
except ImportError: cv2 = None


class Desk(unittest.TestCase):
    """Run the command from a temporary record. Even export: points into the temporary folder."""
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        home = Path(tmp.name).resolve(); self.exports = home / "exports"; self.exports.mkdir()
        record = home / "stories" / "tale" / "reel"; record.mkdir(parents=True)
        env = patch.dict(os.environ, BATATA_HOME=str(home)); env.start(); self.addCleanup(env.stop)
        self.addCleanup(os.chdir, Path.cwd()); os.chdir(record)

    def start(self, *args, code=0):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), patch.object(sys, "argv", ["look.py", *args]): result = look.main()
        self.assertEqual(result, code, out.getvalue())
        return out.getvalue()


class Exports(Desk):
    def test_search_returns_names_that_lines_can_open(self):
        (self.exports / "a.srt").write_text("1\nLamp\n", encoding="utf-8-sig")
        (self.exports / "b.csv").write_text("shot,lamp\n", encoding="utf-8")
        (self.exports / "c.bin").write_bytes(b"lamp")
        found = self.start("find", "lamp", "export:", "--any-case")
        self.assertEqual(found, "export:a.srt:2: Lamp\nexport:b.csv:1: shot,lamp\n")
        self.assertEqual(self.start("find", "Lamp", "export:a.srt"), "export:a.srt:2: Lamp\n")
        self.assertEqual(self.start("lines", found.split(":2:")[0], "2", "2"), "2\tLamp\n(the file has 2 lines)\n")

    def test_grid_is_still_a_search_term(self):
        Path("notes.txt").write_bytes(b"sheet --grid\n")
        self.assertEqual(self.start("find", "--grid", "notes.txt"), "notes.txt:1: sheet --grid\n")

    def test_tree_finds_exports_above_the_record_without_a_home_setting(self):
        os.environ.pop("BATATA_HOME")
        (self.exports / "proofs").mkdir(); (self.exports / "proofs" / "one.csv").write_bytes(b"abc")
        self.assertIn("proofs/  (1)\n  one.csv  3  ", self.start("tree", "export:"))

    def test_export_stays_inside_the_named_folder_and_never_creates_it(self):
        self.assertIn("points outside", self.start("tree", "export:..", code=1))
        self.exports.rmdir()
        self.assertIn("no exports folder", self.start("tree", "export:", code=1))
        self.assertFalse(self.exports.exists())


def picture(path, raw):
    cv2.imencode(".png", raw)[1].tofile(str(path))


def read(path):
    return cv2.imdecode(np.fromfile(str(path), np.uint8), cv2.IMREAD_COLOR)


@unittest.skipUnless(cv2, "needs NumPy and OpenCV")
class Pictures(Desk):
    def test_grid_rules_each_picture_in_tenths(self):
        source = self.exports / "plate.png"; picture(source, np.full((200, 300), 40, np.uint8))
        before = source.read_bytes()
        said = self.start("sheet", "proofs/grid.jpg", "export:plate.png", "export:plate.png", "--grid", "--high", "200")
        self.assertIn("2 pictures, 612 x 228", said)
        page = read("proofs/grid.jpg"); self.assertEqual(page.shape, (228, 612, 3))
        for left in (0, 306):
            body = page[28:, left:left+300]
            self.assertGreater(body[90, 90].mean(), 150)     # x = .3
            self.assertGreater(body[80, 105].mean(), 150)    # y = .4
            self.assertLess(body[90, 105].mean(), 60)
        self.assertEqual(source.read_bytes(), before)

    def test_small_crop_keeps_whole_picture_coordinates_on_both_axes(self):
        raw = np.full((400, 400, 3), 220, np.uint8); raw[164:224, 128:228] = 40
        picture("plate.png", raw)
        with patch.object(cv2, "putText", wraps=cv2.putText) as text:
            self.start("sheet", "part.jpg", "plate.png", "--crop", ".32,.41,.25,.15", "--high", "120", "--grid")
        body = read("part.jpg")[28:, :200]
        self.assertEqual(body.shape, (120, 200, 3))
        self.assertGreater(body[64, 104].mean(), 150)    # x = .45: .13 into a .25 crop
        self.assertGreater(body[56, 120].mean(), 150)    # y = .48: .07 into a .15 crop
        self.assertLess(body[64, 120].mean(), 60)
        self.assertTrue({".45", ".48", "plate.png"} <= {call.args[1] for call in text.call_args_list})

    def test_grid_follows_the_pixels_actually_cut_out(self):
        # .22 to .72 of 20 pixels rounds to columns 4 to 14. The centre is 6 columns in.
        raw = np.full((20, 20), 40, np.uint8)
        body = look.cell(raw, "p", 200, [.22, 0, .5, .5], grid=True)[28:]
        self.assertGreater(body[90, 120].mean(), 150)
        self.assertLess(body[90, 112].mean(), 60)

    def test_sheet_preserves_proportions_and_composites_transparency(self):
        picture("grey.png", np.full((32, 64), 160 * 257, np.uint16))
        alpha = np.full((32, 32, 4), 255, np.uint8); alpha[:, :16, 3] = 0; picture("alpha.png", alpha)
        self.start("sheet", "page.jpg", "grey.png", "alpha.png", "--high", "32", "--across", "1")
        page = read("page.jpg"); self.assertEqual(page.shape, (120, 70, 3))
        for y, x, value in ((44, 32, 160), (104, 8, 110), (104, 24, 255), (104, 48, 24)):
            self.assertAlmostEqual(page[y, x].mean(), value, delta=4)

    def test_export_is_read_only_even_for_sheet_output(self):
        picture("p.png", np.full((16, 16), 50, np.uint8))
        kept = self.exports / "keep.jpg"; kept.write_bytes(b"keep")
        self.start("sheet", "export:keep.jpg", "p.png", "--high", "16", code=1)
        self.assertEqual(kept.read_bytes(), b"keep")

    def test_empty_and_out_of_picture_crops_fail_cleanly(self):
        picture("p.png", np.full((16, 16, 3), 50, np.uint8))
        for crop in ("0,0,0,1", "0,0,1,.001", ".8,0,.5,1", "-.2,0,1,1"):
            with self.subTest(crop=crop):
                self.assertIn("crop", self.start("sheet", "no.jpg", "p.png", "--crop", crop, "--grid", code=1))
                self.assertFalse(Path("no.jpg").exists())

    def test_empty_picture_and_zero_height_are_reported(self):
        Path("p.png").write_bytes(b"")
        self.assertIn("p.png", self.start("sheet", "no.jpg", "p.png", code=1))
        picture("p.png", np.full((16, 16, 3), 50, np.uint8))
        self.assertIn("high", self.start("sheet", "no.jpg", "p.png", "--high", "0", code=1))
        self.assertFalse(Path("no.jpg").exists())


@unittest.skipUnless(cv2, "needs NumPy and OpenCV")
class Frames(Desk):
    def setUp(self):
        super().setUp()
        # Two seconds of raw YUV. Each frame is black on the left and a different grey on the right.
        with (self.exports / "short.y4m").open("wb") as film:
            film.write(b"YUV4MPEG2 W96 H48 F4:1 Ip A1:1 C420jpeg\n")
            for i in range(8):
                row = bytes([16]) * 48 + bytes([32 + 24 * i]) * 48
                film.write(b"FRAME\n" + row * 48 + bytes([128]) * (96 * 48 // 2))

    def test_interval_includes_from_excludes_to_and_wraps_rows(self):
        said = self.start("frames", "page.jpg", "export:short.y4m", "--from", ".25", "--to", "1.75", "--every", ".5", "--high", "48", "--across", "2")
        self.assertIn("3 frames from a film of 2.0 s at 4 a second, 204 x 152", said)
        page = read("page.jpg"); self.assertEqual(page.shape, (152, 204, 3))
        for y, x, grey in ((52, 72, 46), (52, 174, 102), (128, 72, 158)):
            self.assertAlmostEqual(page[y, x].mean(), grey, delta=6)
            self.assertLess(page[y, x-48].mean(), 8)

    def test_named_times_override_interval_and_keep_order_crop_and_grid(self):
        with patch.object(cv2, "putText", wraps=cv2.putText) as text:
            self.start("frames", "page.jpg", "export:short.y4m", "--at", "1.5,.25", "--from", "1", "--crop", ".5,0,.5,1", "--grid", "--high", "120")
        page = read("page.jpg"); self.assertEqual(page.shape, (148, 252, 3))
        self.assertEqual([c.args[1] for c in text.call_args_list if c.args[1].endswith("s")], ["1.5s", "0.25s"])
        self.assertAlmostEqual(page[28+66, 42].mean(), 186, delta=8)
        self.assertAlmostEqual(page[28+66, 126+42].mean(), 46, delta=8)
        self.assertGreater(page[28+66, 126+48].mean(), 150)

    def test_interval_stops_at_the_end_of_the_film(self):
        self.assertIn("2 frames", self.start("frames", "page.jpg", "export:short.y4m", "--to", "10", "--high", "32"))

    def test_from_and_at_pick_the_same_frame_near_a_rounding_boundary(self):
        for option in ("--from", "--at"):
            with self.subTest(option=option):
                self.start("frames", "page.jpg", "export:short.y4m", option, ".1254", "--to", ".25", "--high", "48")
                self.assertAlmostEqual(read("page.jpg")[52, 72].mean(), 46, delta=6)

    def test_exactly_120_frames_fit(self):
        said = self.start("frames", "page.jpg", "export:short.y4m", "--every", ".0125", "--to", "1.5", "--high", "16")
        self.assertIn("120 frames", said)
        self.assertEqual(read("page.jpg").shape, (660, 304, 3))

    def test_empty_and_oversized_requests_leave_no_sheet(self):
        for option, value in (("--every", "0"), ("--from", "2"), ("--at", ","), ("--every", ".01"), ("--at", "0," * 121)):
            with self.subTest(option=option, value=value):
                said = self.start("frames", "no.jpg", "export:short.y4m", option, value, code=1)
                self.assertIn("nothing to show" if value in ("0", "2") else "1 to 120", said)
                self.assertFalse(Path("no.jpg").exists())

    def test_non_finite_times_are_reported(self):
        for option, value in (("--at", "inf"), ("--every", "nan"), ("--from", "-inf"), ("--to", "inf")):
            with self.subTest(option=option):
                self.assertIn("finite", self.start("frames", "no.jpg", "export:short.y4m", option, value, code=1))
                self.assertFalse(Path("no.jpg").exists())

    def test_failed_crop_releases_the_film(self):
        film = cv2.VideoCapture(str(self.exports / "short.y4m")); self.addCleanup(film.release)
        with patch.object(cv2, "VideoCapture", return_value=film):
            self.assertIn("crop", self.start("frames", "no.jpg", "export:short.y4m", "--crop", "0,0,0,1", code=1))
        self.assertFalse(film.isOpened())
        self.assertFalse(Path("no.jpg").exists())


if __name__ == "__main__": unittest.main()
