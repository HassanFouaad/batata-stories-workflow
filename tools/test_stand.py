"""Tests for the camera stand: painted shots, their poses, what moves by itself, and the pictures between two poses.
Run: python tools/test_stand.py, or python tools/tests.py stand

Every picture is made here, and nearly all are drawn in a frame a quarter of the real size, which takes no time. RIFE never
starts: a plain blend of the two poses stands in for it.
"""
import contextlib, io, json, math, os, sys, tempfile, unittest, unittest.mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import batata as b
try: import cv2, numpy as np, stand
except ImportError: stand = None

PLAIN = {"grade": {"bloom": 0, "contrast": 1, "saturation": 1, "lift": "#000000", "vignette": 0, "grain": 0}, "hand": 0}      # nothing is added and no hand shakes, so a colour comes out as it was painted
BASE = {"file": "art/plates/base.png"}
CLOSER = [{"when": 0, "at": [.5, .5], "zoom": 1.0}, {"when": 1.0, "at": [.6, .45], "zoom": 1.2, "ease": "line"}]              # a camera that comes nearer and goes to the right
A, B, C = ({"file": f"art/layers/man-{n}.png", "part": "man"} for n in "abc")                                                 # one man in three poses: on the left, on the right, in the middle


def put(path, pic): path.parent.mkdir(parents=True, exist_ok=True); cv2.imencode(path.suffix, pic)[1].tofile(str(path))
def read(path): return cv2.imdecode(np.fromfile(str(path), np.uint8), cv2.IMREAD_UNCHANGED)
def man(left):
    """A cut-out figure, forty wide: solid where he stands and see-through round him."""
    p = np.zeros((480, 270, 4), np.uint8); p[180:330, left:left + 40] = (60, 110, 190, 255); return p


@unittest.skipUnless(stand, "needs NumPy and OpenCV")
class Looks(unittest.TestCase):
    def shelf(self, looks=None):
        """A library of its own, with these looks or with none at all."""
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup); top = Path(tmp.name); (top / "library").mkdir()
        if looks is not None: (top / "library" / "looks.json").write_text(json.dumps(looks), encoding="utf-8")
        here = unittest.mock.patch.object(stand, "HERE", top / "tools"); here.start(); self.addCleanup(here.stop)
    def refused(self, look):
        with self.assertRaises(SystemExit) as stop: stand.dressed({"look": look})
        return str(stop.exception)
    def test_a_look_lies_under_the_film_and_the_film_wins(self):
        self.shelf({"night": {"use": "by night", "stand": {"captions": {"band": {"dark": .6, "soft": .1}}, "all": {"hand": 1.0, "grade": {"ink": 1, "grain": 2}}}}})
        got = stand.dressed({"look": "night", "captions": {"band": {"dark": .3}}, "all": {"grade": {"grain": 0}}, "shots": {"gate": {"hand": 2}}})
        self.assertEqual(got, {"look": "night", "captions": {"band": {"dark": .3, "soft": .1}}, "all": {"hand": 1.0, "grade": {"ink": 1, "grain": 0}}, "shots": {"gate": {"hand": 2}}})
    def test_a_film_without_a_look_is_left_alone(self): spec = {"all": {"hand": 1}}; self.assertIs(stand.dressed(spec), spec)
    def test_an_unknown_look_names_the_ones_there_are(self):
        self.shelf({"night": {}, "paper": {}}); said = self.refused("nite"); self.assertIn("«nite»", said); self.assertIn("night, paper", said)
        self.shelf(); self.assertIn("has: none", self.refused("night"))


