"""Small helpers for drawing in vector: ornament, signs, maps and textures for the sets. Returns SVG text, and png() turns it into a picture.

  from vector import *
  png("art/frieze.png", 2048, 256, box(0, 0, 2048, 256, "#2F5E8C") + row(lotus, 24, 85, 128))

png() uses rsvg-convert, resvg (pip install resvg_py), Inkscape (the workspace has it in Tools) or Chromium, whichever it finds first.
"""
import glob, math, os, random, shutil, subprocess, tempfile
from math import cos, pi, sin
from pathlib import Path


def path(d, fill="#000", line="none", w=1, o=1, more=""): return f'<path d="{d}" fill="{fill}" stroke="{line}" stroke-width="{w}" opacity="{o}" {more}/>'
def line(d, c, w=1, o=1, more=""): return path(d, "none", c, w, o, more)
def oval(x, y, rx, ry, fill="#000", o=1, line="none", w=1): return f'<ellipse cx="{x:.2f}" cy="{y:.2f}" rx="{rx:.2f}" ry="{ry:.2f}" fill="{fill}" stroke="{line}" stroke-width="{w}" opacity="{o}"/>'
def box(x, y, w, h, fill, o=1, r=0): return f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="{r}" fill="{fill}" opacity="{o}"/>'
def poly(pts, fill, line="none", w=1, o=1): return path("M" + " ".join(f"{x:.2f},{y:.2f}" for x, y in pts) + "Z", fill, line, w, o)
def group(s, move="", o=1): return f'<g transform="{move}" opacity="{o}">{s}</g>'
def put(s, x, y, size=1, turn=0, flip=False, o=1): return group(s, f"translate({x:.3f} {y:.3f}) rotate({turn:.3f}) scale({-size if flip else size:.4f} {size:.4f})", o)
def row(make, n, step, y, x=0, size=1, **k): return "".join(put(make(**k) if callable(make) else make, x + step * (i + .5), y, size) for i in range(n))
def blend(name, stops, way="0 0 0 1"):
    """A gradient. stops are colours, or (place, colour, opacity). way is x1 y1 x2 y2, or 'round'."""
    s = "".join(f'<stop offset="{(i / (len(stops) - 1)) if isinstance(v, str) else v[0]:.4f}" stop-color="{v if isinstance(v, str) else v[1]}" stop-opacity="{1 if isinstance(v, str) or len(v) < 3 else v[2]}"/>' for i, v in enumerate(stops))
    if way == "round": return f'<radialGradient id="{name}">{s}</radialGradient>'
    a, b, c, d = way.split(); return f'<linearGradient id="{name}" x1="{a}" y1="{b}" x2="{c}" y2="{d}">{s}</linearGradient>'
def use(name): return f"url(#{name})"
def rough(d, seed=1, amount=1.2):
    """The same path, drawn by a hand: every number moves a little."""
    r = random.Random(seed); return " ".join(t if t.isalpha() else f"{float(t) + r.uniform(-amount, amount):.2f}" for t in __import__("re").findall(r"[A-Za-z]|-?\d+\.?\d*", d))

def svg(w, h, art, defs="", view=None): return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="{view or f"0 0 {w} {h}"}" stroke-linejoin="round" stroke-linecap="round"><defs>{defs}</defs>{art}</svg>'

def painter():
    """The first SVG renderer on this computer."""
    if shutil.which("rsvg-convert"): return "rsvg", shutil.which("rsvg-convert")
    try: import resvg_py; return "resvg", resvg_py
    except ImportError: pass
    home = os.environ.get("BATATA_HOME", ""); ink = shutil.which("inkscape") or next(iter(glob.glob(os.path.join(home, "Tools", "inkscape", "bin", "inkscape.com"))), None)
    if ink: return "inkscape", ink
    web = next((p for p in (shutil.which("chromium"), shutil.which("google-chrome"), *glob.glob("/opt/pw-browsers/chromium*/chrome-linux*/chrome")) if p), None)
    if web: return "chromium", web
    raise SystemExit("No SVG renderer. Install librsvg (rsvg-convert) or Inkscape, or set BATATA_HOME to the workspace that has Tools/inkscape")

def png(out, w, h, art, defs="", view=None, keep=False):
    out = Path(out); out.parent.mkdir(parents=True, exist_ok=True); text = svg(w, h, art, defs, view); kind, tool = painter()
    if kind == "resvg": out.write_bytes(bytes(tool.svg_to_bytes(svg_string=text, width=w, height=h))); keep and out.with_suffix(".svg").write_text(text, encoding="utf-8"); return out
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "a.svg"; src.write_text(text, encoding="utf-8"); cmd = {"rsvg": [tool, "-w", str(w), "-h", str(h), "--unlimited", str(src), "-o", str(out)], "inkscape": [tool, str(src), "--export-type=png", f"--export-filename={out}", f"--export-width={w}", f"--export-height={h}"], "chromium": [tool, "--headless=new", "--no-sandbox", "--disable-gpu", "--default-background-color=00000000", f"--window-size={w},{h}", f"--screenshot={out}", src.as_uri()]}[kind]
        done = subprocess.run(cmd, capture_output=True, text=True)
        if done.returncode or not out.exists(): raise SystemExit(f"{out.name}: {done.stderr.strip()[-300:]}")
    if keep: out.with_suffix(".svg").write_text(text, encoding="utf-8")
    return out
