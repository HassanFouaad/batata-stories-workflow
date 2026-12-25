"""The cinematic painter. Takes the same Blender layers as ink.py and paints them like a film still:
five-tone colour, one key light, a rim, lamps that fall off, contact shadows, haze, painted ornament and thin lines that fade in the light.

  python tools/paint.py raw/0012.exr raw/0012.json      writes the PNG named in the JSON
  python tools/paint.py --serve                          the same for every line it is given: EXR, a tab, JSON

A look with "style": "cinema" ends up here. Colours live in the look, never in this file. Needs numpy, opencv-python-headless and numba.
"""
import json, math, os, sys
from pathlib import Path
import cv2
import numpy as np
from numba import njit, prange
import ink
from ink import INDEX, REGIONS, is_in, read_exr

BLANK = "#808080"


# ------------------------------------------------------------------ colour

def rgb(h): h = h.lstrip("#"); return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], "f4") / 255

def ramp(c):
    """Five tones from deep shadow to highlight. One colour is enough: the rest is worked out, cooler as it gets darker."""
    if isinstance(c, (list, tuple)):
        if len(c) == 5: return np.stack([rgb(x) for x in c])
        if len(c) == 2: light, dark = rgb(c[0]), rgb(c[1]); return np.stack([dark * np.array([.55, .55, .72], "f4"), dark, (light * .5 + dark * .5) * np.array([1.04, .97, .97], "f4"), light, np.clip(light * 1.14 + .05, 0, 1)])
        c = c[0]
    b = rgb(c); night = np.array([.045, .055, .16], "f4"); return np.clip(np.stack([b * .16 + night * .84 * 1.1, b * .36 + night * .75, b * .66 + night * .30, b, b * 1.16 + .07]), 0, 1)


# ------------------------------------------------------------------ the heavy loops

@njit(cache=True, fastmath=True)
def _hash(x, y, z):
    n = (x * 374761393 + y * 668265263 + z * 1274126177) & 0xFFFFFFFF; n = ((n ^ (n >> 13)) * 1103515245) & 0xFFFFFFFF; return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0

@njit(cache=True, fastmath=True)
def _noise(x, y, z):
    xi, yi, zi = math.floor(x), math.floor(y), math.floor(z); xf, yf, zf = x - xi, y - yi, z - zi; xi, yi, zi = int(xi), int(yi), int(zi)
    u, v, w = xf * xf * (3 - 2 * xf), yf * yf * (3 - 2 * yf), zf * zf * (3 - 2 * zf); r = 0.0
    for i in range(2):
        for j in range(2):
            for k in range(2): r += (u if i else 1 - u) * (v if j else 1 - v) * (w if k else 1 - w) * _hash(xi + i, yi + j, zi + k)
    return r * 2 - 1

@njit(cache=True, fastmath=True)
def _step(x, a, b):
    t = (x - a) / (b - a); t = 0.0 if t < 0 else 1.0 if t > 1 else t; return t * t * (3 - 2 * t)

@njit(parallel=True, cache=True, fastmath=True)
def curls(q):
    out = np.empty(len(q), np.float32)
    for i in prange(len(q)): x, y, z = q[i, 0], q[i, 1], q[i, 2]; out[i] = abs(math.sin(x * 420 + 2.2 * math.sin(z * 510)) * math.sin(z * 460 + 2.0 * math.sin(y * 380)) + .5 * _noise(x * 260, y * 260, z * 260))
    return out

@njit(parallel=True, cache=True, fastmath=True)
def strands(q):
    """Beards and long hair: fine locks that run down and bend a little."""
    out = np.empty(len(q), np.float32)
    for i in prange(len(q)):
        x, y, z = q[i, 0], q[i, 1], q[i, 2]; b = .004 * _noise(x * 90, y * 90, z * 60); r = math.atan2(x + b, -(y + b) + .02) * .075
        out[i] = .5 + .34 * _noise(r * 620, 1.0, z * 46) + .30 * _noise(r * 1500, 5.0, z * 90)
    return out

@njit(parallel=True, cache=True, fastmath=True)
def chipped(P):
    h, w = P.shape[:2]; out = np.empty((h, w), np.float32)
    for y in prange(h):
        for x in range(w): out[y, x] = _step(_noise(P[y, x, 0] * 7, P[y, x, 1] * 7, P[y, x, 2] * 7) + .5 * _noise(P[y, x, 0] * 31, P[y, x, 1] * 31, P[y, x, 2] * 31), -.35, .45)
    return out

@njit(parallel=True, cache=True, fastmath=True)
def occlusion(P, N, on, cam, px, reach, ox, oy, out):
    """How boxed in each spot is, from the positions alone. Works on a small copy."""
    h, w = on.shape; ways = 40
    for y in prange(h):
        for x in range(w):
            if not on[y, x]: out[y, x] = 1.0; continue
            dx, dy, dz = P[y, x, 0] - cam[0], P[y, x, 1] - cam[1], P[y, x, 2] - cam[2]; far = math.sqrt(dx * dx + dy * dy + dz * dz) + 1e-6; r = min(90.0, max(2.0, reach * px / far)); spin = _hash(x + ox, y + oy, 7) * 6.2831853; hit = 0.0
            for i in range(ways):
                a = spin + i * 2.3999632; d = r * math.sqrt((i + .5) / ways); u, v = int(x + math.cos(a) * d), int(y + math.sin(a) * d)
                if u < 0 or v < 0 or u >= w or v >= h or not on[v, u]: continue
                ax, ay, az = P[v, u, 0] - P[y, x, 0], P[v, u, 1] - P[y, x, 1], P[v, u, 2] - P[y, x, 2]; l = math.sqrt(ax * ax + ay * ay + az * az) + 1e-6
                if l > reach * 1.6: continue
                c = (ax * N[y, x, 0] + ay * N[y, x, 1] + az * N[y, x, 2]) / l
                if c > .12: hit += (c - .12) * (1 - l / (reach * 1.6))
            out[y, x] = max(0.0, 1 - hit * 2.6 / ways)

