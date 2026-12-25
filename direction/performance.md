# Acting, camera, light and weight

For every painted [look](looks.md). [Directing](directing.md) comes before this page, and [drawing](drawing.md) after it. The acting times are starting points at 24 frames a second. Trust your eye over them and note what you changed.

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

A hold needs a reason in `hold`. Even in a hold, three things move besides the camera. When a person is present, one must be that person. A lifted chest, a lamp flame and its wavering light can keep a quiet shot alive. Check `stand FOLDER alive`, then look at the picture: the viewer must see the movements.

If someone stays on screen longer than 1.2 seconds in a reel or 3 seconds in a chapter, show the change from `pose_from` to `pose_to` unless there's a reason to hold. Paint two poses of the same `part`, or give a layer or a `stir` a single `go` timed to the decision. Breathing alone won't play it. [Motion](motion.md) shows how.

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

Mark every hand on a handle, planted foot and rolling object on the board. Look at the frame before the touch, every frame of the hold and the frame after. Check the pictures between poses too. Does the hand close round the handle? Does the foot stay down? Does a wheel turn in the direction it travels?

For a separate layer, measure the point that should stay put. For example, in shot `gate` the guard stands with his feet at `[0.86, 0.93]` in the painting. Give his layer `"part": "guard"`, `"about": [0.86, 0.93]` and `"planted": true` in `stand.json`. Put the contact in the **record**:

```json
{"contacts": [{"id": "k1", "a": "gate.guard", "b": "gate.guard.ground", "from": "w3", "to": "w3+30", "px": 3},
             {"id": "k2", "a": "front-wheel", "from": "w12", "to": "w14", "roll": 160}]}
```

`stand FOLDER anchors` writes `anchors.json`. `SHOT.PART` is the layer's `about` point in the frame; `SHOT.PART.ground` is where the background puts that same point as the camera moves. M2 compares them for each frame from `from` up to, but excluding, `to`. Here they must stay within three pixels. Use just the planted interval. For two parts held together, compare their two `SHOT.PART` names only if their measured points are the actual contact. For a wheel, `roll` is its diameter in pixels; M2 checks that its angle turns the right way by the distance it travels.

The stand exports a pair of coordinates for each point. It doesn't track individual fingers or supply a wheel's angle. Check those by eye in the `contact` pass. If the entire film uses whole paintings and there is no separate layer to check, give the specific M3 reason in [painting](painting.md#what-the-checker-wants). Never excuse a sliding layer or skip the visual pass.

## The board

One row per shot, in order, with no gaps, from frame 0 to `total`. `verb`, `pose_from` and `pose_to` are the acting. `change` is what's different by the end. If nothing is, cut the shot. `focus` and `box` are left, top, width and height in pixels. Here's part of a reel record:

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

`art` names the asset IDs used in the shot. `sets` lists backgrounds that may come back more than four times. Each other drawing gets at most four shots. `opening` names the frames where something happens, where it's odd, where it changes and where the second question opens.

Count from the later of `reveal.full` and the end of the reveal line (`reveal_last`). Keep the answer clear until `clear_until` for at least 0.5 seconds plus 0.35 seconds per word on screen, with a minimum of one second. Fit that time **before** the like shot. The master also runs at least half a second past its last syllable.

The like line has a shot of its own, the last one. Start the shot at least half a second after the story's last word and no later than the first word of the ask. Bring the opening picture back there, the way it looks now that we know the answer. Check the replay and the ending without that shot for Facebook and Instagram.
