#!/usr/bin/env python3
"""The camera stand. It puts the finished drawings of every shot under a sky, adds air, fire, dust and lens light, writes the captions, mixes the sound and makes the film.

  still  FOLDER FRAME... [--out DIR]   finished frames as pictures, to judge the image. A frame can be a cue, such as w12+4
  shot   FOLDER SHOT... [--frames N] [--as NAME] [--sound]
                                       a small film of single shots. --frames shows one longer than the film gives it, to
                                       judge its movement: the words and the sound simply run on. --as names the proof and
                                       --sound lays the film's sound under it
  proofs FOLDER NAME FROM TO [...]     one or more new tests in proofs/, with sound, across cuts. TO is exclusive. Use $end
                                       for the end of the timeline. Give each range a fresh name, without .mp4
  film   FOLDER [OUT.mp4]              everything, in a new file (the next master-NN.mp4 by default)
  mix    FOLDER                        the sound alone
  keys   FOLDER SHOT...                the clean key frames of a shot, ready to be painted over (art/keys)
  alive  FOLDER [SHOT...]              what moves in each painted shot besides the camera. Fewer than three is a still picture
  board  FOLDER                        one frame of every shot, without words, in order on one sheet (proofs/board.jpg): what a
                                       reviewer checks before anything moves. More than 21 shots make board-2.jpg and so on
  card   FOLDER                        opens the critic's card for exactly the paintings the film shows now (drawings-….json)
  anchors FOLDER                       where every measured point lands in the film, for the checker's contacts (anchors.json)
  between FOLDER [SHOT...] [--again]   draws the pictures between two poses of a painted figure, wherever the later pose has
                                       an «over». Needs RIFE (fetch.py get rife). Without them the one pose fades into the other.
                                       Run for the whole film, it also moves the pictures no pose change asks for any more
                                       to art/layers/between/unused

FOLDER holds a reel or one chapter. Its timeline gives the frame size. What each shot gets is written in stand.json beside the record.
A shot with «plates» is a painted one: flat pictures laid one in front of the other under one camera, with the air, the fire
and the dust between them, each at its own depth. Film.layers says how, and direction/painting.md lists every line a shot can
have. «look» in stand.json names a look of library/looks.json, which brings the grade, the dark band under the captions and
the black edges that every film in that look shares.
Needs numpy, OpenCV 5 and FFmpeg. On Windows the words are set by Windows itself, which joins Arabic letters and runs them
from right to left. Elsewhere OpenCV sets them, and only a build with HarfBuzz does that: look at a caption before trusting it.
"""
import argparse, itertools, json, math, os, re, shutil, struct, subprocess, sys, wave
from pathlib import Path
import cv2
import numpy as np

HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import batata
REEL_SIZE = batata.FORMATS["reel"]["size"]
W, H = REEL_SIZE
UP = np.array([0, 0, 1.0])


# ------------------------------------------------------------------ small things

def frame_size(tl):
    """A test can reduce W and H. Keep the timeline's orientation even then."""
    w, h = tl["size"]
    if (W, H) == REEL_SIZE: return w, h
    return (W, H) if (w > h) == (W > H) else (H, W)

def load(p): return json.loads(Path(p).read_text(encoding="utf-8-sig"))
def bgr(h): h = h.lstrip("#"); return np.array([int(h[i:i + 2], 16) for i in (4, 2, 0)], "f4")
def ease(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)
def step(x, a, b): return ease((x - a) / (b - a))
WAYS = {"line": lambda t: t, "soft": lambda t: t * t * (3 - 2 * t), "slow_in": lambda t: 1 - (1 - t) ** 2.2, "slow_out": lambda t: t ** 2.2, "hold": lambda t: float(t >= 1), "over": lambda t: 1 + 2.7 * (t - 1) ** 3 + 1.7 * (t - 1) ** 2}
def merge(a, b):
    if not (isinstance(a, dict) and isinstance(b, dict)): return b
    return {k: merge(a[k], b[k]) if k in a and k in b else b.get(k, a.get(k)) for k in {**a, **b}}

def dressed(spec):
    """A film's stand.json with its look under it. 'look' names one of library/looks.json: the 'stand' part of that look is what
    every film in it starts from, and whatever the film writes itself wins."""
    path = HERE.parent / "library" / "looks.json"
    if not spec.get("look"): return spec
    looks = load(path) if path.is_file() else {}
    if spec["look"] not in looks: sys.exit(f"stand.json asks for the look «{spec['look']}». library/looks.json has: {', '.join(looks) or 'none'}")
    return merge(looks[spec["look"]].get("stand", {}), spec)

def keyed(rows, f, name, default):
    """The value of one thing at a frame. rows: [{'f': frame, name: value, 'ease': how it arrives}]"""
    rows = [r for r in rows if name in r]
    if not rows: return default
    if f <= rows[0]["f"]: return rows[0][name]
    for a, b in zip(rows, rows[1:]):
        if f <= b["f"]: t = WAYS[b.get("ease", "soft")]((f - a["f"]) / max(1, b["f"] - a["f"])); x, y = a[name], b[name]; return [p + (q - p) * t for p, q in zip(x, y)] if isinstance(x, list) else (x + (y - x) * t if isinstance(x, (int, float)) else (x if t < .5 else y))
    return rows[-1][name]

_noise = {}
def clouds(size=1024, seed=1, octaves=5, start=4):
    """Soft noise that tiles, from -1 to 1."""
    key = (size, seed, octaves, start)
    if key not in _noise:
        r, out, amp = np.random.default_rng(seed), np.zeros((size, size), "f4"), 1.0
        for o in range(octaves):
            n = start * 2 ** o; g = r.normal(size=(n, n)).astype("f4"); g = np.pad(g, 2, mode="wrap"); k = size / n; out += amp * cv2.warpAffine(g, np.array([[k, 0, -2 * k], [0, k, -2 * k]], "f4"), (size, size), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); amp *= .5
        _noise[key] = out / np.abs(out).max()
    return _noise[key]

def sample(tex, x, y):
    n = tex.shape[0]; return cv2.remap(np.pad(tex, ((0, 1), (0, 1)), mode="wrap"), np.mod(x, n).astype("f4"), np.mod(y, n).astype("f4"), cv2.INTER_LINEAR)

def hand(f, seed, slow=1.0): t = f / 24 / slow; return sum(math.sin(t * w + seed * p) * a for w, p, a in ((1.1, 1.3, .55), (2.3, 2.1, .3), (4.7, 3.7, .15)))      # an unsteady hand, never random jitter


# ------------------------------------------------------------------ the sky, fixed to the world, so it moves the right way when the camera turns

