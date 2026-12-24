# Acting, camera, light and weight

For both treatments. [Directing](directing.md) comes before this page, and [drawing](drawing.md) after it. The numbers are starting points at 24 frames a second. Trust your eye over them and note what you changed.

## Acting

Give every figure a verb in every shot: hide, stall, weigh, check, pretend, give back. Nobody can draw «sad». Anybody can draw «folds the letter smaller than it needs to be».

People think before they move:

1. The eyes get there first, in 2 or 3 frames.
2. Everything waits while the thought lands, 8 to 14 frames.
3. The head follows, then the shoulders, then the hand.

In any other order it reads as a puppet. Break the order only for a shock.

| Beat | What the body does |
|---|---|
| Recognises something | Breath stops, eyelids open, chin drifts forward |
| Hides something | The hand closes before the face settles. The smile starts late and leaves early |
| Decides | One blink, chin drops, hands go still |
| Is ashamed | Eyes go down and to the side, shoulders rise, the whole shape gets narrower |
| Holds back tears | Looks up, presses the lips, breathes through the nose |
| Is relieved | Shoulders fall, eyes stay shut a little longer than a blink |

Put the biggest feeling in the smallest movement. Show the person hearing the news as well as the one saying it.

A hold needs a reason and one living thing in it: a breath every three seconds or so, a sleeve, steam, a flame.

A joke needs a straight face. Wait 10 or 12 frames after the line before anybody reacts.

## Camera

The camera belongs to somebody: the person, a witness or the storyteller. Move it to follow a decision, to uncover something that was there all along, or to take space away from someone. Otherwise lock it.

- Use the closest shot of the film once, on the turn. Go wider than feels comfortable just before it.
- Never cut between two shots with the same size and angle.
- Cut on a look, a touch or a word.
- Hold the shot after the answer a little longer than you want to.

Framing for a phone:

- The thing to look at goes in x 192 to 888 and y 288 to 1040. Captions own the strip below. Record it as `focus`. The wide frame has its own numbers in [picture.md](../long/picture.md).
- Use the height. Stairs, doorways, windows, one person above another.
- In wide shots, put something near and dark, then the person, then somewhere to go.
- A face that carries the shot fills at least a quarter of the frame's height.
- Leave the empty space on the side the trouble comes from.
- Start the next shot's focus near the last one's, so nobody has to hunt.
- Two versions of one event get the same size, with the first on the right.

## Tension

For a plan, a chase or a deadline.

- Show us the danger before he sees it: small, in plain sight, in a wide shot. A surprise lasts a second. Waiting lasts the whole film.
- Then stay with the person who doesn't know. Go back to the danger only when it has come closer.
- Put the clock in the picture: a shadow line, a shutter coming down, a queue getting shorter. Three looks at it, each one nearer.
- Let the shots get shorter as the time runs out. The turn gets the longest hold in the film.
- Take the room sound away half a second before the turn, and let the turn land in the quiet.

## Light

Use one source you could point to. Keep it on the same side for as long as we're in that place. Let it change once in the film, at the moment the person learns something, and say why in `light_change`. Shadows fall away from the source and are darkest where things touch. Metal gets a thin bright line, cloth gets wide soft folds. Look at the frame in grey: the strongest contrast should be on the thing we're meant to see. Never flash more than three times in a second.

## Weight

| Drop | Time | Frames at 24 |
|---|---|---|
| 25 cm, a coin off a table edge into a hand | 0.23 s | 5 |
| 50 cm | 0.32 s | 8 |
| 1 m, a cup off a table | 0.45 s | 11 |
| 2 m | 0.64 s | 15 |

- Falling things speed up. In equal slices of time they cover 1, 3, 5, 7 parts of the drop.
- A step takes about 12 frames. Old, sad or sneaking takes 18 to 20. Running takes 7 or 8. The hips travel over the standing foot.
- A rolling thing turns by distance ÷ (3.14 × its diameter) × 360 degrees. Moving left, it turns anticlockwise.
- A lamp on a 25 cm cord swings there and back in 1 second. On 1 metre it takes 2.
- Before something heavy leaves the floor, the body leans for 4 to 6 frames. While it's carried, the body leans away from the load.
- Paper leads with one edge and trails the hand by 2 or 3 frames.
- A hand on a handle follows the handle's arc.

Can't make a touch believable? Move closer, put something in front of it, or cut on it and let the sound do the work.

## Say what touches what

Declare every hand on a handle, planted foot and rolling object. `studio.py anchors` measures them on the finished bodies and writes `anchors.json`, and the checker compares them frame by frame. For a hold, `a` is `tenant.grip.R` and `b` is `letter.grip.R`. For a planted foot, `a` is `tenant.foot.L`.

```json
{"contacts": [{"id": "k1", "a": "tenant.hand", "b": "door.handle", "from": "w12", "to": "w12+18", "px": 3},
              {"id": "k2", "a": "tenant.left_foot", "from": "w12", "to": "w13"},
              {"id": "k3", "a": "orange", "roll": 64, "from": "w40", "to": "w41+6"}]}
```

`anchors.json` looks like `{"tenant.hand": {"120": [512, 801]}}`, with one entry per frame. Rolling things add their angle in degrees, clockwise positive. `roll` is the diameter in pixels. For a drawn pose with no coordinates, mark the points by hand on the frame before the touch, the touch and the frame after.

## The board

One row per shot, in order, with no gaps. `verb`, `pose_from` and `pose_to` are the acting. `change` is what's different by the end. If nothing is, cut the shot.

```json
{"shots": [{"id": "s1", "from": "0", "to": "w6-2", "place": "landing", "size": "close", "angle": "low", "focus": [420, 480, 240, 220],
            "who": "the tenant", "verb": "stalls", "pose_from": "key out, shoulders up", "pose_to": "key back in the pocket",
            "change": "he doesn't go in", "light": "stair window, left", "light_change": "", "hold": "", "art": ["tenant-a", "door"]}],
 "sets": ["door"],
 "cues": {"answer": "w96"},
 "opening": {"action": "6", "odd": "w5", "change": "w9", "question": "w20"},
 "texts": [{"id": "t1", "text": "إيجار", "from": "w20", "to": "w26", "box": [400, 420, 240, 160], "claim": "c1", "device": ""}],
 "reveal": {"from": "answer", "full": "answer+8", "clear_until": "w99.out+40", "words_on_screen": 3}}
```

`sets` lists backgrounds that may come back more than four times. Characters and props may not. `opening` names the frames where something happens, where it's odd, where it changes and where the second question opens. `clear_until` keeps the answer on screen for half a second plus about a third of a second for each word on it, and never less than one second. The film runs at least half a second past the last syllable.

The like line has a shot of its own, the last one, and it starts at least half a second after the story's last word. Bring the opening picture back there, the way it looks now that we know the answer. It costs no new drawing, and a replay joins up by itself.
