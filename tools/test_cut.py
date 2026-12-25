"""Tests for cutting painted figures free of what is behind them. Run: python tools/test_cut.py, or
python tools/tests.py stand

The paintings are made here: a wall with blotches and brushwork, painted twice with another grain each time, and on one of
the two a figure with the shadow it throws.
"""
import contextlib, io, os, sys, tempfile, unittest, unittest.mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
try: import cv2, cut, numpy as np
except ImportError: cut = None

WIDE, HIGH, SKIN, MAGENTA = 270, 480, (60, 120, 210), (255, 0, 255)


def noise(seed, blur): n = cv2.GaussianBlur(np.random.default_rng(seed).normal(0, 1, (HIGH, WIDE)).astype("f4"), (0, 0), blur); return n / n.std()
def wall(seed=1, colour=(70, 60, 50)):
    """Wide blotches under fine brushwork. The same seed is the same wall."""
    return np.array(colour, "f4") + (noise(seed, 6) * 9 + noise(seed + 100, 1) * 8)[..., None]
def painted(scene, seed):
    """The scene as one painting of it: with a grain of its own."""
    return np.clip(scene + np.random.default_rng(seed).normal(0, 2, scene.shape), 0, 255).astype(np.uint8)
def shape(x, y, across, down, soft=1.0):
    """A round shape from 0 to 1 with a soft edge."""
    m = np.zeros((HIGH, WIDE), "f4"); cv2.ellipse(m, (x, y), (across, down), 0, 0, 360, 1, -1); return cv2.GaussianBlur(m, (0, 0), soft)
def over(scene, mask, colour): return scene * (1 - mask[..., None]) + np.array(colour, "f4") * mask[..., None]
def moved(pic, x, y): return cv2.warpAffine(pic, np.array([[1, 0, x], [0, 1, y]], "f4"), (WIDE, HIGH), borderMode=cv2.BORDER_REPLICATE)
def jar(ground=MAGENTA, colour=SKIN, soft=2.5):
    """A figure on one flat colour, as a painter gives it for key, and how solid it is in every spot."""
    m = shape(135, 240, 60, 160, soft); return np.clip(over(np.full((HIGH, WIDE, 3), ground, "f4"), m, colour) + np.random.default_rng(1).normal(0, 1.5, (HIGH, WIDE, 3)), 0, 255).astype(np.uint8), m
def far_from(*masks): return cv2.dilate((sum(masks) > .02).astype(np.uint8), np.ones((17, 17), np.uint8)) == 0      # eight pixels or more from all of them