class View:
    def __init__(self, cam, size):
        self.f = np.array(cam["aim"], "f8"); self.f /= np.linalg.norm(self.f); self.r = np.cross(self.f, UP); self.r /= np.linalg.norm(self.r) + 1e-9; self.u = np.cross(self.r, self.f); self.focal = cam["focal"]; self.w, self.h = size
    def at(self, d):
        d = np.array(d, "f8"); z = d @ self.f; return (self.w / 2 + self.focal * (d @ self.r) / z, self.h / 2 - self.focal * (d @ self.u) / z) if z > 1e-3 else None
    def rays(self, k):
        x = (np.arange(self.w // k) + .5) * k - self.w / 2; y = self.h / 2 - (np.arange(self.h // k) + .5) * k; X, Y = np.meshgrid(x, y); d = self.f * self.focal + X[..., None] * self.r + Y[..., None] * self.u; return d / np.linalg.norm(d, axis=2, keepdims=True)

def hill_line(az, layer):
    """How many degrees a range of hills stands above the horizon in each direction."""
    r = np.random.default_rng(layer.get("seed", 1)); h = np.full(az.shape, float(layer.get("high", 5)))
    for i in range(9): w = layer.get("rough", 1) * (.05 + i * .055); h += layer.get("uneven", 1.4) / (1 + i * .8) * np.sin(az * w * 2 + r.uniform(0, 6.28))
    for a, wide, tall in layer.get("peaks", []): d = np.abs((az - a + 180) % 360 - 180) / wide; h += tall * np.clip(1 - d, 0, 1) ** 1.15
    return h

def sky(view, spec, f):
    k = 2; d = view.rays(k); up = np.degrees(np.arcsin(np.clip(d[..., 2], -1, 1))).astype("f4"); az = np.degrees(np.arctan2(d[..., 0], d[..., 1])).astype("f4"); at = spec.get("heights", [0, 14, 38]); c = np.stack([bgr(spec[n]) for n in ("low", "mid", "top")]); img = np.dstack([np.interp(up, at, c[:, i]) for i in range(3)]).astype("f4"); moon = spec.get("moon"); t = f / 24
    if spec.get("milky"):                                          # a pale band of dust across the sky
        m = spec["milky"]; n = np.array(m.get("pole", [.62, -.35, .7]), "f8"); n /= np.linalg.norm(n); off = np.degrees(np.arcsin(np.clip(d @ n, -1, 1))).astype("f4"); band = np.exp(-(off / m.get("wide", 11)) ** 2) * np.clip(.55 + .8 * sample(clouds(1024, 5), az * 9, up * 9), 0, 1.4) * step(up, 4, 22); img += band[..., None] * bgr(m.get("colour", "#8FB4C8")) * m.get("power", .22)
    if spec.get("stars", 0):
        r = np.random.default_rng(12); n = spec["stars"]; v = r.normal(size=(n * 3, 3)); v /= np.linalg.norm(v, axis=1, keepdims=True); v = v[v[:, 2] > .02][:n]; big = r.uniform(0, 1, len(v)) ** 5; tint = r.uniform(0, 1, len(v)); layer = np.zeros((*img.shape[:2], 3), "f4")
        for i, s in enumerate(v):
            p = view.at(s)
            if p is None or not (0 < p[0] < view.w and 0 < p[1] < view.h): continue
            glow = (.35 + .65 * big[i]) * (.80 + .20 * math.sin(t * (1.5 + 3 * tint[i]) + i)) * min(1, s[2] * 5); q = (int(p[0] / k * 16), int(p[1] / k * 16)); cv2.circle(layer, q, int((.42 + 1.1 * big[i]) * 16), (np.array([255, 246, 232]) * (1 - tint[i] * .2) * glow).tolist(), -1, cv2.LINE_AA, 4)
            if big[i] > .80: cv2.circle(layer, q, int(3.4 * 16), (np.array([255, 235, 205]) * glow * .10).tolist(), -1, cv2.LINE_AA, 4)
        img += layer
    if moon:
        md = np.array(moon["dir"], "f8"); md /= np.linalg.norm(md); ang = np.degrees(np.arccos(np.clip(d @ md, -1, 1))).astype("f4"); size = moon.get("size", 3.4); col = bgr(moon.get("colour", "#FFF4D8")); halo = moon.get("halo", 1.0)
        img += (col * .30 * halo)[None, None] * np.exp(-np.maximum(0, ang - size) / (min(size, 3.4) * 1.1))[..., None] + (bgr(moon.get("haze", "#6FB0C4")) * .30 * halo)[None, None] * np.exp(-np.maximum(0, ang - max(0, size - 3.4)) / (min(size, 3.4) * 5.0))[..., None]
    if spec.get("clouds"):                                         # thin and long, lit from behind near the moon
        m = spec["clouds"]; n = sample(clouds(1024, m.get("seed", 9)), az * m.get("scale", 7) + t * m.get("drift", 5), up * m.get("scale", 7) * 3.6) + .5 * sample(clouds(1024, 4), az * 21 + t * 9, up * 60); a = step(n, m.get("from", .12), m.get("from", .12) + .55) * m.get("thick", .5) * step(up, 1, 9); lit = np.exp(-ang / 15) if moon else 0; cc = bgr(m.get("colour", "#31597A")) + (bgr(m.get("lit", "#CFE3DC")) - bgr(m.get("colour", "#31597A"))) * np.clip(np.asarray(lit)[..., None] * 1.1, 0, 1); img = img * (1 - a[..., None]) + cc * a[..., None]
    img = cv2.resize(img, (view.w, view.h), interpolation=cv2.INTER_CUBIC)
    if moon:                                                       # the disc itself at full size, with its grey seas
        p = view.at(md); R = view.focal * math.tan(math.radians(size))
        if p and -R < p[0] < view.w + R and -R < p[1] < view.h + R:
            x0, x1, y0, y1 = max(0, int(p[0] - R - 3)), min(view.w, int(p[0] + R + 4)), max(0, int(p[1] - R - 3)), min(view.h, int(p[1] + R + 4)); X, Y = np.meshgrid(np.arange(x0, x1) - p[0] + .5, np.arange(y0, y1) - p[1] + .5); X, Y = X / R, Y / R; rad = np.sqrt(X * X + Y * Y); a = np.clip((1 - rad) * R + .5, 0, 1).astype("f4") * moon.get("solid", 1)
            sea = step(sample(clouds(1024, 21, 4, 3), X * 150 + 300, Y * 150 + 420), .02, .42) * .13 + step(sample(clouds(1024, 22, 5, 8), X * 260, Y * 260), .1, .5) * .05; pits = np.zeros_like(rad)
            for i, (cx, cy, cr) in enumerate(((-.35, .42, .16), (.42, -.30, .11), (.12, .62, .08), (-.55, -.18, .09), (.60, .32, .07), (.02, -.62, .10))): e = np.hypot(X - cx, Y - cy) / cr; pits += np.exp(-((e - 1) / .22) ** 2) * .05 * np.where(X - cx + Y - cy > 0, 1, -1) - step(1 - e, 0, .5) * .04
            face = col * np.clip(1.0 - sea + pits - .10 * rad ** 4, 0, 1.05)[..., None]; img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - a[..., None]) + face * a[..., None]
    for n, layer in enumerate(spec.get("hills", [])):
        s = 2; sd = d; line = hill_line(az, layer); deep = line - up; px = view.focal * math.pi / 180 / s; a = np.clip(deep * px / layer.get("blur", 1.4) + .5, 0, 1); rid = sample(clouds(1024, 31 + n), az * 26 + deep * 34, deep * 40 + az * 5); slope = np.gradient(line, axis=1) * 6 + rid * .9; dark, light = bgr(layer["dark"]), bgr(layer["light"]); tone = (step(slope, -.25, -.05) * .5 + step(slope, .25, .5) * .5) * np.clip(1 - deep / max(6, layer.get("high", 5) * 1.3), .12, 1)
        body = dark + (light - dark) * tone[..., None]; body = body + (bgr(layer.get("mist", spec["low"])) - body) * (np.clip(1 - up / max(2, layer.get("high", 5)), 0, 1) ** 1.6 * layer.get("fade", .55))[..., None]; big = cv2.resize(np.dstack([body, a]).astype("f4"), (view.w, view.h), interpolation=cv2.INTER_LINEAR); img = img * (1 - big[..., 3:]) + big[..., :3] * big[..., 3:]
    return img


# ------------------------------------------------------------------ air, fire and small flying things

def fire(img, x, y, size, f, seed=1, power=1.0, colour="#FFB648", front=None, broad=1.0):
    """A fire in a bowl: tongues that climb, lean and tear off, a few sparks, and the light round it. x, y is where it burns and size is how high it stands. front says what stands before it. broad makes it wider than it is high, with more tongues, for a basket or a hearth."""
    t = f / 24; flick = 1 + flicker(f, seed); add(img, x, y - size * .45, size * 3.2, bgr(colour) * .20 * power * flick); add(img, x, y - size * .45, size * 1.3, bgr("#FFC27A") * .28 * power * flick)
    x0, x1, y0, y1 = max(0, int(x - size * .75 * broad)), min(img.shape[1], int(x + size * .75 * broad)), max(0, int(y - size * 1.45)), min(img.shape[0], int(y + size * .10))
    if x1 > x0 and y1 > y0:
        X, Y = np.meshgrid((np.arange(x0, x1) + .5 - x) / (size * broad), (y - np.arange(y0, y1) - .5) / size); up = np.clip(Y, 0, 1.4); wind = sample(clouds(1024, 51, 4, 8), X * 90 * broad + seed * 97, up * 150 - t * 330 + seed * 31); curl = sample(clouds(1024, 52, 4, 8), X * 330 * broad + seed * 53, up * 260 - t * 760); lean = X + up * (.07 * math.sin(t * 2.3 + seed) + .30 * wind); wide = .30 * np.clip((Y + .07) / .22, 0, 1) ** .55 * np.clip(1.12 - Y, 0, 1.12) ** .85 + 1e-3; heat = np.clip(1.02 - np.abs(lean) / wide + curl * (.30 + .75 * up) - .34 * up, 0, 1) * (Y > -.07)
        tones = [(0, "#A82E12"), (.16, "#E8611A"), (.42, "#FF9A2E"), (.72, "#FFD06A"), (1.0, "#FFF4CF")]; c = np.dstack([np.interp(heat, [a for a, _ in tones], [bgr(h)[i] for _, h in tones]) for i in range(3)]); steps = sum(step(heat, a - .035, a + .035) for a in (.16, .42, .72)); flat = np.dstack([np.interp(steps, [0, 1, 2, 3], [bgr(h)[i] for h in ("#D9501A", "#FF8A26", "#FFC04F", "#FFF0C0")]) for i in range(3)]); a = step(heat, .03, .13) * min(1, power * 1.2) * (1 if front is None else 1 - front[y0:y1, x0:x1]); part = img[y0:y1, x0:x1]; a = a[..., None]; part[:] = part * (1 - a) + (c * .45 + flat * .55) * (1.02 + .05 * flick) * a
    for i in range(9):                                             # sparks
        q = [(math.sin(i * n + seed * 3.7) * 43758.5) % 1 for n in (12.9, 78.2, 37.7)]; age = (t * (.35 + .3 * q[0]) + q[1]) % 1; sx, sy = x + size * ((q[2] - .5) * .5 + .5 * age * math.sin(t * 1.3 + 6.28 * q[0])), y - size * (.55 + 2.4 * age)
        if front is None or not (0 <= int(sy) < front.shape[0] and 0 <= int(sx) < front.shape[1]) or front[int(sy), int(sx)] < .5: add(img, sx, sy, size * .028 * (1 - age) + 1.6, bgr("#FF9D3D") * 1.2 * (1 - age) ** 1.5 * power)

def flame(img, x, y, size, f, seed=1, power=1.0, colour="#FFB648", front=None):
    """A small oil flame with its light around it. x, y is the wick."""
    t = f / 24; flick = .90 + .10 * math.sin(t * 13 + seed) * math.sin(t * 7.3 + 2 * seed) + .05 * math.sin(t * 29 + seed); lean = .10 * math.sin(t * 3.1 + seed) + .05 * math.sin(t * 8.7 + 2 * seed); h, w = size * (1.0 + .10 * math.sin(t * 11 + seed)), size * .36; add(img, x, y - size * .4, size * 7.0, bgr(colour) * .34 * power * flick); add(img, x, y - size * .4, size * 2.1, bgr("#FFD99A") * .40 * power * flick)
    x0, x1, y0, y1 = max(0, int(x - size)), min(img.shape[1], int(x + size)), max(0, int(y - h * 1.15)), min(img.shape[0], int(y + size * .2))
    if x1 <= x0 or y1 <= y0: return
    X, Y = np.meshgrid(np.arange(x0, x1) + .5 - x, y - np.arange(y0, y1) - .5); v = Y / h; mid = lean * size * np.clip(v, 0, 1) ** 1.6 + .035 * size * np.sin(v * 9 - t * 17) * np.clip(v, 0, 1); wide = w * np.clip(v + .10, 0, 1) ** .55 * np.clip(1 - v, 0, 1) ** .75 * 1.5 + 1e-3; q = np.abs(X - mid) / wide; a = np.clip((1.05 - q) * wide / 1.3, 0, 1) * (v > -.09) * (v < 1); core = np.clip((.60 - q) / .3, 0, 1) * np.clip(1.15 - v * 1.25, 0, 1); col = bgr("#FF8A2B") + (bgr("#FFF3C4") - bgr("#FF8A2B")) * core[..., None]; col = col + (bgr("#5D86C9") - col) * (np.clip(.16 - v, 0, .16) / .16 * .7)[..., None]; a = (a * (.62 + .38 * core) * min(1, power * 1.2) * (1 if front is None else 1 - front[y0:y1, x0:x1]))[..., None]; part = img[y0:y1, x0:x1]; part[:] = part * (1 - a) + col * a

_spot = {}
def add(img, x, y, r, colour):
    """Soft round light, added to what is there."""
    r = max(1.5, float(r)); n = 129
    if n not in _spot: g = np.linspace(-1, 1, n); q = np.sqrt(g[None] ** 2 + g[:, None] ** 2); _spot[n] = (np.clip(1 - q, 0, 1) ** 2.2).astype("f4")
    x0, x1, y0, y1 = int(math.floor(x - r)), int(math.ceil(x + r)), int(math.floor(y - r)), int(math.ceil(y + r)); a0, a1, b0, b1 = max(0, x0), min(img.shape[1], x1), max(0, y0), min(img.shape[0], y1)
    if a1 <= a0 or b1 <= b0: return
    k = (n - 1) / (2 * r); m = np.array([[1 / k, 0, x - r - a0], [0, 1 / k, y - r - b0]], "f4"); img[b0:b1, a0:a1] += cv2.warpAffine(_spot[n], m, (a1 - a0, b1 - b0), flags=cv2.INTER_LINEAR)[..., None] * np.asarray(colour, "f4")

def flicker(f, seed=1):
    """How a fire's light wavers, from about -0.13 to 0.13. The fire, its glow and whatever it lights share it, so they waver together."""
    t = f / 24; return .08 * math.sin(t * 13 + seed) * math.sin(t * 7.3 + 2 * seed) + .05 * math.sin(t * 27 + seed)

def lit(img, x, y, r, gain):
    """Light that falls on what is painted there: the picture itself gets brighter and warmer, with no haze laid over it. gain is how
    much each colour grows at the middle, blue first, such as [0.1, 0.3, 0.5] for firelight."""
    r = max(2.0, float(r)); add(img, x, y, 0, 0)                   # makes the round spot once
    x0, x1, y0, y1 = int(math.floor(x - r)), int(math.ceil(x + r)), int(math.floor(y - r)), int(math.ceil(y + r)); a0, a1, b0, b1 = max(0, x0), min(img.shape[1], x1), max(0, y0), min(img.shape[0], y1)
    if a1 <= a0 or b1 <= b0: return
    k = 128 / (2 * r); m = np.array([[1 / k, 0, x - r - a0], [0, 1 / k, y - r - b0]], "f4"); img[b0:b1, a0:a1] *= 1 + cv2.warpAffine(_spot[129], m, (a1 - a0, b1 - b0), flags=cv2.INTER_LINEAR)[..., None] * np.asarray(gain, "f4")

def own(m, p, f, w, h):
    """A painted layer's own movement, under the camera's. 'go' is rows of when, shift, size and turn; shift is in parts of the
    picture. 'bob' is the rise and fall of a walk, 'sway' a slow turn to and fro, 'breathe' a slow swell. Everything turns and
    grows about 'about', a spot on the picture: left out, the middle of its lower edge, where feet stand."""
    if not any(k in p for k in ("go", "bob", "sway", "breathe")): return m
    rows = p.get("go", []); dx, dy = keyed(rows, f, "shift", [0, 0]); size, turn = keyed(rows, f, "size", 1.0), keyed(rows, f, "turn", 0.0); ax, ay = p.get("about", [.5, 1.0]); wave = lambda b, n: math.sin(2 * math.pi * f / b.get("every", n) + b.get("seed", 0))
    if "bob" in p: dy -= p["bob"].get("high", .004) * abs(wave(p["bob"], 24))      # 'every' is one step and the next: two rises
    if "sway" in p: turn += p["sway"].get("turn", .4) * wave(p["sway"], 80); dx += p["sway"].get("shift", 0) * wave(p["sway"], 80)
    if "breathe" in p: size *= 1 + p["breathe"].get("size", .006) * wave(p["breathe"], 84)
    c, sn = math.cos(math.radians(turn)) * size, math.sin(math.radians(turn)) * size; ax, ay = ax * w, ay * h
    return (np.vstack([m, [0, 0, 1]]) @ np.array([[c, -sn, ax - c * ax + sn * ay + dx * w], [sn, c, ay - sn * ax - c * ay + dy * h], [0, 0, 1]]))[:2].astype("f4")

def stirred(pic, spots, f, kept):
    """A painting whose soft round spots move by themselves: a chest that breathes, a head that turns or lifts, a hand, a cloth.
    Each spot has 'at', its middle as parts of the picture, and 'reach', how far it goes as a part of the picture's width (or two
    numbers: across, and down as a part of the height). Inside it the picture is shifted ('shift', parts of the picture), turned
    ('turn', degrees) and grown ('size', 0.01 is one in a hundred) about the middle, less and less towards the rim, so nothing
    tears. With 'every' it swings to and fro once in that many frames. With 'go' (rows of when, shift, turn, size) it moves once,
    as a pose does. One painting is enough for it: nobody has to be cut out."""
    h, w = pic.shape[:2]; k = 4; hs, ws = -(-h // k), -(-w // k); key = ("grid", h, w)
    if key not in kept: yy, xx = np.mgrid[0:hs, 0:ws].astype("f4"); gy, gx = np.mgrid[0:h, 0:w].astype("f4"); kept[key] = (xx * k, yy * k, gx, gy)
    X, Y, GX, GY = kept[key]; dx, dy = np.zeros((hs, ws), "f4"), np.zeros((hs, ws), "f4")
    for s in spots:
        ax, ay = s["at"][0] * w, s["at"][1] * h; r = s.get("reach", .1); rx, ry = (r[0] * w, r[1] * h) if isinstance(r, list) else (r * w, r * w); rows = s.get("go", [])
        sh, turn, size = keyed(rows, f, "shift", s.get("shift", [0, 0])), keyed(rows, f, "turn", s.get("turn", 0.0)), keyed(rows, f, "size", s.get("size", 0.0))
        if s.get("every"): wave = math.sin(2 * math.pi * f / s["every"] + s.get("seed", 0)); sh, turn, size = [sh[0] * wave, sh[1] * wave], turn * wave, size * wave
        m = np.clip(1 - np.hypot((X - ax) / rx, (Y - ay) / ry), 0, 1); m = m * m * (3 - 2 * m); c, sn = math.cos(math.radians(turn)) * (1 + size), math.sin(math.radians(turn)) * (1 + size); px, py = X - ax, Y - ay
        dx += m * (c * px - sn * py - px + sh[0] * w); dy += m * (sn * px + c * py - py + sh[1] * h)
    if max(float(np.abs(dx).max()), float(np.abs(dy).max())) < .02: return pic
    return cv2.remap(pic, GX - cv2.resize(dx, (w, h), interpolation=cv2.INTER_LINEAR), GY - cv2.resize(dy, (w, h), interpolation=cv2.INTER_LINEAR), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

def torn(h, w, spec):
    """How solid a picture stays towards its borders when it runs out into the dark page: rough, like a dry brush, and gone at the very edge."""
    n = spec.get("soft", .07) * w; yy, xx = np.mgrid[0:h, 0:w].astype("f4"); far = {"l": xx, "r": w - 1 - xx, "t": yy, "b": h - 1 - yy}; d = np.minimum.reduce([far[k] for k in spec.get("sides", "lrtb")]); rough = .6 * sample(clouds(1024, 61, 5, 5), xx * .8, yy * .8) + .4 * sample(clouds(1024, 62, 4, 32), xx * 2.6, yy * 2.6)
    return (step(d / n + rough * .45, .15, .85) * np.clip(d / (n * .2), 0, 1)).astype("f4")

def ready(p, height=None):
    """Ready-made things, each written as one line and laid as several: a fire with its glow, the light it throws on what is painted
    near it, its embers and its smoke; an oil lamp with its glow and its light. at is the foot of the fire or the wick, size is how
    high the fire stands in the film. Everything else in the line (when, until, fade) is handed on."""
    kind = next((k for k in ("fire", "lamp") if k in p), None)
    if not kind: return [p]
    l = p[kind]; at, s, seed, rest = l["at"], l.get("size", 110 if kind == "fire" else 34), l.get("seed", 1), {k: v for k, v in p.items() if k != kind}; keys = {"keys": l["keys"]} if "keys" in l else {}; power = l.get("power", 1)
    if height is None: height = H
    up = lambda part: dict(at, on=[at["on"][0], at["on"][1] - part * s / height]) if isinstance(at, dict) else [at[0], at[1] - part * s / height]
    if kind == "lamp": made = [{"lit": {"at": up(.5), "size": s * 16, "gain": l.get("gain", [.50, .28, .08]), "steady": l.get("steady", 0), "waver": l.get("waver", 1.2), "seed": seed, "power": power, **keys}}, {"flame": {"at": at, "size": s, "kind": "flame", "seed": seed, "power": power, **keys}}]
    else: made = [{"lit": {"at": up(.4), "size": s * 7.5, "gain": l.get("gain", [.55, .30, .10]), "steady": l.get("steady", 0), "waver": l.get("waver", 1.5), "seed": seed, "power": power, **keys}}, {"glow": {"at": up(.4), "size": s * 5.5, "power": .11 * power, "flicker": .65, "colour": "#FF9A3D", "seed": seed + 3, **keys}}, {"flying": {"kind": "smoke", "at": up(1.0), "loop": 96, "wide": s * .35, "size": s * .45, "seed": seed + 11, "power": l.get("smoke", 1)}}, {"flame": {"at": at, "size": s, "seed": seed, "power": power, "wide": l.get("wide", 1.0), **keys}}, {"flying": {"kind": "embers", "at": up(.7), "loop": 72, "count": l.get("embers", 14), "wide": s * .4 * l.get("wide", 1.0), "seed": seed + 5}}]
    return [dict(x, **rest) for x in made if not (kind == "fire" and "flying" in x and x["flying"]["kind"] == "smoke" and not l.get("smoke", 1))]

def alive(q):
    """What moves in a painted shot besides the camera, by name. A painted figure that moves by itself or changes its pose is
    written 'figure: …', and those are the ones that count most: fire and dust alone don't make a person live. The checker
    counts with the same list (batata.moving)."""
    return batata.moving(q)

def between_name(a, b, t):
    """Where the drawn picture lies that is t of the way from pose a to pose b."""
    return f"art/layers/between/{Path(a).stem}~{Path(b).stem}~{round(t * 1000):03d}.png"

def between(folder, wanted, again=False):
    """Draws the pictures between two poses. Both poses are laid on the shot's empty painting, RIFE draws what lies between the
    two, and whatever then differs from the empty painting is lifted off it again as a layer. A part that moves far in one
    step comes out smeared, so give a big move few pictures: it then reads as speed."""
    import tempfile, cut, fetch
    todo = [x for x in wanted if again or not (folder / x["file"]).is_file()]; todo = list({x["file"]: x for x in todo}.values())
    if not todo: print("Every picture between two poses is there already"); return 0
    program = os.environ.get("BATATA_RIFE") or fetch.where("rife")
    if not program: print("RIFE isn't on this computer. fetch.py get rife brings it. Until then the one pose fades into the other"); return 1
    read = lambda n: cv2.imdecode(np.frombuffer((folder / n).read_bytes(), "u1"), cv2.IMREAD_UNCHANGED); save = lambda where, img: cv2.imencode(".png", img)[1].tofile(str(where)); pair = lambda x: (x["from"], x["to"], x["base"])
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        for (a, b, base), rows in itertools.groupby(sorted(todo, key=lambda x: (*pair(x), x["t"])), key=pair):
            back = read(base)[..., :3]; h, w = back.shape[:2]; whole = True
            for n, name in (("a", a), ("b", b)):
                p = read(name); p = cv2.resize(p, (w, h), interpolation=cv2.INTER_AREA) if p.shape[:2] != (h, w) else p; k = p[..., 3:].astype("f4") / 255 if p.shape[2] == 4 else 1.0; whole = whole and p.shape[2] == 3; save(tmp / f"{n}.png", (back * (1 - k) + p[..., :3] * k + .5).astype("u1"))
            for x in rows:
                done = subprocess.run([program, "-0", str(tmp / "a.png"), "-1", str(tmp / "b.png"), "-o", str(tmp / "t.png"), "-m", "rife-v4.6", "-s", f"{x['t']:.3f}"], cwd=str(Path(program).parent), capture_output=True, text=True, errors="replace")
                if done.returncode or not (tmp / "t.png").is_file(): sys.exit(f"RIFE stopped: {done.stderr[-300:]}")
                drawn = cv2.imdecode(np.frombuffer((tmp / "t.png").read_bytes(), "u1"), cv2.IMREAD_COLOR); layer = drawn if whole else cut.lift(drawn, back, over=x["lift"], grow=2)[0]; (tmp / "t.png").unlink(); out = folder / x["file"]; out.parent.mkdir(parents=True, exist_ok=True); save(out, layer); print(x["file"], flush=True)      # two whole paintings need no lifting: what lies between them is a whole painting too
    return 0

def stale(folder, wanted):
    """Pictures between two poses that no pose change asks for any more, because its 'over' or its 'ease' was changed, are moved
    to art/layers/between/unused, so the critic judges only what the film shows. Nothing is deleted."""
    d = Path(folder) / "art" / "layers" / "between"; old = [p for p in sorted(d.glob("*.png")) if p.relative_to(folder).as_posix() not in wanted] if d.is_dir() else []
    for p in old: (d / "unused").mkdir(exist_ok=True); p.replace(d / "unused" / p.name)
    if old: print(f"{len(old)} pictures that no pose change asks for any more were moved to art/layers/between/unused")

def dust(img, spec, f, seed):
    """Motes that hang in the light, some of them out of focus."""
    H, W = img.shape[:2]
    r = np.random.default_rng(seed); n = spec.get("count", 60); t = f / 24; p = r.uniform(0, 1, (n, 6)); c = bgr(spec.get("colour", "#E9F2E2")); wind = spec.get("wind", [14, -5]); x0, y0, x1, y1 = spec.get("box", [0, 0, 1, 1])
    for a, b, z, w, q, v in p:
        z = .4 + z * 1.4; x = ((a + (wind[0] * z * t + 16 * math.sin(t * (.5 + w) + 6.28 * q)) / W) % 1.1) - .05; y = ((b + (wind[1] * z * t + 12 * math.sin(t * (.4 + q) + 6.28 * w)) / H) % 1.1) - .05; size = spec.get("size", 2.6) * z ** 2 * (1 if v < .86 else 4.5); add(img, (x0 + x * (x1 - x0)) * W, (y0 + y * (y1 - y0)) * H, size * 1.9, c * spec.get("power", .5) * (.35 + .65 * w) * (1 if v < .86 else .16) * (.7 + .3 * math.sin(t * 2.2 * (1 + w) + 9 * q)))

def mist(img, spec, f):
    y = np.linspace(0, 1, img.shape[0] // 4, dtype="f4")[:, None]; x = np.arange(img.shape[1] // 4, dtype="f4")[None]; t = f / 24; a, b, c = spec.get("from", .5), spec.get("full", .8), spec.get("to", 1.05); band = step(y, a, b) * (1 - step(y, b + (c - b) * .4, c)) if c < 1.0 else step(y, a, b); X, Y = np.broadcast_arrays(x, y * img.shape[0] / 4); n = sample(clouds(1024, spec.get("seed", 14)), X * 1.5 + t * spec.get("drift", 11), Y * 3.2) * .6 + sample(clouds(1024, 15), X * 2.6 - t * spec.get("drift", 11) * .6, Y * 5) * .4; m = np.clip(band * (.52 + .75 * n), 0, 1) * spec.get("thick", .3); m = cv2.resize(m.astype("f4"), (img.shape[1], img.shape[0]), interpolation=cv2.INTER_LINEAR)[..., None]; img *= 1 - m; img += bgr(spec.get("colour", "#8FBFCB")) * m

def beam(img, spec, f):
    """A shaft of light through dusty air. at is where it enters, to is where it points, in parts of the frame."""
    H, W = img.shape[:2]
    k = 4; h, w = img.shape[0] // k, img.shape[1] // k; X, Y = np.meshgrid((np.arange(w) + .5) / w * W, (np.arange(h) + .5) / h * H); a, b = np.array(spec["at"]) * (W, H), np.array(spec["to"]) * (W, H); d = (b - a) / np.linalg.norm(b - a); along = (X - a[0]) * d[0] + (Y - a[1]) * d[1]; off = -(X - a[0]) * d[1] + (Y - a[1]) * d[0]; far = np.linalg.norm(b - a); wide = spec.get("wide", .12) * W * (1 + spec.get("open", .9) * np.clip(along, 0, None) / far); e = np.clip(1 - np.abs(off) / wide, 0, 1) ** .8 * (along > -40) * np.exp(-np.clip(along, 0, None) / far * spec.get("fall", 1.1)); n = .78 + .30 * sample(clouds(1024, 41), off / wide * 60 + 200, along * .10 + f * .25) + .16 * sample(clouds(1024, 42), X * .5 + f * .5, Y * .5); img += cv2.resize((e * n * spec.get("power", .3)).astype("f4"), (img.shape[1], img.shape[0]), interpolation=cv2.INTER_LINEAR)[..., None] * bgr(spec.get("colour", "#CFE8E0"))

def flying(img, spec, f, where):
    """Things thrown or poured: chips from a chisel, grain, sparks, sand. They follow gravity and are the same every time."""
    r = np.random.default_rng(spec.get("seed", 3)); kind = spec["kind"]; pre = {"chips": (26, 620, 1500, .8, 9, -90, 120), "sparks": (30, 520, 500, .6, 2.6, -90, 120), "grain": (240, 60, 1500, .9, 6, 90, 24), "puff": (14, 60, -30, 1.3, 60, -90, 160), "embers": (22, 60, -70, 2.4, 2.6, -90, 60), "smoke": (34, 46, -24, 3.4, 52, -90, 44)}[kind]; n, fast, pull, life, size, way, spread = (spec.get(k, v) for k, v in zip(("count", "speed", "pull", "life", "size", "way", "spread"), pre)); cols = [bgr(c) for c in spec.get("colours", {"chips": ["#E6D9B4", "#B9AA84", "#8D8468"], "sparks": ["#FFD27A", "#FF9A3D"], "grain": ["#F2C35B", "#D99A35", "#FFE09A"], "puff": ["#C9C0A4"], "embers": ["#FFB347", "#FF7B2E"], "smoke": ["#2A2F3E", "#454A5A", "#5B5148"]}[kind])]
    for start in spec.get("starts", [0]):
        for i in range(n):
            q = r.uniform(0, 1, 8); born = start + (q[0] * spec.get("last", 0) if spec.get("last") else q[0] * (spec.get("loop") or 1.5)); age = ((f - born) % spec["loop"] if spec.get("loop") else f - born) / 24      # with 'loop' every one is born again after that many frames, so a fire never runs out
            if not 0 <= age < life * (.5 + .5 * q[1]): continue
            x, y = where(spec["at"], start if spec.get("fixed", True) else int(born)); x += (q[2] - .5) * spec.get("wide", 8); a = math.radians(way + (q[3] - .5) * spread); v = fast * (.35 + .75 * q[4]); x += math.cos(a) * v * age * (1 - .25 * age) + spec.get("drift", 0) * age * age; y += math.sin(a) * v * age + .5 * pull * age * age; left = 1 - age / (life * (.5 + .5 * q[1])); c = cols[int(q[5] * len(cols)) % len(cols)]
            floor = spec.get("floor");
            if floor and y > floor * img.shape[0]: y = floor * img.shape[0] - abs(math.sin(q[6] * 9 + age * 14)) * 6 * left
            if kind == "puff": add_over(img, x, y, size * (.5 + 1.6 * (1 - left)), c, .22 * left * spec.get("power", 1))
            elif kind == "smoke": add_over(img, x + 14 * math.sin(age * 2.1 + 6.28 * q[6]), y, size * (.45 + 1.9 * (1 - left)), c, .16 * left * min(1, age * 3) * spec.get("power", 1))
            elif kind in ("sparks", "embers"): add(img, x, y, size * 4 * left, c * .35); add(img, x, y, size * 1.4, c * 1.1 * left)
            else:
                turn, s = q[6] * 6.28 + age * 14 * (q[7] - .5), size * (.45 + .8 * q[7]); pts = np.array([[math.cos(turn + b) * s * l + x, math.sin(turn + b) * s * l + y] for b, l in ((0, 1), (1.9, .55 if kind == "grain" else .8), (3.14, 1), (4.6, .5))]); cv2.fillConvexPoly(img, np.round(pts * 16).astype(np.int32), (c * spec.get("light", 1)).tolist(), cv2.LINE_AA, 4)

def add_over(img, x, y, r, colour, a):
    x0, x1, y0, y1 = max(0, int(x - r)), min(img.shape[1], int(x + r)), max(0, int(y - r)), min(img.shape[0], int(y + r))
    if x1 > x0 and y1 > y0: X, Y = np.meshgrid(np.arange(x0, x1) + .5 - x, np.arange(y0, y1) + .5 - y); m = (np.clip(1 - np.sqrt(X * X + Y * Y) / r, 0, 1) ** 1.4 * a)[..., None].astype("f4"); img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - m) + colour * m


# ------------------------------------------------------------------ words

_font = {}
def font(path):
    if path not in _font: _font[path] = cv2.FontFace(str(path))
    return _font[path]

HEAVY = {100: "Thin", 200: "ExtraLight", 300: "Light", 500: "Medium", 600: "SemiBold", 800: "ExtraBold", 900: "Black"}
_gdi = {}
def family(path):
    """The family name inside a font file."""
    raw = Path(path).read_bytes(); at = next(int.from_bytes(raw[20 + 16 * i:24 + 16 * i], "big") for i in range(int.from_bytes(raw[4:6], "big")) if raw[12 + 16 * i:16 + 16 * i] == b"name"); texts = at + int.from_bytes(raw[at + 4:at + 6], "big")
    for i in range(int.from_bytes(raw[at + 2:at + 4], "big")):
        r = raw[at + 6 + 12 * i:at + 18 + 12 * i]; plat, lang, name, size, off = (int.from_bytes(r[a:a + 2], "big") for a in (0, 4, 6, 8, 10))
        if plat == 3 and name == 1: return raw[texts + off:texts + off + size].decode("utf-16-be")
    return Path(path).stem.split("-")[0]

def shaped(text, path, size, weight, pad):
    """One word as Windows sets it: Arabic letters joined and running from right to left, which OpenCV's own text only does when
    it was built with HarfBuzz. Drawn three times too big and brought down, so the edge is smooth. Returns the word in white on
    black with pad pixels of room on every side, where that picture's corner lies from the pen on the baseline, and its width."""
    import ctypes
    from ctypes import wintypes
    g, k, V = ctypes.windll.gdi32, 3, ctypes.c_void_p
    if not _gdi:
        g.CreateCompatibleDC.restype = g.CreateFontW.restype = g.CreateDIBSection.restype = g.SelectObject.restype = V; g.CreateCompatibleDC.argtypes = [V]; g.SelectObject.argtypes = [V, V]; g.DeleteObject.argtypes = [V]; g.CreateFontW.argtypes = [ctypes.c_int] * 5 + [wintypes.DWORD] * 8 + [wintypes.LPCWSTR]; g.CreateDIBSection.argtypes = [V, V, ctypes.c_uint, ctypes.POINTER(V), V, wintypes.DWORD]
        g.GetTextExtentPoint32W.argtypes = [V, wintypes.LPCWSTR, ctypes.c_int, V]; g.GetTextMetricsW.argtypes = [V, V]; g.GetTextFaceW.argtypes = [V, ctypes.c_int, wintypes.LPWSTR]; g.ExtTextOutW.argtypes = [V, ctypes.c_int, ctypes.c_int, ctypes.c_uint, V, wintypes.LPCWSTR, ctypes.c_uint, V]; g.SetBkMode.argtypes = [V, ctypes.c_int]; g.SetTextColor.argtypes = [V, wintypes.DWORD]
        _gdi.update(dc=g.CreateCompatibleDC(None), fonts={})
    dc = _gdi["dc"]; made = (str(path), size, weight)
    if made not in _gdi["fonts"]:
        g.AddFontResourceExW(str(path), 0x10, None); name = family(path)
        for face in dict.fromkeys((f"{name} {HEAVY.get(weight, '')}".strip(), name)):
            f = g.CreateFontW(-int(size * k), 0, 0, 0, int(weight), 0, 0, 0, 1, 0, 0, 4, 0, face); g.SelectObject(dc, f); got = ctypes.create_unicode_buffer(64); g.GetTextFaceW(dc, 64, got)
            if got.value.lower().startswith(name.lower()): break
        else: print(f"Windows doesn't know the font {name}: the words are set in {got.value}", file=sys.stderr)
        _gdi["fonts"][made] = f
    g.SelectObject(dc, _gdi["fonts"][made]); box, tm = (ctypes.c_long * 2)(), (ctypes.c_long * 20)(); g.GetTextExtentPoint32W(dc, text, len(text), box); g.GetTextMetricsW(dc, tm); w, h = box[0] + 2 * pad * k, tm[0] + 2 * pad * k
    bits = V(); bmp = g.CreateDIBSection(dc, ctypes.create_string_buffer(struct.pack("<IiiHHIIiiII", 40, w, -h, 1, 32, 0, 0, 0, 0, 0, 0)), 0, ctypes.byref(bits), None, 0); old = g.SelectObject(dc, bmp); g.SetBkMode(dc, 1); g.SetTextColor(dc, 0xFFFFFF); g.ExtTextOutW(dc, pad * k, pad * k, 0x80, None, text, len(text), None); g.GdiFlush()
    m = np.frombuffer(ctypes.string_at(bits, w * h * 4), "u1").reshape(h, w, 4)[..., 1].copy(); g.SelectObject(dc, old); g.DeleteObject(bmp)
    return cv2.resize(m, (round(w / k), round(h / k)), interpolation=cv2.INTER_AREA), -pad, -round(tm[1] / k) - pad, round(box[0] / k)

_word = {}
def word(text, path, size, weight, fill, edge="#111318", thick=6):
    """One word as a picture with its outline. Returns the picture, its left bearing and the baseline."""
    key = (text, str(path), size, weight, fill, edge, thick)
    if key not in _word:
        pad = thick + 6
        if os.name == "nt": m, bx, by, w = shaped(text, path, size, weight, pad)
        else: x, y, w, h = cv2.getTextSize((4000, 1000), text, (400, 400), font(path), size, weight); m = np.zeros((h + 2 * pad, w + 2 * pad, 3), np.uint8); cv2.putText(m, text, (400 - x + pad, 400 - y + pad), (255, 255, 255), font(path), size, weight); m = m[..., 0]; bx, by = x - 400 - pad, y - 400 - pad
        big = cv2.GaussianBlur(cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * thick + 1,) * 2)), (0, 0), .7) if thick else m; a = np.maximum(big, m).astype("f4") / 255; c = m.astype("f4")[..., None] / 255; _word[key] = (np.dstack([(bgr(edge) * (1 - c) + bgr(fill) * c), a[..., None] if a.ndim == 2 else a]), bx, by, w)
    return _word[key]

