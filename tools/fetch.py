#!/usr/bin/env python3
"""Fetches the few outside programs, packs and models the workflow can use, from the addresses in library/programs.json and nowhere else.

  python tools/fetch.py list                          what there is, what it is for, and whether it is on this computer
  python tools/fetch.py get NAME... [--minutes 3]     download it, check it and unpack it. With --minutes it stops in time and says
                                                      how far it got. Ask again and it carries on from there

A program or a model is one folder in the workspace's Tools folder: no installer runs and nothing is added to the system. A pack
for the human generator («into»: «mpfb») is laid into MPFB's own data folder, exactly as its «install asset pack» button does,
and never over a file that is there. Something is refused when it is larger than the list allows, when it comes from anywhere
but GitHub, Hugging Face or the MakeHuman community's own servers, or when it differs by one byte from the sha256 in the list,
or from the one its own server states. The owner decides what is fetched: ask before leaving a job that does.
Other tools ask where(NAME) and carry on without it when it isn't there. Standard library only.
"""
import hashlib, json, os, re, shutil, sys, time, urllib.error, urllib.request, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIST = HERE.parent / "library" / "programs.json"
SYSTEM = "win32" if sys.platform.startswith("win") else "darwin" if sys.platform == "darwin" else "linux"
NAMED = {"User-Agent": "batata-stories-workflow"}


def programs(): return json.loads(LIST.read_text(encoding="utf-8"))

def home():
    """The workspace: the folder that holds stories and private. None when this isn't one."""
    for start in (Path(os.environ.get("BATATA_HOME") or "."), *Path.cwd().resolve().parents, *HERE.parents):
        if (start / "stories").exists() and (start / "private").exists(): return start.resolve()
    return None

def people():
    """Where the human generator keeps its skins, hands and faces, in the newest Blender on this computer. None without MPFB."""
    base = {"win32": Path(os.environ.get("APPDATA") or Path.home()) / "Blender Foundation" / "Blender", "darwin": Path.home() / "Library" / "Application Support" / "Blender", "linux": Path.home() / ".config" / "blender"}[SYSTEM]
    found = sorted((p for p in base.glob("*/extensions/.user/*/mpfb/data") if p.is_dir()), key=lambda p: [int(n) for n in re.findall(r"\d+", p.relative_to(base).parts[0])]); return found[-1] if found else None

def trusted(url):
    host = url.split("/")[2].lower() if url.startswith("https://") else ""
    return host in ("github.com", "api.github.com", "huggingface.co", "files.makehumancommunity.org", "files2.makehumancommunity.org") or host.endswith((".githubusercontent.com", ".huggingface.co", ".hf.co"))

def where(name, file=None):
    """The program itself, or for a pack the thing in it that shows it is there. None when it was never fetched to this computer. file asks for another file of the same row."""
    row, top = programs().get(name), home()
    if not row: return None
    if row.get("into") == "mpfb": data = people(); return str(data / row["program"]) if data and (data / row["program"]).exists() else None
    if not (top and (top / "Tools" / name).is_dir()): return None
    want = file or row["program"]; found = sorted(p for p in (top / "Tools" / name).rglob("*") if p.is_file() and p.name in (want, want + ".exe"))
    return str(found[0]) if found else None


# ------------------------------------------------------------------ what to ask for

class Stay(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a): return None

def stated(url):
    """The sha256 that Hugging Face itself states for a large file, read before the download starts."""
    if not url.startswith("https://huggingface.co/"): return None
    try: head = urllib.request.build_opener(Stay).open(urllib.request.Request(url, headers=NAMED, method="HEAD"), timeout=60).headers
    except urllib.error.HTTPError as err: head = err.headers
    tag = (head.get("X-Linked-ETag") or "").strip('"'); return tag if re.fullmatch(r"[0-9a-f]{64}", tag) else None

