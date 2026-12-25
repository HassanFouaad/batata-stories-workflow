#!/usr/bin/env python3
"""Looks at files on this computer for an agent that has no shell here. It changes nothing but the sheet it is asked for.

  python tools/look.py find PATTERN PATH... [--any-case]   the lines that match, with their numbers. PATH is a file or a folder
  python tools/look.py lines FILE FROM TO                  those lines of one file
  python tools/look.py tree [FOLDER] [--deep 2]            names, sizes and when each was changed
  python tools/look.py sheet OUT.jpg PICTURE... [--high 480] [--across 4] [--crop 0.3,0.1,0.4,0.3] [--grid]
                                                           many pictures as one small one, each under its name.
                                                           --crop looks closer: left, top, width and height as parts of the picture
                                                           --grid rules every picture in tenths with the numbers at the lines, so a
                                                           spot can be read off as parts of the picture: «the lamp is at 0.82, 0.61».
                                                           stand.json wants exactly those numbers (at, on, about, frame)
  python tools/look.py frames OUT.jpg FILM [--every 1] [--from 0] [--to 0] [--at 2.5,3,3.5] [--high 420] [--across 8] [--crop ...]
                                                           a film as one picture: a frame every so many seconds, each under its
                                                           time. --at names the moments instead. This is how an agent watches a clip

A name is counted from the folder the tool starts in, which for a job is the record's folder. «story:» counts from the
story's own folder and «flow:» from the top of the workflow repository, exactly as in mend.py. What is only read may also
start with «export:», the workspace's exports folder, where the finished films are kept. PATTERN is a regular expression.
A sheet is how to look at twenty drawings for the price of one: ask for it, then open that one file.
find, lines and tree need only the standard library. sheet and frames need NumPy and OpenCV.
"""
import datetime, math, os, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mend import place

TEXT = {".py", ".json", ".md", ".txt", ".ps1", ".cmd", ".svg", ".toml", ".yml", ".yaml", ".gitignore", ".srt", ".csv", ""}
SKIP = {".git", "node_modules", "__pycache__", "drawn", "frames", "retained", ".venv"}
MOST = 400                                                           # lines of answer, so a wide search can't flood the reader
MOST_FRAMES = 120                                                    # frames on one sheet, so each stays big enough to judge


def option(args, name, default):
    """Take «--name value» out of the arguments."""
    if name not in args: return default
    at = args.index(name); value = args[at + 1]; del args[at:at + 2]; return type(default)(value)

def where(name):
    """The real path of a name that is only read. Beside mend's three places it knows «export:», the finished films."""
    if not name.startswith("export:"): return place(name)
    homes = [Path(os.environ["BATATA_HOME"])] if os.environ.get("BATATA_HOME") else [Path.cwd(), *Path.cwd().parents]
    base = next((h / "exports" for h in homes if (h / "exports").is_dir()), None)
    if base is None: raise ValueError(f"{name}: the workspace has no exports folder")
    base = base.resolve(); path = (base / name[7:]).resolve()
    if path != base and base not in path.parents: raise ValueError(f"{name} points outside {base}")
    return path

def files(path):
    if path.is_file(): yield path; return
    for p in sorted(path.rglob("*")):
        if p.is_file() and p.suffix.lower() in TEXT and not SKIP & set(p.relative_to(path).parts) and p.stat().st_size < 2_000_000: yield p

def find(pattern, names, any_case=False):
    rule = re.compile(pattern, re.I if any_case else 0); out = []
    for name in names:
        base = where(name); prefix = name if name.endswith(":") else name.rstrip("/") + "/"
        for path in files(base):
            shown = name if path == base else prefix + path.relative_to(base).as_posix()
            for n, line in enumerate(path.read_text(encoding="utf-8-sig", errors="replace").splitlines(), 1):
                if rule.search(line): out.append(f"{shown}:{n}: {line.strip()[:240]}")
    return out

def lines(name, first, last):
    text = where(name).read_text(encoding="utf-8-sig", errors="replace").splitlines()
    return [f"{n}\t{line}" for n, line in enumerate(text[first - 1:last], first)] + ([f"(the file has {len(text)} lines)"] if last >= len(text) else [])