def lay(page, pic, x, y, a=1.0, size=1.0):
    H, W = page.shape[:2]
    h, w = pic.shape[:2]; m = np.array([[size, 0, x + w * (1 - size) / 2], [0, size, y + h * (1 - size) / 2]], "f4"); x0, y0, x1, y1 = max(0, int(x) - 2), max(0, int(y) - 2), min(W, int(x + w) + 3), min(H, int(y + h) + 3)
    if x1 <= x0 or y1 <= y0: return
    m[0, 2] -= x0; m[1, 2] -= y0; p = cv2.warpAffine(pic, m, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR); k = p[..., 3:] * a; page[y0:y1, x0:x1] = page[y0:y1, x0:x1] * (1 - k) + p[..., :3] * k

def caption(page, cap, box, f, look):
    """Right to left, one or two lines. Every word keeps its place from the first frame and appears when he says it."""
    size, weight, path = look["size"], look["weight"], look["font"]; words = cap["words"]; gap = size * .26; wide = [word(w["t"], path, size, weight, look["key" if w["key"] else "fill"], look["edge"], look["thick"])[3] for w in words]; best = None
    for cut in range(1, len(words) + 1):                           # the most even break that fits
        rows = [r for r in (range(cut), range(cut, len(words))) if len(r)]; w = [sum(wide[i] for i in r) + gap * (len(r) - 1) for r in rows]
        if max(w) <= box[2] and (best is None or (len(rows), max(w)) < best[0]): best = ((len(rows), max(w)), rows, w)
    rows, w = best[1:] if best else ([range(len(words))], [sum(wide) + gap * (len(words) - 1)]); line = size * look["line"]; y = box[1] + box[3] / 2 - line * len(rows) / 2 + line * .70
    for r, total in zip(rows, w):
        x = box[0] + box[2] / 2 + total / 2
        for i in r:
            pic, bx, by, ww = word(words[i]["t"], path, size, weight, look["key" if words[i]["key"] else "fill"], look["edge"], look["thick"]); x -= ww; age = f - words[i]["at"]
            if age >= 0: lay(page, pic, x + (bx + look["thick"] + 6) - look["thick"] - 6, y + by, min(1, (age + 1) / 2), 1 + (.10 * max(0, 1 - age / 4) ** 2 if words[i]["key"] else .045 * max(0, 1 - age / 3) ** 2))
            x -= gap
        y += line

