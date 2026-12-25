#!/usr/bin/env python3
"""The paintings. A key frame from the drawing desk goes to a painter with the cast's model sheets and comes back as a plate.

  python tools/plates.py status  FOLDER [SHOT...]     every key frame: to paint, to line up, ready, or paint again
  python tools/plates.py tickets FOLDER [SHOT...]     what a painter needs for each key that isn't ready: art/tickets/KEY.md
  python tools/plates.py queue   FOLDER [SHOT...] [--most 12] [--model Klein] [--account secondary] [--seed 11] [--again]
                                                      the same tickets as picture jobs in the job tray (Cloudflare, free allowance)
  python tools/plates.py sheets  FOLDER [WHO...] [--queue]
                                                      a model sheet for each person, so a face stays the same in every shot
  python tools/plates.py hand    FOLDER PICTURE...    the pictures on the clipboard, so one paste hands them to a painter in a browser
  python tools/plates.py bring   FOLDER NAME          the newest picture that the browser saved becomes art/plates/NAME.png
  python tools/plates.py enlarge FOLDER PICTURE... [--times 2] [--with realesr-animevideov3]
                                                      a picture made larger and cleaner, into art/enlarged (needs Real-ESRGAN: fetch.py)

Any painter can do a ticket: the job tray, an agent with a browser, a person in Krita. A ticket names the pictures to hand
over, the words to say and the file to save. The newest plate of a key wins: scribe-0.png, then scribe-0-b.png and so on.
keys.json beside the record puts another one in charge: {"scribe-0": "scribe-0-b.png"}.

The words are in paint.json beside the record:
  {"style": "how every picture is painted",
   "sheet": "how a model sheet is drawn. {who} is replaced by the person's words",
   "cast": {"scribe": "words for his model sheet"},
   "sheets": {"scribe": "art/plates/sheet-scribe-a.png"},
   "people": {"scribe": "the scribe"},                what he is called when his sheet is handed over
   "shots": {"scribe": "what this picture shows", "write-1": "a key of its own"},
   "go_on": "what to say when a key goes on from the paintings before it"}

The order of work: draw the keys (studio.py take --keys), stand.py keys, paint the first key of each shot, repaint.py,
then studio.py again and stand.py keys once more: every other key now has a picture to go on from (art/keys/KEY-from.png),
the first painting carried on to its moment. Paint those, repaint.py, and draw for real.
Standard library only.
"""
import argparse, datetime, hashlib, json, os, re, sys
from pathlib import Path

SIZE, SHEET = [1008, 1792], [1536, 1024]
MOST = 2000                                                         # letters a picture job may carry
NTH = ["second", "third", "fourth"]
GO_ON = "The first image is a frame of a hand-painted animated film that is nearly finished. Some parts of it are still flat and unpainted. Finish it: paint those parts in exactly the same brushwork, lines, colours and light as the rest, and leave everything that is already painted as it is. The second image is the drawing of this same frame: take the place, the pose, the hands and the expression of every person from it. No text, no border."


def load(p): return json.loads(Path(p).read_text(encoding="utf-8-sig"))
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def keys(folder, shots=()):
    """Every key frame that the camera stand made ready for paint: (name, shot, picture)."""
    found = [(p.stem, p.stem.rsplit("-", 1)[0], p) for p in sorted((folder / "art" / "keys").glob("*-[0-9].png"))]
    return [k for k in found if not shots or k[1] in shots or k[0] in shots]

def plates(folder, key):
    """The paintings of one key, oldest first. keys.json can put one of them in charge."""
    own = load(folder / "keys.json") if (folder / "keys.json").exists() else {}
    if key in own: return [p for p in [folder / "art" / "plates" / own[key]] if p.is_file()]
    return sorted((p for p in (folder / "art" / "plates").glob(f"{key}*.png") if re.fullmatch(re.escape(key) + r"(-[a-z])?", p.stem)), key=lambda p: p.stat().st_mtime)

def state(folder, key):
    """Where one key stands, and a few words about it."""
    got = plates(folder, key); note = folder / "art" / "aligned" / f"{key}.json"
    if not got: return "to paint", ""
    if not note.exists(): return "to line up", got[-1].name
    n = load(note)
    if n.get("plate_sha256") != sha(got[-1]) or n.get("key_sha256") != sha(folder / "art" / "keys" / f"{key}.png"): return "to line up", f"{got[-1].name}: the key or the plate changed since it was lined up"
    return ("ready" if n.get("ok") else "paint again"), f"{got[-1].name}: {n.get('mid')} px off in the middle, {n.get('most')} at worst after bending it {n.get('moved')} px"

def people_of(folder, shot):
    take = folder / "takes" / f"{shot}.json"
    return list(dict.fromkeys(p["who"] for p in load(take).get("people", []))) if take.exists() else []

