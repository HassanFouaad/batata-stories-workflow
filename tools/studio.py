#!/usr/bin/env python3
"""The drawing desk. It reads a film's record, fills names in from the library, has Blender hold the pose and draws it in 2D.

  doctor                       check Blender, MPFB, NumPy, OpenCV, FFmpeg and the graphics card, then draw one test figure
  library [WORD]               what's there already: people, poses, clothes, props, looks
  cast    FOLDER [WHO...]      a model sheet for each person, with sizes measured on the body
  faces   FOLDER [WHO...]      one sheet of what a face can say: at rest from three sides, then every mood in the library
  pose    FOLDER SHOT [--at F] one quick drawing, to try the staging
  rough   FOLDER               the whole film in grey, cut to the recorded voice (the animatic)
  take    FOLDER SHOT...       the finished drawings of a shot. With --keys only its key frames, for the painter
  again   FOLDER SHOT...       those key frames once more after some were painted: what the next painting goes on from
  sheet   FOLDER SHOT...       what a reviewer needs: hands and faces enlarged, black shapes, greys, phone size, the movement
  anchors FOLDER               adds the contact points of every finished take to anchors.json
  card    FOLDER               a blank card for whoever judges these exact drawings
  seal    FOLDER SHOT          accept drawings somebody touched up by hand, in Krita for example
  keep    FOLDER KIND NAME     move something good from this film into the shared library

FOLDER is a reel or one chapter. Needs Python 3.9 or later, numpy, opencv-python-headless, Blender 4.2 or later with MPFB, and FFmpeg for rough.
BATATA_BLENDER can point to Blender, or to a Python that has the bpy module.
"""
import argparse, copy, glob, hashlib, json, math, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
KINDS = "people poses faces clothes props looks".split()
SIZES = {"reel": [1080, 1920], "chapter": [1920, 1080]}


# ------------------------------------------------------------------ files

def load(path):
    try: return json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except FileNotFoundError: sys.exit(f"{path} doesn't exist")
    except json.JSONDecodeError as err: sys.exit(f"{path} isn't valid JSON: {err}")

PLAIN = r'(?:-?\d[\d.eE+-]*|"(?:[^"\\\n]|\\.)*"|true|false|null|\[[^\[\]\n]*\])'

def written(data):
    """JSON with one thing on a line, except a list of plain values, which stays together: [0.2, -0.4, 1.1]. A recipe is read by people too."""
    text = json.dumps(data, ensure_ascii=False, indent=1)
    for _ in range(4): text = re.sub(r"\[\s*(" + PLAIN + r"(?:,\s*" + PLAIN + r")*)\s*\]", lambda m: "[" + re.sub(r",\s*\n\s*", ", ", m[1]) + "]", text)
    return text + "\n"

def save(path, data): Path(path).parent.mkdir(parents=True, exist_ok=True); Path(path).write_text(written(data), encoding="utf-8", newline="\n")
def digest(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def merge(a, b):
    """b laid over a. Lists and plain values are replaced, dictionaries are merged."""
    if not (isinstance(a, dict) and isinstance(b, dict)): return copy.deepcopy(b)
    out = copy.deepcopy(a)
    for k, v in b.items(): out[k] = merge(out[k], v) if k in out else copy.deepcopy(v)
    return out

def shared(folder):
    """The library every film adds to. It sits beside ledger.json, outside the repository."""
    for up in [Path(folder).resolve(), *Path(folder).resolve().parents][:5]:
        if (up / "ledger.json").exists() or (up / "library.json").exists(): return up / "library.json"
    return Path(folder).resolve().parent / "library.json"

def library(folder=None):
    lib = load(HERE.parent / "library" / "starter.json"); own = shared(folder) if folder else None
    return merge(lib, load(own)) if own and own.exists() else lib

def pick(lib, kind, name):
    if name in lib.get(kind, {}): return copy.deepcopy(lib[kind][name])
    near = ", ".join(sorted(lib.get(kind, {}))) or "nothing yet"; sys.exit(f"there's no «{name}» in {kind}. There is: {near}")


# ------------------------------------------------------------------ from the record to a job

def walk(start, end, frames, step=.56, pace=13, first="L", k=1.0, arms=1.0):
    """Keys for a walk whose feet never slide. start and end are where the hips are, pace is frames for one step, arms is how far the arms swing: 1 for somebody in a hurry, less for the old and the tired."""
    dx, dy = end[0] - start[0], end[1] - start[1]; far = math.hypot(dx, dy) or 1e-6; d = (dx / far, dy / far); left = (-d[1], d[0]); yaw = math.degrees(math.atan2(d[0], -d[1])); keys = []
    if far > 1e-3: step = far / max(1, round(far / step)); pace = frames / (far / step)
    at = lambda s, side, z=None: [start[0] + d[0] * s + left[0] * side, start[1] + d[1] * s + left[1] * side] + ([] if z is None else [z])
    soft = lambda t: t * t * (3 - 2 * t)
    def foot(f, odd):
        t = (f / pace + odd) / 2; n = math.floor(t); u = t - n; base = (2 * n - odd) * step + step * .5 + .09               # the ball of the foot lands ahead of the hips
        if u < .6: return base, 0.0, max(0, (u - .38) / .22) * 40 - max(0, (.09 - u) / .09) * 14
        s = (u - .6) / .4; return base + 2 * step * soft(s), .07 * math.sin(math.pi * s) ** .8, 40 * (1 - s) ** 1.6 - 14 * max(0, (s - .6) / .4)
    for f in range(frames + 1):
        p = f / pace; swing = math.cos(math.pi * p) * (1 if first == "L" else -1); body = p * step; z = .893 - .013 * math.cos(2 * math.pi * (p - .10)); feet, hands = {}, {}
        for side, sg, odd in (("L", 1, 0 if first == "L" else 1), ("R", -1, 1 if first == "L" else 0)):
            s, lift, heel = foot(f, odd); feet[side] = {"at": at(s, .085 * sg), "lift": lift, "heel": heel, "turn": yaw + 6 * sg, "knee": [.08 * sg, -1, .1]}
            reach = -.16 * arms * swing * sg; hands[side] = {"at": at(body + reach, .26 * sg, .815 + .045 * abs(reach) / .16), "palm": rot([-sg, .1, 0], yaw), "point": rot([0, -.18 - .5 * reach, -1], yaw), "shape": "rest", "elbow": [.45 * sg, 1, -.2]}
        keys.append({"f": f, "ease": "line", "root": {"at": at(body, .012 * math.sin(math.pi * p), z), "lean": 3, "turn": yaw + 4 * swing}, "spine": {"bend": 3, "turn": -8 * swing}, "feet": feet, "hands": hands, "head": {"look": at(body + 6, 0, 1.5)}, "eyes": at(body + 6, 0, 1.5)})
    return keys

def rot(v, yaw): c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); return [round(v[0] * c - v[1] * s, 5), round(v[0] * s + v[1] * c, 5), v[2]]

