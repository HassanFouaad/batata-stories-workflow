# Batata Stories · حكاوي بطاطا

[Tools, skills and operating controls](TOOLS-AND-SKILLS.md) maps the workstation, research, analytics and provider routes for reviewers. [WORKFLOW.md](WORKFLOW.md) governs production.

How we turn a true story into a film told in Egyptian Arabic. Our own drawings, one narrator, no music, no extra spending. A story starts as a **reel** of about a minute. When people ask for more, it can become a **long film** of about ten.

**Start with [WORKFLOW.md](WORKFLOW.md).** An AI agent reads [AGENTS.md](AGENTS.md) first: the map of the tools, and how to work without a shell on the owner's computer. Each film lives in a private folder outside this repository. A small Python tool reads its record, tells you what's missing and names the guide to open.

```powershell
python tools/batata.py new  ..\stories\empty-flat\reel empty-flat
python tools/batata.py new  ..\stories\empty-flat\film empty-flat-long --long
python tools/batata.py next ..\stories\empty-flat\reel
```

The checker needs Python 3.9 or later and nothing else. FFmpeg adds the checks on finished video, joins the chapters of a long film and makes Facebook's version. If Arabic prints as boxes in PowerShell, set `$env:PYTHONUTF8 = 1` first.

The drawing desk also needs Blender 4.2 or later with the free MPFB add-on, and two Python packages. Everything it makes is flat 2D. Blender only holds the pose. For a painted look the desk draws key frames, a painter paints them and the desk pins each painting to the moving bodies, as [painting](direction/painting.md) describes. That look also needs the Numba package. The camera stand, `tools/stand.py`, then adds sky, air, fire, captions and sound and makes the film.

```powershell
python -m pip install numpy opencv-python-headless
python tools/studio.py doctor
python tools/studio.py pose ..\stories\empty-flat\reel s3
```

| Folder | What's in it |
|---|---|
| `stages` | What to do at each step, for both formats |
| `long` | What's different about a long film |
| `direction` | How it looks, moves and feels. [identity.md](direction/identity.md) belongs to every film |
| `skills` | Scouting, source checks, Egyptian dialogue, painting, drawing critique, cold reading and [sound effects](skills/sound-effects.md) |
| `library` | Poses, clothes, props and looks to start from |
| `cases` | Mistakes we've already made, and [one invented story](cases/worked-example.md) taken from bad draft to long film |
| `templates`, `tools` | Blank records, the checker, the drawing desk, the camera stand, the job tray and their tests. `python tools/tests.py` runs the quick ones in seconds |

## Give this to a collaborator

> Read WORKFLOW.md. Run `next` on the film I name, or start a new one. Open only what it names. Keep going until you reach HOLD or one of the four stops in WORKFLOW.md. Don't spend money, publish, or change anything I've locked.

## What the tool can't tell you

It can prove that a source was recorded, that a caption fits, that a hand stays on a handle and that a review belongs to this exact video. It can't tell whether a source is honest, a drawing is good, a joke is funny or anybody will care. The skills and the reviewer are there for that, and the audience has the last word.

## Working from text only

Somebody with only the script can still work on the structure, the wording and the board. They can't sign off movement, spoken timing or the mix, and they should say so.

## Keep private things out

Git ignores everything here except the files listed in `.gitignore`. Add a new file to that list by its exact name. Stories, research, credentials, account data and media never belong in this repository, and nobody should force-add them. Read the staged diff before every commit.