def words(folder, key, shot, paint):
    """What to say to the painter, and the pictures that go with the words. The key is always the first picture."""
    who = [w for w in people_of(folder, shot) if (folder / paint.get("sheets", {}).get(w, "-")).is_file()][:3]
    cast = " ".join(f"The {NTH[i]} image is the model sheet of {paint.get('people', {}).get(w, w)}: give this person exactly that face, hair and clothes." for i, w in enumerate(who))
    scene = paint.get("shots", {}).get(key) or paint.get("shots", {}).get(shot, "")
    if (folder / "art" / "keys" / f"{key}-from.png").is_file(): return " ".join(x for x in (paint.get("go_on", GO_ON), paint.get("shots", {}).get(key, "")) if x), [f"art/keys/{key}-from.png", f"art/keys/{key}.png"]      # the paintings before this one, carried on to this moment by «studio.py again». The painter only finishes what they never showed, so the people stay who they are
    return " ".join(x for x in (paint["style"], cast, scene) if x), [f"art/keys/{key}.png"] + [paint["sheets"][w] for w in who]

def free(folder, name):
    """A file name in art/plates that nothing has yet: name, then name-b, name-c."""
    for tail in [""] + [f"-{c}" for c in "bcdefghijklmnopqrstuvwxyz"]:
        if not (folder / "art" / "plates" / f"{name}{tail}.png").exists(): return f"{name}{tail}"
    sys.exit(f"{name} has been painted 26 times. Clear art/plates first")

def tray(folder):
    """The job tray's todo folder, and this record's name in it."""
    home = Path(os.environ["BATATA_STORIES"]) if os.environ.get("BATATA_STORIES") else next((p for p in folder.parents if (p / "ledger.json").exists()), None)
    if not home: sys.exit("The stories folder wasn't found. Set BATATA_STORIES to it")
    todo = home / "_jobs" / "todo"; todo.mkdir(parents=True, exist_ok=True); return todo, folder.relative_to(home.resolve()).as_posix()

