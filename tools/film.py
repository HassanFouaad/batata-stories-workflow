"""Long films. One film.json, five to eight chapter folders, one joined video. Run it through batata.py.

A chapter is checked like a small reel, with its own voice, board, picture and review. This file checks what only
the whole film can show: the outline, the length, the turn in the middle, fairness, the mix of shots and the joins.
"""
import math, sys
import batata as b

ROLES = "opening build reversal other-side answer after".split()
COLD = "at_10s at_30s turns left_at answer whose_side felt_false".split()
PASSES = "pace joins sound subtitles fairness claims ending".split()
CARD = [("cold_read", COLD), ("passes", PASSES)]
SIZE = b.FORMATS["chapter"]["size"]
MINUTES = (8, 13)                                                  # YouTube allows ads inside a video from eight minutes
GUIDE = {"pick": "long/plan.md and stages/pick-and-package.md", "story": "long/plan.md and stages/story.md", "voice": "stages/voice-and-captions.md",
         "board": "long/picture.md, direction/directing.md, direction/performance.md and the guide for this chapter's treatment",
         "draw": "direction/drawing.md and direction/motion.md",
         "cut": "long/finish.md and stages/review-and-learning.md", "release": "long/finish.md and stages/release.md"}


def load_film(folder):
    film = b.load(folder / "film.json")
    return dict(film, format="film", claims=b.own_claims(film, folder))

def clock(seconds):
    return f"{int(seconds) // 60}:{int(seconds) % 60:02}"

def spoken(ep):
    return sum(len(l.get("text", "").split()) for l in ep.get("lines", [])) / 2.3


# ------------------------------------------------------------------ what only the whole film can show

def check_reason(film, r):
    pick, pack = film.get("pick", {}), film.get("package", {})
    if b.empty(pick.get("from_reel")): r.fail("F1", "pick.from_reel: which reel earned this, and what did people ask? If the owner chose it, say so")
    if len([q for q in pick.get("reel_left_out", []) if not b.empty(q)]) < 2: r.fail("F1", "pick.reel_left_out: name two questions a reel can't answer. If there aren't two, stay with the reel")
    tests = pack.get("tests", [])
    if len(tests) != 3 or any(b.empty(t.get("title")) or b.empty(t.get("cover_text")) for t in tests): r.fail("F2", "package.tests: three different pairs of title and cover text for YouTube to compare")
    for t in tests:
        text = f"{t.get('title')} {t.get('cover_text')}"
        if len(str(t.get("title"))) > 60 or len(str(t.get("cover_text")).split()) > 5: r.fail("F2", f"«{text}»: 60 characters for the title, five words for the cover")
        for a in b.leaks(film, text): r.fail("P5", f"a test title or cover gives away «{a}»")

def check_outline(film, r):
    rows, roles = film.get("chapters", []), [c.get("role") for c in film.get("chapters", [])]
    if not 5 <= len(rows) <= 8: r.fail("F3", f"{len(rows)} chapters. A long film has five to eight")
    for n, c in enumerate(rows):
        if c.get("id") != f"c{n + 1}": r.fail("F3", f"chapter {n + 1} needs the id c{n + 1}, the same as its folder")
        for key, why in (("title", "what YouTube shows in the list"), ("question", "what it opens"), ("answer", "what it gives us")):
            if b.empty(c.get(key)): r.fail("F3", f"{c.get('id')}.{key} is empty: {why}")
        if n + 1 < len(rows) and b.empty(c.get("opens_next")): r.fail("F3", f"{c.get('id')}.opens_next is empty: why can't we stop here?")
        if c.get("role") not in ROLES: r.fail("F3", f"{c.get('id')}.role must be one of: {', '.join(ROLES)}")
        title = c.get("title") or ""
        if len(title) > 40 or b.LINK.search(title): r.fail("F3", f"{c.get('id')}.title: 40 characters at most, and no link")
        for a in b.leaks(film, title): r.fail("P5", f"the title of {c.get('id')} gives away «{a}»")
    if roles.count("reversal") != 1: r.fail("F4", "exactly one chapter has to overturn something we believed (role: reversal)")
    if "other-side" not in roles: r.fail("F4", "no chapter gives the other side its best case (role: other-side)")
    if roles.count("answer") != 1 or roles.index("answer") < len(roles) - 2: r.fail("F4", "one chapter answers the film's question (role: answer), and it's the last one or the one before")

