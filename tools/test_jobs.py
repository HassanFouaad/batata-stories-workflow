"""The job tray: nothing gets through that wasn't looked at, and nothing secret comes back."""
import json, os, sys, tempfile, unittest, wave
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import jobs


class Tray(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.home = Path(self.tmp.name); self.reel = self.home / "stories" / "empty-flat" / "reel"; self.reel.mkdir(parents=True)
        (self.home / "stories" / "ledger.json").write_text("[]"); pool = self.home / "private" / "secrets" / "gemini-pool"; pool.mkdir(parents=True)
        for n in "ab": (pool / f"{n}.dpapi").write_text(n)
        (self.reel / "episode.json").write_text(json.dumps({"id": "empty-flat", "lines": [{"text": "دفع الإيجار عشرين سنة"}, {"text": "وما فتحش الباب"}], "voice": {"read": "بصوت واطي"}}, ensure_ascii=False), encoding="utf-8")
        env = mock.patch.dict(os.environ, {"BATATA_HOME": str(self.home), "BATATA_STORIES": str(self.home / "stories")}); env.start(); self.addCleanup(env.stop); self.addCleanup(self.tmp.cleanup)

    def refuse(self, job, word):
        with self.assertRaises(jobs.Refused) as err: jobs.checked(job)
        self.assertIn(word, str(err.exception))

    def test_only_known_jobs(self): self.refuse({"job": "shell", "command": "del *"}, "job has to be")
    def test_record_stays_inside(self):
        for bad in ("../secrets/reel", "empty-flat/reel/../../..", "/etc/reel", "empty-flat", "C:/x/reel", "empty-flat/reel; rm"): self.refuse({"job": "voice", "record": bad}, "record")
    def test_missing_record(self): self.refuse({"job": "voice", "record": "nobody/reel"}, "no record")
    def test_takes(self): self.refuse({"job": "voice", "record": "empty-flat/reel", "takes": 40}, "takes")
    def test_picture_name(self): self.refuse({"job": "image", "record": "empty-flat/reel", "name": "../x", "prompt": "a night sky over the desert"}, "name")
    def test_picture_size(self): self.refuse({"job": "image", "record": "empty-flat/reel", "name": "sky", "prompt": "a night sky over the desert", "size": [5000, 5000]}, "size")
    def test_picture_reference(self): self.refuse({"job": "image", "record": "empty-flat/reel", "name": "sky", "prompt": "a night sky over the desert", "ref": ["../../../private/secrets/gemini-pool/a.dpapi"]}, "reference")
    def test_shots(self): self.refuse({"job": "draw", "record": "empty-flat/reel", "shots": ["s1 && calc"]}, "shots")
    def test_extra_fields_vanish(self): self.assertEqual(jobs.checked({"job": "voice", "record": "empty-flat/reel", "command": "x", "takes": 1}), {"job": "voice", "record": "empty-flat/reel", "takes": 1, "direction": []})
    def test_no_key_is_written_down(self): self.assertNotIn("AIzaSyD", jobs.clean("bad key AIzaSyD1234567890abcdefghij and Bearer abcdefghijklmnop"))

    def record(self, codes):
        """Pretend to be Google: codes are the answers, one for each call."""
        calls = []
        def fake(cmd, env=None, minutes=0):
            code = codes[len(calls)]; calls.append((env["GOOGLE_API_KEY"], Path(cmd[6]).read_text(encoding="utf-8")))
            if not code:
                with wave.open(str(cmd[4]), "wb") as f: f.setnchannels(1); f.setsampwidth(2); f.setframerate(24000); f.writeframes(b"\0\0" * 24000)
            return code, "said something"
        path = jobs.tray("todo") / "x.json"; jobs.save(path, {"job": "voice", "record": "empty-flat/reel", "takes": 2})
        with mock.patch.object(jobs, "run", fake), mock.patch.object(jobs, "unlock", lambda t: "KEY-" + t): jobs.one(path)
        self.assertFalse(path.exists()); return calls

    def test_takes_are_recorded(self):
        calls = self.record([0, 0]); done = jobs.load(jobs.tray("done") / "x.json"); self.assertEqual([t["file"] for t in done["takes"]], ["voice-01.wav", "voice-02.wav"]); self.assertIn("بصوت واطي", calls[0][1])
        self.assertEqual((self.reel / "narration-01.txt").read_text(encoding="utf-8"), "دفع الإيجار عشرين سنة\n\nوما فتحش الباب\n"); self.assertNotIn("KEY-", json.dumps(done))
    def test_a_dead_key_moves_on(self): self.assertEqual([k for k, _ in self.record([10, 0, 0])], ["KEY-a", "KEY-b", "KEY-a"])
    def test_a_spent_allowance_stops(self):
        self.assertEqual(len(self.record([11])), 1); self.assertIn("no take", jobs.load(jobs.tray("failed") / "x.json")["problem"])
    def test_list_shows_every_state(self):
        jobs.save(jobs.tray("todo") / "w.json", {"job": "voice", "record": "empty-flat/reel", "takes": 3}); self.record([0, 0]); self.assertEqual(jobs.show(), 0)
    def test_older_takes_are_kept(self): (self.reel / "voice-03.wav").write_bytes(b"old"); self.record([0, 0]); self.assertTrue((self.reel / "voice-05.wav").exists()); self.assertEqual((self.reel / "voice-03.wav").read_bytes(), b"old")
    def test_keys_need_windows(self):
        if os.name != "nt":
            with self.assertRaises(jobs.Refused): jobs.unlock("00")
    def push(self, allowed):
        jobs.save(jobs.tray("todo") / "p.json", {"job": "push"}); sent = []
        def fake(cmd, env=None, minutes=0): sent.append(cmd[3]); return 0, "abc123 Better drawings"
        with mock.patch.object(jobs, "run", fake), mock.patch.dict(jobs.ALLOWED, {"push": allowed}): jobs.one(jobs.tray("todo") / "p.json")
        return sent
    def test_push_needs_the_owner(self): self.assertEqual(self.push(False), []); self.assertIn("didn't allow", jobs.load(jobs.tray("failed") / "p.json")["problem"])
    def test_push_goes_to_main(self): self.assertIn("push", self.push(True)); self.assertEqual(jobs.load(jobs.tray("done") / "p.json")["commits"], ["abc123 Better drawings"])
    def test_a_broken_file_never_closes_the_tray(self): (jobs.tray("todo") / "b.json").write_text("{"); jobs.one(jobs.tray("todo") / "b.json"); self.assertTrue((jobs.tray("failed") / "b.json").exists())

    def test_the_quick_line_and_the_long_line_both_empty(self):
        for name in ("q-look.json", "0001-draw.json"): jobs.save(jobs.tray("todo") / name, {"job": "shell"})
        with mock.patch("builtins.print"): jobs.work(1, True, False)
        self.assertEqual(sorted(p.name for p in jobs.tray("failed").glob("*.json")), ["0001-draw.json", "q-look.json"]); self.assertFalse((self.home / "stories" / "_jobs" / "running.json").exists())

    # ---- tools and scripts run on this computer itself, and only the workflow's own
    def test_a_tool_has_to_be_ours(self): self.refuse({"job": "tool", "record": "empty-flat/reel", "tool": "calc"}, "no tool")
    def test_the_tools_that_hold_keys_stay_shut(self):
        for name in ("gemini_voice", "jobs"): self.refuse({"job": "tool", "record": "empty-flat/reel", "tool": name}, "no tool")
    def test_tool_arguments_stay_inside(self):
        for bad in ("C:\\Windows", "/etc/passwd", "..\\..\\private", "--out=D:\\x", "a\nb", "x/../../y"): self.refuse({"job": "tool", "record": "empty-flat/reel", "tool": "batata", "args": ["next", bad]}, "args")
    def test_a_story_script_has_to_exist(self): self.refuse({"job": "script", "record": "empty-flat/reel", "name": "nothing"}, "draw/nothing.py")

    def start(self, job, code=0):
        """Pretend to start a program: remember how it was started, let it print something that looks like a key."""
        seen = {}
        def fake(cmd, **how): seen.update(how, cmd=cmd); how["stdout"].write(b"ok AIzaSyD1234567890abcdefghij\n"); return mock.Mock(returncode=code)
        path = jobs.tray("todo") / "t.json"; jobs.save(path, job)
        with mock.patch.object(jobs.subprocess, "run", fake): jobs.one(path)
        return seen, jobs.load(jobs.tray("done") / "t.json")

    def test_a_tool_starts_in_its_record(self):
        seen, done = self.start({"job": "tool", "record": "empty-flat/reel", "tool": "batata", "args": ["next", "."]}, code=1)
        self.assertEqual(done["code"], 1); self.assertEqual(Path(seen["cwd"]), self.reel.resolve()); self.assertEqual(seen["cmd"][-2:], ["next", "."])
        self.assertNotIn("AIzaSyD", (jobs.tray("logs") / "t.log").read_text(encoding="utf-8") + done["tail"])
    def test_a_story_script_starts_in_its_story(self):
        (self.reel.parent / "draw").mkdir(); (self.reel.parent / "draw" / "textures.py").write_text("print('x')")
        seen, done = self.start({"job": "script", "record": "empty-flat/reel", "name": "textures"})
        self.assertEqual(Path(seen["cwd"]), self.reel.parent.resolve()); self.assertEqual(done["code"], 0)

    def test_tests_are_quick_unless_more_is_asked(self):
        for job, last in (({"job": "tests"}, "tests.py"), ({"job": "tests", "only": ["checker"]}, "checker"), ({"job": "tests", "full": True, "only": ["film"]}, "--full")):
            seen, done = self.start(job); self.assertEqual(Path(seen["cmd"][-1]).name, last); self.assertEqual(done["code"], 0)
        self.refuse({"job": "tests", "only": ["../x"]}, "only"); self.refuse({"job": "tests", "only": "checker"}, "only")

    # ---- the repository: only what was read is committed
    def test_git_does_only_four_things(self): self.refuse({"job": "git", "do": "push --force"}, "do:")
    def test_stage_stays_in_the_repository(self):
        for bad in (["../stories/x"], ["C:/x"], ["/etc"], []): self.refuse({"job": "git", "do": "stage", "paths": bad}, "paths")
    def test_a_commit_needs_the_diff_that_was_read(self):
        path = jobs.tray("todo") / "g.json"; jobs.save(path, {"job": "git", "do": "commit", "message": "Draw the night look", "diff": "0" * 64})
        with mock.patch.object(jobs, "run", lambda cmd, env=None, minutes=0: (0, "diff --git a/x b/x")): jobs.one(path)
        self.assertIn("isn't what was read", jobs.load(jobs.tray("failed") / "g.json")["problem"])


if __name__ == "__main__": unittest.main()
