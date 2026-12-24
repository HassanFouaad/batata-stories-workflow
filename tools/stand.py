#!/usr/bin/env python3
"""The camera stand. It puts the finished drawings of every shot under a sky, adds air, fire, dust and lens light, writes the captions, mixes the sound and makes the film.

  still  FOLDER FRAME... [--out DIR]   finished frames as pictures, to judge the image. A frame can be a cue, such as w12+4
  shot   FOLDER SHOT...                a small silent film of single shots
  film   FOLDER [OUT.mp4]              everything
  mix    FOLDER                        the sound alone
  keys   FOLDER SHOT...                the clean key frames of a shot, ready to be painted over (art/keys)

What each shot gets is written in stand.json beside the record. Nothing here is specific to one film.
Needs numpy, OpenCV 5 (it shapes Arabic by itself) and FFmpeg. Works on Windows and Linux.
"""
import argparse, json, math, os, re, shutil, subprocess, sys, wave
from pathlib import Path
import cv2
import numpy as np

HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import batata
W, H, UP = 1080, 1920, np.array([0, 0, 1.0])


# ------------------------------------------------------------------ small things

def load(p): return json.loads(Path(p).read_text(encoding="utf-8-sig"))
def bgr(h): h = h.lstrip("#"); return np.array([int(h[i:i + 2], 16) for i in (4, 2, 0)], "f4")
def ease(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)
def step(x, a, b): return ease((x - a) / (b - a))
WAYS = {"line": lambda t: t, "soft": lambda t: t * t * (3 - 2 * t), "slow_in": lambda t: 1 - (1 - t) ** 2.2, "slow_out": lambda t: t ** 2.2, "hold": lambda t: float(t >= 1), "over": lambda t: 1 + 2.7 * (t - 1) ** 3 + 1.7 * (t - 1) ** 2}
def merge(a, b):
    if not (isinstance(a, dict) and isinstance(b, dict)): return b
    return {k: merge(a[k], b[k]) if k in a and k in b else b.get(k, a.get(k)) for k in {**a, **b}}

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

def flame(img, x, y, size, f, seed=1, power=1.0, colour="#FFB648"):
    """A small oil flame with its light around it. x, y is the wick."""
    t = f / 24; flick = .90 + .10 * math.sin(t * 13 + seed) * math.sin(t * 7.3 + 2 * seed) + .05 * math.sin(t * 29 + seed); lean = .10 * math.sin(t * 3.1 + seed) + .05 * math.sin(t * 8.7 + 2 * seed); h, w = size * (1.0 + .10 * math.sin(t * 11 + seed)), size * .36; add(img, x, y - size * .4, size * 7.0, bgr(colour) * .34 * power * flick); add(img, x, y - size * .4, size * 2.1, bgr("#FFD99A") * .40 * power * flick)
    x0, x1, y0, y1 = max(0, int(x - size)), min(img.shape[1], int(x + size)), max(0, int(y - h * 1.15)), min(img.shape[0], int(y + size * .2))
    if x1 <= x0 or y1 <= y0: return
    X, Y = np.meshgrid(np.arange(x0, x1) + .5 - x, y - np.arange(y0, y1) - .5); v = Y / h; mid = lean * size * np.clip(v, 0, 1) ** 1.6 + .035 * size * np.sin(v * 9 - t * 17) * np.clip(v, 0, 1); wide = w * np.clip(v + .10, 0, 1) ** .55 * np.clip(1 - v, 0, 1) ** .75 * 1.5 + 1e-3; q = np.abs(X - mid) / wide; a = np.clip((1.05 - q) * wide / 1.3, 0, 1) * (v > -.09) * (v < 1); core = np.clip((.60 - q) / .3, 0, 1) * np.clip(1.15 - v * 1.25, 0, 1); col = bgr("#FF8A2B") + (bgr("#FFF3C4") - bgr("#FF8A2B")) * core[..., None]; col = col + (bgr("#5D86C9") - col) * (np.clip(.16 - v, 0, .16) / .16 * .7)[..., None]; a = (a * (.62 + .38 * core) * min(1, power * 1.2))[..., None]; part = img[y0:y1, x0:x1]; part[:] = part * (1 - a) + col * a

