#!/usr/bin/env python3
"""The job tray. An agent anywhere asks, and this computer does the work itself: no cloud machine and no virtual machine.

  add voice  STORY/reel [--takes 3] [--direction FILE.json]     Charon, from the Gemini pool on this computer
  add image  STORY/reel NAME --prompt TEXT [--model Klein9B] [--size 768x1344] [--seed N] [--ref FILE]
  add draw   STORY/reel cast | rough | SHOT...                  the drawing desk, on this computer's graphics card
  add align  STORY/reel                                         word times from the local speech model
  add tool   STORY/reel TOOL -- ARGS...                         one of the workflow's own tools, started in the record's folder
  add script STORY/reel NAME -- ARGS...                         the story's own draw/NAME.py, started in the story's folder
  add tests  [GROUP...] [--full]                                the workflow's tests: the quick set in seconds, more by name, or all
  add git    status | unstage | stage PATH... | commit --message TEXT --diff SHA256
  add push                                                      send the workflow's commits to GitHub, if the owner allowed it when the tray was opened
  list                                                          what's waiting, done and failed
  run [--once] [--hours 10]                                     do the jobs. The owner starts this: Start-Jobs.cmd

A job is one small JSON file in stories/_jobs/todo, for example
  {"job": "tool", "record": "my-story/reel", "tool": "stand", "args": ["still", ".", "w12+4"]}
  {"job": "script", "record": "my-story/reel", "name": "textures", "args": []}
  {"job": "git", "do": "stage", "paths": ["tools/stand.py"]}        then read the diff it wrote, and only then
  {"job": "git", "do": "commit", "message": "...", "diff": "<the sha256 that stage gave>"}

Jobs run one after another, oldest name first. A file whose name starts with q- is in a second, quick line that runs beside
the first, so a look, a small change or a commit never waits behind an hour of drawing. Keep heavy work out of it.

Nothing in a job is ever read by a shell. The kind picks one of the fixed actions below and every name is checked first.
A tool or a script is a program that already lives in the workflow's tools folder or in a story's draw folder, and its
arguments can't point outside the folder it starts in. Results go to stories/_jobs/done or failed, and what a tool
printed goes to stories/_jobs/logs, all without secrets. Python 3.9 or later, standard library only.
"""
import argparse, ctypes, datetime, hashlib, json, os, re, subprocess, sys, threading, time, wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
KINDS = "voice image draw align tool script tests git push".split()
NEEDS_RECORD = "voice image draw align tool script".split()
RECORD = re.compile(r"[a-z0-9_][a-z0-9_-]*/(reel|film(/c\d{1,2})?)")
NAME = re.compile(r"[a-z0-9][a-z0-9-]{0,60}")
WORD = re.compile(r"[a-z][a-z0-9_]{0,40}")
MODELS = {"Klein": "cheap, for trying out", "Klein9B": "the final picture", "Schnell": "fast, no references"}
LIMITS = {"takes": 3, "prompt": 2000, "direction": 1500, "shots": 60, "args": 60, "arg": 400, "paths": 300, "message": 3000, "minutes": 240}
PRIVATE = {"jobs", "gemini_voice"}                                 # these two handle keys, so no job may start them
GIT = "status unstage stage commit".split()


# ------------------------------------------------------------------ places

def workspace():
    """The folder that holds stories, private and runtime. The repository usually sits beside or inside it as a link."""
    for start in (Path(os.environ.get("BATATA_HOME", "")), Path.cwd(), *Path.cwd().parents, *REPO.parents):
        if str(start) not in ("", ".") and (start / "stories").exists() and (start / "private").exists(): return start.resolve()
    sys.exit("The reels workspace wasn't found. Run this from it, or set BATATA_HOME to it")

def stories():
    own = os.environ.get("BATATA_STORIES")
    if own: return Path(own)
    for start in (Path.cwd(), *Path.cwd().parents, REPO.parent, *REPO.parents):
        if (start / "stories" / "ledger.json").exists(): return start / "stories"
    sys.exit("The stories folder wasn't found. Set BATATA_STORIES to it")

