"""Places and big objects, built from simple shapes. rig.py calls build(name, options) inside Blender and gets parts back.

A part is {"verts", "faces", "mat"} and, when it carries a drawing, "uv" (one pair for each corner of each face) and "tex" (a PNG).
"relief" is how deep the drawing is carved, in metres. "smooth" rounds the shading. Metres everywhere. +Z is up, the camera usually looks towards +Y.
Only numpy, so it runs in Blender and outside it.
"""
import math, os
import numpy as np


# ------------------------------------------------------------------ shapes

def box(a, b, mat, **k):
    (x, y, z), (X, Y, Z) = a, b; return {"verts": [(x, y, z), (X, y, z), (X, Y, z), (x, Y, z), (x, y, Z), (X, y, Z), (X, Y, Z), (x, Y, Z)], "faces": [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], "mat": mat, **k}

def panel(p0, p1, p2, p3, tex, mat="painted", **k):
    """A flat drawing: bottom left, bottom right, top right, top left."""
    return {"verts": [p0, p1, p2, p3], "faces": [(0, 1, 2, 3)], "uv": [(0, 0), (1, 0), (1, 1), (0, 1)], "tex": tex, "mat": mat, **k}

def lathe(rings, mat, n=48, at=(0, 0, 0), lobes=0, deep=0.0, tex=None, cap=True, v=None, **k):
    """Rings of (height, radius), turned round Z. lobes makes a bundle of stems. v gives the texture height of each ring, 0 to 1."""
    vs, fs, uv = [], [], []; zs = [r[0] for r in rings]; v = v or [(z - zs[0]) / (zs[-1] - zs[0] or 1) for z in zs]
    for z, r in rings:
        for i in range(n): a = 2 * math.pi * i / n; q = r * (1 - deep * (1 - abs(math.sin(a * lobes / 2)) ** .6)) if lobes else r; vs.append((at[0] + q * math.cos(a), at[1] + q * math.sin(a), at[2] + z))
    for j in range(len(rings) - 1):
        for i in range(n): b = (i + 1) % n; fs.append((j * n + i, j * n + b, (j + 1) * n + b, (j + 1) * n + i)); uv += [(i / n, v[j]), ((i + 1) / n, v[j]), ((i + 1) / n, v[j + 1]), (i / n, v[j + 1])]
    out = {"verts": vs, "faces": fs, "mat": mat, "smooth": True, **k}
    if tex: out.update(uv=uv, tex=tex)
    elif cap: out["faces"] = fs + [tuple(reversed(range(n))), tuple(range(len(vs) - n, len(vs)))]
    return out

def prism(shape, a, b, mat, axis="x", **k):
    """A flat outline pulled along an axis from a to b. For x the outline is (y, z), for y it is (x, z), for z it is (x, y)."""
    put = {"x": lambda s, p, q: (s, p, q), "y": lambda s, p, q: (p, s, q), "z": lambda s, p, q: (p, q, s)}[axis]; n = len(shape); vs = [put(a, *p) for p in shape] + [put(b, *p) for p in shape]
    return {"verts": vs, "faces": [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(reversed(range(n))), tuple(range(n, 2 * n))], "mat": mat, **k}

def tube(points, radii, mat, n=10, **k):
    """A pipe, a branch or a cable through some points."""
    P = np.array(points, float); R = np.broadcast_to(np.array(radii, float), (len(P),)); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9; up = np.array([0, 0, 1.0]) if abs(T[0][2]) < .9 else np.array([1.0, 0, 0]); a = np.cross(T[0], up); a /= np.linalg.norm(a); vs = []
    for p, t, r in zip(P, T, R):
        a = a - t * (a @ t); a /= np.linalg.norm(a) + 1e-9; b = np.cross(t, a)
        vs += [tuple(p + r * (math.cos(q) * a + math.sin(q) * b)) for q in (2 * math.pi * i / n for i in range(n))]
    m = len(P); return {"verts": vs, "faces": [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(m - 1) for i in range(n)] + [tuple(reversed(range(n))), tuple(range((m - 1) * n, m * n))], "mat": mat, "smooth": True, **k}