@unittest.skipUnless(stand, "needs NumPy and OpenCV")
class Movement(unittest.TestCase):
    """What a value, a layer or one spot of a painting does by itself, before any camera."""
    def test_a_value_is_reached_the_way_its_own_row_says(self):
        rows = [{"f": 10, "zoom": 1.0}, {"f": 30, "zoom": 3.0, "ease": "line"}, {"f": 50, "zoom": 1.0}]
        self.assertEqual([stand.keyed(rows, f, "zoom", 9) for f in (0, 10, 15, 20, 30, 35, 40, 50, 99)], [1, 1, 1.5, 2, 3, 2.6875, 2, 1, 1])      # a straight line up, then soft at both ends
    def test_rows_without_the_thing_are_passed_over(self):
        rows = [{"f": 0, "size": 1.0}, {"f": 5, "shift": [.2, .4]}, {"f": 10, "size": 2.0, "ease": "line"}]
        self.assertEqual([stand.keyed(rows, 5, name, "nothing said") for name in ("size", "shift", "turn")], [1.5, [.2, .4], "nothing said"])
    def test_a_list_moves_part_by_part_and_a_word_changes_half_way(self):
        rows = [{"f": 0, "at": [0, 1.0], "say": "a"}, {"f": 4, "at": [1.0, 0], "say": "b", "ease": "line"}]
        self.assertEqual([[stand.keyed(rows, f, name, None) for f in (1, 3)] for name in ("at", "say")], [[[.25, .75], [.75, .25]], ["a", "b"]])
    def test_every_ease_begins_and_ends_in_its_place(self):
        for name, way in stand.WAYS.items(): self.assertAlmostEqual(way(0), 0, msg=name); self.assertAlmostEqual(way(1), 1, msg=name)

    # ---- a whole layer: 200 wide and 400 high
    def lands(self, p, f, x, y, zoom=1):
        """Where a point of the layer lands in the film when the camera only zooms."""
        return [round(float(v), 2) + 0.0 for v in stand.own(np.array([[zoom, 0, 0], [0, zoom, 0]], "f4"), p, f, 200, 400) @ [x, y, 1]]
    def test_a_layer_without_a_movement_stays_where_the_camera_puts_it(self):
        m = np.array([[2, 0, 5], [0, 2, 7]], "f4"); self.assertIs(stand.own(m, {"file": "x.png", "deep": .5, "part": "man", "stir": []}, 9, 200, 400), m)
    def test_go_shifts_by_parts_of_the_picture_under_the_cameras_zoom(self):
        p = {"go": [{"f": 0, "shift": [0, 0]}, {"f": 10, "shift": [.1, -.05], "ease": "line"}]}
        self.assertEqual([self.lands(p, f, 50, 60) for f in (0, 5, 10, 40)], [[50, 60], [60, 50], [70, 40], [70, 40]]); self.assertEqual(self.lands(p, 10, 50, 60, zoom=2), [140, 80])
    def test_size_and_turn_are_about_the_spot_that_is_named(self):
        for change, beside in (({"size": 2.0}, [70, 200]), ({"turn": 90}, [50, 210])):      # the spot lies at 50, 200. What was ten to its right is now twenty to its right, or ten below it
            p = {"about": [.25, .5], "go": [{"f": 0, **change}]}; self.assertEqual((self.lands(p, 0, 50, 200), self.lands(p, 0, 60, 200)), ([50, 200], beside), change)
    def test_a_walk_rises_twice_in_two_steps_and_never_sinks(self):
        way = [self.lands({"bob": {"high": .01, "every": 24}}, f, 0, 100)[1] for f in range(25)]; self.assertEqual([way[f] for f in (0, 6, 12, 18, 24)], [100, 96, 100, 96, 100]); self.assertEqual(max(way), 100)
    def test_sway_turns_to_and_fro_and_the_feet_stand_still(self):
        p = {"sway": {"turn": 2, "every": 40}}; lean = round(400 * math.sin(math.radians(2)), 2); self.assertEqual([self.lands(p, f, 100, 400) for f in (0, 10, 30)], [[100, 400]] * 3)
        self.assertEqual([self.lands(p, f, 100, 0)[0] for f in (0, 10, 20, 30)], [100, round(100 + lean, 2), 100, round(100 - lean, 2)])
    def test_a_breath_swells_and_goes_down_again(self):
        self.assertEqual([self.lands({"breathe": {"size": .01, "every": 40}, "about": [.5, .5]}, f, 200, 200)[0] for f in (0, 10, 20, 30)], [200, 201, 200, 199])

    # ---- one soft round spot of a painting: 160 wide and 200 high, a fine grain all over and a bright dot
    def dotted(self, x=80, r=4):
        p = np.random.default_rng(3).integers(60, 90, (200, 160, 3)).astype(np.uint8); cv2.circle(p, (x, 100), r, (250, 250, 250), -1); return p
    def stir(self, page, f=0, **spot): return stand.stirred(page, [{"at": [.5, .5], "reach": .3, **spot}], f, {})
    def dot(self, pic): ys, xs = np.nonzero(pic[..., 0] > 170); return float(xs.mean()), float(ys.mean())
    def across(self, frames, **spot):
        """How far the dot has gone to the right in each frame, to the nearest half. 1 is the whole shift of eight pixels."""
        return [round((self.dot(self.stir(self.dotted(), f, shift=[.05, 0], **spot))[0] - 80) / 4) / 2 + 0.0 for f in frames]
    def test_a_spot_that_does_nothing_gives_the_very_same_picture(self):
        page = self.dotted()
        for spot in ({}, {"size": 0, "turn": 0, "shift": [0, 0]}, {"size": .02, "every": 40}, {"go": [{"f": 10, "turn": 0}, {"f": 20, "turn": 9}]}): self.assertIs(self.stir(page, **spot), page, spot)
    def test_paint_outside_the_spot_is_never_touched(self):
        page = self.dotted(); got = self.stir(page, shift=[.05, 0]); yy, xx = np.mgrid[0:200, 0:160]; far = np.hypot(xx - 80, yy - 100) > .3 * 160 + 6
        self.assertTrue(np.array_equal(got[far], page[far])); self.assertGreater((got != page)[~far].mean(), .5); x, y = self.dot(got); self.assertAlmostEqual(x, 88, delta=.7); self.assertAlmostEqual(y, 100, delta=.7)
    def test_with_every_a_spot_swings_to_both_sides(self): self.assertEqual(self.across((0, 10, 20, 30, 40), every=40), [0, 1, 0, -1, 0])
    def test_with_go_a_spot_moves_once_and_stays_there(self):
        self.assertEqual(self.across((0, 10, 15, 20, 90), go=[{"f": 10, "shift": [0, 0]}, {"f": 20, "shift": [.05, 0], "ease": "line"}]), [0, 0, .5, 1, 1])
    def test_a_spot_can_be_wide_and_low(self):
        page = self.dotted(); ys, xs = np.nonzero((self.stir(page, reach=[.4, .1], shift=[.02, .02]) != page).any(2)); self.assertGreater(xs.max() - xs.min(), 90); self.assertLess(ys.max() - ys.min(), 2 * .1 * 200 + 10)
    def test_a_spot_grows_and_turns_about_its_middle_as_a_layer_does(self):
        big = self.dotted(r=10); self.assertGreater((self.stir(big, size=.3)[..., 0] > 170).sum(), 1.3 * (big[..., 0] > 170).sum())
        x, y = self.dot(self.stir(self.dotted(x=96), turn=30)); self.assertTrue(x < 95 and y > 104, (x, y)); self.assertGreater(self.lands({"about": [.5, .5], "go": [{"f": 0, "turn": 30}]}, 0, 116, 200)[1], 204)      # what lies to the right goes down, for both

    def test_a_picture_runs_out_on_the_sides_it_is_told_to(self):
        round_, low = stand.torn(300, 200, {"soft": .1}), stand.torn(300, 200, {"soft": .1, "sides": "b"})
        self.assertEqual([float(edge.max()) for edge in (round_[0], round_[-1], round_[:, 0], round_[:, -1], low[-1])], [0] * 5); self.assertEqual((float(round_[100:200, 70:130].min()), float(low[:240].min())), (1, 1))
        self.assertGreater(low[285:295].std(1).max(), .05)          # rough, like a dry brush, not a ruled line


