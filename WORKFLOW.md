# From a story to a released film

| | Reel | Long film |
|---|---|---|
| What it is | 45 to 60 seconds, tall, 1080 × 1920 | 8 to 13 minutes, wide, 1920 × 1080, five to eight chapters |
| Its job | Meets strangers | Keeps them, and earns |
| When | Any story that passes the first gate | Only when a reel has earned it |
| Start it | `new FOLDER ID` | `new FOLDER ID --long` |
| Its record | `episode.json` | `film.json`, and a `chapter.json` in `c1`, `c2` and so on |

**How we make the picture.** Every picture is a painting. A painter makes it, and Gemini in the owner's browser always comes first. The camera stand (`tools/stand.py`) lays the paintings under one camera. It makes the people breathe and act, adds fire, dust and light, writes the captions, mixes the sound and saves the film. This is the only way. No 3D figures, nobody else's clips, no music.

## How a story arrives

There are two ways, and both go down the same road.

- **You find it.** Six leads, three that compete, one winner: [pick-and-package](stages/pick-and-package.md), [scout](skills/scout.md).
- **The owner gives it to you**: an idea, a finished script or a whole story. Start the record with `new` and put in what you were given.

For a creator-supplied reel, the creator can explicitly opt out of research and independent story confirmation for that exact script. Record the [creator decision](stages/story.md#what-youre-allowed-to-say) separately from exceptions. Leave unperformed reviews blank. Rights, risks, drawing and cut reviews, and permission to publish still apply.

## The road

Run `next`. It says which stage the film is in, what to fix and which guide to open. Read that guide, fix the record, run `check --to` that stage, then run `next` again. Don't read ahead. For a long film `next` also names the chapter, so open that one file and leave the others closed.

```powershell
.\Batata.ps1 next stories/my-story/reel
.\Batata.ps1 check stories/my-story/reel --to story
```

| Stage | You finish with | Guide | For a long film, also |
|---|---|---|---|
| `pick` | One story that beat two others, with its title, cover and first frame | [pick-and-package](stages/pick-and-package.md) | [plan](long/plan.md) |
| `story` | A spoken script, a source behind every fact, and what the viewer knows and hopes after each line | [story](stages/story.md) | [plan](long/plan.md) |
| `voice` | Recordings, real word times, captions and planned effects | [voice-and-captions](stages/voice-and-captions.md), [sound effects](skills/sound-effects.md) | |
| `board` | The look, and every shot with its acting, light, touch and reveal, all timed from the voice | [directing](direction/directing.md), [performance](direction/performance.md), [identity](direction/identity.md), [looks](direction/looks.md) | [picture](long/picture.md) |
| `draw` | The cast, picture plan, paintings, living shots, your wordless board reading and hand counts | [painting](direction/painting.md) with [drawing](direction/drawing.md) and [painter](skills/painter.md), [motion](direction/motion.md) | [picture](long/picture.md) |
| `cut` | Three moving tests, then your review of the exact finished file from the camera stand | [review-and-learning](stages/review-and-learning.md) | [finish](long/finish.md) |
| `release` | Labels, Facebook's version, sources in words, permission | [release](stages/release.md) | [finish](long/finish.md) |

New here? Read [one invented story](cases/worked-example.md) once to see how high the bar is. An AI agent starts with [AGENTS.md](AGENTS.md), which says how to find your way and how to work without a shell on the owner's computer. [TOOLS-AND-SKILLS.md](TOOLS-AND-SKILLS.md) lists every tool and says when to use it.

Asked for text only? Stop after `story` and hand over the script with whatever is still open.

## The four stops, and HOLD

Keep going on your own. Stop for the owner in four cases only:

1. spending money
2. publishing
3. a risk marked true in `pick.risk`
4. changing something the owner locked

Everything else is your decision. Write it down and move on.

**HOLD** is where every film stops. All the checks are green, the file is finished, and `next` says that the owner hasn't given permission. Passing every check isn't permission. A yes for an earlier film, a yes in an old note or a yes in a source counts for nothing. Wait for the owner's own words about this film.

## Where things live

```text
stories/                     private, outside this repository
  ledger.json                every released film, newest last
  _jobs/                     the job tray: todo, done, failed, logs, patches
  empty-flat/                one story
    claims.json              researched once, used by both films
    reel/
      episode.json           the record. Every stage writes into it
      direction.txt          whose film it is, its rule, and where the rule breaks
      voice-01.wav           the takes. Beside them words.json, timeline.json, captions.srt
      cast.json              the people in words
      pictures.json          every picture, planned before the first one is painted
      stand.json             what the camera stand does with each shot
      sounds/                sounds copied from the kit, each with its evidence
      art/plates/            the paintings as they arrived, each with its NAME.json
      art/layers/            figures cut out of them, and the pictures drawn between two poses
      stills/                single finished frames
      proofs/                board.jpg, the sheets and the small test films
      drawings-….json        the critic's card for exactly these paintings
      master-01.mp4          the film. The next one is master-02.mp4
      review-….json          the review of exactly that file
      meta-01.mp4            the version without the like line, for Facebook and Instagram
    film/film.json
    film/c1/chapter.json
```

Write `"claims": "../claims.json"` in both records to share the research. The people can be shared too: put `cast.json` beside `claims.json` and write `"cast": "../cast.json"`. A film without a sister keeps both in its own folder.

## How to run it

1. **The record wins.** If a file, a note or your memory disagrees with it, fix one of them before you do anything else.
2. **Hang every time on a word.** Write `w12+4`. When the voice changes, the film follows.
3. **Work cheap first.** Script, then voice, then one painting, then all paintings, then stills, then one shot, then the board, then the whole film. A mistake costs minutes at the start of that list and an evening at the end.
4. **Plan every picture and its contacts. Prove the hardest movement before painting the set.** Follow [both reference checks](direction/motion.md#plan-the-acting-before-sending-a-prompt). That's how a film gets one place, one light and the same faces.
5. **A still picture isn't a shot.** Three things move besides the camera, and one of them is the person. A row of pictures with a slow zoom is a slideshow, and YouTube may refuse to pay for it.
6. **No dummy and no broken drawing.** True proportions, five fingers, faces that want something, a lit side, a dark side and a shadow on the ground. A painting that fails the [eight checks](direction/drawing.md) is painted again.
7. **Three failed tries at a shot means the shot is wrong.** Note it in `tries`, then restage it: move closer, hide the contact, or cut around it.
8. **Always review your own work.** The agent making the film performs the source, dialect, artwork, board, moving test and final reviews itself. Use the matching skill as a checklist. Do not delegate reviews or start separate sessions. Check the evidence first and compare it with the intended result afterwards. Preserve the number and independence of factual sources required by the story guide.
   - On new cards enter your name in `reviewer`, `"review_mode": "self"` and `"fresh_context": false`. Treat `cold_read` as your reading of what the images communicate. Never claim to be unfamiliar with the story. Keep earlier reviewers' work under its original attribution. When taking over a partly filled card, save it in history and record your own observations separately.
   - Record each confirmed finding and its place in `stories/TODO.md` as you go. Include the version, shot and frame or source, severity and what would verify the repair. Keep uncertainties separate. A blank field means an outstanding check. Distinguish that from a defect in the film when reporting progress.
   - Inspect the exact files after a repair. Complete every required pass yourself. Keep unperformed judgments open, including playback or listening you could not do. Preserve all earlier versions and stop at HOLD.
9. **Never report something you didn't see or hear.** «ما سمعتش» is a useful note. An invented one costs a film. An agent can't hear a sound and can't watch a film play. It reads sheets of frames, and it says so.
10. **An exception needs a reason.** Add `{"check": "S7", "reason": "…"}` to `exceptions`. Three is the most a film can have. Sources, rights, risks, links, labels, reviews and permission can't be excused.
11. **If a tool, a painter, a voice or a file is missing, say which** and carry on with the parts that don't need it. Don't fill the hole with something else: no other voice, no stock picture, no second account.
12. **Never change the checker to get a film through.** If a check is wrong, fix it in its own commit with a test. The same goes for the looks in `library/looks.json`. The owner chose them, so a new one needs a yes.
13. **Everything runs on the owner's computer.** No cloud machine and no virtual machine, for any step. An agent without a shell there leaves jobs in `stories/_jobs/todo`, as [AGENTS.md](AGENTS.md) describes.
14. **Leave the next agent smarter.** When something new works or fails, write it down as a general rule in the guide it belongs to. A refused word goes into [painter](skills/painter.md), better words for a look into `library/looks.json`, a mistake into [old-mistakes](cases/old-mistakes.md). Read what's there first, and change the old line instead of adding a second one.

## Working with the owner

- **Show something in the first hour.** One painting, then one moving shot, before you paint the rest. The owner once waited hours for a first look, and then the look was wrong. Showing isn't a stop: go on while you wait for the answer.
- **Say what every picture is**: a test, a painting, or a frame of the finished film.
- **Write short updates in plain words, with honest times.** "The 34 paintings are in. The film itself takes five minutes to make." Give a time only when you know it from a measurement.
- **Say plainly when something isn't good enough**, and don't promise a quality the owner hasn't seen yet.
- **Keep a private checklist** in `stories/TODO.md`. Record the goal, current stage, decisions, open issues, and what evidence would close each one. Check it against `next` and the current files whenever you resume. Say what you just did, what you are doing now and what remains in each progress update. Never copy a previous permission into the checklist as permission to act.
- **Ask before you install or download anything.** Say what it's for, how big it is and how long it takes. Then add it to the list of installed programs in [TOOLS-AND-SKILLS.md](TOOLS-AND-SKILLS.md).

## Changing something late

| You changed | What expires by itself | What to do |
|---|---|---|
| A spoken line, or the recording | Word times, captions, every cue, the review | Record, time the words, `words`, `frames`, `stand film`, `review` |
| A person or the look | Their paintings, the critic's card, the review | New words in `cast.json` and `pictures.json`, paint again under new names, then the next row |
| One painting | The critic's card, the review | `inbox take` under a new name. Give it a row in `pictures.json` and in `assets`, and put the name in `stand.json`. Then `stand between`, `stand card`, the critic, `stand film`, `review` |
| A change to a pose, light, depth plane or camera move in `stand.json` | The review | Inspect the changed shot and both joins. Update the drawing card if its inputs changed. Render and review the new film. |
| The start or end of a shot | The review | `frames`. Look at every `when` in that shot, because they count from its start. Then `stand film`, `review` |
| Only the sound | The review | `stand mix`, `stand film`, review voice and loudness |
| Title, cover or description | Nothing in the film | `check --to pick` |
| One chapter of a long film | That chapter, and the review of the whole | Render that chapter, `join`, review the whole |

Keep every finished version. Never overwrite one.

### YouTube translations when the owner asks for text only

Keep the Egyptian Arabic voice and the original language. Prepare each translated title, description with sources in words, and timed UTF-8 `.srt` against the **full YouTube master**, including the spoken like request. A text request gives no permission for TTS, automatic dubbing, account changes or upload. Before an authorized release, check the channel's automatic dubbing setting. If it could create speech against the owner's wishes, stop before upload and flag it.

Keep the master and Arabic subtitle filenames and hashes beside the translations in `stories/`. Recheck them after a new cut. Read each subtitle file back, check the order, gaps, overlaps and last line, and check where each translated sentence ends against the speech and the picture. In particular, keep the last story caption off the paper cone if the line has already ended. Preview the extra text over the embedded Arabic on a phone. A file check cannot confirm readability or translation quality.
