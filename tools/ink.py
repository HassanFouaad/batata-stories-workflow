"""Turns Blender's layers into a flat 2D drawing: pen lines with pressure, two tones, hatching, and marks that stay on the face.

  python tools/ink.py raw/0012.exr raw/0012.json        writes the PNG named in the JSON and deletes the raw layers
Needs numpy and opencv-python-headless.
"""
import json, math, os, struct, sys
from pathlib import Path
import cv2
import numpy as np

REGIONS = "skin face lips nail white iris lash linen sash hair wood metal stone clay paper cloth_a cloth_b leather floor wall".split() + [f"own{i}" for i in range(1, 9)] + ["painted", "leaf", "glass", "gold", "rope", "grain", "strand"]
INDEX = {name: i + 1 for i, name in enumerate(REGIONS)}
is_in = lambda m, *names: np.isin(m, [i for n in names for r, i in INDEX.items() if r == n or n == "own" and r.startswith("own")])

OLD = {"IndexMA": "Material Index", "IndexOB": "Object Index", "DiffDir": "Diffuse Direct"}           # what Blender 4 calls three of the layers

def read_exr(path):
    """An uncompressed, single-part EXR, the way rig.py saves it."""
    raw = Path(path).read_bytes(); magic, version = struct.unpack_from("<II", raw, 0)
    if magic != 20000630 or version & 0x1A00: raise ValueError(f"{path}: not a plain EXR. Interleaved output has to be on")
    p, head = 8, {}
    def text(p): end = raw.index(b"\0", p); return raw[p:end].decode(), end + 1
    while raw[p]:
        name, p = text(p); _, p = text(p); size, = struct.unpack_from("<i", raw, p); head[name] = raw[p + 4:p + 4 + size]; p += 4 + size
    if head["compression"][0]: raise ValueError(f"{path}: compressed. Set the codec to NONE")
    x0, y0, x1, y1 = struct.unpack("<4i", head["dataWindow"]); w, h, chans, q, table = x1 - x0 + 1, y1 - y0 + 1, [], 0, head["channels"]
    while table[q]: end = table.index(b"\0", q); chans.append((table[q:end].decode(), {0: "<u4", 1: "<f2", 2: "<f4"}[struct.unpack_from("<i", table, end + 1)[0]])); q = end + 17
    row = np.dtype([("y", "<i4"), ("n", "<i4")] + [(f"c{i}", k, (w,)) for i, (_, k) in enumerate(chans)]); rows = np.frombuffer(raw, row, h, p + 1 + 8 * h)
    layer = lambda n: ".".join((OLD.get(n.split(".")[-2], n.split(".")[-2]), n.split(".")[-1])); return {layer(n): rows[f"c{i}"].astype("f4") for i, (n, _) in enumerate(chans) if "." in n}

def pair(c):
    """A colour and its shade. One colour is enough: the shade is darker and a little cooler."""
    if isinstance(c, (list, tuple)): return bgr(c[0]), bgr(c[1])
    return bgr(c), bgr(c) * np.array([.66, .56, .50], "f4")

