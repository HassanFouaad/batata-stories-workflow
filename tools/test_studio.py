"""Tests for the drawing desk. Run: python tools/test_studio.py

Most need only NumPy and OpenCV. The last class draws real figures and is skipped when Blender isn't found.
"""
import contextlib, io, json, math, os, struct, sys, tempfile, unittest, unittest.mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import batata as b, studio
try: import cv2, ink, numpy as np
except ImportError: ink = None

ROOT = Path(b.__file__).resolve().parents[1]

def film(folder):
    """A tiny film with one shot of 48 frames that starts at frame 24."""
    b.save(folder / "words.json", [{"id": f"w{i + 1}", "line": "l1", "t": "كلمة", "in": 1 + i * .5, "out": 1.3 + i * .5, "g": 1} for i in range(4)])
    b.save(folder / "episode.json", {"id": "x", "format": "reel", "treatment": "pencil", "fps": 24, "cast": "cast.json", "claims": [], "lines": [{"id": "l1", "text": "x"}], "cues": {"turn": "w3"}, "total": "72",
                                      "shots": [{"id": "s1", "from": "0", "to": "24"}, {"id": "s2", "from": "24", "to": "72", "who": "him"}], "reveal": {"from": "0", "full": "0", "clear_until": "72"}})
    b.save(folder / "cast.json", {"people": [{"id": "him", "body": {"age": .6}, "wears": ["kilt"]}]}); (folder / "takes").mkdir()
    b.save(folder / "takes" / "s2.json", {"camera": [{"from": [3, -3, 1], "at": [0, 0, .8]}], "props": [{"use": "floor"}, {"use": "letter", "keys": [{"at": [0, -.3, 1]}, {"when": "turn", "at": [0, -.4, 1.1]}]}],
                                          "people": [{"who": "him", "keys": [{"when": 0, "pose": "stand"}, {"when": "turn+4", "pose": "tired", "face": {"worry": 1}, "hands": {"R": {"hold": "letter"}}}]}]})