def sheet(f, nu, nv, mat, tex=None, **k):
    """A surface from f(u, v), with u and v from 0 to 1."""
    vs = [tuple(f(i / nu, j / nv)) for j in range(nv + 1) for i in range(nu + 1)]; w = nu + 1; fs = [(j * w + i, j * w + i + 1, (j + 1) * w + i + 1, (j + 1) * w + i) for j in range(nv) for i in range(nu)]; out = {"verts": vs, "faces": fs, "mat": mat, "smooth": True, **k}
    if tex: out.update(tex=tex, uv=[q for j in range(nv) for i in range(nu) for q in ((i / nu, j / nv), ((i + 1) / nu, j / nv), ((i + 1) / nu, (j + 1) / nv), (i / nu, (j + 1) / nv))])
    return out

def bend(rings, k=5):
    """A smooth line through (height, radius) pairs, for jars, lamps and capitals."""
    R = np.array(rings, float); P = np.vstack([2 * R[0] - R[1], R, 2 * R[-1] - R[-2]]); out = []
    for a, b, c, d in zip(P, P[1:], P[2:], P[3:]):
        for t in np.linspace(0, 1, k + 1)[:-1]: out.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    return [(z, max(0, r)) for z, r in out + [tuple(R[-1])]]

def moved(parts, at=(0, 0, 0), turn=0, size=1.0):
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn)); return [dict(p, verts=[(at[0] + size * (x * c - y * s), at[1] + size * (x * s + y * c), at[2] + size * z) for x, y, z in p["verts"]]) for p in parts]

def wave(x, y, rng_seed=0):
    """Gentle uneven ground: a few sines are enough."""
    r = np.random.default_rng(rng_seed); out = 0.0
    for _ in range(7): a, f, p = r.uniform(0, 6.28), r.uniform(.25, 1.9), r.uniform(0, 6.28); out += math.sin((x * math.cos(a) + y * math.sin(a)) * f + p) / (1 + f * 2.2)
    return out / 3


# ------------------------------------------------------------------ ground, stones, plants

def ground(size=26, high=.10, seed=1, flat=2.2, step=.35, mat="floor", back=22, **_):
    """Sand that is level where people walk (within flat metres of the origin) and rolls further out."""
    xs = np.arange(-size / 2, size / 2 + step, step); ys = np.arange(-7, back + step, step)
    def z(x, y): d = max(0, math.hypot(x, y * .8) - flat); return wave(x, y, seed) * high * min(1, d / 3)
    vs = [(float(x), float(y), z(x, y)) for y in ys for x in xs]; w = len(xs); return [{"verts": vs, "faces": [(j * w + i, j * w + i + 1, (j + 1) * w + i + 1, (j + 1) * w + i) for j in range(len(ys) - 1) for i in range(w - 1)], "mat": mat, "smooth": True}]

