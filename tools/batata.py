#!/usr/bin/env python3
"""Checks Batata Stories reels and long films. Python 3.9 or later, standard library only.

  new    FOLDER ID [--long]  start a reel, or a long film with its chapters
  next   FOLDER              where it stands, what to fix, which guide to open
  check  FOLDER [--to S]     run the gates up to a stage: pick story voice board draw cut release
  words  FOLDER ALIGN.json   import word times and build the captions (for a long film, one chapter folder at a time)
  frames FOLDER              write timeline.json for the renderer and captions.srt for upload
  sheets FOLDER VIDEO        still sheets for a reviewer (needs FFmpeg)
  join   FOLDER OUT.mp4      put a long film's chapters together, frame for frame (needs FFmpeg)
  facebook FOLDER OUT.mp4    the reviewed film without its like line, for Facebook and Instagram (needs FFmpeg)
  review FOLDER VIDEO        measure a video and open a blank review for its exact bytes (needs FFmpeg)
  log    FOLDER              add a released film to the series ledger
  hash   FILE...             SHA-256 of files

You edit episode.json, or film.json and each chapter.json. The tool writes everything else.
ledger.json sits at the top of the private folder that holds every story. Exit code 0 means nothing failed.
A field that's empty or starts with "?" counts as not filled in.
"""
import argparse, datetime, difflib, hashlib, itertools, json, math, re, shutil, subprocess, sys
from pathlib import Path

STAGES = ["pick", "story", "voice", "board", "draw", "cut", "release"]
GUIDE = {"pick": "stages/pick-and-package.md", "story": "stages/story.md", "voice": "stages/voice-and-captions.md",
         "board": "direction/directing.md, direction/performance.md, direction/identity.md and the guide for this treatment",
         "draw": "direction/painting.md and direction/motion.md",
         "cut": "stages/review-and-learning.md", "release": "stages/release.md"}
PATTERN = {"shape": "mistake strange-request knew-all-along came-back long-promise wrong-name small-thing two-versions perfect-plan closing-in deadline".split(),
           "opening": "act object line place sound".split(),
           "turn": "face object place document time".split(),
           "ending": "consequence irony object gesture silence name".split()}
SCORE = "retell feeling picture proof safe".split()
RISKS = "minor living_private_person open_case public_figure medical".split()
FORMATS = {   # times in seconds, boxes in pixels: left, top, right, bottom
    "reel":    {"size": (1080, 1920), "safe": (192, 288, 888, 1248), "words": 5, "chars": 34, "start": 0.5, "gap": 1.2, "pose": 1.2, "shot": 4,
                "opening": {"action": 1, "odd": 3, "change": 5, "question": 10}, "insight": (1, 2), "bridge": 2, "asks": 3, "hopes": 3},
    "chapter": {"size": (1920, 1080), "safe": (96, 54, 1824, 1026), "words": 12, "chars": 76, "start": 2, "gap": 2.5, "pose": 3, "shot": 8,
                "opening": {"question": 15}, "insight": (0, 2), "bridge": 3, "asks": 2, "hopes": 2}}
SHOT_KINDS = "acted alive paper place".split()
KINDS = "fact insight bridge ask".split()
LICENCES = "own cc0 public-domain ofl ai-generated licensed".split()
PASSES = "muted voiced contact light captions reveal_and_loop claims".split()
COLD = "at_1s at_3s at_5s who_wants_what answer felt_false".split()
DRAWN = "people hands faces clothes poses light period".split()
LOCKED = {"X0", "X1", "P4", "P7", "S1", "S12", "V3", "A1", "D6", "R1", "R2", "R3", "R4", "L2", "L4"}   # these can't be excused

END = re.compile(r"[.؟!…][»\"]?$")
SOFT = re.compile(r"[،:؛][»\"]?$")
MARKS = re.compile(r"[\u064B-\u0652\u0670\u0640]")
LINK = re.compile(r"https?://|www\.|\b[\w-]+\.(?:com|net|org|io|me|ly|be|co|tv|app)\b", re.I)
YEAR = re.compile(r"(?:في )?(?:سنه|عام) (?:\d|الف|واحد|اتنين|تلات|اربع|خمس|ست|سبع|تمان|تسع|عشر)|(?:في )?\d{4}")
SAID_BY = re.compile(r"\b[وف]?(?:[بل]?ال|لل|[بل])?(?:حسب|تقرير|تقارير|روايه|روايات|روايتين|محضر|اوراق|جرايد|جرنال|جرانيل|شاهد|شهود|"
                     r"كلامه|كلامها|قال|قالت|قالوا|حكي|حكت|حكوا|كتب|كتبت|كتبوا|اعترف|اعترفت|شهد|شهدت|ادعي|ادعت|"
                     r"[بيت]*(?:قول|قولوا|قال))\b")
WRITTEN = re.compile(r"\b(?:تمت?|قامت? ب\w+|حيث|ماذا|لماذا|سوف|ليس|الذي|التي|الذين|ل[من] (?!ال)[يتنا]\w+|لا [يتن]\w{2,}|كانت? هناك|هذا|هذه|ذلك|تلك|وقد|المدعو|عثر|تمكن|بينما|منذ|فقط|ايضا|كذلك|علي الفور)\b")
THOUGHT = re.compile(r"\b[وف]?(?:حست?|خافت?|[بيت]*فكرت?|ندمت?|قلقت?|زعلت?|اتمنت|اتمني|استغربت?|اتصدمت?)\b")
BAIT = set("لايك لايكات اشترك اشتركوا فولو متابعه تابعونا تابعوني تابعنا شير شيروا شاركوا شاركونا كومنت الجرس منشن".split())
GREETING = ("النهارده هنحكي", "النهارده هحكي", "اهلا", "ازيكم", "مرحبا", "يا تري", "هنحكيلكم", "هحكيلكم", "تعالوا")


def norm(text):
    """Arabic without vowel marks, letter variants or punctuation, so spellings compare fairly."""
    text = MARKS.sub("", str(text))
    text = re.sub("[أإآٱ]", "ا", text).replace("ى", "ي").replace("ة", "ه")
    return " ".join(re.sub(r"[^\w\s]", " ", text).split())

WEAK = {norm(w) for w in "من في على إن ما عشان لحد اللي مع عن ولا يا كل بعد قبل".split()}


class Report(list):
    def fail(self, code, text): self.append(["FAIL", code, text])
    def warn(self, code, text): self.append(["WARN", code, text])


# ------------------------------------------------------------------ files

def load(path):
    try: return json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except FileNotFoundError: sys.exit(f"{path} doesn't exist")
    except json.JSONDecodeError as err: sys.exit(f"{path} isn't valid JSON: {err}")

def save(path, data):
    """JSON with one table row per line, so long tables stay cheap to read and easy to compare."""
    def row(x): return json.dumps(x, ensure_ascii=False)
    def block(x, pad):
        if isinstance(x, list) and x and isinstance(x[0], dict):
            return "[\n" + ",\n".join(pad + " " + row(i) for i in x) + f"\n{pad}]"
        if isinstance(x, dict) and x and len(pad) < 2:
            return "{\n" + ",\n".join(f"{pad} {row(str(k))}: {block(v, pad + ' ')}" for k, v in x.items()) + f"\n{pad}}}"
        return row(x)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(block(data, "") + "\n")

def record(folder):
    return folder / ("chapter.json" if (folder / "chapter.json").exists() else "episode.json")

def own_claims(ep, folder):
    """A list, or the path of a list that a reel and its long film share."""
    return load(folder / ep["claims"]) if isinstance(ep.get("claims"), str) else ep.get("claims", [])

def read(folder):
    ep, words = load(record(folder)), folder / "words.json"
    if record(folder).name == "chapter.json":                      # a chapter borrows the film's claims, drawings and rules
        film = load(folder.parent / "film.json")
        rows = film["chapters"]
        n, last = [c["id"] for c in rows].index(folder.name), next((i for i, c in enumerate(rows) if c.get("role") == "answer"), len(rows))
        shared = [dict(a, file="../" + (a.get("file") or "")) for a in film.get("assets", [])]
        if isinstance(film.get("cast"), str): ep["cast"] = "../" + film["cast"]
        ep.update(id=f"{film['id']}/{folder.name}", format="chapter", first=n == 0, fps=film["fps"], claims=own_claims(film, folder.parent), exceptions=film.get("exceptions", []),
                  assets=shared + ep.get("assets", []), sets=film.get("sets", []) + ep.get("sets", []), not_yet=film.get("answer_terms", []) if n < last else [],
                  answer_terms=ep.get("answer_terms", []) + (film.get("answer_terms", []) if n == last else []))
    else: ep["claims"] = own_claims(ep, folder)
    ep["words"] = load(words) if words.exists() else []
    return ep

def rules(ep):
    f = FORMATS[ep.get("format") or "reel"]
    return dict(f, opening={"action": 2, "odd": 8, **f["opening"]}) if ep.get("first") else f