class Recipes(unittest.TestCase):
    def setUp(self): self.tmp = tempfile.TemporaryDirectory(); self.folder = Path(self.tmp.name); film(self.folder)
    def tearDown(self): self.tmp.cleanup()
    def test_cues_become_frames_of_the_shot(self):
        job = studio.resolve(self.folder, "s2"); self.assertEqual((job["first"], job["length"], [k["f"] for k in job["people"][0]["keys"]], [k["f"] for k in job["props"][1]["keys"]]), (24, 48, [0, 28], [0, 24]))
    def test_a_pose_can_be_changed_in_one_place(self):
        last = studio.resolve(self.folder, "s2")["people"][0]["keys"][-1]; self.assertEqual((last["face"]["worry"], last["face"]["shut"], last["hands"]["R"]["hold"], last["hands"]["L"]["shape"]), (1, .25, "letter", "rest"))
    def test_every_name_is_filled_in(self):
        job = studio.resolve(self.folder, "s2"); self.assertIn("parts", job["props"][1]); self.assertEqual(job["people"][0]["wears"][0]["type"], "wrap"); self.assertEqual(job["look"]["style"], "pencil")
    def test_unknown_name_lists_what_there_is(self):
        with self.assertRaises(SystemExit) as err: studio.pick(studio.library(), "poses", "fly")
        self.assertIn("sit_ground", str(err.exception))
    def test_shared_library_grows_and_wins(self):
        b.save(self.folder / "ledger.json", []); b.save(self.folder / "new.json", {"poses": {"stand": {"root": {"at": [0, 0, .5]}}, "bow": {"root": {"at": [0, 0, .9]}}}})
        with contextlib.redirect_stdout(io.StringIO()):
            for name in ("stand", "bow"):
                with unittest.mock.patch.object(sys, "argv", ["studio.py", "keep", str(self.folder), "poses", name]): studio.main()
        lib = studio.library(self.folder); self.assertEqual((lib["poses"]["stand"]["root"]["at"][2], "bow" in lib["poses"], "kneel" in lib["poses"]), (.5, True, True))
    def test_every_starter_pose_is_whole(self):
        for name, pose in studio.library()["poses"].items(): self.assertLessEqual({"root", "spine", "feet", "hands", "head"}, set(pose), name)
    def test_every_garment_can_be_made(self):
        for name, g in studio.library()["clothes"].items():
            self.assertIn(g["type"], ("wrap", "robe", "scarf", "ready", "hood", "band", "tails"), name)
            if g["type"] == "ready": self.assertTrue(g["file"].endswith(".mhclo") and g["kind"] in ("clothes", "hair"), name)
    def test_a_place_is_seen_by_the_camera_of_its_shot(self):
        b.save(self.folder / "takes" / "s2-place.json", {"props": [{"use": "floor"}, {"use": "jar"}]}); job = studio.resolve(self.folder, "s2-place")
        self.assertEqual((job["length"], job["on"], job["people"], job["camera"]["keys"][0]["from"], job["look"]["ground"]), (1, 1, [], [3, -3, 1], "drawn"))
    def test_anchors_are_moved_to_the_films_clock(self):
        d = self.folder / "drawn" / "s2"; d.mkdir(parents=True); b.save(d / "take.json", {"first": 24, "length": 48, "on": 2}); b.save(d / "anchors.json", {"him.foot.L": {"0": [5, 5], "46": [6, 6]}}); b.save(self.folder / "anchors.json", {"coin": {"3": [1, 1]}, "him.foot.L": {"9": [0, 0]}})
        with contextlib.redirect_stdout(io.StringIO()), unittest.mock.patch.object(sys, "argv", ["studio.py", "anchors", str(self.folder)]): studio.main()
        now = b.load(self.folder / "anchors.json"); self.assertEqual((sorted(now["him.foot.L"], key=int), list(now["coin"])), (["24", "25", "70", "71"], ["3"]))


class Walking(unittest.TestCase):
    def test_a_planted_foot_never_moves(self):
        for start, end, frames in (((0, 0), (0, -2.2), 52), ((1, 1), (-2, 2.2), 80)):
            keys = studio.walk(start, end, frames)
            for side in "LR":
                for p, q in zip(keys, keys[1:]):
                    if p["feet"][side]["lift"] == q["feet"][side]["lift"] == 0: self.assertAlmostEqual(math.dist(p["feet"][side]["at"], q["feet"][side]["at"]), 0, 6)
            self.assertTrue(math.dist(keys[-1]["root"]["at"][:2], end) < .05)
    def test_one_foot_is_always_down(self): self.assertTrue(all(min(k["feet"][s]["lift"] for s in "LR") == 0 for k in studio.walk((0, 0), (0, -3), 70)))
    def test_arms_swing_against_the_legs(self):
        k = studio.walk((0, 0), (0, -2.24), 52)[0]; ahead = lambda part, s: -k[part][s]["at"][1]; self.assertGreater(ahead("feet", "L"), ahead("feet", "R")); self.assertGreater(ahead("hands", "R"), ahead("hands", "L"))


