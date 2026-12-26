# Batata Stories · حكاوي بطاطا

How we turn a true story into a film told in Egyptian Arabic. Every picture is a painting, brought to life under a small camera stand. One narrator, no music, no extra spending. A story starts as a **reel** of about a minute. When people ask for more, it can become a **long film** of about ten.

**Start with [WORKFLOW.md](WORKFLOW.md).** It governs everything. An AI agent reads [AGENTS.md](AGENTS.md) first: the way in, the commands of a whole reel in order, and how to work without a shell on the owner's computer. [TOOLS-AND-SKILLS.md](TOOLS-AND-SKILLS.md) lists every tool we have and says when to use it.

Each film lives in a private folder outside this repository. A small Python tool reads its record, tells you what's missing and names the guide to open.

On the owner's computer, from the workspace root:

```powershell
.\Batata.ps1 new  stories/empty-flat/reel empty-flat
.\Batata.ps1 next stories/empty-flat/reel
.\Batata.ps1 stand stories/empty-flat/reel film
```

From this repository alone, anywhere else:

```powershell
python tools/batata.py new  ..\stories\empty-flat\reel empty-flat
python tools/batata.py new  ..\stories\empty-flat\film empty-flat-long --long
python tools/batata.py next ..\stories\empty-flat\reel
python tools/stand.py film ..\stories\empty-flat\reel
```

The checker needs Python 3.9 or later and nothing else. FFmpeg adds the checks on finished video, joins the chapters of a long film and makes Facebook's version. The camera stand also needs two Python packages, `python -m pip install numpy opencv-python-headless`, and it wants RIFE for the pictures between two poses (`python tools/fetch.py list` says whether it's there). Make every film on Windows: there Windows itself joins the Arabic letters. On another system look closely at one caption before you trust it. If Arabic prints as boxes in PowerShell, set `$env:PYTHONUTF8 = 1` first.

| Folder | What's in it |
|---|---|
| `stages` | What to do at each step, for both formats |
| `direction` | How it looks, moves and feels. [Painting](direction/painting.md) is the whole draw stage, [looks](direction/looks.md) has the twelve looks, and [identity](direction/identity.md) belongs to every film |
| `skills` | Seven jobs for a fresh pair of eyes or a practised hand: [scout](skills/scout.md), [source check](skills/source-check.md), [Egyptian ear](skills/egyptian-ear.md), [painter](skills/painter.md), [drawing critic](skills/drawing-critic.md), [sound effects](skills/sound-effects.md), [cold reader](skills/cold-reader.md) |
| `long` | What's different about a long film |
| `cases` | [Mistakes we've already made](cases/old-mistakes.md), and [one invented story](cases/worked-example.md) taken from bad draft to long film |
| `library` | The twelve looks, the catalogue of 81 free sounds with their rights, and the list of outside programs |
| `templates` | Blank records, a small picture plan and a small camera plan to copy |
| `tools` | The checker, the camera stand, the job tray, the small helpers and their tests. `python tools/tests.py` runs the quick ones in seconds |

## Give this to a collaborator

> Read WORKFLOW.md. Run `next` on the film I name, or start a new one. Open only what it names. Keep going until you reach HOLD or one of the four stops in WORKFLOW.md. Show me the first painting as soon as you have it. Don't spend money, publish, or change anything I've locked.

## What the tool can't tell you

It can prove that a source was recorded, that a caption fits, that three things move in a shot and that a review belongs to this exact video. It can't tell whether a source is honest, a painting is good, a joke is funny or anybody will care. The skills and the reviewer are there for that, and the audience has the last word.

## Working from text only

Somebody with only the script can still work on the structure, the wording and the board. They can't sign off movement, spoken timing or the mix, and they should say so.

## Keep private things out

Git ignores everything here except the files listed in `.gitignore`. Add a new file to that list by its exact name. Stories, research, credentials, account data, media, renders and outputs never belong in this repository, and nobody should force-add them. The library holds only catalogues: the sound files, their evidence and the look example pictures stay on the owner's computer in ignored folders. Read the staged diff before every commit.

## Resume a reel without losing earlier work

Start with the current episode record. Keep each record, timeline, master, review and proof in its existing folder. Group links in a local index under `stories` so a handoff can open the right files without copying media. Keep that index outside Git.

| What to open | How to identify the current file |
| --- | --- |
| Full video | Read `candidate` from `episode.json`. Version numbers and modification times alone are unreliable. |
| Review | Compute the video SHA-256. Open `review-<first 12 hex digits>.json` and confirm its full digest and candidate. |
| Facebook and Instagram | Check each release file against its recorded digest and confirm `made_from` matches the full video digest. |
| Translations | Match the package to the full video and source captions. After rebuilding an archive, compare its file list and contents with the draft folder. |

Before restarting a job, check its log and whether it is running. A partially written export can already have its final filename. Preserve earlier versions and attributed observations. Record the last verified step and any unanswered playback questions in the local task log. Return to [review and learning](stages/review-and-learning.md) for the cut checks. File checks alone cannot establish listening quality or release approval.