@unittest.skipUnless(cut, "needs NumPy and OpenCV")
class Lift(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.wall, cls.man, cls.shade = wall(), shape(100, 200, 32, 90), shape(170, 292, 60, 14, 2); cls.scene = over(cls.wall * (1 - .7 * cls.shade[..., None]), cls.man, SKIN)
        cls.pic, cls.empty, cls.away = painted(cls.scene, 7), painted(cls.wall, 8), far_from(cls.man, cls.shade)
    def solid(self, layer, mask): return int(layer[..., 3][mask > .95].min())

    def test_a_figure_comes_along_with_its_shadow_and_the_wall_stays_behind(self):
        layer, gone, rest = cut.lift(self.pic, self.empty); self.assertEqual((layer.shape, layer.dtype), ((HIGH, WIDE, 4), np.uint8)); self.assertGreater(self.solid(layer, self.man), 250); self.assertGreater(self.solid(layer, self.shade), 250)
        self.assertGreater(self.away.mean(), .7); self.assertEqual(int(layer[self.away].max()), 0); self.assertLess(max(map(abs, gone)), .3); self.assertLess(rest, 5)
        self.assertTrue(np.array_equal(layer[self.man > .95][:, :3], self.pic[self.man > .95]))      # his own paint, not a mix
    def test_two_paintings_of_the_same_place_leave_nothing(self): self.assertEqual(int(cut.lift(painted(self.wall, 9), self.empty)[0].max()), 0)
    def test_an_empty_picture_that_lies_a_little_off_is_put_back(self):
        plain = cut.lift(self.pic, self.empty)[2]
        for x, y in ((3, 2), (4, -3), (-2, 1)):
            layer, gone, rest = cut.lift(self.pic, moved(self.empty, x, y)); self.assertAlmostEqual(gone[0], x, delta=.4); self.assertAlmostEqual(gone[1], y, delta=.4)
            self.assertEqual(int(layer[..., 3][self.away].max()), 0, (x, y)); self.assertGreater(self.solid(layer, self.man), 250); self.assertLess(rest, plain + 2)
        with unittest.mock.patch.object(cut.cv2, "phaseCorrelate", return_value=((0, 0), 0)): self.assertGreater(cut.lift(self.pic, moved(self.empty, 4, -3))[2], 1.5 * plain)      # without that the whole wall would differ
    def test_an_empty_picture_of_another_size_is_fitted(self):
        layer, _, rest = cut.lift(self.pic, cv2.resize(self.empty, (WIDE * 2, HIGH * 2), interpolation=cv2.INTER_CUBIC)); self.assertEqual(int(layer[..., 3][self.away].max()), 0); self.assertGreater(self.solid(layer, self.man), 250); self.assertLess(rest, 6)
    def test_only_keeps_one_part_of_the_picture(self):
        guard = shape(225, 150, 20, 60); pic = painted(over(self.scene, guard, SKIN), 7); both = cut.lift(pic, self.empty)[0][..., 3]; self.assertGreater(min(both[200, 100], both[150, 225]), 250)
        one = cut.lift(pic, self.empty, only=[.7, .15, .3, .35])[0][..., 3]; ys, xs = np.nonzero(one); self.assertGreater(int(one[guard > .95].min()), 250); self.assertEqual(int(one[200, 100]), 0)
        self.assertTrue(xs.min() >= .7 * WIDE - 8 and ys.min() >= .15 * HIGH - 8 and ys.max() <= .5 * HIGH + 8, (xs.min(), ys.min(), ys.max()))
    def test_a_small_hole_is_closed_and_a_wide_gap_stays_open(self):
        for r, solid in ((5, True), (15, False)): hole = shape(100, 200, r, r, .5); layer = cut.lift(painted(self.scene * (1 - hole[..., None]) + self.wall * hole[..., None], 7), self.empty)[0]; self.assertEqual(int(layer[200, 100, 3]) > 250, solid, r)
    def test_a_loose_speck_is_dropped(self):
        pic = painted(over(self.scene, shape(30, 440, 2, 2, .5), SKIN), 7); self.assertEqual(int(cut.lift(pic, self.empty)[0][..., 3][self.away].max()), 0); self.assertGreater(int(cut.lift(pic, self.empty, speck=0)[0][440, 30, 3]), 200)      # it is there when specks are asked for
    def test_over_says_how_different_a_spot_has_to_be(self):
        ghost = shape(200, 100, 30, 30); pic = painted(self.scene + 12 * ghost[..., None], 7); there = [int(cut.lift(pic, self.empty, over=much)[0][100, 200, 3]) > 250 for much in (4, 10, 30)]; self.assertEqual(there, [True, False, False])
        self.assertGreater(self.solid(cut.lift(pic, self.empty, over=30)[0], self.man), 250)
    def test_grow_widens_the_edge(self): thin, wide = (int((cut.lift(self.pic, self.empty, grow=much)[0][..., 3] > 127).sum()) for much in (0, 4)); self.assertGreater(wide, 1.1 * thin)
    def test_rest_tells_the_same_wall_from_another_painting(self): self.assertLess(cut.lift(self.pic, self.empty)[2], 5); self.assertGreater(cut.lift(self.pic, painted(wall(5, (140, 150, 160)), 3))[2], 20)


@unittest.skipUnless(cut, "needs NumPy and OpenCV")
class Key(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.pic, cls.edge = jar()

    def test_the_flat_colour_is_gone_and_the_figure_is_whole(self):
        for pic, name in ((self.pic, "FF00FF"), (jar((0, 255, 0))[0], "00FF00")):
            out = cut.key(pic, name); a = out[..., 3]; self.assertEqual((int(out[self.edge < .01].max()), int(a[self.edge > .999].min())), (0, 255), name)
            self.assertTrue(np.allclose(np.median(out[self.edge > .999][:, :3], 0), SKIN, atol=3), name)
    def test_a_soft_edge_stays_soft_and_loses_the_tint(self):
        out = cut.key(self.pic).astype(int); row = out[240, 60:100, 3]; self.assertTrue((np.diff(row) >= -3).all() and ((row > 20) & (row < 235)).sum() >= 4, row)
        rim = (out[..., 3] > 100) & (out[..., 3] < 250); before, after = (np.median(p[rim][:, :3], 0) for p in (self.pic, out)); self.assertGreater(before[0], SKIN[0] + 40); self.assertTrue(np.allclose(after, SKIN, atol=8), after)      # his own colour is worked out of the mix
    def test_the_light_of_the_ground_is_taken_off_the_rim_only(self):
        out = cut.key(jar(colour=(160, 146, 160), soft=.5)[0]).astype(int); inside = cv2.distanceTransform((out[..., 3] > 250).astype(np.uint8), cv2.DIST_L2, 3); violet = lambda where: float((np.minimum(out[where][:, 0], out[where][:, 2]) - out[where][:, 1]).mean())
        self.assertGreater(violet(inside > 20), 10); self.assertLess(violet((inside > 0) & (inside < 1.6)), violet(inside > 20) - 2)      # a faint violet deep inside him is paint, and at his edge it is the ground
    def test_the_foot_fades_out(self):
        whole, faded = cut.key(self.pic)[..., 3], cut.key(self.pic, foot=.2)[..., 3].astype(int); low = np.nonzero((whole > 127).any(1))[0].max(); column = faded[low - 96:low + 1, 135]
        self.assertTrue(np.array_equal(faded[:low - 97], whole[:low - 97])); self.assertEqual(int(column[-1]), 0); self.assertTrue((np.diff(column) <= 0).all()); self.assertAlmostEqual(int(column[48]), 127, delta=6)
    def test_trim_takes_more_of_the_edge(self): self.assertGreater(int((cut.key(self.pic, trim=0)[..., 3] > 127).sum()), int((cut.key(self.pic, trim=4)[..., 3] > 127).sum()) + 200)
    def test_a_picture_that_isnt_on_the_colour_is_refused(self):
        for pic, name, why in ((np.full((60, 60, 3), 90, np.uint8), "FF00FF", "a fiftieth"), (self.pic, "FFFFFF", "strong channels"), (self.pic, "202020", "strong channels")):
            with self.assertRaises(ValueError) as stop: cut.key(pic, name)
            self.assertIn(why, str(stop.exception))


@unittest.skipUnless(cut, "needs NumPy and OpenCV")
class Desk(unittest.TestCase):
    """The tool as an agent starts it: from the record's folder, by the names of the paintings."""
    @classmethod
    def setUpClass(cls):
        place = wall(); gate = over(place, shape(100, 200, 32, 90), SKIN); empty = painted(place, 8)
        pics = {"gate.png": painted(gate, 7), "gate-again.png": painted(gate, 9), "gate-empty.png": empty, "gate-off.png": moved(empty, 3, 2), "gate-far.png": moved(empty, 12, 0), "other-wall.png": painted(wall(5, (140, 150, 160)), 3), "crowd.png": painted(over(place, shape(135, 240, 130, 220), SKIN), 7), "jar.jpg": jar()[0]}
        cls.files = {"broken.png": b"not a picture", **{name: cv2.imencode(Path(name).suffix, pic)[1].tobytes() for name, pic in pics.items()}}
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.record = Path(self.tmp.name).resolve() / "tale" / "reel"; (self.record / "art" / "plates").mkdir(parents=True); self.before = Path.cwd(); os.chdir(self.record)
        for name, data in self.files.items(): (self.record / "art" / "plates" / name).write_bytes(data)
    def tearDown(self): os.chdir(self.before); self.tmp.cleanup()
    def start(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), unittest.mock.patch.object(sys, "argv", ["cut.py", *args]): code = cut.main()
        return code, out.getvalue()
    def layers(self): return sorted(p.name for p in (self.record / "art" / "layers").glob("*"))
    def layer(self, name): return cv2.imdecode(np.fromfile(str(self.record / "art" / "layers" / name), np.uint8), cv2.IMREAD_UNCHANGED)

    def test_lift_writes_a_layer_and_says_where_the_figure_is(self):
        code, said = self.start("lift", "gate", "gate-empty", "--as", "crew"); self.assertEqual((code, self.layers()), (0, ["crew.png"]), said); self.assertEqual(self.layer("crew.png").shape, (HIGH, WIDE, 4))
        self.assertRegex(said, r"^art/layers/crew\.png  270 x 480\. The figures cover 8% of it, from 0\.24,0\.2\d to 0\.5\d,0\.6\d\n$"); self.assertNotIn("Warning", said)
    def test_without_a_name_the_layer_is_called_like_the_painting(self): self.start("lift", "gate", "gate-empty", "--only", "0,0,1,0.4"); self.assertEqual(self.layers(), ["gate.png"]); self.assertEqual((int(self.layer("gate.png")[160, 100, 3]) > 250, int(self.layer("gate.png")[230, 100, 3])), (True, 0))
    def test_the_other_numbers_reach_the_cut(self):
        with unittest.mock.patch.object(cut, "lift", wraps=cut.lift) as asked: self.start("lift", "gate", "gate-empty", "--over", "14", "--grow", "3", "--speck", "0.002")
        self.assertEqual(asked.call_args.args[2:], (14.0, 3, .002, None))
    def test_a_small_shift_is_told_and_a_big_one_is_a_warning(self):
        code, said = self.start("lift", "gate", "gate-off"); self.assertEqual(code, 0); self.assertRegex(said, r"gate-off lay [23]\.\d+, [12]\.\d+ pixels off and was moved onto gate"); self.assertNotIn("Warning", said)
        code, said = self.start("lift", "gate", "gate-far"); self.assertEqual(code, 0); self.assertRegex(said, r"Warning: gate-far lies 1[12]\.\d+, -?0\.\d+ pixels off gate\. That's too far to mend"); self.assertNotIn("was moved", said)
    def test_another_painting_and_a_crowd_are_warnings(self):
        self.assertIn("They may not be the same painting", self.start("lift", "gate", "other-wall")[1]); said = self.start("lift", "crowd", "gate-empty")[1]; self.assertIn("more than half of the picture came along", said)
    def test_what_cannot_be_lifted_writes_nothing(self):
        for args, why in ((("gate", "gate-again"), "gate and gate-again show the same thing"), (("gate",), "takes two names"), (("gate", "gate-empty", "jar"), "takes two names"), (("gate", "nowhere"), "there's no art/plates/nowhere.png or .jpg"), (("gate", "broken"), "isn't a picture that can be opened"),
                          (("gate", "gate-empty", "--only", "0,0,1"), "takes four numbers"), (("gate", "gate-empty", "--over", "much"), "much"), (("gate", "gate-empty", "--as", "../../../away"), "points outside")):
            code, said = self.start("lift", *args); self.assertEqual((code, self.layers()), (1, []), said); self.assertTrue(said.startswith("Nothing was cut. ") and why in said, said)
        self.assertFalse((self.record.parent / "away.png").exists() or (self.record.parents[1] / "away.png").exists())
    def test_key_writes_a_layer_for_every_name(self):
        code, said = self.start("key", "jar", "--foot", "0.1"); self.assertEqual((code, self.layers()), (0, ["jar.png"]), said); self.assertRegex(said, r"^art/layers/jar\.png  270 x 480\. The figure covers 2\d% of it, from 0\.2\d,0\.1\d to 0\.7\d,0\.7\d\n$")
        out = self.layer("jar.png"); self.assertEqual((out.shape, int(out[5, 5, 3]), int(out[240, 135, 3])), ((HIGH, WIDE, 4), 0, 255))
        with unittest.mock.patch.object(cut, "key", wraps=cut.key) as asked: self.start("key", "jar", "jar", "--colour", "#FF00FF", "--trim", "2")
        self.assertEqual([c.args[1:] for c in asked.call_args_list], [("FF00FF", 2.0, 0.0)] * 2)
    def test_what_cannot_be_keyed_says_why(self):
        for name, why in (("gate", "a fiftieth"), ("nowhere", "there's no art/plates/nowhere"), ("broken", "isn't a picture")): code, said = self.start("key", name); self.assertEqual((code, self.layers()), (1, []), said); self.assertIn(why, said)
    def test_a_bad_name_after_a_good_one_is_told_as_it_is(self):
        code, said = self.start("key", "jar", "gate"); self.assertEqual(code, 1); self.assertEqual("Nothing was cut" in said, self.layers() == [], said)
    def test_anything_else_shows_how_it_works(self):
        for args in ((), ("lift",), ("paste", "gate")): code, said = self.start(*args); self.assertEqual((code, "cut.py lift NAME EMPTY" in said), (2, True))


if __name__ == "__main__": unittest.main()
