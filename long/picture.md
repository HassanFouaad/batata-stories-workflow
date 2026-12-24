# Picture for a long film

[performance.md](../direction/performance.md) still rules the acting, the light and the weight. This page covers the wide frame and how to fill ten minutes honestly.

## The frame

- 1920 × 1080 at 24 frames a second. Anything that matters stays inside x 96 to 1824 and y 54 to 864. Subtitles sit below that.
- No captions burned into the picture. `frames` writes `captions.srt`, and that goes up as Arabic subtitles. Text in the picture is only for names, dates, places and documents.
- Use the width. Two people who aren't talking stand at opposite edges. A long room makes somebody small.
- Time runs from right to left, the way we read. The past comes in from the right and the road ahead is on the left. Keep it that way for the whole film.

## Two treatments, one film

Give each chapter a home: Museum for where it happened, Pencil for faces and paper. Change inside a chapter only when the story moves from a place to a face. Cross over on something both pictures share, like the lamp, the key or the folded page. The amber and the paper from [identity.md](../direction/identity.md) stay the same in both.

## Four kinds of shot

| `kind` | What it is | Usual length | Share of the film |
|---|---|---|---|
| `acted` | Somebody thinks, decides and moves | 3 to 6 s | 12 to 25 percent |
| `alive` | A held drawing with something living in it: breath, steam, a curtain | 4 to 8 s | 25 to 40 |
| `paper` | A letter, map, photograph or object in somebody's hands | 4 to 8 s | 15 to 30 |
| `place` | The street, the building or the room, seen from somewhere new | 4 to 8 s | 15 to 30 |

The checker refuses a third shot in a row of the same kind, any kind over 45 percent, and a film with less than 12 percent acted. Below that it's a slideshow, and YouTube doesn't pay for slideshows.

Spend the acting where people decide something: the opening, the reversal and the answer.

```json
{"shots": [{"id": "s1", "from": "0", "to": "w9-2", "kind": "place", "place": "stairwell", "size": "wide", "angle": "front", "focus": [820, 300, 280, 360],
            "who": "the tenant", "verb": "stalls", "pose_from": "climbing", "pose_to": "one hand on the rail", "change": "he passes his own door",
            "light": "stair window, left", "light_change": "", "hold": "", "art": ["stairwell", "tenant-climb"]}]}
```

## Ten minutes without ten times the work

These amounts are an estimate. Count again after the first film.

- About 100 to 130 shots.
- About eight places, four or five people with ten poses each, and a dozen papers and props.
- Draw each place once, wide and in layers, then look at it from four distances. List it in `sets` and it can come back as often as you like. A person or a prop gets four shots in a chapter and eight in the film.
- Something changes every five to eight seconds: the picture, the light or what we know.
- Keep drawings that several chapters use in the film's own `assets`. The reel's drawings belong here too.
- Never crop a wide picture into a tall one, or the other way round. Copy the recipe, move the camera and run `take` again. The people, clothes and poses are already there.

## Papers, maps and names

- A hand brings the document in. Light one line of it. He says what it means.
- Draw our own maps, and use a map twice at most. The road draws itself while somebody travels it.
- The first time we meet somebody, put their name and who they are beside their face, once.
- A chapter title never stops the film. Write it on something in the scene for two seconds: a door number, a stamp, the top of a page.

## Board one chapter at a time

Board each chapter like a reel, with a focus, a verb, a change, the light, the touches and a reveal. Its question is open by fifteen seconds. The first chapter also needs somebody doing something by two seconds and something odd by eight.