def shot_times(folder, shot):
    """First frame and length of a shot, from the film's own clock."""
    import batata
    ep = batata.prepared(Path(folder)); name, _, part = shot.partition("-"); row = next((s for s in ep.get("shots", []) if s["id"] in (shot, name)), None)
    if row is None: sys.exit(f"{shot} isn't on the board")
    first = batata.at(ep, row["from"]); return ep, row, first, 1 if part and row["id"] != shot else batata.at(ep, row["to"]) - first      # s3-place is the empty room behind s3: one drawing

def when(ep, first, x):
    """A number counts frames from the start of the shot. Anything else is a cue such as w12+4."""
    if isinstance(x, (int, float)): return int(x)
    import batata
    return batata.at(ep, x) - first

def said(face, lib):
    """A mood from the library («grief»: 0.8) in the single movements it is made of. Other names stay as they are, and both can be mixed."""
    out = {}
    for name, much in (face or {}).items():
        for unit, w in lib.get("faces", {}).get(name, {name: 1}).items(): out[unit] = round(out.get(unit, 0) + much * w, 4)
    return out

def glide(keys, marks, lib):
    """Somebody who does things while he walks. Between two of his own keys his eyes, his head and his face travel from one to the other. They would jump otherwise, because a walk has a key in every frame."""
    marks = sorted(marks, key=lambda m: m["f"])
    for a, b in zip(marks, marks[1:]):
        looks = [m.get("head", {}).get("look") for m in (a, b)]; eyes = [m.get("eyes", look) for m, look in zip((a, b), looks)]; moods = [said(m["face"], lib) for m in (a, b) if "face" in m]
        for k in keys:
            if not a["f"] < k["f"] < b["f"]: continue
            t = (k["f"] - a["f"]) / (b["f"] - a["f"]); t = round(t * t * (3 - 2 * t), 4)
            if None not in looks: k["head"] = {**k.get("head", {}), "look": {"from": looks[0], "to": looks[1], "part": t}}
            if None not in eyes: k["eyes"] = {"from": eyes[0], "to": eyes[1], "part": t}
            if len(moods) == 2: k["face"] = {n: round(moods[0].get(n, 0) * (1 - t) + moods[1].get(n, 0) * t, 4) for n in sorted({*moods[0], *moods[1]})}

def person(lib, cast, p, ep, first, length):
    who = merge(next((c for c in cast["people"] if c["id"] == p["who"]), None) or sys.exit(f"{p['who']} isn't in the cast"), {k: v for k, v in p.items() if k not in ("who", "keys", "walk", "cloth")}); who["id"] = p["who"]
    who["wears"] = [merge(pick(lib, "clothes", g if isinstance(g, str) else g["use"]), {"id": g} if isinstance(g, str) else {"id": g["use"], **g}) for g in who.get("wears", [])]
    for g in who["wears"]: g.update(p.get("cloth", {}))           # how the cloth behaves in this shot only, such as hold for somebody who sits
    if "walk" in p: w = p["walk"]; keys = walk(w["from"], w["to"], length, w.get("step", .56), w.get("pace", 13), w.get("first", "L"), arms=w.get("arms", 1.0))
    else: keys = []
    for key in p.get("keys", []):
        pose = merge(pick(lib, "poses", key["pose"]), key) if "pose" in key else copy.deepcopy(key); pose["f"] = when(ep, first, key.get("when", 0)); pose.setdefault("eyes", pose.get("head", {}).get("look"))
        if "walk" in p:                                            # a key during a walk only changes what it names
            for k in keys:
                if k["f"] >= pose["f"]: k.update({n: merge(k.get(n, {}), v) if isinstance(v, dict) else v for n, v in {**key, **({} if pose["eyes"] is None else {"eyes": pose["eyes"]})}.items() if n not in ("when", "pose", "ease")})
        else: keys.append(pose)
    if "walk" in p: glide(keys, [dict(k, f=when(ep, first, k.get("when", 0))) for k in p.get("keys", [])], lib)
    who["keys"] = sorted(keys, key=lambda k: k["f"]) or sys.exit(f"{p['who']} has no pose in this shot")
    last = {}
    for k in who["keys"]: last = k["face"] = said(k["face"], lib) if "face" in k else dict(last)      # a key that says nothing about the face leaves it as it was
    every = {n for k in who["keys"] for n in k["face"]}
    for k in who["keys"]: k["face"] = {n: k["face"].get(n, 0) for n in sorted(every)}      # what one key names and another doesn't is nought there, so a feeling comes and goes instead of leaking into the next
    return who