def stones(count=26, seed=3, area=(-5, 5, .8, 9), sizes=(.04, .22), mat="stone", clear=1.4, **_):
    r = np.random.default_rng(seed); out = []
    while len(out) < count:
        x, y, s = r.uniform(*area[:2]), r.uniform(*area[2:]), r.uniform(0, 1) ** 2.4 * (sizes[1] - sizes[0]) + sizes[0]
        if math.hypot(x, y) < clear: continue
        n = 7; ring = [(math.cos(2 * math.pi * i / n + r.uniform(-.25, .25)) * r.uniform(.75, 1.2), math.sin(2 * math.pi * i / n) * r.uniform(.6, 1.0)) for i in range(n)]; h = r.uniform(.45, .8); vs = [(x + a * s, y + b * s, -.02) for a, b in ring] + [(x + a * s * .72 + .1 * s, y + b * s * .72, s * h * r.uniform(.75, 1.1)) for a, b in ring] + [(x + .08 * s, y, s * h * 1.15)]
        out.append({"verts": vs, "faces": [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [(n + i, n + (i + 1) % n, 2 * n) for i in range(n)], "mat": mat})
    return out

def palm(high=5.2, lean=.5, fronds=17, reach=2.3, seed=1, sway=0.0, **_):
    """A date palm: a ringed trunk and arching fronds with real leaflets."""
    r = np.random.default_rng(seed); top = np.array([lean, 0, high]); pts = [(lean * (t ** 1.8), 0, high * t) for t in np.linspace(0, 1, 22)]; out = [tube(pts, [(.17 - .055 * t) * (1 + .10 * (i % 2)) for i, t in enumerate(np.linspace(0, 1, 22))], "leaf", 9)]; vs, fs = [], []
    for i in range(fronds):
        a = 2 * math.pi * (i / fronds) + r.uniform(-.2, .2); up = r.uniform(.15, 1.15) if i % 3 else r.uniform(-.5, .1); L = reach * r.uniform(.8, 1.15); d = np.array([math.cos(a), math.sin(a), 0]); side = np.array([-math.sin(a), math.cos(a), 0]); droop = r.uniform(.95, 1.5)
        spine = [top + d * L * t * (1 - .12 * t) + np.array([0, 0, L * (up * t - droop * t * t)]) + side * sway * t * t * L for t in np.linspace(0, 1, 26)]
        out.append(tube(spine[::3], [.022 * (1 - t * .8) for t in np.linspace(0, 1, len(spine[::3]))], "leaf", 5))
        for j in range(2, 26):
            t = j / 25; g = spine[min(25, j)] - spine[j - 1]; g /= np.linalg.norm(g) + 1e-9; size = L * .30 * math.sin(math.pi * (.12 + .86 * t)) ** .7 * r.uniform(.8, 1.15)
            for sg in (1, -1): p = spine[j]; tip = p + (side * sg * .74 + g * .72 + np.array([0, 0, -.42 - .3 * r.uniform()])) * size; q = p + g * .030 * L; n = len(vs); vs += [tuple(p), tuple(q), tuple((p + tip) / 2 + g * .03 + np.array([0, 0, .03])), tuple(tip)]; fs += [(n, n + 1, n + 2), (n + 1, n + 3, n + 2), (n, n + 2, n + 3)]
    return out + [{"verts": vs, "faces": fs, "mat": "leaf"}]

def reeds(count=16, high=1.1, seed=5, wide=.7, **_):
    """Papyrus at the edge of the frame: stems with open heads, and blades between them."""
    r = np.random.default_rng(seed); out = []; vs, fs = [], []
    for i in range(count):
        x, y, h, a = r.uniform(-wide, wide), r.uniform(-.25, .25), high * r.uniform(.55, 1.15), r.uniform(-.35, .35); tip = np.array([x + a * h, y + r.uniform(-.1, .1), h]); mid = np.array([x + a * h * .35, y, h * .55])
        if i % 2:
            out.append(tube([(x, y, 0), mid, tip], [.011, .009, .006], "leaf", 5))
            for j in range(26): q = 2 * math.pi * j / 26 + r.uniform(-.1, .1); e = r.uniform(.35, 1.25); l = h * .20 * r.uniform(.8, 1.2); end = tip + l * np.array([math.cos(q) * math.cos(e), math.sin(q) * math.cos(e), math.sin(e) * .9]); n = len(vs); w = np.array([-math.sin(q), math.cos(q), 0]) * .006; vs += [tuple(tip - w * .5), tuple(tip + w * .5), tuple(end + w), tuple(end - w)]; fs.append((n, n + 1, n + 2, n + 3))
        else: n = len(vs); w = np.array([.016, 0, 0]); vs += [(x - .014, y, 0), (x + .014, y, 0), tuple(mid + w), tuple(mid - w), tuple(tip)]; fs += [(n, n + 1, n + 2, n + 3), (n + 3, n + 2, n + 4)]
    return out + [{"verts": vs, "faces": fs, "mat": "leaf"}]


# ------------------------------------------------------------------ ancient Egypt

def column(high=4.6, r=.42, tex=None, cap=None, **_):
    """An open-papyrus column on a round base. tex wraps the shaft, cap wraps the bell."""
    bell = high * .20; neck = high - bell - .28
    return [lathe([(0, r * 1.45), (.10, r * 1.5), (.18, r * 1.38), (.19, r * 1.0)], "stone", 40), lathe([(.19, r * .90), (.45, r * 1.0), (neck * .6, r * .95), (neck, r * .84)], "painted" if tex else "stone", 48, tex=tex, relief=.006, cap=False),
            lathe([(neck, r * .90), (neck + .05, r * .92), (neck + .055, r * .86)], "stone", 40), lathe(bend([(neck + .05, r * .86), (neck + .10 + bell * .30, r * .98), (neck + .1 + bell * .70, r * 1.38), (neck + .05 + bell, r * 1.86)], 4), "painted" if cap else "stone", 48, tex=cap, cap=False), lathe([(neck + .05 + bell, r * 1.86), (neck + .09 + bell, r * 1.84), (neck + .10 + bell, r * 1.0)], "stone", 48),
            box((-r * .8, -r * .8, high - .20), (r * .8, r * .8, high), "stone")]

def cornice(x0, x1, y, z, high=.55, out=.42, tex=None):
    """The hollow moulding along the top of an Egyptian wall, with a round bar under it."""
    prof = [(y, z)] + [(y - out * (1 - math.cos(t * math.pi / 2)), z + high * .82 * math.sin(t * math.pi / 2)) for t in np.linspace(0, 1, 8)] + [(y - out, z + high), (y + .4, z + high), (y + .4, z)]; parts = [prism(prof, x0, x1, "stone"), tube([(x0, y - .05, z - .02), (x1, y - .05, z - .02)], .07, "stone", 12)]
    if tex: n = 8; pts = [(y - out * (1 - math.cos(t * math.pi / 2)) - .004, z + high * .82 * math.sin(t * math.pi / 2)) for t in np.linspace(0, 1, n)]; parts.append({"verts": [(x, p, q) for p, q in pts for x in (x0, x1)], "faces": [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n - 1)], "uv": [c for i in range(n - 1) for c in ((0, i / (n - 1)), (1, i / (n - 1)), (1, (i + 1) / (n - 1)), (0, (i + 1) / (n - 1)))], "tex": tex, "mat": "painted", "smooth": True})
    return parts