def label(page, t, f, look):
    """A line of text that belongs to the picture, such as a museum label."""
    a = ease(min(1, (f - t["from"] + 1) / 8)) * ease(min(1, (t["to"] - f) / 6)); x, y, w, h = t["box"]; size = t.get("fontSize", 46); pic, bx, by, ww = word(t["text"], look["font"], size, t.get("weight", 700), t.get("colour", "#FFF1D2"), "#0A0C16", 4)
    if t.get("plate", True): cv2.addWeighted(page[y:y + h, x:x + w], 1 - .62 * a, np.full_like(page[y:y + h, x:x + w], bgr("#0B0E1C")), .62 * a, 0, page[y:y + h, x:x + w])
    lay(page, pic, x + (w - ww) / 2 + bx, y + h / 2 + size * .33 + by, a)


def house_font():
    """The font every film is set in when its record names none: the workflow's own copy, or the workspace's."""
    home = os.environ.get("BATATA_HOME"); tried = [HERE.parent / "library" / "fonts" / "Cairo-Variable.ttf", *([Path(os.environ["REELS_LIBRARY"]) / "Fonts" / "Cairo-Variable.ttf"] if os.environ.get("REELS_LIBRARY") else []), *([Path(home) / "Studio" / "Fonts" / "Cairo-Variable.ttf"] if home else [])]
    return next((p for p in tried if p.is_file()), None) or sys.exit("No font for the words. Copy Cairo-Variable.ttf into the record's fonts folder and give it a row in assets, or set BATATA_HOME to the workspace. Looked in: " + ", ".join(map(str, tried)))