def art(x, folder):
    """Names of drawings in a recipe become paths: the film's own art first, then the story's, then the shelf."""
    if isinstance(x, dict): return {k: art(v, folder) for k, v in x.items()}
    if isinstance(x, list): return [art(v, folder) for v in x]
    if not (isinstance(x, str) and x.lower().endswith((".png", ".jpg"))): return x
    folder = Path(folder).resolve(); found = next((p for p in (folder / "art" / x, folder.parent / "art" / x, folder.parent.parent / "art" / x, HERE.parent / "library" / "art" / x) if p.is_file()), None); return str(found) if found else sys.exit(f"the drawing {x} isn't in the film's art folder")

def skinned(who, folder):
    """The skin that was painted for this person (skins.py), if there is one: the film's own first, then the story's."""
    folder = Path(folder).resolve(); found = next((p for p in (folder / "art" / "skins" / f"{who['id']}.png", folder.parent / "art" / "skins" / f"{who['id']}.png") if p.is_file()), None)
    return {**who, "skin_art": str(found)} if found else who

def timed(rows, ep, first): return [dict({k: v for k, v in r.items() if k != "when"}, f=when(ep, first, r.get("when", 0))) for r in rows]

def painted(folder, shot, i):
    """The painting that repaint.py lined up with key i, if it was made for this version of the take."""
    plate = Path(folder) / "art" / "aligned" / f"{shot}-{i}.png"; note = plate.with_suffix(".json")
    if not (plate.is_file() and note.is_file()): return None
    n = load(note); return plate if n.get("ok") and n.get("recipe") == digest(Path(folder) / "takes" / f"{shot}.json") else None