def temple(wall=None, frieze=None, shaft=None, bell=None, band=None, columns=(-2.6, .0, 2.6, 5.2), high=4.6, back=3.0, steps=3, rise=.17, tread=.42, wide=(-4.6, 9.5), wall_high=6.4, relief=.02, **_):
    """The back of a temple: low steps, a row of columns and a carved wall behind them."""
    x0, x1 = wide; top = steps * rise; front = back - 1.15 - steps * tread; out = []
    for i in range(steps): out.append(box((x0 - (steps - i) * .2, front + i * tread, 0 if not i else i * rise), (x1, back + 2.4, (i + 1) * rise), "stone"))
    for c in columns: out += moved(column(high, .42, shaft, bell), (c, back - .55, top))
    out += [box((x0, back - .98, top + high), (x1, back - .12, top + high + .62), "stone")] + cornice(x0 - .1, x1, back - .98, top + high + .62, tex=frieze)
    if band: out.append(panel((x0, back - .985, top + high + .04), (x1, back - .985, top + high + .04), (x1, back - .985, top + high + .58), (x0, back - .985, top + high + .58), band))
    out.append(box((x0, back + 1.5, 0), (x1, back + 2.1, wall_high), "wall"))
    if wall: out.append(panel((x0, back + 1.492, top), (x1, back + 1.492, top), (x1, back + 1.492, wall_high), (x0, back + 1.492, wall_high), wall, relief=relief))
    return out

def great_wall(tex=None, wide=9.0, high=11.0, y=1.6, relief=.05, plinth=.5, frieze=None, x=0.0, **_):
    """One huge carved wall, for making people small."""
    a, b = x - wide / 2, x + wide / 2; out = [box((a - .3, y - .35, 0), (b + .3, y + .6, plinth), "stone"), prism([(y, plinth), (y + .16, high), (y + .9, high), (y + .9, plinth)], a, b, "wall")]
    if tex: out.append(panel((a, y - .006, plinth), (b, y - .006, plinth), (b, y + .154, high), (a, y + .154, high), tex, relief=relief))
    return out + cornice(a - .2, b + .2, y + .14, high, .7, .5, frieze)

