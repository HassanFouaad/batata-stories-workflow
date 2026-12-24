"""Tests for long films. Run: python tools/test_film.py

The film here is nonsense, built word by word to exercise the checks. Don't read it as a story.
Each failure test takes a passing film, breaks one thing, and expects the matching code.
"""
import contextlib, io, json, re, shutil, subprocess, sys, tempfile, unittest, unittest.mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import batata as b, film
from test_batata import desk

WHO = "الراجل الست الساعي الجار المخبر البواب العمدة المدرس".split()
DID = "راح رجع سأل فتح قفل شاف سمع استنى لقى".split()
WHAT = "الباب الدفتر الشباك الصندوق المفتاح الجواب الكرسي السلم اللمبة الشنطة".split()
WHERE = ["في البيت", "عند المحطة", "تحت السلم", "ورا الدكان", "جنب القهوة"]
ANSWERS = "مروحة بطيخة طرابيش فانوس قبقاب زعبوط".split()             # one odd word gives each chapter's answer away
ROLES = "opening build build reversal other-side answer".split()
KINDS = "place alive paper alive acted".split()


def lines_for(c):
    rows = []
    for n in range(24):
        text = f"{WHO[(n + c) % 8]} {DID[n % 9]} {WHAT[(n + c) % 10]} {WHERE[n % 5]} و{WHO[(n * 3 + c) % 8]} {DID[(n + c) % 9]} {WHAT[(n * 7) % 10]} تاني يوم"
        if n == 22: text += f" وكانت {ANSWERS[c]}"
        rows.append({"id": f"l{n + 1}", "kind": "fact", "text": text + ".", "claims": ["k1"], "adds": f"chapter {'abcdef'[c]} idea {'abcdefghijklmnopqrstuvwxyz'[n]}", "hope": f"{'abcdef'[c]} {n // 8}"})
    if c % 2: rows[-1].update(kind="insight", claims=[])
    if c == 5: rows.append({"id": "l25", "kind": "ask", "text": "ولو الفيديو عجبك… ما تنساش اللايك."})
    return rows

def make_chapter(folder, c, fps=24):
    ch, clock, heard = b.template("chapter.json"), 0.3, []
    ch["lines"] = lines_for(c)
    for line in ch["lines"]:
        if line["kind"] == "ask": clock += 0.5
        for word in line["text"].split():
            heard.append({"word": word, "start": round(clock, 3), "end": round(clock + 0.3, 3)})
            clock += 0.36
        clock += 0.4
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "voice.wav").write_bytes(b"voice %d" % c)
    ch.update(answer_terms=[ANSWERS[c]], reveal_line="l23", voice={"file": "voice.wav", "sha256": b.sha(folder / "voice.wav"), "read": "calm"})
    b.save(folder / "chapter.json", ch)
    b.save(folder / "align.json", heard)
    return ch

def finish_chapter(folder, c):
    """Times, board, drawings, a stand-in video and its review."""
    ch = b.load(folder / "chapter.json")
    words = b.import_words(b.read(folder), b.heard_words(folder / "align.json"))
    b.save(folder / "words.json", words)
    first = {l["id"]: next(w["id"] for w in words if w["line"] == l["id"]) for l in ch["lines"]}
    ids = list(first)
    ch["total"] = words[-1]["id"] + ".out+24"
    ch["shots"] = [{"id": f"s{n + 1}", "from": "0" if n == 0 else first[i] + "-2", "to": ch["total"] if n == len(ids) - 1 else first[ids[n + 1]] + "-2", "place": f"room {n % 5}", "kind": KINDS[n % 5],
                    "size": ["wide", "medium", "close", "insert"][n % 4], "angle": "front", "focus": [700, 300, 300, 300], "change": f"change {n}", "light": "lamp, left",
                    "who": "somebody", "verb": "waits", "pose_from": "up", "pose_to": f"down {n}", "art": [f"d{n % 24}"]} for n, i in enumerate(ids)]
    ch["opening"] = {"action": "10", "odd": first["l2"], "question": first["l3"]}
    ch["reveal"] = {"from": first["l23"], "full": first["l23"] + "+6", "clear_until": first["l25"] + "-2" if "l25" in first else ch["total"], "words_on_screen": 0}
    ch["contacts"] = [{"id": "k1", "a": "hand", "from": "40", "to": "50"}]
    b.save(folder / "anchors.json", {"hand": {str(f): [500, 500] for f in range(40, 50)}})
    for n in range(24):
        (folder / f"d{n}").write_bytes(b"drawing %d %d" % (c, n))
        ch["assets"].append({"id": f"d{n}", "file": f"d{n}", "sha256": b.sha(folder / f"d{n}"), "licence": "own", "evidence": "made here", "commercial": True})
    for s in ch["shots"]: s["art"] = [f"{folder.name}-{s['art'][0]}"]
    for a in ch["assets"]: a["id"] = f"{folder.name}-{a['id']}"
    (folder / "cut.mp4").write_bytes(b"chapter %d" % c)
    ch.update(candidate="cut.mp4", animatic="grey.mp4", proofs={"animatic": "the reader followed the man and the letter"})
    b.save(folder / "chapter.json", ch)
    desk(folder, "../cast.json")
    review(folder, folder / "cut.mp4", b.timeline(b.prepared(folder))["total"], [("passes", b.PASSES)])

