# Make it move

A drawing that slides is worse than one that holds still. Move somebody when they decide something. Otherwise let one small thing live.

## Three poses, then the space between them

1. **Before.** The body gets ready by going the other way: up before down, back before forward. 4 to 8 frames.
2. **The change.** The shortest part. Nobody should have time to admire it.
3. **After.** A little too far, then back to rest. 4 to 10 frames.

Read the three as black shapes. If they don't tell the story without the frames between, more frames won't help.

## Speed is in the ease

`ease` says how a key is reached.

| `ease` | Feels like | Use it for |
|---|---|---|
| `soft` | Calm | Turning, sitting back, a breath |
| `slow_in` | Arriving with care | Reaching, putting something down, winding up |
| `slow_out` | Heavy, then going | Lifting, getting up |
| `snap` | All at once, late | A blow, a grab, a slap on the table |
| `fall` | Gravity | Anything dropped |
| `over` | Too far and back | A quick turn of the head, a door that swings |
| `hold` | Cut to the pose | A shock. Once a film |

The eyes leave six frames before the body, the head three, and the hands arrive two later. The tool does that by itself. Use `when` to give a thought more time.

## How many frames

At 24 frames a second.

| Move | Frames |
|---|---|
| Eyes to a new place | 2 to 4 |
| A blink | 5 |
| Head turn | 8 to 12 |
| Reach for something near | 10 to 14 |
| Sit down | 18 to 26 |
| Get up from the ground | 30 to 44 |
| One step | 12 to 14. Tired: 18. Running: 7 |
| A blow with a tool | 8 to 12 up, 3 to 5 down, 2 or 3 of bounce |
| Folding a letter | 14 for each fold |

## Drawings and frames

- People are drawn on twos: twelve drawings a second. That's the look, and it's half the work.
- Go to ones (`"on": 1`) for something very fast or a slow pan. Go to threes for a tired hand.
- A hold needs a breath every three seconds, a flame, or a sleeve. Give it a key that changes `spine.bend` by one degree.
- The camera and the background move on ones, even when people are on twos.

## Contact

- `walk` plants each foot and never slides it. Don't build a walk by hand.
- The object leads. In a blow, one key puts the mallet's `face` on the chisel's `butt`.
- Nothing alive moves in a straight line. Give the key an `arc`: how far the path bows, in metres, or a direction such as `[0, -0.08, 0.12]`.
- Declare every touch in `contacts`. `studio.py anchors` writes the points: `tenant.grip.R` is the skin, `letter.grip.R` is the spot it touches, and `tenant.foot.L` is the ball of the foot.
- Put the sound on the contact frame, or one frame early. Never late.

## Look at the movement

Open `sheet-movement.jpg`. The red line is the path of each hand. A good path is a curve with the dots close together where it starts and ends. A straight line, a corner or even spacing looks like a machine.

Then play it three times: once for the feet, once for the hands, once for the face.