def gatehouse(tex=None, wing=None, x=1.6, y=2.0, high=3.7, wide=2.6, door=1.15, **_):
    """A guard post: two sloping towers, a doorway with a painted lintel, a cornice."""
    out = []; t = (wide - door) / 2
    for s, a in ((-1, x - wide / 2), (1, x + wide / 2)):
        inner = a + t if s < 0 else a - t; lo, hi = sorted((a, inner)); lean = .20
        out.append({"verts": [(lo - (lean if s < 0 else 0), y - lean, 0), (hi + (lean if s > 0 else 0), y - lean, 0), (hi + (lean if s > 0 else 0), y + 1.6, 0), (lo - (lean if s < 0 else 0), y + 1.6, 0), (lo, y, high), (hi, y, high), (hi, y + 1.4, high), (lo, y + 1.4, high)], "faces": [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], "mat": "wall"})
        if tex: e = .012; out.append(panel((lo + .08 - (lean if s < 0 else 0), y - lean - e, .1), (hi - .08 + (lean if s > 0 else 0), y - lean - e, .1), (hi - .08, y - e, high - .05), (lo + .08, y - e, high - .05), tex, relief=.012))
    out += [box((x - door / 2 - .02, y - .05, 2.45), (x + door / 2 + .02, y + 1.3, high), "wall"), box((x - door / 2 - .16, y - .16, 2.38), (x + door / 2 + .16, y + .1, 2.56), "stone")] + cornice(x - wide / 2 - .05, x + wide / 2 + .05, y, high, .42, .32)
    if wing: out.append(panel((x - door * .62, y - .058, 2.60), (x + door * .62, y - .058, 2.60), (x + door * .62, y - .058, 3.32), (x - door * .62, y - .058, 3.32), wing))
    return out

def corridor(left=None, right=None, sky=None, end=None, wide=2.7, high=2.75, long=9.0, y=-2.5, **_):
    """A painted tomb passage, seen from its mouth. The ceiling has stars."""
    a, b, c = -wide / 2, wide / 2, y + long; out = [box((a - .4, y, -.1), (b + .4, c, 0), "floor"), box((a - .4, y, 0), (a, c, high + .3), "wall"), box((b, y, 0), (b + .4, c, high + .3), "wall"), box((a - .4, y, high), (b + .4, c, high + .3), "wall"), box((a - .4, c, 0), (b + .4, c + .4, high + .3), "wall")]; e = .006
    if left: out.append(panel((a + e, y, .22), (a + e, c, .22), (a + e, c, high - .02), (a + e, y, high - .02), left, relief=.012))
    if right: out.append(panel((b - e, c, .22), (b - e, y, .22), (b - e, y, high - .02), (b - e, c, high - .02), right, relief=.012))
    if sky: out.append(panel((a, y, high - e), (b, y, high - e), (b, c, high - e), (a, c, high - e), sky))
    if end: out.append(panel((a, c - e, .22), (b, c - e, .22), (b, c - e, high - .02), (a, c - e, high - .02), end, relief=.02))
    return out

def storeroom(brick=None, wide=5.2, high=3.3, y=1.7, door=(1.25, 2.15), x=0.0, planks=7, **_):
    """A mud-brick wall with a barred wooden door."""
    w, h = door; out = [box((-wide, y, 0), (x - w / 2 - .09, y + .4, high + 1.5), "wall"), box((x + w / 2 + .09, y, 0), (wide, y + .4, high + 1.5), "wall"), box((x - w / 2 - .09, y, h + .13), (x + w / 2 + .09, y + .4, high + 1.5), "wall")]
    if brick:
        for a, b, z0, u in ((-wide, x - w / 2 - .09, 0, 1), (x + w / 2 + .09, wide, 0, 1), (x - w / 2 - .09, x + w / 2 + .09, h + .13, .3)): out.append({"verts": [(a, y - .004, z0), (b, y - .004, z0), (b, y - .004, high + 1.5), (a, y - .004, high + 1.5)], "faces": [(0, 1, 2, 3)], "uv": [(a / 3.2, z0 / 3.2), (b / 3.2, z0 / 3.2), (b / 3.2, (high + 1.5) / 3.2), (a / 3.2, (high + 1.5) / 3.2)], "tex": brick, "mat": "painted", "relief": .012})
    out += [box((x - w / 2 - .11, y - .06, 0), (x - w / 2, y + .1, h + .1), "wood"), box((x + w / 2, y - .06, 0), (x + w / 2 + .11, y + .1, h + .1), "wood"), box((x - w / 2 - .22, y - .09, h), (x + w / 2 + .22, y + .1, h + .17), "wood")]
    for i in range(planks): a = x - w / 2 + w * i / planks; out.append(box((a + .006, y + .10 + .008 * (i % 2), .02), (a + w / planks - .006, y + .16, h), "wood"))
    for z in (.42, h - .42): out.append(box((x - w / 2, y + .06, z - .06), (x + w / 2, y + .11, z + .06), "wood"))
    return out