def find_ledger(folder):
    for up in list(folder.resolve().parents)[:3]:
        if (up / "ledger.json").exists(): return up / "ledger.json"
    return folder.resolve().parent / "ledger.json"

def sha(path):
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()

def empty(value):
    return value is None or value == [] or (isinstance(value, str) and (not value.strip() or value.strip()[0] == "?"))


# ------------------------------------------------------------------ time

def first_frame(seconds, fps):
    """First frame at or after a time."""
    return math.ceil(seconds * fps - 1e-6)

def at(ep, expr, seen=()):
    """Turn '120', '2.5s', 'w12', 'w12.out' or a cue name, each with an optional +4 or -2, into a frame."""
    m = re.fullmatch(r"\s*([\w.]+?)\s*(?:([+-])\s*(\d+))?\s*", str(expr))
    if not m: raise ValueError(f"can't read the time «{expr}»")
    name, shift, fps = m[1], int((m[2] or "+") + (m[3] or "0")), ep["fps"]
    if re.fullmatch(r"\d+", name): return int(name) + shift
    if re.fullmatch(r"\d+(\.\d+)?s", name): return first_frame(float(name[:-1]), fps) + shift
    if name in ep.get("cues", {}):
        if name in seen: raise ValueError(f"cue «{name}» points back to itself")
        return at(ep, ep["cues"][name], seen + (name,)) + shift
    word, _, edge = name.partition(".")
    for w in ep.get("words", []):
        if w["id"] == word and edge in ("", "in", "out"): return first_frame(w[edge or "in"], fps) + shift
    raise ValueError(f"no cue or word called «{name}»")

def split_caption(words, f=FORMATS["reel"]):
    """Best breaks for one spoken line: whole sentences, no weak endings, nothing too wide."""
    n, short = len(words), f["words"] < 8                          # short captions sit in the picture, long ones in a subtitle file
    best = [(0, [])] + [(10 ** 9, [])] * n
    for j in range(1, n + 1):
        for size in range(1, min(f["words"], j) + 1):
            group = words[j - size:j]
            cost = best[j - size][0] + ({1: 4, 2: 1, 5: 2} if short else {1: 9, 2: 6, 3: 3}).get(size, 0 if short else 1)
            cost += 60 * sum(bool(END.search(w)) for w in group[:-1])
            cost += (8 if short else 1) * sum(bool(SOFT.search(w)) for w in group[:-1])
            cost += (6 if short else 0) * any("«" in w for w in group[1:])
            cost += 20 * (j < n and norm(group[-1]) in WEAK)
            cost += 60 * (size > 1 and len(" ".join(group)) > f["chars"])
            if cost < best[j][0]: best[j] = (cost, best[j - size][1] + [size])
    return best[n][1]

def heard_words(path):
    """Word times from most aligners: any nested list of word or text with start and end in seconds."""
    found = []
    def walk(x):
        if isinstance(x, list):
            for item in x: walk(item)
        elif isinstance(x, dict):
            text, a, b = x.get("word", x.get("text")), x.get("start"), x.get("end")
            if isinstance(text, str) and len(text.split()) == 1 and a is not None and b is not None:
                found.append((text.strip(), float(a), float(b)))
            else:
                for item in x.values(): walk(item)
    walk(load(path))
    return found

def import_words(ep, heard):
    """Lay heard times over the script. A word nobody heard gets an even share of the gap and a 'guess' flag."""
    script = [(line["id"], w) for line in ep["lines"] for w in line["text"].split()]
    times = [None] * len(script)
    a, b = [norm(w) for _, w in script], [norm(t) for t, _, _ in heard]
    for i, j, n in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for k in range(n): times[i + k] = heard[j + k][1:]
    guessed, i = [t is None for t in times], 0
    while i < len(times):
        if times[i] is None:
            j = i
            while j < len(times) and times[j] is None: j += 1
            left = times[i - 1][1] if i else 0.0
            right = times[j][0] if j < len(times) else max([h[2] for h in heard] + [left + 0.3 * (j - i)])
            step = max(right - left, 0.05 * (j - i)) / (j - i)
            for k in range(i, j): times[k] = (left + step * (k - i), left + step * (k - i + 1))
            i = j
        i += 1
    words, group, start = [], 0, 0
    for line in ep["lines"]:
        for size in split_caption(line["text"].split(), rules(ep)):
            group += 1
            for k in range(start, start + size):
                word = {"id": f"w{k + 1}", "line": script[k][0], "t": script[k][1], "in": round(times[k][0], 3), "out": round(times[k][1], 3), "g": group}
                if guessed[k]: word["guess"] = True
                words.append(word)
            start += size
    return words

def groups(words):
    out = {}
    for w in words: out.setdefault(w["g"], []).append(w)
    return [out[g] for g in sorted(out)]

def captions(ep):
    """Every caption carries all its words from the start. The renderer hides each one until 'at'."""
    out, all_groups, fps = [], groups(ep.get("words", [])), ep["fps"]
    cuts = sorted(at(ep, s["from"]) for s in ep.get("shots", []) if s.get("clear_caption") is True)
    for n, g in enumerate(all_groups):
        spoken_end = first_frame(g[-1]["out"], fps)
        stop = spoken_end + round(0.3 * fps)
        # A silent insert can trim the reading tail, never the word itself.
        stop = next((cut for cut in cuts if spoken_end <= cut < stop), stop)
        if n + 1 < len(all_groups): stop = min(stop, first_frame(all_groups[n + 1][0]["in"], fps))
        out.append({"from": first_frame(g[0]["in"], fps), "to": stop,
                    "words": [{"t": w["t"], "at": first_frame(w["in"], fps), "key": bool(w.get("key"))} for w in g]})
    return out

def timeline(ep):
    def frames(row, *keys): return dict(row, **{k: at(ep, row[k]) for k in keys})
    return {"fps": ep["fps"], "total": at(ep, ep["total"]), "size": rules(ep)["size"], "burn_captions": ep.get("format") != "chapter", "caption_box": ep.get("caption_box"),
            "cues": {k: at(ep, k) for k in ep.get("cues", {})}, "captions": captions(ep),
            "shots": [frames(s, "from", "to") for s in ep["shots"]],
            "texts": [frames(t, "from", "to") for t in ep.get("texts", [])],
            "sounds": [frames(s, "at") for s in ep.get("sounds", [])],
            "contacts": [frames(c, "from", "to") for c in ep.get("contacts", [])],
            "reveal": frames(ep["reveal"], "from", "full", "clear_until")}

def srt(rows, fps):
    def stamp(frame):
        ms = round(frame * 1000 / fps)
        return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"
    def lay(words):
        text = " ".join(words)
        if len(text) <= 38: return text
        cut = min(range(1, len(words)), key=lambda i: abs(len(" ".join(words[:i])) - len(text) / 2))
        return " ".join(words[:cut]) + "\n" + " ".join(words[cut:])
    return "\n".join(f"{n}\n{stamp(c['from'])} --> {stamp(c['to'])}\n{lay([w['t'] for w in c['words']])}\n" for n, c in enumerate(rows, 1))


# ------------------------------------------------------------------ the gates

def leaks(ep, text, key="answer_terms"):
    text = norm(text)
    return [a for a in ep.get(key, []) if re.search(r"(?<!\w)(?:[وفبل]|[وفب]?ال|لل)?" + re.escape(norm(a)) + r"(?!\w)", text)]