# ------------------------------------------------------------------ one finished frame

class Film:
    def __init__(self, folder, only=None, long=None, size=None):
        self.only, self.painted, self.kept, self.wanted = only, {}, {}, []
        self.dir = Path(folder).resolve()      # the launcher passes '.', but a chapter needs its name and its parent film
        self.ep = batata.prepared(self.dir); self.tl = batata.timeline(self.ep)
        self.size = size or frame_size(self.tl)
        self.spec = dressed(load(self.dir / "stand.json") if (self.dir / "stand.json").is_file() else sys.exit(f"there is no stand.json in {self.dir} yet. direction/painting.md shows what goes in it")); self.shots = {}; self.cache = {}
        font_file = next((self.dir / a["file"] for a in self.ep.get("assets", []) if str(a.get("file", "")).lower().endswith((".ttf", ".otf"))), None)
        self.words = {"size": 64, "weight": 800, "line": 1.45, "fill": "#FFFFFF", "key": "#F2A93B", "edge": "#111318", "thick": 6, "font": font_file, **self.spec.get("captions", {})}
        for s in self.tl["shots"]:
            if long and s["id"] in long: s = dict(s, to=s["from"] + long[s["id"]], real_to=s["to"])      # one shot shown longer than the film gives it
            spec = merge(self.spec.get("all", {}), self.spec.get("shots", {}).get(s["id"], {}))
            issues = batata.shape_issues(spec)
            if issues:
                raise SystemExit(f"{s['id']}: preserve painted shapes. " + ", ".join(issues))
            if spec.get("plates"): spec = dict(spec, plates=[x for p in spec["plates"] for x in ready(p, self.size[1])])
            d = self.dir / "drawn" / s["id"]; take = load(d / "take.json") if not spec.get("plates") and all((d / f"{n}.json").exists() for n in ("take", "report", "anchors")) else None; self.shots[s["id"]] = dict(s, dir=d, take=take, report=load(d / "report.json") if take else {}, cams=load(d / "camera.json") if (d / "camera.json").exists() else {}, points=load(d / "anchors.json") if take else {}, spec=self.timed(spec, s["from"], s["to"]))
            plates = self.shots[s["id"]]["spec"].get("plates", []); poses = [p for p in plates if "file" in p and p.get("part")]
            for p in poses:                                        # two pictures of one 'part' are two poses of one figure
                after = next((q for q in poses if q is not p and q["part"] == p["part"] and "until" in p and q.get("f") == p["until"]), None)
                if not after: continue
                drawn = self.steps(s["id"], p, after, plates)
                if drawn: at = next(i for i, x in enumerate(plates) if x is after); plates[at:at] = drawn; after["f"] += after["over"]      # drawn pictures carry the figure from the one pose to the other
                else: p["until"] += max(0, after.get("fade", 1) - 1); p["swap"] = True      # or the new pose comes in over the old one, which stays solid till the new one is whole and then is gone: never both at once

    def lettering(self):
        """Only a visible label or caption needs a font. Chapters keep the spoken words in the subtitle file."""
        if self.words["font"] is None: self.words["font"] = house_font()
        return self.words

    def steps(self, shot, a, b, plates):
        """The drawn pictures that carry a figure from pose a to pose b. b's 'over' is how many frames the change takes, counted
        from its 'when', and 'on' how many frames each picture stays: 2, as drawn films do. 'ease' is how the change runs: soft
        at both ends, or 'line' for a walk. None when b asks for none or when they aren't made yet: stand.py between makes them."""
        over, on = b.get("over", 0), max(1, b.get("on", 2)); n = math.ceil(over / on); base = next((p["file"] for p in plates if "file" in p), None); rows = []
        for j in range(n):
            t = min(.98, max(.02, WAYS[b.get("ease", "soft")]((j + 1) / (n + 1)))); name = between_name(a["file"], b["file"], t); self.wanted.append({"shot": shot, "from": a["file"], "to": b["file"], "t": t, "file": name, "base": base, "lift": b.get("lift", 8)})
            rows.append({**{k: v for k, v in b.items() if k not in ("file", "f", "until", "fade", "over", "on", "ease", "swap", "lift")}, "file": name, "f": b["f"] + j * on, "until": min(b["f"] + (j + 1) * on, b["f"] + over)})
        return rows if rows and all((self.dir / r["file"]).is_file() for r in rows) else None

    def timed(self, x, first, last=None):
        """Any 'when' becomes a frame of the film: a whole number counts from the start of the shot, a part such as 0.5 is that
        far through the shot, and a name is a cue."""
        go = lambda v: first + v if isinstance(v, int) else first + round(v * ((last or first + 1) - first)) if isinstance(v, float) else batata.at(self.ep, v)
        if isinstance(x, dict): return {**{k: self.timed(v, first, last) for k, v in x.items() if k not in ("when", "starts", "until")}, **({"f": go(x["when"])} if "when" in x else {}), **({"starts": [go(v) for v in x["starts"]]} if "starts" in x else {}), **({"until": go(x["until"])} if "until" in x else {})}
        return [self.timed(v, first, last) for v in x] if isinstance(x, list) else x

    def picture(self, path):
        if path not in self.cache:
            if len(self.cache) > 6: self.cache.pop(next(iter(self.cache)))
            self.cache[path] = cv2.imdecode(np.frombuffer(Path(path).read_bytes(), "u1"), cv2.IMREAD_UNCHANGED)
        return self.cache[path]

    def drawing(self, s, f):
        """The drawing for this frame, laid over the empty place when only a part was drawn again."""
        t = s["take"]; n = min(f - s["from"], s["to"] - s["from"] - 1) // t["on"] * t["on"]; name = f"{n:04d}.png"
        if name not in {d["file"] for d in t["drawings"]}: name = max((d["file"] for d in t["drawings"] if d["file"] <= name), default=t["drawings"][0]["file"])
        mid = f"{min(f - s['from'], s['to'] - s['from'] - 1):04d}.png"; name = mid if mid in {d["file"] for d in t.get("between", [])} else name      # a frame that was drawn between two drawings
        img = self.picture(s["dir"] / name).astype("f4"); place = s["report"].get("place")
        if place:
            x0, y0, x1, y1 = s["report"]["box"]; back = self.picture(s["dir"] / place).astype("f4"); h, w = back.shape[:2]; gy = np.minimum(np.arange(y1 - y0) + (999 if y0 <= 0 else 0), y1 - y0 - 1 - np.arange(y1 - y0) + (999 if y1 >= h else 0)); gx = np.minimum(np.arange(x1 - x0) + (999 if x0 <= 0 else 0), x1 - x0 - 1 - np.arange(x1 - x0) + (999 if x1 >= w else 0)); m = np.clip(np.minimum(gy[:, None], gx[None]) / 40, 0, 1)[..., None].astype("f4"); back = back.copy(); back[y0:y1, x0:x1] = back[y0:y1, x0:x1] * (1 - m) + img[y0:y1, x0:x1] * m; img = back
        return img, name[:4]

    def front(self, s, name, lamp, M):
        """What stands in front of a lamp in this drawing, laid out like the finished picture. None when the drawings don't say."""
        n = int(lamp[4:]) if re.fullmatch("lamp[0-2]", str(lamp)) else None; on = (s.get("take") or {}).get("on", 1); names = [name] + ([f"{int(name) // on * on:04d}"] if name.isdigit() else []); read = lambda p: cv2.imdecode(np.frombuffer(p.read_bytes(), "u1"), cv2.IMREAD_COLOR)
        got = [read(p) for p in (next((s["dir"] / f"{x}-front.png" for x in names if (s["dir"] / f"{x}-front.png").is_file()), None), s["dir"] / "place-front.png") if p is not None and p.is_file()]
        if n is None or not got: return None
        return cv2.warpAffine(np.max([g[..., n] for g in got], 0), np.array([[M[0, 0] * 2, M[0, 1] * 2, M[0, 2]], [M[1, 0] * 2, M[1, 1] * 2, M[1, 2]]], "f4"), self.size, flags=cv2.INTER_LINEAR).astype("f4") / 255

    def seen_from(self, s, name):
        """The camera of a drawing. A frame between two drawings is seen from half way between their cameras."""
        cams, on, n = s["cams"], s["take"]["on"], int(name)
        if name in cams: return cams[name]
        a, b = cams.get(f"{n // on * on:04d}"), cams.get(f"{(n // on + 1) * on:04d}")
        if not (a and b): return a or next(iter(cams.values()))
        t = n % on / on; return {k: [p + (q - p) * t for p, q in zip(a[k], b[k])] if isinstance(a[k], list) else a[k] + (b[k] - a[k]) * t for k in a}

    def moved(self, s, f, w, h, deep=0.0, fit=False):
        """The flat camera move on top of the drawn one: zoom, shift, an unsteady hand and a knock. deep is how near a painted layer
        is, from 0 for the far wall to 1 for what stands closest. A near layer moves more, and that difference is the depth."""
        W, H = self.size
        q = s["spec"]; rows = q.get("move", []); g = 1 + q.get("parallax", .6) * deep; z = 1 + (keyed(rows, f, "zoom", 1.0) - 1) * g; cx, cy = keyed(rows, f, "at", [.5, .5]); cx, cy = .5 + (cx - .5) * g, .5 + (cy - .5) * g; a = keyed(rows, f, "turn", 0.0); hold = q.get("hand", 1.5); dx, dy = hand(f, 1.7) * hold * g, hand(f, 4.1) * hold * g; a += hand(f, 8.3, 1.6) * hold * .012
        if q.get("frame"): z *= q["frame"].get("zoom", 1.0); cx += q["frame"].get("at", [.5, .5])[0] - .5; cy += q["frame"].get("at", [.5, .5])[1] - .5      # which part of the painting the shot shows at rest: every layer alike, so they stay on one another
        for k in q.get("knock", []): age = f - k["f"]; p = k.get("power", 9) * math.exp(-age / 3.2) if age >= 0 else 0; dx += p * math.sin(age * 2.5); dy += p * math.cos(age * 3.1 + .6)
        base = max(W / w, H / h) if not q.get("roomy") else 1.0; base = 1.0 if w > W and not fit else base; k = base * z * (1 + .0035 * hold / 1.5); c, sn = math.cos(math.radians(a)) * k, math.sin(math.radians(a)) * k; px, py = cx * w, cy * h; return np.array([[c, -sn, W / 2 - c * px + sn * py + dx], [sn, c, H / 2 - sn * px - c * py + dy]], "f4")

    def placed(self, s, p, f, w, h, m=None):
        """Where a painted layer lies in the frame: the camera at the layer's depth, then the layer's own movement. A 'planted'
        layer keeps the spot it stands on ('about') exactly where the painting behind it has that spot, so a near figure grows
        as the camera comes closer and its feet still don't slide on the ground."""
        m = self.moved(s, f, w, h, p.get("deep", 0.0), True) if m is None else m
        if p.get("planted"): ax, ay = p.get("about", [.5, 1.0]); spot = np.array([ax * w, ay * h, 1], "f4"); m = m.copy(); m[:, 2] += self.moved(s, f, w, h, 0.0, True) @ spot - m @ spot
        return own(m, p, f, w, h)

    def layer(self, s, name, size=None, past=None):
        """A painted layer, read once: no bigger than the film needs, and with its colour already weighed by how solid it is, so that
        a soft edge stays clean when the layer moves. size makes it as big as the first picture of its shot. past lets a picture
        with no see-through run out into the dark page at its borders, for a camera that looks past them."""
        key = f"{name}|past" if past else name
        if key not in self.painted:
            if len(self.painted) > 11: self.painted.pop(next(iter(self.painted)))
            pic = cv2.imdecode(np.frombuffer((self.dir / name).read_bytes(), "u1"), cv2.IMREAD_UNCHANGED)
            if pic is None: sys.exit(f"{name} isn't a picture that can be opened")
            if pic.ndim == 2: pic = cv2.cvtColor(pic, cv2.COLOR_GRAY2BGR)
            if pic.shape[2] == 4: pic = np.dstack([pic[..., :3].astype("f4") * (pic[..., 3:].astype("f4") / 255), pic[..., 3]]).astype("u1")
            k = max(self.size[0] / pic.shape[1], self.size[1] / pic.shape[0]) * 1.2
            if size and pic.shape[:2] != tuple(size): pic = cv2.resize(pic, (size[1], size[0]), interpolation=cv2.INTER_AREA)
            elif not size and k < 1: pic = cv2.resize(pic, (round(pic.shape[1] * k), round(pic.shape[0] * k)), interpolation=cv2.INTER_AREA)
            if past and pic.shape[2] == 3: a = torn(pic.shape[0], pic.shape[1], past if isinstance(past, dict) else {}); pic = np.dstack([pic.astype("f4") * a[..., None], a * 255]).astype("u1")
            self.painted[key] = pic
        return self.painted[key]

    def shadow(self, page, pic, name, sh, m, zoom, seen):
        """The shadow a cut-out figure throws on what lies behind it: its own outline laid down on the ground, from the line its feet
        stand on. 'to' says where the shadow of a point lands for every unit it stands above that line: so far to the right and so
        far down. 'base' is that line as a part of the picture's height; left out, it's the lowest thing in the layer. A layer can
        have several: a long one from the moon and a short dark one under the feet."""
        W, H = self.size
        h, w = pic.shape[:2]; key = ("feet", name)
        if key not in self.kept: rows = np.nonzero((pic[..., 3] > 127).any(1))[0]; self.kept[key] = (rows.max() if len(rows) else h - 1) / h
        base = sh.get("base", self.kept[key]) * h; tx, ty = sh.get("to", [.5, .45]); k = 4; lay_down = np.array([[1, -tx, tx * base], [0, -ty, base * (1 + ty)], [0, 0, 1]], "f8")
        small = cv2.warpAffine(pic[..., 3], (np.diag([1 / k, 1 / k, 1]) @ np.vstack([m, [0, 0, 1]]) @ lay_down)[:2], (W // k, H // k), flags=cv2.INTER_LINEAR); matte = cv2.resize(cv2.GaussianBlur(small, (0, 0), max(.6, sh.get("soft", 10) * zoom / k)), (W, H), interpolation=cv2.INTER_LINEAR).astype("f4") / 255; page *= 1 - (matte * sh.get("dark", .5) * seen)[..., None]

    def layers(self, s, f, w, h, where):
        """A painted shot: flat pictures one in front of the other under one camera, and between them the air, the fire and the dust,
        each at its own depth. They are laid in the order they are written. One with a 'when' comes in on that frame and one with
        an 'until' goes, which is how a pose changes. 'fade' is how many frames that takes. A picture can move by itself under the
        camera (own says how), throw a shadow, be out of focus ('blur') and stand in the night air ('haze')."""
        W, H = self.size
        q = s["spec"]; page = np.full((H, W, 3), bgr(q.get("behind", "#05060F")), "f4"); fit = max(W / w, H / h); late = []
        def shine(one): l, seen, zoom = one; x, y = where(l["at"]); lit(page, x, y, l.get("size", 600) * zoom, np.array(l.get("gain", [.55, .30, .10])[::-1], "f4") * keyed(l.get("keys", []), f, "power", l.get("power", 1)) * seen * (l.get("steady", 0) + l.get("waver", 1.5) * flicker(f, l.get("seed", 1))))
        for p in q["plates"]:
            first, last, fade = p.get("f", s["from"]), p.get("until", s["to"]), max(1, p.get("fade", 1))
            if not first <= f < last: continue
            seen = min(1.0, (f - first + 1) / fade if "f" in p else 1.0, (last - f) / fade if "until" in p and not p.get("swap") else 1.0); m = self.moved(s, f, w, h, p.get("deep", 0.0), True); zoom = float(np.hypot(m[0, 0], m[1, 0])) / fit
            if "file" in p:
                pic = self.layer(s, p["file"], (h, w), p.get("past")); m = self.placed(s, p, f, w, h, m)
                if pic.shape[:2] != (h, w): pic = cv2.resize(pic, (w, h), interpolation=cv2.INTER_AREA)      # the same picture is also used by a shot of another size
                if p.get("stir"): pic = stirred(pic, p["stir"], f, self.kept)
                for sh in ([] if "shadow" not in p or pic.shape[2] != 4 else p["shadow"] if isinstance(p["shadow"], list) else [p["shadow"]]): self.shadow(page, pic, p["file"], sh, m, zoom, seen)
                got = cv2.warpAffine(pic, m, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE if pic.shape[2] == 3 else cv2.BORDER_CONSTANT).astype("f4")
                if p.get("blur"):
                    soft = (keyed(p["blur"], f, "blur", 0.0) if isinstance(p["blur"], list) else p["blur"]) * zoom
                    if soft > .3: got = cv2.GaussianBlur(got, (0, 0), soft)
                if "gain" in p: got[..., :3] *= np.array(p["gain"][::-1] if isinstance(p["gain"], list) else p["gain"], "f4")      # darker or warmer, so that paintings made apart belong together
                if "haze" in p: got[..., :3] += (bgr(p["haze"].get("colour", "#0A1222")) * (got[..., 3:] / 255 if got.shape[2] == 4 else 1) - got[..., :3]) * p["haze"].get("much", .25)
                if got.shape[2] == 3: page = got if seen >= 1 else page * (1 - seen) + got * seen
                else: page = page * (1 - got[..., 3:] / 255 * seen) + got[..., :3] * seen
            elif any(k in p for k in ("mist", "beam", "dust", "flying")):
                was = page.copy() if seen < 1 else None             # these draw straight onto the page, so a fade keeps the page as it was and mixes
                if "mist" in p: mist(page, p["mist"], f)
                elif "beam" in p: beam(page, p["beam"], f)
                elif "dust" in p: dust(page, p["dust"], f, p["dust"].get("seed", 7))
                else: flying(page, {"starts": [first], **p["flying"]}, f, where)      # with no 'starts' it is thrown when its line begins, not at the first frame of the film
                if was is not None: page = was * (1 - seen) + page * seen
            elif "flame" in p: l = p["flame"]; x, y = where(l["at"]); (fire if l.get("kind", "fire") == "fire" else flame)(page, x, y, l.get("size", 120) * zoom, f, l.get("seed", 1), keyed(l.get("keys", []), f, "power", l.get("power", 1)) * seen, l.get("colour", "#FFB648"), **({"broad": l["wide"]} if "wide" in l and l.get("kind", "fire") == "fire" else {}))
            elif "glow" in p: l = p["glow"]; x, y = where(l["at"]); add(page, x, y, l["size"] * zoom, bgr(l.get("colour", "#FFC46B")) * keyed(l.get("keys", []), f, "power", l.get("power", .3)) * seen * (1 + l.get("flicker", 0) * hand(f, l.get("seed", 5), .25)))
            elif "lit" in p: (late.append if p["lit"].get("over", True) else shine)((p["lit"], seen, zoom))
        for one in late: shine(one)                                # a fire's light wavers on everything in the picture, also on who stands in front of the fire
        return page

    def frame(self, f, words=True):
        W, H = self.size
        s = self.shots[self.only] if self.only else next((x for x in self.shots.values() if x["from"] <= f < x["to"]), list(self.shots.values())[-1]); q = s["spec"]; flat = bool(q.get("plates")) and not s["take"]; said = f
        if s["take"]:
            img, name = self.drawing(s, f); h, w = img.shape[:2]; cam = self.seen_from(s, name); a = img[..., 3:] / 255
            if q.get("sky") and a.min() < .999:
                fixed = len({json.dumps(c) for c in s["cams"].values()}) == 1; key = ("sky", s["id"], f // 3 if fixed else f)
                if key not in self.cache: self.cache = {k: v for k, v in self.cache.items() if not (isinstance(k, tuple) and k[0] == "sky")}; self.cache[key] = sky(View(cam, (w, h)), q["sky"], f)
                page = self.cache[key] * (1 - a) + img[..., :3] * a
            else: page = img[..., :3] * a + bgr(q.get("behind", "#05060F")) * (1 - a)
        elif flat: name = "0000"; first = next(p for p in q["plates"] if "file" in p); h, w = self.layer(s, first["file"], None, first.get("past")).shape[:2]; page = None
        else: page = np.full((H, W, 3), bgr(q.get("behind", "#05060F")), "f4"); name, w, h = "0000", W, H
        M = self.moved(s, f, w, h, fit=flat); page = None if flat else cv2.warpAffine(page, M, (W, H), flags=cv2.INTER_AREA if w > W * 1.3 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        def where(p, at=None):
            """A point: parts of the frame, or a name from the drawing such as lamp0 or chisel.tip."""
            if isinstance(p, dict): m = self.moved(s, f, w, h, p.get("deep", 0.0), flat); x, y = p["on"][0] * w, p["on"][1] * h; return m[0, 0] * x + m[0, 1] * y + m[0, 2], m[1, 0] * x + m[1, 1] * y + m[1, 2]      # a spot on a painted layer, which moves as that layer does
            if not isinstance(p, str): return p[0] * W, p[1] * H
            row = s["points"].get(p, {}); now = (f if at is None else at) - s["from"]; n = max((int(k) for k in row if int(k) <= now), default=min(map(int, row), default=0)); x, y = row.get(str(n), [W / 2, H / 2])[:2]; later = min((int(k) for k in row if int(k) > now), default=None)
            if later is not None and n <= now and later - n <= s["take"]["on"]: x2, y2 = row[str(later)][:2]; t = (now - n) / (later - n); x, y = x + (x2 - x) * t, y + (y2 - y) * t      # between two drawings a point is on its way too
            return M[0, 0] * x + M[0, 1] * y + M[0, 2], M[1, 0] * x + M[1, 1] * y + M[1, 2]
        if flat: page = self.layers(s, f, w, h, where)
        for m in q.get("mist", []): mist(page, m, f)
        for b in q.get("beams", []): beam(page, b, f)
        for t in q.get("flying", []): flying(page, {"starts": [s["from"]], **t}, f, where)
        for l in q.get("flames", []):
            if keyed(l.get("keys", []), f, "power", l.get("power", 1)) > .02: x, y = where(l["at"]); (fire if l.get("kind") == "fire" else flame)(page, x, y, l.get("size", 40) * M[0, 0], f, l.get("seed", 1), keyed(l.get("keys", []), f, "power", l.get("power", 1)), l.get("colour", "#FFB648"), self.front(s, name, l["at"], M))
        for l in q.get("glows", []): x, y = where(l["at"]); add(page, x, y, l["size"], bgr(l.get("colour", "#FFC46B")) * keyed(l.get("keys", []), f, "power", l.get("power", .3)) * (1 + l.get("flicker", 0) * hand(f, 5, .25)))
        if q.get("dust"): dust(page, q["dust"], f, 7)
        page = self.lab(page, f, q); band = q.get("band", self.words.get("band"))
        box = s.get("caption_box", self.tl["caption_box"])
        if band and words and self.tl["burn_captions"]: page *= self.veil(band, box)
        if words:
            for t in self.tl["texts"]:
                if t["from"] <= said < t["to"]: label(page, t, said, self.lettering())
        if words and self.tl["burn_captions"]:
            for c in self.tl["captions"]:
                if c["from"] <= said < c["to"]: caption(page, c, box, said, self.lettering())
        return np.clip(page + .5, 0, 255).astype("u1")

    def veil(self, band, box=None):
        """The dark band the captions stand on, as what the picture is multiplied by. It comes in softly a little above the words,
        with an uneven upper edge. The image returns below the text unless a shot explicitly requests a longer fade."""
        W, H = self.size
        box = box or self.tl["caption_box"]
        band = band if isinstance(band, dict) else {}; key = "band" + json.dumps([band, box], sort_keys=True)
        if key not in self.kept:
            top, soft = band.get("from", (box[1] - 100) / H), band.get("soft", .07); low = band.get("to", (box[1] + box[3] + 30) / H); yy, xx = np.mgrid[0:H, 0:W].astype("f4"); rough = sample(clouds(1024, 71, 4, 5), xx * .7, yy * 2.4) * band.get("rough", .012)
            a = step(yy / H + rough, top, top + soft) * band.get("dark", .6); self.kept[key] = (1 - a * (1 - (1 - band.get("below", 0.0)) * step(yy / H, low, low + soft * 2)))[..., None].astype("f4")
        return self.kept[key]

    def lab(self, page, f, q):
        """Lens glow, colour, dark corners and film grain."""
        H, W = page.shape[:2]
        g = {"bloom": .30, "bloom_at": 168, "contrast": 1.07, "saturation": 1.06, "lift": "#060A18", "vignette": .34, "grain": 3.2, "gain": 1.0, **q.get("grade", {})}; small = cv2.resize(page, (W // 4, H // 4), interpolation=cv2.INTER_AREA); hot = np.clip(small - g["bloom_at"], 0, None)
        if g["bloom"]: glow = cv2.GaussianBlur(hot, (0, 0), 5) * .9 + cv2.GaussianBlur(hot, (0, 0), 22) * 1.3; page = page + cv2.resize(glow, (W, H), interpolation=cv2.INTER_LINEAR) * g["bloom"]
        tint = keyed(q.get("light", []), f, "gain", g["gain"]); page = page * (np.array(tint[::-1], "f4") if isinstance(tint, list) else tint); x = page / 255; x = np.clip(x, 0, 1.4); x = np.where(x > .82, .82 + (1 - np.exp(-(x - .82) / .18)) * .18, x); x = (x - .5) * g["contrast"] + .5; grey = x @ np.array([.114, .587, .299], "f4"); x = grey[..., None] + (x - grey[..., None]) * g["saturation"]; low = bgr(g["lift"]) / 255; x = low + x * (1 - low)
        if "edge" not in self.cache: yy, xx = np.mgrid[0:H, 0:W].astype("f4"); self.cache["edge"] = (step(np.hypot((xx / W - .5) * 1.05, (yy / H - .47) * .98), .30, .80)[..., None]).astype("f4")
        x = x * (1 - self.cache["edge"] * g["vignette"])
        if g.get("ink"):                                           # the picture runs out into black brush marks at all four edges of the frame, and never into paper
            if "ink" not in self.kept: yy, xx = np.mgrid[0:H, 0:W].astype("f4"); dx, dy = np.minimum(xx, W - 1 - xx) / W, np.minimum(yy, H - 1 - yy) / W; rough = .55 * sample(clouds(1024, 81, 5, 5), xx * .6, yy * .6) + .45 * sample(clouds(1024, 82, 4, 40), xx * 3.0, yy * .8); self.kept["ink"] = (1 - step(dx * dy / (dx + dy + 1e-6) + rough * .03, .008, .07))[..., None].astype("f4")
            x = x * (1 - self.kept["ink"] * min(1.0, g["ink"]))
        if g["grain"]:
            if "grain" not in self.cache: r = np.random.default_rng(5); self.cache["grain"] = [cv2.GaussianBlur(r.normal(0, 1, (H + 64, W + 64)).astype("f4"), (0, 0), .8) * 1.9 for _ in range(3)]
            n = self.cache["grain"][f % 3]; ox, oy = (f * 37) % 64, (f * 53) % 64; mid = np.clip(1.15 - np.abs(x.mean(2) - .42) * 1.3, .3, 1); x = x + (n[oy:oy + H, ox:ox + W] * mid * g["grain"] / 255)[..., None]
        return x * 255


# ------------------------------------------------------------------ sound

def ffmpeg():
    own = os.environ.get("BATATA_FFMPEG") or shutil.which("ffmpeg")
    if own: return own
    home = Path(os.environ.get("BATATA_HOME") or HERE.parent.parent); found = sorted((home / "runtime" / "extra-python" / "imageio_ffmpeg" / "binaries").glob("ffmpeg*")); return str(found[0]) if found else sys.exit("FFmpeg wasn't found. Put it on the PATH or set BATATA_FFMPEG")

def sound(path, rate=48000):
    """Any audio file as mono floats."""
    done = subprocess.run([ffmpeg(), "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "2", "-ar", str(rate), "-"], capture_output=True); a = np.frombuffer(done.stdout, "f4").reshape(-1, 2); return a.copy() if len(a) else sys.exit(f"{path} has no sound: {done.stderr.decode(errors='replace')[-200:]}")

def mix(folder, out=None):
    """The voice in front, everything else tucked under it, at -14 LUFS."""
    film = Film(folder); ep, tl = film.ep, film.tl; rate, fps = 48000, tl["fps"]; n = round(tl["total"] / fps * rate); assets = {a["id"]: a for a in ep.get("assets", [])}; voice = np.zeros((n, 2), "f4"); v = sound(film.dir / ep["voice"]["file"])[:n]; voice[:len(v)] = v; voice *= 10 ** (-19.0 / 20) / (np.sqrt(np.mean(voice[np.abs(voice).max(1) > .02] ** 2)) + 1e-9)
    env = np.convolve(np.abs(voice).max(1)[::48], np.ones(120) / 120, "same"); env = np.clip(env / .05, 0, 1); env = np.interp(np.arange(n), np.arange(len(env)) * 48, env)[:, None].astype("f4"); bed = np.zeros((n, 2), "f4")
    for s in ep.get("sounds", []):
        a = sound(film.dir / assets[s["asset"]]["file"]); start = round(batata.at(ep, s["at"]) / fps * rate); gain = 10 ** (s.get("db", -14) / 20); end = round(batata.at(ep, s["to"]) / fps * rate) if s.get("to") else start + len(a)
        if s.get("to") and end - start > len(a): k = min(rate, len(a) // 3); one = a.copy(); one[:k] *= np.linspace(0, 1, k)[:, None] ** .5; one[-k:] *= np.linspace(1, 0, k)[:, None] ** .5; many = np.zeros((end - start + len(a), 2), "f4"); [many.__setitem__(slice(p, p + len(one)), many[p:p + len(one)] + one) for p in range(0, end - start, len(a) - k)]; a = many
        a = a[:max(0, end - start)].copy(); fade = min(len(a) // 2, round(s.get("fade", .01 if not s.get("to") else .25) * rate))
        if fade: a[:fade] *= np.linspace(0, 1, fade)[:, None]; a[-fade:] *= np.linspace(1, 0, fade)[:, None]
        p = s.get("pan", 0); a = a * np.array([min(1, 1 - p), min(1, 1 + p)], "f4") * gain; a = a[:max(0, n - start)]; bed[start:start + len(a)] += a * (1 - s.get("duck", .55) * env[start:start + len(a)])
    tmp = film.dir / "mix-raw.wav"; pcm = np.clip((voice + bed) * 32767, -32768, 32767).astype("<i2")
    with wave.open(str(tmp), "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(rate); w.writeframes(pcm.tobytes())
    heard = subprocess.run([ffmpeg(), "-hide_banner", "-nostats", "-i", str(tmp), "-af", "highpass=f=55,ebur128", "-f", "null", "-"], capture_output=True, text=True, errors="replace").stderr; now = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", heard)[-1]); out = Path(out or film.dir / "mix.wav"); gain = -14.0 - now
    for _ in range(3):                                             # the limiter takes a little back, so measure and correct
        subprocess.run([ffmpeg(), "-v", "error", "-y", "-i", str(tmp), "-af", f"highpass=f=55,volume={gain:.2f}dB,alimiter=limit=0.80:attack=4:release=80:level=false", "-ar", str(rate), "-ac", "2", str(out)], check=True); heard = subprocess.run([ffmpeg(), "-hide_banner", "-nostats", "-i", str(out), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True, errors="replace").stderr; now = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", heard)[-1])
        if abs(now + 14) < .2: break
        gain += -14.0 - now
    tmp.unlink(missing_ok=True); peak = re.findall(r"Peak:\s+(-?[\d.]+)", heard)[-1]; print(f"sound: {now} LUFS, peak {peak} dBFS"); return out


# ------------------------------------------------------------------ making the film

_film = None
def _open(folder, only=None, long=None, size=None):
    global _film
    _film = Film(folder, only, long, size); cv2.setNumThreads(1)

def _one(job):
    f, words = job
    try: return cv2.cvtColor(_film.frame(f, words), cv2.COLOR_BGR2RGB).tobytes()
    except SystemExit as err: raise RuntimeError(str(err)) from err  # a missing font must reach the parent, not kill a worker

def output_mode(folder, out):
    """Only files inside this record's proofs folder may be replaced."""
    out = Path(out).resolve()
    if out.is_relative_to(Path(folder).resolve() / "proofs"): return "-y"
    if out.exists(): sys.exit(f"{out} already exists. A finished film is never overwritten. Choose a new name")
    return "-n"

def render(folder, frames, out, audio=None, quality=14, words=True, only=None, long=None, start=0):
    import multiprocessing as mp
    folder = Path(folder).resolve(); mode = output_mode(folder, out)
    tl = batata.timeline(batata.prepared(folder)); fps = tl["fps"]; w, h = frame_size(tl)
    cmd = [ffmpeg(), "-v", "error", mode, "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-"] + (["-ss", f"{start / fps:.3f}", "-i", str(audio)] if audio else []) + ["-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "slow", "-crf", str(quality), "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv", "-frames:v", str(len(frames))] + (["-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-shortest"] if audio else []) + ["-movflags", "+faststart", str(out)]
    pipe = subprocess.Popen(cmd, stdin=subprocess.PIPE); many = max(1, min(len(frames), 8, (os.cpu_count() or 2) - 1))
    try:
        # Spawn imports this module afresh. Give each worker the exact size declared to FFmpeg.
        with mp.get_context("spawn").Pool(many, _open, (str(folder), only, long, (w, h))) as pool:
            for raw in pool.imap(_one, [(f, words) for f in frames], chunksize=4): pipe.stdin.write(raw)
    finally:
        pipe.stdin.close()
        status = pipe.wait()
    if status: sys.exit("FFmpeg stopped")
    print("wrote", out, f"{len(frames)} frames")

def proofs(folder, ranges):
    """Test complete beats on the master clock. Check the whole request before mixing once."""
    if not ranges or len(ranges) % 3:
        sys.exit('proofs needs NAME FROM TO for each test')
    film = Film(folder)
    jobs = {}
    for name, first, last in zip(ranges[::3], ranges[1::3], ranges[2::3]):
        if not re.fullmatch(r'[a-z0-9][a-z0-9_-]*', name):
            sys.exit(f'Use a short lowercase proof name without a path or extension: {name}')
        out = folder / 'proofs' / (name + '.mp4')
        if out in jobs or out.exists():
            sys.exit(f'{out.name} already used. Choose a new proof name')
        try:
            start = batata.at(film.ep, first)
            stop = film.tl['total'] if last == '$end' else batata.at(film.ep, last)
        except ValueError as err:
            sys.exit(str(err))
        if not 0 <= start < stop <= film.tl['total']:
            sys.exit(f'{name}: empty or out of range: {start} to {stop}')
        jobs[out] = range(start, stop)
    (folder / 'proofs').mkdir(exist_ok=True)
    audio = mix(folder)
    for out, frames in jobs.items():
        render(folder, frames, out, audio, start=frames.start)
    return 0

def anchors(folder):
    """Where every measured point ends up in the film, for the checker. A shot drawn pose by pose gives the points of its bodies.
    A painted shot gives, for every layer that has a 'part', the spot it stands on ('about') as SHOT.PART, and where the painting
    behind it puts that same spot as SHOT.PART.ground. A contact between the two catches a figure that slides on its ground."""
    film, out = Film(folder), {}
    for s in film.shots.values():
        plates = [p for p in s["spec"].get("plates", []) if "file" in p]
        if not s["take"] and any(p.get("part") for p in plates):
            h, w = film.layer(s, plates[0]["file"], None, plates[0].get("past")).shape[:2]
            for p in plates:
                if not p.get("part"): continue
                ax, ay = p.get("about", [.5, 1.0]); spot = np.array([ax * w, ay * h, 1], "f4")
                for f in range(max(s["from"], p.get("f", s["from"])), min(s["to"], p.get("until", s["to"]))):
                    for name, m in ((f"{s['id']}.{p['part']}", film.placed(s, p, f, w, h)), (f"{s['id']}.{p['part']}.ground", film.moved(s, f, w, h, 0.0, True))): x, y = m @ spot; out.setdefault(name, {})[str(f)] = [round(float(x), 2), round(float(y), 2)]
        if not s["take"]: continue
        img = film.picture(s["dir"] / s["take"]["drawings"][0]["file"]); h, w = img.shape[:2]
        for f in range(s["from"], s["to"]):
            M = film.moved(s, f, w, h); n = str((f - s["from"]) // s["take"]["on"] * s["take"]["on"])
            for name, row in s["points"].items():
                if n in row: x, y = row[n][:2]; out.setdefault(f"{s['id']}.{name}", {})[str(f)] = [round(float(M[0, 0] * x + M[0, 1] * y + M[0, 2]), 2), round(float(M[1, 0] * x + M[1, 1] * y + M[1, 2]), 2)]
    (film.dir / "anchors.json").write_text(json.dumps(out), encoding="utf-8"); print(len(out), "points in anchors.json")

def board(folder, out=None, across=7, most=21):
    """One frame of every shot, without words, in order: the film as a reader meets it before anything moves. The frame is taken
    two thirds of the way through, where a pose has usually changed. A shot with no painting yet shows as an empty page. Each
    picture carries its number and not its name, because a name like «pay» or «hope» would tell the reader what to see."""
    film = Film(folder); shots = list(film.shots.values())
    cw, ch = (round(480 * side / max(film.size)) for side in film.size)
    out = Path(out or film.dir / "proofs" / "board.jpg"); out.parent.mkdir(parents=True, exist_ok=True)
    for n in range(0, len(shots), most):
        some = shots[n:n + most]; rows = -(-len(some) // across); sheet = np.full((rows * (ch + 34) + 6, across * (cw + 6) + 6, 3), 18, "u1")
        for i, s in enumerate(some):
            pic = cv2.resize(film.frame(s["from"] + (s["to"] - s["from"]) * 2 // 3, False), (cw, ch), interpolation=cv2.INTER_AREA); x, y = 6 + i % across * (cw + 6), 6 + i // across * (ch + 34); sheet[y + 28:y + 28 + ch, x:x + cw] = pic; cv2.putText(sheet, str(n + i + 1), (x + 2, y + 20), cv2.FONT_HERSHEY_SIMPLEX, .55, (230, 230, 230), 1, cv2.LINE_AA)
        page = out if not n else out.with_name(f"{out.stem}-{n // most + 1}{out.suffix}"); cv2.imencode(".jpg", sheet, [1, 90])[1].tofile(str(page)); print(page, f"shots {n + 1} to {n + len(some)}")
    return 0

def card(folder):
    """Opens the critic's card for the paintings this film shows now. It lists them, and the shots whose hands have to be counted."""
    ep = batata.prepared(folder); shots = batata.painted(folder)
    if shots is None: sys.exit("this film was drawn pose by pose, not painted: it has takes and no painted shot")
    code = batata.paintings_code(ep, folder, shots); path = folder / f"drawings-{code[:12]}.json"
    if path.exists(): sys.exit(f"{path.name} already exists. A review is never overwritten")
    batata.save(path, {"code": code, "pictures": batata.paintings(ep, folder, shots), "reviewer": "", "review_mode": "self", "fresh_context": False, "passes": dict.fromkeys(batata.DRAWN, ""), "hands": [{"shot": s["id"], "who": s["who"], "fingers": None, "reads": ""} for s in ep["shots"] if s.get("who")], "issues": []}); print(f"Opened {path}"); return 0

def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("command", choices="still shot proofs film mix anchors keys alive between board card".split()); p.add_argument("folder"); p.add_argument("rest", nargs="*"); p.add_argument("--out"); p.add_argument("--plain", action="store_true", help="no captions"); p.add_argument("--frames", type=int, help="shot: show the shot this many frames long"); p.add_argument("--as", dest="name", help="shot: the name of the proof"); p.add_argument("--sound", action="store_true", help="shot: with the film's sound under it"); p.add_argument("--again", action="store_true", help="between: draw them all again"); a = p.parse_args(); folder = Path(a.folder).resolve()
    if a.command == 'proofs':
        if a.out or a.plain or a.frames is not None or a.name or a.sound or a.again:
            p.error('proofs takes only NAME FROM TO groups; sound and normal captions are included')
        return proofs(folder, a.rest)
    if a.command == "still":
        film = Film(folder); out = Path(a.out or folder / "stills"); out.mkdir(parents=True, exist_ok=True)
        for x in a.rest: f = batata.at(film.ep, x); cv2.imencode(".jpg", film.frame(f, not a.plain), [1, 93])[1].tofile(str(out / f"{f:05d}.jpg")); print(out / f"{f:05d}.jpg")
    elif a.command == "shot":
        rows = {s["id"]: s for s in batata.timeline(batata.prepared(folder))["shots"]}; (folder / "proofs").mkdir(exist_ok=True)
        for n in a.rest: render(folder, list(range(rows[n]["from"], rows[n]["from"] + (a.frames or rows[n]["to"] - rows[n]["from"]))), folder / "proofs" / f"{a.name or n}.mp4", quality=16, words=not a.plain, only=n if a.frames else None, long={n: a.frames} if a.frames else None, audio=mix(folder) if a.sound else None, start=rows[n]["from"])
    elif a.command == "keys":
        film = Film(folder); out = folder / "art" / "keys"; out.mkdir(parents=True, exist_ok=True)
        for n in a.rest:
            s = film.shots[n]; i = 0
            while (s["dir"] / f"key{i}.png").is_file():
                img = film.picture(s["dir"] / f"key{i}.png").astype("f4"); h, w = img.shape[:2]; when = str(load(s["dir"] / "job.json")["keys"][i]["f"]); k = img[..., 3:] / 255; back = sky(View(s["cams"][f"key{i}"], (w, h)), s["spec"]["sky"], s["from"]) if s["spec"].get("sky") else np.full((h, w, 3), bgr(s["spec"].get("behind", "#05060F")), "f4"); page = cv2.resize(back * (1 - k) + img[..., :3] * k, (W, H), interpolation=cv2.INTER_AREA); fires = [(l, s["points"].get(l["at"], {}).get(when)) for l in s["spec"].get("flames", []) if isinstance(l["at"], str)]; carried = s["dir"] / f"key{i}-from.png"; (out / f"{n}-{i}-from.png").unlink(missing_ok=True); carried.is_file() and cv2.imencode(".png", cv2.resize(film.picture(carried), (1008, 1792), interpolation=cv2.INTER_AREA))[1].tofile(str(out / f"{n}-{i}-from.png")); page = np.clip(film.lab(page, s["from"], merge(s["spec"], {"grade": {"grain": 0, "bloom": 0, "gain": .84, "contrast": 1.14, "vignette": .42, **s["spec"].get("key_grade", {})}, "light": []})), 0, 255).astype("u1"); cv2.imencode(".png", cv2.resize(page, (1008, 1792), interpolation=cv2.INTER_AREA))[1].tofile(str(out / f"{n}-{i}.png")); print(out / f"{n}-{i}.png"); (out / f"{n}-{i}.json").write_text(json.dumps({"shot": n, "key": i, "recipe": s["take"].get("recipe"), "cast": s["take"].get("cast")}) + "\n", encoding="utf-8"); i += 1      # what the key was drawn from, so a painting of an older take is never pinned
            [old.unlink() for old in out.glob(f"{n}-[0-9]*") if old.stem.rsplit("-", 1)[1].isdigit() and int(old.stem.rsplit("-", 1)[1]) >= i]      # keys left by an older take that had more of them
    elif a.command == "mix": mix(folder)
    elif a.command == "anchors": anchors(folder)
    elif a.command == "board": return board(folder, a.out)
    elif a.command == "card": return card(folder)
    elif a.command == "between":
        wanted = Film(folder).wanted; done = between(folder, [x for x in wanted if not a.rest or x["shot"] in a.rest], a.again)
        if not a.rest: stale(folder, {x["file"] for x in wanted})
        return done
    elif a.command == "alive":
        film = Film(folder); still = 0; written = batata.painted(folder) or {}      # counted on the lines as they are written, as the checker counts: a fire is two things, not the five it is laid as
        for n, s in film.shots.items():
            if (a.rest and n not in a.rest) or not s["spec"].get("plates"): continue
            moving = alive(written.get(n, s["spec"])); still += len(moving) < 3; print(f"{n}: {len(moving)} move. {', '.join(moving) or 'Nothing but the camera'}")
        return 1 if still else 0
    else:
        if len(a.rest) + bool(a.out) > 1: p.error("film takes one output filename")
        if a.rest or a.out: out = folder / (a.out or a.rest[0])
        else:
            taken = [int(m[1]) for m in (re.fullmatch(r"master-(\d+)\.mp4", x.name) for x in folder.glob("master-*.mp4")) if m]
            out = folder / f"master-{max(taken or [0]) + 1:02d}.mp4"
        output_mode(folder, out)      # refuse before remaking the mix, and check again when starting the encoder
        total = batata.timeline(batata.prepared(folder))["total"]
        render(folder, list(range(total)), out, mix(folder)); anchors(folder)

if __name__ == "__main__":
    for s in (sys.stdout, sys.stderr): s.reconfigure(encoding="utf-8")
    sys.exit(main())