def seal(x=0.0, y=1.7, z=1.2, **_):
    """Two knobs tied together with cord, and a lump of stamped clay on the knot."""
    out = [tube([(x + s * .13, y + .10, z), (x + s * .13, y - .02, z)], [.018, .034], "wood", 12) for s in (-1, 1)]
    for i in range(5): a = .014 * (i - 2); out.append(tube([(x + .13 * math.cos(t), y - .005 - .035 * math.sin(t), z + a - .03 * math.sin(t) ** 2) for t in np.linspace(0, math.pi, 12)], .0055, "rope", 6))
    clay = lathe(bend([(-.018, .004), (-.012, .040), (.0, .046), (.010, .038), (.014, .002)], 3), "clay", 18); clay["verts"] = [(x + a, y - .048 - c, z - .045 + b) for a, b, c in clay["verts"]]; return out + [clay]

def basket(r=.27, high=.30, fill=None, weave=None, lean=0.0, **_):
    """A coiled basket. fill is how high the grain stands, 0 to 1.15. Leave it out for an empty one."""
    coils = 13; prof = []
    for i in range(coils): t = i / coils; q = r * (.74 + .30 * math.sin(t * 1.35)); prof += [(high * t, q), (high * (t + .5 / coils), q + .0105)]
    prof.append((high, r * .74 + r * .30 * math.sin(1.35))); rim = prof[-1][1]; out = [lathe(prof, "rope", 56, cap=False), lathe([(0, 0.001), (0.001, prof[0][1])], "rope", 40, cap=False), lathe([(high, rim - .022)] + [(high * (1 - t), r * (.74 + .30 * math.sin((1 - t) * 1.35)) - .022) for t in np.linspace(.05, .94, 10)] + [(.022, .001)], "rope", 56, cap=False), tube([(rim * math.cos(a) - .006 * math.cos(a), rim * math.sin(a) - .006 * math.sin(a), high) for a in np.linspace(0, 2 * math.pi, 41)], .015, "rope", 8)]
    if fill: out += heap(r * (.74 + .30 * math.sin(min(1, fill) * 1.35)) - .024, high * min(1, fill) * .97, .32 * r * fill, seed=2)
    return out

def heap(r=.25, z=0.0, up=.08, seed=1, grains=620, big=.0062, **_):
    """A pile of grain: a mound with loose grains all over it."""
    g = np.random.default_rng(seed); out = [lathe([(z, r)] + [(z + up * (1 - (q / r) ** 2) * .98, q) for q in np.linspace(r * .95, .001, 9)], "grain", 48, cap=False)]; vs, fs = [], []
    for _ in range(grains):
        q, a = r * math.sqrt(g.uniform()) * .985, g.uniform(0, 6.283); p = np.array([q * math.cos(a), q * math.sin(a), z + up * (1 - (q / r) ** 2) + big * .35]); d = g.normal(size=3) * (1, 1, .35); d /= np.linalg.norm(d); e = np.cross(d, [0, 0, 1.0]); e /= np.linalg.norm(e) + 1e-6; f = np.cross(d, e); n = len(vs); l = big * g.uniform(.8, 1.25)
        vs += [tuple(p + d * l), tuple(p - d * l), tuple(p + e * l * .48), tuple(p - e * l * .48), tuple(p + f * l * .45), tuple(p - f * l * .45)]; fs += [(n, n + 2, n + 4), (n, n + 4, n + 3), (n, n + 3, n + 5), (n, n + 5, n + 2), (n + 1, n + 4, n + 2), (n + 1, n + 3, n + 4), (n + 1, n + 5, n + 3), (n + 1, n + 2, n + 5)]
    return out + [{"verts": vs, "faces": fs, "mat": "grain", "smooth": True}]