def check_pick(ep, r, folder):
    pick, pack = ep.get("pick", {}), ep.get("package", {})
    for key, why in (("retell", "the story in one breath"), ("want", "what the person wants"), ("obstacle", "what stands in the way"),
                     ("cost", "what it costs them"), ("feeling", "what the viewer is left with"), ("send_to", "who a viewer would send it to, and why")):
        if empty(pick.get(key)): r.fail("P1", f"pick.{key} is empty: {why}")
    if not empty(pick.get("retell")) and len(pick["retell"].split()) > 25: r.fail("P1", "the retell line is longer than one breath (25 words)")
    if len([x for x in pick.get("instead_of", []) if not empty(x)]) < 2: r.fail("P10", "pick.instead_of: name two stories this one beat, and why they lost")
    score = [pick.get("score", {}).get(k) for k in SCORE]
    if any(v not in (0, 1, 2) for v in score): r.fail("P2", "score " + ", ".join(SCORE) + " from 0 to 2")
    elif 0 in score[3:]: r.fail("P2", "proof and safe can't score zero")
    elif sum(score) < 7: r.fail("P2", f"score {sum(score)}/10. It needs 7")
    for key in ("title", "cover_text", "first_frame", "description"):
        if empty(pack.get(key)): r.fail("P3", f"package.{key} is empty")
    if not empty(pack.get("title")) and len(pack["title"]) > 60: r.fail("P3", "the title is over 60 characters")
    if not empty(pack.get("cover_text")) and len(pack["cover_text"].split()) > 5: r.fail("P3", "the cover has more than five words")
    if empty(pack.get("comment")) or "؟" not in pack["comment"]: r.fail("P12", "package.comment: the first comment, with one real question people would disagree about")
    for text in [str(pack.get(k) or "") for k in ("title", "cover_text", "description", "comment")] + [str(t) for t in pack.get("tags", [])]:
        if LINK.search(text): r.fail("P4", f"public copy contains a link: «{text[:40]}»")
        for a in leaks(ep, text): r.fail("P5", f"public copy gives away «{a}»")
        for word in BAIT & set(norm(text).split()): r.fail("P8", f"public copy begs for engagement («{word}»)")
    pattern, ledger = ep.get("pattern", {}), find_ledger(folder)
    for key, allowed in PATTERN.items():
        if pattern.get(key) not in allowed: r.fail("P6", f"pattern.{key} must be one of: {', '.join(allowed)}")
    kind = ep.get("format") or "reel"
    past = [e for e in (load(ledger) if ledger.exists() else []) if e.get("id") != ep.get("id") and (e.get("format") or "reel") == kind][-3:]
    for e in past[-2:]:
        same = [k for k in PATTERN if pattern.get(k) and e.get(k) == pattern[k]]
        if len(same) > 2: r.fail("P6", f"too close to «{e['id']}»: same {', '.join(same)}")
    for key in PATTERN:
        if len(past) > 1 and pattern.get(key) and all(e.get(key) == pattern[key] for e in past[-2:]): r.fail("P6", f"third film in a row with {key} «{pattern[key]}»")
    if len(past) > 2 and kind == "reel" and all(e.get("treatment") == ep.get("treatment") for e in past): r.warn("P6", f"fourth {ep.get('treatment')} film in a row")
    if pick.get("crime") not in (True, False): r.fail("P11", "pick.crime must be true or false")
    if empty(ep.get("treatment")) or empty(ep.get("treatment_why")): r.fail("P9", "treatment_why: name the shot this treatment makes possible")
    risks = pick.get("risk", {})
    for key in RISKS:
        if risks.get(key) not in (True, False): r.fail("P7", f"pick.risk.{key} must be true or false")
        elif risks[key] and empty(risks.get("owner_decision")): r.fail("P7", f"{key} is true, so the owner has to decide")

def script_digest(ep):
    text = "\n\n".join(line["text"] for line in ep["lines"])
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def creator_script(ep):
    """An explicit decision for this reel and this exact reading only."""
    choice = ep.get("creator_script")
    return (ep.get("format") == "reel" and isinstance(choice, dict)
            and choice.get("skip_research") is True and not empty(ep.get("id"))
            and choice.get("episode") == ep["id"] and isinstance(choice.get("reason"), str)
            and not empty(choice["reason"]) and choice.get("sha256") == script_digest(ep))

def check_claims(claims, r, optional=False):
    if optional:
        r.warn("S1", "Creator supplied this script. Research and exact quotations are optional for this version.")
        r.warn("S12", "Independent source confirmation is optional. This decision does not verify the claims.")
    for c in claims:
        cid = c.get("id")
        if c.get("status") not in ("documented", "attributed", "disputed"): r.fail("S1", f"{cid}: status must be documented, attributed or disputed")
        if optional: continue
        real = [s for s in c.get("sources", []) if isinstance(s, dict) and not any(empty(s.get(k)) for k in ("ref", "where", "says"))]
        if len(real) < len(c.get("sources", [])): r.fail("S1", f"{cid}: every source needs ref, where and says (its exact words)")
        if not real: r.fail("S1", f"{cid} has no source")
        elif len(real) < 2 and (c.get("status") == "disputed" or (c.get("status") == "documented" and not c.get("primary"))):
            r.fail("S1", f"{cid}: {c['status']} needs two independent sources" + (", or one marked primary" if c["status"] == "documented" else ""))
        if empty(c.get("checked_by")): r.fail("S12", f"{cid}: open the sources and record who checked them. Use skills/source-check.md")

def check_ask(lines, r):
    """The like line comes once, and nothing comes after it."""
    asks = [l for l in lines if l.get("kind") == "ask"]
    if len(asks) != 1 or lines[-1] is not asks[0]: r.fail("S16", "the very last line asks for the like, once (kind: ask)")
    elif "لايك" not in norm(asks[0].get("text", "")) or len(asks[0]["text"].split()) > 10: r.fail("S16", "the like line has ten words at most, and one of them is «لايك»")

def check_story(ep, r, folder):
    claims, lines, f = {c.get("id"): c for c in ep.get("claims", [])}, ep.get("lines", []), rules(ep)
    if all(l.get("kind") == "ask" for l in lines): r.fail("S2", "the story has no spoken lines yet"); return
    if ep.get("format") != "chapter":
        check_claims(claims.values(), r, optional=creator_script(ep))
        check_ask(lines, r)
    known, revealed = {}, False
    for i, line in enumerate(lines):
        lid, text, kind = line.get("id"), line.get("text", ""), line.get("kind", "fact")
        if kind not in KINDS: r.fail("S2", f"{lid}: kind must be fact, insight, bridge or ask")
        if LINK.search(text): r.fail("P4", f"{lid} says a link aloud")
        if kind == "ask": continue
        if kind == "fact" and not line.get("claims"): r.fail("S2", f"{lid} states something with no claim behind it")
        nearby = norm((lines[i - 1].get("text", "") if i else "") + " " + text)
        for cid in line.get("claims", []):
            if cid not in claims: r.fail("S2", f"{lid} cites {cid}, which doesn't exist")
            elif claims[cid].get("status") in ("attributed", "disputed") and not SAID_BY.search(nearby):
                r.fail("S3", f"{lid} tells {cid} as fact, but it's {claims[cid]['status']}. Say who said it")
        adds = norm(line.get("adds") or "")
        if empty(line.get("adds")): r.fail("S6", f"{lid}: write what the viewer knows after it")
        elif adds in known: r.fail("S6", f"{lid} adds the same thing as {known[adds]}")
        known.setdefault(adds, lid)
        revealed = revealed or lid == ep.get("reveal_line")
        if not revealed:
            for a in leaks(ep, text): r.fail("S5", f"{lid} says «{a}» before the reveal line")
        for a in leaks(ep, text, "not_yet"): r.fail("S5", f"{lid} gives away the film's answer («{a}») chapters too early")
        for word in BAIT & set(norm(text).split()): r.fail("S8", f"{lid} begs for engagement («{word}»)")
        if re.search(r"\d", text): r.fail("S15", f"{lid}: write the number the way he'd say it")
        own_words = norm(re.sub("«.*?»", "", text))
        for word in WRITTEN.findall(own_words): r.warn("S13", f"{lid}: «{word}» sounds written, not spoken")
        if kind == "fact" and THOUGHT.search(own_words) and not SAID_BY.search(nearby): r.warn("S14", f"{lid} says what somebody felt («{THOUGHT.search(own_words)[0]}»). Who told us?")
    if empty(ep.get("answer_terms")): r.fail("S5", "answer_terms is empty: list the words that give the ending away")
    if not revealed: r.fail("S5", "reveal_line doesn't match any line")
    first = norm(lines[0].get("text", ""))
    if first.startswith(GREETING): r.fail("S4", "the first line greets instead of starting the story")
    if YEAR.match(first) and (ep.get("first") or ep.get("format") != "chapter"): r.fail("S4", "the first line opens on a year")
    if sum("؟" in l.get("text", "") for l in lines) > f["asks"]: r.fail("S7", f"more than {f['asks']} spoken questions. Keep the one that matters")
    low, high = f["insight"]
    if not low <= sum(l.get("kind") == "insight" for l in lines) <= high: r.fail("S9", f"the storyteller's own view (kind: insight) needs {low} to {high} lines here")
    if sum(l.get("kind") == "bridge" for l in lines) > f["bridge"]: r.fail("S2", f"more than {f['bridge']} bridge lines. A bridge can't carry a fact")
    if len({norm(l["hope"]) for l in lines if not empty(l.get("hope"))}) < f["hopes"]: r.fail("S10", f"the viewer's hope or fear changes fewer than {f['hopes']} times")
    seconds, target = sum(len(l.get("text", "").split()) for l in lines) / 2.3, ep.get("target_seconds") or 60
    if seconds > target * 1.2: r.warn("S11", f"reads at about {seconds:.0f} s against a target of {target}")