class Body(unittest.TestCase):
    good = {"strain": {"him.hand.R": {"short_mm": 0, "twist": 40, "bend": 30}}, "touch": {"him.R.letter": {"0": {"touching": 90, "deepest_mm": 3, "gap_mm": 0}}}, "sizes": {"him": {"child": False, "heads_tall": 7.6, "hand_to_face": 1.0, "foot_to_forearm": 1.0}}}
    def says(self, word, **change): self.assertIn(word, " ".join(studio.problems(studio.merge(self.good, change))))
    def test_good_body(self): self.assertEqual(studio.problems(self.good), [])
    def test_arm_too_short(self): self.says("can't reach", strain={"him.hand.R": {"short_mm": 40}})
    def test_wrist_that_would_break(self): self.says("twisted", strain={"him.hand.R": {"twist": 150}}); self.says("at the wrist", strain={"him.hand.R": {"bend": 95}})
    def test_hand_near_but_not_on(self): self.says("isn't really holding", touch={"him.R.letter": {"0": {"gap_mm": 6}}})
    def test_finger_through_the_handle(self): self.says("sinks", touch={"him.R.letter": {"0": {"deepest_mm": 14}}})
    def test_five_heads_tall(self): self.says("heads_tall", sizes={"him": {"heads_tall": 4.6}})
    def test_leg_through_the_cloth(self): self.says("goes through him.galabeya in drawing 6", pierced={"him.galabeya|left leg": [6, 8]})
    def test_children_have_their_own_sizes(self): self.assertEqual(studio.problems(studio.merge(self.good, {"sizes": {"him": {"child": True, "heads_tall": 5}}})), [])


