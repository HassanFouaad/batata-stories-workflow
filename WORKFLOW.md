# From a story to a released film

| | Reel | Long film |
|---|---|---|
| What it is | 45 to 60 seconds, tall | 8 to 13 minutes, wide, five to eight chapters |
| Its job | Meets strangers | Keeps them, and earns |
| When | Any story that passes the first gate | Only when a reel has earned it |
| Start it | `new FOLDER ID` | `new FOLDER ID --long` |
| Its record | `episode.json` | `film.json`, and a `chapter.json` in `c1`, `c2` and so on |

Run `next`. It says which stage the film is in, what to fix and which guide to open. Read that guide, fix the record, run `check --to` that stage, then run `next` again. Don't read ahead. For a long film `next` also names the chapter, so open that one file and leave the others closed.

| Stage | You finish with | Guide | For a long film, also |
|---|---|---|---|
| `pick` | One story that beat two others, with its title, cover and first frame | [pick-and-package](stages/pick-and-package.md) | [plan](long/plan.md) |
| `story` | A spoken script, a source behind every fact, and what the viewer knows and hopes after each line | [story](stages/story.md) | [plan](long/plan.md) |
| `voice` | Recordings, real word times, captions and planned effects | [voice-and-captions](stages/voice-and-captions.md), [sound effects](skills/sound-effects.md) | |
| `board` | Shots, acting, light, touch and the reveal, all timed from the voice | [directing](direction/directing.md), [performance](direction/performance.md), [identity](direction/identity.md), then [museum](direction/museum.md) or [pencil](direction/pencil.md) | [picture](long/picture.md) |
| `draw` | The cast, a grey version of the film that already works, then finished drawings judged by somebody who didn't make them. For a painted look, key frames are painted and pinned to the moving bodies | [drawing](direction/drawing.md), [painting](direction/painting.md), [motion](direction/motion.md) | |
| `cut` | Three moving tests, then the finished film, reviewed by somebody who hasn't read the script | [review-and-learning](stages/review-and-learning.md) | [finish](long/finish.md) |
| `release` | Labels, Facebook's version, sources in words, permission | [release](stages/release.md) | [finish](long/finish.md) |

New here? Read [one invented story](cases/worked-example.md) once to see how high the bar is. An AI agent starts with [AGENTS.md](AGENTS.md), which maps the tools and says how to work without a shell on the owner's computer.

Asked for text only? Stop after `story` and hand over the script with whatever is still open.

For a creator-supplied reel, the creator can explicitly opt out of research and independent story confirmation for that exact script. Record the [creator decision](stages/story.md#what-youre-allowed-to-say) separately from exceptions. Leave unperformed reviews blank. Rights, risks, drawing and cut reviews, and permission to publish still apply.

## Where things live

```text
stories/                   private, outside this repository
  ledger.json              every released film, newest last
  library.json             poses, clothes, props and looks every film can use
  empty-flat/              one story
    claims.json            researched once, used by both films
    cast.json              the people, drawn once, used by both films
    reel/episode.json
    reel/takes/s3.json     who does what in shot s3
    reel/drawn/s3/         the finished drawings, made by the tool
    reel/art/keys/         key frames ready for a painter, with art/plates for what came back
    reel/art/aligned/      paintings lined up with their drawings
    reel/paint.json        the words for the painter
    reel/stand.json        sky, air, fire and lens light for every shot
    film/film.json
    film/c1/chapter.json
  _jobs/                   the job tray: todo, done, failed, logs, patches
```

Write `"claims": "../claims.json"` and `"cast": "../cast.json"` in both records to share the research and the people. A film without a sister can keep its claims in its own record.

## How to run it

1. **Keep going on your own.** Stop for the owner in four cases only: spending money, publishing, a risk marked true in `pick.risk`, or changing something the owner locked. Everything else is your decision. Write it down and move on.
2. **The record wins.** If a file, a note or your memory disagrees with it, fix one of them before you do anything else.
3. **Hang every time on a word.** Write `w12+4`. When the voice changes, the film follows.
4. **Work cheap first.** Script, then quick drawings, then the whole film in grey, then finished drawings, then three moving tests, then the full render.
5. **Three failed tries at a shot means the shot is wrong.** Note it in `tries`, then restage it: move closer, hide the contact, or cut around it.
6. **Nobody reviews their own work.** Sources, dialect, drawings and the finished cut each go to a fresh context with the matching file from `skills`.
7. **Never report something you didn't see or hear.** «ما سمعتش» is a useful note. An invented one costs a film.
8. **An exception needs a reason.** Add `{"check": "S7", "reason": "…"}` to `exceptions`. Three is the most a film can have. Sources, rights, risks, links, labels, reviews and permission can't be excused.
9. **If a tool, a voice or a file is missing, say which** and carry on with the parts that don't need it. If Blender is missing, don't draw people from memory instead. `studio.py doctor` says what to fix.
10. **Never change the checker to get a film through.** If a check is wrong, fix it in its own commit with a test. The same goes for `rig.py`, `ink.py` and the looks. The owner chose the look, so a new one needs a yes.
11. **Everything runs on the owner's computer.** No cloud machine and no virtual machine, for any step. An agent without a shell there leaves jobs in `stories/_jobs/todo`, as [AGENTS.md](AGENTS.md) describes.
12. **Check light first.** `python tools/tests.py` takes seconds. Key frames come before whole shots, stills before a film, one shot before all of them.
13. **No dummy and no broken drawing.** True proportions, strong light with real shadows, and no frame that the paintings don't cover. The desk lists what breaks this, and a take with problems isn't finished.

## Changing something late

| You changed | What expires by itself | What to do |
|---|---|---|
| A spoken line | Word times, captions, every cue, the review | Record, `words`, `frames`, render, review |
| The recording | The same | The same |
| A person in the cast, a pose or the look | The takes, the critic's card and the review | `take`, `sheet`, `card`, critic, render, review |
| The length of a shot | That take | `take` for that shot, then the same |
| A take whose key was already painted | The painting no longer belongs to the take | Draw the keys, `stand.py keys`, `repaint.py`. It says whether the painting still fits or the key needs paint again |
| One drawing, by hand | The critic's card and the review | `seal`, `card`, critic, render, review |
| Only the mix | The review | Render, review voice and loudness |
| Title, cover or description | Nothing in the film | `check --to pick` |
| One chapter of a long film | That chapter, and the review of the whole | Render that chapter, `join`, review the whole |

Keep every finished version. Never overwrite one.
