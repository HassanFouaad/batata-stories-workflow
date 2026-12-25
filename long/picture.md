# Picture for a long film

[performance.md](../direction/performance.md) still rules the acting, the light and the weight. This page covers the wide frame and how to fill ten minutes honestly.

## The frame

**Check the stand before painting a chapter.** The checker can build a wide timeline and join existing wide files. The current `tools/stand.py` fixes its output at 1080 × 1920. Until the painted stand can make and verify a 1920 × 1080 shot, flag the missing wide render and leave those proofs and cuts open. Continue with the plan and board. Don't crop or stretch a reel, switch renderers or mark the chapter finished.

- 1920 × 1080 at 24 frames a second. Anything that matters stays inside x 96 to 1824 and y 54 to 864. Subtitles sit below that.
- No captions burned into the picture. `frames` on the film folder writes one `captions.srt` for Arabic subtitles. Reserve `caption_box` `[360, 864, 1200, 162]`. Keep names, dates, places and document labels in `texts`, inside the safe area and clear of the subtitles.
- Use the width. Two people who aren't talking stand at opposite edges. A long room makes somebody small.
- Time runs from right to left, the way we read. The past comes in from the right and the road ahead is on the left. Keep it that way for the whole film.

## One look, two distances

Use the film's [look](../direction/looks.md) in every chapter's `pictures.json` and `stand.json`. Go wide for [where it happened](../direction/museum.md) and close for [faces and paper](../direction/pencil.md). Cross over on something both pictures share, like the lamp, the key or the folded page. The amber light, red accent and [paper cone](../direction/identity.md) belong to the same film.

## Four kinds of shot

| `kind` | What it is | Usual length | Share of the film |
|---|---|---|---|
| `acted` | Somebody thinks, decides and moves | 3 to 6 s | 12 to 25 percent |
| `alive` | A held pose with a reason: breath, steam and a curtain move | 4 to 8 s | 25 to 40 |
| `paper` | A letter, map, photograph or object in somebody's hands | 4 to 8 s | 15 to 30 |
| `place` | The street, the building or the room, seen from somewhere new | 4 to 8 s | 15 to 30 |

Avoid three shots in a row of the same kind, including across joins. Count the share by **frames** over the whole film: at least 12 percent `acted`, no kind over 45 percent. These are our pacing rules.

Spend the acting where people decide something: the opening, the reversal and the answer. In every kind, three things move besides the camera. One is the person when somebody's there. For a person in a shot longer than three seconds, show a change of pose or a deliberate move with `go`, or give a real reason in `hold`. A hold still needs motion.

```json
{"shots": [{"id": "s1", "from": "0", "to": "w9-2", "kind": "place", "place": "stairwell", "size": "wide", "angle": "front", "focus": [820, 300, 280, 360],
            "who": "the tenant", "verb": "stalls", "pose_from": "climbing", "pose_to": "one hand on the rail", "change": "he passes his own door",
            "light": "stair window, left", "light_change": "", "hold": "", "art": ["stairwell", "tenant-climb"]}]}
```

## Ten minutes without ten times the work

These amounts are an estimate. Count again after the first film.

- About 100 to 130 shots.
- About eight places, four or five people with ten poses each, and a dozen papers and props.
- Paint each place wide first, then try four distances. Cut out a layer only if it moves separately. Put reusable backgrounds in `sets`. Each other drawing gets at most four shots in a chapter and eight across the film.
- Something changes every five to eight seconds: the picture, the light or what we know.
- Put shared rights rows in the film's `assets`, with paths relative to the film. Keep each chapter's own rows in `chapter.json`. Use unique IDs and match the shot's `art` and the stand's actual files to those rows. Sharing a rights row doesn't import a painting into a chapter.
- Keep one `cast.json` referenced by the film. Use the reel's cleared references, descriptions, clothes and poses to ask for a new wide composition. Plan and bring in the new paintings under their own names with their evidence. Don't crop one format into the other.

## Papers, maps and names

- A hand brings the document in. Light one line of it. He says what it means. Verify each readable fact against its claim. Mark a reconstruction as a device and never pass it off as an original.
- Draw our own maps, and use a map twice at most. The road draws itself while somebody travels it.
- The first time we meet somebody, put their name and who they are beside their face, once.
- A chapter title never stops the film. Write it on something in the scene for two seconds: a door number, a stamp, the top of a page.

## Board one chapter at a time

Board each chapter like a reel, with a focus, a verb, a change, the light, the touches and a reveal. Its question is open by fifteen seconds. The first chapter also needs somebody doing something by two seconds and something odd by eight. Only the last chapter ends with the like shot.

Use the chapter's timed words for its cuts. Put `shots`, `contacts` and the reveal in `chapter.json`, with the picture plan and stand beside it. Follow [painting](../direction/painting.md) for intake, layers, motion, the board reading and the critic's card. Apply the wide frame above in place of the reel's vertical framing. Each chapter needs its own `animatic`, `proofs.animatic`, fresh reader and fresh drawing critic. Record [layer contacts](../direction/performance.md#say-what-touches-what) where they exist. Check every touch visually, including in whole paintings.
