#!/usr/bin/env python3
"""Finds when every written word is spoken, from the recording and the script. No guessing: it never invents a word, and it says where the voice and the script differ.

  python tools/align.py FOLDER [--voice voice-02.wav] [--out FILE] [--read]

It runs the Arabic wav2vec2 model kept in models/batata-align (jonatasgrosman/wav2vec2-large-xlsr-53-arabic) with NumPy alone, then lays the script over it letter by letter.
The result is a list of {word, start, end, sure} that `batata.py words FOLDER FILE` reads. "sure" runs from 0 to 1. Below .15 listen to that word yourself.
--read prints what the model hears by itself, which shows skipped or changed words. The models folder is looked for in the workspace that BATATA_HOME names. Set BATATA_ALIGN to the model folder if it lives somewhere else.
"""
import argparse, io, json, math, os, pickle, re, struct, subprocess, sys, wave, zipfile
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))

def model_folder():
    homes = [os.environ.get("BATATA_ALIGN")] + [str(h / "models" / "batata-align" / "xlsr-ar-af46c2d") for h in (Path(os.environ.get("BATATA_HOME") or HERE.parent.parent), HERE.parent.parent)]
    return next((Path(h) for h in homes if h and (Path(h) / "config.json").exists()), None) or sys.exit("The Arabic speech model isn't here. Set BATATA_ALIGN to its folder")

def weights(path):
    """The tensors of a PyTorch file, without PyTorch. Nothing in the file is ever run: only tensor records are accepted."""
    z = zipfile.ZipFile(path); root = next(n for n in z.namelist() if n.endswith("data.pkl"))[:-len("data.pkl")]; kinds = {"FloatStorage": "<f4", "HalfStorage": "<f2", "LongStorage": "<i8", "DoubleStorage": "<f8", "IntStorage": "<i4", "BoolStorage": "?"}
    class Kind:
        def __init__(self, name): self.name = name
    def rebuild(store, offset, size, stride, *_):
        kind, key = store
        n = np.frombuffer(z.read(f"{root}data/{key}"), kinds[kind])[offset:]; size = tuple(size); plain = tuple(int(np.prod(size[i + 1:])) for i in range(len(size)))
        return n[:int(np.prod(size))].reshape(size) if tuple(stride) == plain or not size else np.lib.stride_tricks.as_strided(n, size, tuple(s * n.itemsize for s in stride)).copy()
    class Safe(pickle.Unpickler):
        def find_class(self, module, name):
            if name in kinds: return Kind(name)
            if (module, name) == ("torch._utils", "_rebuild_tensor_v2"): return rebuild
            if (module, name) == ("collections", "OrderedDict"): from collections import OrderedDict; return OrderedDict
            raise pickle.UnpicklingError(f"{module}.{name} isn't allowed")
        def persistent_load(self, x): return x[1].name, x[2]
    return Safe(io.BytesIO(z.read(root + "data.pkl"))).load()

def gelu(x):
    """The exact curve, through a good short formula for erf."""
    a = np.abs(x) / math.sqrt(2); t = 1 / (1 + .3275911 * a); e = 1 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - .284496736) * t + .254829592) * t * np.exp(-a * a); return (x * (.5 + .5 * np.sign(x) * e)).astype("f4")

def norm(x, w, b): m = x.mean(-1, keepdims=True); return (x - m) / np.sqrt(((x - m) ** 2).mean(-1, keepdims=True) + 1e-5) * w + b