@unittest.skipUnless(stand, "needs NumPy and OpenCV")
class Lines(unittest.TestCase):
    """One written line that stands for several layers, and what a shot tells about itself."""
    def kinds(self, line): return [p["flying"]["kind"] if "flying" in p else next(k for k in ("lit", "glow", "flame") if k in p) for p in stand.ready(line)]
    def test_a_fire_is_one_line_and_five_things(self): self.assertEqual(self.kinds({"fire": {"at": {"on": [.5, .6]}}}), ["lit", "glow", "smoke", "flame", "embers"])
    def test_a_fire_can_burn_with_less_smoke_or_none(self):
        self.assertEqual(self.kinds({"fire": {"at": [.5, .6], "smoke": 0}}), ["lit", "glow", "flame", "embers"]); self.assertEqual(stand.ready({"fire": {"at": [.5, .6], "smoke": .4}})[2]["flying"]["power"], .4)
    def test_a_lamp_is_a_small_flame_and_its_light(self):
        rows = stand.ready({"lamp": {"at": [.5, .6]}}); self.assertEqual(self.kinds({"lamp": {"at": [.5, .6]}}), ["lit", "flame"]); self.assertEqual((rows[1]["flame"]["kind"], rows[1]["flame"]["at"]), ("flame", [.5, .6]))
    def test_when_until_and_fade_go_on_to_every_piece(self):
        rest = {"when": 12, "until": .8, "fade": 6}
        for kind, many in (("fire", 5), ("lamp", 2)): rows = stand.ready({kind: {"at": [.5, .6]}, **rest}); self.assertEqual([{k: p.get(k) for k in rest} for p in rows], [rest] * many, kind)
    def test_the_pieces_of_a_fire_hang_above_its_foot_and_as_deep(self):
        rows = stand.ready({"fire": {"at": {"on": [.5, .6], "deep": .3}, "size": .1 * stand.H}}); spots = [next(iter(p.values()))["at"] for p in rows]
        self.assertEqual([[round(v, 3) for v in s["on"]] for s in spots], [[.5, .56], [.5, .56], [.5, .5], [.5, .6], [.5, .53]]); self.assertEqual({s["deep"] for s in spots}, {.3})
    def test_a_fire_that_dies_takes_its_light_along(self):
        keys = [{"when": 0, "power": 1}, {"when": 1.0, "power": 0}]; self.assertEqual([next(iter(p.values())).get("keys") for p in stand.ready({"fire": {"at": [.5, .6], "keys": keys, "smoke": 0, "embers": 0}})][:3], [keys] * 3)
    def test_any_other_plate_is_handed_back_as_it_is(self):
        for p in ({"file": "x.png", "when": 3}, {"mist": {"from": .5}}): self.assertEqual(stand.ready(p), [p])

    def test_a_figure_lives_when_it_moves_or_changes_its_pose(self):
        still = {"file": "art/layers/crew-a.png", "deep": .4}; self.assertEqual(stand.alive({"plates": [{"file": "art/plates/gate.jpg", "past": True}, still]}), [])
        for line in ({"go": [{"when": 0, "turn": 0}, {"when": 9, "turn": 3}]}, {"bob": {"high": .004}}, {"sway": {"turn": .4}}, {"breathe": {"size": .006}}, {"stir": [{"at": [.5, .5], "size": .01, "every": 60}]}, {"when": 4}, {"until": 4}, {"f": 28}):
            self.assertEqual(stand.alive({"plates": [dict(still, **line)]}), ["figure: crew"], line)
        self.assertEqual(stand.alive({"plates": [dict(still, until=4, part="men"), dict(still, when=4, part="men")]}), ["figure: men"])      # two poses are still one figure
    def test_what_else_moves_is_named(self):
        self.assertEqual(stand.alive({"plates": [{"fire": {"at": [.5, .6]}}]}), ["fire", "firelight"])      # one fire is two things, never five
        self.assertEqual(stand.alive({"plates": [{"mist": {}}, {"beam": {"at": [0, 0], "to": [1, 1]}}, {"dust": {}}, {"flying": {"kind": "chips", "at": [.5, .5]}}, {"glow": {"at": [.5, .5], "size": 90}}]}), ["beam", "chips", "dust", "mist"])      # a glow that doesn't flicker is only light
        self.assertEqual(stand.alive({"plates": [BASE], "mist": [{}], "beams": [], "flames": [{}], "dust": {"count": 9}, "glows": [{"flicker": .5}]}), ["dust", "flames", "glow", "mist"])
    def test_a_picture_between_two_poses_is_named_after_both(self):
        self.assertEqual([stand.between_name("art/layers/man-a.png", "art/plates/man-b.jpg", t) for t in (.5, .02, .8957)], [f"art/layers/between/man-a~man-b~{n}.png" for n in ("500", "020", "896")])


@unittest.skipUnless(stand, "needs NumPy and OpenCV")
class Stage(unittest.TestCase):
    """A record with two painted shots: gate is frames 0 to 24 and wall is 24 to 72. The cue «turn» is frame 36."""
    SIZE = (270, 480)
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup); self.reel = Path(tmp.name) / "tale" / "reel"; self.reel.mkdir(parents=True)
        size = unittest.mock.patch.multiple(stand, W=self.SIZE[0], H=self.SIZE[1]); size.start(); self.addCleanup(size.stop)
        b.save(self.reel / "episode.json", {"id": "tale", "format": "reel", "fps": 24, "claims": [], "lines": [], "cues": {"turn": "36"}, "total": "72", "caption_box": [192, 1040, 696, 208],
                                            "shots": [{"id": "gate", "from": "0", "to": "24"}, {"id": "wall", "from": "24", "to": "72", "who": "the man"}], "reveal": {"from": "0", "full": "0", "clear_until": "72"}})
        put(self.reel / BASE["file"], np.full((480, 270, 3), 90, np.uint8))
        for line, left in ((A, 40), (B, 180), (C, 110)): put(self.reel / line["file"], man(left))
    def film(self, plates, top=None, **shot):
        """The film with these plates in its second shot. top is what stand.json says beside the shots."""
        (self.reel / "stand.json").write_text(json.dumps({"all": PLAIN, **(top or {}), "shots": {"gate": {"plates": [BASE]}, "wall": {"plates": plates, **shot}}}), encoding="utf-8"); return stand.Film(self.reel)
    def chapter(self):
        """A wide shot with a red mark on the right, a spoken word and no caption box."""
        folder = self.reel.parent / "film" / "c1"; folder.mkdir(parents=True)
        b.save(folder.parent / "film.json", {"id": "tale-long", "fps": 24, "chapters": [{"id": "c1"}]})
        b.save(folder / "chapter.json", {"total": "3", "shots": [{"id": "map", "from": "0", "to": "3"}], "reveal": {"from": "0", "full": "0", "clear_until": "3"}})
        b.save(folder / "words.json", [{"id": "w1", "line": "l1", "t": "هنا", "in": 0, "out": .1, "g": 1}])
        put(folder / BASE["file"], np.full((270, 480, 3), 90, np.uint8))
        mark = np.zeros((270, 480, 4), np.uint8); mark[120:225, 360:460] = (40, 80, 190, 255); put(folder / A["file"], mark)
        plates = [BASE, dict(A, about=[.875, .75], shadow={}), {"lamp": {"at": [.2, .6], "size": 54}, "when": 2}]
        b.save(folder / "stand.json", {"all": PLAIN, "captions": {"band": {"dark": 1}}, "shots": {"map": {"plates": plates}}})
        return folder
    def start(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), unittest.mock.patch.object(sys, "argv", ["stand.py", *map(str, args)]): code = stand.main()
        return code, out.getvalue()
    def plates(self, film): return film.shots["wall"]["spec"]["plates"]
    def seen(self, film, f):
        """How red a frame is where the man stands on the left, in the middle and on the right: 90 is the bare wall and 190 is he."""
        page = film.frame(f, words=False); return [int(page[250, x, 2]) for x in (60, 130, 200)]