@njit(parallel=True, cache=True, fastmath=True)
def shade(P, N, S, mat, obj, tone, tones, alb, use_alb, ao, stub, mark, ground, person, cam, key, keyc, sky, skyc, low, lowc, lamps, lampc, bands, soft, rim, rimc, rimdir, rough, haze, hazec, gloss, tint_shadow, body, fill, fillc, keydir, flesh, fine, vary, home, img, L_out):
    """One colour for every pixel. tone says which row of tones it uses."""
    h, w = mat.shape; nl = lamps.shape[0]
    for y in prange(h):
        for x in range(w):
            m = mat[y, x]
            if m == 0: L_out[y, x] = 0; continue
            nx, ny, nz = N[y, x, 0], N[y, x, 1], N[y, x, 2]; px, py, pz = P[y, x, 0], P[y, x, 1], P[y, x, 2]; vx, vy, vz = cam[0] - px, cam[1] - py, cam[2] - pz; far = math.sqrt(vx * vx + vy * vy + vz * vz) + 1e-6; vx /= far; vy /= far; vz /= far
            if nx * vx + ny * vy + nz * vz < 0: nx, ny, nz = -nx, -ny, -nz
            grain = 0.0; g = rough[m]; qx, qy, qz = home[y, x, 0], home[y, x, 1], home[y, x, 2]
            if g > 0 and not person[y, x]:
                if ground[y, x]: grain = (_noise(px * .8, py * 2.6, 3.0) * .5 + math.sin(py * 15 + 2.4 * _noise(px * .7, py * .9, 1.0) * 3) * .22 * max(0.0, _noise(px * .5, py * .5, 9.0) + .25) + _noise(px * 40, py * 40, 5.0) * .16) * g
                else: grain = (_noise(px * 5.1, py * 5.1, pz * 5.1) * .62 + _noise(px * 13, py * 13, pz * 13) * .3) * g
            elif g > 0: grain = (_noise(qx * 58, qy * 58, qz * 36) * .56 + _noise(qx * 170, qy * 170, qz * 110) * .34) * g      # on people the edge of a shadow is brushed, not ruled. It is fixed to the body, so it moves with it
            a = ao[y, x]; k = S[y, x] * key; air = sky * (.5 + .5 * nz) + low * (.5 - .5 * nz); me = person[y, x]; meat = flesh[m] and me; side = 0.0
            if me: side = fill[3] * max(0.0, (nx * fill[0] + ny * fill[1] + nz * fill[2] + fill[4]) / (1 + fill[4])); a *= 1 - (1 - fine[y, x]) * body[4]      # a soft light from the other side shapes whatever the moon leaves dark
            L = k + (air + side) * a
            r = g_ = b = 0.0; warm = 0.0; lr = lg = lb = 0.0
            for i in range(nl):                                    # lamps, fires, headlights: position, reach, strength, how soft, cone direction and width
                ax, ay, az = lamps[i, 0] - px, lamps[i, 1] - py, lamps[i, 2] - pz; d = math.sqrt(ax * ax + ay * ay + az * az) + 1e-6; ax /= d; ay /= d; az /= d; f = lamps[i, 4] / (1 + (d / lamps[i, 3]) ** 2 * 3) * _step(lamps[i, 3] * 3.2 - d, 0, lamps[i, 3] * 1.4)
                if lamps[i, 9] > -1: f *= _step(-(ax * lamps[i, 6] + ay * lamps[i, 7] + az * lamps[i, 8]), lamps[i, 9], min(1.0, lamps[i, 9] + .12))
                c = (nx * ax + ny * ay + nz * az + lamps[i, 5]) / (1 + lamps[i, 5]); e = f * max(0.0, c) * (.35 + .65 * a); warm += e; lr += e * lampc[i, 0]; lg += e * lampc[i, 1]; lb += e * lampc[i, 2]
            T = L + warm + grain * (.4 + .6 * min(1.0, L + warm)); t = 0.0
            q = body[0] if meat else soft
            for i in range(4): t += _step(T, bands[i] - q, bands[i] + q)      # a turning form changes slowly, a cast shadow still has a hard edge
            if use_alb[m]:
                r, g_, b = alb[y, x, 0], alb[y, x, 1], alb[y, x, 2]; q = .10 + .235 * t; s = 1 - min(1.0, t / 2.6); r = r * q * (1 - s * .5) + tint_shadow[0] * s * .5; g_ = g_ * q * (1 - s * .5) + tint_shadow[1] * s * .5; b = b * q * (1 - s * .42) + tint_shadow[2] * s * .5
            else:
                i = min(3, int(t)); f = t - i; row = tone[y, x]; r = tones[row, i, 0] * (1 - f) + tones[row, i + 1, 0] * f; g_ = tones[row, i, 1] * (1 - f) + tones[row, i + 1, 1] * f; b = tones[row, i, 2] * (1 - f) + tones[row, i + 1, 2] * f
            if not me and vary > 0:
                q = 1 + vary * (.60 * _noise(px * 1.3 + 7, py * 1.3, pz * 1.3) + .40 * _noise(px * 6.1, py * 6.1 + 3, pz * 6.1) + .30 * _noise(px * 38, py * 38, pz * 38 + 5)); c = vary * .5 * _noise(px * .9 + 31, py * .9, pz * .9); r *= q * (1 + c); g_ *= q; b *= q * (1 - c)
            if meat:                                               # skin lets light in: the edge of the shadow glows red, and shoulders, cheekbones and knees catch a little shine
                c = .55 * _noise(qx * 21, qy * 21, qz * 21) + .45 * _noise(qx * 55, qy * 55, qz * 55 + 9); r *= 1 + .06 * c; g_ *= 1 - .02 * c; b *= 1 - .06 * c      # no skin is one colour
                q = max(0.0, 1 - abs(T - bands[1]) / .20); q = q * q * body[1]; r += q * .30; g_ += q * .055; b += q * .012
                hx, hy, hz = keydir[0] + vx, keydir[1] + vy, keydir[2] + vz; d = math.sqrt(hx * hx + hy * hy + hz * hz) + 1e-6; c = max(0.0, (nx * hx + ny * hy + nz * hz) / d); q = _step(c ** body[3], .38, .62) * body[2] * min(1.0, S[y, x] * 1.5); r += q * keyc[0]; g_ += q * keyc[1]; b += q * keyc[2]
            if side > 0: q = min(1.0, side * 2.2) * (1 - min(1.0, k + warm)) * .5; r = r * (1 - q) + r * fillc[0] * q * 1.6 + fillc[0] * q * .035; g_ = g_ * (1 - q) + g_ * fillc[1] * q * 1.6 + fillc[1] * q * .035; b = b * (1 - q) + b * fillc[2] * q * 1.6 + fillc[2] * q * .035
            if k > 0: q = min(1.0, k) * .5; r *= 1 - q + q * keyc[0]; g_ *= 1 - q + q * keyc[1]; b *= 1 - q + q * keyc[2]
            q = (1 - min(1.0, k + warm)) * .35; up = .5 + .5 * nz; r *= 1 - q + q * (skyc[0] * up + lowc[0] * (1 - up)); g_ *= 1 - q + q * (skyc[1] * up + lowc[1] * (1 - up)); b *= 1 - q + q * (skyc[2] * up + lowc[2] * (1 - up))
            if warm > 0: q = min(1.0, warm / (warm + k + .12)) * min(1.0, warm * 1.4); r = r * (1 - q) + r * lr / warm * q * 1.75 + lr * .05; g_ = g_ * (1 - q) + g_ * lg / warm * q * 1.75 + lg * .05; b = b * (1 - q) + b * lb / warm * q * 1.75 + lb * .05
            q = 1 - (1 - a) * .55; r *= q; g_ *= q; b *= q
            if gloss[m] > 0:                                       # metal, wet hair, polished stone
                hx, hy, hz = key * 0 + rimdir[0] + vx, rimdir[1] + vy, rimdir[2] + vz; d = math.sqrt(hx * hx + hy * hy + hz * hz) + 1e-6; c = max(0.0, (nx * hx + ny * hy + nz * hz) / d); q = _step(c ** 34, .35, .55) * gloss[m] * (.25 + .75 * min(1.0, S[y, x] + warm)); r += q * rimc[0]; g_ += q * rimc[1]; b += q * rimc[2]
            v = stub[y, x]; r *= 1 - v * .62; g_ *= 1 - v * .60; b *= 1 - v * .45
            if haze[1] > 0:
                q = (1 - math.exp(-max(0.0, far - haze[0]) * haze[1])) * haze[2]; q *= 1 - _step(pz, haze[3], haze[4]) * .6; r = r * (1 - q) + hazec[0] * q; g_ = g_ * (1 - q) + hazec[1] * q; b = b * (1 - q) + hazec[2] * q
            img[y, x, 0], img[y, x, 1], img[y, x, 2] = r, g_, b; L_out[y, x] = min(1.0, L + warm)

@njit(parallel=True, cache=True, fastmath=True)
def edge_light(P, N, mat, obj, solid, cam, to, dx, dy, wide, power, colour, only, img):
    """A bright edge on the side the back light comes from. It needs open air or something far behind it on that side."""
    h, w = mat.shape
    for y in prange(h):
        for x in range(w):
            if mat[y, x] == 0 or not only[y, x]: continue
            c = N[y, x, 0] * to[0] + N[y, x, 1] * to[1] + N[y, x, 2] * to[2]
            if c < .02: continue
            far = math.sqrt((P[y, x, 0] - cam[0]) ** 2 + (P[y, x, 1] - cam[1]) ** 2 + (P[y, x, 2] - cam[2]) ** 2); reach = wide * (.35 + .65 * min(1.0, c * 1.5)); found = 0.0; n = int(reach) + 1
            for i in range(1, n + 1):
                u, v = int(round(x + dx * i)), int(round(y + dy * i))
                if u < 0 or v < 0 or u >= w or v >= h: break
                if mat[v, u] == 0: found = 1 - (i - 1) / reach; break
                g = math.sqrt((P[v, u, 0] - cam[0]) ** 2 + (P[v, u, 1] - cam[1]) ** 2 + (P[v, u, 2] - cam[2]) ** 2)
                if obj[v, u] != obj[y, x] and g > far + .06 or g > far + .22: found = .85 * (1 - (i - 1) / reach); break
            if found > 0:
                q = _step(found, .05, .42) * power * min(1.0, .35 + c)
                for k in range(3): img[y, x, k] = img[y, x, k] * (1 - q) + colour[k] * q