def check_voice(ep, r, folder):
    words, voice, lines, f = ep.get("words", []), ep.get("voice", {}), ep.get("lines", []), rules(ep)
    if not words: r.fail("V1", "no word times yet. Run: words"); return
    if list(dict.fromkeys(w["line"] for w in words)) != [l["id"] for l in lines]: r.fail("V1", "the recording has lines the script doesn't have now, or has them in another order")
    ends = set()
    for line in lines:
        mine = [w for w in words if w["line"] == line["id"]]
        if norm(" ".join(w["t"] for w in mine)) != norm(line["text"]): r.fail("V1", f"{line['id']}: the timed words don't match the script")
        if mine: ends.add(mine[-1]["id"])
    reasons, asks = {p.get("after") for p in ep.get("pauses", []) if not empty(p.get("why"))}, {l["id"] for l in lines if l.get("kind") == "ask"}
    for a, b in zip(words, words[1:]):
        gap = round(b["in"] - a["out"], 6)
        if gap < -0.02: r.fail("V1", f"{b['id']} starts before {a['id']} ends")
        if gap < 0.5 and b["line"] in asks and a["line"] not in asks: r.fail("V5", f"only {gap:.2f} s before the like line. Let the story end: half a second at least")
        if gap > f["gap"] and a["id"] not in reasons: r.fail("V5", f"{gap:.2f} s of silence after {a['id']} has no reason. Declare it in pauses or close it")
        elif ep.get("format", "reel") == "reel" and a["id"] not in reasons and gap > 1:
            r.warn("V5", f"{gap:.3f} s between {a['id']} and {b['id']}. Check the voice, trim unused quiet or explain the pause in pauses")
    if any(w["out"] <= w["in"] for w in words): r.fail("V1", "a word ends before it starts")
    for g in groups(words):
        text = " ".join(w["t"] for w in g)
        if len(g) > f["words"] or (len(text) > f["chars"] and len(g) > 1): r.fail("V2", f"«{text}» is too long. {f['words']} words and {f['chars']} characters fit on two lines")
        if len({w["line"] for w in g}) > 1 or any(END.search(w["t"]) for w in g[:-1]): r.fail("V2", f"«{text}» runs across the end of a sentence")
        if norm(g[-1]["t"]) in WEAK and g[-1]["id"] not in ends: r.fail("V2", f"«{text}» ends on a weak word")
    path = folder / str(voice.get("file") or "")
    if not path.is_file(): r.fail("V3", "voice.file is missing")
    elif voice.get("sha256") != sha(path): r.fail("V3", "the voice file changed after these words were timed")
    if words[0]["in"] > f["start"]: r.fail("V4", f"the first word starts at {words[0]['in']:.2f} s. Start by {f['start']}")
    guesses = [w["id"] for w in words if w.get("guess")]
    if guesses: r.fail("V6", f"{len(guesses)} words were never heard by the aligner ({', '.join(guesses[:6])}). Listen, fix the times, remove 'guess'")

def check_board(ep, r, folder):
    fps, shots, words, f, long = ep["fps"], ep.get("shots", []), ep.get("words", []), rules(ep), ep.get("format") == "chapter"
    if fps not in (24, 30): r.fail("T1", "fps must be 24 or 30")
    if not shots: r.fail("T1", "there are no shots"); return
    tl, cursor, light = timeline(ep), 0, {}
    SAFE, box, start = f["safe"], ep.get("caption_box") or [0, 0, 9999, 9999], tl["reveal"]["from"]
    def inside(b): return isinstance(b, (list, tuple)) and len(b) == 4 and all(type(v) in (float, int) and math.isfinite(v) for v in b) and min(b[2:]) > 0 and SAFE[0] <= b[0] and SAFE[1] <= b[1] and b[0] + b[2] <= SAFE[2] and b[1] + b[3] <= SAFE[3]
    def overlap(a, b): return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]
    if not inside(box): r.fail("T4", f"caption_box must sit inside x {SAFE[0]}-{SAFE[2]}, y {SAFE[1]}-{SAFE[3]}")
    for n, s in enumerate(tl["shots"]):
        sid, seconds, hold = s["id"], (s["to"] - s["from"]) / fps, not empty(s.get("hold"))
        if s["from"] != cursor: r.fail("T1", f"{sid} starts at frame {s['from']}, but the last shot ended at {cursor}")
        if seconds <= 0: r.fail("T1", f"{sid} has no length")
        cursor = s["to"]
        if empty(s.get("change")): r.fail("T2", f"{sid}: nothing changes. Say what does, or cut the shot")
        if empty(s.get("light")): r.fail("T2", f"{sid}: name the light source and its side")
        before = light.setdefault(s.get("place") or sid, s.get("light"))
        if before != s.get("light"):
            if empty(s.get("light_change")): r.fail("T13", f"{sid}: the light in «{s['place']}» was «{before}» and is now «{s.get('light')}»")
            else: light[s["place"]] = s.get("light")
        if s.get("who") and empty(s.get("verb")): r.fail("T10", f"{sid}: give {s['who']} a verb to play")
        if long and s.get("kind") not in SHOT_KINDS: r.fail("T14", f"{sid}: kind must be one of: {', '.join(SHOT_KINDS)}")
        run = [x.get("kind") for x in tl["shots"][max(n - 3, 0):n + 1]]
        if long and n > 1 and s.get("kind") and set(run[-3:]) == {s["kind"]} and len(set(run)) + (n == 2) > 1: r.fail("T15", f"{sid} is the third «{s['kind']}» shot in a row")
        if s.get("who") and seconds > f["pose"] and not hold and (empty(s.get("pose_from")) or norm(s["pose_from"]) == norm(s.get("pose_to") or "")):
            r.fail("T10", f"{sid}: {s['who']} keeps one pose for {seconds:.1f} s. Change it, or declare a hold with a reason")
        if seconds > f["shot"] and not hold: r.warn("T11", f"{sid} runs {seconds:.1f} s without a declared hold")
        focus = s.get("focus")
        shot_box = s.get("caption_box", box)
        if "caption_box" in s and (not inside(shot_box) or shot_box[2:] != box[2:]):
            r.fail("T4", f"{sid}: keep the caption box inside the safe area and preserve its size")
            shot_box = box
        if focus and overlap(focus, shot_box): r.fail("T4", f"{sid}: the thing to look at sits under the captions")
        elif focus and not inside(focus): r.warn("T4", f"{sid}: the thing to look at may sit under the phone's own buttons")
        elif not focus and (n == 0 or s["from"] <= start < s["to"]): r.fail("T4", f"{sid}: mark where the eye should land (focus)")
        last = tl["shots"][n - 1] if n else {}
        if focus and last.get("focus") and seconds < 1.2:
            jump = math.dist(*[(b[0] + b[2] / 2, b[1] + b[3] / 2) for b in (last["focus"], focus)])
            if jump > 500: r.warn("T8", f"{sid} lasts {seconds:.1f} s and the eye has to jump {jump:.0f} px to find it")
        if last.get("size") and last["size"] == s.get("size") and last.get("angle") == s.get("angle"): r.warn("T8", f"{last['id']} and {sid} have the same size and angle")
    if cursor != tl["total"]: r.fail("T1", f"the shots end at frame {cursor}, the film at {tl['total']}")
    if len(shots) > 5 and len({s.get("size") for s in shots} - {None, ""}) < 4: r.warn("T8", "fewer than four shot sizes in the film")
    for key, limit in f["opening"].items():
        expr = ep.get("opening", {}).get(key)
        if empty(expr): r.fail("T3", f"opening.{key} is empty")
        elif at(ep, expr) > limit * fps: r.fail("T3", f"opening.{key} lands at {at(ep, expr) / fps:.2f} s. It has to land by {limit}")
    known = {c["id"] for c in ep.get("claims", [])}
    for t in tl["texts"]:
        if not t.get("box") or not inside(t["box"]): r.fail("T4", f"{t['id']} needs a box inside the safe area")
        if t.get("claim") not in known and empty(t.get("device")): r.fail("T6", f"on-screen text «{t['text']}» has no claim behind it")
        if t["from"] < start and leaks(ep, t["text"]): r.fail("P5", f"{t['id']} shows the answer before the reveal")
        if LINK.search(t["text"]): r.fail("P4", f"{t['id']} shows a link")
        for word in BAIT & set(norm(t["text"]).split()): r.fail("P8", f"{t['id']} begs for engagement («{word}»). The voice asks once, at the end. The picture never does")
    for a in leaks(ep, " ".join(w["t"] for w in words if first_frame(w["in"], fps) < start)): r.fail("P5", f"the voice says «{a}» before the reveal frame")
    for c in tl["captions"]:
        text = " ".join(w["t"] for w in c["words"])
        if c["from"] < start and leaks(ep, text): r.fail("P5", f"the subtitle «{text}» gives the answer away early. Start a new caption at the reveal")
    used = {}
    for s in shots:
        for art in set(s.get("art", [])): used[art] = used.get(art, 0) + 1
    for art, n in used.items():
        if n > 4 and art not in ep.get("sets", []): r.fail("T5", f"{art} is used in {n} shots. Four is the limit")
    asks = [n for n, w in enumerate(words) if w["line"] in {l["id"] for l in ep.get("lines", []) if l.get("kind") == "ask"}]
    if words:
        need = math.ceil(fps * max(1.0, 0.5 + 0.35 * ep["reveal"].get("words_on_screen", 0)))
        clear = min(tl["reveal"]["clear_until"], tl["shots"][-1]["from"] if asks else tl["total"])     # Facebook's version ends where the like line's shot begins
        have = clear - max(tl["reveal"]["full"], at(ep, "reveal_last"))
        if have < need: r.fail("T7", f"the answer stays clear for {max(have, 0) / fps:.2f} s after it is said and shown. It needs {need / fps:.2f}")
        tail = tl["total"] - first_frame(words[-1]["out"], fps)
        if tail < fps // 2: r.fail("T12", f"the film ends {tail / fps:.2f} s after the last syllable. Leave at least half a second")
    if asks and not first_frame(words[asks[0] - 1]["out"], fps) + fps // 2 <= tl["shots"][-1]["from"] <= first_frame(words[asks[0]]["in"], fps):
        r.fail("T16", "the like line needs its own last shot, starting at least half a second after the story's last word. Facebook's version ends there")
    for s in ep.get("sounds", []):
        if s.get("job") not in ("contact", "space", "turn"): r.fail("T9", f"sound {s.get('asset')}: its job must be contact, space or turn")