class Ear:
    def __init__(self, folder):
        self.w = {k: v.astype("f4", copy=False) if v.dtype.kind == "f" else v for k, v in weights(folder / "pytorch_model.bin").items()}; self.c = json.loads((folder / "config.json").read_text(encoding="utf-8")); self.vocab = json.loads((folder / "vocab.json").read_text(encoding="utf-8")); g, v = (self.w["wav2vec2.encoder.pos_conv_embed.conv.weight_" + x] for x in "gv"); self.pos = v / np.sqrt((v ** 2).sum((0, 1), keepdims=True)) * g
    def hear(self, a):
        """Log-probability of every letter for each 20 ms."""
        w, c, p = self.w, self.c, "wav2vec2."; x = ((a - a.mean()) / np.sqrt(a.var() + 1e-7))[:, None].astype("f4")
        for i, (k, s) in enumerate(zip(c["conv_kernel"], c["conv_stride"])):
            q = f"{p}feature_extractor.conv_layers.{i}."; n = (len(x) - k) // s + 1; idx = np.arange(n)[:, None] * s + np.arange(k)[None]; x = x[idx].transpose(0, 2, 1).reshape(n, -1) @ w[q + "conv.weight"].reshape(w[q + "conv.weight"].shape[0], -1).T + w[q + "conv.bias"]; x = gelu(norm(x, w[q + "layer_norm.weight"], w[q + "layer_norm.bias"]))
        x = norm(x, w[p + "feature_projection.layer_norm.weight"], w[p + "feature_projection.layer_norm.bias"]) @ w[p + "feature_projection.projection.weight"].T + w[p + "feature_projection.projection.bias"]
        k, g = self.pos.shape[2], c["num_conv_pos_embedding_groups"]; d = x.shape[1] // g; pad = np.pad(x, ((k // 2, k // 2), (0, 0))); idx = np.arange(len(x) + 1)[:, None] + np.arange(k)[None]; out = np.empty((len(x) + 1, x.shape[1]), "f4")
        for j in range(g): out[:, j * d:(j + 1) * d] = pad[:, j * d:(j + 1) * d][idx].transpose(0, 2, 1).reshape(len(idx), -1) @ self.pos[j * d:(j + 1) * d].reshape(d, -1).T
        x = x + gelu(out + w[p + "encoder.pos_conv_embed.conv.bias"])[:len(x)]; heads = c["num_attention_heads"]; size = x.shape[1] // heads
        for i in range(c["num_hidden_layers"]):
            q = f"{p}encoder.layers.{i}."; h = norm(x, w[q + "layer_norm.weight"], w[q + "layer_norm.bias"]); K, Q, V = ((h @ w[f"{q}attention.{n}_proj.weight"].T + w[f"{q}attention.{n}_proj.bias"]).reshape(len(h), heads, size).transpose(1, 0, 2) for n in "kqv"); s = Q @ K.transpose(0, 2, 1) / math.sqrt(size); s -= s.max(-1, keepdims=True); s = np.exp(s); s /= s.sum(-1, keepdims=True)
            x = x + (s @ V).transpose(1, 0, 2).reshape(len(h), -1) @ w[q + "attention.out_proj.weight"].T + w[q + "attention.out_proj.bias"]; h = norm(x, w[q + "final_layer_norm.weight"], w[q + "final_layer_norm.bias"]); x = x + gelu(h @ w[q + "feed_forward.intermediate_dense.weight"].T + w[q + "feed_forward.intermediate_dense.bias"]) @ w[q + "feed_forward.output_dense.weight"].T + w[q + "feed_forward.output_dense.bias"]
        x = norm(x, w[p + "encoder.layer_norm.weight"], w[p + "encoder.layer_norm.bias"]) @ w["lm_head.weight"].T + w["lm_head.bias"]; x -= x.max(-1, keepdims=True); return x - np.log(np.exp(x).sum(-1, keepdims=True))

def audio(path):
    with wave.open(str(path)) as f: rate, n, ch, a = f.getframerate(), f.getnframes(), f.getnchannels(), np.frombuffer(f.readframes(f.getnframes()), {2: "<i2"}[f.getsampwidth()]).astype("f4") / 32768
    a = a.reshape(-1, ch).mean(1); g = rate // 100; soft = np.convolve(a, np.sinc((np.arange(-48, 49)) * 16000 / rate) * np.hamming(97) * 16000 / rate, "same") if rate > 16000 else a; t = np.arange(int(len(a) * 16000 / rate)) * rate / 16000; return np.interp(t, np.arange(len(a)), soft).astype("f4")

def listen(ear, a, block=12, lap=2):
    """Long recordings in pieces that overlap, so no piece begins inside a word."""
    out, step, at = [], 320, 0; total = len(a) // step
    while at < total:
        first = max(0, at - lap * 50); last = min(total, at + block * 50 + lap * 50); p = ear.hear(a[first * step:last * step + 80]); keep = p[at - first:at - first + min(block * 50, total - at)]; out.append(keep); at += block * 50; print(f"\r  heard {min(at, total) / 50:.0f} of {total / 50:.0f} s", end="", file=sys.stderr, flush=True)
    print(file=sys.stderr); return np.vstack(out)

SAME = {"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ة": "ه", "ؤ": "و", "ئ": "ي", "چ": "ج", "ڤ": "ف", "پ": "ب", "گ": "ج"}
CAIRO = {"ق": "اءك", "ج": "غك", "ث": "تس", "ذ": "دز", "ظ": "ضز", "ض": "دظ", "ه": "ا", "ص": "س", "س": "ص", "ط": "ت", "ت": "ط", "ح": "ه", "ع": "ا", "ا": "عه", "ي": "ا", "و": "ا", "ك": "ق", "غ": "ج"}      # what the model writes when it hears Cairo speech
def letters(word): return [SAME.get(c, c) for c in re.sub(r"[^\u0621-\u064A\u0686\u06A4\u067E\u06AF]", "", word) if c != "ـ"]