def tray(name): path = stories() / "_jobs" / name; path.mkdir(parents=True, exist_ok=True); return path
def load(path): return json.loads(Path(path).read_text(encoding="utf-8-sig"))
def save(path, data): Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
def now(): return datetime.datetime.now().astimezone().isoformat(timespec="seconds")
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# ------------------------------------------------------------------ what a job may say

class Refused(Exception): pass

def need(good, why):
    if not good: raise Refused(why)

def folder_of(job):
    name = str(job.get("record", "")); need(RECORD.fullmatch(name), f"record has to look like story/reel, not «{name}»")
    path = (stories() / name).resolve(); need(stories().resolve() in path.parents, "record points outside the stories folder")
    need(any((path / f).is_file() for f in ("episode.json", "film.json", "chapter.json")), f"there's no record in {name}"); return path

def story_of(job):
    """The story's own folder, one step under stories. Call it after folder_of has checked the record."""
    return stories().resolve() / str(job["record"]).split("/")[0]

def arguments(values):
    """What a tool is told. No shell ever reads these, and none of them may point outside the folder the tool starts in."""
    need(isinstance(values, list) and len(values) <= LIMITS["args"], f"args: a list of at most {LIMITS['args']} short texts")
    out = [str(v) for v in values]
    for a in out:
        need(len(a) <= LIMITS["arg"] and not re.search(r"[\x00-\x1f]", a), "args: short texts, each on one line")
        for piece in a.split("="):
            outside = re.match(r"[A-Za-z]:|[\\/]", piece) or ".." in re.split(r"[\\/]", piece)
            need(not outside, f"args: «{a[:40]}» points outside the folder the tool works in")
    return out

def checked(job):
    """The job with nothing in it that hasn't been looked at. Anything else in the file is ignored."""
    kind = job.get("job"); need(kind in KINDS, f"job has to be one of: {', '.join(KINDS)}"); out = {"job": kind}
    if kind in NEEDS_RECORD: folder_of(job); out["record"] = job["record"]
    if kind == "voice":
        out["takes"] = int(job.get("takes", 3)); need(1 <= out["takes"] <= LIMITS["takes"], f"takes: 1 to {LIMITS['takes']}")
        ways = job.get("direction") or []; ways = [ways] if isinstance(ways, str) else ways
        need(all(isinstance(w, str) and len(w) <= LIMITS["direction"] for w in ways), "direction: a text, or one text for each take"); out["direction"] = ways
    if kind == "image":
        out["name"] = str(job.get("name", "")); need(NAME.fullmatch(out["name"]), "name: small letters, digits and hyphens")
        out["prompt"] = str(job.get("prompt", "")); need(10 <= len(out["prompt"]) <= LIMITS["prompt"], "prompt: 10 to 2000 characters")
        out["model"] = job.get("model", "Klein"); need(out["model"] in MODELS, f"model: {', '.join(MODELS)}")
        size = [int(v) for v in job.get("size", [768, 1344])]; need(len(size) == 2 and all(256 <= v <= 1920 and v % 16 == 0 for v in size), "size: 256 to 1920, in steps of 16"); out["size"] = size
        if job.get("seed") is not None: out["seed"] = int(job["seed"])
        out["account"] = str(job.get("account", "secondary")); need(NAME.fullmatch(out["account"]), "account: the name of a saved Cloudflare account")
        out["ref"] = [str(r) for r in job.get("ref", [])][:4]
        for r in out["ref"]: path = (folder_of(job) / r).resolve(); need(folder_of(job).parent in path.parents and path.is_file(), f"reference {r} isn't in this story")
    if kind == "draw":
        out["shots"] = [str(s) for s in job.get("shots", [])]; need(out["shots"] and len(out["shots"]) <= LIMITS["shots"] and all(re.fullmatch(r"[a-z0-9_]+(-place)?", s) for s in out["shots"]), "shots: cast, rough or the names of shots")
    if kind == "tool":
        out["tool"] = str(job.get("tool", "")); need(WORD.fullmatch(out["tool"]), "tool: the name of a program in the workflow's tools folder, without .py")
        need(out["tool"] not in PRIVATE and (HERE / f"{out['tool']}.py").is_file(), f"there's no tool called «{out['tool']}» that a job may start")
    if kind == "script":
        out["name"] = str(job.get("name", "")); need(WORD.fullmatch(out["name"]), "name: the name of a program in the story's draw folder, without .py")
        need((story_of(job) / "draw" / f"{out['name']}.py").is_file(), f"this story has no draw/{out['name']}.py")
    if kind in ("tool", "script"):
        out["args"] = arguments(job.get("args", []))
        out["minutes"] = int(job.get("minutes", 30)); need(1 <= out["minutes"] <= LIMITS["minutes"], f"minutes: 1 to {LIMITS['minutes']}")
    if kind == "tests":
        out["full"] = job.get("full") is True; only = job.get("only", []); out["only"] = [str(g) for g in only] if isinstance(only, list) else [""]
        need(len(out["only"]) <= 8 and all(WORD.fullmatch(g) for g in out["only"]), "only: the names of groups of tests, as tools/tests.py lists them")
    if kind == "git":
        out["do"] = str(job.get("do", "")); need(out["do"] in GIT, f"do: one of {', '.join(GIT)}")
        if out["do"] == "stage":
            paths = [str(p).replace("\\", "/") for p in job.get("paths", [])]
            inside = all(re.fullmatch(r"[\w.@+-]+(/[\w.@+ -]+)*", p) and ".." not in p.split("/") for p in paths)
            need(paths and len(paths) <= LIMITS["paths"] and inside, "paths: files inside the repository, written from its top folder"); out["paths"] = paths
        if out["do"] == "commit":
            out["message"] = str(job.get("message", "")).strip(); need(10 <= len(out["message"]) <= LIMITS["message"] and "\x00" not in out["message"], "message: say what changed, in 10 to 3000 characters")
            out["diff"] = str(job.get("diff", "")); need(re.fullmatch(r"[0-9a-f]{64}", out["diff"]), "diff: the sha256 that «stage» gave for the diff you read")
    return out


