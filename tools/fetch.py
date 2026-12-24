#!/usr/bin/env python3
"""Fetches the few outside programs the workflow can use, from the addresses written in library/programs.json and nowhere else.

  python tools/fetch.py list            what there is, what it is for, and whether it is on this computer
  python tools/fetch.py get NAME...     download it, check it and unpack it into the workspace's Tools folder

Every program is one folder: no installer runs and nothing is added to the system. A download is refused when it is larger
than the list allows, when it doesn't come from GitHub's own servers or, once the list knows its sha256, when it differs by
one byte. The first download prints the sha256 to write into the list. The owner decides what is fetched: ask before
leaving a job that does. Other tools ask where(NAME) and carry on without the program when it isn't there.
Standard library only.
"""
import hashlib, json, os, shutil, sys, urllib.request, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIST = HERE.parent / "library" / "programs.json"
SYSTEM = "win32" if sys.platform.startswith("win") else "darwin" if sys.platform == "darwin" else "linux"


def programs(): return json.loads(LIST.read_text(encoding="utf-8"))

def home():
    """The workspace: the folder that holds stories and private. None when this isn't one."""
    for start in (Path(os.environ.get("BATATA_HOME") or "."), *Path.cwd().resolve().parents, *HERE.parents):
        if (start / "stories").exists() and (start / "private").exists(): return start.resolve()
    return None

def where(name):
    """The program itself, or None when it was never fetched to this computer."""
    row, top = programs().get(name), home()
    if not (row and top and (top / "Tools" / name).is_dir()): return None
    found = sorted(p for p in (top / "Tools" / name).rglob("*") if p.is_file() and p.name in (row["program"], row["program"] + ".exe"))
    return str(found[0]) if found else None

def get(name):
    row = programs().get(name) or sys.exit(f"There's no «{name}» in {LIST.name}. There is: {', '.join(programs())}")
    top = home() or sys.exit("The reels workspace wasn't found. Run this from it, or set BATATA_HOME to it")
    url = row["url"][SYSTEM] if isinstance(row["url"], dict) else row["url"]; most = row.get("most_mb", 300) * 2 ** 20; known = (row.get("sha256") or {}).get(SYSTEM)      # one sha256 for each system's file
    if not url.startswith("https://github.com/"): sys.exit(f"{name}: only addresses on https://github.com/ are fetched")
    part = top / "Tools" / "_downloads" / url.rsplit("/", 1)[1]; part.parent.mkdir(parents=True, exist_ok=True); sha, size = hashlib.sha256(), 0
    print(f"{name}: asking {url}", flush=True); new = top / "Tools" / f"{name}.new"; shutil.rmtree(new, ignore_errors=True); final = top / "Tools" / name
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "batata-stories-workflow"}), timeout=60) as r, part.open("wb") as f:
            host = r.url.split("/")[2]; said = int(r.headers.get("Content-Length") or 0)
            if not (r.url.startswith("https://") and (host == "github.com" or host.endswith(".githubusercontent.com"))): raise ValueError(f"the download was sent on to {host}, which isn't GitHub")
            if said > most: raise ValueError(f"{said / 2 ** 20:.0f} MB is more than the {row.get('most_mb', 300)} MB the list allows")
            while chunk := r.read(1 << 20):
                size += len(chunk); sha.update(chunk); f.write(chunk)
                if size > most: raise ValueError(f"it is over the {row.get('most_mb', 300)} MB the list allows")
        if known and known != sha.hexdigest(): raise ValueError(f"this isn't the file the list expects: its sha256 is {sha.hexdigest()}")
        with zipfile.ZipFile(part) as z:
            if any(new.resolve() not in (new / i.filename).resolve().parents for i in z.infolist()): raise ValueError("the archive wants to write outside its own folder")
            z.extractall(new)
    except (ValueError, OSError, zipfile.BadZipFile) as err: part.unlink(missing_ok=True); shutil.rmtree(new, ignore_errors=True); sys.exit(f"{name}: {err}. Nothing was kept")
    shutil.rmtree(final, ignore_errors=True); new.rename(final); part.unlink(); program = where(name)
    if program and SYSTEM != "win32": os.chmod(program, 0o755)
    print(f"{name}: {size / 2 ** 20:.1f} MB, sha256 {sha.hexdigest()}" + (", as the list expects" if known else f"\n  write that sha256 into {LIST.name} under {SYSTEM}, so the next download is checked against it") + f"\n  {program or 'but its program ' + row['program'] + ' is not in the archive'}")
    return 0 if program else 1

def main():
    args = sys.argv[1:]
    if args[:1] == ["list"]:
        for name, row in programs().items(): print(f"{name:12}{'here' if where(name) else 'not here':10}{row['what']}\n{'':22}{row['from']}")
        return 0
    if args[:1] == ["get"] and args[1:]: return int(any([get(n) for n in args[1:]]))
    print(__doc__); return 2

if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr): stream.reconfigure(encoding="utf-8")
    sys.exit(main())