def check_script(film, eps, r):
    b.check_claims(film["claims"], r)
    refs = {s.get("ref") for c in film["claims"] for s in c.get("sources", []) if isinstance(s, dict)}
    if len(refs) < 4 or not any(c.get("primary") for c in film["claims"]): r.fail("F5", f"{len(refs)} sources. Ten minutes needs four or more, and one of them a primary document")
    if b.empty(film.get("answer_terms")): r.fail("S5", "answer_terms is empty: list the words that give the film's ending away")
    known, hopes, views = {}, set(), 0
    for cid, ep in eps.items():
        for line in ep.get("lines", []):
            adds = b.norm(line.get("adds") or "")
            if adds and known.get(adds, cid) != cid: r.fail("F6", f"{cid}.{line['id']} adds what {known[adds]} already told us. Cut one of them")
            known.setdefault(adds, cid)
            if not b.empty(line.get("hope")): hopes.add(b.norm(line["hope"]))
            views += line.get("kind") == "insight"
    b.check_ask([line for ep in eps.values() for line in ep.get("lines", [])], r)
    if len(hopes) < 6: r.fail("S10", f"the viewer's hope or fear changes {len(hopes)} times in the whole film. It needs six")
    if not 3 <= views <= 8: r.fail("S9", f"{views} lines of the storyteller's own view. A long film needs three to eight")
    lengths = [spoken(ep) for ep in eps.values()]
    total, n = sum(lengths) or 1, [c.get("role") for c in film["chapters"]].index("reversal")
    middle = (sum(lengths[:n]) + lengths[n] / 2) / total
    if not .35 <= middle <= .7: r.fail("F4", f"the reversal comes {middle:.0%} of the way in. Put it between 35 and 70")
    if not MINUTES[0] * 57 <= total <= MINUTES[1] * 60: r.fail("F7", f"the script reads at about {clock(total)}. Aim for {MINUTES[0]} to {MINUTES[1]} minutes with its pauses")
    first = next(iter(eps.values()))
    before = []
    for line in first.get("lines", []):
        before += line.get("text", "").split()
        if line.get("id") == film.get("promise_line"): break
    else: before = None
    if before is None: r.fail("F8", "promise_line has to be a line in c1: the one that says what the film will answer")
    elif len(before) / 2.3 > 30: r.fail("F8", f"the promise is finished at about {len(before) / 2.3:.0f} s. It has to be made by 30")

def check_promise(film, eps, r):
    words = [w for w in next(iter(eps.values()))["words"] if w["line"] == film.get("promise_line")]
    if not words or words[-1]["out"] > 30: r.fail("F8", f"the promise ends at {words[-1]['out'] if words else 0:.1f} s. It has to be made by 30")

def check_picture(film, eps, r):
    time, used, sets = dict.fromkeys(b.SHOT_KINDS, 0), {}, set(film.get("sets", []))
    for ep in eps.values():
        sets |= set(ep.get("sets", []))
        for s in b.timeline(ep)["shots"]:
            if s.get("kind") in time: time[s["kind"]] += s["to"] - s["from"]
            for art in set(s.get("art", [])): used[art] = used.get(art, 0) + 1
    seconds, total = sum(b.at(ep, ep["total"]) for ep in eps.values()) / film["fps"], sum(time.values()) or 1
    if not MINUTES[0] * 60 <= seconds <= MINUTES[1] * 60: r.fail("F7", f"the film runs {clock(seconds)}. Keep it between {MINUTES[0]} and {MINUTES[1]} minutes")
    if time["acted"] / total < .12: r.fail("F9", f"{time['acted'] / total:.0%} of the film is acted. Under 12 it turns into a slideshow")
    for kind, frames in time.items():
        if frames / total > .45: r.fail("F9", f"{frames / total:.0%} of the film is «{kind}». No kind of shot goes over 45")
    for art, n in used.items():
        if n > 8 and art not in sets: r.fail("T5", f"{art} is used in {n} shots across the film. Eight is the limit")

def check_same_people(eps, r):
    """One story has one cast, so nobody changes his nose between chapters."""
    used = {ep.get("cast") if isinstance(ep.get("cast"), str) else "its own list" for ep in eps.values()}
    if len(used) > 1: r.fail("D7", f"the chapters use different casts: {', '.join(sorted(used))}. Put everybody in one cast.json")

def check_film(film, eps, folder, r):
    levels = {}
    for cid, ep in eps.items():
        video = folder / cid / (ep.get("candidate") or "")
        card = folder / cid / f"review-{b.sha(video)[:12]}.json" if video.is_file() else None
        if card and card.exists(): levels[cid] = b.load(card).get("measured", {}).get("lufs")
    known = [v for v in levels.values() if v is not None]
    if known and max(known) - min(known) > 1.5: r.fail("R6", f"the chapters differ by {max(known) - min(known):.1f} LU: {levels}. Keep them within 1.5")
    b.check_review(film, r, folder, SIZE, sum(b.at(ep, ep["total"]) for ep in eps.values()), CARD)

