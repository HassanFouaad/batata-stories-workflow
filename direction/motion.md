# How a painted shot lives

A painting is still. A film isn't. This page turns one into the other.

**One painting with a slow zoom is a slideshow.** Viewers swipe it away, and YouTube's rules name slideshows among the things it won't pay for. So in every shot at least three things move besides the camera, and when somebody is in the picture, one of the three is that person.

Three is the floor, not the goal. The owner said it plainly: more effects than feels necessary. An early version of ours was too bare and felt to them like an old game on low settings. When you look at a finished shot and nothing distracts you, add one more living thing, small and at the edge.

## Build a shot in this order

1. **The person.** What do they do in this shot, in one verb? She counts. He hides the sheet. Give it two poses, or a `stir` with `go`.
2. **The light.** Which fire, lamp or window lights them? It flickers on their skin. That's two living things in one line.
3. **The air.** Dust, mist, smoke, embers. Whichever belongs in this place.
4. **What the action throws off.** Chips from a blow, dust from a footstep, steam from food, grain that falls.
5. **The camera**, last. One slow move that means something.

Then read the answer of `stand alive`. A figure, a lamp and dust make four: the figure, the lamp, its light and the dust.

## Before, change, after

Move somebody when they decide something. Hold them still before and after, and let them breathe.

1. **Before.** The body gets ready by going a little the other way: up before down, back before forward. 4 to 8 frames, a small `stir` with `go`.
2. **The change.** The shortest part. Nobody should have time to admire it. That's the second pose, with `over`.
3. **After.** The body settles. The chest breathes again, the head sinks one more degree.

Put the change on the word that causes it: `"when": "w18"`. Never on a random frame.

## How many frames

At 24 frames a second.

| Move | Frames |
|---|---|
| Eyes to a new place | 2 to 4 |
| A blink | 5 |
| Head turn, a head that lifts | 8 to 12 |
| Reach for something near | 10 to 14 |
| Sit down | 18 to 26 |
| Get up from the ground | 30 to 44 |
| One step | 12 to 14. Tired: 18. Running: 7 |
| A blow with a tool | 8 to 12 up, 3 to 5 down, 2 or 3 of bounce |
| Folding a letter | 14 for each fold |

These are the times of real bodies. `over` has a limit of its own, because the tool has to invent the pictures in between:

| How far the figure travels between the two paintings | `over` |
|---|---|
| Little: a head lifts, eyes open, two steps closer | 8 to 12. It looks drawn |
| Some: an arm goes down, a body leans back | 6 to 8. It reads as speed |
| Far: he sat and now he stands | Don't. A ghost appears half way. Paint the moment in the middle, or cut to another shot and come back |

People change on twos: every drawn picture stays for two frames. That's `"on": 2`, it's the default, and it's how drawn films look. Use `"on": 1` only for something very fast.

## Speed is in the ease

| `ease` | Feels like | Use it for |
|---|---|---|
| `soft` | calm | the camera, a breath, turning, sitting back |
| `slow_in` | quick, then careful | a hand that arrives, a head that lifts, the camera that finds something |
| `slow_out` | slow, then hard | a blow, a fall, a fist on the table, a stamp |
| `over` | too far and back | a photo that lands, a quick turn of the head, a door that swings |
| `line` | a machine, or a walk | people walking, a turning wheel |
| `hold` | a jump | a shock. Once a film |

## Moves you can copy

The amounts come from finished shots. `at` is the middle of the thing that moves. Read it off the grid.

| Move | `reach` | What to write |
|---|---|---|
| A chest breathes, close | `[0.2, 0.12]` | `"size": 0.008, "every": 66` |
| People far away breathe | 0.06 each | `"size": 0.01`, and for each person another `every` (56, 64, 74) and another `seed` |
| Out of breath, afraid | the same | `"size": 0.012, "every": 36` |
| A head sinks | a little more than the head: 0.04 far, 0.07 close | `go`: turn 0 to 3 and shift `[0, 0.005]`, in 20 to 28 frames |
| A head lifts | the same | `go`: turn 0 to −4 and shift `[0, -0.005]`, in 20 frames |
| A hand talks, a hand claps | 0.05 | `"shift": [0, -0.005], "every": 14` |
| A fist shakes, an arm calls people | 0.15 | `go`: shift `[0, 0.014]` turn 2, nine frames later `[0, -0.016]` turn −3 with `over`, then half way back and up again |
| Three knocks on a door | 0.08 | `go`: 3 frames forward by `[0.016, 0]` with `slow_out`, 4 frames back, three times |
| A hand writes or ticks a list | 0.07 | `go`: `[-0.012, 0.004]` and `[0.004, -0.002]` in turn, every 5 to 8 frames |
| A rope, a sleeve, a hanging lamp | the loose end, 0.07 | `"turn": 3, "every": 48` |

What holds: `size` up to 0.015, more looks like a balloon. On a body a `turn` of up to 2 when it swings with `every`, more looks drunk. A rope or a sleeve may take 4. With `go` a hand may turn by 8, if it's over in six frames. A `shift` over 0.02 bends what's beside it, so it has to be fast. And a `stir` moves a thing only a little way. It never carries a hand to another place. For a blow that lands, or a cup that reaches the mouth, paint the second pose.

Keep spots off faces unless the face is what moves. A swelling cheek looks like rubber.

## A whole action, ready to copy

A carpenter strikes. The hand comes down, chips fly, dust jumps, the picture jolts, and all of it on the same frame:

```json
{"shots": {"hammer": {
  "frame": {"at": [0.5, 0.62], "zoom": 1.0},
  "plates": [
   {"file": "art/plates/hammer-a.jpg", "past": {"sides": "b"}, "stir": [{"at": [0.71, 0.31], "reach": [0.17, 0.15], "go": [
     {"when": 0, "shift": [0.01, -0.012], "turn": 5},
     {"when": 6, "shift": [-0.018, 0.03], "turn": -8, "ease": "slow_out"},
     {"when": 9, "shift": [-0.01, 0.016], "turn": -4},
     {"when": 18, "shift": [0.01, -0.012], "turn": 5},
     {"when": 24, "shift": [-0.018, 0.03], "turn": -8, "ease": "slow_out"},
     {"when": 27, "shift": [-0.01, 0.016], "turn": -4}]}]},
   {"flying": {"kind": "chips", "at": {"on": [0.585, 0.462]}, "starts": [6, 24], "count": 14, "speed": 430, "spread": 150, "way": -70}},
   {"flying": {"kind": "puff", "at": {"on": [0.585, 0.462]}, "starts": [6, 24], "count": 5, "size": 34}},
   {"lamp": {"at": {"on": [0.715, 0.597]}, "size": 60}}],
  "move": [{"when": 0.0, "at": [0.5, 0.5], "zoom": 1.0}, {"when": 1.0, "at": [0.51, 0.49], "zoom": 1.05}],
  "knock": [{"when": 6, "power": 4}, {"when": 24, "power": 4}]}}}
```

Put the sound on that frame too, or one frame early. Never late. The eye forgives an early sound and laughs at a late one.

More of them, one line each, to lay on a painting:

```json
{"plates": [
  {"flying": {"kind": "grain", "at": {"on": [0.66, 0.24]}, "loop": 22, "count": 150, "wide": 46, "spread": 16, "speed": 90, "floor": 0.34}},
  {"flying": {"kind": "smoke", "at": {"on": [0.5, 0.21]}, "loop": 40, "count": 16, "size": 60, "wide": 90, "colours": ["#C9C0B0", "#A39C90"], "power": 0.9}},
  {"mist": {"from": 0.3, "full": 0.5, "thick": 0.06, "colour": "#6F8FA3", "drift": 8}},
  {"beam": {"at": [-0.05, 0.02], "to": [0.85, 0.46], "wide": 0.09, "power": 0.13, "colour": "#BFD6E8"}},
  {"lit": {"at": [1.05, 0.5], "size": 620, "gain": [0.32, 0.18, 0.05], "waver": 1.6}}
]}
```

In order: grain or sugar that is poured and lands. Steam over hot food. Thin night air. Moonlight through a high window. A fire just outside the picture, on the right, whose light plays on everybody.

## When is an effect honest?

An effect has a source. If the viewer can't say where it comes from, it looks like a sticker.

| Living thing | Where it belongs | Where it doesn't |
|---|---|---|
| `fire`, `lamp` | on a fire, a torch or a lamp that is painted there | on a bare wall, or beside the painted wick |
| `lit` | a fire, a window or a street sign just outside the frame, when the painting already shows light from that side | from the dark side of the painting |
| `dust` | in front of a light, indoors or in a dry place | in rain, on a pale page |
| `mist` | night, early morning, near water, a cold cellar. `thick` 0.06 to 0.1 is enough | a warm kitchen |
| `beam` | a small window, a crack in a door, a torch in dusty air | open air at noon |
| `embers` | over a wood fire. `fire` brings its own | over an oil lamp |
| `smoke` | a chimney, a fire that just went out, steam with pale `colours` | everywhere, to look dramatic |
| `chips`, `sparks` | a tool on stone or wood, metal on metal | a slap |
| `puff` | a step in dust, a book that closes, a sack that lands | a clean floor |
| `glow` | a lamp far away, a lit window | behind a person's head |

There's no ready-made rain or snow. Ask the painter to paint it, and let thin `mist` drift in front.

On a pale page (`science-page`, `pencil`) light can't shine, so dust, beams, embers and sparks don't show. Use `puff`, `chips`, `smoke`, a round close-up that pops up ([looks](looks.md)) and more `stir`.

## The camera means something

One move a shot. Slow, `soft`, over the whole length of the shot. The numbers are small: zoom 1.0 to 1.06 for a quiet shot, to 1.12 for a strong one.

| Move | Says |
|---|---|
| Closer | he decides, she understands, look at this |
| Away | he's alone, there were more of them than we thought |
| From one thing to another | because of this, that. Start close on the hand, arrive at the face |
| Down | the bad news, what lies on the floor |
| No move at all | shock, silence, a trap. Let only the fire move |
| `knock`, 3 to 5 | a knock, a hammer, a step. 8 to 9: a door that slams, a crash |

- Not the same move in two neighbouring shots. Closer, closer, closer feels like a machine.
- Start or end the move on a word, never in the middle of a pose change. Two movements at once hide each other.
- `hand` 1 to 1.5 is somebody holding a camera. Set 0 for a page, a map, a sign or a text.
- To go from a wide view into a detail, start at zoom 1.0 and arrive at 1.4 with `slow_in`. The painting gets soft up there, so arrive late and cut soon.

## Look at the movement

You can't watch a film play. You can put its frames side by side:

```powershell
.\Batata.ps1 stand $film shot hammer
.\Batata.ps1 look $film frames proofs/watch-hammer.jpg proofs/hammer.mp4 --every 0.125 --across 8 --high 520
```

Go through the sheet three times: once for hands and feet, once for the face, once for the light. Ask:

- Do two neighbours look the same? Then nothing lives there, or the pose holds too long.
- Is there a frame with two faces or a hand like smoke? The change is too far, or `between` hasn't run.
- Does the thing that hits arrive on the same frame as chips, jolt and sound?
- Is the face still above the dark band in the last frame?

A sheet can't show you a flicker, a stutter or a tired rhythm. Write that in the review, and ask a person to watch the film once before it goes out.
