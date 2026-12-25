#!/usr/bin/env python3
"""Cuts painted figures free of what is behind them, so a picture can be laid in layers and the camera can move between them.

  python tools/cut.py lift NAME EMPTY [--as LAYER] [--only 0,0.2,0.7,0.8] [--over 10] [--grow 2] [--speck 0.0004]
                                              the quick way, and the first to try. art/plates/NAME is the whole painting and
                                              art/plates/EMPTY is the same painting with nobody in it. Whatever differs becomes
                                              art/layers/LAYER.png (LAYER is NAME when left out): the people, what they carry and
                                              the shadows they throw. --only keeps one part of the picture, as left, top, width
                                              and height, so two people can become two layers. --over is how different a spot
                                              has to be to count; raise it when the ground comes along, lower it when a figure
                                              has holes. --grow widens the edge by so many pixels
  python tools/cut.py key NAME... [--colour FF00FF] [--trim 1] [--foot 0.08]
                                              art/plates/NAME.jpg or .png, painted on one flat colour, becomes art/layers/NAME.png:
                                              see-through where the colour was. --foot fades out the lowest part of a figure that
                                              ends in a straight cut, over that share of the picture's height

For lift, ask the painter for the whole scene first. Then, in the same chat, ask for «exactly the same picture, same camera,
with no people in it: paint what is behind them». The two then agree everywhere but on the people, and no slow cut-out
picture is needed. A second pose is one more request («the same picture, but now he lowers his hand») lifted against the
same empty picture.
For key, ask for the figure «on one flat, even, pure magenta colour (#FF00FF), with no shading, no shadow and no texture».
Nothing in a night scene is magenta, so skin, cloth, fire and moonlight all survive. The edge keeps its softness, and the
colour the ground spilled on it is taken out again. Use it for a thing that has to stand alone, with no scene behind it.
Look at the result with look.py sheet: see-through shows as grey. Needs NumPy and OpenCV.
"""
import sys
from pathlib import Path
import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mend import place


def option(args, name, default):
    """Take «--name value» out of the arguments."""
    if name not in args: return default
    at = args.index(name); value = args[at + 1]; del args[at:at + 2]; return type(default)(value)

def find(name):
    """The painting called NAME, whichever way it was saved."""
    for e in (".png", ".jpg"):
        if place(f"art/plates/{name}{e}").is_file(): return place(f"art/plates/{name}{e}")
    raise ValueError(f"there's no art/plates/{name}.png or .jpg")

def key(pic, colour="FF00FF", trim=1.0, foot=0.0):
    """A picture on a flat ground as a picture with a see-through ground. How much of a pixel is ground is read from how far
    the ground's strong channels stand above its weak one, which for magenta is min(red, blue) - green. foot lets the lowest
    part of the figure fade out, for one the painter cut off at the waist or the knees."""
    x = pic[..., :3].astype("f4"); k = np.array([int(colour[i:i + 2], 16) for i in (4, 2, 0)], "f4"); strong = [i for i in range(3) if k[i] > 127]; weak = [i for i in range(3) if k[i] <= 127]
    if not strong or not weak: raise ValueError("the ground has to be a colour with one or two strong channels, such as FF00FF or 00FF00")
    how = lambda v: v[..., strong].min(-1) - v[..., weak].max(-1); m = how(x); ground = m > .55 * float(how(k[None, None])[0, 0])
    if ground.mean() < .02: raise ValueError("less than a fiftieth of this picture is the flat colour. Was it painted on it?")
    k = np.median(x[ground], 0); full = float(np.median(m[ground])); a = np.clip((1 - np.clip(m / full, 0, 1) - .06) / .88, 0, 1).astype("f4")
    if trim > 0: a = np.minimum(a, cv2.GaussianBlur(cv2.erode(a, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)), iterations=max(1, round(trim))), (0, 0), .7))
    f = np.clip((x - (1 - a[..., None]) * k) / np.maximum(a[..., None], .08), 0, 255)                              # the figure's own colour, with the ground taken out of the mix
    near = np.clip(1 - cv2.distanceTransform((a > .98).astype("u1"), cv2.DIST_L2, 3) / 5, 0, 1); spill = np.clip(how(f) - 6, 0, None) * near
    for i in strong: f[..., i] -= spill                                                                             # what the ground still tints, close to the edge only
    if foot > 0 and (a > .5).any(): low = np.nonzero((a > .5).any(1))[0].max(); a = a * np.clip((low - np.arange(a.shape[0], dtype="f4")) / (foot * a.shape[0]), 0, 1)[:, None]
    f[a <= 0] = 0
    return np.dstack([np.clip(f, 0, 255), a * 255]).astype("u1")

