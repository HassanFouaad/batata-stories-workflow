"""Tests for batata.py. Run: python tools/test_batata.py

The sample episode is invented and only exists to exercise the checks. Don't use it as a story model.
Each failure test takes a passing episode, breaks one thing, and expects the matching code.
"""
import contextlib, copy, io, json, math, re, shutil, subprocess, sys, tempfile, unittest, unittest.mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import batata as b, film

ROOT = Path(b.__file__).resolve().parents[1]
REEL = b.FORMATS["reel"]
SCRIPT = [("كل شهر كان بيقرالها جواب من ابنها… والورقة بيضا.", "الورق فاضي", "ليه بيكدب عليها؟"),
          ("عم سيد ساعي البريد، وأم حسن ما بتعرفش تقرا.", "مين هما", "ليه بيكدب عليها؟"),
          ("ابنها سافر يشتغل، بعت جوابين… وبعدين سكت.", "الجوابات وقفت", "خوف على الابن"),
          ("أول شهر قالها مفيش حاجة. وشاف وشّها.", "ليه بدأ", "خوف على الابن"),
          ("الشهر اللي بعده طلّع ورقة فاضية وقرا.", "بدأ يألّف", "يا رب ما يتكشفش"),
          ("أنا كويس يا أمّه، وباكل كويس.", "كلام الجواب", "يا رب ما يتكشفش"),
          ("سنة كاملة، اتناشر جواب، ولا حرف مكتوب.", "المدة والعدد", "يا رب ما يتكشفش"),
          ("وهي كل مرة تبوس الورقة وتشيلها في علبة البسكوت.", "بتحتفظ بيهم", "خوف من لحظة الكشف"),
          ("لحد ما جارتها فتحت العلبة.", "حد شاف الورق", "خوف من لحظة الكشف"),
          ("قالت لها: ما أنا عارفة. ابني بيقول لي يا ماما.", "كانت فاهمة من الأول", "ارتياح ووجع"),
          ("فيه كدبة بتبقى أحن من الحقيقة.", "رأي الراوي", "ارتياح ووجع"),
          ("ولو الفيديو عجبك… ما تنساش اللايك.", "", "")]
SIZES = ["wide", "medium", "close", "insert"]


def write(folder, ep):
    b.save(folder / "words.json", ep.get("words", []))
    b.save(folder / "episode.json", {k: v for k, v in ep.items() if k != "words"})

def desk(folder, cast="cast.json", people=("carver",)):
    """Finished takes, a grey version and a critic's card, standing in for what studio.py makes."""
    if not (folder / cast).exists():
        b.save(folder / cast, {"people": [{"id": p, "who": "somebody", "only_his": "a hooked nose", "body": {"age": .3 + .3 * i, "weight": .2 + .3 * i, "muscle": .9 - .4 * i, "height": .3 + .3 * i}, "sliders": {f"nose/{i}": .8}, "hair": {"line": [1 + i, 1]}, "refs": [{"for": "the face", "ref": "a photograph"}]} for i, p in enumerate(people)]})
    (folder / "takes").mkdir(exist_ok=True); (folder / "grey.mp4").write_bytes(b"grey")
    ep = b.prepared(folder)
    for s in b.timeline(ep)["shots"]:
        if not s.get("who"): continue
        out = folder / "drawn" / s["id"]; out.mkdir(parents=True); recipe = folder / "takes" / f"{s['id']}.json"
        b.save(recipe, {"people": [{"who": people[0], "keys": [{"when": 0}, {"when": 6}, {"when": 12}]}]}); (out / "0000.png").write_bytes(s["id"].encode())
        b.save(out / "take.json", {"shot": s["id"], "first": s["from"], "length": s["to"] - s["from"], "fps": ep["fps"], "recipe": b.sha(recipe), "cast": b.cast_code(b.load(folder / cast)["people"], {people[0]}), "problems": [], "drawings": [{"file": "0000.png", "sha256": b.sha(out / "0000.png")}]})
    b.save(folder / f"drawings-{b.takes_code(ep, folder)[:12]}.json", {"reviewer": "fresh context 2", "fresh_context": True, "issues": [], "hands": [{"shot": s["id"], "fingers": 5, "reads": "holding a page"} for s, _, _ in b.drawn(ep, folder)], "passes": {k: f"looked at {k} in s1, drawing 0014, nothing wrong" for k in b.DRAWN}})