class Shots(Stage):
    def test_a_time_counts_from_the_shot_or_is_a_cue(self):
        film = self.film([BASE]); self.assertEqual([film.timed({"when": w}, 24, 72)["f"] for w in (0, 12, 0.5, 1.0, "turn", "turn+4", "2.5s")], [24, 36, 48, 72, 36, 40, 60])
        self.assertEqual(film.timed({"move": [{"when": 6, "zoom": 1.2}], "flying": {"starts": [0, "turn"], "loop": 24}, "until": 0.25}, 24, 72), {"move": [{"zoom": 1.2, "f": 30}], "flying": {"loop": 24, "starts": [24, 36]}, "until": 36})
    def test_a_shot_shown_longer_stretches_its_parts(self):
        self.film([BASE, dict(A, until=0.5)]); film = stand.Film(self.reel, "wall", {"wall": 96}); self.assertEqual((film.shots["wall"]["to"], self.plates(film)[1]["until"]), (120, 72))
    def test_every_look_in_the_library_can_be_worn(self):
        for name in stand.load(stand.HERE.parent / "library" / "looks.json"): film = self.film([BASE, dict(A, breathe={})], top={"look": name, "all": {}}); self.assertEqual(film.frame(30, words=False).shape, (480, 270, 3), name)

    # ---- two poses of one figure
    def test_a_new_pose_fades_in_over_the_old_one(self):
        film = self.film([BASE, dict(A, until=12), dict(B, when=12, fade=4)]); old, new = self.plates(film)[1:]
        self.assertEqual((old["swap"], old["until"], new["f"], film.wanted), (True, 24 + 12 + 3, 24 + 12, []))      # its time is longer by the other one's fade, less the frame on which the new one is whole
        self.assertEqual([self.seen(film, f) for f in (35, 36, 37, 39, 40)], [[190, 90, 90], [190, 90, 115], [190, 90, 140], [90, 90, 190], [90, 90, 190]])      # never both whole at once
    def test_a_hard_change_never_shows_the_man_twice(self):
        film = self.film([BASE, dict(A, until=12), dict(B, when=12)]); self.assertEqual([self.seen(film, f) for f in (35, 36, 37)], [[190, 90, 90], [90, 90, 190], [90, 90, 190]])
    def test_other_figures_and_other_times_are_left_alone(self):
        for later in (dict(B, when=14), dict(B, when=12, part="guard")): old, new = self.plates(self.film([BASE, dict(A, until=12), later]))[1:]; self.assertEqual((old["until"], "swap" in old, new["f"]), (36, False, 24 + later["when"]))
    def test_in_betweens_that_are_not_drawn_yet_are_asked_for(self):
        film = self.film([BASE, dict(A, until=12), dict(B, when=12, over=8, fade=3)]); old, new = self.plates(film)[1:]
        self.assertEqual((old["swap"], old["until"], new["f"]), (True, 24 + 12 + 2, 24 + 12)); self.assertEqual([w["file"] for w in film.wanted], [f"art/layers/between/man-a~man-b~{n}.png" for n in ("104", "352", "648", "896")])
        for w in film.wanted: self.assertEqual((w["shot"], w["from"], w["to"], w["base"], w["lift"], 0 < w["t"] < 1), ("wall", A["file"], B["file"], BASE["file"], 8, True))
        put(self.reel / film.wanted[0]["file"], man(110)); film = self.film([BASE, dict(A, until=12), dict(B, when=12, over=8, fade=3)]); self.assertEqual((len(film.wanted), len(self.plates(film)), self.plates(film)[1]["swap"]), (4, 3, True))      # one of the four is not enough
    def test_the_change_runs_as_its_ease_says_and_never_lands_on_a_pose(self):
        steps = lambda **more: [round(w["t"], 3) for w in self.film([BASE, dict(A, until=12), dict(B, when=12, **more)]).wanted]
        self.assertEqual((steps(over=8, ease="line"), steps(over=3, on=1, ease="line"), steps(over=5, on=2, ease="line")), ([.2, .4, .6, .8], [.25, .5, .75], [.25, .5, .75]))
        for name in stand.WAYS: self.assertTrue(all(0 < t < 1 for t in steps(over=40, on=1, ease=name)), name)
    def test_drawn_in_betweens_carry_the_man_to_his_next_pose(self):
        lines = [BASE, dict(A, until=12), dict(B, when=12, over=7, fade=3, deep=.5, bob={"high": 0})]
        for w in self.film(lines).wanted: put(self.reel / w["file"], man(110))
        film = self.film(lines); rows = self.plates(film)
        self.assertEqual([(Path(p["file"]).stem, p.get("f"), p.get("until")) for p in rows], [("base", None, None), ("man-a", None, 36), ("man-a~man-b~104", 36, 38), ("man-a~man-b~352", 38, 40), ("man-a~man-b~648", 40, 42), ("man-a~man-b~896", 42, 43), ("man-b", 43, None)])
        self.assertNotIn("swap", rows[1]); self.assertEqual([(p["part"], p["deep"], p["bob"], "fade" in p) for p in rows[2:6]], [("man", .5, {"high": 0}, False)] * 4)      # a drawing moves as its pose does, and is solid at once
        self.assertEqual([self.seen(film, f) for f in (35, 36, 42, 43)], [[190, 90, 90], [90, 190, 90], [90, 190, 90], [90, 90, 123]])      # the new pose begins its own fade where the drawings end
    def test_a_chain_of_poses_always_shows_one(self):
        lines = [BASE, dict(A, until=12), dict(B, when=12, over=8, until=30), dict(C, when=30, over=6)]
        for w in self.film(lines).wanted: put(self.reel / w["file"], man(110))
        film = self.film(lines); self.assertEqual(len(film.wanted), 4 + 3); self.assertEqual({sum(p.get("f", 24) <= f < p.get("until", 72) for p in self.plates(film) if "part" in p) for f in range(24, 72)}, {1})

    # ---- the camera and the light
    def test_frame_says_which_part_of_the_painting_is_shown(self):
        rest = self.film([BASE]); self.assertTrue(np.allclose(rest.moved(rest.shots["wall"], 30, 270, 480), [[1, 0, 0], [0, 1, 0]])); film = self.film([BASE], frame={"at": [.5, .3], "zoom": 1.25})
        for deep in (0, 1): m = film.moved(film.shots["wall"], 30, 270, 480, deep); self.assertTrue(np.allclose(m, [[1.25, 0, 135 - 1.25 * 135], [0, 1.25, 240 - 1.25 * 144]]), m)      # that spot stands in the middle, 1.25 times as big, and near and far stay on one another
    def test_what_stands_near_moves_more_than_the_far_wall(self):
        film = self.film([BASE], parallax=.6, move=[{"when": 0, "at": [.5, .5], "zoom": 1.0}, {"when": 1.0, "at": [.6, .5], "zoom": 1.0, "ease": "line"}])
        self.assertEqual([round(float(film.moved(film.shots["wall"], 48, 270, 480, deep)[0, 2]), 2) for deep in (0, .5, 1)], [-13.5, -17.55, -21.6])      # half way there: a twentieth of the width, and up to 1.6 times that
    def test_a_planted_figure_grows_and_its_feet_stay_on_their_spot(self):
        spot = [.2 * 270, .7 * 480, 1]
        for planted in (True, False):
            film = self.film([BASE, dict(A, deep=.8, about=[.2, .7], planted=planted)], move=CLOSER); shot, he = film.shots["wall"], self.plates(film)[1]; pairs = [(film.placed(shot, he, f, 270, 480), film.moved(shot, f, 270, 480, 0.0, True)) for f in (24, 48, 71)]
            slid = max(float(np.abs(m @ spot - ground @ spot).max()) for m, ground in pairs); self.assertEqual(slid > .01, not planted, slid); self.assertGreater(pairs[-1][0][0, 0], pairs[-1][1][0, 0] + .05)
    def test_base_coverage_and_lower_image(self):
        import framing
        self.assertEqual(list(framing.bounds(self.film([BASE]))), [])
        bad = self.film([BASE], move=[{"when": 0, "at": [.5, .7], "zoom": 1}])
        self.assertEqual([f for sid, f, margin in framing.bounds(bad)], list(range(24, 72)))
        pixels = np.full((100, 50, 3), 150, np.uint8)
        pixels[70:, :] = 12
        self.assertEqual(framing.levels(pixels), (12.0, 1.0))
        pixels[70:, :25] = 14
        self.assertEqual(framing.levels(pixels), (13.0, .5))

    def test_the_picture_returns_below_the_words_by_default(self):
        film = self.film([BASE]); dark = film.veil({"from": .5, "to": .7, "soft": .05, "dark": .6,"below":1})[..., 0]; back = film.veil({"from": .5, "to": .7, "soft": .05, "dark": .6})[..., 0]
        self.assertEqual(float(dark[:228].min()), 1); self.assertTrue(np.allclose(dark[276:], .4)); rows = dark.mean(1); self.assertTrue((np.diff(rows) <= 1e-6).all())
        self.assertTrue(np.allclose(back[276:330], .4)); self.assertTrue(np.allclose(back[-60:], 1))      # below: 0 brings the picture back under the words
    def test_the_band_comes_only_with_the_words(self):
        film = self.film([BASE], top={"captions": {"band": {"from": .5, "to": .7, "dark": .6}}}); self.assertEqual([[int(film.frame(30, words)[y, 135, 0]) for y in (100, 300, 470)] for words in (True, False)], [[90, 36, 90], [90, 90, 90]])
        off = self.film([BASE], top={"captions": {"band": {"from": .5, "to": .7, "dark": .6}}}, band=None); self.assertEqual(int(off.frame(30)[470, 135, 0]), 90)      # one shot can do without

    # ---- what is laid in one painted frame
    def test_a_plate_comes_when_it_is_told_and_takes_its_time(self):
        film = self.film([BASE, dict(A, when=6, until=20, fade=4)]); self.assertEqual([self.seen(film, f)[0] for f in (29, 30, 31, 33, 40, 41, 43, 44)], [90, 115, 140, 190, 190, 165, 115, 90])
    def test_air_and_dust_take_their_time_too(self):
        for line in ({"mist": {"from": 0, "full": .1, "thick": .5}}, {"beam": {"at": [0, 0], "to": [1, 1], "power": .5}}, {"dust": {"count": 200, "power": 1, "size": 9}}, {"flying": {"kind": "smoke", "at": [.5, .5], "loop": 24, "count": 60}}):
            film = self.film([BASE, dict(line, when=12, fade=20)]); much = [np.abs(film.frame(f, words=False).astype(int) - 90).mean() for f in (36, 60)]; self.assertLess(much[0], much[1] / 3, line)
    def test_what_is_thrown_without_a_start_flies_when_its_shot_begins(self):
        film = self.film([BASE, {"flying": {"kind": "chips", "at": [.5, .5]}}]); self.assertGreater(max(np.abs(film.frame(f, words=False).astype(int) - 90).max() for f in (26, 32, 38)), 20)
    def test_what_is_thrown_flies_from_the_frame_it_is_told(self):
        film = self.film([BASE, {"flying": {"kind": "chips", "at": [.5, .5], "starts": [12]}}]); much = [int(np.abs(film.frame(f, words=False).astype(int) - 90).max()) for f in (30, 35, 42, 71)]; self.assertEqual((much[0], much[1], much[2] > 20, much[3]), (0, 0, True, 0))
    def test_a_fire_lights_what_is_painted_near_it(self):
        page = self.film([BASE, {"fire": {"at": {"on": [.5, .8]}, "size": 14, "smoke": 0, "embers": 0}}]).frame(30, words=False).astype(int); near, far = page[372, 165], page[60, 40]
        self.assertTrue(near[2] > near[0] + 8 and near[2] > 95, near); self.assertEqual(far.tolist(), [90, 90, 90])      # warm beside the fire, and the far corner as it was painted
    def test_what_a_layer_and_a_spot_do_by_themselves_shows_in_the_film(self):
        go = lambda far: [{"when": 6, "shift": [0, 0]}, {"when": 12, "shift": [far, 0], "ease": "line"}]; frames = 30, 33, 36, 60
        film = self.film([BASE, dict(A, go=go(140 / 270))]); self.assertEqual([self.seen(film, f) for f in frames], [[190, 90, 90], [90, 190, 90], [90, 90, 190], [90, 90, 190]])      # he walks from the left to the right
        dot = np.full((480, 270, 3), 90, np.uint8); dot[230:250, 125:145] = 220; put(self.reel / "art/plates/dot.png", dot); film = self.film([{"file": "art/plates/dot.png", "stir": [{"at": [.5, .5], "reach": .4, "go": go(.1)}]}])
        way = [float(np.nonzero(film.frame(f, words=False)[..., 0] > 160)[1].mean()) for f in frames]; self.assertTrue(way[0] < 136 < 142 < way[1] < 152 < way[2] == way[3], way)
    def test_air_light_and_dust_lie_over_the_painting(self):
        change = lambda line: np.abs(self.film([BASE, line]).frame(60, words=False).astype(int) - 90).max(2); low, shaft, motes = change({"mist": {"from": .5, "full": .7, "thick": .5}}), change({"beam": {"at": [0, 0], "to": [.5, .5], "power": .5}}), change({"dust": {"count": 40, "power": 1}})
        self.assertEqual(int(low[:236].max()), 0); self.assertGreater(low[400:].mean(), 20)                                             # mist lies below its line
        self.assertGreater(shaft[120, 67], 30); self.assertEqual((int(shaft[60, 230]), int(shaft[400, 40])), (0, 0))                    # a shaft of light has two sides
        self.assertGreater(motes.max(), 50); self.assertTrue(.01 < (motes > 3).mean() < .3, (motes > 3).mean())                         # dust is a few bright spots
    def test_a_layer_can_be_darker_hazy_and_out_of_focus(self):
        edge = self.film([BASE, dict(A, blur=6)]).frame(30, words=False)[250, :, 2].astype(int); self.assertEqual((edge[10], edge[60], edge[110]), (90, 190, 90)); self.assertTrue(90 < edge[30] < edge[36] < edge[44] < 190, edge[24:56])
        film = self.film([BASE, dict(A, gain=.5), dict(B, haze={"colour": "#0000FF", "much": .5})]); page = film.frame(30, words=False); self.assertEqual([page[250, x].tolist() for x in (60, 130, 200)], [[30, 55, 95], [90, 90, 90], [158, 55, 95]])
    def test_a_figure_throws_its_shadow_on_what_lies_behind(self):
        page = self.film([BASE, dict(A, shadow={"to": [1, .6], "dark": .5, "soft": 0})]).frame(30, words=False).astype(int); self.assertEqual(page[250, 60].tolist(), [60, 110, 190])
        self.assertLess(page[365, 120, 0], 50); self.assertEqual([int(page[y, x, 0]) for y, x in ((365, 20), (250, 200), (440, 120))], [90, 90, 90])      # it falls to the right of his feet and nowhere else
    def test_a_picture_can_run_out_into_the_dark_page(self):
        page = self.film([dict(BASE, past={"sides": "b", "soft": .3})], behind="#102030").frame(30, words=False); self.assertEqual((page[200, 135].tolist(), page[479, 135].tolist()), ([90, 90, 90], [48, 32, 16]))
    def test_the_same_frame_is_the_same_picture_twice_and_the_next_one_is_not(self):
        lines = [dict(BASE, stir=[{"at": [.2, .5], "reach": .2, "shift": [.02, 0], "every": 24}]), {"fire": {"at": [.5, .7], "size": 30}}, {"mist": {"from": .4, "thick": .3}}, {"dust": {"count": 30}}, dict(A, sway={"turn": 2}), dict(B, shadow={})]
        one, again = self.film(lines, top={"all": {}}), self.film(lines, top={"all": {}}); page = one.frame(30, words=False); self.assertFalse(np.array_equal(page, one.frame(31, words=False))); self.assertTrue(np.array_equal(page, again.frame(30, words=False)))


