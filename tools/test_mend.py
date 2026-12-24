"""Tests for the two tools an agent without a shell works with: mend.py changes files, look.py reads them.
Run: python tools/test_mend.py
"""
import contextlib, io, json, os, sys, tempfile, unittest, unittest.mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import look, mend
try: import cv2, numpy as np
except ImportError: cv2 = None


class Desk(unittest.TestCase):
    """A stories folder with one record. Each tool is started in that record, as a job starts it."""
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); top = Path(self.tmp.name).resolve(); self.record = top / "stories" / "tale" / "reel"; self.record.mkdir(parents=True)
        (top / "stories" / "ledger.json").write_text("[]", encoding="utf-8"); self.take = self.record / "take.json"; self.take.write_text('{"lens": 35, "wide": 35}\n', encoding="utf-8")
        self.sets = self.record.parent / "draw" / "sets.py"; self.sets.parent.mkdir(); self.sets.write_bytes(b"HIGH = 2\nWIDE = 3\n")
        self.before = Path.cwd(); os.chdir(self.record)
    def tearDown(self): os.chdir(self.before); self.tmp.cleanup()
    def start(self, tool, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), unittest.mock.patch.object(sys, "argv", ["tool.py", *args]): code = tool.main()
        return code, out.getvalue()
    def patch(self, *changes):
        (self.record / "p.json").write_text(json.dumps(list(changes)), encoding="utf-8"); return self.start(mend, "p.json")

    def test_edits_land_in_the_record_and_in_the_story(self):
        code, said = self.patch({"file": "take.json", "edits": [{"old": '"lens": 35', "new": '"lens": 50'}]}, {"file": "story:draw/sets.py", "edits": [{"old": "HIGH = 2", "new": "HIGH = 4"}]})
        self.assertEqual((code, json.loads(self.take.read_text(encoding="utf-8"))["lens"], self.sets.read_text(encoding="utf-8")), (0, 50, "HIGH = 4\nWIDE = 3\n"), said)
    def test_text_found_twice_changes_nothing_at_all(self):
        code, said = self.patch({"file": "story:draw/sets.py", "edits": [{"old": "HIGH = 2", "new": "HIGH = 4"}]}, {"file": "take.json", "edits": [{"old": "35", "new": "50"}]})
        self.assertEqual((code, self.sets.read_text(encoding="utf-8"), "2 times" in said), (1, "HIGH = 2\nWIDE = 3\n", True), said)
    def test_a_count_says_how_often_the_text_is_meant(self):
        code, said = self.patch({"file": "take.json", "edits": [{"old": "35", "new": "50", "count": 2}]}); self.assertEqual((code, json.loads(self.take.read_text(encoding="utf-8"))), (0, {"lens": 50, "wide": 50}), said)
    def test_broken_python_and_broken_json_are_never_saved(self):
        for change in ({"file": "story:draw/sets.py", "edits": [{"old": "HIGH = 2", "new": "HIGH = ("}]}, {"file": "take.json", "edits": [{"old": "}", "new": ""}]}, {"file": "new.json", "text": "{oops"}):
            code, said = self.patch(change); self.assertEqual((code, "isn't valid" in said), (1, True), said)
        self.assertEqual((self.sets.read_text(encoding="utf-8"), self.take.read_text(encoding="utf-8"), (self.record / "new.json").exists()), ("HIGH = 2\nWIDE = 3\n", '{"lens": 35, "wide": 35}\n', False))
    def test_a_whole_new_file_can_be_written(self):
        code, said = self.patch({"file": "takes/gate.json", "text": '{"on": 2}\n'}); self.assertEqual((code, (self.record / "takes" / "gate.json").read_text(encoding="utf-8")), (0, '{"on": 2}\n'), said)
    def test_nothing_outside_the_three_places_is_touched(self):
        for name in ("../../ledger.json", "story:../other/x.json", "C:/Windows/x.json", "home:x.json"):
            code, said = self.patch({"file": name, "text": "[]"}); self.assertEqual((code, "Nothing was written" in said), (1, True), name)
        self.assertEqual((self.record.parents[1] / "ledger.json").read_text(encoding="utf-8"), "[]")
    def test_a_file_keeps_its_line_ends_and_its_mark(self):
        script = self.record / "run.cmd"; script.write_bytes("\ufeff@echo off\r\necho one\r\n".encode("utf-8"))
        code, said = self.patch({"file": "run.cmd", "edits": [{"old": "off\necho one", "new": "off\necho two"}]}); self.assertEqual((code, script.read_bytes()), (0, "\ufeff@echo off\r\necho two\r\n".encode("utf-8")), said)
    def test_a_job_leaves_its_patch_in_the_tray(self):
        left = self.record.parents[1] / "_jobs" / "patches"; left.mkdir(parents=True); (left / "0007.json").write_text(json.dumps({"file": "take.json", "edits": [{"old": '"lens": 35', "new": '"lens": 50'}]}), encoding="utf-8")
        with unittest.mock.patch.dict(os.environ, {"BATATA_STORIES": str(self.record.parents[1])}): code, said = self.start(mend, "0007.json")
        self.assertEqual((code, json.loads(self.take.read_text(encoding="utf-8"))["lens"], self.start(mend, "0008.json")[0]), (0, 50, 1), said)
    def test_flow_names_start_at_the_top_of_the_repository(self):
        self.assertEqual(mend.place("flow:tools/mend.py"), Path(mend.__file__).resolve())
    def test_a_dry_run_only_says_what_it_would_do(self):
        (self.record / "p.json").write_text(json.dumps({"file": "take.json", "edits": [{"old": '"lens": 35', "new": '"lens": 50'}]}), encoding="utf-8"); code, said = self.start(mend, "p.json", "--dry")
        self.assertEqual((code, "would change take.json" in said, json.loads(self.take.read_text(encoding="utf-8"))["lens"]), (0, True, 35))

    def test_find_gives_file_line_and_text(self):
        code, said = self.start(look, "find", "HIGH|lens", ".", "story:draw"); self.assertEqual(code, 0)
        self.assertIn('./take.json:1: {"lens": 35, "wide": 35}', said); self.assertIn("story:draw/sets.py:1: HIGH = 2", said)
    def test_find_says_when_there_is_nothing(self):
        self.assertEqual(self.start(look, "find", "nowhere", "."), (0, "nothing found\n"))
    def test_lines_are_numbered(self):
        self.assertEqual(self.start(look, "lines", "story:draw/sets.py", "2", "9"), (0, "2\tWIDE = 3\n(the file has 2 lines)\n"))
    def test_tree_shows_names_and_sizes(self):
        code, said = self.start(look, "tree", "story:", "--deep", "2"); self.assertEqual(code, 0); self.assertIn("draw/  (1)", said); self.assertIn("  sets.py  18  ", said)
    def test_looking_outside_is_refused(self):
        code, said = self.start(look, "lines", "../../../x.txt", "1", "2"); self.assertEqual((code, "points outside" in said), (1, True), said)
    @unittest.skipUnless(cv2, "needs NumPy and OpenCV")
    def test_a_sheet_is_one_picture_of_many(self):
        for name, shape in (("a.png", (30, 20, 3)), ("b.png", (30, 60, 4))): cv2.imencode(".png", np.full(shape, 200, np.uint8))[1].tofile(str(self.record / name))
        code, said = self.start(look, "sheet", "proofs/all.jpg", "a.png", "b.png", "--high", "60", "--across", "2"); self.assertEqual(code, 0, said)
        made = cv2.imdecode(np.fromfile(str(self.record / "proofs" / "all.jpg"), np.uint8), cv2.IMREAD_COLOR); self.assertEqual(made.shape, (88, 172, 3))


if __name__ == "__main__": unittest.main()