# ------------------------------------------------------------------ keys. They stay in memory and never reach a log

def unlock(text):
    """PowerShell's ConvertFrom-SecureString, undone. Works only for the Windows user who saved it."""
    if os.name != "nt": raise Refused("the keys on this computer can only be opened on Windows, by the person who saved them")
    from ctypes import wintypes
    class Blob(ctypes.Structure): _fields_ = [("size", wintypes.DWORD), ("data", ctypes.POINTER(ctypes.c_char))]
    raw = bytes.fromhex(text.strip()); box = Blob(len(raw), ctypes.cast(ctypes.create_string_buffer(raw, len(raw)), ctypes.POINTER(ctypes.c_char))); out = Blob()
    if not ctypes.windll.crypt32.CryptUnprotectData(ctypes.byref(box), None, None, None, None, 0, ctypes.byref(out)): raise Refused("a saved key can't be opened by this Windows user")
    try: return ctypes.string_at(out.data, out.size).decode("utf-16-le")
    finally: ctypes.windll.kernel32.LocalFree(out.data)

def clean(text):
    """Last guard: nothing that looks like a key is written down."""
    return re.sub(r"(AQ\.|AIza|sk-|ghp_|github_pat_|Bearer\s+)[A-Za-z0-9._-]{8,}", "<hidden>", text or "")

def python():
    own = workspace() / "OpenMontage" / ".venv" / "Scripts" / "python.exe"; return str(own) if own.exists() else sys.executable

def desk():
    """The drawing desk's own Python: the one with NumPy, OpenCV and Numba."""
    own = workspace() / "runtime" / "studio" / "Scripts" / "python.exe"; return str(own) if own.exists() else python()

def run(cmd, env=None, minutes=30):
    done = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=minutes * 60, env={**os.environ, "PYTHONUTF8": "1", **(env or {})})
    return done.returncode, clean((done.stdout or "") + (done.stderr or "")).strip()