def jar(high=.62, wide=.19, mat="clay", band=None, **_):
    h, w = high, wide; return [lathe(bend([(0, w * .30), (.03 * h, w * .46), (.25 * h, w * .84), (.55 * h, w), (.76 * h, w * .74), (.87 * h, w * .40), (.95 * h, w * .37), (.985 * h, w * .50), (h, w * .48)], 6), mat, 44, cap=False), lathe([(h, w * .46), (h * .90, w * .30), (h * .8, .001)], "leather", 32, cap=False)] + ([lathe([(.60 * h, w * .985 + .003), (.625 * h, w * .965 + .003)], band, 44, cap=False), lathe([(.65 * h, w * .94 + .003), (.66 * h, w * .92 + .003)], band, 44, cap=False)] if band else [])

def roofs(seed=9, rows=4, wide=13, y=3.0, brick=None, low=.0, **_):
    """A village of flat roofs stepping up a hill, with parapets, doors and small windows."""
    r = np.random.default_rng(seed); out = []
    for row in range(rows):
        x = -wide / 2 + r.uniform(-1, 0); depth = 2.5
        while x < wide / 2:
            w = r.uniform(1.7, 2.9); z = low + row * 1.0 + r.uniform(1.5, 2.5); yy = y + row * depth + r.uniform(-.25, .25); out.append(box((x, yy, 0), (x + w, yy + depth, z), "wall"))
            for a, b in (((x - .05, yy - .05, z), (x + w + .05, yy + .10, z + .22)), ((x - .05, yy, z), (x + .10, yy + depth, z + .22)), ((x + w - .10, yy, z), (x + w + .05, yy + depth, z + .22))): out.append(box(a, b, "wall"))
            if r.uniform() < .75: q = x + r.uniform(.3, w - .9); out.append(box((q, yy - .012, .0 + row * 1.0), (q + .62, yy + .02, row * 1.0 + 1.35), "leather"))
            if r.uniform() < .8: q = x + r.uniform(.2, w - .5); out.append(box((q, yy - .012, z - .62), (q + .30, yy + .02, z - .34), "leather"))
            for i in range(int(w / .55)): out.append(tube([(x + .3 + i * .55, yy - .16, z - .13), (x + .3 + i * .55, yy + .05, z - .13)], .035, "wood", 7))
            x += w + r.uniform(-.02, .3)
    return out

def terrace(wide=5.0, deep=3.2, high=.42, **_):
    """The scribe's own roof: a mat, a low parapet, a reed awning."""
    out = [box((-wide / 2, -1.2, -.3), (wide / 2, deep, 0), "wall"), box((-wide / 2, deep - .2, 0), (wide / 2, deep, high), "wall"), box((wide / 2 - .2, -1.2, 0), (wide / 2, deep, high), "wall")]
    return out

def mat_rug(a=1.05, b=.78, **_): return [{"verts": [(-a, -b, .012), (a, -b, .012), (a, b, .012), (-a, b, .012)], "faces": [(0, 1, 2, 3)], "mat": "rope"}] + [box((-a + i * 2 * a / 26, -b, .012), (-a + (i + .55) * 2 * a / 26, b, .017), "rope") for i in range(26)]

def oil_lamp(size=1.0, **_):
    """A clay saucer with a pinched lip and a wick. The flame is painted by the camera stand."""
    s = size; return [lathe([(z * s, r * s) for z, r in bend([(0, .030), (.004, .042), (.020, .062), (.033, .070)], 4)], "clay", 36, cap=False), lathe([(.033 * s, .068 * s), (.022 * s, .058 * s), (.016 * s, .001)], "gold", 36, cap=False), tube([(.03 * s, 0, .020 * s), (.066 * s, 0, .040 * s)], [.005 * s, .004 * s], "linen", 6)]