_spot = {}
def add(img, x, y, r, colour):
    """Soft round light, added to what is there."""
    r = max(1.5, float(r)); n = 129
    if n not in _spot: g = np.linspace(-1, 1, n); q = np.sqrt(g[None] ** 2 + g[:, None] ** 2); _spot[n] = (np.clip(1 - q, 0, 1) ** 2.2).astype("f4")
    x0, x1, y0, y1 = int(math.floor(x - r)), int(math.ceil(x + r)), int(math.floor(y - r)), int(math.ceil(y + r)); a0, a1, b0, b1 = max(0, x0), min(img.shape[1], x1), max(0, y0), min(img.shape[0], y1)
    if a1 <= a0 or b1 <= b0: return
    k = (n - 1) / (2 * r); m = np.array([[1 / k, 0, x - r - a0], [0, 1 / k, y - r - b0]], "f4"); img[b0:b1, a0:a1] += cv2.warpAffine(_spot[n], m, (a1 - a0, b1 - b0), flags=cv2.INTER_LINEAR)[..., None] * np.asarray(colour, "f4")

def dust(img, spec, f, seed):
    """Motes that hang in the light, some of them out of focus."""
    r = np.random.default_rng(seed); n = spec.get("count", 60); t = f / 24; p = r.uniform(0, 1, (n, 6)); c = bgr(spec.get("colour", "#E9F2E2")); wind = spec.get("wind", [14, -5]); x0, y0, x1, y1 = spec.get("box", [0, 0, 1, 1])
    for a, b, z, w, q, v in p:
        z = .4 + z * 1.4; x = ((a + (wind[0] * z * t + 16 * math.sin(t * (.5 + w) + 6.28 * q)) / W) % 1.1) - .05; y = ((b + (wind[1] * z * t + 12 * math.sin(t * (.4 + q) + 6.28 * w)) / H) % 1.1) - .05; size = spec.get("size", 2.6) * z ** 2 * (1 if v < .86 else 4.5); add(img, (x0 + x * (x1 - x0)) * W, (y0 + y * (y1 - y0)) * H, size * 1.9, c * spec.get("power", .5) * (.35 + .65 * w) * (1 if v < .86 else .16) * (.7 + .3 * math.sin(t * 2.2 * (1 + w) + 9 * q)))