class RealSize(Stage):
    SIZE = (1080, 1920)
    def test_chapter_still_and_anchors_from_the_launchers_working_directory(self):
        folder = self.chapter(); here = Path.cwd()
        try:
            os.chdir(folder)  # Batata.ps1 runs the stand inside the chapter and passes '.'
            self.start("still", ".", "w1")
            self.start("anchors", ".")
        finally: os.chdir(here)
        page = read(folder / "stills/00000.jpg")
        self.assertEqual(page.shape, (1080, 1920, 3))
        self.assertAlmostEqual(int(page[810, 1680, 2]), 190, delta=3)
        self.assertAlmostEqual(int(page[1000, 100, 2]), 90, delta=3)  # no caption band on chapters
        self.assertEqual(b.load(folder / "anchors.json")["map.man"]["0"], [1680, 810])
        self.assertAlmostEqual(stand.Film(folder).shots["map"]["spec"]["plates"][2]["lit"]["at"][1], .575)
        # The timeline supplies both numbers, even if a format changes beyond a simple rotation.
        with unittest.mock.patch.dict(b.FORMATS["chapter"], size=(640, 360)):
            self.assertEqual(stand.Film(folder).frame(0).shape, (360, 640, 3))

    def test_a_frame_of_a_painted_shot_is_a_whole_picture(self):
        """Everything at once at the film's own size: a stirred painting, a fire, mist, dust and a pose that is just changing."""
        film = self.film([dict(BASE, stir=[{"at": [.2, .3], "reach": .2, "size": .03, "every": 40}]), {"fire": {"at": {"on": [.5, .6]}, "size": 120}}, {"mist": {"from": .5, "thick": .2}}, {"dust": {"count": 30}}, dict(A, until=12), dict(B, when=12, fade=4)], top={"all": {"grade": {"ink": 1}}})
        page = film.frame(37, words=False); self.assertEqual((page.shape, page.dtype), ((1920, 1080, 3), np.uint8)); fire, wall, left, right = (page[y - 9:y + 9, x - 9:x + 9].reshape(-1, 3).mean(0) for y, x in ((1110, 540), (300, 540), (1000, 240), (1000, 800)))
        self.assertTrue(fire[2] > 180 and fire[2] > fire[0] + 60, fire); self.assertTrue(left[2] > right[2] + 15 > wall[2] + 15, (left, right, wall)); self.assertLess(page[:4].max(), 40)      # a warm fire, the old pose solid with the new one half there, and black ink at the edge
    def test_the_band_stands_on_the_caption_box(self):
        film = self.film([BASE]); dark = film.veil({"dark": .5})[..., 0]
        self.assertEqual(float(dark[:900].min()), 1)
        self.assertTrue(np.allclose(dark[1150:1248], .5))
        self.assertTrue(np.allclose(dark[1580:], 1))
        high = film.veil({"dark": .5}, [192, 288, 696, 208])[...,0]
        self.assertTrue(np.allclose(high[410:490], .5))
        self.assertTrue(np.allclose(high[1100:], 1))