@njit(parallel=True, cache=True, fastmath=True)
def outline(P, N, kind, obj, cam, u, crease, person, quiet, out, worn):
    """Where a pen would go: 1 round a shape, .8 where one thing passes in front of another, less for a fold. Position and normal only, so it holds still."""
    h, w = kind.shape
    for y in prange(2, h - 2):
        for x in range(2, w - 2):
            m = kind[y, x]; best = 0.0; edge = 0.0
            for (j, i) in ((0, 1), (1, 0), (0, -1), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)):
                v, q = y + j, x + i; k = kind[v, q]
                if m == 0 and k == 0: continue
                if (m == 0) != (k == 0): best = max(best, .45 if quiet[y, x] or quiet[v, q] else 1.0); continue
                dx, dy, dz = P[v, q, 0] - P[y, x, 0], P[v, q, 1] - P[y, x, 1], P[v, q, 2] - P[y, x, 2]; far = math.sqrt((P[y, x, 0] - cam[0]) ** 2 + (P[y, x, 1] - cam[1]) ** 2 + (P[y, x, 2] - cam[2]) ** 2)
                off = abs(dx * N[y, x, 0] + dy * N[y, x, 1] + dz * N[y, x, 2]); back = abs(dx * N[v, q, 0] + dy * N[v, q, 1] + dz * N[v, q, 2]); jump = min(off, back)
                if quiet[y, x] or quiet[v, q]:                     # a hair has no outline of its own
                    if obj[v, q] != obj[y, x] and jump > .0012 * far: best = max(best, .45)
                    continue
                if obj[v, q] != obj[y, x] and jump > .0012 * far: best = max(best, .95)
                elif jump > .0045 * far: best = max(best, .85)
                elif k != m: best = max(best, .62)
                else:
                    c = N[y, x, 0] * N[v, q, 0] + N[y, x, 1] * N[v, q, 1] + N[y, x, 2] * N[v, q, 2]
                    if c < crease:
                        if not person[y, x] and dx * (N[v, q, 0] - N[y, x, 0]) + dy * (N[v, q, 1] - N[y, x, 1]) + dz * (N[v, q, 2] - N[y, x, 2]) > 0: edge = max(edge, 1.0)
                        else: best = max(best, .5)
            out[y, x] = best; worn[y, x] = edge


# ------------------------------------------------------------------ a painting that follows the surfaces

HELD = {}                                                          # the painted key frames of the shot being drawn

@njit(parallel=True, cache=True, fastmath=True)
def follow(K, m, obj, eye, r, u, f, focal, W, H, scale, PK, oK, slack, uv, hit):
    """For every spot in this frame: where was it in the painted frame, and could it be seen there?"""
    h, w = m.shape; hk, wk = oK.shape
    for y in prange(h):
        for x in range(w):
            hit[y, x] = 0
            if m[y, x] == 0: continue
            a, b, c = K[y, x, 0], K[y, x, 1], K[y, x, 2]; dx, dy, dz = a - eye[0], b - eye[1], c - eye[2]; z = dx * f[0] + dy * f[1] + dz * f[2]
            if z < .02: continue
            q = (W / 2 + focal * (dx * r[0] + dy * r[1] + dz * r[2]) / z) * scale; v = (H / 2 - focal * (dx * u[0] + dy * u[1] + dz * u[2]) / z) * scale; uv[y, x, 0] = q / scale; uv[y, x, 1] = v / scale; i, j = int(q), int(v); best = 1e9
            for t in range(-2, 3):
                for n in range(-2, 3):
                    jj, ii = j + t, i + n
                    if ii < 0 or jj < 0 or ii >= wk or jj >= hk or oK[jj, ii] != obj[y, x]: continue
                    d = (PK[jj, ii, 0] - a) ** 2 + (PK[jj, ii, 1] - b) ** 2 + (PK[jj, ii, 2] - c) ** 2; best = min(best, d)
            hit[y, x] = 1.0 if math.sqrt(best) < slack + 4.5 * z / (focal * scale) else 0.0

FRINGE = 18                                                        # how far hair, beards and loose cloth may be painted past a body, in pixels of a picture 1080 wide

@njit(parallel=True, cache=True, fastmath=True)
def pick(img, x, y, out):
    """Colours of a picture at any places in it."""
    h, w, n = img.shape
    for i in prange(len(x)):
        a = min(max(x[i] - .5, 0.0), w - 1.001); b = min(max(y[i] - .5, 0.0), h - 1.001); u, v = int(a), int(b); s, t = a - u, b - v
        for c in range(n): out[i, c] = (img[v, u, c] * (1 - s) + img[v, u + 1, c] * s) * (1 - t) + (img[v + 1, u, c] * (1 - s) + img[v + 1, u + 1, c] * s) * t

def fill(img, known):
    """The known part carried smoothly over the rest, from close by where it can and from further away where it can't."""
    a = np.dstack([img * known[..., None], known]).astype("f4"); out = np.zeros(img.shape, "f4"); done = np.zeros(known.shape, "f4")
    for r in (4, 10, 24, 60, 150, 400): b = soft(a, r); take = np.clip(b[..., 3] / .08, 0, 1) * (1 - done); out += b[..., :3] / np.maximum(b[..., 3:], 1e-4) * take[..., None]; done += take
    return np.where(known[..., None], img, out / np.maximum(done, 1e-3)[..., None]).astype("f4")

def loose(pic, base, lay, disc, u):
    """Hair, beards and cloth that the painter let reach past the body: how much each spot beside a body belongs to it. What the drawing itself shows there, such as a line on the wall, stays with the wall."""
    folk = (lay > 0).astype(np.uint8); wide = cv2.dilate(folk, disc(FRINGE)) > 0; clear = (lay <= 0) & ~wide
    if not folk.any() or clear.sum() < 400: return np.zeros(lay.shape, "f4")
    behind, plain = fill(pic, clear), fill(base, clear); odd = cv2.dilate(np.abs(base - plain).max(2).astype("f4"), disc(3)); up = lambda x, a, b: np.clip((x - a) / (b - a), 0, 1); a = up(np.abs(pic - behind).max(2), .09, .20) * (1 - up(odd, .07, .16)) * (wide & (folk == 0)); _, lab = cv2.connectedComponents(((a > .3) | (folk > 0)).astype(np.uint8), connectivity=8)
    return cv2.GaussianBlur((a * np.isin(lab, np.unique(lab[folk > 0]))).astype("f4"), (0, 0), .8 * u)

def burning(pic, meta, disc):
    """Flames the painter put on a lamp that the take calls a flame. The camera stand lets those burn, so the painted ones come out of the picture."""
    h, w = pic.shape[:2]; out = np.zeros((h, w), bool); r, u, f = (np.array(v, "f4") for v in meta["basis"]); Y, X = np.mgrid[0:h, 0:w].astype("f4")
    for l in meta.get("lamps", []):
        if not l.get("flame"): continue
        d = np.array(l["at"], "f4") - np.array(meta["eye"], "f4"); z = float(d @ f)
        if z < .2: continue
        px = float(meta["focal"]) / z; x, y = w / 2 + float(d @ r) * px, h / 2 - float(d @ u) * px; out |= (np.abs(X - x) < .30 * px) & (Y < y + .10 * px) & (Y > y - .62 * px) & (pic[..., 0] > .60) & (pic[..., 0] - pic[..., 2] > .28)
    return cv2.dilate(out.astype(np.uint8), disc(5)) > 0 if out.any() else out

def spread(img, known):
    """Colours of the known part carried outwards into the rest, each spot from its nearest neighbour."""
    if known.all(): return img
    if not known.any(): return img
    _, lab = cv2.distanceTransformWithLabels((~known).astype(np.uint8), cv2.DIST_L2, 3, labelType=cv2.DIST_LABEL_PIXEL); ys, xs = np.nonzero(known); at = np.zeros(lab.max() + 1, np.int64); at[lab[ys, xs]] = ys * img.shape[1] + xs; return img.reshape(-1, img.shape[2])[at[lab.ravel()]].reshape(img.shape)