def tree(name, deep):
    base = where(name); out = []
    def walk(folder, depth):
        for p in sorted(folder.iterdir(), key=lambda p: (p.is_file(), p.name.lower())):
            if p.is_dir():
                inside = sum(1 for _ in p.iterdir()); out.append(f"{'  ' * depth}{p.name}/  ({inside})")
                if depth + 1 < deep and p.name not in SKIP - {"drawn", "retained"}: walk(p, depth + 1)
            else: out.append(f"{'  ' * depth}{p.name}  {p.stat().st_size:,}  {datetime.datetime.fromtimestamp(p.stat().st_mtime):%m-%d %H:%M}")
    walk(base, 0); return out

def cell(raw, label, high, crop=None, grid=False):
    """One picture at the sheet's height, under its label. crop cuts a part out first. See-through shows as grey. grid rules it
    in parts of the whole picture, also when only a part is shown: tenths, or finer when the part is small."""
    import cv2, numpy as np
    if high <= 0: raise ValueError("--high must be positive")
    x, y, w, h = crop or (0, 0, 1, 1)
    if crop:
        if not (0 <= x < x + w <= 1 and 0 <= y < y + h <= 1): raise ValueError("--crop must fit inside the picture")
        H, W = raw.shape[:2]; left, top = round(x * W), round(y * H)
        raw = raw[top:round((y + h) * H), left:round((x + w) * W)]
        if not raw.size: raise ValueError("--crop is smaller than a pixel")
        # Rule the pixels that survived rounding, even on a very small original.
        x, y, w, h = left / W, top / H, raw.shape[1] / W, raw.shape[0] / H
    if raw.dtype != np.uint8: raw = (raw / 257).astype(np.uint8) if raw.dtype == np.uint16 else np.clip(raw * 255, 0, 255).astype(np.uint8)
    if raw.ndim == 2: raw = cv2.cvtColor(raw, cv2.COLOR_GRAY2BGR)
    if raw.shape[2] == 4:
        a = raw[..., 3:].astype(np.float32) / 255; raw = (raw[..., :3] * a + 110 * (1 - a)).astype(np.uint8)
    wide = max(1, round(raw.shape[1] * high / raw.shape[0])); small = cv2.resize(raw, (wide, high), interpolation=cv2.INTER_AREA)
    for across, start, span, size in ((True, x, w, wide), (False, y, h, high)) if grid else ():
        each = .1 if span > .45 else .05 if span > .18 else .02
        for n in range(1, round(1 / each)):
            v = n * each; at = round((v - start) / span * size)
            if not 0 < at < size - 1: continue
            a, b = ((at, 0), (at, high - 1)) if across else ((0, at), (wide - 1, at)); cv2.line(small, a, b, (0, 0, 0), 3, cv2.LINE_AA); cv2.line(small, a, b, (90, 235, 255) if n * each * 10 % 5 < .01 else (235, 235, 235), 1, cv2.LINE_AA)
            text = f"{v:.2f}".rstrip("0").lstrip("0") or "0"; spot = (at + 3, 13) if across else (3, at - 4)
            cv2.putText(small, text, spot, cv2.FONT_HERSHEY_SIMPLEX, .42, (0, 0, 0), 3, cv2.LINE_AA); cv2.putText(small, text, spot, cv2.FONT_HERSHEY_SIMPLEX, .42, (90, 235, 255), 1, cv2.LINE_AA)
    top = np.full((28, wide, 3), 24, np.uint8); cv2.putText(top, label[:max(4, wide // 9)], (6, 20), cv2.FONT_HERSHEY_SIMPLEX, .5, (235, 235, 235), 1, cv2.LINE_AA)
    return np.vstack([top, small])

def pack(out, cells, high, across):
    """The cells in rows, saved as one JPEG. Answers how big the sheet is."""
    import cv2, numpy as np
    rows = [cells[i:i + across] for i in range(0, len(cells), across)]; wide = max(sum(c.shape[1] + 6 for c in row) for row in rows); strips = []
    for row in rows:
        strip = np.full((high + 28, wide, 3), 24, np.uint8); x = 0
        for c in row: strip[:, x:x + c.shape[1]] = c; x += c.shape[1] + 6
        strips.append(strip)
    target = place(out); target.parent.mkdir(parents=True, exist_ok=True)
    ok, data = cv2.imencode(".jpg", np.vstack(strips), [cv2.IMWRITE_JPEG_QUALITY, 86]); data.tofile(str(target))
    return f"{wide} x {len(rows) * (high + 28)}"

def sheet(out, names, high=480, across=4, crop=None, grid=False):
    """One picture of many. Each keeps its shape and sits under its own name. crop cuts the same part out of every one first."""
    import cv2, numpy as np
    cells = []
    for name in names:
        data = np.fromfile(str(where(name)), np.uint8)
        raw = cv2.imdecode(data, cv2.IMREAD_UNCHANGED) if data.size else None
        if raw is None: raise ValueError(f"{name} isn't a picture that can be opened")
        cells.append(cell(raw, Path(name.split(":")[-1]).name, high, crop, grid))
    return [f"{out}: {len(cells)} pictures, {pack(out, cells, high, across)}"]

def frames(out, name, every=1.0, first=0.0, last=0.0, at="", high=420, across=8, crop=None, grid=False):
    """One picture of a film: a frame every so often, each under its time in seconds. A cut, a move or a held pose shows as
    neighbours that differ or don't, which is what an agent without a player can judge."""
    import cv2
    film = cv2.VideoCapture(str(where(name)))
    if not film.isOpened(): raise ValueError(f"{name} isn't a film that can be opened")
    try:
        fps = film.get(cv2.CAP_PROP_FPS) or 24.0; count = int(film.get(cv2.CAP_PROP_FRAME_COUNT)); length = count / fps if count > 0 else 0.0
        if at:
            times = [float(t) for t in at.split(",") if t.strip()]
            if not all(math.isfinite(t * fps) for t in times): raise ValueError("--at needs finite times")
        else:
            if not all(math.isfinite(t) for t in (every, first, last)): raise ValueError("--every, --from and --to need finite times")
            end = min(last, length) if last and length else (last or length)
            if every <= 0 or end <= first: raise ValueError(f"nothing to show between {first:g} and {end:g} seconds. The film is {length:.1f} s long")
            times, t = [], first
            while t < end - 1e-6 and len(times) <= MOST_FRAMES:
                times.append(t); t += every
        if not 1 <= len(times) <= MOST_FRAMES: raise ValueError(f"A sheet holds 1 to {MOST_FRAMES} frames: narrow --from and --to, or raise --every")
        cells = []
        for t in times:
            n = max(0, round(t * fps)); film.set(cv2.CAP_PROP_POS_FRAMES, min(n, count - 1) if count > 0 else n); ok, raw = film.read()
            if ok: cells.append(cell(raw, f"{t:g}s", high, crop, grid))
    finally:
        film.release()
    if not cells: raise ValueError(f"no frame of {name} could be read")
    return [f"{out}: {len(cells)} frames from a film of {length:.1f} s at {fps:g} a second, {pack(out, cells, high, across)}"]

def main():
    args = sys.argv[1:]
    if not args: print(__doc__); return 2
    what, args = args[0], args[1:]
    if what in ("sheet", "frames"): grid = "--grid" in args; args = [a for a in args if a != "--grid"]
    try:
        if what == "find":
            any_case = "--any-case" in args; args = [a for a in args if a != "--any-case"]; out = find(args[0], args[1:] or ["."], any_case)
        elif what == "lines": out = lines(args[0], int(args[1]), int(args[2]))
        elif what == "tree": deep = option(args, "--deep", 2); out = tree(args[0] if args else ".", deep)
        elif what == "sheet":
            high, across, crop = option(args, "--high", 480), option(args, "--across", 4), option(args, "--crop", "")
            out = sheet(args[0], args[1:], high, across, [float(v) for v in crop.split(",")] if crop else None, grid)
        elif what == "frames":
            every, first, last, at = option(args, "--every", 1.0), option(args, "--from", 0.0), option(args, "--to", 0.0), option(args, "--at", "")
            high, across, crop = option(args, "--high", 420), option(args, "--across", 8), option(args, "--crop", "")
            out = frames(args[0], args[1], every, first, last, at, high, across, [float(v) for v in crop.split(",")] if crop else None, grid)
        else: print(__doc__); return 2
    except (ValueError, OSError, IndexError, re.error) as err: print(f"Couldn't look: {err}"); return 1
    print("\n".join(out[:MOST]) + (f"\n... and {len(out) - MOST} more lines. Narrow it down" if len(out) > MOST else "") if out else "nothing found")
    return 0

if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr): stream.reconfigure(encoding="utf-8")
    sys.exit(main())