class Between(Stage):
    """RIFE itself never runs. What stands in for it lays the two poses over one another."""
    POSES = [BASE, dict(A, until=12), dict(B, when=12, over=6, ease="line")]
    def setUp(self):
        super().setUp(); self.calls = []; env = unittest.mock.patch.dict(os.environ); env.start(); self.addCleanup(env.stop); os.environ.pop("BATATA_RIFE", None); r = np.random.default_rng(1)
        put(self.reel / BASE["file"], np.clip(cv2.GaussianBlur(r.normal(0, 40, (480, 270, 3)).astype("f4"), (0, 0), 3) + 60, 0, 255).astype(np.uint8))      # a wall with some paint on it
    def rife(self, cmd, **how):
        said = dict(zip(cmd[1::2], cmd[2::2])); one, two, t = read(said["-0"]).astype("f4"), read(said["-1"]).astype("f4"), float(said["-s"]); self.calls.append(t); put(Path(said["-o"]), (one * (1 - t) + two * t + .5).astype(np.uint8)); return unittest.mock.Mock(returncode=0, stderr="")
    def draw(self, wanted, again=False, program="rife.exe", run=None):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), unittest.mock.patch("fetch.where", return_value=program), unittest.mock.patch.object(stand.subprocess, "run", run or self.rife): code = stand.between(self.reel, wanted, again)
        return code, out.getvalue()
    def made(self): return sorted(p.name for p in (self.reel / "art" / "layers" / "between").glob("*"))
    def test_without_the_program_nothing_is_written(self):
        code, said = self.draw(self.film(self.POSES).wanted, program=None); self.assertEqual((code, "fetch.py get rife" in said, self.made(), self.calls), (1, True, [], []), said)
    def test_poses_that_were_cut_out_give_cut_outs(self):
        wanted = self.film(self.POSES).wanted; code, said = self.draw(wanted * 2); self.assertEqual((code, self.made(), said.split()), (0, [f"man-a~man-b~{n}.png" for n in (250, 500, 750)], [w["file"] for w in wanted])); half = read(self.reel / wanted[1]["file"])
        self.assertEqual(half.shape, (480, 270, 4)); self.assertGreater(min(half[190:320, 45:75, 3].min(), half[190:320, 185:215, 3].min()), 250); self.assertEqual(max(half[:160, :, 3].max(), half[350:, :, 3].max(), half[:, 95:165, 3].max()), 0)      # the man, half way here and half way there, and nothing of the wall
        self.assertEqual(self.calls, [.25, .5, .75])               # two shots with the same change share its pictures
        self.assertEqual([p.get("f") for p in self.plates(self.film(self.POSES))], [None, None, 36, 38, 40, 42])      # and the film uses them from now on
    def test_two_whole_paintings_give_whole_paintings(self):
        for name, light in (("dusk", 40), ("dawn", 160)): put(self.reel / f"art/plates/{name}.jpg", np.full((480, 270, 3), light, np.uint8))
        wanted = self.film([{"file": "art/plates/dusk.jpg", "part": "sky", "until": 12}, {"file": "art/plates/dawn.jpg", "part": "sky", "when": 12, "over": 6, "ease": "line"}]).wanted; self.assertEqual({w["base"] for w in wanted}, {"art/plates/dusk.jpg"}); self.draw(wanted)
        got = [read(self.reel / w["file"]) for w in wanted]; self.assertEqual({p.shape for p in got}, {(480, 270, 3)}); self.assertEqual([round(float(p.mean())) for p in got], [70, 100, 130])
        mixed = self.film([BASE, dict(A, until=12), {"file": "art/plates/dawn.jpg", "part": "man", "when": 12, "over": 2}]).wanted; self.draw(mixed); self.assertEqual(read(self.reel / mixed[0]["file"]).shape, (480, 270, 4))      # one cut-out is enough to make it a layer
    def test_what_is_drawn_already_is_only_drawn_again_when_asked(self):
        wanted = self.film(self.POSES).wanted; put(self.reel / wanted[1]["file"], man(110)); kept = (self.reel / wanted[1]["file"]).read_bytes(); self.draw(wanted)
        self.assertEqual((self.calls, (self.reel / wanted[1]["file"]).read_bytes() == kept, len(self.made())), ([.25, .75], True, 3)); self.assertIn("there already", self.draw(wanted)[1]); self.assertEqual(len(self.calls), 2)
        self.draw(wanted, again=True); self.assertEqual((self.calls[2:], (self.reel / wanted[1]["file"]).read_bytes() == kept), ([.25, .5, .75], False))
    def test_a_program_that_fails_says_why(self):
        def fails(cmd, **how): return unittest.mock.Mock(returncode=1, stderr="no graphics card")
        def fails_late(cmd, **how): self.rife(cmd); return fails(cmd)
        for run in (fails, fails_late):                            # it wrote nothing, or something that can't be trusted
            with self.assertRaises(SystemExit) as stop: self.draw(self.film(self.POSES).wanted, run=run)
            self.assertIn("no graphics card", str(stop.exception)); self.assertEqual(self.made(), [])
        with self.assertRaises(SystemExit): self.draw(self.film(self.POSES).wanted, run=lambda cmd, **how: unittest.mock.Mock(returncode=0, stderr=""))      # it says all is well and wrote nothing
    def test_the_command_takes_only_the_shots_it_is_given(self):
        self.film(self.POSES)
        for shots, many in (((), 3), (("wall",), 3), (("gate",), 0)):
            with unittest.mock.patch.object(stand, "between", return_value=0) as asked: self.start("between", self.reel, *shots)
            self.assertEqual((len(asked.call_args.args[1]), asked.call_args.args[2]), (many, False), shots)