def hold(meta, P, m, obj, L, person, base):
    """Keep one painted frame ready: its colours cleaned along every outline, and where each of its spots is in the world."""
    i = meta["key"]; path = meta["keys"][i].get("paint")
    if not path:                                                   # not painted yet. Remember where everything was, so every drawing can say how far a painting of this frame would reach
        HELD[i] = {"P": P.copy(), "obj": obj.copy(), "layers": None, "eye": np.array(meta["eye"], "f4"), "basis": np.array(meta["basis"], "f4"), "focal": float(meta["focal"]), "size": tuple(meta["size"]), "scale": float(meta.get("scale", 1)), "f": meta["keys"][i]["f"]}; return
    W, H = meta["size"]; k = meta.get("scale", 1); pic = cv2.imdecode(np.frombuffer(Path(path).read_bytes(), np.uint8), cv2.IMREAD_COLOR)[..., ::-1]; pic = cv2.resize(pic, (W, H), interpolation=cv2.INTER_CUBIC) if pic.shape[:2] != (H, W) else pic; pic = pic.astype("f4") / 255
    lay = np.where(person, obj, np.where(m > 0, 0, -1)).astype(np.int32); lay = lay[::max(1, round(k)), ::max(1, round(k))][:H, :W] if k >= 1.5 else cv2.resize(lay.astype("f4"), (W, H), interpolation=cv2.INTER_NEAREST).astype(np.int32); u = min(W, H) / 1080; disc = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * max(1, round(r * u)) + 1,) * 2); layers = {}
    tuft = loose(pic, cv2.resize(base, (W, H), interpolation=cv2.INTER_AREA), lay, disc, u); blind = ((cv2.dilate((lay > 0).astype(np.uint8), disc(5)) > 0) | (cv2.dilate((tuft > .08).astype(np.uint8), disc(2)) > 0)) & (lay <= 0); fire = burning(pic, meta, disc) & (lay <= 0)
    for n in np.unique(lay): on = lay == n; known = cv2.erode(on.astype(np.uint8), disc(2.6)) > 0 if n > 0 else on & ~blind & ~fire; known = known if known.sum() > 40 else on; layers[int(n)] = spread(pic, known)
    if fire.any(): calm = fill(pic, (lay <= 0) & ~blind & ~fire); [layers[n].__setitem__(fire, calm[fire]) for n in (0, -1) if n in layers]
    HELD[i] = {"P": P.copy(), "obj": obj.copy(), "L": L.copy(), "layers": layers, "loose": np.dstack([pic, tuft]).astype("f4"), "blind": blind.astype("f4"), "sky": m == 0, "eye": np.array(meta["eye"], "f4"), "basis": np.array(meta["basis"], "f4"), "focal": float(meta["focal"]), "size": (W, H), "scale": float(k), "f": meta["keys"][i]["f"]}