def mist(img, spec, f):
    y = np.linspace(0, 1, img.shape[0] // 4, dtype="f4")[:, None]; x = np.arange(img.shape[1] // 4, dtype="f4")[None]; t = f / 24; a, b, c = spec.get("from", .5), spec.get("full", .8), spec.get("to", 1.05); band = step(y, a, b) * (1 - step(y, b + (c - b) * .4, c)) if c < 1.0 else step(y, a, b); X, Y = np.broadcast_arrays(x, y * img.shape[0] / 4); n = sample(clouds(1024, spec.get("seed", 14)), X * 1.5 + t * spec.get("drift", 11), Y * 3.2) * .6 + sample(clouds(1024, 15), X * 2.6 - t * spec.get("drift", 11) * .6, Y * 5) * .4; m = np.clip(band * (.52 + .75 * n), 0, 1) * spec.get("thick", .3); m = cv2.resize(m.astype("f4"), (img.shape[1], img.shape[0]), interpolation=cv2.INTER_LINEAR)[..., None]; img *= 1 - m; img += bgr(spec.get("colour", "#8FBFCB")) * m

def beam(img, spec, f):
    """A shaft of light through dusty air. at is where it enters, to is where it points, in parts of the frame."""
    k = 4; h, w = img.shape[0] // k, img.shape[1] // k; X, Y = np.meshgrid((np.arange(w) + .5) / w * W, (np.arange(h) + .5) / h * H); a, b = np.array(spec["at"]) * (W, H), np.array(spec["to"]) * (W, H); d = (b - a) / np.linalg.norm(b - a); along = (X - a[0]) * d[0] + (Y - a[1]) * d[1]; off = -(X - a[0]) * d[1] + (Y - a[1]) * d[0]; far = np.linalg.norm(b - a); wide = spec.get("wide", .12) * W * (1 + spec.get("open", .9) * np.clip(along, 0, None) / far); e = np.clip(1 - np.abs(off) / wide, 0, 1) ** .8 * (along > -40) * np.exp(-np.clip(along, 0, None) / far * spec.get("fall", 1.1)); n = .78 + .30 * sample(clouds(1024, 41), off / wide * 60 + 200, along * .10 + f * .25) + .16 * sample(clouds(1024, 42), X * .5 + f * .5, Y * .5); img += cv2.resize((e * n * spec.get("power", .3)).astype("f4"), (img.shape[1], img.shape[0]), interpolation=cv2.INTER_LINEAR)[..., None] * bgr(spec.get("colour", "#CFE8E0"))

def flying(img, spec, f, where):
    """Things thrown or poured: chips from a chisel, grain, sparks, sand. They follow gravity and are the same every time."""
    r = np.random.default_rng(spec.get("seed", 3)); kind = spec["kind"]; pre = {"chips": (26, 620, 1500, .8, 9, -90, 120), "sparks": (30, 520, 500, .6, 2.6, -90, 120), "grain": (240, 60, 1500, .9, 6, 90, 24), "puff": (14, 60, -30, 1.3, 60, -90, 160), "embers": (22, 60, -70, 2.4, 2.6, -90, 60)}[kind]; n, fast, pull, life, size, way, spread = (spec.get(k, v) for k, v in zip(("count", "speed", "pull", "life", "size", "way", "spread"), pre)); cols = [bgr(c) for c in spec.get("colours", {"chips": ["#E6D9B4", "#B9AA84", "#8D8468"], "sparks": ["#FFD27A", "#FF9A3D"], "grain": ["#F2C35B", "#D99A35", "#FFE09A"], "puff": ["#C9C0A4"], "embers": ["#FFB347", "#FF7B2E"]}[kind])]
    for start in spec["starts"]:
        for i in range(n):
            q = r.uniform(0, 1, 8); born = start + (q[0] * spec.get("last", 0) if spec.get("last") else q[0] * 1.5); age = (f - born) / 24
            if not 0 <= age < life * (.5 + .5 * q[1]): continue
            x, y = where(spec["at"], start if spec.get("fixed", True) else int(born)); x += (q[2] - .5) * spec.get("wide", 8); a = math.radians(way + (q[3] - .5) * spread); v = fast * (.35 + .75 * q[4]); x += math.cos(a) * v * age * (1 - .25 * age); y += math.sin(a) * v * age + .5 * pull * age * age; left = 1 - age / (life * (.5 + .5 * q[1])); c = cols[int(q[5] * len(cols)) % len(cols)]
            floor = spec.get("floor");
            if floor and y > floor * H: y = floor * H - abs(math.sin(q[6] * 9 + age * 14)) * 6 * left
            if kind == "puff": add_over(img, x, y, size * (.5 + 1.6 * (1 - left)), c, .22 * left * spec.get("power", 1))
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

_word = {}
def word(text, path, size, weight, fill, edge="#111318", thick=6):
    """One word as a picture with its outline. Returns the picture, its left bearing and the baseline."""
    key = (text, str(path), size, weight, fill, edge, thick)
    if key not in _word:
        x, y, w, h = cv2.getTextSize((4000, 1000), text, (400, 400), font(path), size, weight); pad = thick + 6; m = np.zeros((h + 2 * pad, w + 2 * pad, 3), np.uint8); cv2.putText(m, text, (400 - x + pad, 400 - y + pad), (255, 255, 255), font(path), size, weight); m = m[..., 0]; big = cv2.GaussianBlur(cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * thick + 1,) * 2)), (0, 0), .7) if thick else m; a = np.maximum(big, m).astype("f4") / 255; c = m.astype("f4")[..., None] / 255; _word[key] = (np.dstack([(bgr(edge) * (1 - c) + bgr(fill) * c), a[..., None] if a.ndim == 2 else a]), x - 400 - pad, y - 400 - pad, w)
    return _word[key]

def lay(page, pic, x, y, a=1.0, size=1.0):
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


# ------------------------------------------------------------------ one finished frame