def started(cmd, folder, minutes, say):
    """Start a program in a folder, with everything it prints going to a log that can be read while it runs.
    Whatever it answers, the job is done: its exit code is part of the result. Only running out of time fails."""
    log = tray("logs") / f"{say.name}.log"; begun = time.time()
    env = {**os.environ, "PYTHONUTF8": "1", "BATATA_WORKFLOW": str(REPO), "BATATA_HOME": str(workspace()), "BATATA_STORIES": str(stories())}
    with log.open("wb") as out:
        try: code = subprocess.run([str(c) for c in cmd], cwd=str(folder), stdout=out, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, timeout=minutes * 60, env=env).returncode
        except subprocess.TimeoutExpired: code = None
    text = clean(log.read_text(encoding="utf-8", errors="replace")); log.write_text(text, encoding="utf-8", newline="\n")
    need(code is not None, f"stopped after {minutes} minutes. Its log ends: {text[-300:]}")
    return {"code": code, "seconds": round(time.time() - begun), "log": f"logs/{log.name}", "tail": text[-1500:].strip()}


# ------------------------------------------------------------------ the things it can do

BASE = ("Native Cairo Egyptian colloquial Arabic. An Egyptian man in his forties, a born storyteller, talking low and close to one friend at a street cafe at night. "
        "Egyptian pronunciation throughout, natural conversational rhythm, real breaths, real pauses at the dots and between paragraphs. Never a newsreader, never an advert. Speak only the supplied words.")

