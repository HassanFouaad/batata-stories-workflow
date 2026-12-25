# Finish, publish and learn from a long film

## The order of work

`FOLDER` here means the folder with `film.json`. Check the [wide stand requirement](picture.md#the-frame) first. The timeline, join and review tools work on records or existing chapter files. If the stand can't make the wide pictures, leave the missing work open.

1. **Time the chapters.** Use `words FOLDER/c1 ALIGN.json` and the corresponding recording for each chapter. Run `frames FOLDER` for all chapter timelines, the film's timeline, `captions.srt` and `chapters.txt`. Regenerate them after timing or title changes. Check the chapter starts against the real cut.
2. **Make three moving tests with sound** for the whole film: the first 30 seconds, the hardest acted moment and the last minute. Give each to a different fresh [cold reader](../skills/cold-reader.md). Keep what each saw and heard in `film.json` under `proofs.opening`, `proofs.hardest` and `proofs.ending`. Keep board readings with their chapters.
3. **Review each finished chapter.** Put its numbered file in the chapter folder and set `chapter.json`'s `candidate`. Run `sheets FOLDER/c1 VIDEO` and `review FOLDER/c1 VIDEO` with the actual video path from the workspace root. A fresh reader does the [seven passes](../stages/review-and-learning.md#review-the-whole-film), with no `cold_read` on this card. Check the corresponding subtitles. Clear blockers and check the rights and contacts before joining.
4. **`join FOLDER OUT.mp4`** takes the chapter candidates in order, copies the video and pads or trims each audio track to the chapter duration before joining the sound. Use a new numbered output path inside the film folder. Set `film.json`'s `candidate` to its filename. Verify the total frame count and the joins.
5. **Run `sheets FOLDER VIDEO` and `review FOLDER VIDEO` on the joined film.** The sheets sample the first 30 seconds, the film at ten-second intervals, the joins and the last frames. A new reader who hasn't seen any chapter plays the whole film without stopping, then fills in the card below. Keep the original replies private.
6. **After a repair**, repeat any affected painting reviews and tests, render and review the affected chapters, then join and review the whole again. A shared change can affect several chapters. Keep all finished versions, with their cards. Run `check FOLDER --to cut` and `next FOLDER`.

Use 1920 × 1080, 24 fps, H.264, `yuv420p`, BT.709 and 48 kHz audio for every chapter. Record Charon in Egyptian Arabic in one session with the same settings. No music. Fade each chapter's room sound out over its last half second. Aim for −14 LUFS in every chapter and in the joined film (±1 LU, peak at or below −1 dBTP). Keep the loudest and quietest chapters within 1.5 LU of each other.

## What the reader answers about the whole film

| `cold_read` | |
|---|---|
| `at_10s`, `at_30s` | What's happening? What is this film going to answer? |
| `turns` | The moments that changed your mind, with times |
| `left_at` | Every time you'd have stopped watching, and why |
| `answer` | What did the film tell you, and how did it change the first chapter? |
| `whose_side` | Whose side did it take? Would the other side call it fair? |
| `felt_false` | Which moment stopped you believing it? |

| `passes` | What to look for |
|---|---|
| `pace` | Stretches where nothing new arrives for twenty seconds |
| `joins` | Jumps in light, sound or energy between chapters |
| `sound` | Words lost under a sound. Silence that isn't meant |
| `subtitles` | Timing, broken letters, a line that gives something away early |
| `fairness` | People who can't answer back. Guesses told as facts |
| `claims` | Every document, date and name against its source |
| `ending` | Does it answer the promise made by 0:30? Are the story's last words his? |

Use a distinct observation for every field and a time or frame for every pass. Say exactly what you could play or hear. Sheets and measurements alone leave pace, sound and uninterrupted viewing open. Get those checks from someone able to make them. Record blocking issues and verify each fix on the new file.

## Release and HOLD

- Follow [release](../stages/release.md), including **AI disclosure on every destination**, sources in words, no public links and no platform music. Run `check FOLDER --to release` and `next FOLDER`. Stop at HOLD for the owner's explicit permission for this version and destinations. The reel's approval covers none of this.
- **YouTube first, if authorized.** Use the reviewed joined master and `captions.srt` as Arabic subtitles. Check `chapters.txt` for spoilers and timing; use plain timestamps and titles in the description. No URLs, including links to our own videos.
- **Facebook and Instagram, when planned.** Verify that the destination accepts this format and length. Use `facebook FOLDER OUT.mp4` on the film folder to remove the last chapter's entire like shot. Check the shorter file and `captions-facebook.srt` before release.
- **Tests and ads.** Verify the controls and eligibility on the account. A live test using `package.tests` or a change to ads needs explicit permission. Plan any `ad_breaks` only at the end of middle chapters, just after a question opens. Never inside a scene.
- **Reels around it.** In the week after, consider one or two new reels from chapters that can stand on their own. Each needs its own record, tall paintings, ending, checks and permission. Say in words where the whole story is.

## Read the numbers

Log the actual release. Look after 7 days and again after 28. Leave unavailable numbers blank.

| Number | Bar for the first film | If it's lower |
|---|---|---|
| Still watching at 0:30 | 60 percent | The cover promised a different film, or the promise came too late |
| Average watched | 3 minutes, or 30 percent | Find the chapter where the line falls. Shorten it, or open its question earlier |
| Comments that ask something new | Three | The film explained itself. Leave something for them to argue about |

These are working targets for the first film. After three films, use our own average at the same age on the same platform.

One film under the bar means change the format: shorter chapters, an earlier reversal. Two in a row means stop, and go back to reels until one of them earns another try.