def review(folder, video, frames, parts, lufs=-14.0):
    code = b.sha(video)
    b.save(folder / f"review-{code[:12]}.json", {"sha256": code, "reviewer": "fresh context 1", "fresh_context": True, "issues": [],
        "measured": {"size": "1920x1080", "fps": "24/1", "codec": "h264", "pixels": "yuv420p", "frames": frames, "audio_rate": 48000, "streams": 2, "decode_errors": 0,
                     "color": "bt709", "lufs": lufs, "peak": -1.8, "black": [], "still": [], "silent": []},
        **{part: {k: f"{part} {k}: watched from 0:00 to 1:30, plain note" for k in keys} for part, keys in parts}})

def sample(folder):
    """A complete long film that passes every gate."""
    f = b.template("film.json")
    sources = [{"ref": f"S{n}", "where": "page 3", "says": "invented words"} for n in range(1, 5)]
    f.update(id="file-1", cast="cast.json", treatment_why="the stairs, and the face", answer_terms=[ANSWERS[5]], promise_line="l6", claims=[{"id": "k1", "status": "documented", "primary": True, "sources": sources, "checked_by": "source-check"}],
             pattern={"shape": "two-versions", "opening": "object", "turn": "face", "ending": "gesture"}, proofs={k: "the reader saw a man waiting" for k in ("opening", "hardest", "ending")}, ad_breaks=["c3"],
             chapters=[{"id": f"c{n + 1}", "role": role, "title": f"باب {WHAT[n]}", "question": "what now?", "answer": "this", "opens_next": "but why?"} for n, role in enumerate(ROLES)])
    f["pick"].update(from_reel="reel seven, forty comments asked", reel_left_out=["what happened to her?", "who paid?"], retell="راجل بيستنى جواب", want="يعرف", obstacle="السكوت", cost="عمره", feeling="حنين",
                     send_to="لأبوه", instead_of=["story A", "story B"], crime=False, score=dict.fromkeys(b.SCORE, 2), risk=dict(dict.fromkeys(b.RISKS, False), owner_decision=""))
    f["package"].update(title="الراجل اللي استنى", cover_text="استنى مين؟", first_frame="راجل على كرسي", description="حكاية طويلة من المحطة.", comment="إنت كنت هتستنى؟", tests=[{"title": t, "cover_text": "استنى مين؟"} for t in ("الراجل اللي استنى", "كرسي على الرصيف", "عشرين سنة انتظار")])
    f["release"].update(youtube={"ai_use": True, "why": "synthetic narrator"}, facebook={"ai_info": True, "why": "synthetic voice"}, sources_in_words="مصادر متخيلة", owner_permission="owner, today")
    folder.mkdir(parents=True, exist_ok=True)
    b.save(folder / "film.json", f)
    for c in range(6): make_chapter(folder / f"c{c + 1}", c)
    for c in range(6): finish_chapter(folder / f"c{c + 1}", c)
    (folder / "film.mp4").write_bytes(b"joined one")
    f["candidate"] = "film.mp4"
    (folder / "film-facebook.mp4").write_bytes(b"joined one, shorter")
    start = film.ask_starts(f, {f"c{n}": b.prepared(folder / f"c{n}") for n in range(1, 7)})
    f["release"]["facebook"].update(file="film-facebook.mp4", sha256=b.sha(folder / "film-facebook.mp4"), made_from=b.sha(folder / "film.mp4"), frames=start)
    b.save(folder / "film.json", f)
    review(folder, folder / "film.mp4", sum(b.timeline(b.prepared(folder / f"c{n}"))["total"] for n in range(1, 7)), film.CARD)
    return f