@unittest.skipUnless(ink, "needs NumPy and OpenCV")
class Drawing(unittest.TestCase):
    """A lit ball stands in for a figure, so these run without Blender."""
    def layers(self, size=400, radius=120):
        y, x = np.mgrid[0:size, 0:size].astype("f4"); X, Y = (x - size / 2) / radius, (y - size / 2) / radius; r2 = X * X + Y * Y; on = r2 < 1; Z = np.sqrt(np.clip(1 - r2, 0, 1)); L = np.clip(.6 * X - .6 * Y + .5 * Z, 0, 1) * on
        z = {"Material Index.X": np.where(on, ink.INDEX["skin"], 0), "Object Index.X": on * 1.0, "Diffuse Direct.R": L}
        for c, v in zip("XYZ", (X, -Z, -Y)): z[f"Normal.{c}"] = v * on
        for c, v in zip("XYZ", (X * .2, -Z * .2, 1 - Y * .2)): z[f"Position.{c}"] = v * on
        return {k: np.asarray(v, "f4") for k, v in z.items()}, {"frame": 0, "size": [size, size], "scale": 1, "people": [], "look": studio.library()["looks"]["pencil"]}
    def test_outlines_stay_thin(self):                             # the owner asked for this
        for name, most in (("pencil", 3.0),): self.assertLessEqual(studio.library()["looks"][name]["line"][0], most)
        z, meta = self.layers(1080, 400); img = ink.draw(z, meta); y = 540; row = img[y, :, :3].astype(int).sum(1); left = row[130:160]; right = row[925:950]; self.assertLessEqual(int((left < 170).sum()), 4); self.assertLessEqual(int((right < 170).sum()), 3)
    def test_two_tones_and_empty_paper(self):
        z, meta = self.layers(); img = ink.draw(z, meta); self.assertEqual(int(img[5, 5, 3]), 0); self.assertEqual(int(img[200, 200, 3]), 255); self.assertGreater(int(img[140, 250, :3].sum()), int(img[270, 130, :3].sum()) + 100)
    def test_same_drawing_twice(self): z, meta = self.layers(); self.assertTrue((ink.draw(z, meta) == ink.draw(z, meta)).all())
    def test_museum_has_a_dark_shape_and_a_bright_rim(self):
        z, meta = self.layers(); meta["look"] = studio.library()["looks"]["museum"]; img = ink.draw(z, meta); self.assertLess(int(img[200, 200, :3].max()), 90); self.assertGreater(int(img[..., :3].max()), 150)
    def test_cropped_layers_land_in_the_same_place(self):
        z, meta = self.layers(); whole = ink.draw(z, meta); part = {k: v[60:340, 40:360] for k, v in z.items()}; cut = ink.draw(part, dict(meta, crop=[40, 60, 360, 340])); self.assertEqual(whole.shape, cut.shape); self.assertLess(float(np.abs(whole[..., 3].astype(int) - cut[..., 3]).mean()), 1.0)
    def test_everybody_has_their_own_colours(self):
        z, meta = self.layers(); z["Material Index.X"][z["Material Index.X"] > 0] = ink.INDEX["own1"]; z["Object Index.X"][:, 200:] *= 2; meta["people"] = [{"index": 1, "head": np.eye(4).tolist(), "marks": {}, "colours": {"own1": "#A03020"}}, {"index": 2, "head": np.eye(4).tolist(), "marks": {}, "colours": {"own1": ["#2050A0", "#102850"]}}]
        img = ink.draw(z, meta)[170, :, :3].astype(int); self.assertGreater(img[185, 2], img[185, 0] + 40); self.assertGreater(img[240, 0], img[240, 2] + 40)
    def test_one_colour_is_enough(self): light, shade = ink.pair("#C08040"); self.assertTrue((shade < light).all()); self.assertGreater(shade[0] / light[0], shade[2] / light[2])
    def test_reads_what_blender_writes(self):
        a = np.arange(12, dtype="<f4").reshape(3, 4); names = ["ViewLayer.Position.X", "ViewLayer.Position.Y"]; attr = lambda n, k, v: n + b"\0" + k + b"\0" + struct.pack("<i", len(v)) + v
        chan = b"".join(n.encode() + b"\0" + struct.pack("<iiii", 2, 0, 1, 1) for n in names) + b"\0"; head = struct.pack("<II", 20000630, 2) + attr(b"channels", b"chlist", chan) + attr(b"compression", b"compression", b"\0") + attr(b"dataWindow", b"box2i", struct.pack("<4i", 0, 0, 3, 2)) + b"\0"
        rows = b"".join(struct.pack("<ii", y, 32) + a[y].tobytes() + (a[y] * 2).tobytes() for y in range(3))
        with tempfile.TemporaryDirectory() as tmp: p = Path(tmp) / "x.exr"; p.write_bytes(head + bytes(24) + rows); z = ink.read_exr(p)
        self.assertTrue((z["Position.X"] == a).all() and (z["Position.Y"] == a * 2).all())
    def test_blender_4_and_5_name_their_layers_differently(self):
        a = np.ones((1, 4), "<f4"); attr = lambda n, k, v: n + b"\0" + k + b"\0" + struct.pack("<i", len(v)) + v; chan = b"".join(n + b"\0" + struct.pack("<iiii", 2, 0, 1, 1) for n in (b"ViewLayer.DiffDir.R", b"ViewLayer.IndexMA.X", b"ViewLayer.IndexOB.X")) + b"\0"
        head = struct.pack("<II", 20000630, 2) + attr(b"channels", b"chlist", chan) + attr(b"compression", b"compression", b"\0") + attr(b"dataWindow", b"box2i", struct.pack("<4i", 0, 0, 3, 0)) + b"\0"
        with tempfile.TemporaryDirectory() as tmp: p = Path(tmp) / "x.exr"; p.write_bytes(head + bytes(8) + struct.pack("<ii", 0, 48) + a.tobytes() * 3); self.assertEqual(sorted(ink.read_exr(p)), ["Diffuse Direct.R", "Material Index.X", "Object Index.X"])


def has_blender():
    try: studio.blender(); return True
    except SystemExit: return False