def pieces(row):
    """Every file a row stands for: its address, its name and the sha256 it must have, as far as that is known."""
    known = row.get("sha256") or {}
    if "github" in row:                                            # the files of one release, found by what their names end in
        g = row["github"]; assets = json.loads(urllib.request.urlopen(urllib.request.Request(f"https://api.github.com/repos/{g['repo']}/releases/tags/{g['tag']}", headers=NAMED), timeout=60).read())["assets"]; out = []
        for ending in g[SYSTEM]:
            hit = next((a for a in assets if re.search(ending, a["name"])), None)
            if not hit: raise ValueError(f"release {g['tag']} has no file like {ending}. It has: {', '.join(a['name'] for a in assets)}")
            out.append((hit["browser_download_url"], hit["name"], known.get(hit["name"]) or (hit.get("digest") or "").removeprefix("sha256:") or None))
        return out
    if "files" in row: return [(f["url"], f.get("name") or f["url"].rsplit("/", 1)[1], f.get("sha256") or stated(f["url"])) for f in row["files"]]
    url = row["url"][SYSTEM] if isinstance(row["url"], dict) else row["url"]; return [(url, url.rsplit("/", 1)[1], known.get(SYSTEM) or known.get("any"))]


# ------------------------------------------------------------------ getting it

def _span(response, have):
    """First byte, exclusive end of this response and size of the entire file. A server can send just part of the remainder."""
    length = response.headers.get("Content-Length")
    if length is not None:
        if not re.fullmatch(r"[0-9]+", length): raise ValueError("invalid Content-Length")
        length = int(length)
    span = response.headers.get("Content-Range")
    if response.status == 200 and span is None: return 0, length, length  # server may have ignored Range
    if response.status != 206 or not have: raise ValueError(f"unexpected HTTP {response.status} or Content-Range")
    match = re.fullmatch(r"bytes ([0-9]+)-([0-9]+)/([0-9]+)", span or "", re.I)
    if not match: raise ValueError("missing or invalid Content-Range")
    first, last, whole = map(int, match.groups())
    if first != have or not first <= last < whole: raise ValueError("Content-Range doesn't match the requested bytes")
    if length is not None and length != last + 1 - first: raise ValueError("Content-Length disagrees with Content-Range")
    return first, last + 1, whole

def download(url, to, most, until, known=None):
    """One request per call. Keep partial data for next time; a 416 needs independent proof of the existing file's contents."""
    if not trusted(url): raise ValueError(f"{url} isn't on one of the trusted servers")
    if to.exists():
        if not 0 < to.stat().st_size <= most: raise ValueError(f"{to.name} is empty or over the size limit")
        return True
    part = to.with_name(to.name + ".part"); have = part.stat().st_size if part.exists() else 0; began = time.time()
    if have > most:
        part.unlink(); raise ValueError(f"{part.name} was over the size limit and was discarded")
    if until and began >= until: return False
    try: r = urllib.request.urlopen(urllib.request.Request(url, headers={**NAMED, **({"Range": f"bytes={have}-"} if have else {})}), timeout=60)
    except urllib.error.HTTPError as err:
        if err.code != 416 or not have: raise
        with err:
            if not trusted(err.url): raise ValueError("untrusted download redirect")
            size = re.fullmatch(r"bytes \*/([0-9]+)", (err.headers or {}).get("Content-Range", ""), re.I)
        if size and int(size[1]) == have and known and digest(part) == known:
            part.replace(to); return True
        part.unlink(); raise ValueError("HTTP 416: couldn't verify the partial file's size and sha256. Discarded it; ask again to start over")
    with r:
        if not trusted(r.url): raise ValueError(f"the download was sent on to {r.url.split('/')[2]}, which isn't one of the trusted servers")
        at, end, whole = _span(r, have); have = at
        if whole is not None and whole > most: raise ValueError(f"{whole / 2 ** 20:.0f} MB is more than the {most / 2 ** 20:.0f} MB the list allows")
        with part.open("ab" if at else "wb") as f:
            while chunk := r.read(1 << 20):
                if have + len(chunk) > most or (end is not None and have + len(chunk) > end):
                    f.truncate(at); raise ValueError("download exceeds its size limit or declared byte range")
                f.write(chunk); have += len(chunk)
                if have != end and until and time.time() >= until: break  # at the declared end, check for excess bytes
            else:  # Only a clean end of the response can finish a file of unknown length.
                if whole is None: whole = have
    total = "?" if whole is None else f"{whole / 2 ** 20:.0f}"
    print(f"  {to.name}: {have / 2 ** 20:.0f} of {total} MB, {(have - at) / 2 ** 20 / max(.1, time.time() - began):.1f} MB a second", flush=True)
    if whole is None or have < whole: return False
    if not have: raise ValueError("empty download")
    part.replace(to); return True

