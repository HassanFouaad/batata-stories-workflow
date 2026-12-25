#!/usr/bin/env python3
"""Brings pictures that arrived on this computer into a story. A picture made in a browser, by Gemini for example, is saved
by the browser into the Downloads folder, or by the owner into the workspace's inbox folder. An agent has no hands there,
so a job starts this tool and the picture moves to where the film expects it.

  python tools/inbox.py waiting [--minutes 30]         the pictures that arrived lately, oldest first
  python tools/inbox.py take NAME... [--minutes 30]    the newest arrivals become art/plates/NAME.jpg or .png: the last name
                                                       gets the newest picture, the one before it the one before, and so on

Only pictures count: in the inbox any picture, in Downloads only those a painter's page names itself, such as
Gemini_Generated_Image_abc.jpeg. Nothing older than --minutes is touched and nothing is ever written over. Either every
name gets its picture or nothing moves. A picture keeps the bytes it came with. Beside each goes NAME.json: where it came
from, when, its size and its sha256, for the rights row. Needs NumPy and OpenCV. Set BATATA_DOWNLOADS when the browser saves somewhere else.
"""
import datetime, hashlib, json, os, re, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mend import place

KINDS = {".png", ".jpg", ".jpeg", ".webp"}
PAINTERS = ("gemini_generated_image", "generated image", "generated_image")      # how a painter's page names what it saves
NAME = re.compile(r"[a-z0-9][a-z0-9-]{0,60}")


def option(args, name, default):
    """Take «--name value» out of the arguments."""
    if name not in args: return default
    at = args.index(name); value = args[at + 1]; del args[at:at + 2]; return type(default)(value)

def folders():
    """Where pictures arrive: the workspace's inbox, where any picture counts, and the browser's Downloads, where only a painter's do."""
    own = os.environ.get("BATATA_HOME"); starts = [Path(own)] if own else [Path.cwd(), *Path.cwd().parents]
    box = next((p / "inbox" for p in starts if (p / "inbox").is_dir()), None); down = Path(os.environ.get("BATATA_DOWNLOADS") or Path.home() / "Downloads")
    return [(f, anything) for f, anything in ((box, True), (down, False)) if f and f.is_dir()]

def arrived(minutes):
    """The pictures that came in lately, oldest first."""
    since = time.time() - minutes * 60; out = []
    for folder, anything in folders():
        for p in folder.iterdir():
            if p.is_file() and p.suffix.lower() in KINDS and p.stat().st_mtime >= since and (anything or p.name.lower().startswith(PAINTERS)): out.append(p)
    return sorted(out, key=lambda p: (p.stat().st_mtime, p.name))

def waiting(minutes):
    return [f"{p.name}  {p.stat().st_size:,}  {datetime.datetime.fromtimestamp(p.stat().st_mtime):%H:%M:%S}  in {p.parent.name}" for p in arrived(minutes)]

def take(names, minutes):
    """The newest arrivals under the names the film uses, in the order they arrived."""
    import cv2, numpy as np
    if not names or len(set(names)) != len(names): raise ValueError("give each picture one name of its own")
    for n in names:
        if not NAME.fullmatch(n): raise ValueError(f"{n}: a name is small letters, digits and hyphens")
        if any(place(f"art/plates/{n}{e}").exists() for e in (".png", ".jpg", ".json")): raise ValueError(f"art/plates/{n} exists already. Choose a new name")
    found = arrived(minutes)
    if len(found) < len(names): raise ValueError(f"{len(names)} pictures were asked for and {len(found)} arrived in the last {minutes} minutes")
    ready = []
    for n, p in zip(names, found[-len(names):]):
        raw = p.read_bytes(); img = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_UNCHANGED); kind = {".png": ".png", ".jpg": ".jpg", ".jpeg": ".jpg"}.get(p.suffix.lower())
        if img is None or min(img.shape[:2]) < 256: raise ValueError(f"{p.name} isn't a picture a film can use")
        ready.append((n, p, kind or ".png", raw if kind else cv2.imencode(".png", img)[1].tobytes(), img.shape[1], img.shape[0]))      # kept byte for byte: a painting is never packed a second time
    out = []
    for n, p, kind, data, w, h in ready:
        target = place(f"art/plates/{n}{kind}"); target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(data)
        painter = p.name.lower().startswith(PAINTERS)             # a picture somebody laid in the inbox may be anybody's: its licence is for a person to fill in
        note = {"file": f"art/plates/{n}{kind}", "from": "a painter's page in the owner's browser" if painter else "the workspace's inbox folder: write here who made it", "saved_as": p.name, "arrived": datetime.datetime.fromtimestamp(p.stat().st_mtime).astimezone().isoformat(timespec="seconds"), "size": [w, h], "sha256": hashlib.sha256(data).hexdigest(), "licence": "ai-generated" if painter else ""}
        target.with_suffix(".json").write_text(json.dumps(note, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        try: p.unlink(); left = ""
        except OSError: left = "  (the saved copy couldn't be removed: remove it by hand, or it will be taken again)"
        out.append(f"art/plates/{n}{kind}  {w} x {h}  from {p.name}{left}" + ("" if painter else f"  (not from a painter's page: write who made it and its licence in art/plates/{n}.json)"))
    return out

def main():
    args = sys.argv[1:]
    if not args or args[0] not in ("waiting", "take"): print(__doc__); return 2
    what, args = args[0], args[1:]
    try:
        minutes = option(args, "--minutes", 30); out = waiting(minutes) if what == "waiting" else take(args, minutes)
    except (ValueError, OSError, IndexError) as err: print(f"Nothing moved. {err}"); return 1
    print("\n".join(out) if out else f"no picture arrived in the last {minutes} minutes. Looked in: " + ", ".join(str(f) for f, _ in folders()))
    return 0

if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr): stream.reconfigure(encoding="utf-8")
    sys.exit(main())