def drop(folder, jobs):
    todo, record = tray(folder); stamp = f"{datetime.datetime.now():%m%d-%H%M%S}"
    for n, job in enumerate(jobs): (todo / f"{stamp}-{n:02d}-image-{job['name']}.json").write_text(json.dumps({"job": "image", "record": record, **job}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")

def enlarge(picture, out, times=2, model="realesr-animevideov3"):
    """The picture made larger and cleaner by Real-ESRGAN. None when that program was never fetched to this computer."""
    import subprocess
    sys.path.insert(0, str(Path(__file__).resolve().parent)); import fetch
    program = fetch.where("realesrgan")
    if not program: return None
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    done = subprocess.run([program, "-i", str(picture), "-o", str(out), "-n", model, "-s", str(times), "-f", "png"], cwd=str(Path(program).parent), capture_output=True, text=True, errors="replace")
    return Path(out) if Path(out).is_file() and Path(out).stat().st_size else sys.exit(f"Real-ESRGAN didn't enlarge {picture}: {(done.stderr or done.stdout)[-300:]}")

def hand(pictures):
    """The pictures on the clipboard as files, so that one paste hands them to a painter in a browser. Windows only."""
    import subprocess
    if os.name != "nt": sys.exit("Handing pictures to the clipboard works on Windows only. Attach them by hand")
    missing = [str(p) for p in pictures if not Path(p).is_file()]
    if missing: sys.exit(f"Not there: {', '.join(missing)}")
    done = subprocess.run(["powershell", "-NoProfile", "-Command", "Set-Clipboard -LiteralPath ($env:BATATA_HAND -split '\\|')"], env={**os.environ, "BATATA_HAND": "|".join(str(p) for p in pictures)}, capture_output=True, text=True, errors="replace")
    if done.returncode: sys.exit(f"The clipboard didn't take them: {(done.stderr or done.stdout)[-300:]}")

def bring(folder, name, source=None, like="Gemini_Generated_Image*", newer=15):
    """The newest picture that a browser painter saved becomes a plate. It is copied, never moved."""
    import shutil, time
    source = Path(source) if source else Path.home() / "Downloads"; target = folder / "art" / "plates" / f"{name}.png"
    if target.exists(): sys.exit(f"{target.name} exists already. Use another name, such as {free(folder, name)}")
    found = sorted((p for p in source.glob(like) if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp") and time.time() - p.stat().st_mtime < newer * 60), key=lambda p: p.stat().st_mtime)
    if not found: sys.exit(f"No picture like {like} from the last {newer} minutes is in {source}")
    target.parent.mkdir(parents=True, exist_ok=True)
    if found[-1].suffix.lower() == ".png": shutil.copyfile(found[-1], target)
    else:
        import cv2, numpy as np
        cv2.imencode(".png", cv2.imdecode(np.frombuffer(found[-1].read_bytes(), np.uint8), cv2.IMREAD_COLOR))[1].tofile(str(target))
    return f"{target.relative_to(folder).as_posix()} from {found[-1].name}"

def waiting(folder, shots, again=False):
    """The keys that still need a painter: (key, shot, words, pictures, name to save under)."""
    paint = load(folder / "paint.json"); out = []
    for key, shot, _ in keys(folder, shots):
        if again or state(folder, key)[0] in ("to paint", "paint again"): text, refs = words(folder, key, shot, paint); out.append((key, shot, text, refs, free(folder, key)))
    return out

def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("command", choices="status tickets queue sheets enlarge hand bring".split()); p.add_argument("folder"); p.add_argument("rest", nargs="*")
    p.add_argument("--from", dest="source", help="bring: the folder a browser saves to. The owner's Downloads folder by itself"); p.add_argument("--like", default="Gemini_Generated_Image*", help="bring: what the saved picture is called"); p.add_argument("--newer", type=int, default=15, help="bring: saved in the last so many minutes")
    p.add_argument("--times", type=int, default=2, choices=(2, 3, 4)); p.add_argument("--with", dest="net", default="realesr-animevideov3", help="enlarge: the Real-ESRGAN model")
    p.add_argument("--most", type=int, default=12, help="how many jobs to leave at once. The free allowance is small"); p.add_argument("--model", default="Klein"); p.add_argument("--account", default="secondary"); p.add_argument("--seed", type=int, default=11)
    p.add_argument("--again", action="store_true", help="also the keys that are painted already"); p.add_argument("--queue", action="store_true", help="sheets: leave the jobs in the tray"); a = p.parse_args(); folder = Path(a.folder).resolve()
    if a.command == "hand": hand([folder / name for name in a.rest]); print(f"{len(a.rest)} pictures are on the clipboard. Paste them into the painter's message box"); return 0
    if a.command == "bring": print(bring(folder, a.rest[0] if a.rest else sys.exit("bring needs the name of the plate, such as scribe-0"), a.source, a.like, a.newer)); return 0
    if a.command == "enlarge":
        for name in a.rest:
            made = enlarge(folder / name, folder / "art" / "enlarged" / f"{Path(name).stem}-{a.net}-x{a.times}.png", a.times, a.net); print(made or "Real-ESRGAN isn't on this computer. fetch.py get realesrgan brings it, if the owner agrees")
        return 0
    if not (folder / "paint.json").exists() and a.command != "status": sys.exit(f"{folder / 'paint.json'} doesn't exist. It holds the words for the painter: see the top of this file")
    if a.command == "status":
        rows = [(key, *state(folder, key)) for key, _, _ in keys(folder, a.rest)]; count = {}
        for key, what, more in rows: count[what] = count.get(what, 0) + 1; print(f"{key:14}{what:12}{more}")
        print(", ".join(f"{n} {what}" for what, n in count.items()) or "no key frames yet. Draw the keys, then: stand.py keys FOLDER SHOT...")
        if count.get("to line up"): print("next: repaint.py FOLDER")
        if count.get("to paint") or count.get("paint again"): print("next: plates.py queue FOLDER, or plates.py tickets FOLDER for another painter")
        return 0
    if a.command == "tickets":
        out = folder / "art" / "tickets"; out.mkdir(parents=True, exist_ok=True); todo = waiting(folder, a.rest, a.again)
        for key, shot, text, refs, name in todo:
            (out / f"{key}.md").write_text(f"# {key}\n\nHand the painter these pictures, in this order:\n\n" + "".join(f"{i}. {r}\n" for i, r in enumerate(refs, 1)) + f"\nSay:\n\n{text}\n\nSave what comes back as art/plates/{name}.png, upright, {SIZE[0]} x {SIZE[1]} or larger in the same shape.\nThen: repaint.py FOLDER {shot}\n", encoding="utf-8", newline="\n"); print(out / f"{key}.md")
        print(f"{len(todo)} tickets" if todo else "nothing waits for a painter"); return 0
    if a.command == "queue":
        todo = waiting(folder, a.rest, a.again); long = [key for key, _, text, _, _ in todo if len(text) > MOST]
        if long: sys.exit(f"The words for {', '.join(long)} are over {MOST} letters. Shorten paint.json")
        drop(folder, [{"name": name, "model": a.model, "size": SIZE, "seed": a.seed, "account": a.account, "ref": refs, "prompt": text} for _, _, text, refs, name in todo[:a.most]])
        print(f"{min(len(todo), a.most)} picture jobs are in the tray" + (f", {len(todo) - a.most} more wait for the next allowance" if len(todo) > a.most else "") if todo else "nothing waits for a painter"); return 0
    paint = load(folder / "paint.json"); cast = {w: t for w, t in paint.get("cast", {}).items() if not a.rest or w in a.rest}; jobs = []
    for who, text in cast.items():
        name = free(folder, f"sheet-{who}"); say = paint["sheet"].replace("{who}", text); jobs.append({"name": name, "model": a.model, "size": SHEET, "seed": 7, "account": a.account, "ref": [], "prompt": say})
        print(f"{who}: art/plates/{name}.png\n  {say}\n")
    if a.queue: drop(folder, jobs[:a.most]); print(f"{min(len(jobs), a.most)} picture jobs are in the tray. Put each good sheet in paint.json under sheets")
    return 0

if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr): stream.reconfigure(encoding="utf-8")
    sys.exit(main())