def lay(p, words, vocab):
    """The best path of all the letters through the sound, with silence allowed anywhere."""
    inv = {}
    for c, i in vocab.items():
        if len(c) == 1: inv.setdefault(SAME.get(c, c), []).append(i)
    blank = np.logaddexp(p[:, vocab["<pad>"]], p[:, vocab["|"]]); seq = []
    for n, w in enumerate(words): seq += [(n, c) for c in letters(w) if c in inv]
    S = 2 * len(seq) + 1; T = len(p); emit = np.empty((T, S), "f4"); emit[:, 0::2] = blank[:, None]
    for j, (_, c) in enumerate(seq): near = [i for x in CAIRO.get(c, "") for i in inv.get(x, [])]; own = np.logaddexp.reduce(p[:, inv[c]], axis=1); emit[:, 2 * j + 1] = np.logaddexp(own, np.logaddexp.reduce(p[:, near], axis=1) - .9) if near else own
    score = np.full(S, -1e9, "f4"); score[:2] = emit[0, :2]; back = np.zeros((T, S), np.int8); differ = np.zeros(S, bool); differ[3::2] = [seq[j][1] != seq[j - 1][1] for j in range(1, len(seq))]
    for t in range(1, T): a = score; b = np.r_[-1e9, score[:-1]]; c = np.where(differ, np.r_[-1e9, -1e9, score[:-2]], -1e9); best = np.maximum(np.maximum(a, b), c); back[t] = np.where(best == a, 0, np.where(best == b, 1, 2)); score = best + emit[t]
    s = S - 1 if score[-1] >= score[-2] else S - 2; path = np.empty(T, int)
    for t in range(T - 1, -1, -1): path[t] = s; s -= int(back[t, s])
    out = [None] * len(words); conf = [[] for _ in words]
    for t, s in enumerate(path):
        if s % 2: n = seq[s // 2][0]; out[n] = (out[n][0] if out[n] else t, t + 1); conf[n].append(emit[t, s])
    return out, [float(np.exp(np.mean(c))) if c else 0.0 for c in conf]

def trim(a, spans):
    """A letter model marks the middle of sounds. Open each word out to where its sound really starts and dies, without touching its neighbours."""
    e = np.sqrt(np.convolve(a ** 2, np.ones(160) / 160, "same"))[::80]; loud = np.percentile(e, 95); quiet = max(np.percentile(e, 8) * 2.2, loud * .035); out = []
    for i, (s, t) in enumerate(spans):
        s, t = s * 4, t * 4; low = spans[i - 1][1] * 4 if i else 0; high = spans[i + 1][0] * 4 if i + 1 < len(spans) else len(e) - 1; S, E = s, t
        while S > low and S > s - 24 and e[min(S - 1, len(e) - 1)] > quiet: S -= 1
        while E < high and E < t + 44 and e[min(E, len(e) - 1)] > quiet: E += 1
        out.append([S / 200, E / 200])
    for a_, b_ in zip(out, out[1:]):
        if b_[0] < a_[1]: m = (a_[1] + b_[0]) / 2; a_[1] = b_[0] = m
    return out

def main():
    q = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); q.add_argument("folder"); q.add_argument("--voice"); q.add_argument("--out"); q.add_argument("--read", action="store_true"); o = q.parse_args(); folder = Path(o.folder); import batata
    ep = batata.read(folder); voice = folder / (o.voice or (ep.get("voice") or {}).get("file") or "voice-01.wav"); words = [w for l in ep["lines"] for w in l["text"].split()]; a = audio(voice); ear = Ear(model_folder()); p = listen(ear, a)
    if o.read:
        back = {i: c for c, i in ear.vocab.items()}; best = p.argmax(1); print("".join(" " if back[i] == "|" else back[i] for i, j in zip(best, np.r_[-1, best[:-1]]) if i != j and len(back[i]) == 1))
    spans, sure = lay(p, words, ear.vocab); lost = [w for w, s in zip(words, spans) if s is None]
    if lost: sys.exit(f"these words have no letters the model knows: {' '.join(lost)}")
    rows = [{"word": w, "start": round(s, 3), "end": round(e, 3), "sure": round(c, 3)} for w, (s, e), c in zip(words, trim(a, spans), sure)]; out = Path(o.out) if o.out else folder / f"align-{voice.stem}.json"; out.write_text(json.dumps({"voice": voice.name, "words": rows}, ensure_ascii=False, indent=0), encoding="utf-8"); weak = [f"{r['word']} ({r['sure']}, {r['start']:.1f} s)" for r in rows if r["sure"] < .15]; gaps = [f"{x['end']:.1f} s: {y['start'] - x['end']:.2f}" for x, y in zip(rows, rows[1:]) if y["start"] - x["end"] > .8]
    print(f"{len(rows)} words in {len(a) / 16000:.1f} s, median sureness {np.median(sure):.2f}. Wrote {out.name}"); print("listen to: " + ", ".join(weak) if weak else "no doubtful words"); print("pauses over .8 s: " + ", ".join(gaps))

if __name__ == "__main__":
    for s in (sys.stdout, sys.stderr): s.reconfigure(encoding="utf-8")
    main()