class Film:
    def __init__(self, folder):
        self.dir = Path(folder); self.ep = batata.prepared(self.dir); self.tl = batata.timeline(self.ep); self.spec = load(self.dir / "stand.json"); self.shots = {}; self.cache = {}; font_file = next((self.dir / a["file"] for a in self.ep.get("assets", []) if str(a.get("file", "")).lower().endswith((".ttf", ".otf"))), None) or HERE.parent / "library" / "fonts" / "Cairo-Variable.ttf"
        self.words = {"size": 64, "weight": 800, "line": 1.45, "fill": "#FFFFFF", "key": "#F2A93B", "edge": "#111318", "thick": 6, "font": font_file, **self.spec.get("captions", {})}
        for s in self.tl["shots"]:
            d = self.dir / "drawn" / s["id"]; take = load(d / "take.json") if (d / "take.json").exists() else None; self.shots[s["id"]] = dict(s, dir=d, take=take, report=load(d / "report.json") if take else {}, cams=load(d / "camera.json") if (d / "camera.json").exists() else {}, points=load(d / "anchors.json") if take else {}, spec=self.timed(merge(self.spec.get("all", {}), self.spec.get("shots", {}).get(s["id"], {})), s["from"]))

    def timed(self, x, first):
        """Any 'when' becomes a frame of the film: a number counts from the start of the shot, a name is a cue."""
        go = lambda v: first + v if isinstance(v, int) else batata.at(self.ep, v)
        if isinstance(x, dict): return {**{k: self.timed(v, first) for k, v in x.items() if k not in ("when", "starts", "until")}, **({"f": go(x["when"])} if "when" in x else {}), **({"starts": [go(v) for v in x["starts"]]} if "starts" in x else {}), **({"until": go(x["until"])} if "until" in x else {})}
        return [self.timed(v, first) for v in x] if isinstance(x, list) else x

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

    def seen_from(self, s, name):
        """The camera of a drawing. A frame between two drawings is seen from half way between their cameras."""
        cams, on, n = s["cams"], s["take"]["on"], int(name)
        if name in cams: return cams[name]
        a, b = cams.get(f"{n // on * on:04d}"), cams.get(f"{(n // on + 1) * on:04d}")
        if not (a and b): return a or next(iter(cams.values()))
        t = n % on / on; return {k: [p + (q - p) * t for p, q in zip(a[k], b[k])] if isinstance(a[k], list) else a[k] + (b[k] - a[k]) * t for k in a}

    def moved(self, s, f, w, h):
        """The flat camera move on top of the drawn one: zoom, shift, an unsteady hand and a knock."""
        q = s["spec"]; rows = q.get("move", []); z = keyed(rows, f, "zoom", 1.0); cx, cy = keyed(rows, f, "at", [.5, .5]); a = keyed(rows, f, "turn", 0.0); hold = q.get("hand", 1.5); dx, dy = hand(f, 1.7) * hold, hand(f, 4.1) * hold; a += hand(f, 8.3, 1.6) * hold * .012
        for k in q.get("knock", []): age = f - k["f"]; p = k.get("power", 9) * math.exp(-age / 3.2) if age >= 0 else 0; dx += p * math.sin(age * 2.5); dy += p * math.cos(age * 3.1 + .6)
        base = max(W / w, H / h) if not q.get("roomy") else 1.0; base = 1.0 if w > W else base; k = base * z * (1 + .0035 * hold / 1.5); c, sn = math.cos(math.radians(a)) * k, math.sin(math.radians(a)) * k; px, py = cx * w, cy * h; return np.array([[c, -sn, W / 2 - c * px + sn * py + dx], [sn, c, H / 2 - sn * px - c * py + dy]], "f4")

    def frame(self, f, words=True):
        s = next((x for x in self.shots.values() if x["from"] <= f < x["to"]), list(self.shots.values())[-1]); q = s["spec"]
        if s["take"]:
            img, name = self.drawing(s, f); h, w = img.shape[:2]; cam = self.seen_from(s, name); a = img[..., 3:] / 255
            if q.get("sky") and a.min() < .999:
                fixed = len({json.dumps(c) for c in s["cams"].values()}) == 1; key = ("sky", s["id"], f // 3 if fixed else f)
                if key not in self.cache: self.cache = {k: v for k, v in self.cache.items() if not (isinstance(k, tuple) and k[0] == "sky")}; self.cache[key] = sky(View(cam, (w, h)), q["sky"], f)
                page = self.cache[key] * (1 - a) + img[..., :3] * a
            else: page = img[..., :3] * a + bgr(q.get("behind", "#05060F")) * (1 - a)
        else: page = np.full((H, W, 3), bgr(q.get("behind", "#05060F")), "f4"); name, w, h = "0000", W, H
        M = self.moved(s, f, w, h); page = cv2.warpAffine(page, M, (W, H), flags=cv2.INTER_AREA if w > W * 1.3 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        def where(p, at=None):
            """A point: parts of the frame, or a name from the drawing such as lamp0 or chisel.tip."""
            if not isinstance(p, str): return p[0] * W, p[1] * H
            row = s["points"].get(p, {}); now = (f if at is None else at) - s["from"]; n = max((int(k) for k in row if int(k) <= now), default=min(map(int, row), default=0)); x, y = row.get(str(n), [W / 2, H / 2])[:2]; later = min((int(k) for k in row if int(k) > now), default=None)
            if later is not None and n <= now and later - n <= s["take"]["on"]: x2, y2 = row[str(later)][:2]; t = (now - n) / (later - n); x, y = x + (x2 - x) * t, y + (y2 - y) * t      # between two drawings a point is on its way too
            return M[0, 0] * x + M[0, 1] * y + M[0, 2], M[1, 0] * x + M[1, 1] * y + M[1, 2]
        for m in q.get("mist", []): mist(page, m, f)
        for b in q.get("beams", []): beam(page, b, f)
        for t in q.get("flying", []): flying(page, t, f, where)
        for l in q.get("flames", []):
            if keyed(l.get("keys", []), f, "power", l.get("power", 1)) > .02: x, y = where(l["at"]); flame(page, x, y, l.get("size", 40) * M[0, 0], f, l.get("seed", 1), keyed(l.get("keys", []), f, "power", l.get("power", 1)), l.get("colour", "#FFB648"))
        for l in q.get("glows", []): x, y = where(l["at"]); add(page, x, y, l["size"], bgr(l.get("colour", "#FFC46B")) * keyed(l.get("keys", []), f, "power", l.get("power", .3)) * (1 + l.get("flicker", 0) * hand(f, 5, .25)))
        if q.get("dust"): dust(page, q["dust"], f, 7)
        page = self.lab(page, f, q)
        for t in self.tl["texts"]:
            if t["from"] <= f < t["to"]: label(page, t, f, self.words)
        if words and self.tl["burn_captions"]:
            for c in self.tl["captions"]:
                if c["from"] <= f < c["to"]: caption(page, c, self.tl["caption_box"], f, self.words)
        return np.clip(page + .5, 0, 255).astype("u1")

    def lab(self, page, f, q):
        """Lens glow, colour, dark corners and film grain."""
        g = {"bloom": .30, "bloom_at": 168, "contrast": 1.07, "saturation": 1.06, "lift": "#060A18", "vignette": .34, "grain": 3.2, "gain": 1.0, **q.get("grade", {})}; small = cv2.resize(page, (W // 4, H // 4), interpolation=cv2.INTER_AREA); hot = np.clip(small - g["bloom_at"], 0, None)
        if g["bloom"]: glow = cv2.GaussianBlur(hot, (0, 0), 5) * .9 + cv2.GaussianBlur(hot, (0, 0), 22) * 1.3; page = page + cv2.resize(glow, (W, H), interpolation=cv2.INTER_LINEAR) * g["bloom"]
        tint = keyed(q.get("light", []), f, "gain", g["gain"]); page = page * (np.array(tint[::-1], "f4") if isinstance(tint, list) else tint); x = page / 255; x = np.clip(x, 0, 1.4); x = np.where(x > .82, .82 + (1 - np.exp(-(x - .82) / .18)) * .18, x); x = (x - .5) * g["contrast"] + .5; grey = x @ np.array([.114, .587, .299], "f4"); x = grey[..., None] + (x - grey[..., None]) * g["saturation"]; low = bgr(g["lift"]) / 255; x = low + x * (1 - low)
        if "edge" not in self.cache: yy, xx = np.mgrid[0:H, 0:W].astype("f4"); self.cache["edge"] = (step(np.hypot((xx / W - .5) * 1.05, (yy / H - .47) * .98), .30, .80)[..., None]).astype("f4")
        x = x * (1 - self.cache["edge"] * g["vignette"])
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
def _open(folder): global _film; _film = Film(folder); cv2.setNumThreads(1)
def _one(job): f, words = job; return cv2.cvtColor(_film.frame(f, words), cv2.COLOR_BGR2RGB).tobytes()

def render(folder, frames, out, audio=None, quality=14, words=True):
    import multiprocessing as mp
    fps = batata.read(Path(folder))["fps"]; cmd = [ffmpeg(), "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-"] + (["-i", str(audio)] if audio else []) + ["-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "slow", "-crf", str(quality), "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv", "-frames:v", str(len(frames))] + (["-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-shortest"] if audio else []) + ["-movflags", "+faststart", str(out)]
    pipe = subprocess.Popen(cmd, stdin=subprocess.PIPE); many = max(1, min(8, (os.cpu_count() or 2) - 1))
    with mp.get_context("spawn").Pool(many, _open, (str(folder),)) as pool:
        for raw in pool.imap(_one, [(f, words) for f in frames], chunksize=4): pipe.stdin.write(raw)
    pipe.stdin.close()
    if pipe.wait(): sys.exit("FFmpeg stopped")
    print("wrote", out, f"{len(frames)} frames")

def anchors(folder):
    """Where every measured point ends up in the film, after the flat camera move, for the checker."""
    film, out = Film(folder), {}
    for s in film.shots.values():
        if not s["take"]: continue
        img = film.picture(s["dir"] / s["take"]["drawings"][0]["file"]); h, w = img.shape[:2]
        for f in range(s["from"], s["to"]):
            M = film.moved(s, f, w, h); n = str((f - s["from"]) // s["take"]["on"] * s["take"]["on"])
            for name, row in s["points"].items():
                if n in row: x, y = row[n][:2]; out.setdefault(f"{s['id']}.{name}", {})[str(f)] = [round(float(M[0, 0] * x + M[0, 1] * y + M[0, 2]), 2), round(float(M[1, 0] * x + M[1, 1] * y + M[1, 2]), 2)]
    (film.dir / "anchors.json").write_text(json.dumps(out), encoding="utf-8"); print(len(out), "points in anchors.json")

def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("command", choices="still shot film mix anchors keys".split()); p.add_argument("folder"); p.add_argument("rest", nargs="*"); p.add_argument("--out"); p.add_argument("--plain", action="store_true", help="no captions"); a = p.parse_args(); folder = Path(a.folder)
    if a.command == "still":
        film = Film(folder); out = Path(a.out or folder / "stills"); out.mkdir(parents=True, exist_ok=True)
        for x in a.rest: f = batata.at(film.ep, x); cv2.imencode(".jpg", film.frame(f, not a.plain), [1, 93])[1].tofile(str(out / f"{f:05d}.jpg")); print(out / f"{f:05d}.jpg")
    elif a.command == "shot":
        rows = {s["id"]: s for s in batata.timeline(batata.prepared(folder))["shots"]}; (folder / "proofs").mkdir(exist_ok=True)
        for n in a.rest: render(folder, list(range(rows[n]["from"], rows[n]["to"])), folder / "proofs" / f"{n}.mp4", quality=16, words=not a.plain)
    elif a.command == "keys":
        film = Film(folder); out = folder / "art" / "keys"; out.mkdir(parents=True, exist_ok=True)
        for n in a.rest:
            s = film.shots[n]; i = 0
            while (s["dir"] / f"key{i}.png").is_file():
                img = film.picture(s["dir"] / f"key{i}.png").astype("f4"); h, w = img.shape[:2]; k = img[..., 3:] / 255; back = sky(View(s["cams"][f"key{i}"], (w, h)), s["spec"]["sky"], s["from"]) if s["spec"].get("sky") else np.full((h, w, 3), bgr(s["spec"].get("behind", "#05060F")), "f4"); page = cv2.resize(back * (1 - k) + img[..., :3] * k, (W, H), interpolation=cv2.INTER_AREA); page = np.clip(film.lab(page, s["from"], merge(s["spec"], {"grade": {"grain": 0, "bloom": 0, "gain": .84, "contrast": 1.14, "vignette": .42, **s["spec"].get("key_grade", {})}, "light": []})), 0, 255).astype("u1"); cv2.imencode(".png", cv2.resize(page, (1008, 1792), interpolation=cv2.INTER_AREA))[1].tofile(str(out / f"{n}-{i}.png")); print(out / f"{n}-{i}.png"); (out / f"{n}-{i}.json").write_text(json.dumps({"shot": n, "key": i, "recipe": s["take"].get("recipe"), "cast": s["take"].get("cast")}) + "\n", encoding="utf-8"); i += 1      # what the key was drawn from, so a painting of an older take is never pinned
            [old.unlink() for old in out.glob(f"{n}-[0-9]*") if old.stem.rsplit("-", 1)[1].isdigit() and int(old.stem.rsplit("-", 1)[1]) >= i]      # keys left by an older take that had more of them
    elif a.command == "mix": mix(folder)
    elif a.command == "anchors": anchors(folder)
    else:
        total = batata.timeline(batata.prepared(folder))["total"]; taken = [int(m[1]) for m in (re.fullmatch(r"master-(\d+)\.mp4", x.name) for x in folder.glob("master-*.mp4")) if m]; out = Path(a.rest[0]) if a.rest else folder / f"master-{max(taken or [0]) + 1:02d}.mp4"; render(folder, list(range(total)), out, mix(folder)); anchors(folder)

if __name__ == "__main__":
    for s in (sys.stdout, sys.stderr): s.reconfigure(encoding="utf-8")
    sys.exit(main())