def alike(a, b):
    """How much two people share, from 0 to 1. Counts what a viewer would tell them apart by."""
    def traits(c): return {**{k: v for k, v in c.get("body", {}).items() if isinstance(v, (int, float))}, **c.get("sliders", {}), "hair": c.get("hair"), "beard": c.get("beard")}
    x, y = traits(a), traits(b); keys = set(x) | set(y)
    same = sum(abs(x.get(k, 0) - y.get(k, 0)) < .15 if isinstance(x.get(k, 0), (int, float)) and isinstance(y.get(k, 0), (int, float)) else x.get(k) == y.get(k) for k in keys)
    return same / max(1, len(keys))

def drawn(ep, folder):
    """Every shot with somebody in it, and the finished take for it if there is one."""
    for s in timeline(ep)["shots"]:
        if s.get("who") or (folder / "takes" / f"{s['id']}.json").exists():
            path = folder / "drawn" / s["id"] / "take.json"
            yield s, path, load(path) if path.exists() else None

def cast_code(people, ids):
    """A fingerprint of how these people look, so a new nose means new drawings."""
    return hashlib.sha256(json.dumps([{k: v for k, v in p.items() if k not in ("who", "only_his", "refs")} for p in sorted(people, key=lambda p: p["id"]) if p["id"] in ids], sort_keys=True).encode()).hexdigest()

def takes_code(ep, folder):
    return hashlib.sha256("".join(sha(path) for _, path, take in drawn(ep, folder) if take).encode()).hexdigest()

MOVES = "go bob sway breathe stir".split()

def merge(a, b):
    """b laid over a, key by key."""
    if not (isinstance(a, dict) and isinstance(b, dict)): return b
    return {k: merge(a[k], b[k]) if k in a and k in b else b.get(k, a.get(k)) for k in {**a, **b}}

def apply_look(look, spec):
    """New projects start with a steady camera and opt in to motivated particles."""
    base = look.get("stand", {})
    motion = look.get("motion")
    if motion and spec.get("all", {}).get("preserve_shapes"):
        base = merge(base, {"all": {"dust": False, "hand": 0, "parallax": motion["parallax"]}})
    return merge(base, spec)

def painted(folder):
    """What the camera stand does with each shot of a painted film: stand.json laid over the look it names, and every shot laid
    over «all». None for a film that was drawn pose by pose instead: it has takes and no painted shot."""
    path = folder / "stand.json"; spec = load(path) if path.is_file() else {}
    if (folder / "takes").is_dir() and not any(s.get("plates") for s in spec.get("shots", {}).values()): return None
    looks = Path(__file__).resolve().parents[1] / "library" / "looks.json"
    if spec.get("look") and looks.is_file(): spec = apply_look(load(looks).get(spec["look"], {}), spec)
    return {n: merge(spec.get("all", {}), s) for n, s in spec.get("shots", {}).items()}

def shape_issues(q):
    """The new stand template opts in. Keep historical records reproducible."""
    if not q.get("preserve_shapes"):
        return []
    return [f"{p['file']} uses {k}" for p in q.get("plates", []) if "file" in p
            for k in ("stir", "breathe", "over") if p.get(k)]

def moving(q):
    """What moves in a painted shot besides the camera, by name. A painted figure that moves by itself or changes its pose is
    written «figure: …». Those count most: fire and dust alone don't make a person live. A fire is one thing and the light it
    throws on the picture another, however many flames, embers and wisps of smoke it has. stand.py alive prints this list."""
    out = set()
    for p in q.get("plates", []):
        if "file" in p and any(k in p for k in (*MOVES, "when", "until", "f")): out.add("figure: " + (p.get("part") or re.sub(r"-[a-z0-9]$", "", Path(p["file"]).stem)))
        if "fire" in p: out |= {"fire", "firelight"}
        if "lamp" in p: out |= {"lamp", "lamplight"}
        out |= {p[k].get("kind", k) if k == "flying" else k for k in ("mist", "beam", "dust", "flying", "flame", "lit") if k in p}
        if isinstance(p.get("glow"), dict) and p["glow"].get("flicker"): out.add("glow")
    return sorted(out | {k for k in ("mist", "beams", "flying", "flames", "dust") if q.get(k)} | ({"glow"} if any(g.get("flicker") for g in q.get("glows", [])) else set()))

def paintings(ep, folder, shots):
    """Every picture the camera stand shows, in a fixed order: the paintings and layers of every shot, and the pictures drawn between two of their poses."""
    used = {p["file"] for s in ep["shots"] for p in shots.get(s["id"], {}).get("plates", []) if "file" in p}; stems = {Path(f).stem for f in used}
    return sorted(used | {f.relative_to(folder).as_posix() for f in (folder / "art" / "layers" / "between").glob("*.png") if set(f.stem.split("~")[:2]) <= stems})

def paintings_code(ep, folder, shots):
    """A fingerprint of those pictures, so a new painting needs new eyes."""
    return hashlib.sha256("".join(f + (sha(folder / f) if (folder / f).is_file() else "") for f in paintings(ep, folder, shots)).encode()).hexdigest()

def check_painted(ep, r, folder, shots):
    """A painted film: every picture planned before it was painted, every shot with its paintings as they arrived, and something alive in each."""
    plan, fps, f = folder / "pictures.json", ep["fps"], rules(ep); rows = load(plan).get("pictures", []) if plan.is_file() else []
    names = [x.get("name") for x in rows]; planned = {n for x in rows for n in ([x["shot"]] if isinstance(x.get("shot"), str) else x.get("shot") or [])}
    if not rows: r.fail("D2", "there's no picture plan yet. Write pictures.json first: every picture the film needs, before any is painted")
    for x in rows:
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", x.get("name") or "") or names.count(x.get("name")) > 1: r.fail("D2", f"picture «{x.get('name')}»: a name is small letters, digits and hyphens, and no two pictures share one")
        if len(x.get("ask") or "") < 60: r.fail("D2", f"picture {x.get('name')}: write what the painter is asked for, in full")
    if len(ep.get("proofs", {}).get("animatic") or "") < 20: r.fail("D2", "proofs.animatic: describe what the paintings communicate in sequence without narration")
    if empty(ep.get("animatic")) or not (folder / ep["animatic"]).is_file(): r.fail("D2", "there's no board of the paintings yet. Run: stand.py board")
    for s in timeline(ep)["shots"]:
        sid, q = s["id"], shots.get(s["id"], {}); layers = [p for p in q.get("plates", []) if "file" in p]
        if rows and sid not in planned: r.fail("D2", f"{sid}: no picture is planned for this shot")
        if not layers: r.fail("D3", f"{sid} has no painting yet. Paint it, bring it in with inbox.py take, and give the shot its plates in stand.json"); continue
        for name in dict.fromkeys(p["file"] for p in layers):
            pic = folder / name; note = pic.with_suffix(".json")
            if not pic.is_file(): r.fail("D3", f"{sid}: {name} is missing")
            elif name.startswith("art/plates/") and (not note.is_file() or load(note).get("sha256") != sha(pic)): r.fail("D3", f"{sid}: {name} has no note of where it came from, or was changed after it arrived. Bring a painting in with inbox.py take, and never touch it by hand")
            elif name.startswith("art/plates/") and rows and pic.stem not in names: r.fail("D2", f"{sid}: {name} was painted without being planned. Add it to pictures.json")
        lives, parts = moving(q), [p["part"] for p in layers if p.get("part")]
        if q.get("preserve_shapes"):
            for problem in shape_issues(q):
                r.fail("D4", f"{sid}: {problem}. Draw a pose, move a separate rigid part or cut.")
            poses = any(len({p["file"] for p in layers if p.get("part") == part}) > 1 for part in parts)
            travel = any(len(p.get("go") or []) > 1 for p in layers)
            if s.get("who") and empty(s.get("hold")) and not (poses or travel):
                r.fail("D5", f"{sid}: show a pose change or an independent movement, or explain the held pose.")
            if not (poses or travel or lives or len(q.get("move") or []) > 1 or not empty(s.get("hold"))):
                r.fail("D4", f"{sid}: give the still composition a purpose or plan a reveal.")
            continue
        if len(lives) < 3: r.fail("D4", f"{sid}: {len(lives)} things move besides the camera ({', '.join(lives) or 'nothing'}). Three is the least: a still picture isn't a shot")
        if s.get("who") and not any(x.startswith("figure: ") for x in lives): r.fail("D4", f"{sid}: {s['who']} is in it and no part of them moves. Give the figure a second pose, or stir a part of the painting")
        acted = len(set(parts)) < len(parts) or any("go" in p or any("go" in x for x in p.get("stir", [])) for p in layers)
        if s.get("who") and empty(s.get("hold")) and (s["to"] - s["from"]) / fps > f["pose"] and not acted:
            r.fail("D5", f"{sid}: the board takes {s['who']} from «{s.get('pose_from')}» to «{s.get('pose_to')}», and the stand shows one pose. Paint the second pose, or move a part of the painting once (stir with go)")
    return paintings_code(ep, folder, shots), [s["id"] for s in ep["shots"] if s.get("who")]