def papyrus(tex, wide=.62, high=.40, curl=.05, up=0.0, wave_=.006, seed=3, **_):
    """A written sheet that never lies quite flat. Bottom left corner towards -X -Y."""
    r = np.random.default_rng(seed); p = r.uniform(0, 6.28, 6)
    def f(u, v): x, y = (u - .5) * wide, (v - .5) * high; e = max(0, abs(u - .5) * 2 - .82) / .18; return (x, y, up + wave_ * (math.sin(u * 9 + p[0]) * .5 + math.sin(v * 7 + u * 4 + p[1]) * .5 + 1) + curl * e * e * .5 + .0035)
    top = sheet(f, 40, 26, "painted", tex); under = sheet(lambda u, v: (lambda q: (q[0], q[1], q[2] - .0012))(f(1 - u, v)), 40, 26, "paper"); return [top, under]

def vitrine(tex=None, wide=1.9, high=1.35, base=.95, deep=.62, **_):
    """A museum case: dark plinth, brass edge, a tilted board with the sheet on it."""
    w, d = wide / 2, deep; out = [box((-w, 0, 0), (w, d, base), "wood"), box((-w - .03, -.03, base), (w + .03, d + .03, base + .045), "gold"), box((-w, d - .06, base + .045), (w, d, base + high), "leather")]
    for x in (-w, w - .025): out.append(box((x, 0, base + .045), (x + .025, .025, base + high), "gold")); out.append(box((x, d - .025, base + .045), (x + .025, d, base + high), "gold"))
    out += [box((-w - .03, -.03, base + high), (w + .03, d + .03, base + high + .06), "gold")]
    if tex: out.append(panel((-w * .80, d - .10, base + .52), (w * .80, d - .10, base + .52), (w * .80, d - .075, base + high - .13), (-w * .80, d - .075, base + high - .13), tex))
    return out

def cone(tex=None, r=.075, high=.21, turns=1.12, open_=1.0, **_):
    """The storyteller's paper cone. open_ goes from 1 (loose) to 0 (folded tight)."""
    def f(u, v): a = u * turns * 2 * math.pi + 2.2; q = r * v * (1 + .10 * open_ * u + .02 * math.sin(a * 3) * v); return (q * math.cos(a), q * math.sin(a), high * v + .018 * v * v * math.sin(a * 1.0 + .8) * (1 + open_) + u * .0022)
    return [sheet(f, 90, 14, "painted" if tex else "paper", tex)]

def potato(long=.17, r=.046, seed=4, split=True, **_):
    g = np.random.default_rng(seed); p = g.uniform(0, 6.28, 8)
    def f(u, v): a = u * 2 * math.pi; q = r * math.sin(math.pi * min(1, max(0, v))) ** .62 * (1 + .07 * math.sin(3 * a + p[0]) + .05 * math.sin(5 * v * 3 + p[1])); return (q * math.cos(a) + .010 * math.sin(v * 5 + p[2]), q * math.sin(a), long * v)
    return [sheet(f, 40, 30, "clay")] + ([sheet(lambda u, v: (lambda q: (q[0] * 1.03, q[1] * 1.05 - .002, q[2]))(f(.66 + .18 * u * math.sin(math.pi * (.15 + .7 * v)) + .09 * (1 - math.sin(math.pi * (.15 + .7 * v))), .18 + .66 * v)), 12, 26, "grain")] if split else [])


# ------------------------------------------------------------------ the shelf

SHELF = {n: f for n, f in list(globals().items()) if callable(f) and getattr(f, "__module__", None) == __name__ and n not in "box panel lathe prism tube sheet bend moved wave cornice".split()}

def build(name, options):
    """Parts for one named builder. at, turn and size place it. copies repeats it."""
    o = dict(options); at, turn, size, copies = o.pop("at", (0, 0, 0)), o.pop("turn", 0), o.pop("size", 1.0), o.pop("copies", None)
    if name not in SHELF: raise SystemExit(f"there's no builder called «{name}». There is: {', '.join(sorted(SHELF))}")
    if copies: return [p for c in copies for p in build(name, {**o, **c})]
    return moved(SHELF[name](**o), at, turn, size)