def bgr(h): return np.array([int(h[i:i + 2], 16) for i in (5, 3, 1)], "f4")
def noise(h, w, cell, rng): return cv2.resize(rng.standard_normal((int(h // cell) + 3, int(w // cell) + 3)).astype("f4"), (w, h), interpolation=cv2.INTER_CUBIC)

# ------------------------------------------------------------------ lines

def edges(fields, low, high):
    """fields are (dx, dy) slopes. In each pixel the steepest one counts."""
    dx, dy = fields[0]
    for ex, ey in fields[1:]: m = ex * ex + ey * ey > dx * dx + dy * dy; dx = np.where(m, ex, dx); dy = np.where(m, ey, dy)
    f = lambda a: np.clip(a * 1000, -32000, 32000).astype(np.int16); out = cv2.Canny(f(dx), f(dy), low * 1000, high * 1000, L2gradient=True) > 0
    out[:3] = out[-3:] = False; out[:, :3] = out[:, -3:] = False
    return out

def slope(a, s=1):
    dx = np.zeros_like(a); dy = np.zeros_like(a); dx[:, s:-s] = a[:, 2 * s:] - a[:, :-2 * s]; dy[s:-s] = a[2 * s:] - a[:-2 * s]
    return dx, dy

def trace(mask, shortest, reach):
    """Follow one-pixel lines, then join pieces that clearly belong together."""
    ys, xs = np.nonzero(mask); left = set(zip(xs.tolist(), ys.tolist())); paths = []; around = ((1, 0), (0, 1), (-1, 0), (0, -1), (1, 1), (-1, 1), (-1, -1), (1, -1))
    near = lambda p: [(p[0] + x, p[1] + y) for x, y in around if (p[0] + x, p[1] + y) in left]
    for first in [p for p in left if len(near(p)) == 1] + sorted(left):
        if first not in left: continue
        path, p, d = [first], first, None; left.discard(first)
        while True:
            opts = near(p)
            if not opts: break
            if d: opts.sort(key=lambda q: -((q[0] - p[0]) * d[0] + (q[1] - p[1]) * d[1]) / math.hypot(q[0] - p[0], q[1] - p[1]))
            q = opts[0]
            if d and ((q[0] - p[0]) * d[0] + (q[1] - p[1]) * d[1]) / math.hypot(q[0] - p[0], q[1] - p[1]) < -.2: break
            back = path[max(0, len(path) - 6)]; path.append(q); left.discard(q); n = math.hypot(q[0] - back[0], q[1] - back[1]) or 1; d = ((q[0] - back[0]) / n, (q[1] - back[1]) / n); p = q
        if len(path) > 3: paths.append(np.array(path, "f4"))
    way = lambda p: (p[-1] - p[-min(len(p), 14)]) / (np.linalg.norm(p[-1] - p[-min(len(p), 14)]) + 1e-6)
    paths.sort(key=len, reverse=True); done = []
    while paths:
        a = paths.pop(0); grown = True
        while grown:
            grown = False
            for flip in (False, True):
                if flip: a = a[::-1]
                best = None
                for i, b in enumerate(paths):
                    for c in (b, b[::-1]):
                        gap = c[0] - a[-1]; n = float(np.hypot(*gap))
                        if n < reach and way(a) @ -way(c[::-1]) > .80 and (n < 3 or way(a) @ (gap / n) > .6) and (best is None or n < best[0]): best = (n, i, c)
                if best: a = np.vstack([a, best[2]]); paths.pop(best[1]); grown = True
        done.append(a)
    return [p for p in done if len(p) >= shortest]

def soften(path, sigma):
    r = int(sigma * 3); k = np.exp(-.5 * (np.arange(-r, r + 1) / sigma) ** 2); k /= k.sum()
    if len(path) <= r + 1: return path
    pad = np.vstack([2 * path[0] - path[1:r + 1][::-1], path, 2 * path[-1] - path[-r - 1:-1][::-1]]); return np.stack([np.convolve(pad[:, i], k, "valid") for i in (0, 1)], 1)

def stroke(canvas, path, width, light, rng, u, lost=.8, taper=.25):
    """One line: thin at both ends, there in the shade and nearly gone in the light."""
    p = soften(path, 2.0 * u)[::3]
    if len(p) < 4: return
    t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-6; n = np.stack([-t[:, 1], t[:, 0]], 1); h, w = light.shape
    def lit(o): q = np.round(p + n * o).astype(int); return light[np.clip(q[:, 1], 0, h - 1), np.clip(q[:, 0], 0, w - 1)]
    shade = np.convolve(np.pad(1 - np.minimum(lit(5 * u), lit(-5 * u)), 6, "edge"), np.ones(13) / 13, "valid"); s = np.linspace(0, 1, len(p)); lead = min(.5, 13 * u / len(path) + .02)
    ends = np.clip(np.minimum(s, 1 - s) / lead, 0, 1) ** .7; closed = np.linalg.norm(p[0] - p[-1]) < 6 * u
    if closed: ends[:] = 1
    knots = max(4, len(p) // 14); half = width / 2 * (taper + (1 - taper) * ends) * (1 - lost + lost * np.clip(shade * 1.25, 0, 1)) * np.interp(s, np.linspace(0, 1, knots), rng.normal(1, .09, knots))
    cv2.fillPoly(canvas, [np.round(np.vstack([p + n * half[:, None], (p - n * half[:, None])[::-1]]) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)

# ------------------------------------------------------------------ the face

def piece(p, a, b): d = b - a; t = np.clip(((p - a) @ d) / max(1e-12, d @ d), 0, 1); return np.linalg.norm(p - (a + t[..., None] * d), axis=-1), t

def ramp(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def paint_face(m, P, who, here, stub, marks, step, hair_edge=0):
    """Hairline, brows, beard and wrinkles, worked out in the head's own space, so they stay put when he turns. step is how much skin one pixel covers."""
    H = np.array(who["head"], "f4"); q = P[here] @ H[:3, :3].T + H[:3, 3]; lm = {k: np.array(v, "f4") for k, v in who["marks"].items()}; ids = m[here].copy()
    eye, ear = (lm["eye.L"] + lm["eye.R"]) / 2, lm["ear"]; gap = abs(lm["eye.L"][0] - lm["eye.R"][0]); inner = lm["brow1.L"]; hair = who.get("hair", {}); ax = np.abs(q[:, 0]); skin = ids == INDEX["face"]
    rough = .0010 * np.sin(q[:, 0] * 1400) * np.sin(q[:, 1] * 900 + 1) + .0007 * np.sin(q[:, 0] * 3100 + q[:, 2] * 2100) + hair_edge * (np.sin(q[:, 0] * 420 + 3 * np.sin(q[:, 1] * 260)) + np.sin(q[:, 1] * 510 + q[:, 0] * 330))
    grown = who.get("strands", [])                                 # what hair.py has made of real hairs. Under those the paint is only a soft shade
    if hair.get("style", "cropped") != "bald":
        up, bend = hair.get("line", (1.15, 1.6)); front = eye[2] + gap * up; back = q[:, 1] - ear[1]; temple = ear[2] + gap * .35
        line = np.where(back < 0, front + (temple - front) * np.clip((q[:, 1] - inner[1]) / (ear[1] - inner[1]), 0, 1) ** bend, np.maximum(temple - back * 8, ear[2] - gap * .55)) + rough
        ringed = np.linalg.norm((q[:, 1:] - ear[1:]) * (1, .8), axis=1) < gap * .58; ids[(q[:, 2] > line + .0035 * ("scalp" in grown)) & ~(ringed & (ax > abs(ear[0]) * .90)) & skin] = INDEX["hair"]
    mk = np.zeros(len(q), np.uint8); thick = who.get("brow", .0042); lift = who.get("brow_lift", 0)
    for s in "LR":                                                 # one tapered stroke from the nose out to the temple
        a, b, c = (lm[f"brow{i}.{s}"] for i in (1, 2, 3)); mid = 2 * b - (a + c) / 2; t = np.linspace(0, 1, 13)[:, None]; pts = (1 - t) ** 2 * a + 2 * t * (1 - t) * mid + t * t * c; best = np.full(len(q), 9.0, "f4"); along = np.zeros(len(q), "f4"); flat = np.array([1, .2, 1])
        for i in range(12): d, k = piece(q * flat, pts[i] * flat, pts[i + 1] * flat); near = d < best; best = np.where(near, d, best); along = np.where(near, (i + k) / 12, along)
        mk[(best < thick * np.interp(along, (0, .12, .5, 1), (.50, .95, 1, .12))) & (q[:, 1] < ear[1] - gap * .5)] = 4 if "brow" in grown else 1
    age = who.get("wrinkles", 0); mouth, nose, chin = lm["mouth"], lm["nose"], lm["chin"]
    if age:
        thin = .00045 + .0004 * age
        for j, rise in enumerate((.42, .64, .86)):
            wave = inner[2] + gap * rise + .002 * np.cos(q[:, 0] / gap * 3 + j); mk[(np.abs(q[:, 2] - wave) < thin * (1 - (ax / (gap * (.95 - .15 * j))) ** 2)) & (q[:, 1] < ear[1] - gap) & (ids != INDEX["hair"])] = 2
        for sg in (1, -1):
            flat = np.array([1, .25, 1]); a = np.array([sg * gap * .30, nose[1] + gap * .30, nose[2] + gap * .02]); b = np.array([sg * gap * .52, mouth[1] + gap * .12, mouth[2] - gap * .02]); d, t = piece(q * flat, a * flat, b * flat); mk[(d < thin * 1.3 * (1 - .7 * t)) & skin] = 2
            e = lm["eye.L" if sg > 0 else "eye.R"]
            for rise in (.16, .0, -.16): a = np.array([e[0] + sg * gap * .36, e[1] + gap * .32, e[2] + rise * gap * .5]); d, t = piece(q, a, a + np.array([sg * gap * .14, gap * .16, rise * gap * .7])); mk[d < thin * (1 - .6 * t)] = 2
    beard = who.get("beard", {}); full = beard.get("full", 0); lip = beard.get("moustache", 0) or full; grow = max(beard.get("stubble", 0), full, lip)
    if grow:
        X = ax / gap; soft = .0012; cheek = mouth[2] + gap * (.10 + 1.25 * ramp(X, .50, 1.45) ** 1.3) + rough * 1.5; neck = chin[2] - gap * (.42 - .30 * ramp(X, .3, 1.3)) + rough
        jaw = ramp(cheek - q[:, 2], 0, soft) * ramp(q[:, 2] - neck, 0, soft) * ramp(ear[1] - gap * .02 - q[:, 1], 0, soft) * np.maximum(ramp(X, .40, .52), ramp(mouth[2] - gap * .03 - q[:, 2], 0, soft)) * ~(np.linalg.norm((q[:, 1:] - ear[1:]) * (1, .8), axis=1) < gap * .50)
        tash = ramp(nose[2] - gap * (.09 + .95 * X ** 2.2) - q[:, 2] + rough, 0, soft) * ramp(q[:, 2] - mouth[2] + gap * (.02 + beard.get("droop", .10) * ramp(X, .34, .56)), 0, soft) * ramp(.66 - X, 0, .03) * (q[:, 1] < mouth[1] + gap * .8)
        area = np.maximum(jaw * (1 if full or beard.get("stubble") else 0), tash)
        if full or lip: ids[(np.maximum(jaw * full, tash * lip) > .5) & skin] = INDEX["hair"]
        if beard.get("stubble"):
            cell = .0019; g = np.floor(q / cell); n = g.astype(np.int64); r = lambda k: (((n[:, 0] * 73856093) ^ (n[:, 1] * 19349663) ^ (n[:, 2] * 83492791) ^ (k * 2654435)) % 9973) / 9973
            off = np.linalg.norm((q / cell - g) - np.stack([.3 + .4 * r(1), .3 + .4 * r(2), .3 + .4 * r(3)], 1), axis=1); dots = np.clip((.34 - off) / .10 + .5, 0, 1) * (r(4) < .8); far = np.clip((step / cell - .30) / .35, 0, 1)
            v = np.zeros(m.shape, "f4"); v[here] = area * (.24 + (0 if "stubble" in grown else dots * (1 - far) * .62 + far * .16)) * beard["stubble"] * (ids == INDEX["face"]); stub += v
    m[here] = ids; marks[here] = np.maximum(marks[here], mk)

# ------------------------------------------------------------------ the picture

def draw(z, meta, seed=None):
    look = meta["look"]; f = meta["frame"]; m = z["Material Index.X"].astype(np.int32); obj = z["Object Index.X"].astype(np.int32); h, w = m.shape; u = meta.get("scale", 1) * min(meta["size"]) / 1080
    N = np.dstack([z[f"Normal.{c}"] for c in "XYZ"]); P = np.dstack([z[f"Position.{c}"] for c in "XYZ"]); L = np.clip(z["Diffuse Direct.R"], 0, 1); still, live = np.random.default_rng(7), np.random.default_rng(1000 + f if look.get("boil", 1) else 7)
    ground = is_in(m, "floor", "wall"); fixed = np.isin(obj, meta.get("set", [])) & ~ground; body = (m > 0) & ~ground & ~fixed; stub = np.zeros((h, w), "f4"); marks = np.zeros((h, w), np.uint8); true_m = m.copy(); skins = {}
    skins.update({int(i): c for i, c in meta.get("things", {}).items()})
    for who in meta["people"]:
        skins[who["index"]] = {**dict.fromkeys(("skin", "face", "nail"), who.get("skin")), **who.get("colours", {})}; here = (obj == who["index"]) & is_in(m, "face", "lips")
        if here.any():
            step = float(np.median(np.abs(np.diff(P[here][:4000], axis=0)).sum(1))); paint_face(m, P, who, here, stub, marks, step)
        for spot in who.get("glint", []): marks[(m == INDEX["iris"]) & (np.linalg.norm(P - np.array(spot, "f4"), axis=2) < .0017)] = 3
    # where one thing passes in front of another. Distance along the surface normal isn't fooled by slopes
    rank = np.zeros(len(REGIONS) + 1, "f4"); rank[1:] = np.arange(1, len(REGIONS) + 1); rank[INDEX["face"]] = rank[INDEX["lips"]] = rank[INDEX["lash"]] = rank[INDEX["nail"]] = rank[INDEX["skin"]]; labels = rank[m] + (obj % 100) * 1.7
    labels[is_in(m, "nail")] += .9
    jump = [np.einsum("ijk,ijk->ij", np.roll(P, -1, ax) - np.roll(P, 1, ax), N) * 90 * u for ax in (1, 0)]
    grow = lambda a, r: cv2.dilate(a.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * max(1, round(r)) + 1,) * 2)) > 0
    outer = edges([slope(body.astype("f4"))], .5, .9); inner = edges([slope(labels), tuple(jump)], .7, 1.4) & (m > 0) & ~grow(outer, 2.2 * u)
    soft = [slope(cv2.GaussianBlur(N[..., i], (0, 0), .8 * u), max(1, round(1.1 * u))) for i in range(3)]; fold = edges(soft, look.get("fold", .40), look.get("fold", .40) * 1.7) & body & ~grow(outer | inner, 3.2 * u)
    fold &= ~is_in(m, "hair", "white", "iris", "wood", "metal") & ~is_in(true_m, "lash")
    light = cv2.GaussianBlur(L, (0, 0), 3 * u); pen = np.zeros((h, w), np.uint8); wide = look["line"]; mine = grow(body, 1.6 * u)                          # a contour can fall on either side of the edge
    for mask, size, short in ((outer, wide[0], 9), (inner, wide[1], 9), (fold, wide[2], 14)):
        for part, rng, move in ((mask & mine, live, .35), (mask & ~mine, still, 0)):
            for p in trace(part, short * u, 9 * u): stroke(pen, p + rng.normal(0, move * u, 2).astype("f4"), size * u, light, rng, u, look.get("lost", .8))
    pen = pen / 255.0
    if look["style"] == "museum": rgb, alpha = museum(look, m, obj, N, L, P, body, fixed, ground, pen, u, still, meta)
    else: rgb, alpha = pencil(look, m, obj, L, body, fixed, ground, pen, u, still, stub, marks, true_m, skins)
    out = np.dstack([np.clip(rgb, 0, 255), np.clip(alpha, 0, 1) * 255]); W, H = meta["size"]; k = meta.get("scale", 1); x, y = (round(v / k) for v in meta.get("crop", (0, 0))[:2])
    small = cv2.resize(out, (round(w / k), round(h / k)), interpolation=cv2.INTER_AREA) if k != 1 else out; page = np.zeros((H, W, 4), np.uint8); part = page[y:y + small.shape[0], x:x + small.shape[1]]; part[:] = small[:part.shape[0], :part.shape[1]]
    return page

def pencil(look, m, obj, L, body, fixed, ground, pen, u, rng, stub, marks, true_m, skins):
    h, w = m.shape; c = look["colours"]; push = noise(h, w, 26 * u, rng) * .03 * ~ground; lit = L + np.where(is_in(m, "face", "lips"), look.get("face_fill", .08), 0) * (L > .02); dark = np.clip((look.get("shadow_at", .38) + push - lit) / .03 + .5, 0, 1); img = np.empty((h, w, 3), "f4"); img[:] = bgr(look["paper"])
    for name, i in INDEX.items():
        on = m == i
        if name in c and on.any(): a, b = pair(c[name]); k = dark[on][:, None]; img[on] = a * (1 - k) + b * k
    for i, own in skins.items():                                   # this person's own skin, hair and clothes
        for name, tones in own.items():
            on = (obj == i) & is_in(m, name)
            if tones and on.any(): a, b = pair(tones); a = np.minimum(a, bgr(look["paper"])); k = dark[on][:, None]; img[on] = a * (1 - k) + b * k      # nothing is whiter than the paper
    yy, xx = np.mgrid[0:h, 0:w].astype("f4"); wave = noise(h, w, 60 * u, rng) * 1.2 * u; ink = bgr(c["ink"][0])
    for ang, lo, hi, gap, names in look.get("hatch", []):                          # the half tone is made of strokes that thin out into the light
        s = np.abs(((xx * math.cos(math.radians(ang)) + yy * math.sin(math.radians(ang)) + wave) / (gap * u)) % 1 - .5) * 2; band = np.clip((hi + push - lit) / (hi - lo), 0, 1); on = is_in(m, *names) & (s < band * .5) & (dark < .5) & (L > .02); img[on] = img[on] * .74 + ink * .14
    for v, k in ((stub * .5, None), ((marks == 2) * .62, None), ((marks == 1) * .95, None), (is_in(true_m, "lash") * 1.0, None)): img = img * (1 - v[..., None]) + ink * v[..., None]
    img[marks == 3] = bgr(look["paper"]); under = cv2.erode(img, np.ones((3, 3), np.uint8)); tint = under * (1 - look.get("line_ink", .55)) + ink * look.get("line_ink", .55); img = img * (1 - pen[..., None]) + tint * pen[..., None]
    img += (noise(h, w, 2.2 * u, rng) * 1.8 + noise(h, w, 9 * u, rng) * 1.0)[..., None]; cast = np.where(ground, (dark > .5) * look.get("cast", .30), 0); alpha = np.where(body | fixed, 1.0, cast); alpha = np.maximum(alpha, pen)
    img[ground & (pen < .1)] = bgr(look.get("cast_colour", "#3A3A44")) if look.get("ground", "shadow") == "shadow" else img[ground & (pen < .1)]
    if look.get("ground", "shadow") != "shadow": alpha = np.maximum(alpha, ground * 1.0)
    return img, alpha

def museum(look, m, obj, N, L, P, body, fixed, ground, pen, u, rng, meta):
    """Cut paper against the light: one dark shape, a bright rim on the lamp's side, no faces."""
    h, w = m.shape; c = look["colours"]; yy = np.linspace(0, 1, h, dtype="f4")[:, None]; top, low = bgr(c["ink"][0]), bgr(c["ink"][1]); img = (top * (1 - yy[..., None]) + low * yy[..., None]) * np.ones((h, w, 1), "f4")
    lift = np.zeros((h, w), "f4")
    for name, v in look.get("lift", {}).items(): lift[is_in(m, name)] = v
    img += lift[..., None] * bgr(c["glow"][0]); solid = (body | fixed).astype("f4"); d = cv2.distanceTransform((solid > 0).astype(np.uint8), cv2.DIST_L2, 5); inner = cv2.distanceTransform(((pen < .35) & (solid > 0)).astype(np.uint8), cv2.DIST_L2, 5)
    a = np.array(look["rim_from"], "f4"); a /= np.linalg.norm(a); face = np.clip(N @ a, 0, 1); edge = np.minimum(d, inner * 1.6); rim = np.clip(1 - edge / (look.get("rim", 9) * u), 0, 1) * (face > .25) * np.clip(face * 1.4, 0, 1); rim = cv2.GaussianBlur(rim, (0, 0), .7 * u) * solid
    img = img * (1 - rim[..., None]) + bgr(c["rim"][0]) * rim[..., None]; cut = np.clip(pen * look.get("cut", .55), 0, 1)[..., None] * (d > 3 * u)[..., None]; img = img * (1 - cut) + bgr(c["cut"][0]) * cut; img += (noise(h, w, 2.2 * u, rng) * 1.2)[..., None]
    return img, np.maximum(solid, np.where(ground, (L < .02) * look.get("cast", .5), 0))

if __name__ == "__main__":
    raw, note = sys.argv[1:3]; meta = json.load(open(note, encoding="utf-8")); img = draw(read_exr(raw), meta)
    Path(meta["out"]).write_bytes(cv2.imencode(".png", img)[1].tobytes())
    if "--keep" not in sys.argv: os.remove(raw)