def check_draw(ep, r, folder):
    """People who look like themselves, bodies that hold together, and somebody else's eyes on every hand."""
    if empty(ep.get("cast")): r.fail("D0", "cast is empty. Describe the people first, or say in exceptions why nobody appears"); return
    people = (load(folder / ep["cast"]) if isinstance(ep["cast"], str) else {"people": ep["cast"]})["people"]
    for c in people:
        for key, why in (("who", "who this is in the story"), ("only_his", "the one thing nobody else in the film has")):
            if empty(c.get(key)): r.fail("D1", f"cast {c.get('id')}.{key} is empty: {why}")
        if not any(not empty(x.get("ref")) for x in c.get("refs", [])): r.fail("D1", f"cast {c.get('id')} has no reference. Look at something real before you draw")
    for a, b in itertools.combinations(people, 2):
        if alike(a, b) > .7: r.fail("D1", f"{a['id']} and {b['id']} would look like brothers. Change age, weight, nose, jaw or hair")
    shots = painted(folder)
    if shots is not None: code, hands = check_painted(ep, r, folder, shots); return check_card(r, folder, code, hands, "stand.py card")
    if len(ep.get("proofs", {}).get("animatic") or "") < 20: r.fail("D2", "proofs.animatic: describe what the grey version communicates before any finished drawing")
    if empty(ep.get("animatic")) or not (folder / ep["animatic"]).is_file(): r.fail("D2", "there's no animatic yet. Run: studio.py rough")
    for s, path, take in drawn(ep, folder):
        sid, recipe = s["id"], folder / "takes" / f"{s['id']}.json"
        if take is None: r.fail("D3", f"{sid} has no finished drawings. Run: studio.py take"); continue
        if not recipe.is_file() or take["recipe"] != sha(recipe): r.fail("D3", f"{sid}: the recipe changed after it was drawn. Draw it again")
        elif take.get("cast") != cast_code(people, {p["who"] for p in load(recipe).get("people", [])}): r.fail("D3", f"{sid}: somebody in it changed in the cast after it was drawn. Draw it again")
        if [take["first"], take["length"], take["fps"]] != [s["from"], s["to"] - s["from"], ep["fps"]]: r.fail("D3", f"{sid}: the shot moved or changed length after it was drawn. Draw it again")
        if any(not (path.parent / d["file"]).is_file() or sha(path.parent / d["file"]) != d["sha256"] for d in take["drawings"]): r.fail("D3", f"{sid}: a drawing is missing or was changed by hand. Run: studio.py seal")
        for text in take.get("problems", []): r.fail("D4", f"{sid}: {text}")
        if recipe.is_file() and empty(s.get("hold")) and (s["to"] - s["from"]) / ep["fps"] > 1.2:
            for p in load(recipe).get("people", []):
                if "walk" not in p and len(p.get("keys", [])) < 3: r.fail("D5", f"{sid}: {p['who']} has {len(p.get('keys', []))} poses. A move needs three at least: before, the change, after")
    check_card(r, folder, takes_code(ep, folder), [s["id"] for s, _, take in drawn(ep, folder) if take], "studio.py card")

def reviewer_recorded(rev):
    """Self-review is explicit. Preserve attribution on completed legacy cards."""
    name = rev.get("reviewer")
    if not isinstance(name, str) or empty(name.strip()): return False
    if "review_mode" not in rev: return rev.get("fresh_context") is True
    return rev["review_mode"] == "self" and rev.get("fresh_context") is False

def check_card(r, folder, code, hands, opened_by):
    """The critic's card for these exact drawings: every pass written, every hand counted, nothing left open."""
    card = folder / f"drawings-{code[:12]}.json"
    if not card.exists(): r.fail("D6", f"nobody has looked at these exact drawings. Run: {opened_by}, then use skills/drawing-critic.md"); return
    rev, seen = load(card), {}
    if not reviewer_recorded(rev): r.fail("D6", 'name the reviewer; for self-review use review_mode="self" and fresh_context=false')
    for key in DRAWN:
        note = rev.get("passes", {}).get(key) or ""
        if len(note) < 20 or not re.search(r"\d", note): r.fail("D6", f"drawing review {key}: too thin, or it names no shot and drawing")
        elif norm(note) in seen: r.fail("D6", f"drawing review {key} repeats {seen[norm(note)]} word for word")
        seen.setdefault(norm(note), key)
    counted = {str(h.get("shot")) for h in rev.get("hands", []) if h.get("fingers") in range(6) and not empty(h.get("reads"))}
    for sid in hands:
        if sid not in counted: r.fail("D6", f"{sid}: nobody counted the fingers and said what the hands are doing")
    for issue in rev.get("issues", []):
        if issue.get("severity") == "block" and empty(issue.get("fixed_in")): r.fail("D6", f"open problem at {issue.get('at')}: {issue.get('problem')}")

def check_contacts(ep, r, folder):
    """Compare positions the renderer exported: held things stay together, planted things stay put, round things roll."""
    contacts, path = [dict(c, **{k: at(ep, c[k]) for k in ("from", "to")}) for c in ep.get("contacts", [])], folder / "anchors.json"
    if not contacts: r.fail("M3", "no contacts declared. If no hand, foot or rolling object touches anything, say so in exceptions"); return
    if not path.exists(): r.fail("M2", "anchors.json is missing. Export the positions the renderer draws with"); return
    points = load(path)
    for c in contacts:
        a, b, frames = points.get(c["a"], {}), points.get(c.get("b"), {}), range(c["from"], c["to"])
        missing = [f for f in frames if str(f) not in a or (c.get("b") and str(f) not in b)]
        if missing or not frames: r.fail("M2", f"{c['id']}: no position exported for frame {missing[0] if missing else c['from']}"); continue
        one, two, limit = a[str(frames[0])], a[str(frames[-1])], c.get("px", 3)
        if c.get("roll"):
            want, turned = (two[0] - one[0]) / (math.pi * c["roll"]) * 360, two[2] - one[2]
            if want * turned < 0: r.fail("M2", f"{c['id']}: {c['a']} rolls backwards")
            elif abs(turned - want) > 0.15 * abs(want): r.fail("M2", f"{c['id']}: {c['a']} turns {turned:.0f}° over a distance that needs {want:.0f}°")
            continue
        for f in frames:
            drift = math.dist(a[str(f)][:2], (b[str(f)] if c.get("b") else one)[:2])
            if drift > limit: r.fail("M2", f"{c['id']}: {c['a']} is {drift:.0f} px off {c.get('b') or 'its mark'} at frame {f}"); break

def check_cut(ep, r, folder):
    assets, f, long = {a["id"]: a for a in ep.get("assets", [])}, rules(ep), ep.get("format") == "chapter"
    for a in assets.values():
        path = folder / (a.get("file") or "")
        if not path.is_file(): r.fail("A1", f"{a['id']}: file is missing")
        elif a.get("sha256") != sha(path): r.fail("A1", f"{a['id']}: the file changed since its rights were recorded")
        if a.get("licence") not in LICENCES or empty(a.get("evidence")) or a.get("commercial") is not True:
            r.fail("A1", f"{a['id']}: needs a listed licence, evidence, and commercial use allowed")
    needed = {x for s in ep.get("shots", []) for x in s.get("art", [])} | {s["asset"] for s in ep.get("sounds", [])}
    for x in sorted(needed - set(assets)): r.fail("A2", f"{x} is used but isn't in assets")
    if not long: check_proofs(ep, r)
    check_contacts(ep, r, folder)
    check_review(ep, r, folder, f["size"], at(ep, ep["total"]), [("passes", PASSES)] if long else [("cold_read", COLD), ("passes", PASSES)])