def lift(pic, empty, over=10.0, grow=2, speck=0.0004, only=None):
    """What is in pic and not in empty, as a picture with a see-through ground. The two are compared by colour, a little
    blurred so the grain of two paintings of the same wall doesn't count. A spot belongs to a figure when it differs a lot,
    or differs somewhat and touches one that differs a lot. Holes inside a figure are closed and loose specks dropped.
    Returns the layer, how far empty had to be moved to lie on pic, and how much the two differ where nobody stands."""
    h, w = pic.shape[:2]; x = pic[..., :3]
    if empty.shape[:2] != (h, w): empty = cv2.resize(empty, (w, h), interpolation=cv2.INTER_AREA)
    grey = lambda p: cv2.cvtColor(p[..., :3], cv2.COLOR_BGR2GRAY).astype("f4")
    (dx, dy), _ = cv2.phaseCorrelate(grey(x), grey(empty)); moved = (round(float(dx), 2), round(float(dy), 2))
    if .3 < max(abs(dx), abs(dy)) < .02 * w: empty = cv2.warpAffine(empty, np.array([[1, 0, -dx], [0, 1, -dy]], "f4"), (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    lab = lambda p: cv2.cvtColor(cv2.GaussianBlur(p[..., :3], (0, 0), max(1.0, w / 900)), cv2.COLOR_BGR2LAB).astype("f4")
    d = np.sqrt(((lab(x) - lab(empty)) ** 2).sum(2)); rest = float(np.median(d))
    weak, strong = (d > over).astype("u1"), d > 2 * over
    n, marks = cv2.connectedComponents(weak, connectivity=8); keep = np.zeros(n, bool); keep[np.unique(marks[strong])] = True; keep[0] = False; m = keep[marks].astype("u1")
    r = max(3, round(w / 130)) | 1; m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (r, r)))
    n, marks, stats, _ = cv2.connectedComponentsWithStats(1 - m, connectivity=4); hole = stats[:, cv2.CC_STAT_AREA] < .002 * h * w                              # a small gap the outside can't reach is inside a figure
    hole[np.unique(np.concatenate([marks[0], marks[-1], marks[:, 0], marks[:, -1]]))] = False; hole[0] = False; m = np.maximum(m, hole[marks].astype("u1"))
    n, marks, stats, _ = cv2.connectedComponentsWithStats(m, connectivity=8); big = stats[:, cv2.CC_STAT_AREA] >= speck * h * w; big[0] = False; m = big[marks].astype("u1")
    if only: l, t, bw, bh = only; box = np.zeros_like(m); box[round(t * h):round((t + bh) * h), round(l * w):round((l + bw) * w)] = 1; m *= box
    if grow > 0: m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * round(grow) + 1,) * 2))
    a = cv2.GaussianBlur(m.astype("f4"), (0, 0), 1.1); f = x.astype("f4"); f[a <= 0] = 0
    return np.dstack([f, a * 255]).astype("u1"), moved, rest

def main():
    args = sys.argv[1:]
    if len(args) < 2 or args[0] not in ("key", "lift"): print(__doc__); return 2
    job, args = args[0], args[1:]; done = 0
    read = lambda src: cv2.imdecode(np.frombuffer(src.read_bytes(), "u1"), cv2.IMREAD_COLOR)
    try:
        if job == "lift":
            layer, only, over, grow, speck = option(args, "--as", ""), option(args, "--only", ""), option(args, "--over", 10.0), option(args, "--grow", 2), option(args, "--speck", 0.0004)
            if len(args) != 2: raise ValueError("lift takes two names: the whole painting, then the same painting with nobody in it")
            only = [float(v) for v in only.split(",")] if only else None
            if only and len(only) != 4: raise ValueError("--only takes four numbers: left, top, width and height, as parts of the picture")
            pic, empty = read(find(args[0])), read(find(args[1]))
            if pic is None or empty is None: raise ValueError("one of the two isn't a picture that can be opened")
            cut, moved, rest = lift(pic, empty, over, grow, speck, only); a = cut[..., 3]; ys, xs = np.nonzero(a > 127); h, w = a.shape
            if not len(xs): raise ValueError(f"{args[0]} and {args[1]} show the same thing: nothing differs enough. Try a lower --over")
            name = layer or args[0]; out = place(f"art/layers/{name}.png"); out.parent.mkdir(parents=True, exist_ok=True); cv2.imencode(".png", cut)[1].tofile(str(out))
            print(f"art/layers/{name}.png  {w} x {h}. The figures cover {100 * (a > 127).mean():.0f}% of it, from {xs.min() / w:.2f},{ys.min() / h:.2f} to {xs.max() / w:.2f},{ys.max() / h:.2f}")
            if max(abs(moved[0]), abs(moved[1])) >= .02 * w: print(f"  Warning: {args[1]} lies {moved[0]}, {moved[1]} pixels off {args[0]}. That's too far to mend: ask for the empty picture again, as the same picture")
            elif max(abs(moved[0]), abs(moved[1])) > .3: print(f"  {args[1]} lay {moved[0]}, {moved[1]} pixels off and was moved onto {args[0]}")
            if rest > 7: print(f"  Warning: where nobody stands the two still differ by {rest:.0f}, and 3 is usual. They may not be the same painting: look at the layer")
            if (a > 127).mean() > .6: print("  Warning: more than half of the picture came along. Raise --over, or ask for the empty picture again")
            return 0
        colour, trim, foot = option(args, "--colour", "FF00FF").lstrip("#"), option(args, "--trim", 1.0), option(args, "--foot", 0.0)
        for name in args:
            src = find(name); pic = cv2.imdecode(np.frombuffer(src.read_bytes(), "u1"), cv2.IMREAD_COLOR)
            if pic is None: raise ValueError(f"{src.name} isn't a picture that can be opened")
            cut = key(pic, colour, trim, foot); a = cut[..., 3]; ys, xs = np.nonzero(a > 127); h, w = a.shape
            if not len(xs): raise ValueError(f"{name}: nothing is left once the flat colour is gone")
            out = place(f"art/layers/{name}.png"); out.parent.mkdir(parents=True, exist_ok=True); cv2.imencode(".png", cut)[1].tofile(str(out))
            done += 1; print(f"art/layers/{name}.png  {w} x {h}. The figure covers {100 * (a > 127).mean():.0f}% of it, from {xs.min() / w:.2f},{ys.min() / h:.2f} to {xs.max() / w:.2f},{ys.max() / h:.2f}")
    except (ValueError, OSError, IndexError) as err: print(f"{err}" if done else f"Nothing was cut. {err}"); return 1
    return 0

if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr): stream.reconfigure(encoding="utf-8")
    sys.exit(main())