def overpaint(base, z, meta, P, m, obj, L, person, look):
    """This frame in the painter's colours. What the painting never showed is filled with the drawing's own light in the painting's palette."""
    h, w = m.shape; k = meta.get("scale", 1); u = k * min(meta["size"]) / 1080; W, H = meta["size"]; total, weight = np.zeros((h, w, 3), "f4"), np.zeros((h, w), "f4"); f = meta["frame"]; far = {i: abs(f - q["f"]) for i, q in HELD.items() if q["layers"]}; near = min(far.values()); ids = [int(n) for n in np.unique(obj[person])]
    lead = meta.get("lead"); lead = lead if lead in far else None; eye, way = np.array(meta["eye"], "f4"), np.array(meta["basis"][2], "f4"); by = bx = sy = sx = np.zeros(0, np.int64)
    if person.any():                                               # every spot beside somebody, and the spot of his outline that is nearest to it
        dist, lab = cv2.distanceTransformWithLabels((~person).astype(np.uint8), cv2.DIST_L2, 3, labelType=cv2.DIST_LABEL_PIXEL); ys, xs = np.nonzero(person); at = np.zeros(lab.max() + 1, np.int64); at[lab[ys, xs]] = ys * w + xs; by, bx = np.nonzero((dist > 0) & (dist < FRINGE * u)); sy, sx = np.divmod(at[lab[by, bx]], w)
    A, C = np.zeros(len(by), "f4"), np.zeros((len(by), 3), "f4")
    for i, q in sorted(HELD.items(), key=lambda r: (r[0] != lead, r[0])):      # with a camera that stands still one painting is the place, and the others only show what it hid
        if i not in far: continue
        mine = 1.0 if far[i] <= near else float(np.clip(.5 + (near + 3 - far[i]) / 6, 0, 1)) if far[i] <= near + 6 else 0.0
        if not mine and lead is None: continue           # two paintings only meet for a few frames half way
        K = np.dstack([z[f"key{i}.{c}"] for c in "RGB"]).astype("f4"); uv = np.zeros((h, w, 2), "f4"); hit = np.zeros((h, w), "f4"); follow(K, m, obj, q["eye"], *q["basis"], q["focal"], q["size"][0], q["size"][1], q["scale"], q["P"], q["obj"], .012, uv, hit); see = lambda pic, on=None: cv2.remap(pic, uv[..., 0] - .5, uv[..., 1] - .5, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        col = see(q["layers"].get(0, next(iter(q["layers"].values()))))
        for n in ids:
            if n in q["layers"]: on = obj == n; ys, xs = np.nonzero(on & person); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1; part = cv2.remap(q["layers"][n], uv[y0:y1, x0:x1, 0] - .5, uv[y0:y1, x0:x1, 1] - .5, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); o = (on & person)[y0:y1, x0:x1]; col[y0:y1, x0:x1][o] = part[o]
        then = cv2.remap(q["L"], uv[..., 0] * q["scale"] - .5, uv[..., 1] * q["scale"] - .5, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); give = look.get("relight", .8); g = np.clip((.30 + L) / (.30 + then), .5, 1.8) ** give; g = cv2.GaussianBlur(np.where(hit > 0, g, 1).astype("f4"), (0, 0), 1.2 * u); col = np.clip(col, 0, 1) * g[..., None]
        edge = cv2.GaussianBlur(cv2.erode(hit, np.ones((3, 3), np.uint8)), (0, 0), 1.6 * u) * hit; edge = np.clip(edge * 1.6 - .3, 0, 1); edge = np.where(person, edge, edge * (1 - np.clip(see(q["blind"]), 0, 1))); share = np.where(person, mine, mine if lead is None else 1.0 if i == lead else np.clip(1 - weight, 0, 1)).astype("f4"); total += col * (edge * share)[..., None]; weight += edge * share
        if mine and len(by):                                       # hair and cloth past the outline go wherever the outline beside them goes
            size = q["focal"] / np.maximum((K[sy, sx] - q["eye"]) @ q["basis"][2], .05) * np.maximum((P[sy, sx] - eye) @ way, .05) / float(meta["focal"]) / k; got = np.empty((len(by), 4), "f4"); pick(q["loose"], (uv[sy, sx, 0] + (bx - sx) * size).astype("f4"), (uv[sy, sx, 1] + (by - sy) * size).astype("f4"), got); a = got[:, 3] * (hit[sy, sx] > 0) * mine; A += a; C += got[:, :3] * (g[sy, sx] * a)[:, None]
        meta.setdefault("shown", {})[i] = round(float(hit[m > 0].mean()), 3)
    paint = total / np.maximum(weight, 1e-4)[..., None]; w1 = np.clip(weight, 0, 1); out = np.zeros_like(base); s = 4; small = lambda a: cv2.resize(a, (w // s, h // s), interpolation=cv2.INTER_AREA)
    for on in ((person, (m > 0) & ~person)):                       # the palette of people and of places never mixes
        if not on.any(): continue
        v = (w1 * on).astype("f4"); ratio = np.log(np.clip((paint + .035) / (base + .035), .18, 5.5)); a = small(np.dstack([ratio * v[..., None], v]).astype("f4")); fill = np.zeros((*a.shape[:2], 3), "f4"); done = np.zeros(a.shape[:2], "f4")
        for r in (3, 10, 32, 100): b = cv2.GaussianBlur(a, (0, 0), r * u / s * 1.0); take = np.clip(b[..., 3] / .06, 0, 1) * (1 - done); fill += b[..., :3] / np.maximum(b[..., 3:], 1e-4) * take[..., None]; done += take
        own = np.clip((base + .035) * np.exp(cv2.resize(fill, (w, h), interpolation=cv2.INTER_LINEAR)) - .035, 0, 1.1); mixed = paint * w1[..., None] + own * (1 - w1[..., None]); out[on] = mixed[on]
    open_ = m == 0; alpha = (~open_).astype("f4")
    if open_.any():                                                # the painted sky is far away, so only the turn of the camera moves it
        q = HELD[min(far, key=far.get) if lead is None else lead]
        if -1 in q["layers"]:
            R = np.array(meta["basis"], "f4"); cx, cy = meta.get("crop", (0, 0))[:2]; X, Y = np.meshgrid((np.arange(w, dtype="f4") + cx + .5) / k - W / 2, H / 2 - (np.arange(h, dtype="f4") + cy + .5) / k); d = R[2] * float(meta["focal"]) + X[..., None] * R[0] + Y[..., None] * R[1]; zz = d @ q["basis"][2]; U = q["size"][0] / 2 + q["focal"] * (d @ q["basis"][0]) / zz; V = q["size"][1] / 2 - q["focal"] * (d @ q["basis"][1]) / zz; c = cv2.remap(q["layers"][-1], (U - .5).astype("f4"), (V - .5).astype("f4"), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); inside = np.clip(np.minimum(np.minimum(U, q["size"][0] - U), np.minimum(V, q["size"][1] - V)) / 40 + .5, 0, 1); out[open_] = c[open_]; alpha = np.where(open_, inside, 1).astype("f4")
    if len(by):                                                    # the painted fringe goes over whatever is behind the body it belongs to
        gone = np.linalg.norm(P - eye, axis=2); c = np.clip(C / np.maximum(A, 1e-4)[:, None], 0, 1); a = np.clip(A, 0, 1) * ((m[by, bx] == 0) | (gone[by, bx] > gone[sy, sx] - .04)); under = alpha[by, bx] * (1 - a); out[by, bx] = (c * a[:, None] + out[by, bx] * under[:, None]) / np.maximum(a + under, 1e-4)[:, None]; alpha[by, bx] = a + under; meta["loose"] = np.zeros((h, w), "f4"); meta["loose"][by, bx] = a
    place = (m > 0) & ~person; reached = weight > .5
    meta["covered"] = {"people": round(float(reached[person].mean()), 3) if person.any() else 1.0, "place": round(float(reached[place].mean()), 3) if place.any() else 1.0}
    return np.clip(out, 0, 1), alpha

def reach(z, meta, m, obj, person):
    """How much of this drawing the key frames show, whether they are painted yet or not. studio.py refuses a take where it is too little."""
    h, w = m.shape; f = meta["frame"]; far = {i: abs(f - q["f"]) for i, q in HELD.items()}; near = min(far.values()); got = np.zeros((h, w), bool)
    for i, q in HELD.items():
        if len(HELD) > 1 and far[i] > near + 6: continue
        K = np.dstack([z[f"key{i}.{c}"] for c in "RGB"]).astype("f4"); uv = np.zeros((h, w, 2), "f4"); hit = np.zeros((h, w), "f4"); follow(K, m, obj, q["eye"], *q["basis"], q["focal"], q["size"][0], q["size"][1], q["scale"], q["P"], q["obj"], .012, uv, hit); got |= hit > 0
    place = (m > 0) & ~person; meta["covered"] = {"people": round(float(got[person].mean()), 3) if person.any() else 1.0, "place": round(float(got[place].mean()), 3) if place.any() else 1.0}


# ------------------------------------------------------------------ skin and eyes from close by

def threads(z): return np.dstack([z["UV.U"], z["UV.V"]]) if "UV.U" in z else np.dstack([z["UV.X"], z["UV.Y"]])

def soft(a, r):
    """A wide blur, worked out on a small copy."""
    s = max(1, int(r / 4)); b = cv2.resize(a, None, fx=1 / s, fy=1 / s, interpolation=cv2.INTER_AREA) if s > 1 else a; b = cv2.GaussianBlur(b, (0, 0), r / s); return cv2.resize(b, (a.shape[1], a.shape[0]), interpolation=cv2.INTER_LINEAR) if s > 1 else b

def detail(img, photo, meat, P, cam, focal, much):
    """The small things of real skin, taken from the generator's free photographs: only how much darker or redder each spot is than the skin round it. The colour of the skin stays the cast's own."""
    if not meat.any() or much <= 0: return img
    lum = photo @ np.array([.30, .59, .11], "f4") + .02
    if np.ptp(lum[meat][::97]) < .01: return img                   # no photograph on this body
    r = max(2.0, .022 * focal / float(np.median(np.linalg.norm(P[meat][::97] - cam, axis=1)))); w = meat.astype("f4"); under = soft(w, r) + 1e-3; low = soft(lum * w, r) / under; k = np.clip(lum / np.maximum(low, .02), .35, 1.7) ** much; tint = photo / lum[..., None]; mean = tint[meat].mean(0); hue = np.clip(tint / mean, .75, 1.3) ** (.6 * much)
    out = img.copy(); out[meat] = (img * k[..., None] * hue)[meat]; return out

def gaze(m, P, obj, meta):
    """Which part of each eye is iris, from the direction the eye points in, so it is round whatever the mesh is like."""
    out = []
    for who in meta["people"]:
        for c, way in who.get("eyes", []):
            c, way = np.array(c, "f4"), np.array(way, "f4"); on = (obj == who["index"]) & is_in(m, "white", "iris") & (np.linalg.norm(P - c, axis=2) < .024)
            if on.sum() < 12: continue
            d = P[on] - c; d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9; r = np.degrees(np.arccos(np.clip(d @ way, -1, 1))) / 23.0; m[on] = np.where(r < 1, INDEX["iris"], INDEX["white"]); out.append((on, d, r, way, who.get("iris", "#54331D")))
    return out

def look_out(img, L, eyes, dark, lamp, glint):
    """Eyes that see: a dark ring, an iris with rays in it that is lighter at the bottom, the pupil, and the shadow of the lid over the top."""
    for on, d, r, way, colour in eyes:
        right = np.cross(way, [0, 0, 1]); right /= np.linalg.norm(right) + 1e-9; up = np.cross(right, way); x, y = d @ right, d @ up; a = np.arctan2(y, x); ray = .5 + .5 * np.sin(a * 21 + 2.6 * np.sin(a * 8 + 1) + r * 3); base = rgb(colour); col = base[None] * (.55 + .55 * ray * (1 - r) + .35 * np.clip(-y * 5, 0, 1))[:, None]; ring = np.clip((r - .74) / .24, 0, 1) ** 1.5; col = col * (1 - .78 * ring[:, None]); hole = 1 - np.clip((r - .37) / .08, 0, 1); col = col * (1 - hole[:, None]) + dark * hole[:, None]
        light = (.34 + .95 * L[on])[:, None]; k = np.clip((1 - r) / .05, 0, 1)[:, None]; lid = (1 - .45 * np.clip((y - .05) / .34, 0, 1))[:, None]; edge = (1 - .35 * np.exp(-np.maximum(0, r - 1) / .10))[:, None]; now = (img[on] * edge * (1 - k) + np.clip(col * light * 1.1, 0, 1) * k) * lid; side = 1.0 if float(right @ lamp) >= 0 else -1.0
        for gx, gy, wide, much in ((.155 * side, .165, .080, .95), (-.11 * side, -.13, .036, .40)): a = (np.clip((wide - np.hypot(x - gx, y - gy)) / .022, 0, 1) * much)[:, None]; now = now * (1 - a) + glint * a      # the window in the eye, on the side the light comes from
        img[on] = now
    return img


# ------------------------------------------------------------------ one drawing

def table(look, meta):
    """Which tones every region of every person and object uses."""
    rows, index = [], {}
    def row(c):
        key = json.dumps(c)
        if key not in index: index[key] = len(rows); rows.append(ramp(c))
        return index[key]
    base = np.full(len(REGIONS) + 1, row(BLANK), np.int32)
    for name, i in INDEX.items():
        if look["colours"].get(name): base[i] = row(look["colours"][name])
    own = {}
    for who in meta["people"]:
        t = base.copy()
        for name in ("skin", "face", "nail"):
            if who.get("skin"): t[INDEX[name]] = row(who["skin"])
        for name, c in who.get("colours", {}).items():
            if c and name in INDEX: t[INDEX[name]] = row(c)
        if who.get("skin") and not who.get("colours", {}).get("lips"): rows.append(ramp(who["skin"]) * .64 + ramp(look["colours"].get("lips", who["skin"])) * .36); t[INDEX["lips"]] = len(rows) - 1      # lips are his own skin, a little redder
        t[INDEX["strand"]] = t[INDEX["hair"]]; own[who["index"]] = t
    for i, c in meta.get("things", {}).items():
        t = base.copy()
        for name, v in c.items():
            if v and name in INDEX: t[INDEX[name]] = row(v)
        own[int(i)] = t
    return np.stack(rows).astype("f4"), base, own

def pattern(img, uv, m, obj, meta):
    """Stripes, borders and hems woven into cloth, laid along the cloth's own threads. rows are [from, to, colour] down the garment, columns go round it."""
    for who in meta["people"]:
        for region, p in who.get("weave", {}).items():
            on = (obj == who["index"]) & (m == INDEX[region])
            if not on.any(): continue
            v, u = uv[..., 1][on], uv[..., 0][on]; c = img[on]; bright = c.max(1, keepdims=True)
            for a, b, colour in p.get("rows", []): k = ((v >= a) & (v < b))[:, None]; c = np.where(k, rgb(colour) * (bright * .92 + .06), c)
            for a, b, colour in p.get("columns", []): k = ((u % 1 >= a) & (u % 1 < b))[:, None]; c = np.where(k, rgb(colour) * (bright * .92 + .06), c)
            for n, wide, colour in p.get("pleats", []): k = (np.abs((u * n) % 1 - .5) > .5 - wide / 2)[:, None]; c = np.where(k, c * .78 + rgb(colour) * bright * .10, c)
            img[on] = c

def lens(img, alpha, far, focus, spec, u):
    """Depth of field. What is well behind or in front of the point in focus goes soft, and never bleeds onto the person."""
    behind, front = spec.get("far", 0) * u, spec.get("near", 0) * u; ease = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1)); out, a = img, alpha.astype("f4")
    def soft(layer, r): s = max(1, int(r / 3)); small = cv2.resize(layer, None, fx=1 / s, fy=1 / s, interpolation=cv2.INTER_AREA) if s > 1 else layer; small = cv2.GaussianBlur(small, (0, 0), r / s); return cv2.resize(small, (layer.shape[1], layer.shape[0]), interpolation=cv2.INTER_LINEAR) if s > 1 else small
    if behind > .4:
        a0, a1 = spec.get("behind", [.35, 2.2]); t = ease((far / focus - 1 - a0) / (a1 - a0)); t[alpha <= 0] = 1; on = (t > .02).astype("f4")
        if on.any():
            sky = on * alpha; w = soft(on, behind) + 1e-4; c = soft(np.dstack([img * sky[..., None], sky]).astype("f4"), behind); cover = c[..., 3] / w; c = c[..., :3] / np.maximum(c[..., 3:], 1e-4); k = (t * on)[..., None]; out = img * (1 - k) + c * k; a = alpha * (1 - k[..., 0]) + np.clip(cover, 0, 1) * k[..., 0]
    if front > .4:
        n0, n1 = spec.get("before", [.25, .55]); n = (ease((1 - far / focus - n0) / (n1 - n0)) * (alpha > 0)).astype("f4")
        if n.max() > .05:
            keep = 1 - n; under = soft(np.dstack([out * (keep * a)[..., None], keep * a, keep]).astype("f4"), front * 1.6); fill = under[..., :3] / np.maximum(under[..., 3:4], 1e-3); fa = np.clip(under[..., 3] / np.maximum(under[..., 4], 1e-3), 0, 1); base = out * keep[..., None] + fill * n[..., None]; ba = a * keep + fa * n
            top = soft(np.dstack([img * n[..., None], n]).astype("f4"), front); ta = np.clip(top[..., 3], 0, 1); out = (base * (ba * (1 - ta))[..., None] + top[..., :3]) / np.maximum(ba * (1 - ta) + ta, 1e-4)[..., None]; a = ba * (1 - ta) + ta
    return out, a

def effects(img, uv, obj, meta):
    """Things that happen on a drawn surface. drain: a painted thing loses its colour and only its outline stays. write: the lines of a sheet appear under the pen, right to left."""
    f, ease = meta["frame"], lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
    for e in meta.get("effects", []):
        on = obj == e["thing"]
        if not on.any(): continue
        ys, xs = np.nonzero(on); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1; c, o, u, v = img[y0:y1, x0:x1], on[y0:y1, x0:x1], uv[y0:y1, x0:x1, 0], uv[y0:y1, x0:x1, 1]; lum = c @ np.array([.30, .59, .11], "f4")
        if e["kind"] == "drain":
            (a, b), (p, q) = e["u"], e["v"]; soft = lambda t, lo, hi: ease((t - lo) / .02) * ease((hi - t) / .02); m = soft(u, a, b) * soft(v, p, q) * o; k = float(ease((f - e["f"]) / e.get("over", 9))); wall = rgb(e.get("to", "#6E8288")); around = cv2.GaussianBlur(lum, (0, 0), 40); ink = 1 - ease((lum - .10) / .16); bare = wall * (np.clip(around, .15, .8) / max(.05, float(np.median(around[o]))) * .8)[..., None] * (.92 + .16 * np.clip(lum - around, -.5, .5))[..., None]; bare = bare * (1 - .42 * ink[..., None]); w = (m * k)[..., None].astype("f4"); c[:] = c * (1 - w) + bare * w
        if e["kind"] == "write":
            n = e.get("lines", 9); done = float(np.clip((f - e["f"]) / max(1, e["until"] - e["f"]), 0, 1)) * (e.get("to_line", n) - e.get("from_line", 0)) + e.get("from_line", 0); row = (1 - v) * (n + 1) - .5; i = np.floor(row); seen = np.where(i < math.floor(done), 1.0, np.where(i == math.floor(done), ease((done - math.floor(done) - (1 - u)) / .02 + .5), 0.0)); r = max(3, int(e.get("wide", 9))); clean = cv2.GaussianBlur(cv2.dilate(c, np.ones((2 * r + 1, 2 * r + 1), np.uint8)), (0, 0), r) * .94; dark = np.clip((clean.mean(2) - c.mean(2)) / .10, 0, 1); inside = ((u > .02) & (u < .98) & (v > .03) & (v < .97) & o).astype("f4"); w = (dark * (1 - seen) * inside)[..., None].astype("f4"); c[:] = c * (1 - w) + clean * w
    return img

def light_row(l): d = l.get("dir"); d = np.array(d, "f4") / (np.linalg.norm(d) + 1e-9) if d else np.zeros(3, "f4"); return [*l["at"], l.get("reach", 1.0), l.get("power", 1.0), l.get("wrap", .35), *d, math.cos(math.radians(l.get("cone", 180))) if l.get("dir") else -2.0]

def draw(z, meta):
    """Returns the finished drawing as BGRA, at the size of the film."""
    look = meta["look"]; f = meta["frame"]; k = meta.get("scale", 1); u = k * min(meta["size"]) / 1080; m = z["Material Index.X"].astype(np.int32); obj = z["Object Index.X"].astype(np.int32); h, w = m.shape
    P = np.dstack([z[f"Position.{c}"] for c in "XYZ"]).astype("f4"); N = np.dstack([z[f"Normal.{c}"] for c in "XYZ"]).astype("f4"); S = np.clip(z["Diffuse Direct.R"], 0, 1).astype("f4")
    ids = [p["index"] for p in meta["people"]]; person = np.isin(obj, ids) & (m > 0); wearing = np.isin(obj, meta.get("worn", [])); person |= wearing; ground = is_in(m, "floor"); true_m = m.copy(); stub = np.zeros((h, w), "f4"); marks = np.zeros((h, w), np.uint8); cam = np.array(meta["eye"], "f4")
    for who in meta["people"]:
        here = (obj == who["index"]) & is_in(m, "face", "lips")
        if here.any(): ink.paint_face(m, P, who, here, stub, marks, float(np.median(np.abs(np.diff(P[here][:4000], axis=0)).sum(1))), .0011)
        for spot in [] if who.get("eyes") else who.get("glint", []): marks[(m == INDEX["iris"]) & (np.linalg.norm(P - np.array(spot, "f4"), axis=2) < .0019)] = 3
    eyes = gaze(m, P, obj, meta); hairs = m == INDEX["strand"]; home = np.dstack([z[f"key0.{c}"] for c in "RGB"]).astype("f4") if "key0.R" in z else P; tones, base, own = table(look, meta); tone = base[m]
    for i, t in own.items(): on = obj == i; tone[on] = t[m[on]]
    alb = np.dstack([z[f"Diffuse Color.{c}"] for c in "RGB"]).astype("f4") if "Diffuse Color.R" in z else np.zeros((1, 1, 3), "f4"); use = np.zeros(len(REGIONS) + 1, np.bool_)
    if alb.shape[0] > 1: alb = np.clip(alb, 0, 1) ** (1 / 2.2); use[INDEX["painted"]] = True
    small = max(1, round(2 * u)); ox, oy = (int(v) // small for v in meta.get("crop", (0, 0))[:2]); on = (m > 0)[::small, ::small]; ao = np.ones(on.shape, "f4"); occlusion(P[::small, ::small], N[::small, ::small], on, cam, float(meta["focal"] * k / small), look.get("reach", .30), ox, oy, ao); ao = cv2.resize(cv2.GaussianBlur(cv2.medianBlur(ao, 5), (0, 0), 3.2), (w, h), interpolation=cv2.INTER_LINEAR); ao = 1 - (1 - ao) * look.get("contact", 1.0)
    bd = {"soft": .055, "blood": .5, "shine": .16, "tight": 16, "fine": .75, "fill": {"from": None, "power": .20, "wrap": .35, "colour": "#7FB2C8"}, **look.get("body", {})}; fl = {"power": .20, "wrap": .35, "colour": "#7FB2C8", **bd["fill"]}; kd = np.array(meta["lamp"], "f4"); kd /= np.linalg.norm(kd)
    if fl.get("from"): fd = np.array(fl["from"], "f4")
    else: view = np.array(meta.get("aim", [0, 1, 0]), "f4"); right = np.cross(view, [0, 0, 1]); fd = -np.sign(kd @ right or 1) * right * 1.0 - view * .55 + np.array([0, 0, .15], "f4")      # by itself: from the side the moon isn't on, a little in front
    fd = fd / (np.linalg.norm(fd) + 1e-6); fine = np.ones((h, w), "f4")
    if person.any() and bd["fine"]: tiny = np.ones(on.shape, "f4"); occlusion(P[::small, ::small], N[::small, ::small], on & person[::small, ::small], cam, float(meta["focal"] * k / small), look.get("reach", .30) * .22, ox, oy, tiny); fine = cv2.resize(cv2.GaussianBlur(cv2.medianBlur(tiny, 3), (0, 0), 1.3), (w, h), interpolation=cv2.INTER_LINEAR)
    flesh = np.zeros(len(REGIONS) + 1, np.bool_); flesh[[INDEX[n] for n in ("skin", "face", "lips", "nail")]] = True
    key, sky, low = look["key"], look["sky"], look["low"]; lamps = [l for l in look.get("lamps", []) + meta.get("lamps", [])]; bands = np.array(look.get("bands", [.13, .34, .62, .90]), "f4"); rim = look.get("rim", {}); hz = look.get("haze", {})
    rough = np.zeros(len(REGIONS) + 1, "f4"); gloss = np.zeros(len(REGIONS) + 1, "f4")
    for n, v in look.get("rough", {}).items(): rough[INDEX[n]] = v
    for n, v in look.get("gloss", {}).items(): gloss[INDEX[n]] = v
    for who in meta["people"]:                                     # cropped hair is made of small curls, in the head's own space so they never swim
        on = (obj == who["index"]) & (m == INDEX["hair"]) & (true_m != INDEX["hair"])
        if on.any() and who.get("hair", {}).get("style", "cropped") != "bald": H = np.array(who["head"], "f4"); q = P[on] @ H[:3, :3].T + H[:3, 3]; chin = who["marks"]["ear"][2] - .012; beard = q[:, 2] < chin; S[on] = np.clip(np.where(beard, S[on] * .82 + (strands(q.astype("f4")) - .5) * .62 * (.25 + S[on]), S[on] * (.62 + .75 * curls(q.astype("f4")))), 0, 1)
    if hairs.any():                                                # each hair is dark at the root and has its own shade. Some of an older man's are grey
        one, along = threads(z)[hairs].T; lit = S[hairs] * (.40 + .80 * along) * (.70 + .60 * one); ao[hairs] *= .60 + .40 * along; grey = np.zeros(len(one), "f4")
        for who in meta["people"]: grey[obj[hairs] == who["index"]] = who.get("hair", {}).get("grey", 0)
        S[hairs] = np.clip(np.where(one > 1 - grey, lit * .8 + .55 * along, lit), 0, 1.3); gloss[INDEX["strand"]] = max(gloss[INDEX["strand"]], gloss[INDEX["hair"]] * 1.4)
    if look.get("face_fill"): S = np.where(person & is_in(m, "face", "lips", "white", "iris"), S + look["face_fill"], S).astype("f4")      # a card held near the face, as on any set
    img = np.zeros((h, w, 3), "f4"); L = np.zeros((h, w), "f4"); to = np.array(rim.get("from", meta["lamp"]), "f4"); to /= np.linalg.norm(to)
    shade(P, N, S, m, obj, tone, tones, alb, use, ao, stub, marks, ground, person, cam, float(key["power"]), rgb(key["colour"]), float(sky["power"]), rgb(sky["colour"]), float(low["power"]), rgb(low["colour"]), np.array([light_row(l) for l in lamps], "f4").reshape(-1, 10), np.array([rgb(l["colour"]) for l in lamps], "f4").reshape(-1, 3),
          bands, float(look.get("soft", .018)), 0.0, rgb(rim.get("colour", "#FFFFFF")), to, rough, np.array([hz.get("from", 0), hz.get("thick", 0), hz.get("most", 1), hz.get("low", 1.5), hz.get("high", 6)], "f4"), rgb(hz.get("colour", "#000000")), gloss, rgb(look.get("shadow", "#101A3C")), np.array([bd["soft"], bd["blood"], bd["shine"], bd["tight"], bd["fine"]], "f4"), np.array([*fd, fl["power"], fl["wrap"]], "f4"), rgb(fl["colour"]), kd, flesh, fine, float(look.get("vary", .13)), home, img, L)
    if alb.shape[0] > 1:
        done = np.isin(obj, [w["index"] for w in meta["people"] if w.get("painted_skin")]) & person & flesh[m]; img = detail(img, alb, person & flesh[m] & ~done, P, cam, float(meta["focal"]) * k, look.get("photo", 1.1))
        if done.any(): img[done] = np.clip(img[done] * np.clip(2 * alb[done], .2, 1.9) ** look.get("skin_art", 1.0), 0, 1.2)      # skins.py keeps how much lighter or darker each spot is, with grey for no difference
    if eyes: img = look_out(np.clip(img, 0, 1), L, eyes, rgb(look.get("ink", "#070B1E")), kd, rgb(look.get("glint", "#FFF7E0")))
    if "UV.X" in z or "UV.U" in z: pattern(img, np.dstack([z["UV.U"], z["UV.V"]]) if "UV.U" in z else np.dstack([z["UV.X"], z["UV.Y"]]), m, obj, meta)
    if rim.get("power", 0):
        d = np.array(meta["rim_screen"], "f4"); d /= np.linalg.norm(d) + 1e-6
        if rim.get("people", True): edge_light(P, N, m, obj, m > 0, cam, to, float(d[0]), float(d[1]), float(rim.get("wide", 7) * u), float(rim["power"]), rgb(rim["colour"]), person, img)
        if rim.get("things", .5): edge_light(P, N, m, obj, m > 0, cam, to, float(d[0]), float(d[1]), float(rim.get("wide", 7) * u * .7), float(rim["power"] * rim.get("things", .5)), rgb(rim["colour"]), (m > 0) & ~person & ~ground, img)
    painted = any(q["layers"] for q in HELD.values()) and "key" not in meta
    if "key" in meta:
        if any(q["layers"] for q in HELD.values()) and not meta["keys"][meta["key"]].get("paint"):      # the paintings before this one, carried on to this moment. The painter goes on from there
            now = cv2.resize(overpaint(np.clip(img, 0, 1), z, dict(meta), P, m, obj, L, person, look)[0], tuple(meta["size"]), interpolation=cv2.INTER_AREA); Path(meta["out"]).with_name(Path(meta["out"]).stem + "-from.png").write_bytes(cv2.imencode(".png", (np.clip(now[..., ::-1], 0, 1) * 255 + .5).astype(np.uint8))[1].tobytes())
        hold(meta, P, m, obj, L, person, np.clip(img, 0, 1).astype("f4"))
    elif HELD and not painted: reach(z, meta, m, obj, person)
    if painted: img, sheet_alpha = overpaint(np.clip(img, 0, 1), z, meta, P, m, obj, L, person, look)
    if meta.get("effects") and "key" not in meta: img = effects(np.clip(img, 0, 1).astype("f4"), np.dstack([z["UV.U"], z["UV.V"]]) if "UV.U" in z else np.dstack([z["UV.X"], z["UV.Y"]]), obj, meta)
    # ink: brows, creases, lashes, then the thin tinted line
    dark = rgb(look.get("ink", "#070B1E")); ink_at = ((marks == 2) * .34 + (marks == 1) * .92 + is_in(true_m, "lash") * .95) * ~hairs
    if not painted: img = img * (1 - ink_at[..., None]) + dark * ink_at[..., None]; img[marks == 3] = rgb(look.get("glint", "#FFF7E0"))
    line = np.zeros((h, w), "f4"); worn = np.zeros((h, w), "f4"); kind = np.where(person & is_in(m, "face", "lips", "nail", "skin"), INDEX["skin"], m); kind = np.where(ground, INDEX["floor"], kind); nail = is_in(m, "nail", "lips") & person; quiet = hairs | is_in(m, "hair") & (true_m != INDEX["hair"]) & np.isin(obj, [w["index"] for w in meta["people"] if w.get("strands")])
    outline(P, N, kind.astype(np.int32), obj, cam, float(u), float(look.get("crease", .80)), person, quiet, line, worn); line = np.where(ground & (line < 1), np.where(line >= .95, line, 0), line)
    if "key" in meta: meta["lines"] = (np.clip(cv2.resize(line, tuple(meta["size"]), interpolation=cv2.INTER_AREA) * max(1, k), 0, 1) * 255).astype(np.uint8)      # where a pen would go in this key frame. repaint.py lines a painting up along these and nowhere else
    if painted: line = np.where(line >= .84, line, 0) * np.where(person, 1.0, look.get("set_outline", .5)) * (1 - np.clip(1.3 * cv2.dilate(meta["loose"], np.ones((2 * round(2 * u) + 1,) * 2, np.uint8)), 0, 1) if "loose" in meta else 1); L = L * .6      # the painting has its own inner lines. The outline is drawn fresh, because it changes with every move
    wide = (look.get("contour", 2.6) if painted else look.get("line", 1.5)) * u; pen = cv2.GaussianBlur(cv2.dilate(line, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * max(0, round(wide / 2 - .5)) + 1,) * 2)), (0, 0), max(.45, .32 * u)); soft = cv2.GaussianBlur(L, (0, 0), 4 * u)
    pen = np.clip(pen * (1 - look.get("lost", .72) * np.clip(soft * 1.15 - .1, 0, 1)), 0, 1) * look.get("line_ink", .8); pen *= 1.0 if painted else np.where(person, 1.0, look.get("set_line", .55)); under = cv2.erode(img, np.ones((3, 3), np.uint8)); img = img * (1 - pen[..., None]) + (under * .28 + dark * .72) * pen[..., None]
    if look.get("wear", .5) and not painted:                                       # chipped, not drawn with a ruler: the bright edge comes and goes along the stone
        bright = cv2.GaussianBlur(cv2.dilate(worn, np.ones((2, 2), np.uint8)), (0, 0), max(.5, .45 * u)) * chipped(P) * np.clip(.10 + soft * 1.2, 0, 1) * look.get("wear", .5) * ~ground; img = img + (np.clip(img * 1.45 + .10, 0, 1) - img) * np.clip(bright, 0, 1)[..., None]
    solid = (m > 0).astype("f4")
    if look.get("ground", "solid") == "shadow": alpha = np.where(ground, np.clip(1 - S / np.maximum(.02, S.max()), 0, 1) * look.get("cast", .5) + (1 - ao) * .8, solid); img = np.where(ground[..., None], rgb(look.get("cast_colour", "#050818")), img)
    else: alpha = solid
    if painted: alpha = sheet_alpha
    if look.get("focus") and meta.get("focus") and "key" not in meta: img, alpha = lens(np.clip(img, 0, 1).astype("f4"), alpha, np.linalg.norm(P - cam, axis=2).astype("f4"), float(meta["focus"]), look["focus"], u)
    out = np.dstack([np.clip(img[..., ::-1], 0, 1) * alpha[..., None], alpha]); W, H = meta["size"]; x, y = (round(v / k) for v in meta.get("crop", (0, 0))[:2])
    if k != 1: out = cv2.resize(out, (round(w / k), round(h / k)), interpolation=cv2.INTER_AREA)
    if meta.get("lamps"):                                          # what stands in front of each lamp, so the camera stand can let its flame burn behind it
        away = np.linalg.norm(P - cam, axis=2); f3 = np.dstack([((m > 0) & (away < np.linalg.norm(np.array(l["at"], "f4") - cam) - .05)).astype("f4") for l in (meta["lamps"] * 3)[:3]]); f3 = cv2.resize(f3, (max(1, round(w / k / 2)), max(1, round(h / k / 2))), interpolation=cv2.INTER_AREA); meta["front"] = np.zeros((H // 2, W // 2, 3), np.uint8); part = meta["front"][y // 2:y // 2 + f3.shape[0], x // 2:x // 2 + f3.shape[1]]; part[:] = (f3 * 255).astype(np.uint8)[:part.shape[0], :part.shape[1]]
    a = out[..., 3:]; out = np.dstack([out[..., :3] / np.maximum(a, 1e-4), a]); page = np.zeros((H, W, 4), np.uint8); part = page[y:y + out.shape[0], x:x + out.shape[1]]; part[:] = (np.clip(out, 0, 1) * 255 + .5).astype(np.uint8)[:part.shape[0], :part.shape[1]]
    return page


def paint(raw, note, keep=False):
    meta = json.load(open(note, encoding="utf-8")); z = read_exr(raw); img = draw(z, meta)
    if meta["look"].get("atlas"):                                   # for skins.py: where on the body's own map every pixel of skin lies
        P = np.dstack([z[f"Position.{c}"] for c in "XYZ"]); N = np.dstack([z[f"Normal.{c}"] for c in "XYZ"]); v = np.array(meta["eye"], "f4") - P; far = np.linalg.norm(v, axis=2); flesh = is_in(z["Material Index.X"].astype(np.int32), "skin", "face", "lips", "nail"); np.savez_compressed(str(Path(meta["out"]).with_suffix(".npz")), uv=threads(z).astype("f4"), flesh=flesh, turn=np.abs((N * v).sum(2) / (far + 1e-6)).astype("f2"), px=float(meta["focal"]) * meta.get("scale", 1) / float(np.median(far[flesh])))
    part = meta["out"] + ".part"; Path(part).write_bytes(cv2.imencode(".png", img, [cv2.IMWRITE_PNG_COMPRESSION, 2])[1].tobytes()); os.replace(part, meta["out"])
    if "front" in meta: Path(meta["out"]).with_name(Path(meta["out"]).stem + "-front.png").write_bytes(cv2.imencode(".png", meta["front"])[1].tobytes())
    if "lines" in meta: Path(meta["out"]).with_name(Path(meta["out"]).stem + "-lines.png").write_bytes(cv2.imencode(".png", meta["lines"])[1].tobytes())
    if "covered" in meta: rows = Path(meta["out"]).with_name("painted.json"); known = json.loads(rows.read_text(encoding="utf-8")) if rows.exists() else {}; known[Path(meta["out"]).stem] = meta["covered"]; rows.write_text(json.dumps(known), encoding="utf-8")
    if not keep: os.remove(raw)

if __name__ == "__main__":
    if "--serve" in sys.argv:                                      # rig.py keeps one painter open for a whole shot and names one drawing a line
        for row in sys.stdin:
            if row.strip(): paint(*row.rstrip("\n").split("\t"), keep="--keep" in sys.argv)
    else: paint(*sys.argv[1:3], keep="--keep" in sys.argv)