def ask_starts(film, eps):
    *before, last = eps.values()
    start = b.ask_starts(last)
    return None if start is None else sum(b.at(ep, ep["total"]) for ep in before) + start

def check_breaks(film, r):
    ids = [c["id"] for c in film["chapters"]]
    for cid in film.get("ad_breaks", []):
        if cid not in ids[1:-1]: r.fail("F10", f"an ad break after «{cid}» can't work. Use the end of a middle chapter")


# ------------------------------------------------------------------ gates

def gates(folder, to="release"):
    """{stage: [(part, rows)]} in the order the work is done."""
    film, out = load_film(folder), {}
    excused, last = b.excuses(film), b.STAGES.index(to)
    def run(stage, check, once=False): return b.guarded(stage, check, excused, film if once else {})
    out["pick"] = [("film", run("pick", lambda r: (b.check_pick(film, r, folder), check_reason(film, r)), once=True))]
    if last < 1: return film, {}, out
    outline = run("story", lambda r: check_outline(film, r))
    out["story"] = [("outline", outline)]
    if any(row[1] in ("F3", "X0") and row[0] == "FAIL" for row in outline): return film, {}, out
    done = {c["id"]: b.run_checks(folder / c["id"], b.STAGES[min(last, b.STAGES.index("cut"))]) for c in film["chapters"]}
    eps = {cid: ep for cid, (ep, _) in done.items()}
    whole = {"story": lambda r: check_script(film, eps, r), "voice": lambda r: check_promise(film, eps, r), "board": lambda r: check_picture(film, eps, r), "draw": lambda r: check_same_people(eps, r),
             "cut": lambda r: check_film(film, eps, folder, r)}
    for stage in b.STAGES[1:last + 1]:
        if stage == "release": out[stage] = [("film", run(stage, lambda r: (b.check_release(film, r, folder, ask_starts(film, eps)), check_breaks(film, r))))]; break
        rows = out.setdefault(stage, [])
        if stage == "cut": rows.append(("moving tests", run(stage, lambda r: b.check_proofs(film, r))))
        rows += [(cid, results[stage]) for cid, (_, results) in done.items()]
        ready = not any(row[0] == "FAIL" for _, part in rows for row in part)
        if ready: rows.append(("whole film", run(stage, whole[stage])))
        else: rows.append(("whole film", b.Report([["FAIL", "F0", "waits for the parts above"]])))
    return film, eps, out

def failing(rows):
    return [row for row in rows if row[0] == "FAIL"]

def show(out):
    for stage, parts in out.items():
        for part, rows in parts:
            print(f"{stage:8} {part:13} {'ok' if not failing(rows) else str(len(failing(rows))) + ' to fix'}")
            for level, code, text in rows: print(f"  {level} {code:4} {text}")
    return int(any(failing(rows) for parts in out.values() for _, rows in parts))

def next_step(folder):
    film, eps, out = gates(folder)
    spots = [(stage, part, rows) for stage, parts in out.items() for part, rows in parts if failing(rows)]
    length = "length still open"
    if eps and not any(stage in ("pick", "story", "voice", "board") for stage, _, _ in spots): length = clock(sum(b.at(ep, ep["total"]) for ep in eps.values()) / film["fps"])
    print(f"{film['id']} | long film | {film['fps']} fps | {length}")
    if eps: print("Chapters: " + ", ".join(f"{cid} {next((stage for stage, part, _ in spots if part == cid), 'done')}" for cid in eps))
    for shot, n in film.get("tries", {}).items():
        if n >= 3: print(f"{shot} has failed {n} times. Restage it simpler instead of trying again")
    if not spots: print("Every gate passes. Publish as permitted, then run: log"); return 0
    stage, part, rows = spots[0]
    record = f"{part}/chapter.json" if part in eps else "film.json"
    print(f"Stage: {stage}, {part}, {len(failing(rows))} to fix. Open only {record}, {GUIDE[stage]}")
    b.show_fails(failing(rows))
    if any(row[1] == "L2" for row in rows): b.spot_check(film, folder)
    print(f"Then run: check --to {stage}")
    return 1


# ------------------------------------------------------------------ files