def check_proofs(ep, r):
    for key in ("opening", "hardest", "ending"):
        if empty(ep.get("proofs", {}).get(key)): r.fail("M1", f"proofs.{key}: record your observations from the moving test")

def check_review(ep, r, folder, size, frames, parts):
    video = folder / (ep.get("candidate") or "")
    if not video.is_file(): r.fail("R1", "there is no candidate video yet"); return
    code = sha(video)
    card = folder / f"review-{code[:12]}.json"
    if not card.exists(): r.fail("R1", "nobody has reviewed these exact bytes. Run: review"); return
    rev, seen = load(card), {}
    if rev.get("sha256") != code: r.fail("R1", "the review belongs to another file")
    if not reviewer_recorded(rev): r.fail("R3", 'name the reviewer; for self-review use review_mode="self" and fresh_context=false')
    for part, keys in parts:
        for key in keys:
            note = rev.get(part, {}).get(key) or ""
            if empty(note) or len(note) < 20: r.fail("R2", f"review {key}: empty or too thin")
            elif part == "passes" and not re.search(r"\d", note): r.fail("R2", f"review {key}: name a time or a frame")
            elif norm(note) in seen: r.fail("R2", f"review {key} repeats {seen[norm(note)]} word for word")
            seen.setdefault(norm(note), key)
    for issue in rev.get("issues", []):
        if issue.get("severity") == "block" and empty(issue.get("fixed_in")): r.fail("R4", f"open problem at {issue.get('at')}: {issue.get('problem')}")
    have = rev.get("measured", {})
    want = {"size": f"{size[0]}x{size[1]}", "fps": f"{ep['fps']}/1", "codec": "h264", "pixels": "yuv420p", "frames": frames, "audio_rate": 48000, "streams": 2, "decode_errors": 0}
    for key in want:
        if have.get(key) != want[key]: r.fail("R5", f"{key} is {have.get(key)}, expected {want[key]}")
    if have.get("color") != "bt709": r.warn("R5", f"colour is tagged {have.get('color')}, expected bt709")
    if have.get("lufs") is None or not -15 <= have["lufs"] <= -13: r.fail("R6", f"loudness is {have.get('lufs')} LUFS. Aim for -14, one either way")
    if have.get("peak") is None or have["peak"] > -1: r.fail("R6", f"the loudest peak is {have.get('peak')} dBTP. Keep it under -1")
    for key in ("black", "still", "silent"):
        if have.get(key): r.warn("R7", f"{key} at {', '.join(have[key])}. Look, and say in the review whether it's meant")

def ask_starts(ep):
    """The frame where the like line's own shot begins. None if there's no like line."""
    return timeline(ep)["shots"][-1]["from"] if any(l.get("kind") == "ask" for l in ep.get("lines", [])) else None

def check_release(ep, r, folder, ask=None):
    release = ep.get("release", {})
    planned = [(p, k) for p, k in (("youtube", "ai_use"), ("facebook", "ai_info"), ("instagram", "ai_info"), ("tiktok", "ai_label")) if release.get(p)]
    if not planned: r.fail("L1", "no platform is planned")
    for platform, key in planned:
        if release[platform].get(key) not in (True, False) or empty(release[platform].get("why")): r.fail("L1", f"{platform}.{key}: decide true or false, and say why")
        elif platform != "youtube" and not release[platform][key] and ep.get("voice", {}).get("synthetic", True):
            r.fail("L4", f"{platform}.{key} has to be true. The narrator is a realistic AI voice, and an unlabelled post isn't shown to new people")
    if empty(release.get("sources_in_words")): r.fail("L3", "release.sources_in_words: name the sources in plain words, without links")
    elif LINK.search(release["sources_in_words"]): r.fail("P4", "release.sources_in_words contains a link")
    if empty(release.get("owner_permission")): r.fail("L2", "HOLD: the owner hasn't given permission to publish")
    ask, film = ask if ask is not None else ask_starts(ep), folder / (ep.get("candidate") or "")
    for platform in ("facebook", "instagram"):
        plan = release.get(platform)
        if not plan or ask is None: continue
        made = folder / (plan.get("file") or "")
        if not (made.is_file() and film.is_file() and plan.get("sha256") == sha(made) and plan.get("made_from") == sha(film) and plan.get("frames") == ask):
            r.fail("L5", f"{platform} needs the version without the like line, made from this exact film. Run: facebook")

CHECKS = [check_pick, check_story, check_voice, check_board, check_draw, check_cut, check_release]

def prepared(folder):
    """The record, with the end of the answer named so other times can hang on it."""
    ep = read(folder)
    answer = [w["id"] for w in ep["words"] if w["line"] == ep.get("reveal_line")]
    ep.setdefault("cues", {}).setdefault("reveal_last", answer[-1] + ".out" if answer else "0")
    return ep

def run_checks(folder, to="release"):
    """Every gate is recomputed every time, so an old approval can't outlive the thing it approved."""
    ep, results = prepared(folder), {}
    excused = excuses(ep)
    for stage, check in list(zip(STAGES, CHECKS))[:STAGES.index(to) + 1]:
        if ep.get("format") == "chapter" and stage in ("pick", "release"): continue
        results[stage] = guarded(stage, lambda r: check(ep, r, folder), excused, ep if stage == "pick" else {})
    return ep, results

def guarded(stage, check, excused, ep):
    """Run one check, turn a broken record into a message, and apply the exceptions."""
    r = Report()
    try: check(r)
    except (KeyError, ValueError, TypeError, IndexError, AttributeError) as err: r.fail("X0", f"{stage}: the record is incomplete ({type(err).__name__}: {err})")
    if len(ep.get("exceptions", [])) > 3: r.fail("X1", "more than three exceptions. Fix the film or pick another story")
    for row in r:
        if row[0] == "FAIL" and row[1] in excused and row[1] not in LOCKED: row[0], row[2] = "NOTE", f"{row[2]} | allowed: {excused[row[1]]}"
    return r

def excuses(ep):
    return {e.get("check"): e["reason"] for e in ep.get("exceptions", []) if len(e.get("reason") or "") >= 15}


# ------------------------------------------------------------------ video

def ffmpeg(*args, tool="ffmpeg"):
    if not shutil.which(tool): sys.exit(f"{tool} isn't installed, so the video can't be checked")
    return subprocess.run([tool, *map(str, args)], capture_output=True, text=True, encoding="utf-8", errors="replace")

def measure(video):
    """Facts about the file. They don't replace watching it."""
    streams = json.loads(ffmpeg("-v", "error", "-show_streams", "-count_packets", "-of", "json", video, tool="ffprobe").stdout or "{}").get("streams", [])
    v = next((s for s in streams if s["codec_type"] == "video"), {})
    a = next((s for s in streams if s["codec_type"] == "audio"), {})
    log = ffmpeg("-hide_banner", "-nostats", "-loglevel", "level+info", "-i", video, "-vf", "blackdetect=d=0.1:pix_th=0.08,freezedetect=n=-60dB:d=0.7",
                 "-af", "silencedetect=n=-50dB:d=1.2,ebur128=peak=true", "-f", "null", "-").stderr
    def last(pattern):
        hits = re.findall(pattern, log)
        return float(hits[-1]) if hits else None
    def spots(start, length): return [f"{float(s):.2f} s for {float(n):.2f} s" for s, n in zip(re.findall(start, log), re.findall(length, log))]
    return {"size": f"{v.get('width')}x{v.get('height')}", "fps": v.get("r_frame_rate"), "codec": v.get("codec_name"), "pixels": v.get("pix_fmt"),
            "frames": int(v.get("nb_read_packets") or 0), "audio_rate": int(a.get("sample_rate") or 0), "streams": len(streams), "color": v.get("color_space", "unknown"),
            "decode_errors": len(re.findall(r"\[(?:error|fatal)\]", log)), "lufs": last(r"I:\s+(-?[\d.]+) LUFS"), "peak": last(r"Peak:\s+(-?[\d.]+) dBFS"),
            "black": spots(r"black_start:([\d.]+)", r"black_duration:([\d.]+)"), "still": spots(r"freeze_start: ([\d.]+)", r"freeze_duration: ([\d.]+)"),
            "silent": spots(r"silence_start: ([\d.]+)", r"silence_duration: ([\d.]+)")}