def voice(job, say):
    folder = folder_of(job); ep = load(next(folder / f for f in ("episode.json", "chapter.json") if (folder / f).is_file())); lines = [l["text"] for l in ep["lines"]]; need(lines, "the script has no lines yet")
    taken = [int(m[1]) for m in (re.fullmatch(r"voice-(\d+)\.wav", p.name) for p in folder.iterdir()) if m]; first = max(taken or [0]) + 1
    script = folder / f"narration-{first:02d}.txt"; script.write_text("\n\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    pool = sorted((workspace() / "private" / "secrets" / "gemini-pool").glob("*.dpapi"), key=lambda p: p.stat().st_mtime); need(pool, "the Gemini pool is empty")
    made, note = [], ""
    for n in range(job["takes"]):
        ways = job["direction"]; way = ways[n % len(ways)] if ways else str((ep.get("voice") or {}).get("read") or ""); style = BASE + (" Direction for this story: " + way if way and way[0] != "?" else "")
        out, style_file = folder / f"voice-{first + n:02d}.wav", folder / f"voice-{first + n:02d}.style.txt"; style_file.write_text(style, encoding="utf-8", newline="\n"); say(f"recording take {n + 1} of {job['takes']}")
        for entry in pool:
            code, text = run([python(), "-B", HERE / "gemini_voice.py", script, out, "--style", style_file], {"GOOGLE_API_KEY": unlock(entry.read_text(encoding="utf-8-sig")), "GOOGLE_GENAI_USE_VERTEXAI": "false"}, 6); note = text[-300:]
            if code != 10: break                                   # 10 is a key that no longer works, so try the next one. A used-up allowance stops here
        if code: break
        with wave.open(str(out)) as w: seconds = w.getnframes() / w.getframerate()
        made.append({"file": out.name, "sha256": sha(out), "seconds": round(seconds, 2), "words_a_second": round(sum(len(l.split()) for l in lines) / seconds, 2), "style": style_file.name})
    need(made, f"no take was recorded. {note}")
    return {"takes": made, "script": script.name, "voice": "Charon", "model": "gemini-3.8-flash-tts", "note": "" if len(made) == job["takes"] else note}

def image(job, say):
    folder = folder_of(job); out = folder / "art" / "plates" / f"{job['name']}.png"; need(not out.exists(), "that picture exists already. Choose a new name"); out.parent.mkdir(parents=True, exist_ok=True)
    shell = workspace() / "CloudflareImage.ps1"; need(shell.is_file(), "CloudflareImage.ps1 is missing from the workspace")
    prompt = folder / "art" / "plates" / f"{job['name']}.txt"; prompt.write_text(job["prompt"], encoding="utf-8"); say(f"drawing {job['name']} with {job['model']}")
    script = "$p=[IO.File]::ReadAllText($env:BATATA_PROMPT); & $env:BATATA_SHELL -Prompt $p -Output $env:BATATA_OUT -Model $env:BATATA_MODEL -Width $env:BATATA_W -Height $env:BATATA_H -AccountAlias $env:BATATA_ALIAS" + (" -Seed $env:BATATA_SEED" if "seed" in job else "") + (" -Reference ($env:BATATA_REF -split '\\|')" if job["ref"] else "")
    code, text = run(["powershell", "-NoProfile", "-ExecutionPolicy", "RemoteSigned", "-Command", script], {"BATATA_PROMPT": str(prompt), "BATATA_SHELL": str(shell), "BATATA_OUT": str(out), "BATATA_MODEL": job["model"], "BATATA_W": str(job["size"][0]), "BATATA_H": str(job["size"][1]), "BATATA_ALIAS": job["account"], "BATATA_SEED": str(job.get("seed", "")), "BATATA_REF": "|".join(str((folder / r).resolve()) for r in job["ref"])}, 6)
    need(out.exists(), text[-300:] or "no picture came back")     # the ledger refuses when the day's allowance is gone. Wait for tomorrow, never hop accounts
    return {"file": out.relative_to(folder).as_posix(), "sha256": sha(out), "account": job["account"], "licence": "ai-generated", "evidence": f"Cloudflare Workers AI, FLUX {job['model']}, {now()[:10]}"}

def draw(job, say):
    folder = folder_of(job); done = {}
    for shot in job["shots"]:
        say(f"drawing {shot}"); code, text = run([desk(), "-X", "utf8", "-B", HERE / "studio.py", *([shot, folder] if shot in ("cast", "rough") else ["take", folder, shot])], minutes=120); done[shot] = text[-600:]
        need("Traceback" not in text and "Blender stopped" not in text, f"{shot}: {text[-400:]}")
    return {"shots": done}

def align(job, say):
    folder = folder_of(job); say("timing the words"); code, text = run([python(), "-B", HERE / "align.py", folder], minutes=40); need(not code, text[-400:]); return {"note": text[-400:]}

def tool(job, say):
    """One of the workflow's own programs, started in the record's folder. In its arguments, «.» is that folder."""
    folder = folder_of(job); say(f"{job['tool']} {' '.join(job['args'])}"[:150])
    return started([desk(), "-X", "utf8", "-B", HERE / f"{job['tool']}.py", *job["args"]], folder, job["minutes"], say)

def script(job, say):
    """A story's own drawing program, such as the one that draws its textures or writes its takes. It starts in the story's folder."""
    folder_of(job); story = story_of(job); say(f"draw/{job['name']}.py {' '.join(job['args'])}"[:150])
    return started([desk(), "-X", "utf8", "-B", story / "draw" / f"{job['name']}.py", *job["args"]], story, job["minutes"], say)

def tests(job, say):
    """The workflow's tests, through tools/tests.py: the quick set in a few seconds, more groups by name, or all of them.
    Which test is in which group is written there, so it can change without this window being opened again."""
    say("running the workflow's tests: " + ("all of them" if job["full"] else " + ".join(["quick", *job["only"]])))
    return started([desk(), "-X", "utf8", "-B", HERE / "tests.py", *(["--full"] if job["full"] else job["only"])], HERE, 60 if job["full"] else 15, say)

def git(job, say):
    """The workflow repository: look, stage, and commit exactly what was read. Stories and media never go in, and nothing is forced."""
    own = workspace() / "Tools" / "git" / "cmd" / "git.exe"; at = [str(own) if own.exists() else "git", "-C", str(REPO)]
    def ask(*args):
        code, text = run(at + list(args), minutes=5); need(not code, text[-600:] or f"git {args[0]} didn't work"); return text
    if job["do"] == "status": return {"status": ask("status", "--short", "--branch"), "last": ask("log", "--oneline", "-8"), "staged": ask("diff", "--cached", "--stat")}
    if job["do"] == "unstage": ask("reset", "-q"); return {"status": ask("status", "--short", "--branch")}
    if job["do"] == "stage":
        ask("add", "--", *job["paths"]); diff = ask("diff", "--cached"); need(diff, "nothing in those files differs from the last commit")
        out = tray("logs") / f"{say.name}.diff"; out.write_text(diff + "\n", encoding="utf-8", newline="\n")
        return {"staged": ask("diff", "--cached", "--stat"), "diff": f"logs/{out.name}", "sha256": hashlib.sha256(diff.encode("utf-8")).hexdigest()}
    diff = ask("diff", "--cached"); need(diff, "nothing is staged")
    need(hashlib.sha256(diff.encode("utf-8")).hexdigest() == job["diff"], "what is staged isn't what was read. Stage it and read it again")
    note = tray("logs") / f"{say.name}.txt"; note.write_text(job["message"] + "\n", encoding="utf-8", newline="\n")
    say("committing"); ask("commit", "-F", str(note)); return {"commit": ask("log", "--oneline", "-1")}

def push(job, say):
    need(ALLOWED["push"], "the owner didn't allow pushes when the tray was opened"); git = workspace() / "Tools" / "git" / "cmd" / "git.exe"; git = str(git) if git.exists() else "git"; at = [git, "-C", REPO]
    code, waiting = run(at + ["log", "--oneline", "origin/main..main"]); need(not code, waiting[-300:])
    if not waiting: return {"note": "main is already on GitHub"}
    say("sending to GitHub:\n    " + waiting.replace("\n", "\n    ")); code, text = run(at + ["push", "origin", "main"], minutes=5); need(not code, text[-400:]); code, head = run(at + ["rev-parse", "main"]); return {"pushed": head, "commits": waiting.splitlines()}

ALLOWED = {"push": False}                                          # set once, by the owner, when the window opens
DO = {"voice": voice, "image": image, "draw": draw, "align": align, "tool": tool, "script": script, "tests": tests, "git": git, "push": push}


# ------------------------------------------------------------------ commands

def one(path):
    name = path.stem
    def say(text): print(f"  {datetime.datetime.now():%H:%M:%S}  {name}: {text}", flush=True)
    say.name = name
    try: job = checked(load(path)); say("started"); result, where = DO[job["job"]](job, say), "done"
    except Refused as err: job, result, where = {}, {"problem": clean(str(err))}, "failed"
    except Exception as err: job, result, where = {}, {"problem": clean(f"{type(err).__name__}: {err}")}, "failed"      # one bad job never closes the tray
    save(tray(where) / path.name, {**job, **result, "finished": now()}); path.unlink(); say(where + ("" if where == "done" else ": " + result["problem"]))

def work(hours, once, ask):
    if ask: ALLOWED["push"] = input("May the agent send finished workflow commits to GitHub (branch main) while this window is open? y or n: ").strip().lower() in ("y", "yes", "ايوه", "أيوه", "اه", "آه")
    stop, lock = time.time() + hours * 3600, stories() / "_jobs" / "running.json"; todo = tray("todo")
    print("\nThe job tray is open. Leave this window alone and it will do what the agent asks, on this computer itself."
          "\nIt records the voice, makes pictures, draws and times words. It also starts the workflow's own tools and each story's own"
          "\ndrawing scripts, and commits to the workflow repository" + (" and sends those commits to GitHub" if ALLOWED["push"] else "") + "."
          f"\nIt starts nothing that isn't in the workflow's tools folder or in a story's draw folder. Your keys stay here.\nWatching {todo}\n", flush=True)
    def line(quick):
        """One line of jobs, oldest name first. A file whose name starts with q- is in the quick line and never waits behind a long job."""
        while time.time() < stop:
            if quick: save(lock, {"seen": now(), "kinds": KINDS, "quick": "a job file whose name starts with q- runs beside a long job instead of behind it"})
            jobs = sorted(p for p in todo.glob("*.json") if p.name.startswith("q-") == quick)
            for path in jobs: one(path)
            if once: return
            if not jobs: time.sleep(2)
    beside = threading.Thread(target=line, args=(True,), daemon=True); beside.start(); line(False)
    if once: beside.join()
    lock.unlink(missing_ok=True)

def add(a):
    job = {"job": a.kind}; rest = a.rest
    if a.kind in NEEDS_RECORD: job["record"] = rest[0].strip("/").replace("\\", "/").removeprefix("stories/") if rest else ""
    if a.kind == "voice": job.update(takes=a.takes, direction=load(a.direction) if a.direction else [])
    if a.kind == "image": job.update(name=rest[1] if len(rest) > 1 else "", prompt=a.prompt or "", model=a.model, size=[int(v) for v in a.size.split("x")], ref=a.ref, **({"seed": a.seed} if a.seed is not None else {}))
    if a.kind == "draw": job["shots"] = rest[1:]
    if a.kind == "tool": job.update(tool=rest[1] if len(rest) > 1 else "", args=rest[2:], minutes=a.minutes)
    if a.kind == "script": job.update(name=rest[1] if len(rest) > 1 else "", args=rest[2:], minutes=a.minutes)
    if a.kind == "tests": job.update(full=a.full, only=rest)
    if a.kind == "git": job.update(do=rest[0] if rest else "", paths=rest[1:], message=a.message or "", diff=a.diff or "")
    try: checked(job)
    except Refused as err: sys.exit(f"Not added: {err}")
    label = job.get("name") or job.get("tool") or job.get("do") or ""
    path = tray("todo") / f"{datetime.datetime.now():%m%d-%H%M%S}-{a.kind}{'-' + label if label else ''}.json"; save(path, job); print(f"waiting: {path}\nThe owner starts Start-Jobs.cmd on the Windows computer, and the result lands in {tray('done')}"); return 0

def show():
    lock = stories() / "_jobs" / "running.json"; print("tray:", "open, last seen " + load(lock)["seen"] if lock.exists() else "closed. The owner opens it with Start-Jobs.cmd")
    for where in ("todo", "done", "failed"):
        for path in sorted(tray(where).glob("*.json")):
            job = load(path); takes = job.get("takes"); print(f"{where:7}{path.stem}  {job.get('problem') or job.get('note') or (', '.join(t['file'] for t in takes) if isinstance(takes, list) else '') or job.get('file') or job.get('commit') or job.get('record', '')}")
    return 0

def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"): stream.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sub = p.add_subparsers(dest="command", required=True)
    q = sub.add_parser("add"); q.add_argument("kind", choices=KINDS); q.add_argument("rest", nargs="*"); q.add_argument("--takes", type=int, default=3); q.add_argument("--direction", help="a JSON list with one direction for each take"); q.add_argument("--prompt"); q.add_argument("--model", default="Klein", choices=MODELS); q.add_argument("--size", default="768x1344"); q.add_argument("--seed", type=int); q.add_argument("--ref", action="append", default=[])
    q.add_argument("--minutes", type=int, default=30, help="how long a tool or a script may take"); q.add_argument("--message", help="what a commit changed"); q.add_argument("--diff", help="the sha256 that «git stage» gave"); q.add_argument("--full", action="store_true", help="every test, also the ones that start Blender")
    sub.add_parser("list"); r = sub.add_parser("run"); r.add_argument("--once", action="store_true"); r.add_argument("--ask", action="store_true", help="ask the owner about pushing before starting"); r.add_argument("--hours", type=float, default=10); a = p.parse_args()
    if a.command == "add": return add(a)
    if a.command == "list": return show()
    try: work(a.hours, a.once, a.ask)
    except KeyboardInterrupt: print("\nClosed")
    return 0

if __name__ == "__main__": sys.exit(main())
