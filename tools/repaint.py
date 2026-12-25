#!/usr/bin/env python3
"""Lines a painted key frame up with the drawing it was painted over, so it can be pinned to the bodies.

  python tools/repaint.py FOLDER [SHOT...] [--again]     art/keys/KEY.png + its newest plate -> art/aligned/KEY.png and KEY.json

An image model keeps the composition but lets things drift by a few pixels, sometimes by forty. This finds the drift from the edges, coarse to fine,
bends the painting back, and says how much is left. A painting that still sits more than a few pixels off, or had to be bent
by more than 150, doesn't fit the drawing: it goes to art/aligned/refused and the key has to be painted again. The drawing
desk only pins a painting that was lined up with this version of the take, which KEY.json remembers. Keys that were lined up
already are skipped unless --again is given. plates.py says which plate is in charge. Needs numpy and OpenCV.
"""
import json, sys
from pathlib import Path
import cv2
import numpy as np

def grey(img): return cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
def edges(img, s):
    g = cv2.GaussianBlur(cv2.createCLAHE(3.0, (8, 8)).apply(grey(img)), (0, 0), s); e = cv2.magnitude(cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1)); return (np.clip(e / (np.percentile(e, 97) + 1e-6), 0, 1) ** .7 * 255).astype("u1")
def bend(img, flow): h, w = flow.shape[:2]; x, y = np.meshgrid(np.arange(w, dtype="f4"), np.arange(h, dtype="f4")); return cv2.remap(img, x + flow[..., 0], y + flow[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)

def smooth(flow, trust, sigma):
    w = cv2.GaussianBlur(trust, (0, 0), sigma) + 1e-3; return np.dstack([cv2.GaussianBlur(flow[..., i] * trust, (0, 0), sigma) / w for i in (0, 1)])

def settle(flow, trust, sigma, soft, least=.004):
    """The drift that the outlines near each spot agree on. An outline only says how far the painting is off across it, never along it, so nothing is slid down a spear or along a roof, and where nothing holds, nothing moves."""
    gx, gy = cv2.Sobel(soft, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(soft, cv2.CV_32F, 0, 1, ksize=3); n = np.sqrt(gx * gx + gy * gy) + 1e-6; gx, gy = gx / n, gy / n
    xx, xy, yy = trust * gx * gx, trust * gx * gy, trust * gy * gy; bx, by = xx * flow[..., 0] + xy * flow[..., 1], xy * flow[..., 0] + yy * flow[..., 1]
    xx, xy, yy, bx, by = (cv2.GaussianBlur(v.astype("f4"), (0, 0), sigma) for v in (xx, xy, yy, bx, by)); xx, yy = xx + least, yy + least; det = xx * yy - xy * xy
    return np.dstack([(yy * bx - xy * by) / det, (xx * by - xy * bx) / det]).astype("f4")

def align(src, art, sky=None, hold=None):
    """Returns the painting in the drawing's own geometry, and what drift is left on the edges in pixels. sky says where the drawing is open sky: that part stays as the painter made it, so a moon stays round. hold says where the drawing has an outline: only there is the painting compared with it, because ornament on a wall is never repainted sign for sign, and matching it tears the picture."""
    h, w = src.shape[:2]; art = cv2.resize(art, (w, h), interpolation=cv2.INTER_CUBIC); total = np.zeros((h, w, 2), "f4")
    for scale, blur, sigma, preset in ((.25, 2.2, 26, 2), (.25, 1.4, 14, 2), (.5, 1.6, 14, 2), (.5, 1.2, 8, 2), (.5, 1.2, 6, 2), (1, 1.6, 9, 1), (1, 1.2, 5, 1), (1, 1.0, 4, 1)):
        now = bend(art, total); size = (round(w * scale), round(h * scale)); a, b = (cv2.resize(i, size, interpolation=cv2.INTER_AREA) for i in (src, now)); ea, eb = edges(a, blur), edges(b, blur); d = cv2.DISOpticalFlow_create(preset); d.setFinestScale(0 if scale < 1 else 1); f = d.calc(ea, eb, None); back = d.calc(eb, ea, None)
        x, y = np.meshgrid(np.arange(size[0], dtype="f4"), np.arange(size[1], dtype="f4")); same = np.linalg.norm(f + cv2.remap(back, x + f[..., 0], y + f[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE), axis=2); trust = (ea.astype("f4") / 255) * np.exp(-(same / 1.8) ** 2) + 1e-4; trust = trust if hold is None else trust * cv2.resize(hold, size, interpolation=cv2.INTER_AREA) + 1e-6; f = settle(f, trust, sigma * min(w, h) / 1008 * (scale * 2 if scale < 1 else 1.6), cv2.GaussianBlur(grey(a).astype("f4"), (0, 0), blur)); f = cv2.resize(f, (w, h), interpolation=cv2.INTER_LINEAR) / scale; step_ = bend(total, f) + f; total = step_.astype("f4")
    hide = sky if sky is not None else np.zeros((h, w), bool)
    if hide.any(): total = (total * (1 - cv2.GaussianBlur(hide.astype("f4"), (0, 0), 9)[..., None])).astype("f4")      # the sky stays as the painter made it
    out = bend(art, total); ea, eb = edges(src, 1.4), edges(out, 1.4); left = np.linalg.norm(cv2.DISOpticalFlow_create(1).calc(ea, eb, None), axis=2)[(ea > 110) & ~hide & (True if hold is None else hold > .3)]; return out, float(np.median(left)), float(np.percentile(left, 90)), float(np.abs(total).max())

def main(folder, shots, again=False):
    import plates as shelf
    folder = Path(folder).resolve(); (folder / "art" / "aligned").mkdir(parents=True, exist_ok=True); bad = 0; read = lambda p: cv2.imdecode(np.frombuffer(Path(p).read_bytes(), "u1"), cv2.IMREAD_COLOR)
    for name, shot, key in shelf.keys(folder, shots):
        plates = shelf.plates(folder, name)
        if not plates: print(f"{name}: not painted yet"); continue
        if not again and shelf.state(folder, name)[0] in ("ready", "paint again"): fits = shelf.state(folder, name)[0] == "ready"; bad += not fits; print(f"{name}: {plates[-1].name} was lined up already and {'fits' if fits else 'does not fit. Paint this key again'}"); continue
        raw = folder / "drawn" / shot / f"key{name.rsplit('-', 1)[1]}.png"; guide = read(key); a = cv2.imdecode(np.frombuffer(raw.read_bytes(), "u1"), cv2.IMREAD_UNCHANGED) if raw.is_file() else None; sky = cv2.resize(a[..., 3], guide.shape[1::-1], interpolation=cv2.INTER_AREA) < 128 if a is not None and a.ndim == 3 and a.shape[2] == 4 else None      # the drawing desk's own key frame knows where the sky is open
        lines = raw.with_name(raw.stem + "-lines.png"); hold = np.clip(cv2.GaussianBlur(cv2.dilate(cv2.resize(read(lines)[..., 0], guide.shape[1::-1], interpolation=cv2.INTER_AREA), np.ones((9, 9), np.uint8)).astype("f4") / 255, (0, 0), 2) * 1.6, 0, 1) if lines.is_file() else None      # the outlines of the drawing desk's own key frame
        out, mid, most, moved = align(guide, read(plates[-1]), sky, hold); ok = mid < 2.5 and most < 9 and moved < 150; bad += not ok; target = folder / "art" / "aligned" / f"{name}.png"; stamp = key.with_suffix(".json")
        if ok: cv2.imencode(".png", out)[1].tofile(str(target))
        else: target.unlink(missing_ok=True); (target.parent / "refused").mkdir(exist_ok=True); cv2.imencode(".jpg", out)[1].tofile(str(target.parent / "refused" / f"{name}.jpg"))
        target.with_suffix(".json").write_text(json.dumps({**(json.loads(stamp.read_text(encoding="utf-8")) if stamp.exists() else {}), "plate": plates[-1].name, "plate_sha256": shelf.sha(plates[-1]), "key_sha256": shelf.sha(key), "mid": round(mid, 1), "most": round(most, 1), "moved": round(moved), "ok": bool(ok)}, indent=1) + "\n", encoding="utf-8")
        print(f"{name}: {plates[-1].name}, drift was up to {moved:.0f} px, now {mid:.1f} px in the middle and {most:.1f} at worst{'' if ok else '. It does not fit the drawing: look at art/aligned/refused and paint this key again'}")
    return int(bad > 0)

if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr): stream.reconfigure(encoding="utf-8")
    sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.exit(main(sys.argv[1], [a for a in sys.argv[2:] if a != "--again"], "--again" in sys.argv))