def sample(folder):
    """A complete episode that passes every gate."""
    ep, lines, clock, heard = b.load(ROOT / "templates" / "episode.json"), [], 0.2, []
    for i, (text, adds, hope) in enumerate(SCRIPT, 1):
        lines.append({"id": f"l{i}", "text": text, "claims": ["c1"], "adds": adds, "hope": hope})
        if i == len(SCRIPT): clock += 0.5                          # the story ends, then he asks
        for word in text.split():
            heard.append({"word": word, "start": round(clock, 3), "end": round(clock + 0.3, 3)})
            clock += 0.36
        clock += 0.4
    lines[-2].update(kind="insight", claims=[])
    lines[-1] = {"id": lines[-1]["id"], "kind": "ask", "text": lines[-1]["text"]}
    sources = [{"ref": f"S{n}", "where": "page 3", "says": "invented words"} for n in (1, 2)]
    ep.update(id="sample", treatment="pencil", treatment_why="his eyes follow lines that aren't there", lines=lines, reveal_line="l10",
              answer_terms=["يا ماما", "أنا عارفة"], target_seconds=45, claims=[{"id": "c1", "status": "documented", "sources": sources, "checked_by": "source-check"}],
              pattern={"shape": "knew-all-along", "opening": "object", "turn": "face", "ending": "gesture"})
    ep["pick"].update(retell="ساعي بريد بيقرا لأم جوابات فاضية، وهي عارفة", want="يطمنها", obstacle="مفيش جوابات", cost="بيكدب كل شهر", feeling="حنان ووجع",
                      send_to="لأمه، عشان يكلمها", instead_of=["story A: no picture", "story B: one rumour"], crime=False, score=dict.fromkeys(b.SCORE, 2),
                      risk=dict(dict.fromkeys(b.RISKS, False), owner_decision=""))
    ep["package"].update(title="الجواب الفاضي", cover_text="ليه بيقرالها ورقة بيضا؟", first_frame="راجل بيقرا من ورقة فاضية",
                         description="ساعي بريد وأم مستنية جواب. حكاية من شبرا.", comment="إنت كنت هتقولها؟", tags=["حكاوي"])
    folder.mkdir(parents=True)
    (folder / "voice.wav").write_bytes(b"voice")
    b.save(folder / "align.json", {"segments": [{"text": "كلام كتير", "words": heard}]})
    ep["voice"] = {"file": "voice.wav", "sha256": b.sha(folder / "voice.wav"), "read": "calm"}
    ep["words"] = b.import_words(ep, b.heard_words(folder / "align.json"))
    first = {l["id"]: next(w["id"] for w in ep["words"] if w["line"] == l["id"]) for l in lines}
    ep["total"] = ep["words"][-1]["id"] + ".out+24"
    for i, line in enumerate(lines):
        ep["shots"].append({"id": f"s{i + 1}", "from": "0" if i == 0 else first[line["id"]] + "-2",
                            "to": ep["total"] if i == len(lines) - 1 else first[lines[i + 1]["id"]] + "-2", "place": "stairs",
                            "size": SIZES[i % 4], "angle": "front", "focus": [400, 500, 200, 200], "change": f"change {i}", "light": "window, left",
                            "who": "عم سيد", "verb": "يخبّي", "pose_from": "واقف", "pose_to": f"مايل {i}", "art": [f"a{i + 1}"]})
    ep["opening"] = {"action": "6", "odd": "w8", "change": first["l2"], "question": first["l3"]}
    ep["texts"] = [{"id": "t1", "text": "١٢", "from": first["l7"], "to": first["l8"], "claim": "c1", "box": [400, 400, 200, 160]}]
    ep["sounds"] = [{"asset": "paper", "at": "w3", "job": "contact"}]
    ep["cues"] = {"answer": first["l10"]}
    ep["reveal"] = {"from": "answer", "full": "answer+6", "clear_until": first["l12"] + "-2", "words_on_screen": 2}
    ep["contacts"] = [{"id": "k1", "a": "hand", "b": "lid", "from": "40", "to": "60"}, {"id": "k2", "a": "foot", "from": "40", "to": "60"},
                      {"id": "k3", "a": "tin", "roll": 100, "from": "40", "to": "60"}]
    b.save(folder / "anchors.json", {"hand": {f: [f * 5, 700] for f in range(40, 60)}, "lid": {f: [f * 5 + 1, 701] for f in range(40, 60)},
                                     "foot": {f: [300, 1200] for f in range(40, 60)}, "tin": {f: [900 - f * 4, 1000, -f * 4 / (math.pi * 100) * 360] for f in range(40, 60)}})
    for name in [f"a{i + 1}" for i in range(len(lines))] + ["paper"]:
        (folder / name).write_bytes(name.encode())
        ep["assets"].append({"id": name, "file": name, "sha256": b.sha(folder / name), "licence": "own", "evidence": "made here", "commercial": True})
    ep["proofs"] = {k: "the reader saw a man reading an empty page" for k in ("animatic", "opening", "hardest", "ending")}; ep.update(cast="cast.json", animatic="grey.mp4")
    (folder / "film.mp4").write_bytes(b"render one")
    ep["candidate"] = "film.mp4"
    ep["release"].update(youtube={"ai_use": True, "why": "synthetic narrator"}, facebook={"ai_info": True, "why": "realistic synthetic voice"}, instagram={"ai_info": True, "why": "same voice"},
                         sources_in_words="قصة متخيلة للاختبار", owner_permission="owner, 2026-12-23")
    write(folder, ep)
    desk(folder)
    (folder / "film-facebook.mp4").write_bytes(b"render one, shorter")
    for platform in ("facebook", "instagram"):
        ep["release"][platform].update(file="film-facebook.mp4", sha256=b.sha(folder / "film-facebook.mp4"), made_from=b.sha(folder / "film.mp4"), frames=b.ask_starts(b.prepared(folder)))
    write(folder, ep)
    code = b.sha(folder / "film.mp4")
    b.save(folder / f"review-{code[:12]}.json", {
        "sha256": code, "reviewer": "fresh context 1", "fresh_context": True, "issues": [],
        "measured": {"size": "1080x1920", "fps": "24/1", "codec": "h264", "pixels": "yuv420p", "frames": b.timeline(b.prepared(folder))["total"],
                     "audio_rate": 48000, "streams": 2, "decode_errors": 0, "color": "bt709", "lufs": -14.2, "peak": -1.8, "black": [], "still": [], "silent": []},
        "cold_read": {k: f"plain description number {n} of the film" for n, k in enumerate(b.COLD)},
        "passes": {k: f"watched {k} from 0:00 to 0:40, nothing wrong seen" for k in b.PASSES}})
    return ep