class Film(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.master = Path(cls.tmp.name) / "master"
        sample(cls.master)
    @classmethod
    def tearDownClass(cls): cls.tmp.cleanup()
    def setUp(self):
        self.folder = Path(self.tmp.name) / "work" / "film"
        shutil.copytree(self.master, self.folder)
    def tearDown(self): shutil.rmtree(self.folder.parent)
    def codes(self, to="release"): return {row[1] for parts in film.gates(self.folder, to)[2].values() for _, rows in parts for row in rows if row[0] == "FAIL"}
    def breaks(self, code, change=None, chapter=None, to="release"):
        path = self.folder / (f"{chapter}/chapter.json" if chapter else "film.json")
        data = b.load(path)
        if change: change(data)
        b.save(path, data)
        self.assertIn(code, self.codes(to))
    def each(self, change):
        for n in range(1, 7):
            path = self.folder / f"c{n}" / "chapter.json"
            data = b.load(path)
            change(n, data)
            b.save(path, data)
    def said(self, call):
        with contextlib.redirect_stdout(io.StringIO()) as out: call()
        return out.getvalue()

    def test_sample_passes_every_gate(self): self.assertEqual(self.codes(), set())
    def test_new_film_starts_at_pick(self):
        place = self.folder.parent / "fresh"
        with unittest.mock.patch.object(sys, "argv", ["batata.py", "new", str(place), "file-2", "--long", "--chapters", "7"]): self.said(b.main)
        self.assertTrue((place / "c7" / "chapter.json").exists())
        text = self.said(lambda: film.next_step(place))
        self.assertIn("Stage: pick, film", text)
        self.assertIn("long/plan.md", text)
        self.assertLess(len(text.split()), 170)

    # is it worth ten minutes, and is it built to hold them?
    def test_no_reel_earned_it(self): self.breaks("F1", lambda f: f["pick"].update(from_reel=""))
    def test_nothing_left_to_answer(self): self.breaks("F1", lambda f: f["pick"].update(reel_left_out=["one question"]))
    def test_one_title_only(self): self.breaks("F2", lambda f: f["package"]["tests"].pop())
    def test_answer_in_a_test_title(self): self.breaks("P5", lambda f: f["package"]["tests"][1].update(title=f"سر ال{ANSWERS[5]}"))
    def test_four_chapters(self): self.breaks("F3", lambda f: f.update(chapters=f["chapters"][:4]))
    def test_chapter_that_lets_people_leave(self): self.breaks("F3", lambda f: f["chapters"][2].update(opens_next=""))
    def test_no_reversal(self): self.breaks("F4", lambda f: f["chapters"][3].update(role="build"))
    def test_other_side_is_missing(self): self.breaks("F4", lambda f: f["chapters"][4].update(role="build"))
    def test_reversal_in_the_first_minutes(self): self.breaks("F4", lambda f: (f["chapters"][3].update(role="build"), f["chapters"][1].update(role="reversal")))
    def test_answer_halfway(self): self.breaks("F4", lambda f: (f["chapters"][5].update(role="after"), f["chapters"][2].update(role="answer")))
    def test_answer_in_a_chapter_title(self): self.breaks("P5", lambda f: f["chapters"][1].update(title=f"حكاية {ANSWERS[5]}"))
    def test_three_sources(self): self.breaks("F5", lambda f: f["claims"][0]["sources"].pop())
    def test_nobody_opened_the_sources(self): self.breaks("S12", lambda f: f["claims"][0].update(checked_by=""))
    def test_two_chapters_say_the_same_thing(self): self.breaks("F6", lambda c: c["lines"][4].update(adds="chapter a idea c"), "c5")
    def test_script_too_short(self):
        self.each(lambda n, c: c.update(lines=c["lines"][:12] + c["lines"][22:]))
        self.assertIn("F7", self.codes("story"))
    def test_promise_made_too_late(self): self.breaks("F8", lambda f: f.update(promise_line="l12"))
    def test_film_answer_given_away_in_chapter_two(self): self.breaks("S5", lambda c: c["lines"][3].update(text=f"الراجل شاف {ANSWERS[5]} في البيت."), "c2")
    def test_flat_emotion(self):
        self.each(lambda n, c: [line.update(hope=["curious", "worried"][k % 2]) for k, line in enumerate(c["lines"])])
        self.assertIn("S10", self.codes("story"))
    def test_like_line_only_at_the_end_of_the_film(self):
        self.breaks("S16", lambda c: c["lines"][-1].update(kind="ask", text="ولو الفيديو عجبك… ما تنساش اللايك."), "c2", to="story")
        self.breaks("S16", lambda c: c["lines"].pop(), "c6", to="story")
    def test_no_point_of_view(self):
        self.each(lambda n, c: c["lines"][23].update(kind="fact", claims=["k1"]))
        self.assertIn("S9", self.codes("story"))

    # picture
    def test_shot_without_a_kind(self): self.breaks("T14", lambda c: c["shots"][3].pop("kind"), "c2")
    def test_three_of_a_kind(self):
        self.breaks("T15", lambda c: [s.update(kind="paper") for s in c["shots"][4:9]], "c2")
        rows = dict(film.gates(self.folder)[2]["board"])["c2"]
        self.assertEqual([row[2].split()[0] for row in rows if row[1] == "T15"], ["s7"])                    # said once for each run
        self.breaks("T15", lambda c: [s.update(kind="alive") for s in c["shots"][:3]], "c3")
    def test_slideshow(self):
        self.each(lambda n, c: [s.update(kind=["alive", "paper"][k % 2]) for k, s in enumerate(c["shots"])])
        self.assertIn("F9", self.codes("board"))
    def test_one_drawing_all_film_long(self):
        film_file = b.load(self.folder / "film.json")
        (self.folder / "face").write_bytes(b"one face")
        film_file["assets"] = [{"id": "face", "file": "face", "sha256": b.sha(self.folder / "face"), "licence": "own", "evidence": "made here", "commercial": True}]
        b.save(self.folder / "film.json", film_file)
        self.each(lambda n, c: [s["art"].append("face") for s in c["shots"][:2]])
        self.assertEqual(self.codes(), {"T5"})                     # shared drawings are found, and twelve uses are too many
    def test_things_under_the_subtitles(self): self.breaks("T4", lambda c: c["shots"][5].update(focus=[700, 800, 300, 200]), "c3")

    def test_grey_version_of_every_chapter(self):
        self.breaks("D2", lambda c: c["proofs"].update(animatic=""), "c2")
    def test_chapter_with_its_own_cast(self):
        eps = {"c1": {"cast": "../cast.json"}, "c2": {"cast": "../other.json"}}; r = b.Report(); film.check_same_people(eps, r); self.assertEqual([row[1] for row in r], ["D7"])

    # finishing
    def test_no_moving_tests(self): self.breaks("M1", lambda f: f["proofs"].update(hardest=""))
    def test_one_quiet_chapter(self):
        card = next((self.folder / "c4").glob("review-*.json"))
        b.save(card, dict(b.load(card), measured=dict(b.load(card)["measured"], lufs=-15.0)))
        card = next((self.folder / "c2").glob("review-*.json"))
        b.save(card, dict(b.load(card), measured=dict(b.load(card)["measured"], lufs=-13.2)))
        self.assertIn("R6", self.codes())
    def test_new_join_needs_a_new_review(self):
        (self.folder / "film.mp4").write_bytes(b"joined two")
        self.assertIn("R1", self.codes())
    def test_fixing_one_chapter_leaves_the_others_approved(self):
        (self.folder / "c3" / "cut.mp4").write_bytes(b"chapter three again")
        parts = {part: {row[1] for row in rows if row[0] == "FAIL"} for part, rows in film.gates(self.folder)[2]["cut"]}
        self.assertEqual((parts["c3"], parts["c2"], parts["c4"], parts["whole film"]), ({"R1"}, set(), set(), {"F0"}))
    def test_facebook_version_of_the_film(self): self.breaks("L5", lambda f: f["release"]["facebook"].update(frames=100))
    def test_ad_after_the_last_chapter(self): self.breaks("F10", lambda f: f.update(ad_breaks=["c6"]))
    def test_label_and_permission(self):
        self.breaks("L4", lambda f: f["release"]["facebook"].update(ai_info=False))
        self.breaks("L2", lambda f: f["release"].update(owner_permission=""))
        self.assertIn("open one source yourself. k1: S1, page 3", self.said(lambda: film.next_step(self.folder)))
    def test_next_names_one_chapter(self):
        self.breaks("T2", lambda c: c["shots"][2].update(change=""), "c4")
        text = self.said(lambda: film.next_step(self.folder))
        self.assertIn("Stage: board, c4, 1 to fix. Open only c4/chapter.json", text)
        self.assertIn("c3 done, c4 board, c5 done", text)
        with unittest.mock.patch.object(sys, "argv", ["batata.py", "next", str(self.folder / "c4")]): self.assertEqual(self.said(b.main), text)
    def test_films_and_reels_share_claims(self):
        f = b.load(self.folder / "film.json")
        b.save(self.folder.parent / "claims.json", f["claims"])
        b.save(self.folder / "film.json", dict(f, claims="../claims.json"))
        self.assertEqual(self.codes(), set())

    def test_guides_show_the_fields_the_checker_reads(self):
        root, shown = Path(b.__file__).resolve().parents[1], {}
        for path in (root / "long").glob("*.md"):
            for block in re.findall(r"```json\n(.*?)```", path.read_text(encoding="utf-8"), re.S):
                for key, rows in json.loads(block).items():
                    for row in rows if isinstance(rows, list) else [rows]: shown.setdefault(key, set()).update(row)
        f, plan = b.template("film.json"), (root / "long" / "plan.md").read_text(encoding="utf-8")
        self.assertEqual(set(f["chapters"][0]) - shown["chapters"], set())
        self.assertLessEqual({"from_reel", "reel_left_out"}, shown["pick"])
        self.assertLessEqual({"kind", "focus", "light"}, shown["shots"])
        for name in film.ROLES + ["promise_line", "answer_terms", "reveal_line"]: self.assertIn(f"`{name}`", plan)
        for name in b.SHOT_KINDS: self.assertIn(f"`{name}`", (root / "long" / "picture.md").read_text(encoding="utf-8"))
        for name in film.COLD + film.PASSES: self.assertIn(f"`{name}`", (root / "long" / "finish.md").read_text(encoding="utf-8"))
    def test_chapter_list_and_subtitles(self):
        self.said(lambda: film.frames(self.folder))
        listing = (self.folder / "chapters.txt").read_text("utf-8").splitlines()
        self.assertEqual((len(listing), listing[0].split()[0]), (6, "0:00"))
        whole = b.load(self.folder / "timeline.json")
        self.assertEqual([c["from"] for c in whole["chapters"][1:]], [c["to"] for c in whole["chapters"][:-1]])
        text = (self.folder / "captions.srt").read_text("utf-8")
        for n, c in enumerate(whole["chapters"]):
            word = b.load(self.folder / c["id"] / "words.json")[0]
            ms = round((c["from"] + b.first_frame(word["in"], 24)) * 1000 / 24)
            self.assertIn(f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03} -->", text)
        self.assertTrue(all(len(line) <= 45 for line in text.splitlines()), max(text.splitlines(), key=len))


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "needs FFmpeg")
class Join(unittest.TestCase):
    def test_chapters_join_frame_for_frame(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder, lengths = Path(tmp) / "it's حكاية one", [31, 24, 37]
            f = dict(b.template("film.json"), id="x", chapters=[{"id": f"c{n + 1}", "title": f"t{n}"} for n in range(3)])
            for n, frames in enumerate(lengths):
                place = folder / f"c{n + 1}"
                place.mkdir(parents=True)
                b.save(place / "chapter.json", dict(b.template("chapter.json"), total=str(frames), candidate="cut.mp4"))
                sound = frames / 24 + (.2 if n == 0 else -.1)       # chapter sound is never exactly as long as the picture
                subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"testsrc=size=1920x1080:rate=24", "-f", "lavfi", "-i", f"sine=frequency={300 + 200 * n}:sample_rate=48000", "-frames:v", str(frames),
                                "-af", f"atrim=0:{sound}", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", str(place / "cut.mp4")], check=True)
            b.save(folder / "film.json", f)
            with contextlib.redirect_stdout(io.StringIO()): film.join(folder, folder / "whole.mp4")
            m = b.measure(folder / "whole.mp4")
            self.assertEqual((m["size"], m["fps"], m["frames"], m["streams"], m["decode_errors"]), ("1920x1080", "24/1", sum(lengths), 2, 0))
            probe = lambda *a: subprocess.run(["ffprobe", "-v", "error", *a, "-of", "json", str(folder / "whole.mp4")], capture_output=True, text=True).stdout
            times = sorted(float(p["pts_time"]) for p in json.loads(probe("-select_streams", "v", "-show_entries", "packet=pts_time"))["packets"])
            self.assertTrue(all(abs(z - a - 1 / 24) < .002 for a, z in zip(times, times[1:])), "a frame is early or late at a join")
            streams = {s["codec_type"]: float(s["duration"]) for s in json.loads(probe("-show_entries", "stream=codec_type,duration"))["streams"]}
            self.assertLess(abs(streams["video"] - streams["audio"]), .03)
            with contextlib.redirect_stdout(io.StringIO()): film.sheets(folder, folder / "whole.mp4")
            self.assertTrue((folder / "sheets" / "joins.jpg").exists())


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    unittest.main(verbosity=1)