def without_ask(folder, video, out, frames, fps):
    """End the film where the like line's shot begins, and write down which film it came from."""
    seconds, inside = frames / fps, folder.resolve() in out.resolve().parents
    if not Path(video).is_file(): sys.exit("there's no finished film yet (candidate)")
    if not inside: sys.exit(f"save it inside {folder}, so the record can point to it")
    run = ffmpeg("-v", "error", "-y", "-i", video, "-frames:v", frames, "-t", f"{seconds:.6f}", "-c:v", "libx264", "-preset", "slow", "-crf", 14, "-pix_fmt", "yuv420p",
                 "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-af", f"afade=t=out:st={seconds - .15:.6f}:d=0.15", "-c:a", "aac", "-b:a", "256k", "-ar", 48000, "-movflags", "+faststart", out)
    if run.returncode: sys.exit(run.stderr.strip())
    have = measure(out)
    if have["frames"] != frames or have["decode_errors"]: sys.exit(f"{out} has {have['frames']} frames and {have['decode_errors']} errors. Expected {frames} and none")
    path = folder / "film.json" if (folder / "film.json").exists() else record(folder)
    raw = load(path)
    for platform in ("facebook", "instagram"):
        if raw["release"].get(platform): raw["release"][platform].update(file=out.resolve().relative_to(folder.resolve()).as_posix(), sha256=sha(out), made_from=sha(video), frames=frames)
    save(path, raw)
    if (folder / "captions.srt").exists():                         # the like line leaves the subtitles too
        rows = (folder / "captions.srt").read_text(encoding="utf-8").strip().split("\n\n")
        def begins(row):
            h, m, s = row.split("\n")[1].split(" --> ")[0].replace(",", ".").split(":")
            return int(h) * 3600 + int(m) * 60 + float(s)
        with open(folder / "captions-facebook.srt", "w", encoding="utf-8", newline="\n") as f: f.write("\n\n".join(row for row in rows if begins(row) < seconds) + "\n")
    print(f"Wrote {out}, {seconds:.1f} s. It ends before the like line, and the record knows")

def sheets(folder, video):
    ep = prepared(folder)
    tl, fps = timeline(ep), ep["fps"]
    total, reveal = tl["total"], tl["reveal"]
    cuts = [f for s in tl["shots"][1:] for f in (s["from"] - 1, s["from"])]
    wanted = {"opening": [round(x * fps) for x in (0, .25, .5, 1, 1.5, 2, 3, 4, 5)], "last-frames": range(total - 6, total), "first-frames": range(6),
              "reveal": [reveal["from"] - 1, reveal["from"], reveal["full"], reveal["clear_until"] - 1]}
    for n in range(0, len(cuts), 24): wanted[f"cuts-{n // 24 + 1}"] = cuts[n:n + 24]
    make_sheets(folder, video, wanted, total)

def make_sheets(folder, video, wanted, total):
    out = folder / "sheets"
    out.mkdir(exist_ok=True)
    for name, frames in wanted.items():
        frames = sorted({f for f in frames if 0 <= f < total})
        pick, across = "+".join(f"eq(n\\,{f})" for f in frames), min(len(frames), 6)
        run = ffmpeg("-v", "error", "-y", "-i", video, "-vf", f"select='{pick}',scale=216:-2,tile={across}x{math.ceil(len(frames) / across)}", "-frames:v", 1, "-q:v", 4, out / f"{name}.jpg")
        print(f"{name}.jpg: frames {', '.join(map(str, frames))}" if run.returncode == 0 else f"{name}: {run.stderr.strip()}")


# ------------------------------------------------------------------ commands

def show(results):
    for stage, rows in results.items():
        fails = sum(row[0] == "FAIL" for row in rows)
        print(f"{stage:8} {'ok' if not fails else str(fails) + ' to fix'}")
        for level, code, text in rows: print(f"  {level} {code:4} {text}")
    return int(any(row[0] == "FAIL" for rows in results.values() for row in rows))

def spot_check(ep, folder):
    """One source for the owner to open. The film's own bytes choose it, so nobody can offer an easy one."""
    if creator_script(ep):
        print("Creator script: research and independent confirmation were optional. Publishing still needs permission.")
        return
    claim = ep["claims"][int(sha(folder / ep["candidate"])[:8], 16) % len(ep["claims"])]
    print("Owner, before you say yes, open one source yourself. {}: {ref}, {where}. It should say «{says}»".format(claim["id"], **claim["sources"][0]))

def show_fails(fails):
    for _, code, text in fails[:8]: print(f"  {code:4} {text}")
    if len(fails) > 8: print(f"  and {len(fails) - 8} more")

def next_step(folder):
    ep, results = run_checks(folder)
    stage = next((s for s in STAGES if any(row[0] == "FAIL" for row in results[s])), None)
    length = f"{at(ep, ep['total']) / ep['fps']:.1f} s" if stage in (None, "draw", "cut", "release") else "length still open"
    print(f"{ep['id']} | {ep.get('treatment') or 'no treatment yet'} | {ep['fps']} fps | {length}")
    for shot, n in ep.get("tries", {}).items():
        if n >= 3: print(f"{shot} has failed {n} times. Restage it simpler instead of trying again")
    if stage is None: print("Every gate passes. Publish as permitted, then run: log"); return 0
    fails = [row for row in results[stage] if row[0] == "FAIL"]
    print(f"Stage: {stage}, {len(fails)} to fix. Open only {GUIDE[stage]}")
    show_fails(fails)
    if any(row[1] == "L2" for row in fails): spot_check(ep, folder)
    print(f"Then run: check --to {stage}")
    return 1

def open_card(folder, video, parts):
    code = sha(video)
    card = folder / f"review-{code[:12]}.json"
    if card.exists(): sys.exit(f"{card.name} already exists. A review is never overwritten")
    save(card, {"candidate": Path(video).name, "sha256": code, "measured": measure(video), "reviewer": "", "review_mode": "self", "fresh_context": False,
                **{part: dict.fromkeys(keys, "") for part, keys in parts}, "issues": []})
    print(f"Opened {card}")

def log(ep, folder):
    if empty(ep.get("release", {}).get("owner_permission")): sys.exit("this film hasn't been released")
    ledger = find_ledger(folder)
    rows = {e["id"]: e for e in (load(ledger) if ledger.exists() else [])}
    rows[ep["id"]] = {"logged": datetime.date.today().isoformat(), **rows.get(ep["id"], {}), "id": ep["id"], "format": ep.get("format") or "reel",
                      **ep["pattern"], "treatment": ep["treatment"], "crime": ep["pick"].get("crime")}
    save(ledger, list(rows.values()))                              # numbers added by hand survive a second log
    print(f"{len(rows)} films in {ledger}")

def template(name):
    return load(Path(__file__).resolve().parents[1] / "templates" / name)

def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"): stream.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command", choices="new next check words frames sheets join review facebook log hash".split())
    p.add_argument("target", nargs="+")
    p.add_argument("--to", choices=STAGES, default="release")
    p.add_argument("--long", action="store_true", help="with new: start a long film")
    p.add_argument("--chapters", type=int, default=6, help="with new --long: how many")
    a = p.parse_args()
    if a.command == "hash":
        for f in a.target: print(sha(f), f)
        return 0
    folder, extra = Path(a.target[0]), a.target[1] if len(a.target) > 1 else None
    if a.command in ("new", "words", "sheets", "join", "review", "facebook") and not extra: p.error(f"{a.command} needs a second argument")
    chapter = (folder / "chapter.json").exists()
    if a.long or (folder / "film.json").exists() or (chapter and a.command == "next"):
        import film
        return film.run(a, folder.resolve().parent if chapter else folder, extra)
    if a.command == "new":
        if (folder / "episode.json").exists(): sys.exit("that episode already exists")
        folder.mkdir(parents=True, exist_ok=True)
        save(folder / "episode.json", dict(template("episode.json"), id=extra))
        print(f"Started {folder / 'episode.json'}. Now run: next {folder}")
    elif a.command == "check": return show(run_checks(folder, a.to)[1])
    elif a.command == "next": return next_step(folder)
    elif a.command == "words":
        words, raw = import_words(read(folder), heard_words(extra)), load(record(folder))
        voice = folder / (raw["voice"].get("file") or "")
        if voice.is_file(): raw["voice"]["sha256"] = sha(voice)
        save(record(folder), raw)
        save(folder / "words.json", words)
        print(f"{len(words)} words in {len(groups(words))} captions, {sum(bool(w.get('guess')) for w in words)} to check by ear")
    elif a.command == "frames":
        ep = prepared(folder)
        save(folder / "timeline.json", timeline(ep))
        with open(folder / "captions.srt", "w", encoding="utf-8", newline="\n") as f: f.write(srt(captions(ep), ep["fps"]))
        print("Wrote timeline.json and captions.srt")
    elif a.command == "sheets": sheets(folder, extra)
    elif a.command == "join": sys.exit("join is for long films")
    elif a.command == "facebook":
        ep = prepared(folder)
        if ask_starts(ep) is None: sys.exit("this film has no like line, so the reviewed file is the one to upload")
        without_ask(folder, folder / ep["candidate"], Path(extra), ask_starts(ep), ep["fps"])
    elif a.command == "review": open_card(folder, extra, [("passes", PASSES)] if chapter else [("cold_read", COLD), ("passes", PASSES)])
    elif a.command == "log": log(read(folder), folder)
    return 0


if __name__ == "__main__":
    sys.exit(main())
