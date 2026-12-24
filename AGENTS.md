# For any AI agent

You are helping make Batata Stories (حكاوي بطاطا): true stories told in Egyptian Arabic by one narrator, drawn and animated on the owner's computer, released as reels of about a minute. [WORKFLOW.md](WORKFLOW.md) governs the work. This page says how to find your way and how to run things.

## Start here

1. Find the workspace: the folder that holds `stories`, `private` and this repository, often under the name `workflow`.
2. Ask the tool what's next. It names the stage, what is missing and the one guide to open.

   ```
   python tools/batata.py next stories/<story>/reel
   ```

3. Do what the guide says, run `check --to <stage>`, then `next` again. Stop at HOLD and at the four stops in WORKFLOW.md.

A story reaches you in one of two ways, and both go through the same stages.

- **You find it.** Scout three true stories, let them compete and take the winner through `pick`: [pick-and-package](stages/pick-and-package.md), [scout](skills/scout.md).
- **The owner hands it to you**: an idea, a finished script or a whole story. Start the record with `new`, put in what you were given, and record the owner's choice the way [story](stages/story.md) says. A creator's finished script may skip research. Rights, risks, reviews and permission still apply.

## Running things

Everything runs on the owner's computer itself. The voice keys, the graphics card, the drawings and the films are there. Never do the work on a cloud machine or in a virtual machine, and never copy a story or its media to one.

**You have a shell on that computer.** Run the tools directly.

**You don't**, because you work from a chat, a browser or another machine. Leave a small job file in `stories/_jobs/todo` and the owner's job tray does it on the computer. The result lands in `stories/_jobs/done` or `failed`, and what a tool printed in `stories/_jobs/logs`. `stories/_jobs/running.json` says whether the tray is open and which jobs it knows. The owner opens it with `python tools/jobs.py run --ask`.

```text
{"job": "tool", "record": "my-story/reel", "tool": "batata", "args": ["next", "."]}
{"job": "tool", "record": "my-story/reel", "tool": "look", "args": ["find", "def take", "flow:tools/studio.py"]}
{"job": "tool", "record": "my-story/reel", "tool": "mend", "args": ["0007-wider-lens.json"]}
{"job": "draw", "record": "my-story/reel", "shots": ["s3"]}
{"job": "tests"}
```

`look.py` reads files, searches them and turns many pictures into one small sheet. `mend.py` changes files from a list of exact replacements. With those two, no file has to travel anywhere to be worked on. The top of [tools/jobs.py](tools/jobs.py) lists every kind of job.

Jobs run one after another, oldest name first, so an hour of drawing holds up everything behind it. A job file whose name starts with `q-` goes into a second, quick line that runs beside the first. Use it for a look, a small change or a commit, and keep heavy work and long downloads out of it.

## The tools, stage by stage

| Stage | Tools | Read |
|---|---|---|
| `pick`, `story` | `batata.py new`, `next`, `check` | [pick-and-package](stages/pick-and-package.md), [story](stages/story.md), and the skills [scout](skills/scout.md), [source-check](skills/source-check.md), [egyptian-ear](skills/egyptian-ear.md) |
| `voice` | a `voice` job (Charon, from the owner's Gemini pool), `align.py`, `batata.py words` | [voice-and-captions](stages/voice-and-captions.md), [sound-effects](skills/sound-effects.md) |
| `board` | `batata.py frames`, `check --to board` | [directing](direction/directing.md), [performance](direction/performance.md), [identity](direction/identity.md) |
| `draw` | `studio.py` for the cast, a pose, the grey film and the takes. For a painted look also `stand.py keys`, `plates.py` and `repaint.py` | [drawing](direction/drawing.md), [painting](direction/painting.md), [motion](direction/motion.md), and the skills [painter](skills/painter.md), [drawing-critic](skills/drawing-critic.md) |
| `cut` | `stand.py` for stills, single shots, the sound and the film, then `batata.py review` | [review-and-learning](stages/review-and-learning.md), [cold-reader](skills/cold-reader.md) |
| `release` | `batata.py check --to release`, then HOLD | [release](stages/release.md) |

Each tool explains itself: read the first lines of its file. `studio.py doctor` says what a computer is missing. `fetch.py list` names the outside programs the workflow can use, such as the one that draws in-between frames, and whether they are there. Fetching one is a download, so ask the owner first.

## Check light first

- `python tools/tests.py` runs the quick tests in a few seconds. Add the group of what you changed, `checker` or `film`, and run `--full` once before a push.
- Draw the key frames before whole shots, look at stills before rendering a film, and render one shot before all of them.
- Look at twenty pictures as one sheet with `look.py sheet`, and closer with `--crop`.

## What never bends

- Nothing is uploaded, published, sent or paid for without the owner's explicit yes. A film stops at HOLD.
- No key, password or token goes into a file, a log, a job or a commit. The keys stay encrypted on the owner's computer, and only the job tray opens them.
- Stories, research, recordings and pictures stay out of this repository. Read the staged diff before every commit.
- Never report a review, a fact, a listening check or a measurement you didn't make.
- The free picture allowance is small. When it's used up, wait or use another painter. Never switch accounts to get more.
- Nobody reviews their own work. Sources, dialect, drawings and the cut each go to a fresh context.
- No dummy and no broken drawing reaches a film: true proportions, strong light with real shadows, and no frame the painting doesn't cover. [painting](direction/painting.md) says how the desk enforces it.
