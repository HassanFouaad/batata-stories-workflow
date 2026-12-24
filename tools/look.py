#!/usr/bin/env python3
"""Looks at files on this computer for an agent that has no shell here. It changes nothing but the sheet it is asked for.

  python tools/look.py find PATTERN PATH... [--any-case]   the lines that match, with their numbers. PATH is a file or a folder
  python tools/look.py lines FILE FROM TO                  those lines of one file
  python tools/look.py tree [FOLDER] [--deep 2]            names, sizes and when each was changed
  python tools/look.py sheet OUT.jpg PICTURE... [--high 480] [--across 4] [--crop 0.3,0.1,0.4,0.3]
                                                           many pictures as one small one, each under its name.
                                                           --crop looks closer: left, top, width and height as parts of the picture

A name is counted from the folder the tool starts in, which for a job is the record's folder. «story:» counts from the
story's own folder and «flow:» from the top of the workflow repository, exactly as in mend.py. PATTERN is a regular
expression. A sheet is how to look at twenty drawings for the price of one: ask for it, then open that one file.
find, lines and tree need only the standard library. sheet needs NumPy and OpenCV.
"""
import datetime, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mend import place

TEXT = {".py", ".json", ".md", ".txt", ".ps1", ".cmd", ".svg", ".toml", ".yml", ".yaml", ".gitignore", ""}
SKIP = {".git", "node_modules", "__pycache__", "drawn", "frames", "retained", ".venv"}
MOST = 400                                                           # lines of answer, so a wide search can't flood the reader


def option(args, name, default):
    """Take «--name value» out of the arguments."""
    if name not in args: return default
    at = args.index(name); value = args[at + 1]; del args[at:at + 2]; return type(default)(value)

def files(path):
    if path.is_file(): yield path; return
    for p in sorted(path.rglob("*")):
        if p.is_file() and p.suffix.lower() in TEXT and not SKIP & set(p.relative_to(path).parts) and p.stat().st_size < 2_000_000: yield p

def find(pattern, names, any_case=False):
    rule = re.compile(pattern, re.I if any_case else 0); out = []
    for name in names:
        base = place(name)
        for path in files(base):
            shown = path.name if path == base else f"{name.rstrip('/')}/{path.relative_to(base).as_posix()}"
            for n, line in enumerate(path.read_text(encoding="utf-8-sig", errors="replace").splitlines(), 1):
                if rule.search(line): out.append(f"{shown}:{n}: {line.strip()[:240]}")
    return out

def lines(name, first, last):
    text = place(name).read_text(encoding="utf-8-sig", errors="replace").splitlines()
    return [f"{n}\t{line}" for n, line in enumerate(text[first - 1:last], first)] + ([f"(the file has {len(text)} lines)"] if last >= len(text) else [])

def tree(name, deep):
    base = place(name); out = []
    def walk(folder, depth):
        for p in sorted(folder.iterdir(), key=lambda p: (p.is_file(), p.name.lower())):
            if p.is_dir():
                inside = sum(1 for _ in p.iterdir()); out.append(f"{'  ' * depth}{p.name}/  ({inside})")
                if depth + 1 < deep and p.name not in SKIP - {"drawn", "retained"}: walk(p, depth + 1)
            else: out.append(f"{'  ' * depth}{p.name}  {p.stat().st_size:,}  {datetime.datetime.fromtimestamp(p.stat().st_mtime):%m-%d %H:%M}")
    walk(base, 0); return out

def sheet(out, names, high=480, across=4, crop=None):
    """One picture of many. Each keeps its shape and sits under its own name. crop cuts the same part out of every one first."""
    import cv2, numpy as np
    cells = []
    for name in names:
        raw = cv2.imdecode(np.fromfile(str(place(name)), np.uint8), cv2.IMREAD_UNCHANGED)
        if raw is None: raise ValueError(f"{name} isn't a picture that can be opened")
        if crop: x, y, w, h = crop; H, W = raw.shape[:2]; raw = raw[round(y * H):round((y + h) * H), round(x * W):round((x + w) * W)]
        if raw.dtype != np.uint8: raw = (raw / 257).astype(np.uint8) if raw.dtype == np.uint16 else np.clip(raw * 255, 0, 255).astype(np.uint8)
        if raw.ndim == 2: raw = cv2.cvtColor(raw, cv2.COLOR_GRAY2BGR)
        if raw.shape[2] == 4:
            a = raw[..., 3:].astype(np.float32) / 255; raw = (raw[..., :3] * a + 110 * (1 - a)).astype(np.uint8)   # see-through shows as grey
        wide = max(1, round(raw.shape[1] * high / raw.shape[0])); small = cv2.resize(raw, (wide, high), interpolation=cv2.INTER_AREA)
        label = np.full((28, wide, 3), 24, np.uint8); cv2.putText(label, Path(name.split(":")[-1]).name[:max(4, wide // 9)], (6, 20), cv2.FONT_HERSHEY_SIMPLEX, .5, (235, 235, 235), 1, cv2.LINE_AA)
        cells.append(np.vstack([label, small]))
    rows = [cells[i:i + across] for i in range(0, len(cells), across)]; wide = max(sum(c.shape[1] + 6 for c in row) for row in rows)
    strips = []
    for row in rows:
        strip = np.full((high + 28, wide, 3), 24, np.uint8); x = 0
        for c in row: strip[:, x:x + c.shape[1]] = c; x += c.shape[1] + 6
        strips.append(strip)
    target = place(out); target.parent.mkdir(parents=True, exist_ok=True)
    ok, data = cv2.imencode(".jpg", np.vstack(strips), [cv2.IMWRITE_JPEG_QUALITY, 86]); data.tofile(str(target))
    return [f"{out}: {len(cells)} pictures, {wide} x {len(rows) * (high + 28)}"]

def main():
    args = sys.argv[1:]
    if not args: print(__doc__); return 2
    what, args = args[0], args[1:]
    try:
        if what == "find":
            any_case = "--any-case" in args; args = [a for a in args if a != "--any-case"]; out = find(args[0], args[1:] or ["."], any_case)
        elif what == "lines": out = lines(args[0], int(args[1]), int(args[2]))
        elif what == "tree": deep = option(args, "--deep", 2); out = tree(args[0] if args else ".", deep)
        elif what == "sheet":
            high, across, crop = option(args, "--high", 480), option(args, "--across", 4), option(args, "--crop", "")
            out = sheet(args[0], args[1:], high, across, [float(v) for v in crop.split(",")] if crop else None)
        else: print(__doc__); return 2
    except (ValueError, OSError, IndexError, re.error) as err: print(f"Couldn't look: {err}"); return 1
    print("\n".join(out[:MOST]) + (f"\n... and {len(out) - MOST} more lines. Narrow it down" if len(out) > MOST else "") if out else "nothing found")
    return 0

if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr): stream.reconfigure(encoding="utf-8")
    sys.exit(main())