class Commands(Stage):
    """The other commands, as an agent starts them."""
    def test_multiple_proofs_share_one_mix_and_preserve_absolute_frame_numbers(self):
        self.film([BASE])
        with unittest.mock.patch.object(stand, 'mix', return_value='sound') as mix, unittest.mock.patch.object(stand, 'render') as render:
            self.assertEqual(self.start('proofs', self.reel, 'open-1', '0', '1s', 'cut', 'turn-14', 'turn+1', 'last', 'turn', '$end')[0], 0)
            mix.assert_called_once_with(self.reel)
            self.assertEqual(render.call_count, 3)
            for call, (name, a, z) in zip(render.call_args_list, [('open-1', 0, 24), ('cut', 22, 37), ('last', 36, 72)]):
                self.assertEqual(call.args, (self.reel, range(a, z), self.reel / 'proofs' / (name + '.mp4'), 'sound'))
                self.assertEqual(call.kwargs, {'start': a})
    def test_proof_batch_fails_before_mixing_or_writing_if_any_range_is_bad(self):
        self.film([BASE]); old = self.reel / 'proofs/old.mp4'; old.parent.mkdir(); old.write_bytes(b'keep')
        with unittest.mock.patch.object(stand, 'mix') as mix, unittest.mock.patch.object(stand, 'render') as render:
            for bad in ('old 0 1', '../oops 0 1', 'a 1 2', 'b 3 3', 'b 0 73', 'b 0-1 6', 'b missing 4', 'b 1'):
                with self.assertRaises(SystemExit): self.start('proofs', self.reel, 'a', '0', '1', *bad.split())
            mix.assert_not_called(); render.assert_not_called()
        self.assertEqual(old.read_bytes(), b'keep')
    def test_a_font_is_only_needed_when_text_is_drawn(self):
        b.save(self.reel / "words.json", [{"id": "w1", "line": "l1", "t": "هنا", "in": 1, "out": 2, "g": 1}])
        with unittest.mock.patch.object(stand, "house_font", side_effect=SystemExit("missing font")) as lookup:
            film = self.film([BASE]); film.frame(0); film.frame(30, words=False)
            lookup.assert_not_called()
            with self.assertRaisesRegex(SystemExit, "missing font"): film.frame(30)

    def test_a_written_label_belongs_to_the_words_and_stays_off_the_board(self):
        ep = b.load(self.reel / "episode.json"); ep["texts"] = [{"id": "x", "text": "هنا", "from": "24", "to": "72", "box": [20, 60, 220, 40], "fontSize": 24}]; b.save(self.reel / "episode.json", ep)
        with unittest.mock.patch.object(stand, "house_font", side_effect=SystemExit("missing font")) as lookup:
            film = self.film([BASE]); film.frame(30, words=False)
            lookup.assert_not_called()
            with self.assertRaisesRegex(SystemExit, "missing font"): film.frame(30)
        self.assertTrue(lookup.called)

    def test_chapter_board_and_reel_keep_their_own_proportions(self):
        folder = self.chapter(); reel = self.film([BASE]); chapter = stand.Film(folder)
        self.assertEqual(chapter.frame(0).shape, (270, 480, 3))
        self.assertEqual(reel.frame(0).shape, (480, 270, 3))
        self.assertEqual(self.start("board", folder)[0], 0)
        sheet = read(folder / "proofs/board.jpg")
        self.assertEqual(sheet.shape, (310, 3408, 3))
        self.assertAlmostEqual(int(sheet[34 + 200, 6 + 420, 2]), 190, delta=4)

    def test_spawned_worker_sends_the_encoder_the_declared_size_and_the_right_pixels(self):
        folder = self.chapter(); proof = folder / "proofs/map.mp4"; proof.parent.mkdir(); proof.write_bytes(b"old proof")
        # Only the encoder is a stand-in. A real spawned worker must receive even the reduced test dimensions.
        with unittest.mock.patch.object(stand, "ffmpeg", return_value="ffmpeg"), unittest.mock.patch.object(stand, "subprocess") as encoder:
            pipe = encoder.Popen.return_value; pipe.wait.return_value = 0
            self.start("shot", folder, "map", "--frames", 1)
            cmd = encoder.Popen.call_args.args[0]
            self.assertIn("-y", cmd); self.assertEqual(cmd[cmd.index("-s") + 1], "480x270")
            self.assertEqual(pipe.stdin.write.call_args.args[0], stand.Film(folder).frame(0)[..., ::-1].tobytes())
            with unittest.mock.patch.multiple(stand, W=1080, H=1920), contextlib.redirect_stdout(io.StringIO()):
                stand.render(folder, [0], folder / "master-01.mp4")
            cmd = encoder.Popen.call_args.args[0]
            self.assertIn("-n", cmd); self.assertEqual(cmd[cmd.index("-s") + 1], "1920x1080")

    def test_existing_masters_are_refused_before_mixing_and_default_names_advance(self):
        self.film([BASE]); old = self.reel / "master-07.mp4"; old.write_bytes(b"finished")
        with unittest.mock.patch.object(stand, "mix") as mix, unittest.mock.patch.object(stand, "render") as render:
            for args in ((old,), (old.name,), ("--out", old.name)):
                with self.assertRaisesRegex(SystemExit, "never overwritten"): self.start("film", self.reel, *args)
            mix.assert_not_called(); render.assert_not_called()
            self.start("film", self.reel)
            self.assertEqual(render.call_args.args[2], self.reel.resolve() / "master-08.mp4")
        (self.reel / "proofs").mkdir()
        with self.assertRaisesRegex(SystemExit, "never overwritten"): stand.render(self.reel, [0], self.reel / "proofs" / ".." / old.name)
        self.assertEqual(old.read_bytes(), b"finished")

    def test_a_shot_where_too_little_moves_is_told_apart(self):
        two = [BASE, dict(A, breathe={"size": .01}), {"mist": {"from": .5}}]; self.film(two); said = self.start("alive", self.reel)[1]; self.assertEqual(said.splitlines(), ["gate: 0 move. Nothing but the camera", "wall: 2 move. figure: man, mist"]); self.assertEqual(self.start("alive", self.reel, "wall"), (1, "wall: 2 move. figure: man, mist\n"))
        self.film([*two, {"dust": {"count": 9}}]); self.assertEqual([self.start("alive", self.reel, *shot)[0] for shot in (("wall",), ("gate",), ())], [0, 1, 1])      # three are enough, and every shot that is asked for has to have them
    def test_anchors_tell_a_figure_that_slides_from_one_that_stands(self):
        for planted in (True, False):
            self.film([BASE, dict(A, deep=.8, about=[.2, .7], planted=planted, until=30)], move=CLOSER); self.start("anchors", self.reel); got = json.loads((self.reel / "anchors.json").read_text(encoding="utf-8")); he, ground = got["wall.man"], got["wall.man.ground"]
            self.assertEqual((len(got), [int(f) for f in he], list(ground)), (2, list(range(24, 54)), list(he))); far = max(math.dist(he[f], ground[f]) for f in he); self.assertEqual(far > 1, not planted, far)      # only the frames he is in
    def test_the_board_has_one_frame_of_every_shot(self):
        self.film([BASE, dict(A, until=12), dict(B, when=12)]); self.assertEqual(self.start("board", self.reel)[0], 0); sheet = read(self.reel / "proofs" / "board.jpg").astype(int); self.assertEqual(sheet.shape, (520, 1938, 3))
        for x, red in ((206, 90), (342, 90), (482, 190), (700, 18)): self.assertAlmostEqual(sheet[284, x, 2], red, delta=4, msg=x)      # the gate, then the wall late enough for his second pose, then nothing
        with contextlib.redirect_stdout(io.StringIO()): stand.board(self.reel, most=1)
        self.assertEqual(sorted(p.name for p in (self.reel / "proofs").glob("*")), ["board-2.jpg", "board.jpg"])
    def test_a_card_is_opened_once_for_the_paintings_as_they_are(self):
        self.film([BASE, dict(A, until=12), dict(B, when=12)]); cards = lambda: sorted(self.reel.glob("drawings-*.json")); self.assertEqual(self.start("card", self.reel)[0], 0); card = json.loads(cards()[0].read_text(encoding="utf-8"))
        self.assertEqual((sorted(card["pictures"]), [h["shot"] for h in card["hands"]]), (sorted(p["file"] for p in (BASE, A, B)), ["wall"])); self.assertEqual((card["reviewer"], card["fresh_context"], set(card["passes"].values()), card["hands"][0]["fingers"]), ("", False, {""}, None))      # nothing is filled in for the critic
        with self.assertRaises(SystemExit) as stop: self.start("card", self.reel)
        self.assertIn("never overwritten", str(stop.exception)); put(self.reel / A["file"], man(45)); self.start("card", self.reel); self.assertEqual(len(cards()), 2)      # a new painting needs new eyes


if __name__ == "__main__": unittest.main()
