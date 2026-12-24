# Test, review and learn

This page is written for a reel. A long film uses the same steps for each chapter and adds its own at the end, in [finish.md](../long/finish.md).

## Three moving tests before the whole film

Render only these three pieces, with sound: the first five seconds, the hardest action, the ending. Give each one to a fresh context and ask what it saw. Write its words in `proofs`, even when they hurt. If it saw the wrong thing, fix the staging first, then the read, then the words.

Count failed tries in `tries`. After three, restage the shot.

## Record what you used

Every drawing, sound, font and voice file gets a row. `hash FILE` gives the fingerprint. A take is one row: `file` is `drawn/s3/take.json`, which holds the fingerprint of each drawing in it, and `evidence` says it was drawn for this film over our own pose, with MPFB's CC0 body.

```json
{"assets": [{"id": "tenant-a", "file": "art/tenant-a.png", "sha256": "…", "licence": "own",
             "evidence": "drawn for this film, 4 January 2027", "commercial": true}]}
```

`licence` is `own`, `cc0`, `public-domain`, `ofl`, `ai-generated` or `licensed`. For anything generated, name the tool and the date in `evidence` and check that its terms allow commercial use. If you can't show the right to use something, take it out.

## Review the whole film

1. `sheets FOLDER VIDEO` makes stills of the opening, every cut, the reveal, and the last and first frames.
2. `review FOLDER VIDEO` measures the file and opens a blank card for those exact bytes. It checks size, frame rate, length, damage, loudness and peaks, and lists black, frozen and silent stretches.
3. Give the video, the sheets and the card to a fresh context with [cold-reader.md](../skills/cold-reader.md). It fills in the cold read before it sees the script.
4. Fix, render and review again. The old card doesn't count for the new file, and no note is ever copied across.

| Pass | What to look at | What to ask |
|---|---|---|
| `muted` | The whole film without sound | What happened, and who wanted what? |
| `voiced` | The whole film with sound | Anything unclear, too certain, mispronounced or drowned? |
| `contact` | Each touch, step and roll, frame by frame | Does anything float, slide, slip or pass through? |
| `light` | Both sides of every cut, in grey | Does the light stay put? Do shadows fall away from it? |
| `captions` | Every caption at phone size | Broken letters, jumps, bad breaks, covered faces, print running the wrong way? |
| `reveal_and_loop` | The reveal, the last six frames, the first six | Can you read the answer? Is the restart clean? |
| `claims` | Every spoken and drawn fact beside its claim | Is anything on screen that nobody sourced? |

Every pass names a time or a frame. A problem goes in `issues` as `{"at": "0:12", "problem": "…", "severity": "block", "fixed_in": ""}`, with `note` for the ones that can wait.

A reviewer who can't hear says so. Then run the aligner on the finished mix and compare its words with the script. That proves the words are there. It doesn't prove the read is good, so write down which of the two you did.

A cold reader isn't an audience either. It catches confusion and mistakes. It can't tell you whether people will care.

## After release

Run `log`, then add the numbers to the film's row in `ledger.json` at 24 hours, 72 hours and 7 days. Use each platform's own names for them.

| You see | Change this first next time |
|---|---|
| Few people choose to view | The first frame, then the first two seconds |
| They choose it and leave by second three | Frame, title and first line promised different films |
| A drop in the middle | Cut the line before the drop, or bring a change forward |
| They stay to the end and nobody sends it | `send_to` was wrong, or the ending explained itself |
| They stay to the end and nobody comments | The question in the first comment had an easy answer, or the ending left nothing to disagree about |
| A bump at the reveal | People went back. Read the comments: either they loved it or they missed it |

Note likes and comments for every hundred views too. After ten films, look at the last three seconds of the curve on YouTube. If people leave on the like line and likes haven't moved, ask the owner whether it stays.

Small numbers lie. If 60 of 100 people chose to watch, the real rate could be anywhere from 50 to 70 percent. With 600 of 1,000 it's 57 to 63. Never change the channel because of one film. When three people ask the same question under a reel, write it down: that reel may have earned a long film. Write one thing you saw, one reason it might have happened and one change to try, and carry that into the next `pick`.