@unittest.skipUnless(ink and has_blender(), "needs Blender with MPFB")
class RealFigure(unittest.TestCase):
    def test_a_man_holds_a_mallet(self):
        lib = studio.library(); key = studio.merge(studio.pick(lib, "poses", "stand"), {"f": 0, "eyes": [0, -5, 1.5], "hands": {"R": {"hold": "mallet", "at": .4}}})
        props = [dict(studio.pick(lib, "props", "floor"), id="floor", keys=[{"f": 0, "at": [0, 0, 0]}]), dict(studio.pick(lib, "props", "mallet"), id="mallet", keys=[{"f": 0, "at": [-.28, -.30, 1.15], "z": [0, -.3, 1], "x": [0, -1, 0]}])]
        job = {"shot": "t", "first": 0, "length": 1, "fps": 24, "on": 1, "size": [540, 960], "scale": 1, "look": lib["looks"]["pencil"], "lamp": {"from": [.8, -.7, .9]}, "props": props, "camera": {"keys": [{"f": 0, "from": [1.5, -4.6, 1.2], "at": [0, 0, .88], "lens": 60}]}, "people": [{"id": "him", "body": {"age": .6}, "keys": [key], "wears": [dict(studio.pick(lib, "clothes", "kilt"), id="kilt")]}], "python": sys.executable}
        with tempfile.TemporaryDirectory() as tmp:
            rep = studio.run(job, tmp); self.assertEqual(studio.problems(rep), []); grip = b.load(Path(tmp) / "anchors.json"); self.assertLess(math.dist(grip["him.grip.R"]["0"], grip["mallet.grip.R"]["0"]), 1); self.assertGreater(int((studio.picture(Path(tmp) / rep["drawings"][0])[..., 3] > 200).sum()), 20000)

    def row(self, people, tmp):
        lib = studio.library(); key = dict(studio.pick(lib, "poses", "stand"), f=0, eyes=[0, -5, 1.5]); job = {"shot": "t", "first": 0, "length": 1, "fps": 24, "on": 1, "size": [960, 540], "scale": 1, "look": lib["looks"]["pencil"], "lamp": {"from": [.8, -.7, .9]}, "props": [dict(studio.pick(lib, "props", "floor"), id="floor", keys=[{"f": 0, "at": [0, 0, 0]}])],
               "camera": {"keys": [{"f": 0, "from": [0, -6, 1.2], "at": [0, 0, .88], "lens": 50}]}, "python": sys.executable, "people": [{"id": who, "at": [x, 0], "keys": [key], "wears": [dict(studio.pick(lib, "clothes", w), id=w) for w in wears]} for who, x, wears in people]}
        return studio.run(job, tmp)
    def test_an_object_keeps_its_front(self):                      # boxes used to come out turned half round, so chairs faced backwards
        lib = studio.library(); job = {"shot": "t", "first": 0, "length": 1, "fps": 24, "on": 1, "size": [540, 540], "scale": 1, "look": lib["looks"]["pencil"], "lamp": {"from": [.8, -.7, .9]}, "people": [], "python": sys.executable,
               "props": [{"id": "sign", "parts": [{"box": [[.2, 0, 0], [.6, .1, .5]], "mat": "wood"}], "keys": [{"f": 0, "at": [0, 0, 0]}]}], "camera": {"keys": [{"f": 0, "from": [0, -4, .4], "at": [0, 0, .3], "lens": 50}]}}
        with tempfile.TemporaryDirectory() as tmp: studio.run(job, tmp); solid = studio.picture(Path(tmp) / "0000.png")[..., 3] > 250; self.assertGreater(int(solid[:, 270:].sum()), 1000); self.assertEqual(int(solid[:, :270].sum()), 0)
    def test_two_people_get_dressed_without_mixing_up(self):       # legs used to end up outside the cloth, because everybody dressed on the same spot
        with tempfile.TemporaryDirectory() as tmp: rep = self.row([("a", -.5, ["galabeya"]), ("b", .5, ["kilt"])], tmp); self.assertEqual(studio.problems(rep), [])
    def test_ready_made_clothes_are_painted_flat(self):
        with tempfile.TemporaryDirectory() as tmp:
            try: rep = self.row([("a", 0, ["overalls", "boots", "hair_short02"])], tmp)
            except SystemExit as err:
                if "isn't installed" in str(err): self.skipTest("the clothes pack isn't installed")
                raise
            self.assertEqual(len(rep["clothes"]["a.overalls"]), 2); self.assertEqual(studio.problems(rep), [])


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    unittest.main(verbosity=1)