class Gates(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.folder = Path(self.tmp.name) / "sample"
        self.ep = sample(self.folder)
    def tearDown(self): self.tmp.cleanup()
    def codes(self, level="FAIL"): return {row[1] for rows in b.run_checks(self.folder)[1].values() for row in rows if row[0] == level}
    def breaks(self, code, change=None, level="FAIL"):
        ep = copy.deepcopy(self.ep)
        if change: change(ep)
        write(self.folder, ep)
        self.assertIn(code, self.codes(level))
    def edit(self, pattern, change):
        path = next(self.folder.glob(pattern))
        data = b.load(path)
        change(data)
        b.save(path, data)

    def test_sample_passes_every_gate(self): self.assertEqual(self.codes(), set())
    def test_blank_template_fails_the_first_gate(self):
        shutil.copy(ROOT / "templates" / "episode.json", self.folder / "episode.json")
        self.assertTrue({"P1", "P2", "P3", "P6", "P7", "P9", "P10", "P11", "P12"} <= self.codes())
    def test_next_is_short(self):
        ep = copy.deepcopy(self.ep)
        ep["lines"][0]["text"] = "سنة ستين كان بيقرالها جواب"
        write(self.folder, ep)
        with contextlib.redirect_stdout(io.StringIO()) as out: self.assertEqual(b.next_step(self.folder), 1)
        self.assertIn("stages/story.md", out.getvalue())
        self.assertLess(len(out.getvalue().split()), 150)

    # story choice and packaging
    def test_weak_story_score(self):
        self.breaks("P2", lambda e: e["pick"]["score"].update(proof=0))
        self.breaks("P2", lambda e: e["pick"].update(score=dict.fromkeys(b.SCORE, 1)))
    def test_first_idea_taken_without_rivals(self): self.breaks("P10", lambda e: e["pick"].update(instead_of=[]))
    def test_link_in_description(self): self.breaks("P4", lambda e: e["package"].update(description="شوف example.com"))
    def test_answer_in_title(self): self.breaks("P5", lambda e: e["package"].update(title="بيقول لي يا ماما"))
    def test_bait_in_description(self):
        for text in ("اعمل منشن لصاحبك", "تابعونا", "شير يا جماعة"): self.breaks("P8", lambda e: e["package"].update(description=text))
    def test_living_person_needs_the_owner(self): self.breaks("P7", lambda e: e["pick"]["risk"].update(living_private_person=True))
    def test_third_crime_film_in_a_row_is_allowed(self):
        rows = [{"id": n, "shape": s, "crime": True} for n, s in (("heist", "perfect-plan"), ("manhunt", "closing-in"))]
        b.save(self.folder.parent / "ledger.json", rows)
        write(self.folder, dict(self.ep, pick=dict(self.ep["pick"], crime=True)))
        self.assertEqual(self.codes(), set())
        self.breaks("P11", lambda e: e["pick"].update(crime=None))                  # it still has to say whether it's a crime story
    def test_long_films_are_compared_with_long_films(self):
        b.save(self.folder.parent / "ledger.json", [dict(self.ep["pattern"], id="older", format="film")])
        write(self.folder, self.ep)
        self.assertNotIn("P6", self.codes())
    def test_ledger_is_found_at_the_top_of_the_private_folder(self):
        ledger = self.folder.parent.parent / "ledger.json"
        self.assertEqual(b.find_ledger(self.folder), (self.folder.parent / "ledger.json").resolve())
        with unittest.mock.patch.object(Path, "exists", lambda p: p == ledger.resolve()): self.assertEqual(b.find_ledger(self.folder), ledger.resolve())
    def test_same_film_again(self):
        b.save(self.folder.parent / "ledger.json", [dict(self.ep["pattern"], id="older", treatment="museum")])
        self.breaks("P6")
    def test_third_ending_of_the_same_kind(self):
        b.save(self.folder.parent / "ledger.json", [{"id": n, "ending": "gesture", "treatment": "museum"} for n in ("one", "two")])
        self.breaks("P6")

    def test_logging_twice_keeps_the_numbers(self):
        ledger = self.folder.parent / "ledger.json"
        with contextlib.redirect_stdout(io.StringIO()):
            for _ in range(2):
                with unittest.mock.patch.object(sys, "argv", ["batata.py", "log", str(self.folder)]): b.main()
                rows = b.load(ledger)
                rows[0]["views_24h"] = 120
                b.save(ledger, rows)
        self.assertEqual([(r["id"], r["views_24h"]) for r in b.load(ledger)], [("sample", 120)])

    # evidence and writing
    def test_documented_claim_with_one_source(self): self.breaks("S1", lambda e: e["claims"][0]["sources"].pop())
    def test_source_without_its_words(self): self.breaks("S1", lambda e: e["claims"][0]["sources"][0].update(says=""))
    def test_nobody_opened_the_sources(self): self.breaks("S12", lambda e: e["claims"][0].update(checked_by=""))
    def test_creator_script_only_makes_research_optional(self):
        self.ep['claims'][0].update(sources=[], checked_by='')
        self.ep['creator_script'] = dict(episode='sample', skip_research=True, reason='Creator provided final copy', sha256=b.script_digest(self.ep))
        write(self.folder, self.ep)
        self.assertEqual(self.codes(), set())
        self.assertTrue({'S1', 'S12'} <= self.codes('WARN'))
        self.assertEqual(b.prepared(self.folder)['claims'][0]['checked_by'], '')
        self.breaks('L2', lambda e: e['release'].update(owner_permission=''))
        with contextlib.redirect_stdout(io.StringIO()) as out: self.assertEqual(b.next_step(self.folder), 1)
        self.assertIn('Publishing still needs permission', out.getvalue())
        self.breaks('S1', lambda e: e['claims'][0].update(status='invented'))
        self.breaks('S2', lambda e: e['lines'][0].update(claims=['missing']))
        self.breaks('S3', lambda e: e['claims'][0].update(status='disputed'))
        self.breaks('P7', lambda e: e['pick']['risk'].update(minor=True))
        self.breaks('A1', lambda e: e['assets'][0].update(commercial=False))
        self.breaks('V3', lambda e: e['voice'].update(sha256=''))
    def test_creator_choice_expires_and_cannot_be_inherited(self):
        self.ep['claims'][0].update(sources=[], checked_by='')
        self.ep['creator_script'] = dict(episode='sample', skip_research=True, reason='Creator supplied', sha256=b.script_digest(self.ep))
        for change in (lambda e: e.update(id='other'), lambda e: e['lines'][0].update(text='غيرت الكلام.'),
                       lambda e: e['creator_script'].update(skip_research='true'), lambda e: e['creator_script'].update(reason=''),
                       lambda e: e.update(creator_script=True)):
            self.breaks('S12', change)
            self.assertIn('S1', self.codes())
        self.assertFalse(b.creator_script(dict(self.ep, format='chapter')))
    def test_line_without_a_claim(self): self.breaks("S2", lambda e: e["lines"][4].update(claims=[]))
    def test_too_many_bridges(self):
        def bridge(e):
            for line in e["lines"][2:5]: line.update(kind="bridge", claims=[])
        self.breaks("S2", bridge)
    def test_disputed_claim_told_as_fact(self): self.breaks("S3", lambda e: e["claims"][0].update(status="disputed"))
    def test_desk_is_not_an_attribution(self):                     # «مكتب» contains «كتب»
        self.assertIsNone(b.SAID_BY.search(b.norm("دخل المكتب وقعد")))
        for line in ("الجرايد وقتها كتبت إن", "محضر البوليس بيقول", "جاره حكى بعدين", "وحسب كلامه هو", "فيه روايتين"): self.assertIsNotNone(b.SAID_BY.search(b.norm(line)))
    def test_opening_on_a_year(self): self.breaks("S4", lambda e: e["lines"][0].update(text="سنة ستين كان بيقرالها جواب"))
    def test_opening_on_a_greeting(self): self.breaks("S4", lambda e: e["lines"][0].update(text="النهارده هنحكي حكاية ساعي بريد"))
    def test_answer_said_too_early(self): self.breaks("S5", lambda e: e["lines"][2].update(text="ابنها كان بيقول يا ماما"))
    def test_two_lines_add_the_same_thing(self): self.breaks("S6", lambda e: e["lines"][3].update(adds="مين هما"))
    def test_question_tic(self):
        def ask(e):
            for line in e["lines"][:4]: line["text"] += " ليه؟"
        self.breaks("S7", ask)
    def test_engagement_bait(self): self.breaks("S8", lambda e: e["lines"][8].update(text="اعملوا لايك"))
    def test_like_line_comes_last_and_once(self):
        self.breaks("S16", lambda e: e["lines"].pop())
        self.breaks("S16", lambda e: e["lines"].insert(3, e["lines"].pop()))
        self.breaks("S16", lambda e: e["lines"][-1].update(text="ولو الفيديو عجبك قول لأصحابك."))
        self.breaks("S16", lambda e: e["lines"][-1].update(text="لو سمحتم يا جماعة اعملوا لايك واشتركوا وفعلوا الجرس وابعتوا الفيديو لكل أصحابكم دلوقتي"))
    def test_like_line_needs_its_own_shot(self):
        self.breaks("T16", lambda e: (e["shots"].pop(), e["shots"][-1].update(to=e["total"])))
    def test_like_line_waits_for_the_story_to_end(self):
        words = b.load(self.folder / "words.json")
        ask = [w for w in words if w["line"] == self.ep["lines"][-1]["id"]]
        for w in ask: w["in"], w["out"] = round(w["in"] - 0.6, 3), round(w["out"] - 0.6, 3)
        b.save(self.folder / "words.json", words)
        self.assertIn("V5", self.codes())
    def test_answer_stays_readable_without_the_like_line(self):
        ask = b.ask_starts(b.prepared(self.folder))
        self.breaks("T7", lambda e: e["reveal"].update(full=ask - 6, clear_until=e["total"]))
    def test_links_and_begging_stay_out_of_the_film(self):
        self.breaks("P4", lambda e: e["lines"][4].update(text="القصة كلها على batata.com"))
        self.breaks("P4", lambda e: e["texts"].append({"id": "t9", "text": "www.batata.com", "from": "w20", "to": "w26", "box": [400, 420, 240, 160], "device": "a sign"}))
        self.breaks("P8", lambda e: e["texts"].append({"id": "t9", "text": "اعمل لايك", "from": "w20", "to": "w26", "box": [400, 420, 240, 160], "device": "a sign"}))
    def test_new_film_starts_with_the_like_line(self):
        new = self.folder / "fresh"
        subprocess.run([sys.executable, "-B", str(Path(b.__file__)), "new", str(new), "x"], check=True, capture_output=True)
        lines = b.load(new / "episode.json")["lines"]
        self.assertEqual([l["kind"] for l in lines], ["ask"])
        r = b.Report()
        b.check_story(b.read(new), r, new)
        self.assertEqual({row[1] for row in r}, {"S2"})
    def test_first_comment_needs_a_question(self): self.breaks("P12", lambda e: e["package"].update(comment="حكاية جميلة"))
    def test_no_point_of_view(self): self.breaks("S9", lambda e: e["lines"][-2].update(kind="fact", claims=["c1"]))
    def test_flat_emotion(self):
        def flat(e):
            for line in e["lines"]: line["hope"] = "فضول"
        self.breaks("S10", flat)
    def test_news_language_is_flagged(self):
        self.breaks("S13", lambda e: e["lines"][4].update(text="تم فتح الورقة"), level="WARN")
        for line in ("كان هناك راجل", "قام بقراءة الجواب", "لم يفتح الباب", "الأم لا تقرأ", "على الفور قام", "فقط مرتين"): self.assertIsNotNone(b.WRITTEN.search(b.norm(line)), line)
        for line in ("قام وقف وفتح الباب", "لمّ الورق في شنطة", "لا يا حبيبي", "كان قاعد هناك"): self.assertIsNone(b.WRITTEN.search(b.norm(line)), line)
    def test_digits_in_the_script(self): self.breaks("S15", lambda e: e["lines"][6].update(text="سنة كاملة، ١٢ جواب، ولا حرف مكتوب."))
    def test_claims_can_live_in_a_shared_file(self):
        b.save(self.folder.parent / "claims.json", self.ep["claims"])
        write(self.folder, dict(self.ep, claims="../claims.json"))
        self.assertEqual(self.codes(), set())
        b.save(self.folder.parent / "claims.json", [])
        self.assertIn("S2", self.codes())
    def test_invented_feelings_are_flagged(self): self.breaks("S14", lambda e: e["lines"][3].update(text="أول شهر خاف عليها. وسكت."), level="WARN")

    # voice and captions
    def test_script_changed_after_recording(self):
        self.breaks("V1", lambda e: e["lines"][1].update(text="عم سيد راح"))
        self.breaks("V1", lambda e: e["lines"].pop(6))                      # cut from the script, still in the recording
        self.breaks("V1", lambda e: e["lines"].insert(2, e["lines"].pop(3)))
    def test_caption_runs_across_a_sentence(self):
        def glue(e):
            line = [w for w in e["words"] if w["line"] == "l4"]
            for w in line[3:6]: w["g"] = line[3]["g"]
        self.breaks("V2", glue)
    def test_caption_ends_on_a_weak_word(self):
        def cut(e):
            for n, w in enumerate(w for w in e["words"] if w["line"] == "l1"): w["g"] = 0 if n < 2 else 1 if n < 6 else 2
        self.breaks("V2", cut)
    def test_new_voice_with_old_times(self):
        (self.folder / "voice.wav").write_bytes(b"other")          # same length, different take
        self.breaks("V3")
    def test_late_first_word(self): self.breaks("V4", lambda e: e["words"][0].update({"in": 0.51, "out": 0.55}))
    def test_unexplained_silence(self):
        def gap(e):
            for w in e["words"][20:]: w["in"] += 1.33; w["out"] += 1.33
        self.breaks("V5", gap)
    def test_reel_pause_warning_before_the_hard_limit(self):
        def pauses(seconds, reason='', kind='reel'):
            ep = copy.deepcopy(self.ep)
            left, right = ep['words'][19:21]
            shift = left['out'] + seconds - right['in']
            for w in ep['words'][20:]:
                w['in'] += shift
                w['out'] += shift
            ep.update(format=kind, pauses=[{'after': left['id'], 'why': reason}])
            report = b.Report()
            b.check_voice(ep, report, self.folder)
            return [row for row in report if row[1] == 'V5']
        self.assertEqual(pauses(1.0), [])
        warning, = pauses(1.05)
        self.assertEqual(warning[0], 'WARN')
        self.assertIn('w20 and w21', warning[2])
        self.assertEqual(pauses(1.05, 'wait for the lid to open'), [])
        self.assertEqual(pauses(1.05, kind='chapter'), [])
        self.assertEqual([r[0] for r in pauses(1.2)], ['WARN'])
        self.assertEqual([r[0] for r in pauses(1.25)], ['FAIL'])
    def test_guessed_word_times(self): self.breaks("V6", lambda e: e["words"][4].update(guess=True))

    # board
    def test_gap_between_shots(self): self.breaks("T1", lambda e: e["shots"][3].update({"to": "300"}))
    def test_shot_where_nothing_changes(self): self.breaks("T2", lambda e: e["shots"][2].update(change=""))
    def test_opening_action_after_one_second(self): self.breaks("T3", lambda e: e["opening"].update(action="28"))
    def test_no_second_question_by_ten_seconds(self):
        self.breaks("T3", lambda e: e["opening"].update(question="10.5s"))
        self.breaks("T3", lambda e: e["opening"].pop("question"))
    def test_captions_under_the_phone_buttons(self): self.breaks("T4", lambda e: e.update(caption_box=[0, 1388, 1080, 107]))
    def test_captions_over_the_action(self): self.breaks("T4", lambda e: e["shots"][4].update(focus=[400, 900, 300, 300]))
    def test_invalid_shot_caption_box_is_rejected(self):
        for invalid in [None, [], [192, 288, 696], [192, 288, 695, 208], [192, 288, 696, -1]]:
            self.breaks("T4", lambda e: e["shots"][4].update(caption_box=invalid))
    def test_relocated_caption_must_clear_action_and_phone_controls(self):
        self.breaks("T4", lambda e: e["shots"][4].update(caption_box=[192, 288, 696, 208], focus=[300, 310, 200, 160]))
        self.breaks("T4", lambda e: e["shots"][4].update(caption_box=[192, 1460, 696, 208]))
    def test_opening_without_a_focus(self): self.breaks("T4", lambda e: e["shots"][0].pop("focus"))
    def test_one_drawing_in_five_shots(self):
        def reuse(e):
            for s in e["shots"][:5]: s["art"] = ["a1"]
        self.breaks("T5", reuse)
    def test_on_screen_text_without_a_claim(self): self.breaks("T6", lambda e: e["texts"][0].pop("claim"))
    def test_answer_on_screen_too_early(self): self.breaks("P5", lambda e: e["texts"][0].update(text="يا ماما"))
    def test_title_held_for_three_quarters_of_a_second(self): self.breaks("T7", lambda e: e["reveal"].update(clear_until="reveal_last+18"))
    def test_sliding_figure_with_one_pose(self): self.breaks("T10", lambda e: e["shots"][4].update(pose_to="واقف"))
    def test_film_cut_on_the_last_syllable(self):
        def clip(e): e["total"] = e["shots"][-1]["to"] = e["reveal"]["clear_until"] = e["words"][-1]["id"] + ".out+2"
        self.breaks("T12", clip)
    def test_light_jumps_sides_in_one_place(self): self.breaks("T13", lambda e: e["shots"][5].update(light="window, right"))

    # the drawing desk
    def test_nobody_was_cast(self): self.breaks("D0", lambda e: e.update(cast=""))
    def test_person_nobody_looked_up(self):
        self.edit("cast.json", lambda c: c["people"][0].update(refs=[])); self.assertIn("D1", self.codes())
    def test_person_with_nothing_of_his_own(self):
        self.edit("cast.json", lambda c: c["people"][0].update(only_his="")); self.assertIn("D1", self.codes())
    def test_two_people_who_look_like_brothers(self):
        self.edit("cast.json", lambda c: c["people"].append(dict(c["people"][0], id="clerk", who="somebody else"))); self.assertIn("D1", self.codes())
        self.edit("cast.json", lambda c: c["people"][1].update(body={"age": .9, "weight": .9, "muscle": .2, "height": .8}, sliders={"chin/chin-width-incr": .8}, hair={"style": "bald"})); self.assertNotIn("D1", self.codes())
    def test_grey_version_nobody_watched(self):
        self.breaks("D2", lambda e: e["proofs"].update(animatic=""))
        self.breaks("D2", lambda e: e.update(animatic="gone.mp4"))
    def test_shot_without_finished_drawings(self): shutil.rmtree(self.folder / "drawn" / "s3"); self.assertIn("D3", self.codes())
    def test_person_changed_after_they_were_drawn(self): self.edit("cast.json", lambda c: c["people"][0]["sliders"].update({"nose/new": 1})); self.assertIn("D3", self.codes())
    def test_a_recipe_without_who_on_the_board_still_counts(self):
        self.edit("episode.json", lambda ep: ep["shots"][2].pop("who")); shutil.rmtree(self.folder / "drawn" / b.timeline(b.prepared(self.folder))["shots"][2]["id"]); self.assertIn("D3", self.codes())
    def test_a_note_about_a_person_changes_no_drawing(self): self.edit("cast.json", lambda c: c["people"][0].update(who="somebody else")); self.assertNotIn("D3", self.codes())
    def test_recipe_changed_after_it_was_drawn(self): self.edit("takes/s3.json", lambda t: t["people"][0]["keys"].append({"when": 20})); self.assertIn("D3", self.codes())
    def test_shot_moved_after_it_was_drawn(self): self.breaks("D3", lambda e: (e["shots"][2].update({"to": e["shots"][2]["to"][:-1] + "6"}), e["shots"][3].update({"from": e["shots"][2]["to"]})))
    def test_drawing_changed_by_hand(self): (self.folder / "drawn" / "s3" / "0000.png").write_bytes(b"touched up"); self.assertIn("D3", self.codes())
    def test_body_that_cannot_do_it(self): self.edit("drawn/s3/take.json", lambda t: t.update(problems=["carver.hand.R can't reach by 40 mm"])); self.assertIn("D4", self.codes())
    def test_two_poses_are_not_a_move(self): self.edit("takes/s1.json", lambda t: t["people"][0]["keys"].pop()); self.assertIn("D5", self.codes())
    def test_walk_needs_no_poses(self):
        def walk(t): t["people"][0].pop("keys"); t["people"][0]["walk"] = {"from": [0, 0], "to": [0, -2]}
        self.edit("takes/s1.json", walk); self.assertNotIn("D5", self.codes())
    def test_new_drawings_need_a_new_critic(self): self.edit("drawn/s3/take.json", lambda t: t.update(version=2)); self.assertIn("D6", self.codes())
    def test_maker_judges_own_drawings(self): self.edit("drawings-*.json", lambda c: c.update(fresh_context=False)); self.assertIn("D6", self.codes())
    def test_hand_nobody_counted(self): self.edit("drawings-*.json", lambda c: c["hands"].pop()); self.assertIn("D6", self.codes())
    def test_open_problem_in_a_drawing(self): self.edit("drawings-*.json", lambda c: c["issues"].append({"at": "s1 0014", "problem": "six fingers", "severity": "block", "fixed_in": ""})); self.assertIn("D6", self.codes())
    def test_critic_has_no_exceptions(self): self.breaks("D6", lambda e: (e.update(exceptions=[{"check": "D6", "reason": "there was no time to ask anybody else"}]), next(self.folder.glob("drawings-*.json")).unlink()))

    # movement
    def test_hand_slips_off_the_handle(self):
        self.edit("anchors.json", lambda p: p["hand"].update({"52": [276, 700]}))
        self.breaks("M2")
    def test_planted_foot_slides(self):
        self.edit("anchors.json", lambda p: p["foot"].update({"55": [309, 1200]}))
        self.breaks("M2")
    def test_object_rolls_backwards(self):
        self.edit("anchors.json", lambda p: [v.__setitem__(2, -v[2]) for v in p["tin"].values()])
        self.breaks("M2")
    def test_no_contacts_declared(self): self.breaks("M3", lambda e: e.update(contacts=[]))
    def test_positions_not_exported(self):
        (self.folder / "anchors.json").unlink()
        self.breaks("M2")

    # rights and review
    def test_asset_without_rights(self): self.breaks("A1", lambda e: e["assets"][0].update(licence="found online"))
    def test_asset_changed_after_clearance(self):
        (self.folder / "a2").write_bytes(b"new drawing")
        self.breaks("A1")
    def test_unlisted_asset(self): self.breaks("A2", lambda e: e["shots"][0]["art"].append("mystery"))
    def test_no_moving_tests(self): self.breaks("M1", lambda e: e["proofs"].update(hardest=""))
    def test_old_review_on_a_new_render(self):
        (self.folder / "film.mp4").write_bytes(b"render two")
        self.breaks("R1")
    def test_copy_pasted_review(self):
        self.edit("review-*.json", lambda r: r["passes"].update(light=r["passes"]["contact"]))
        self.breaks("R2")
    def test_review_without_a_time(self):
        self.edit("review-*.json", lambda r: r["passes"].update(light="everything looks good to me"))
        self.breaks("R2")
    def test_unattributed_mode_does_not_claim_self_review(self):
        self.edit("review-*.json", lambda r: r.update(fresh_context=False))
        self.breaks("R3")
    def test_explicit_self_review_still_requires_evidence_and_permission(self):
        self.edit("review-*.json", lambda r: r.update(reviewer="Maker", review_mode="self", fresh_context=False))
        self.assertEqual(self.codes(), set())
        self.breaks("L2", lambda e: e["release"].update(owner_permission=""))
        self.edit("review-*.json", lambda r: r["passes"].update(voiced=""))
        self.breaks("R2")
        self.edit("review-*.json", lambda r: r.update(issues=[{"severity":"block", "fixed_in":""}]))
        self.breaks("R4")
    def test_names_and_context_are_not_inferred(self):
        for name, mode, fresh in [(" ", "self", False), ("Maker", "self", True), ("Maker", "self", 0), ("Maker", "other", False)]:
            with self.subTest(name=name, mode=mode, fresh=fresh):
                self.assertFalse(b.reviewer_recorded(dict(reviewer=name, review_mode=mode, fresh_context=fresh)))
    def test_open_blocking_issue(self):
        self.edit("review-*.json", lambda r: r["issues"].append({"at": "0:12", "problem": "hand floats", "severity": "block", "fixed_in": ""}))
        self.breaks("R4")
    def test_thirty_frames_in_a_24_film(self):
        self.edit("review-*.json", lambda r: r["measured"].update(fps="30/1"))
        self.breaks("R5")
    def test_quiet_mix(self):
        self.edit("review-*.json", lambda r: r["measured"].update(lufs=-16.0))
        self.breaks("R6")
    def test_undecided_ai_label(self): self.breaks("L1", lambda e: e["release"]["facebook"].update(ai_info=None))
    def test_ai_label_switched_off_for_a_synthetic_voice(self):
        for platform in ("facebook", "instagram"): self.breaks("L4", lambda e: e["release"][platform].update(ai_info=False, why="the film is animated"))
        self.breaks("L4", lambda e: (e["release"]["facebook"].update(ai_info=False, why="we'd rather not"), e.update(exceptions=[{"check": "L4", "reason": "we would rather not show it"}])))
    def test_facebook_gets_the_version_without_the_like_line(self):
        self.breaks("L5", lambda e: e["release"]["facebook"].update(file="film.mp4"))
        (self.folder / "film.mp4").write_bytes(b"render two")               # a new render needs a new Facebook version
        self.breaks("L5")
        write(self.folder, dict(self.ep, exceptions=[{"check": "L5", "reason": "the owner wants the like line on Facebook too"}]))
        self.assertNotIn("L5", self.codes())
    def test_human_narrator_needs_no_meta_label(self):
        said = {"ai_info": False, "why": "a person reads it"}
        write(self.folder, dict(self.ep, voice=dict(self.ep["voice"], synthetic=False), release=dict(self.ep["release"], **{p: dict(self.ep["release"][p], **said) for p in ("facebook", "instagram")})))
        self.assertEqual(self.codes(), set())
    def test_publishing_without_permission(self): self.breaks("L2", lambda e: e["release"].update(owner_permission=""))

    def test_owner_gets_one_source_to_open(self):
        self.breaks("L2", lambda e: e["release"].update(owner_permission=""))
        with contextlib.redirect_stdout(io.StringIO()) as out: b.next_step(self.folder)
        self.assertIn("open one source yourself. c1: S1, page 3", out.getvalue())

    # exceptions
    def test_reasoned_exception_becomes_a_note(self):
        def ask(e):
            e["exceptions"] = [{"check": "S7", "reason": "the film is an interrogation, so questions are the form"}]
            for line in e["lines"][:4]: line["text"] += " ليه؟"
        self.breaks("S7", ask, level="NOTE")
        self.assertNotIn("S7", self.codes())
    def test_a_pile_of_exceptions(self):
        self.breaks("X1", lambda e: e.update(exceptions=[{"check": c, "reason": "we'll come back to this one later"} for c in ("S7", "S10", "T8", "T10")]))
    def test_rights_have_no_exceptions(self):
        self.breaks("A1", lambda e: (e["assets"][0].update(licence="found online"), e.update(exceptions=[{"check": "A1", "reason": "we are in a hurry this week, sorry"}])))


def easel(folder):
    """The same film as paintings: a picture plan, two paintings with their notes for every shot, a stand file that makes each
    one live, a board and a critic's card. It stands in for what a painter, inbox.py and stand.py make."""
    shutil.rmtree(folder / "takes"); shutil.rmtree(folder / "drawn"); [p.unlink() for p in folder.glob("drawings-*.json")]
    (folder / "art" / "plates").mkdir(parents=True); (folder / "proofs").mkdir(exist_ok=True); (folder / "proofs" / "board.jpg").write_bytes(b"board")
    raw, rows, shots = b.load(folder / "episode.json"), [], {}
    for s in raw["shots"]:
        for pose in "ab":
            pic = folder / "art" / "plates" / f"{s['id']}-{pose}.jpg"; pic.write_bytes(pic.stem.encode()); b.save(pic.with_suffix(".json"), {"file": f"art/plates/{pic.name}", "sha256": b.sha(pic), "licence": "ai-generated"})
            rows.append({"name": pic.stem, "shot": s["id"], "ask": f"A postman reads an empty page aloud on the stairs, light from the window on the left, moment {pose}"})
        shots[s["id"]] = {"plates": [{"file": f"art/plates/{s['id']}-a.jpg", "part": "postman", "until": 12}, {"file": f"art/plates/{s['id']}-b.jpg", "part": "postman", "when": 12}, {"lamp": {"at": {"on": [.5, .5]}}}, {"dust": {"count": 30}}]}
    b.save(folder / "pictures.json", {"pictures": rows}); b.save(folder / "stand.json", {"shots": shots}); raw["animatic"] = "proofs/board.jpg"; b.save(folder / "episode.json", raw)
    card(folder)

def card(folder):
    """A fresh critic's card for the paintings as they are now."""
    ep = b.prepared(folder); code = b.paintings_code(ep, folder, b.painted(folder))
    b.save(folder / f"drawings-{code[:12]}.json", {"reviewer": "fresh context 2", "fresh_context": True, "issues": [], "hands": [{"shot": s["id"], "fingers": 5, "reads": "holding a page"} for s in ep["shots"]], "passes": {k: f"looked at {k} in s1, painting 2, nothing wrong" for k in b.DRAWN}})


class Painted(unittest.TestCase):
    """The draw stage of a painted film. Each test takes the passing painted film, breaks one thing, and expects the matching code."""
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.folder = Path(self.tmp.name) / "sample"; self.ep = sample(self.folder); easel(self.folder); self.ep["animatic"] = "proofs/board.jpg"
    tearDown, codes, breaks, edit = Gates.tearDown, Gates.codes, Gates.breaks, Gates.edit
    def stand(self, plates): self.edit("stand.json", lambda s: s["shots"]["s3"].update(plates=plates))
    def painting(self, name="s3-a"): return self.folder / "art" / "plates" / f"{name}.jpg"

    def test_painted_film_passes_every_gate(self): self.assertEqual(self.codes(), set())
    def test_film_with_takes_and_no_painted_shot_is_not_painted(self):
        (self.folder / "takes").mkdir(); self.edit("stand.json", lambda s: s.update(shots={})); self.assertIsNone(b.painted(self.folder))
    def test_nothing_was_planned(self): (self.folder / "pictures.json").unlink(); self.assertIn("D2", self.codes())
    def test_shot_nobody_planned(self): self.edit("pictures.json", lambda p: p.update(pictures=[x for x in p["pictures"] if x["shot"] != "s3"])); self.assertIn("D2", self.codes())
    def test_one_picture_can_serve_two_shots(self):
        self.edit("pictures.json", lambda p: (p["pictures"].__setitem__(slice(None), [x for x in p["pictures"] if x["shot"] != "s4"]), [x.update(shot=["s3", "s4"]) for x in p["pictures"] if x["shot"] == "s3"]))
        self.edit("stand.json", lambda s: s["shots"].update(s4=s["shots"]["s3"])); [p.unlink() for p in self.folder.glob("drawings-*.json")]; card(self.folder); self.assertEqual(self.codes(), set())
    def test_painting_nobody_planned(self): self.edit("pictures.json", lambda p: p["pictures"].remove(next(x for x in p["pictures"] if x["name"] == "s3-b"))); self.assertIn("D2", self.codes())
    def test_request_too_thin_to_paint_from(self): self.edit("pictures.json", lambda p: p["pictures"][0].update(ask="a man on the stairs")); self.assertIn("D2", self.codes())
    def test_two_pictures_with_one_name(self): self.edit("pictures.json", lambda p: p["pictures"][1].update(name=p["pictures"][0]["name"])); self.assertIn("D2", self.codes())
    def test_no_board_of_the_paintings(self):
        self.breaks("D2", lambda e: e["proofs"].update(animatic=""))
        self.breaks("D2", lambda e: e.update(animatic="proofs/gone.jpg"))
    def test_shot_without_a_painting(self): self.edit("stand.json", lambda s: s["shots"].pop("s3")); self.assertIn("D3", self.codes())
    def test_painting_is_missing(self): self.painting().unlink(); self.assertIn("D3", self.codes())
    def test_painting_touched_by_hand(self): self.painting().write_bytes(b"touched up"); self.assertIn("D3", self.codes())
    def test_painting_without_its_note(self): self.painting().with_suffix(".json").unlink(); self.assertIn("D3", self.codes())
    def test_layer_cut_from_a_painting_needs_no_note(self):
        (self.folder / "art" / "layers").mkdir(); (self.folder / "art" / "layers" / "s3-man.png").write_bytes(b"cut out")
        self.edit("stand.json", lambda s: s["shots"]["s3"]["plates"].append({"file": "art/layers/s3-man.png", "bob": {}})); [p.unlink() for p in self.folder.glob("drawings-*.json")]; card(self.folder); self.assertEqual(self.codes(), set())
    def test_motion_profiles(self):
        looks = b.load(ROOT / "library" / "looks.json")
        for key, look in looks.items():
            with self.subTest(key=key):
                self.assertEqual(b.apply_look(look, {}), look["stand"])
                spec = {"all": {"preserve_shapes": True}}
                plan = b.apply_look(look, spec)["all"]
                self.assertFalse(plan["dust"])
                self.assertEqual(plan["hand"], 0)
                self.assertEqual(plan["parallax"], look["motion"]["parallax"])
                spec["all"].update(dust={"count": 5}, parallax=.37)
                self.assertEqual(b.apply_look(look, spec)["all"]["dust"], {"count": 5})
                self.assertEqual(b.apply_look(look, spec)["all"]["parallax"], .37)

    def test_preserve_shapes(self):
        spec = b.load(ROOT / "templates" / "stand.json")
        shot = b.merge(spec["all"], spec["shots"]["reads"])
        self.assertTrue(shot["preserve_shapes"])
        self.assertFalse(b.shape_issues(shot))
        for key in ("stir", "over", "breathe"):
            p = {"file": "art/plates/s3-a.jpg", key: 1}
            self.assertTrue(b.shape_issues(dict(shot, plates=[p])))
            self.assertFalse(b.shape_issues({"plates": [p]}))
        self.edit("stand.json", lambda s: s["shots"]["s3"].update(preserve_shapes=True))
        self.stand([{"file": "art/plates/s3-a.jpg", "stir": [{"size": .01}]}])
        self.assertIn("D4", self.codes())

    def test_still_picture_is_not_a_shot(self): self.stand([{"file": "art/plates/s3-a.jpg"}]); self.assertIn("D4", self.codes())
    def test_fire_and_dust_do_not_make_a_person_live(self): self.stand([{"file": "art/plates/s3-a.jpg"}, {"fire": {"at": {"on": [.5, .5]}}}, {"dust": {}}]); self.assertIn("D4", self.codes())
    def test_one_pose_where_the_board_wants_two(self):
        stirred = lambda **more: [{"file": "art/plates/s3-a.jpg", "stir": [{"at": [.5, .3], "size": .01, **more}]}, {"lamp": {"at": {"on": [.5, .5]}}}, {"dust": {}}]
        self.stand(stirred(every=80)); self.assertEqual(self.codes() & {"D4", "D5"}, {"D5"})
        self.stand(stirred(go=[{"when": 0}, {"when": 12, "turn": 2}])); self.assertNotIn("D5", self.codes())
        self.stand(stirred(every=80)); ep = copy.deepcopy(self.ep); ep["shots"][2]["hold"] = "he listens and doesn't move"; write(self.folder, ep); self.assertNotIn("D5", self.codes())   # a shot that holds on purpose needs no second pose
    def test_layer_that_moves_once_is_a_pose_change(self):
        self.stand([{"file": "art/plates/s3-a.jpg", "go": [{"when": 0}, {"when": 12, "shift": [.02, 0]}]}, {"lamp": {"at": {"on": [.5, .5]}}}, {"dust": {}}]); self.assertNotIn("D5", self.codes())
    def test_new_painting_needs_a_new_critic(self):
        pic = self.painting(); pic.write_bytes(b"painted again"); self.edit("art/plates/s3-a.json", lambda n: n.update(sha256=b.sha(pic))); self.assertEqual(self.codes(), {"D6"})
    def test_picture_drawn_between_two_poses_needs_the_critic_too(self):
        (self.folder / "art" / "layers" / "between").mkdir(parents=True); (self.folder / "art" / "layers" / "between" / "s3-a~s3-b~500.png").write_bytes(b"between"); self.assertEqual(self.codes(), {"D6"})
    def test_leftover_between_picture_of_another_film_changes_nothing(self):
        (self.folder / "art" / "layers" / "between").mkdir(parents=True); (self.folder / "art" / "layers" / "between" / "old-a~old-b~500.png").write_bytes(b"left over"); self.assertEqual(self.codes(), set())
    def test_unmarked_painting_review(self): self.edit("drawings-*.json", lambda c: c.update(fresh_context=False)); self.assertIn("D6", self.codes())
    def test_self_review_keeps_hand_and_blocker_checks(self):
        self.edit("drawings-*.json", lambda c: c.update(reviewer="Maker", review_mode="self", fresh_context=False))
        self.assertEqual(self.codes(), set())
        self.edit("drawings-*.json", lambda c: c.update(issues=[{"severity":"block", "fixed_in":""}]))
        self.assertIn("D6", self.codes())
        self.edit("drawings-*.json", lambda c: (c.update(issues=[]), c["hands"].pop()))
        self.assertIn("D6", self.codes())
    def test_hand_nobody_counted(self): self.edit("drawings-*.json", lambda c: c["hands"].pop()); self.assertIn("D6", self.codes())
    def test_six_fingers(self): self.edit("drawings-*.json", lambda c: c["hands"][0].update(fingers=6)); self.assertIn("D6", self.codes())
    def test_critic_has_no_exceptions(self): self.breaks("D6", lambda e: (e.update(exceptions=[{"check": "D6", "reason": "there was no time to ask anybody else"}]), next(self.folder.glob("drawings-*.json")).unlink()))
    def test_what_moves_is_named(self):
        self.assertEqual(b.moving({"plates": [{"file": "art/plates/gate-a.jpg"}, {"fire": {"at": [.5, .5]}}]}), ["fire", "firelight"])
        self.assertEqual(b.moving({"plates": [{"fire": {"at": [.5, .5], "smoke": 0}}, {"lamp": {"at": [.2, .2]}}]}), ["fire", "firelight", "lamp", "lamplight"])
        self.assertEqual(b.moving({"plates": [{"file": "art/layers/guard-a.png", "part": "guard", "until": 9}, {"file": "art/layers/crew-b.png", "breathe": {}}, {"flying": {"kind": "chips"}}, {"glow": {"at": [0, 0]}}], "dust": {"count": 9}, "glows": [{"flicker": .4}]}), ["chips", "dust", "figure: crew", "figure: guard", "glow"])
        self.assertEqual(b.moving({"plates": [{"file": "art/plates/wall.jpg", "deep": .2, "past": {}}], "mist": [], "move": [{"when": 0, "zoom": 1.1}]}), [])
    def test_film_lies_over_its_look_and_a_shot_over_all(self):
        self.assertEqual(b.merge({"grade": {"ink": 1, "grain": 2}, "hand": 1}, {"grade": {"grain": 3}}), {"grade": {"ink": 1, "grain": 3}, "hand": 1})
        self.edit("stand.json", lambda s: s.update(look="no such look", all={"dust": {"count": 5}, "hand": 2})); shot = b.painted(self.folder)["s3"]
        self.assertEqual((shot["dust"], shot["hand"], len(shot["plates"])), ({"count": 5}, 2, 4))


class Timing(unittest.TestCase):
    def test_onset_rounding(self):                                 # the worked example from V2
        ep = {"fps": 30, "words": [{"id": "w1", "in": 0.35, "out": 0.6}]}
        self.assertEqual((b.at(ep, "w1"), b.at(ep, "w1+4")), (11, 15))
        ep["words"][0]["in"] = 0.45
        self.assertEqual(b.at(ep, "w1+4"), 18)
    def test_cues_follow_the_voice(self):
        ep = {"fps": 24, "cues": {"cut": "w1-2", "label": "cut+6"}, "words": [{"id": "w1", "in": 1.0, "out": 1.2}]}
        before = b.at(ep, "label")
        ep["words"][0]["in"] = 1.5
        self.assertEqual(b.at(ep, "label") - before, 12)
    def test_circular_cue(self):
        with self.assertRaises(ValueError): b.at({"fps": 24, "cues": {"a": "b", "b": "a"}}, "a")
    def test_caption_breaks_protect_meaning(self):
        line, i, out = "الجرنال نشر الرسمة… وطلعت متاخدة من كتاب. وكتب: «كده عيب».".split(), 0, []
        for n in b.split_caption(line): out.append(" ".join(line[i:i + n])); i += n
        self.assertIn("متاخدة من كتاب.", " | ".join(out))
        self.assertFalse(any(b.norm(g.split()[-1]) in b.WEAK for g in out[:-1]))
        self.assertFalse(any(b.END.search(w) for g in out for w in g.split()[:-1]))
    def test_long_words_get_shorter_captions(self):
        line, i, out = "والمستشفى بعتتله الفاتورة بالتليفون المحمول.".split(), 0, []
        for n in b.split_caption(line): out.append(" ".join(line[i:i + n])); i += n
        self.assertTrue(len(out) > 1 and all(len(g) <= REEL["chars"] for g in out), out)
    def test_word_nobody_heard_is_flagged(self):
        words = b.import_words({"lines": [{"id": "l1", "text": "راح البيت بسرعة"}]}, [("راح", 0.1, 0.4), ("بسرعه", 1.0, 1.4)])
        self.assertEqual([bool(w.get("guess")) for w in words], [False, True, False])
        self.assertTrue(0.4 <= words[1]["in"] < words[1]["out"] <= 1.0)
    def test_subtitle_file(self):
        ep = {"fps": 24, "words": [{"id": "w1", "t": "راح", "in": 0.5, "out": 0.9, "g": 1}, {"id": "w2", "t": "البيت", "in": 1.0, "out": 1.5, "g": 1}]}
        self.assertEqual(b.srt(b.captions(ep), 24), "1\n00:00:00,500 --> 00:00:01,792\nراح البيت\n")
    def test_insert_trims_only_the_caption_tail(self):
        shot = {"from": "w1.out", "clear_caption": True}
        ep = {"fps": 24, "words": [{"id": "w1", "t": "البيت", "in": .5, "out": 1.5, "g": 1}], "shots": [shot]}
        self.assertEqual(b.captions(ep)[0]["to"], 36)
        shot["from"] = "w1.out-1"
        self.assertEqual(b.captions(ep)[0]["to"], 43)
        shot["from"] = "w1.out+3"
        self.assertEqual(b.captions(ep)[0]["to"], 39)
        shot.pop("clear_caption")
        self.assertEqual(b.captions(ep)[0]["to"], 43)


class Guides(unittest.TestCase):
    """The guides, the checker and the list of committed files have to agree. Private files nearby are ignored."""
    @classmethod
    def setUpClass(cls): cls.listed = re.findall(r"^!/(.*[^/\n])$", (ROOT / ".gitignore").read_text(encoding="utf-8"), re.M)
    def guides(self): return [ROOT / name for name in self.listed if name.endswith(".md")]
    def test_examples_match_the_checker(self):
        shown = {}
        for path in self.guides():
            for block in re.findall(r"```json\n(.*?)```", path.read_text(encoding="utf-8"), re.S):
                for key, rows in json.loads(block).items():
                    for row in rows if isinstance(rows, list) else [rows]:
                        if isinstance(row, dict): shown.setdefault(key, set()).update(row)
        with tempfile.TemporaryDirectory() as tmp: ep = sample(Path(tmp) / "x")
        for key in ("claims", "lines", "shots", "texts", "sounds", "contacts", "assets", "reveal", "opening"):
            used = set().union(*(ep[key] if isinstance(ep[key], list) else [ep[key]]))
            self.assertEqual(used - shown.get(key, set()), set(), f"{key}: these fields aren't shown in any guide")
    def test_every_file_exists_and_can_be_committed(self):
        for name in self.listed: self.assertTrue((ROOT / name).is_file(), name)
        wanted = {Path(b.__file__).resolve(), Path(__file__).resolve(), *(ROOT / g for guide in (b.GUIDE, film.GUIDE) for text in guide.values() for g in re.findall(r"[a-z]+/[a-z-]+\.md", text))}
        for path in self.guides(): wanted |= {(path.parent / link).resolve() for link in re.findall(r"\]\(([^)#]+)\)", path.read_text(encoding="utf-8"))}
        for path in wanted: self.assertIn(path.relative_to(ROOT).as_posix(), self.listed)
    def test_pick_guide_and_checker_name_the_same_patterns(self):
        text = (ROOT / "stages" / "pick-and-package.md").read_text(encoding="utf-8").split("## Don't make the last film again")[1]
        self.assertEqual(set(re.findall(r"^\| `([a-z-]+)` \|", text, re.M)) - {"shape"}, set(b.PATTERN["shape"]), "the shape table and the checker disagree")
        named = set(re.findall(r"`([a-z-]+)`", text))
        for key in ("opening", "turn", "ending"): self.assertEqual(set(b.PATTERN[key]) - named, set(), f"pattern.{key}: the pick guide doesn't list these")


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "needs FFmpeg")
class Video(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.folder = Path(cls.tmp.name)
        cls.film = cls.folder / "film.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=black:size=1080x1920:rate=24:duration=0.5", "-f", "lavfi", "-i", "testsrc=size=1080x1920:rate=24:duration=2.5",
                        "-f", "lavfi", "-i", "sine=frequency=300:sample_rate=48000:duration=3", "-filter_complex", "[0][1]concat=n=2:v=1[v]", "-map", "[v]", "-map", "2:a",
                        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", str(cls.film)], check=True)
        write(cls.folder, {"id": "x", "fps": 24, "total": "72", "words": [], "reveal": {"from": "30", "full": "34", "clear_until": "72"},
                             "shots": [{"id": "s1", "from": "0", "to": "20"}, {"id": "s2", "from": "20", "to": "72"}]})
    @classmethod
    def tearDownClass(cls): cls.tmp.cleanup()
    def test_measurements(self):
        m = b.measure(self.film)
        self.assertEqual((m["size"], m["fps"], m["codec"], m["pixels"], m["frames"], m["audio_rate"], m["streams"], m["decode_errors"]), ("1080x1920", "24/1", "h264", "yuv420p", 72, 48000, 2, 0))
        self.assertEqual(m["black"], ["0.00 s for 0.50 s"])
        self.assertTrue(-30 < m["lufs"] < -10 and -30 < m["peak"] < 0)
    def test_facebook_version_is_cut_to_the_frame(self):
        place = self.folder / "cut"
        place.mkdir()
        b.save(place / "episode.json", {"id": "x", "release": {"facebook": {"ai_info": True}, "youtube": {"ai_use": True}}})
        (place / "captions.srt").write_text("1\n00:00:00,500 --> 00:00:01,500\nآخر الحكاية\n\n2\n00:00:02,300 --> 00:00:02,900\nاللايك\n", encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()): b.without_ask(place, self.film, place / "facebook.mp4", 53, 24)
        self.assertEqual((place / "captions-facebook.srt").read_text(encoding="utf-8"), "1\n00:00:00,500 --> 00:00:01,500\nآخر الحكاية\n")
        with self.assertRaises(SystemExit): b.without_ask(place, self.film, self.folder / "elsewhere.mp4", 53, 24)
        plan, m = b.load(place / "episode.json")["release"], b.measure(place / "facebook.mp4")
        self.assertEqual((m["frames"], m["size"], m["pixels"], m["color"], m["audio_rate"], m["decode_errors"]), (53, "1080x1920", "yuv420p", "bt709", 48000, 0))
        self.assertEqual((plan["facebook"]["file"], plan["facebook"]["frames"], plan["facebook"]["made_from"]), ("facebook.mp4", 53, b.sha(self.film)))
        self.assertNotIn("file", plan["youtube"])
    def test_damaged_file(self):
        data = bytearray(self.film.read_bytes())
        for i in range(len(data) // 2, len(data) // 2 + 4000): data[i] = 0
        bad = self.folder / "bad.mp4"
        bad.write_bytes(data)
        self.assertGreater(b.measure(bad)["decode_errors"], 0)
    def test_still_sheets(self):
        with contextlib.redirect_stdout(io.StringIO()): b.sheets(self.folder, self.film)
        self.assertEqual({p.stem for p in (self.folder / "sheets").glob("*.jpg")}, {"opening", "reveal", "first-frames", "last-frames", "cuts-1"})


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    unittest.main(verbosity=1)
