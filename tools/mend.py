#!/usr/bin/env python3
"""Changes files on this computer from a short list of exact replacements. For an agent that has no shell here: it leaves
the list as a small file and a job starts this tool, so no file has to travel anywhere to be edited.

  python tools/mend.py PATCH.json [--dry]

PATCH.json holds one change, or a list of changes that are all made or none:
  {"file": "takes/ask.json", "edits": [{"old": "exact text", "new": "what replaces it"}]}
  {"file": "story:draw/textures.py", "edits": [{"old": "...", "new": "...", "count": 2}]}
  {"file": "flow:tools/stand.py", "text": "the whole new file"}

A name is counted from the folder the tool starts in, which for a job is the record's folder. «story:» counts from the
story's own folder and «flow:» from the top of the workflow repository. Nothing outside those three places is touched.
Every «old» has to be found exactly once, or «count» times, otherwise nothing is written. Python is compiled and JSON is
parsed before anything is saved, so a typing mistake never lands on disk. A file keeps the line ends it had.
For a job, leave PATCH.json in stories/_jobs/patches and give only its name: {"job": "tool", "record": "my-story/reel",
"tool": "mend", "args": ["0007-wider-lens.json"]}. look.py reads with the same names. Standard library only.
"""
import json, os, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def roots():
    """Where the three kinds of name start."""
    here = Path.cwd().resolve()
    story = next((p for p in (here, *here.parents) if (p.parent / "ledger.json").exists()), here)
    return {"": here, "story": story, "flow": HERE.parent}

def place(name, known=None):
    """The real path of a name, or ValueError when it would leave its folder."""
    known = known or roots(); kind, rest = name.split(":", 1) if ":" in name else ("", name)
    if kind not in known: raise ValueError(f"{name}: a name starts with nothing, «story:» or «flow:»")
    base = known[kind].resolve(); path = (base / rest).resolve()
    if path != base and base not in path.parents: raise ValueError(f"{name} points outside {base}")
    return path

def opened(path):
    """A file's text with plain line ends, whether it had Windows line ends, and whether it began with a byte-order mark."""
    raw = path.read_bytes().decode("utf-8"); mark = raw.startswith("\ufeff"); raw = raw[1:] if mark else raw
    return raw.replace("\r\n", "\n"), "\r\n" in raw, mark

def mended(change, known):
    """One file's new contents, checked. Raises ValueError with a plain reason when they can't be made."""
    name = change["file"]; path = place(name, known); windows = mark = False
    if "text" in change: new, note = change["text"], "written whole"
    else:
        if not path.is_file(): raise ValueError(f"{name} doesn't exist")
        new, windows, mark = opened(path)
        for n, edit in enumerate(change.get("edits", []), 1):
            want, found = edit.get("count", 1), new.count(edit["old"])
            if found != want: raise ValueError(f"{name}: edit {n} found its text {found} times, not {want}. It starts: {edit['old'][:80]!r}")
            new = new.replace(edit["old"], edit["new"])
        note = f"{len(change.get('edits', []))} edits"
    try:
        if path.suffix == ".py": compile(new, str(path), "exec")
        if path.suffix == ".json": json.loads(new)
    except (SyntaxError, ValueError) as err: raise ValueError(f"{name}: the result isn't valid {path.suffix[1:]} ({err})")
    return path, (("\ufeff" if mark else "") + (new.replace("\n", "\r\n") if windows else new)).encode("utf-8"), note

def patch(name):
    """Where the list of changes is: in the folder the tool starts in, or by its bare name in the job tray's patches folder."""
    left = Path(os.environ.get("BATATA_STORIES") or ".") / "_jobs" / "patches" / name
    return left if Path(name).name == name and not Path(name).is_file() and left.is_file() else Path(name)

def main():
    names = [a for a in sys.argv[1:] if not a.startswith("--")]; dry = "--dry" in sys.argv
    if len(names) != 1: print(__doc__); return 2
    if not patch(names[0]).is_file(): print(f"Nothing was written. There's no {names[0]} here or in the job tray's patches folder"); return 1
    changes = json.loads(patch(names[0]).read_text(encoding="utf-8-sig")); changes = changes if isinstance(changes, list) else [changes]
    known = roots()
    try:
        if len({c["file"] for c in changes}) != len(changes): raise ValueError("one file appears twice. Put all its edits in one change")
        ready = [mended(c, known) for c in changes]
    except (ValueError, KeyError) as err: print(f"Nothing was written. {err}"); return 1
    for path, data, note in ready:
        if not dry: path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(data)
        print(f"{'would change' if dry else 'changed'} {path.name}: {note}")
    return 0

if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr): stream.reconfigure(encoding="utf-8")
    sys.exit(main())
