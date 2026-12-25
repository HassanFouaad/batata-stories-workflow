#!/usr/bin/env python3
"""Paint one picture locally with FLUX.2 Klein 4B. No downloads or online fallback.

  python tools/easel.py one FOLDER NAME [--ref PICTURE]... [--size 1008x1792] [--seed 11]
  python tools/easel.py time FOLDER [--seed 11]

one reads art/plates/NAME.txt (UTF-8) and saves NAME.png and NAME.json beside it.
References are relative to FOLDER, in the order the words mention them. Use a new
name for a revision. time paints a 512 x 512 lamp in proofs/easel-time-01.png,
then -02 and so on. Neither command changes a record or a picture plan.

Run from the workspace or set BATATA_HOME to it. Needs the installed sdcpp and
klein files listed in library/programs.json, plus NumPy and OpenCV to check pixels.
"""
import argparse, datetime, hashlib, json, re, subprocess, sys, tempfile, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fetch

NET, READER, DECODER = "flux-2-klein-4b-Q5_K_M.gguf", "Qwen3-4B-Q4_K_M.gguf", "flux2-vae.safetensors"
MODEL = "FLUX.2 Klein 4B"
LAMP = "A clay oil lamp on a stone step at night, painted for an animated film"
PICTURES = (".png", ".jpg", ".jpeg", ".webp")


def ready():
    """Look for every part locally. A model file alone doesn't make a working painter."""
    app = fetch.where("sdcpp")
    parts = {name: fetch.where("klein", name) for name in (NET, READER, DECODER)}
    missing = [] if app else ["Tools/sdcpp/sd-cli"]
    missing.extend(f"Tools/klein/{name}" for name, path in parts.items() if not path)
    if missing:
        raise ValueError(f"Missing local painter files: {', '.join(missing)}. Check BATATA_HOME points to the workspace.")
    return app, parts


def inside(folder, name):
    path = Path(name)
    if path.anchor or ":" in str(name) or ".." in path.parts or not (folder / path).resolve().is_relative_to(folder):
        raise ValueError(f"{name}: use a path inside the film folder")
    return folder / path


def taken(out):
    # Older local paintings kept their note under NAME.png.json.
    return any(out.with_suffix(ext).exists() for ext in (*PICTURES, ".json", ".png.json"))


def save(out, data, note):
    """A second painter may have finished while this one worked. Only remove files we created."""
    if taken(out): raise ValueError(f"{out.stem} exists already. Choose a new name")
    text = json.dumps(note, ensure_ascii=False, indent=1) + "\n"
    made = []
    try:
        for path, content in ((out.with_suffix(".json"), text.encode("utf-8")), (out, data)):
            with path.open("xb") as stream:
                made.append(path)
                stream.write(content)
    except BaseException:
        for path in made: path.unlink(missing_ok=True)
        raise


def picture(folder, words, refs, out, size, seed):
    app, parts = ready()
    try: import cv2, numpy as np
    except ImportError as err: raise ValueError("Checking paintings needs NumPy and OpenCV. Use the camera stand's Python.") from err

    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as work:
        part = Path(work) / "painting.png"
        cmd = [app, "--diffusion-model", parts[NET], "--vae", parts[DECODER], "--llm", parts[READER],
               "-p", words, "--cfg-scale", "1.0", "--steps", "4", "--sampling-method", "euler",
               "-W", str(size[0]), "-H", str(size[1]), "-s", str(seed), "--diffusion-fa", "--offload-to-cpu",
               "--vae-tiling", "-o", str(part)]
        for ref in refs: cmd.extend(["-r", str(ref)])
        begun = time.monotonic()
        done = subprocess.run(cmd, cwd=work, capture_output=True, text=True, encoding="utf-8", errors="replace")
        seconds = round(time.monotonic() - begun, 2)
        if done.returncode or not part.is_file():
            raise ValueError(f"The painter left no usable picture (code {done.returncode}): {(done.stderr or done.stdout or '')[-700:]}")
        data = part.read_bytes()

    img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR) if data.startswith(b"\x89PNG\r\n\x1a\n") else None
    if img is None: raise ValueError("The painter didn't return a readable PNG")
    if img.shape[1::-1] != size: raise ValueError(f"Expected {size[0]} x {size[1]}, got {img.shape[1]} x {img.shape[0]}")
    if not (img != img[0, 0]).any(): raise ValueError("The painter returned a blank picture")

    note = {"file": out.relative_to(folder).as_posix(), "from": f"{MODEL} on this computer via stable-diffusion.cpp",
            "saved_as": out.name, "arrived": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
            "size": list(size), "sha256": hashlib.sha256(data).hexdigest(), "licence": "ai-generated",
            "model": MODEL, "seed": seed, "steps": 4, "refs": [p.relative_to(folder).as_posix() for p in refs],
            "seconds": seconds, "words": words}
    save(out, data, note)
    print(f"{size[0]} x {size[1]} in {seconds} s: {out}")


def one(folder, args):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,60}", args.name):
        raise ValueError("A name uses small letters, digits and hyphens, starting with a letter or digit")
    if not re.fullmatch(r"[0-9]{3,4}x[0-9]{3,4}", args.size): raise ValueError("Use --size WIDTHxHEIGHT, for example 1008x1792")
    size = tuple(int(n) for n in args.size.split("x"))
    if any(n < 256 or n > 1920 or n % 16 for n in size): raise ValueError("Both sides must be 256 to 1920, in steps of 16")
    out = inside(folder, f"art/plates/{args.name}.png")
    if taken(out): raise ValueError(f"{args.name} exists already. Choose a new name")
    prompt = inside(folder, f"art/plates/{args.name}.txt")
    words = prompt.read_text(encoding="utf-8-sig").strip() if prompt.is_file() else ""
    if not words: raise ValueError(f"Write the words in {prompt} first")
    refs = [inside(folder, name) for name in args.ref]
    for path in refs:
        if not path.is_file() or path.suffix.lower() not in PICTURES:
            raise ValueError(f"Missing or unsupported reference: {path}")
    picture(folder, words, refs, out, size, args.seed)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True)
    paint = sub.add_parser("one", help="paint art/plates/NAME.txt")
    for cmd in (paint, sub.add_parser("time", help="time a 512 x 512 test painting")):
        cmd.add_argument("folder", type=Path)
        cmd.add_argument("--seed", type=int, default=11)
    paint.add_argument("name")
    paint.add_argument("--ref", action="append", default=[], help="a picture inside the folder; repeat for more")
    paint.add_argument("--size", default="1008x1792", help="WIDTHxHEIGHT, 256 to 1920 in steps of 16 (default: 1008x1792)")
    args = p.parse_args(argv)
    try:
        folder = args.folder.resolve()
        if args.seed < 0: raise ValueError("Use a non-negative seed so it can be recorded")
        if args.command == "one": one(folder, args)
        else:
            proofs = inside(folder, "proofs")
            n = 1
            while taken(proofs / f"easel-time-{n:02}.png"): n += 1
            picture(folder, LAMP, [], proofs / f"easel-time-{n:02}.png", (512, 512), args.seed)
    except (ValueError, OSError) as err:
        print(f"easel: {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr): stream.reconfigure(encoding="utf-8")
    sys.exit(main())