def frames(folder):
    film, eps, start, captions, rows = load_film(folder), {}, 0, [], []
    for c in film["chapters"]:
        ep = eps[c["id"]] = b.prepared(folder / c["id"])
        tl = b.timeline(ep)
        b.save(folder / c["id"] / "timeline.json", tl)
        rows.append({"id": c["id"], "title": c["title"], "from": start, "to": start + tl["total"]})
        captions += [dict(x, **{"from": x["from"] + start, "to": x["to"] + start}) for x in tl["captions"]]
        start += tl["total"]
    b.save(folder / "timeline.json", {"fps": film["fps"], "size": SIZE, "total": start, "chapters": rows})
    listing = "\n".join(f"{clock(row['from'] / film['fps'] + .5)} {row['title']}" for row in rows) + "\n"
    for name, text in (("captions.srt", b.srt(captions, film["fps"])), ("chapters.txt", listing)):
        with open(folder / name, "w", encoding="utf-8", newline="\n") as f: f.write(text)
    print(f"Wrote a timeline.json for each chapter, then timeline.json, captions.srt and chapters.txt for the film. It runs {clock(start / film['fps'])}")

def join(folder, out):
    """Copy the pictures and lay the sound end to end, each chapter cut to its exact number of frames."""
    film = load_film(folder)
    eps = {c["id"]: b.prepared(folder / c["id"]) for c in film["chapters"]}
    videos = [(folder / cid / (ep.get("candidate") or "")).resolve() for cid, ep in eps.items()]
    missing = [cid for cid, v in zip(eps, videos) if not v.is_file()]
    if missing: sys.exit(f"no finished video yet for {', '.join(missing)}")
    seconds = [b.at(ep, ep["total"]) / film["fps"] for ep in eps.values()]
    listing = folder / "join.txt"
    names = [v.as_posix().replace("'", "'\\''") for v in videos]      # FFmpeg's own way of quoting an apostrophe
    listing.write_text("".join(f"file '{v}'\nduration {s:.6f}\n" for v, s in zip(names, seconds)), encoding="utf-8")
    sound = "".join(f"[{n}:a]aresample=48000,apad,atrim=0:{s:.6f},asetpts=N/SR/TB[a{n}];" for n, s in enumerate(seconds, 1))
    graph = sound + "".join(f"[a{n}]" for n in range(1, len(videos) + 1)) + f"concat=n={len(videos)}:v=0:a=1[a]"
    run = b.ffmpeg("-v", "error", "-y", "-f", "concat", "-safe", 0, "-i", listing, *[x for v in videos for x in ("-i", v)], "-filter_complex", graph,
                   "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", out)
    listing.unlink()
    if run.returncode: sys.exit(run.stderr.strip())
    print(f"Joined {len(videos)} chapters into {out}, {clock(sum(seconds))}")

def sheets(folder, video):
    film, start, cuts = load_film(folder), 0, []
    for c in film["chapters"]:
        ep = b.prepared(folder / c["id"])
        if start: cuts += [start - 1, start]
        start += b.at(ep, ep["total"])
    fps = film["fps"]
    b.make_sheets(folder, video, {"first-30-seconds": range(0, 30 * fps, 2 * fps), "every-10-seconds": range(0, start, 10 * fps), "joins": cuts, "last-frames": range(start - 6, start)}, start)

def run(a, folder, extra):
    if a.command == "new":
        if (folder / "film.json").exists() or (folder / "episode.json").exists(): sys.exit("there's already a film in that folder")
        film, ids = b.template("film.json"), [f"c{n}" for n in range(1, a.chapters + 1)]
        film.update(id=extra, chapters=[dict(film["chapters"][0], id=cid) for cid in ids])
        for cid in ids:
            (folder / cid).mkdir(parents=True, exist_ok=True)
            b.save(folder / cid / "chapter.json", dict(b.template("chapter.json"), lines=b.template("episode.json")["lines"] if cid == ids[-1] else []))
        b.save(folder / "film.json", film)
        print(f"Started {folder / 'film.json'} with {len(ids)} chapters. Now run: next {folder}")
    elif a.command == "check": return show(gates(folder, a.to)[2])
    elif a.command == "next": return next_step(folder)
    elif a.command == "words": sys.exit("word times belong to one chapter. Run: words FOLDER/c1 ALIGN.json")
    elif a.command == "frames": frames(folder)
    elif a.command == "join": join(folder, extra)
    elif a.command == "facebook":
        film = load_film(folder)
        start = ask_starts(film, {c["id"]: b.prepared(folder / c["id"]) for c in film["chapters"]})
        if start is None: sys.exit("this film has no like line, so the reviewed file is the one to upload")
        b.without_ask(folder, folder / film["candidate"], b.Path(extra), start, film["fps"])
    elif a.command == "sheets": sheets(folder, extra)
    elif a.command == "review": b.open_card(folder, extra, CARD)
    elif a.command == "log": b.log(load_film(folder), folder)
    return 0
