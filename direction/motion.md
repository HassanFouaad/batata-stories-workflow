# How a painted shot lives

A painting is still. A film isn't. This page turns one into the other.

Use limited animation with separate depth planes. Choose what changes and what stays perfectly still. New stands inherit `preserve_shapes` from `all`. Retain it when replacing the sample shot. No local stretching, pulsing scale or automatic pose morphing. A deliberate held pose can carry a reaction. Give the reason in `hold`.

## What the reference actually shows

I sampled [Xbox’s painted recap](https://www.youtube.com/watch?v=4kuS4wLX06Q) in the player. Times are approximate. These are visible results and staging suggestions. The source software and actual layer count are unknown.

| Time | Visible change | Direction for an original vertical shot |
| --- | --- | --- |
| 0:27–0:29 | A blurred staff crosses the sharper crowd. Faces stay recognizable. | Put a near obstruction on its own plane. Reveal one expression as it passes. |
| 0:40–0:45 | The hood and staff give way to a listener in sharp focus against softer heads. | Cut to the person hearing the news. Keep the crowd quiet. |
| 1:01–1:06 | A tilted circular instrument fills the view. Bright points trace different positions while its rings change perspective. | Use rigid parts with a shared pivot or real geometry for a changing viewpoint. |
| 1:21–1:23 | Green light picks out hands and face before a dark foreground shape covers them. | Let an object close the shot. Time the cut inside the occlusion. |
| 1:40–1:42 | A sharply outlined figure holds against red with dark fragments around it. | Reserve a palette break and directional debris for one impact. |
| 2:01–2:03 | A column travels across the picture faster than the figures and uncovers a second group. | Paint the background behind the column. Slide it across without bending the scene. |
| 2:26–2:29 | Riders emerge from blue haze against a pale disc. A raised foreleg holds its shape across stepped frames. | Stage a powerful silhouette. Reveal it through atmosphere. Draw separate contacts for an actual stride. |
| 2:40–2:43 and 3:00–3:02 | Red eyes give way to darkness and a low figure. Later amber eyes fill the frame. | Use a close detail as punctuation. Control the next reveal with value and framing. |

For every beat specify the focal point, foreground edge, moving layer, trigger, held shape and exit. If a gesture changes a silhouette, draw the key poses and needed breakdowns. A hand and its gripped prop travel together until release. Test the action with the camera and effects disabled. For a reveal, check that the moving foreground actually uncovers new information. A count of effects cannot judge either.

## Plan the acting before sending a prompt

Use two references for each difficult move. Inspect the Witcher 3 painted recap (https://www.youtube.com/watch?v=4kuS4wLX06Q) in the browser without downloading it. Record the time and what the silhouette, light, foreground, camera and cut actually do. Study a real person doing the relevant movement. Record source, lead joint, weight transfer, support, contact and recovery. A still can establish posture; timing requires timed evidence. Label estimates and sample-based impressions. Use original people and compositions. Document missing evidence.

Before painting, write an acting plan beside the requests in `pictures.json`. Give each beat a word cue, discovery, first pose, preparation, contact or turn, settling pose and next cut. Specify screen direction, which hand holds each prop, which foot or seat supports the weight, which edges stay fixed and what appears behind a moving arm. Plan a clean background or matching intermediate pose when needed. Include camera limits, light direction and caption position. Describe one instant per request. Repeat the cast sentence exactly. Supply the accepted original for matching poses. Name the only joints that change and everything that stays put. Check both adjoining shots and returns to this place.

Prove the hardest action with its actual crop, lettering and cue before ordering the rest. Lay out the previous exit, preparation, contact, rebound and next entrance at phone size. Hide captions and effects and freeze the camera. Can you still identify who did what? Put the words back. Check fingers against the prop, ground against feet and shadow, light against wick, and every intermediate. A planted point can match numerically while the painted tool misses. Adjust the pose or cut and repeat the small test when needed. Preserve earlier versions and name the accepted proof. Keep only motion that explains the beat.

## Build a shot in this order

1. **The person.** What do they do in this shot, in one verb? She counts. He hides the sheet. Give it distinct poses or animate a separate rigid part with `go`.
2. **The light.** Which fire, lamp or window lights them? It flickers on their skin. That's two living things in one line.
3. **The air.** Dust, mist, smoke, embers. Whichever belongs in this place.
4. **What the action throws off.** Chips from a blow, dust from a footstep, steam from food, grain that falls.
5. **The camera**, last. One slow move that means something.

Then read the answer of `stand alive`. A figure, a lamp and dust make four: the figure, the lamp, its light and the dust.

## Before, change, after

Move somebody when they decide something. Hold the silhouette before and after the decision.

1. **Before.** The body gets ready by going a little the other way: up before down, back before forward. Try a drawn anticipation of 4 to 8 frames.
2. **The change.** The shortest part. Nobody should have time to admire it. Cut to the second pose or draw a breakdown.
3. **After.** The body settles. Hold the result or draw a smaller recovery.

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

Use these as estimates. Draw the intermediate poses or cut directly. Never interpolate an entire painting.

## Speed is in the ease

| `ease` | Feels like | Use it for |
|---|---|---|
| `soft` | calm | the camera, a breath, turning, sitting back |
| `slow_in` | quick, then careful | a hand that arrives, a head that lifts, the camera that finds something |
| `slow_out` | slow, then hard | a blow, a fall, a fist on the table, a stamp |
| `over` | too far and back | a photo that lands, a quick turn of the head, a door that swings |
| `line` | a machine, or a walk | people walking, a turning wheel |
| `hold` | a jump | a shock. Once a film |

## A blow with a tool

Mark the chisel butt and striking edge. Isolate mallet, hand and handle together over clean stone. Set `about` at the striking edge. Animate the lift, accelerating arc and shorter rebound with `go`. At contact its shift is target minus pivot in normalized coordinates at the same depth. Export `stand anchors` and compare both marks. Verify painted outlines before, at and after impact. Start chips at the cutting tip and sync the sound and small knock to contact. Keep the supporting hand still. If the arm disconnects, use a matched pose or cut to a detail.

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

On a pale page (`science-page`, `pencil`) light can't shine, so dust, beams, embers and sparks don't show. Use `puff`, `chips`, `smoke`, a round close-up that pops up ([looks](looks.md)) and clean pose cuts.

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

### Find the expensive mistakes early

1. Before adding effects, put the first pose, the contact and the last pose side by side. Add the previous shot's last frame. At phone size, point to the first thing your eye finds in each. If the gaze, hand, light or direction of travel changes sides for no reason, fix the staging now. For a chapter, repeat at each return to a place.
2. Look at the two poses on a grid. If the wall, horizon or prop moves between them, cut on the action or ask for a matching pose. A cut-out gets a second look against grey: check the spaces between fingers, between a person and a spear, and under the feet. Then check the composed shot. Skin, cloth and a moving light can hide a bad edge on grey.
3. Pull the first, middle and last drawn pictures of each transition. If a hand disappears in the middle, take out the interpolation, keep a complete gesture, and run `between` again. Check the frame of impact against the sound cue. A contact check measures the declared point only.
4. Read the wordless board yourself. Record what changed hands and what the last image proves. If a comparison looks like a sequence of events, show the comparison as an insert. If a food or paper motif suggests a false outcome, separate it in place or time. Keep the answer clear before the like shot.

For example, this checks the end of one shot and the reach in the next in a single pass. Replace the frame numbers with yours:

```powershell
.\Batata.ps1 stand $film still 119 120 126 132 --out proofs/reach-01
.\Batata.ps1 look $film sheet proofs/reach-01.jpg proofs/reach-01/00119.jpg proofs/reach-01/00120.jpg proofs/reach-01/00126.jpg proofs/reach-01/00132.jpg --high 560 --across 4
```

After the drawing review, test several complete beats with one fresh mix. `proofs` follows cuts, captions and effects on the same timeline as the master. Use a new name for each test, then a start and an exclusive end. Quote `'$end'` in PowerShell. Review the three tests separately. If you change only one shot, repeat the affected beat and its joins before making the new master. A new master always needs a fresh full review.

```powershell
.\Batata.ps1 stand $film proofs opening-01 0 5s reach-01 w32-4 w37 ending-01 w94 '$end'
```

Further reading: Blender Studio's *Animation*, section “Blocking pass”, and Toon Boom Learn's *Pre-production*, section “Animatic”. Both techniques work with the camera stand.

### Inspect a single shot

You can't watch a film play. You can put its frames side by side:

```powershell
.\Batata.ps1 stand $film shot hammer
.\Batata.ps1 look $film frames proofs/watch-hammer.jpg proofs/hammer.mp4 --every 0.125 --across 8 --high 520
```

Go through the sheet three times: once for hands and feet, once for the face, once for the light. Ask:

- Do two neighbours look the same? Then nothing lives there, or the pose holds too long.
- Is there a frame with two faces or a hand like smoke? Check the outgoing and incoming pose boundaries.
- Does the thing that hits arrive on the same frame as chips, jolt and sound?
- Can you see the face, contact and shadow throughout with text on?

A sheet can't show you a flicker, a stutter or a tired rhythm. Write that in the review, and ask a person to watch the film once before it goes out.