def digest(path):
    sha = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(1 << 22): sha.update(chunk)
    return sha.hexdigest()

def lay(new, data):
    """A pack's files into the generator's folder. What is there already stays as it is."""
    added = 0
    for p in sorted(new.rglob("*")):
        to = data / p.relative_to(new)
        if p.is_file() and not to.exists(): to.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(p, to); added += 1
    print(f"  {added} files into {data}: " + ", ".join(sorted({'/'.join(p.relative_to(new).parts[:2]) for p in new.rglob('*') if p.is_file()}))[:1200])

def get(name, minutes=0):
    row = programs().get(name) or sys.exit(f"There's no «{name}» in {LIST.name}. There is: {', '.join(programs())}")
    top = home() or sys.exit("The reels workspace wasn't found. Run this from it, or set BATATA_HOME to it"); pack = row.get("into") == "mpfb"; data = people() if pack else None; until = time.time() + minutes * 60 if minutes else 0
    if where(name): print(f"{name} is here already: {where(name)}"); return 0
    if pack and not data: sys.exit(f"{name} belongs to the human generator, and MPFB isn't installed in any Blender here. See direction/drawing.md, Set up")
    hold = top / "Tools" / "_downloads" / name; new, final = top / "Tools" / f"{name}.new", top / "Tools" / name; most = row.get("most_mb", 300) * 2 ** 20; print(f"{name}: from {row['from']}", flush=True)
    try:
        rows = pieces(row); odd = next((url for url, _, _ in rows if not trusted(url)), None)
        if odd: raise ValueError(f"{odd} isn't on github.com, huggingface.co or the MakeHuman community's own servers")      # before anything is made on this computer
        space = shutil.disk_usage(top).free / 2 ** 20; room = row.get("needs_mb", 2 * row.get("most_mb", 300))
        if space < room: raise ValueError(f"it needs {room / 1024:.0f} GB free on this drive, and there is {space / 1024:.0f}")
        hold.mkdir(parents=True, exist_ok=True)
        for url, file, known in rows:
            if not download(url, hold / file, most, until, known): print(f"{name}: not finished. Ask again and it carries on from there"); return 3
        shutil.rmtree(new, ignore_errors=True); new.mkdir()
        for url, file, known in rows:
            sha = digest(hold / file)
            if known and known != sha: (hold / file).unlink(); raise ValueError(f"{file} isn't the file that was promised: its sha256 is {sha}")
            print(f"  {file}: {(hold / file).stat().st_size / 2 ** 20:.1f} MB, sha256 {sha}" + (", as promised" if known else f". Write that into {LIST.name}, so the next download is checked against it"))
            if file.lower().endswith(".zip"):
                with zipfile.ZipFile(hold / file) as z:
                    if any(new.resolve() not in (new / i.filename).resolve().parents for i in z.infolist()): raise ValueError("the archive wants to write outside its own folder")
                    z.extractall(new)
            else: (hold / file).replace(new / file)
    except (ValueError, OSError, zipfile.BadZipFile) as err: shutil.rmtree(new, ignore_errors=True); sys.exit(f"{name}: {err}. Nothing was unpacked")
    if pack: lay(new, data); shutil.rmtree(new, ignore_errors=True)
    else: shutil.rmtree(final, ignore_errors=True); new.rename(final)
    shutil.rmtree(hold, ignore_errors=True); program = where(name)
    if program and not pack and SYSTEM != "win32": os.chmod(program, 0o755)
    print(f"{name}: {program or 'but ' + row['program'] + ' is not in it'}"); return 0 if program else 1

def main():
    args = sys.argv[1:]; minutes = 0
    if "--minutes" in args: at = args.index("--minutes"); minutes = float(args[at + 1]); del args[at:at + 2]
    if args[:1] == ["list"]:
        for name, row in programs().items(): print(f"{name:12}{'here' if where(name) else 'not here':10}{row['what']}\n{'':22}{row['from']}")
        return 0
    if args[:1] == ["get"] and args[1:]: return max(get(n, minutes) for n in args[1:])
    print(__doc__); return 2

if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr): stream.reconfigure(encoding="utf-8")
    sys.exit(main())
