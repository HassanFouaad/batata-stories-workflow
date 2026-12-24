"""Tests for the paintings' bookkeeping and for fetching outside programs. Run: python tools/test_plates.py"""
import contextlib, io, json, os, sys, tempfile, unittest, unittest.mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fetch, plates, studio


class Shelf(unittest.TestCase):
    """One record with three key frames, two people and one model sheet."""
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.top = Path(self.tmp.name).resolve(); self.stories = self.top / "stories"; self.reel = self.stories / "tale" / "reel"; (self.top / "private").mkdir()
        for d in ("art/keys", "art/plates", "art/aligned", "takes"): (self.reel / d).mkdir(parents=True)
        (self.stories / "ledger.json").write_text("[]", encoding="utf-8")
        for key in ("gate-0", "gate-1", "roof-0"): (self.reel / "art" / "keys" / f"{key}.png").write_bytes(key.encode())
        (self.reel / "takes" / "gate.json").write_text(json.dumps({"people": [{"who": "first"}, {"who": "guard"}, {"who": "first"}]}), encoding="utf-8"); (self.reel / "art" / "plates" / "sheet-first-a.png").write_bytes(b"sheet")
        self.paint = {"style": "Paint it.", "sheet": "A sheet of {who}.", "cast": {"first": "a lean workman", "guard": "a broad guard"}, "sheets": {"first": "art/plates/sheet-first-a.png", "guard": "art/plates/missing.png"}, "people": {"first": "the workman"}, "shots": {"gate": "Three men at a gate.", "gate-1": "The gate, later."}}
        (self.reel / "paint.json").write_text(json.dumps(self.paint), encoding="utf-8"); self.clock = 1_000_000
        env = unittest.mock.patch.dict(os.environ, {"BATATA_STORIES": str(self.stories), "BATATA_HOME": str(self.top)}); env.start(); self.addCleanup(env.stop); self.addCleanup(self.tmp.cleanup)
    def start(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), unittest.mock.patch.object(sys, "argv", ["plates.py", *args]): code = plates.main()
        return code, out.getvalue()
    def plate(self, name, paint=b"paint"):
        p = self.reel / "art" / "plates" / name; p.write_bytes(paint); self.clock += 10; os.utime(p, (self.clock, self.clock)); return p      # each one newer than the last
    def lined(self, key, ok=True):
        plate = plates.plates(self.reel, key)[-1]; (self.reel / "art" / "aligned" / f"{key}.json").write_text(json.dumps({"plate_sha256": plates.sha(plate), "key_sha256": plates.sha(self.reel / "art" / "keys" / f"{key}.png"), "mid": 1.2, "most": 4.0, "moved": 60, "ok": ok}), encoding="utf-8")

    def test_every_key_says_where_it_stands(self):
        self.plate("gate-0.png"); self.lined("gate-0"); self.plate("gate-1.png"); code, said = self.start("status", str(self.reel)); rows = {r.split()[0]: r for r in said.splitlines() if r[:4] in ("gate", "roof")}
        self.assertEqual((code, "ready" in rows["gate-0"], "to line up" in rows["gate-1"], "to paint" in rows["roof-0"], "1 ready, 1 to line up, 1 to paint" in said), (0, True, True, True, True), said)
    def test_a_newer_plate_has_to_be_lined_up_again(self):
        self.plate("gate-0.png"); self.lined("gate-0"); self.assertEqual(plates.state(self.reel, "gate-0")[0], "ready"); self.plate("gate-0-b.png", b"better"); self.assertEqual(plates.state(self.reel, "gate-0")[0], "to line up")
    def test_a_key_that_was_drawn_again_has_to_be_lined_up_again(self):
        self.plate("gate-0.png"); self.lined("gate-0"); (self.reel / "art" / "keys" / "gate-0.png").write_bytes(b"another pose"); self.assertEqual(plates.state(self.reel, "gate-0")[0], "to line up")
    def test_a_refused_plate_asks_for_paint_again(self):
        self.plate("gate-0.png"); self.lined("gate-0", ok=False); self.assertEqual(plates.state(self.reel, "gate-0")[0], "paint again")
    def test_keys_json_puts_a_plate_in_charge(self):
        first = self.plate("gate-0.png"); self.plate("gate-0-b.png"); self.assertEqual(plates.plates(self.reel, "gate-0")[-1].name, "gate-0-b.png")
        (self.reel / "keys.json").write_text(json.dumps({"gate-0": "gate-0.png"}), encoding="utf-8"); self.assertEqual(plates.plates(self.reel, "gate-0"), [first])
    def test_a_plate_with_another_name_is_nobodys(self):
        for name in ("gate-0-old.png", "gate-00.png", "v3-gate-0.png", "gate-0.png.json"): self.plate(name)
        self.assertEqual(plates.plates(self.reel, "gate-0"), [])
    def test_a_ticket_names_the_pictures_the_words_and_the_file(self):
        code, said = self.start("tickets", str(self.reel)); ticket = (self.reel / "art" / "tickets" / "gate-0.md").read_text(encoding="utf-8"); later = (self.reel / "art" / "tickets" / "gate-1.md").read_text(encoding="utf-8")
        for part in ("1. art/keys/gate-0.png", "2. art/plates/sheet-first-a.png", "Paint it. The second image is the model sheet of the workman:", "Three men at a gate.", "art/plates/gate-0.png"): self.assertIn(part, ticket)
        self.assertNotIn("missing.png", ticket); self.assertIn("The gate, later.", later); self.assertIn("3 tickets", said)
    def test_queue_leaves_picture_jobs_in_the_tray(self):
        code, said = self.start("queue", str(self.reel), "--most", "2"); jobs = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((self.stories / "_jobs" / "todo").glob("*.json"))]
        self.assertEqual((code, len(jobs), jobs[0]["job"], jobs[0]["record"], jobs[0]["name"], jobs[0]["ref"], jobs[0]["size"]), (0, 2, "image", "tale/reel", "gate-0", ["art/keys/gate-0.png", "art/plates/sheet-first-a.png"], [1008, 1792]), said)
        self.assertTrue(jobs[0]["prompt"].startswith("Paint it.")); self.assertIn("1 more wait", said)
    def test_a_name_that_was_painted_is_never_used_again(self):
        self.plate("gate-0.png"); self.plate("gate-0-b.png"); self.start("queue", str(self.reel), "gate-0", "--again")
        self.assertEqual([json.loads(p.read_text(encoding="utf-8"))["name"] for p in (self.stories / "_jobs" / "todo").glob("*.json")], ["gate-0-c"])
    def test_words_that_are_too_long_stop_before_any_job(self):
        (self.reel / "paint.json").write_text(json.dumps({**self.paint, "style": "x" * 2100}), encoding="utf-8")
        with self.assertRaises(SystemExit): self.start("queue", str(self.reel))
        self.assertFalse((self.stories / "_jobs" / "todo").exists() and list((self.stories / "_jobs" / "todo").glob("*.json")))
    def test_a_model_sheet_is_asked_for_by_person(self):
        code, said = self.start("sheets", str(self.reel), "first"); self.assertEqual(code, 0); self.assertIn("A sheet of a lean workman.", said); self.assertNotIn("guard", said)

    def test_the_desk_only_pins_a_painting_made_for_this_take(self):
        take = self.reel / "takes" / "gate.json"; plate = self.reel / "art" / "aligned" / "gate-0.png"; plate.write_bytes(b"lined up"); note = plate.with_suffix(".json")
        for recipe, ok, pinned in ((studio.digest(take), True, plate), (studio.digest(take), False, None), ("an older take", True, None)):
            note.write_text(json.dumps({"recipe": recipe, "ok": ok}), encoding="utf-8"); self.assertEqual(studio.painted(self.reel, "gate", 0), pinned)
        note.unlink(); self.assertIsNone(studio.painted(self.reel, "gate", 0))
    def test_drawings_the_key_frames_dont_reach_are_a_problem(self):
        drawn = self.reel / "drawn" / "gate"; drawn.mkdir(parents=True); self.assertEqual(studio.unpainted(drawn), [])
        (drawn / "painted.json").write_text(json.dumps({"0000": {"people": .97, "place": .95}, "0002": {"people": .61, "place": .9}, "0004": {"people": .7, "place": .5}, "place": {"people": 1.0, "place": .1}}), encoding="utf-8"); bad = studio.unpainted(drawn)
        self.assertEqual((len(bad), "people in drawings 2 to 4" in bad[0], "61%" in bad[0], "place in drawings 4 to 4" in bad[1], "1 of 3" in bad[1]), (2, True, True, True, True), bad)

    def test_a_recipe_is_written_for_people_to_read(self):
        recipe = {"at": [0.2, -0.4, 1.1], "tube": [[0, 0.5], [1, 2e-05]], "words": ["a, b]", "c\"d"], "keys": [{"when": 3, "z": [0, 0, 1]}], "none": []}; text = studio.written(recipe)
        self.assertEqual(json.loads(text), recipe)
        for line in ('"at": [0.2, -0.4, 1.1],', '"tube": [[0, 0.5], [1, 2e-05]],', '"z": [0, 0, 1]'): self.assertIn(line, text)
        self.assertEqual(json.loads(studio.written(studio.library())), studio.library())

    def test_a_program_that_was_never_fetched_is_nowhere(self):
        self.assertIsNone(fetch.where("rife")); program = self.top / "Tools" / "rife" / "inside" / "rife-ncnn-vulkan.exe"; program.parent.mkdir(parents=True); program.write_bytes(b"x"); self.assertEqual(fetch.where("rife"), str(program))
    def test_only_github_is_fetched(self):
        with unittest.mock.patch.object(fetch, "programs", lambda: {"x": {"url": "https://example.com/x.zip", "program": "x", "what": "", "from": ""}}), self.assertRaises(SystemExit) as stop: fetch.get("x")
        self.assertIn("github.com", str(stop.exception)); self.assertFalse((self.top / "Tools").exists())
    def test_enlarging_without_the_program_says_so(self):
        self.assertIsNone(plates.enlarge(self.reel / "art" / "keys" / "gate-0.png", self.reel / "art" / "enlarged" / "x.png"))


if __name__ == "__main__": unittest.main()
