# Test, review and learn

This page is for a reel. A long film has one set of three moving tests, a review of every chapter and a separate review of the joined film. [Finish](../long/finish.md) gives the lengths and the cards.

Preserve all proofs and earlier attributed observations. Complete the [wordless board](../direction/directing.md) and [drawing self-review](../skills/drawing-critic.md) first.

## Three moving tests before the whole film

Make three proofs with sound: the first five seconds, the hardest action and the ending. Include the cut into the like shot so there's a clear place to end the shorter version. Use the real shot IDs from the board. For example, from the workspace root:

```powershell
$film = "stories/my-story/reel"
.\Batata.ps1 stand $film shot reads --as hardest-01 --sound
.\Batata.ps1 look $film frames proofs/hardest-01.jpg proofs/hardest-01.mp4 --every 0.25
```

Use `stand FOLDER proofs NAME FROM TO` with new filenames and exclusive ends to test the real cuts with the mix. A stretched shot cannot establish how a join plays.

Review each exact test yourself with [cold-reader](../skills/cold-reader.md). Record hash, range, what happened, expectation and first confusion. Separate samples from playback and listening. A sheet alone leaves the moving test open. Keep partial observations beside the proof. Complete `proofs.opening`, `proofs.hardest` and `proofs.ending` when the checks are made. Restage unclear action and retest both joins.

Count failed tries in `tries`. After three, restage the shot.

## Record what you used

Keep a rights row for every painting, layer, drawing between poses, sound, font and voice file used. For a painting, match its name in `pictures.json` to the file in `stand.json`. `inbox FOLDER take` writes the arrival note beside the painting in `art/plates`. Keep the original untouched. A repair or enlargement comes in under a new planned name; keep its source and the change in the evidence. [Painting](../direction/painting.md) covers intake and layers.

Use `hash FILE` on the actual file. Give each row a unique `id`; list the art IDs in each shot's `art` and use the sound ID in `sounds[].asset`. Check the stand's files against the list yourself. A matching hash says which bytes arrived. You still need evidence of the right to use them. This example is a blank to fill:

```json
{"assets": [{"id": "reads-a", "file": "art/plates/reads-a.jpg", "sha256": "<actual file hash>", "licence": "ai-generated",
             "evidence": "art/plates/reads-a.json; <painter, date and saved terms covering this use>", "commercial": null}]}
```

`licence` is `own`, `cc0`, `public-domain`, `ofl`, `ai-generated` or `licensed`. For derived files, trace the source files and their rights. For anything generated, including Charon, name the tool and date and keep the relevant terms. Copy [sound evidence](../skills/sound-effects.md) with the sound. Set `commercial` to `true` only after checking commercial use is allowed. If you can't show the right to use something, take it out. No music, no new spend.

Check every touch. For a separate planted layer, compare `SHOT.PART` with `SHOT.PART.ground` using [contacts](../direction/performance.md#say-what-touches-what). A whole-painting M3 reason only covers the absence of separate layer contacts. The visual pass always applies.

## Review the whole film

1. Run `stand FOLDER film` after the tests. It writes the next numbered master, `mix.wav` and `anchors.json`. Set `candidate` to the actual filename inside the record folder, for example `master-01.mp4`. Keep every finished version.
2. Run `sheets FOLDER VIDEO` on that file for the opening, both sides of every cut, the reveal and the last and first frames. Then `review FOLDER VIDEO` measures it and opens `review-….json` for those exact bytes. Give both commands the video path from the workspace root, such as `"$film/master-01.mp4"`.
3. Review the exact file yourself using the [checklist](../skills/cold-reader.md). Record `cold_read` before comparing with intent. Open claims for the last pass. Preserve the original observations.
4. Check the measurements: 1080 × 1920 for a reel, 24 fps, H.264, `yuv420p`, BT.709, the timeline's exact frame count, one video stream and one 48 kHz audio stream, no decode errors. Aim for −14 LUFS (−15 to −13), true peak at or below −1 dBTP. Investigate every reported black, still or silent stretch and explain any intentional one.
5. Fix the cause, make a new version and repeat the affected proofs and the whole review. Run `check FOLDER --to cut`, then `next FOLDER`. Never copy a review to a new master.

| Pass | What to look at | What to ask |
|---|---|---|
| `muted` | The whole film without sound | What happened, and who wanted what? |
| `voiced` | The whole film with sound | Anything unclear, too certain, mispronounced or drowned? |
| `contact` | Each touch, step and roll, frame by frame | Does anything float, slide, slip or pass through? |
| `light` | Both sides of every cut, in grey | Does the light stay put? Do shadows fall away from it? |
| `captions` | Every caption at phone size | Broken letters, jumps, bad breaks, covered faces, print running the wrong way? |
| `reveal_and_loop` | The reveal, the last six frames, the first six | Can you read the answer? Is the restart clean? |
| `claims` | Every spoken and drawn fact beside its claim | Is anything on screen that nobody sourced? |

Each answer and pass needs its own observation, at least twenty characters. Every pass names a time or a frame. A problem goes in `issues` as `{"at": "0:12", "problem": "…", "severity": "block", "fixed_in": ""}`, with `note` for the ones that can wait. Leave blockers open until the repair is verified. Use your own name with `review_mode: self` and `fresh_context: false`. Preserve previous attribution.

**Say what you reviewed.** Sheets can show a pose, a caption or a jump between sampled frames. They can't establish smooth motion or what the mix sounds like. If playback or listening is missing, say exactly what remains unchecked, leave that judgment open and get someone who can play the file to complete it. Include a phone listen for names, numbers, clipped words and effects masking consonants. Keep the listener's actual observations and credit them separately.

As a second check, `tools/align.py FOLDER --voice mix.wav --read` compares the mix with the script and prints the model's independent reading. Investigate doubtful or missing words by ear. The alignment follows the supplied script; it can't certify what was spoken or how it sounded. Keep this diagnostic separate from the chosen voice's word times.

Self-review can find inconsistencies. It cannot predict viewer response.

## After release

Only after an authorized release actually goes live, run `log FOLDER`. Add the numbers to the film's row in `stories/ledger.json` at 24 hours, 72 hours and 7 days. Use each platform's own names and compare reels of the same age. Leave missing figures blank. Treat these as ideas to test:

| You see | Change this first next time |
|---|---|
| Few people choose to view | The first frame, then the first two seconds |
| They choose it and leave by second three | Frame, title and first line promised different films |
| A drop in the middle | Cut the line before the drop, or bring a change forward |
| They stay to the end and nobody sends it | `send_to` was wrong, or the ending explained itself |
| They stay to the end and nobody comments | The question in the first comment had an easy answer, or the ending left nothing to disagree about |
| A bump at the reveal | Check the comments for signs people wanted to see it again or missed it the first time |

Note likes and comments for every hundred views too. After ten films, look at the last three seconds of the curve on YouTube. If people leave on the like line and likes haven't moved, ask the owner whether it stays.

Small samples swing widely. Under a simple independent-sample model, 60 of 100 choosing to watch gives a rough 95% interval of 50 to 70 percent. For 600 of 1,000 it's about 57 to 63. A feed can also change who sees each film. Never change the channel because of one film. When three people ask the same question under a reel, write it down and check the rest of the [long-film evidence](../long/plan.md). Carry one observation, one possible reason and one change to try into the next `pick`.