def resolve(folder, shot, **changes):
    """Everything rig.py needs, with no names left to look up."""
    folder = Path(folder); ep, row, first, length = shot_times(folder, shot); lib, take = library(folder), load(folder / "takes" / f"{shot}.json"); base = folder / "takes" / f"{shot.partition('-')[0]}.json"
    if length == 1 and "-" in shot: take = {**({k: v for k, v in load(base).items() if k in ("camera", "lamp", "look")} if base.exists() else {}), "look_changes": {"ground": "drawn", "boil": 0}, "on": 1, **take}; take["camera"] = take["camera"][:1]      # a place is seen by the camera of its shot
    if (folder / "draft.json").exists(): take = merge(take, load(folder / "draft.json"))      # a quick pass over the whole film, for example {"only_keys": true, "scale": 1}. Delete the file to draw for real
    cast = load(folder / ep["cast"]) if isinstance(ep.get("cast"), str) else {"people": ep.get("cast") or []}
    look = merge(pick(lib, "looks", take.get("look") or ep["treatment"]), take.get("look_changes", {})); props = []
    for p in take.get("props", []):
        full = merge(pick(lib, "props", p["use"]) if "use" in p else {}, p); full.setdefault("id", p.get("use")); full["keys"] = [dict(k, f=when(ep, first, k.get("when", 0))) for k in p.get("keys", [{"at": [0, 0, 0]}])]; props.append(art(full, folder))
    over = take.get("over", 1); size = [round(v * over / 2) * 2 for v in SIZES[ep.get("format") or "reel"]]; take["camera"] = [dict(k, lens=round(k.get("lens", 60) / over, 4)) for k in take["camera"]]      # a bigger picture round the same view, so the camera stand has room to move
    return {"shot": shot, "first": first, "length": length, "fps": ep["fps"], "on": take.get("on", 2), "size": size, "over": over, "film": SIZES[ep.get("format") or "reel"], "cut": take.get("cut", []), "captions": ep.get("caption_box"), "whole": take.get("whole", False), "only": take.get("only"), "only_keys": take.get("only_keys", False), "lead": take.get("lead", 0 if len(take["camera"]) == 1 else None), "between": take.get("between"), "effects": [dict(timed([e], ep, first)[0], **({"until": when(ep, first, e["until"])} if "until" in e else {})) for e in take.get("effects", [])], "keys": [dict(k, f=min(length - 1, max(0, when(ep, first, k.get("when", length // 2)))), **({"paint": str(plate)} if (plate := painted(folder, shot, i)) else {})) for i, k in enumerate(take.get("keys", []))], "keep_raw": take.get("keep_raw", False), "scale": take.get("scale", 2), "look": look, "lamp": take.get("lamp", {"from": [.8, -.7, .9]}), "props": props, "wind": take.get("wind"), "write": take.get("write"), "lamps": [dict(l, **({"keys": timed(l["keys"], ep, first)} if "keys" in l else {})) for l in take.get("lamps", [])],
            "camera": {"keys": [dict(k, f=when(ep, first, k.get("when", 0))) for k in take["camera"]]}, "people": [skinned(person(lib, cast, p, ep, first, length), folder) for p in take.get("people", [])], "python": sys.executable, **changes}


# ------------------------------------------------------------------ Blender

def blender():
    own = os.environ.get("BATATA_BLENDER"); found = [own] if own else [shutil.which("blender")] + sorted(glob.glob(r"C:\Program Files\Blender Foundation\Blender*\blender.exe"), key=lambda p: [int(n) for n in re.findall(r"\d+", p)], reverse=True) + ["/Applications/Blender.app/Contents/MacOS/Blender"]
    path = next((p for p in found if p and Path(p).exists()), None); return path or sys.exit("Blender wasn't found. Install 4.2 or later, or set BATATA_BLENDER to it")

def run(job, out):
    out = Path(out).resolve(); out.mkdir(parents=True, exist_ok=True); job["out"] = str(out); save(out / "job.json", job); app = blender()
    cmd = [app, str(HERE / "rig.py"), "--", str(out / "job.json")] if Path(app).stem.lower().startswith("python") else [app, "-b", "--factory-startup", "--python-exit-code", "3", "-P", str(HERE / "rig.py"), "--", str(out / "job.json")]
    (out / "report.json").unlink(missing_ok=True); log = out / "blender.log"
    with log.open("wb") as f: done = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)      # straight to the file, so a long job can be watched
    if done.returncode or not (out / "report.json").exists(): tail = [l for l in log.read_text(encoding="utf-8", errors="replace").splitlines() if l.strip() and not l.startswith(("Fra:", "Freeing", "Error: Not freed"))][-6:]; sys.exit(f"Blender stopped. The end of {log} says:\n  " + "\n  ".join(tail))
    return load(out / "report.json")

def problems(report):
    """What the body itself says is wrong. Fix these before anybody looks at the drawing."""
    out = []
    for name, s in report["strain"].items():
        if s["short_mm"] > 6: out.append(f"{name} can't reach by {s['short_mm']} mm. Move the body closer or the target nearer")
        if name.split(".")[1] == "hand" and s["twist"] > 105: out.append(f"{name} is twisted {s['twist']}°. Turn the object, or move the elbow")
        if name.split(".")[1] == "hand" and s["bend"] > 78: out.append(f"{name} bends {s['bend']}° at the wrist. Turn the object, or move the elbow")
    for name, frames in report["touch"].items():
        loose = [f for f, t in frames.items() if t["gap_mm"] > 1 or t["touching"] < 25]; deep = [f for f, t in frames.items() if t["deepest_mm"] > 9]
        if loose: out.append(f"{name} isn't really holding it in drawing {loose[0]}")
        if deep: out.append(f"{name} sinks {frames[deep[0]]['deepest_mm']} mm into the object in drawing {deep[0]}")
    for name, frames in report.get("pierced", {}).items(): cloth, limb = name.split("|"); out.append(f"the {limb} goes through {cloth} in drawing {frames[0]}. Start from an easier pose, slow the move down, or choose looser cloth")
    for who, m in report["sizes"].items():
        if m["child"]: continue
        for key, low, high in (("heads_tall", 6.8, 8.2), ("hand_to_face", .85, 1.2), ("foot_to_forearm", .88, 1.18)):
            if not low <= m[key] <= high: out.append(f"{who}: {key} is {m[key]}. A grown body sits between {low} and {high}")
    return out


# ------------------------------------------------------------------ pictures for people

def paper(img, tone=(215, 234, 243)):
    import numpy as np
    a = img[..., 3:].astype("f4") / 255; return (img[..., :3] * a + np.array(tone, "f4") * (1 - a)).astype("uint8")

def tile(images, across, size, names=()):
    import cv2, numpy as np
    w, h = size; rows = math.ceil(len(images) / across); page = np.full((rows * (h + 26), across * w, 3), 245, "uint8")
    for i, im in enumerate(images):
        k = min(w / im.shape[1], h / im.shape[0]); im = cv2.resize(im, (max(1, int(im.shape[1] * k)), max(1, int(im.shape[0] * k))), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC); y, x = i // across * (h + 26), i % across * w; page[y:y + im.shape[0], x:x + im.shape[1]] = im
        if i < len(names): cv2.putText(page, names[i], (x + 6, y + h + 18), cv2.FONT_HERSHEY_SIMPLEX, .5, (40, 40, 40), 1, cv2.LINE_AA)
    return page

def write(path, img): import cv2; Path(path).write_bytes(cv2.imencode(Path(path).suffix, img)[1].tobytes()); print("wrote", path)
def picture(path): import cv2, numpy as np; return cv2.imdecode(np.frombuffer(Path(path).read_bytes(), "uint8"), cv2.IMREAD_UNCHANGED)

def sheet(out):
    """Six looks at one take. A reviewer who only sees these can still catch nearly everything."""
    import cv2, numpy as np
    out = Path(out); rep, anchors, job = load(out / "report.json"), load(out / "anchors.json"), load(out / "job.json"); names = rep["drawings"]; some = [names[round(i * (len(names) - 1) / min(7, max(1, len(names) - 1)))] for i in range(min(8, len(names)))]; W, H = job["size"]; crops, labels = [], []
    pages = {n: picture(out / n) for n in some}
    for n in some:
        f, img = str(int(n[:4])), paper(pages[n])
        for a, r in [(k, .105) for k in anchors if ".hand." in k] + [(k, .13) for k in anchors if k.endswith(".face") and k.split(".")[0] in rep["sizes"]]:
            x, y = anchors[a][f]; r = int(r * min(W, H) * rep.get("body_px", {}).get(a.split(".")[0], 900) / 900) or 60
            if not (0 < x < W and 0 < y < H): continue
            y0, x0 = max(0, int(y - r)), max(0, int(x - r)); crops.append(img[y0:int(y + r), x0:int(x + r)]); labels.append(f"{a} {f}")
    if crops: write(out / "sheet-hands-and-faces.jpg", tile(crops, 6, (300, 300), labels))
    flat = [paper(pages[n]) for n in some]; black = [np.repeat(np.where(pages[n][..., 3:] > 200, 20, 240).astype("uint8"), 3, 2) for n in some]; grey = [cv2.cvtColor(cv2.cvtColor(i, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR) for i in flat]; tall = (240, 427) if H > W else (427, 240)
    write(out / "sheet-shapes.jpg", tile(flat + black + grey, len(some), tall, [n[:4] for n in some]))
    onion = np.full((H, W, 3), 243, "f4")
    for i, n in enumerate(some): a = (pages[n][..., 3:] > 200) * (.18 + .5 * i / len(some)); onion = onion * (1 - a) + np.array([150 - 14 * i, 120 - 8 * i, 60 + 18 * i], "f4") * a
    onion = onion.astype("uint8")
    for a, path in anchors.items():
        if ".hand." in a or a.endswith((".tip", ".face")):
            pts = [(int(x), int(y)) for x, y in path.values()]
            for p, q in zip(pts, pts[1:]): cv2.line(onion, p, q, (30, 30, 200), 2, cv2.LINE_AA)
            for p in pts: cv2.circle(onion, p, 4, (30, 30, 200), -1, cv2.LINE_AA)
    write(out / "sheet-movement.jpg", cv2.resize(onion, (W // 2, H // 2), interpolation=cv2.INTER_AREA))


# ------------------------------------------------------------------ commands

def doctor():
    """Say what's missing before anybody plans a film around it."""
    ok = True
    def line(good, name, text): nonlocal ok; ok &= bool(good); print(f"  {'ok  ' if good else 'FIX '} {name:9} {text}")
    for mod, package in (("numpy", "numpy"), ("cv2", "opencv-python-headless")):
        try: line(True, package, __import__(mod).__version__)
        except ImportError: line(False, package, f"missing. Run: {Path(sys.executable).name} -m pip install {package}")
    line(shutil.which("ffmpeg"), "ffmpeg", shutil.which("ffmpeg") or "missing. Only rough needs it"); app = blender(); line(True, "blender", app); lib = library()
    with tempfile.TemporaryDirectory() as tmp:
        key = dict(pick(lib, "poses", "stand"), f=0); job = {"shot": "test", "first": 0, "length": 1, "fps": 24, "on": 1, "size": [540, 960], "scale": 1, "look": pick(lib, "looks", "pencil"), "lamp": {"from": [.8, -.7, .9]}, "props": [dict(pick(lib, "props", "floor"), id="floor", keys=[{"f": 0, "at": [0, 0, 0]}])], "camera": {"keys": [{"f": 0, "from": [1.5, -4.6, 1.2], "at": [0, 0, .88], "lens": 60}]}, "people": [{"id": "test", "keys": [key], "wears": []}], "python": sys.executable}
        try: rep = run(job, tmp); log = (Path(tmp) / "blender.log").read_text(encoding="utf-8"); card = re.search(r"rendering on (.*)", log); line(True, "drawing", f"{rep['seconds']} s with Blender {rep['blender']}, on {card[1] if card else 'the processor'}"); bad = problems(rep); line(not bad, "body", "; ".join(bad) or f"{rep['sizes']['test']['heads_tall']} heads tall"); line(True, "mpfb", rep["mpfb"]); line(rep["ready"], "wardrobe", f"{rep['ready']} ready-made clothes and hair" if rep["ready"] else f"empty. Unzip the CC0 pack «MakeHuman system assets» into {rep['packs']}")
        except SystemExit as err: line(False, "drawing", str(err))
    print("Ready" if ok else "Not ready"); return int(not ok)

def cast(folder, only):
    """Each person from four sides, then the face from two."""
    import batata, cv2, numpy as np
    folder = Path(folder); ep = batata.prepared(folder); lib = library(folder); people = load(folder / ep["cast"])["people"] if isinstance(ep["cast"], str) else ep["cast"]; bad = []
    for c in people:
        if only and c["id"] not in only: continue
        stand = pick(lib, "poses", "stand"); stand["eyes"] = stand["head"]["look"]; row = [person(lib, {"people": people}, {"who": c["id"], "at": [i * 1.05 - 1.57, 0], "facing": a, "keys": [dict(stand, when=0)]}, ep, 0, 1) for i, a in enumerate((0, 40, 90, 180))]
        for i, r in enumerate(row): r["id"] = f"{c['id']}{i}"
        base = {"shot": "cast", "first": 0, "length": 1, "fps": 24, "on": 1, "scale": 2, "look": pick(lib, "looks", "pencil" if ep["treatment"] == "both" else ep["treatment"]), "lamp": {"from": [.7, -.9, .8]}, "props": [dict(pick(lib, "props", "floor"), id="floor", keys=[{"f": 0, "at": [0, 0, 0]}])], "python": sys.executable}; out = folder / "drawn" / "cast" / c["id"]
        rep = run(dict(copy.deepcopy(base), size=[1920, 1080], camera={"keys": [{"f": 0, "from": [0, -8.6, 1.1], "at": [0, 0, .86], "lens": 68}]}, people=row), out / "body"); eye = load(out / "body" / "report.json")["sizes"][row[0]["id"]]["height_cm"] / 100 * .935; faces = []
        for i, a in enumerate((0, 55)): one = copy.deepcopy(row[0]); one.update(id=c["id"], at=[0, 0], facing=a); one["keys"][0]["f"] = 0; d = out / f"face{i}"; run(dict(copy.deepcopy(base), size=[1080, 1080], camera={"keys": [{"f": 0, "from": [.25, -1.75, eye + .02], "at": [0, -.05, eye - .05], "lens": 95}]}, people=[one]), d); faces.append(paper(picture(d / "0000.png")))
        body = paper(picture(out / "body" / "0000.png")); face = np.vstack([cv2.resize(f, (540, 540), interpolation=cv2.INTER_AREA) for f in faces]); write(folder / "drawn" / "cast" / f"{c['id']}.png", np.hstack([body, face])); size = rep["sizes"][row[0]["id"]]; save(folder / "drawn" / "cast" / f"{c['id']}.json", size); found = [p for p in problems(rep) if "sinks" not in p and p.startswith(row[0]["id"])]; print(f"{c['id']}: {size['height_cm']} cm, {size['heads_tall']} heads tall"); [print("  " + p) for p in found]; bad += found
    return int(bool(bad))

def faces(folder, only):
    """What each face can say, close up in the film's own light. Look at this before anybody is staged: a face that says nothing here says nothing in the film."""
    import batata
    folder = Path(folder); ep = batata.prepared(folder); lib = library(folder); people = load(folder / ep["cast"])["people"] if isinstance(ep["cast"], str) else ep["cast"]; bad = []
    for c in people:
        if only and c["id"] not in only: continue
        rows = [("rest", 0, {}), ("rest, turned", 38, {}), ("rest, side", 82, {})] + [(m, (18, -24)[i % 2], {m: 1}) for i, m in enumerate(lib.get("faces", {}))]; n = 20; stand = pick(lib, "poses", "stand"); keys = [dict(copy.deepcopy(stand), when=i * n, ease="hold", head={"look": "camera" if i > 2 else [0, -6, 1.6]}, eyes="camera" if i > 2 else [0, -6, 1.6], face=face) for i, (_, _, face) in enumerate(rows)]
        who = skinned(person(lib, {"people": people}, {"who": c["id"], "at": [0, 0], "facing": 0, "blinks": False, "keys": keys}, ep, 0, len(rows) * n), folder); who["wears"] = [g for g in who["wears"] if g["type"] in ("hood", "band")]; look = merge(pick(lib, "looks", ep["treatment"]), {"key": {"power": 1.35}, "sky": {"power": .19}, "low": {"power": .07}, "focus": None} if ep["treatment"] == "nocturne" else {})
        views = [{"f": i * n, "ease": "hold", "see": f"{c['id']}.head", "put": [540, 500, 640], "side": side, "up": 0, "lens": 90} for i, (_, side, _) in enumerate(rows)]; out = folder / "drawn" / "cast" / c["id"] / "faces"
        rep = run({"shot": "faces", "first": 0, "length": len(rows) * n, "fps": 24, "on": 1, "only": [i * n for i in range(len(rows))], "size": [1080, 1080], "film": [1080, 1080], "over": 1, "scale": 1, "look": look, "lamp": {"from": [-.7, -.6, .7]}, "props": [], "lamps": [], "camera": {"keys": views}, "people": [who], "python": sys.executable}, out)
        write(folder / "drawn" / "cast" / f"{c['id']}-faces.jpg", tile([paper(picture(out / d), (96, 72, 44)) for d in rep["drawings"]], 5, (520, 520), [name for name, _, _ in rows])); bad += [p for p in problems(rep) if "heads_tall" in p or "hand_to_face" in p]; [print("  " + p) for p in bad]
    return int(bool(bad))

def rough(folder):
    """The film in grey against the voice. Shots with nobody in them become a plain card, so the timing is still true."""
    import batata, cv2, numpy as np
    folder = Path(folder); ep = batata.prepared(folder); tl = batata.timeline(ep); out = folder / "drawn" / "rough"; W, H = SIZES[ep.get("format") or "reel"]; w, h = W // 2, H // 2; fps, lines = ep["fps"], []; grey = {"style": "pencil", "paper": "#E8E6E1", "line": [2.2, 1.4, .8], "fold": .6, "boil": 0, "ground": "shadow", "cast": .25, "cast_colour": "#777777", "colours": {**{n: ["#BDB9B2", "#7F7B75"] for n in "skin face lips nail stone wood metal clay leather".split()}, **{n: ["#D9D6D0", "#9A968F"] for n in "linen sash cloth_a cloth_b paper".split()}, "hair": ["#55524E", "#3B3936"], "white": ["#F2F0EC", "#CFCBC4"], "iris": ["#222222", "#222222"], "ink": ["#222222", "#222222"]}}
    for s in tl["shots"]:
        made = []
        if (folder / "takes" / f"{s['id']}.json").exists(): job = resolve(folder, s["id"], on=4, scale=.5, look=grey); d = out / s["id"]; rep = run(job, d); made = [(d / n, 4) for n in rep["drawings"]]; made[-1] = (made[-1][0], job["length"] - 4 * (len(made) - 1)); print(f"{s['id']}: {len(made)} grey drawings")
        else: card = np.full((H, W, 3), 205, "uint8"); cv2.putText(card, f"{s['id']}  {s.get('size') or ''}", (W // 12, H // 2), cv2.FONT_HERSHEY_SIMPLEX, W / 600, (60, 60, 60), 3, cv2.LINE_AA); write(out / f"{s['id']}.png", card); made = [(out / f"{s['id']}.png", s["to"] - s["from"])]
        for f, n in made:
            flat = out / f"{s['id']}-{len(lines):04d}.jpg"; img = picture(f); img = paper(img, (225, 230, 232)) if img.shape[2] == 4 else img; flat.write_bytes(cv2.imencode(".jpg", cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA))[1].tobytes()); lines.append((flat, n))
    (out / "list.txt").write_text("".join(f"file '{f.resolve().as_posix()}'\nduration {n / fps:.6f}\n" for f, n in lines) + f"file '{lines[-1][0].resolve().as_posix()}'\n", encoding="utf-8"); voice = folder / str((ep.get("voice") or {}).get("file") or "none"); film = folder / "animatic.mp4"
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(out / "list.txt")] + (["-i", str(voice)] if voice.is_file() else []) + ["-vf", f"fps={fps},format=yuv420p", "-frames:v", str(tl["total"]), "-c:v", "libx264", "-crf", "20"] + (["-c:a", "aac", "-b:a", "160k"] if voice.is_file() else []) + [str(film)]
    done = subprocess.run(cmd, capture_output=True, text=True); print(done.stderr.strip() or f"wrote {film}. Set animatic to animatic.mp4 and review the sequence yourself" + ("" if voice.is_file() else ". There's no voice in it yet")); return done.returncode

def card(folder):
    import batata
    ep = batata.prepared(Path(folder)); done = [t for _, _, t in batata.drawn(ep, Path(folder))]
    if not done or None in done: sys.exit("not every shot with somebody in it has its finished drawings yet. Run: studio.py take")
    path = Path(folder) / f"drawings-{batata.takes_code(ep, Path(folder))[:12]}.json"
    if path.exists(): sys.exit(f"{path.name} already exists. A review is never overwritten")
    save(path, {"reviewer": "", "review_mode": "self", "fresh_context": False, "hands": [{"shot": s["id"], "drawing": "", "whose": "", "fingers": None, "thumb_side": None, "reads": ""} for s, _, t in batata.drawn(ep, Path(folder)) if t], "passes": dict.fromkeys(batata.DRAWN, ""), "weakest": ["", "", ""], "issues": []}); print("opened", path); return 0

def seal(folder, shot):
    d = Path(folder) / "drawn" / shot; t = load(d / "take.json"); changed = [x["file"] for x in t["drawings"] if digest(d / x["file"]) != x["sha256"]]
    for x in t["drawings"]: x["sha256"] = digest(d / x["file"])
    t["version"] += 1; t["touched_by_hand"] = sorted(set(t.get("touched_by_hand", [])) | set(changed)); save(d / "take.json", t); print(f"{shot}: {len(changed)} drawings changed by hand and accepted. The critic has to look again"); return 0

def between(out, names, job):
    """The frames between the drawings, made by RIFE when that program was fetched to this computer (fetch.py). Without it every drawing is held for its frames."""
    import fetch
    program = fetch.where("rife"); on = job["on"]
    wanted = on == 2 if job.get("between") is None else job["between"]      # by itself only between drawings on twos. A take can ask for it with "between": true, or refuse it
    if not program or not wanted or on < 2 or len(names) < 2 or job.get("only") or job["only_keys"]: return []
    import cv2, numpy as np
    out = Path(out); work = out / "raw" / "between"; shutil.rmtree(work, ignore_errors=True); made = []
    for part in ("colour-in", "alpha-in", "colour-out", "alpha-out"): (work / part).mkdir(parents=True)
    read = lambda p: cv2.imdecode(np.frombuffer(Path(p).read_bytes(), np.uint8), cv2.IMREAD_UNCHANGED); write = lambda p, img: Path(p).write_bytes(cv2.imencode(".png", img, [cv2.IMWRITE_PNG_COMPRESSION, 2])[1].tobytes())
    for i, n in enumerate(names):                                  # colour and see-through go in apart, because RIFE knows only three channels
        img = read(out / n); a = img[..., 3:].astype("f4") / 255; write(work / "colour-in" / f"{i:08d}.png", (img[..., :3] * a + .5).astype("u1")); write(work / "alpha-in" / f"{i:08d}.png", np.repeat(img[..., 3:], 3, axis=2))
    for part in ("colour", "alpha"):
        done = subprocess.run([program, "-i", str(work / f"{part}-in"), "-o", str(work / f"{part}-out"), "-m", "rife-v4.6", "-n", str(len(names) * on), "-f", "%08d.png"], cwd=str(Path(program).parent), capture_output=True, text=True, errors="replace")
        if done.returncode or not any((work / f"{part}-out").iterdir()): print(f"  RIFE stopped, so every drawing is held instead: {(done.stderr or done.stdout)[-200:]}"); shutil.rmtree(work, ignore_errors=True); return []
    first = 0 if (work / "colour-out" / f"{0:08d}.png").exists() else 1
    for j in range((len(names) - 1) * on):
        if j % on == 0: continue
        c, a = read(work / "colour-out" / f"{j + first:08d}.png"), read(work / "alpha-out" / f"{j + first:08d}.png")[..., :1]; name = f"{int(names[0][:4]) + j:04d}.png"
        write(out / name, np.dstack([np.clip(c[..., :3] / np.maximum(a.astype("f4") / 255, 1e-3), 0, 255).astype("u1"), a])); made.append(name)
    shutil.rmtree(work, ignore_errors=True); return made

def unpainted(out, least=(.9, .8)):
    """Drawings that the key frames don't reach. A body that was never painted from this side would be drawn by guesswork, and it shows."""
    rows = {n: c for n, c in (load(Path(out) / "painted.json") if (Path(out) / "painted.json").exists() else {}).items() if n.isdigit()}; bad = []
    for what, low, cure in (("people", least[0], "Give that pose a key of its own, or keep the body nearer to its painted pose"), ("place", least[1], "Put the key where the camera sees the most, give the take room with «over», or move the camera less")):
        short = sorted(n for n, c in rows.items() if c[what] < low)
        if short: bad.append(f"the key frames show too little of the {what} in drawings {int(short[0])} to {int(short[-1])}: {len(short)} of {len(rows)} drawings, {min(rows[n][what] for n in short):.0%} at worst. {cure}")
    return bad

def framing(rep, job):
    """Heads that the edge of the picture cuts off, and faces that sit under the captions. A take that wants it so names those people in «cut»."""
    W, H = job["film"]; box = job.get("captions"); out = []
    for who, rows in rep.get("heads", {}).items():
        if who in job.get("cut", []): continue
        cut, under = [], []
        for n, (x0, y0, x1, y1) in rows.items():
            area = max(1, (x1 - x0) * (y1 - y0)); share = lambda a, b, c, d: max(0, min(x1, c) - max(x0, a)) * max(0, min(y1, d) - max(y0, b)) / area; seen = share(0, 0, W, H)
            if .06 < seen < .93: cut.append(int(n))
            elif seen >= .93 and box and share(box[0], box[1], box[0] + box[2], box[1] + box[3]) > .30: under.append(int(n))
        if cut: out.append(f"{who}'s head is cut off by the edge of the picture in drawings {min(cut)} to {max(cut)}. Say where it should be with see and put in the camera, or name {who} in cut")
        if under: out.append(f"{who}'s face sits under the captions in drawings {min(under)} to {max(under)}. Put it higher")
    return out

def take(folder, shot, **changes):
    import batata
    ep = batata.prepared(Path(folder)); people = load(Path(folder) / ep["cast"])["people"] if isinstance(ep.get("cast"), str) else ep.get("cast") or []
    out = Path(folder) / "drawn" / shot; job = resolve(folder, shot, **changes); old = load(out / "take.json") if (out / "take.json").exists() else {}
    for f in [*out.glob("[0-9]*.png"), *out.glob("key[0-9]*.png"), *out.glob("place*.png"), *out.glob("painted.json"), *out.glob("raw/key[0-9]*")]: f.unlink()      # nothing from an older version of the take stays behind
    rep = run(job, out); bad = problems(rep) + framing(rep, job) + unpainted(out); mids = between(out, rep["drawings"], job)
    save(out / "take.json", {"shot": shot, "first": job["first"], "length": job["length"], "fps": job["fps"], "on": job["on"], "size": job["size"], "recipe": digest(Path(folder) / "takes" / f"{shot}.json"), "cast": batata.cast_code(people, {p["id"] for p in job["people"]}), "version": old.get("version", 0) + 1, "blender": rep.get("blender"), "problems": bad, "drawings": [{"file": n, "sha256": digest(out / n)} for n in rep["drawings"]], "between": [{"file": n, "sha256": digest(out / n)} for n in mids]})
    print(f"{shot}: {len(rep['drawings'])} drawings{f' and {len(mids)} between them' if mids else ''} in {rep['seconds']} s, " + (f"{len(bad)} to fix" if bad else "nothing wrong with the body")); [print("  " + b) for b in bad]; plain = [str(i) for i, k in enumerate(job["keys"]) if "paint" not in k]
    if plain and not job["only_keys"]: print(f"  key {', '.join(plain)} has no painting that fits this version of the take, so the desk used its own colours. plates.py status says what is missing")
    return bad

def again(folder, shot):
    """The key frames of a shot once more, from the layers that «take --keys» left behind, now that some of them are painted. Every key without a painting gets a picture to go on from: the paintings before it, carried on to that moment. Seconds, and no Blender."""
    out = Path(folder) / "drawn" / shot; notes = [n for n in sorted((out / "raw").glob("key[0-9].json")) if n.with_suffix(".exr").is_file()]
    if not notes: sys.exit(f"{shot}: no layers were kept. Run: studio.py take {folder} {shot} --keys")
    for n in notes: meta = load(n); [k.update(paint=str(p) if (p := painted(folder, shot, i)) else None) for i, k in enumerate(meta["keys"])]; n.write_text(json.dumps(meta), encoding="utf-8")
    for old in out.glob("key[0-9]-from.png"): old.unlink()
    done = subprocess.run([sys.executable, str(HERE / "paint.py"), "--serve", "--keep"], input="".join(f"{n.with_suffix('.exr')}\t{n}\n" for n in notes), text=True, encoding="utf-8"); print(f"{shot}: {len(notes)} keys, to go on from: {', '.join(p.name for p in sorted(out.glob('key[0-9]-from.png'))) or 'nothing yet'}"); return done.returncode

def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"): stream.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("command", choices="doctor library cast faces pose rough take again sheet anchors card seal keep".split()); p.add_argument("rest", nargs="*"); p.add_argument("--at", default=0); p.add_argument("--quick", action="store_true", help="half size, for trying things out"); p.add_argument("--keys", action="store_true", help="take: only the key frames, at normal size, with their layers kept for the painter"); a = p.parse_args(); cmd, rest = a.command, a.rest
    if cmd == "doctor": return doctor()
    if cmd == "cast": return cast(rest[0], rest[1:])
    if cmd == "faces": return faces(rest[0], rest[1:])
    if cmd == "rough": return rough(rest[0])
    if cmd == "card": return card(rest[0])
    if cmd == "seal": return seal(rest[0], rest[1])
    if cmd == "library":
        lib = library(Path.cwd()); word = (rest or [""])[0].lower()
        for kind in KINDS: print(f"{kind:8}", ", ".join(n for n in sorted(lib.get(kind, {})) if word in n.lower()) or "-")
        return 0
    if cmd == "take": return int(any([take(rest[0], s, **({"scale": 1} if a.quick or a.keys else {}), **({"only_keys": True, "keep_raw": True} if a.keys else {})) for s in rest[1:]]))
    if cmd == "again": return max(again(rest[0], s) for s in rest[1:])
    if cmd == "pose":
        ep, _, first, _ = shot_times(rest[0], rest[1]); f = when(ep, first, int(a.at) if str(a.at).isdigit() else a.at); out = Path(rest[0]) / "drawn" / "try" / rest[1]; rep = run(resolve(rest[0], rest[1], only=[f], on=1, scale=1), out); write(out / "try.png", paper(picture(out / rep["drawings"][0]))); [print("  " + b) for b in problems(rep)]; return 0
    if cmd == "sheet": [sheet(Path(rest[0]) / "drawn" / s) for s in rest[1:]]; return 0
    if cmd == "anchors":
        path = Path(rest[0]) / "anchors.json"; merged, mine = load(path) if path.exists() else {}, {}      # points the renderer measured itself stay in
        for t in sorted((Path(rest[0]) / "drawn").glob("*/take.json")):
            row = load(t)
            for name, path in load(t.parent / "anchors.json").items(): mine.setdefault(name, {}).update({str(int(f) + row["first"] + i): xy for f, xy in path.items() for i in range(row["on"]) if int(f) + i < row["length"]})
        save(Path(rest[0]) / "anchors.json", {**merged, **mine}); print(len(mine), "points from the drawings,", len(set(merged) - set(mine)), "from the renderer"); return 0
    if cmd == "keep":
        folder, kind, name = rest; path = shared(folder); lib = load(path) if path.exists() else {}; found = load(Path(folder) / "new.json").get(kind, {}).get(name) or sys.exit(f"new.json has no {kind}.{name}"); lib.setdefault(kind, {})[name] = found; save(path, lib); print(f"{name} is in {path}"); return 0
    return 0

if __name__ == "__main__":
    sys.path.insert(0, str(HERE)); sys.exit(main())
