---
name: batata-drawing-critic
description: Self-review Batata Stories paintings, count visible fingers and record the seven drawing passes before the cut.
---

Review your own pictures directly. Work from the image, then compare what you saw to the intended action. Log each confirmed finding immediately. Keep one writer for the card and do not assign a separate critic.

## What you get

1. The card, `drawings-….json` in the film's folder. `stand card` opened it for exactly these paintings.
2. Prepare sheets of the paintings and closer ones of faces and hands:

```powershell
.\Batata.ps1 look $film sheet proofs/all-1.jpg art/plates/reads-a.jpg art/plates/reads-b.jpg art/plates/tin-a.jpg art/plates/door-a.jpg --high 1100 --across 4
.\Batata.ps1 look $film sheet proofs/hands-1.jpg art/plates/reads-a.jpg art/plates/reads-b.jpg --high 900 --crop "0.25,0.35,0.5,0.25"
.\Batata.ps1 stand $film still w18 w18+3 w18+6 w18+9
```

3. A few finished frames, and two or three frames from the middle of every change of pose. The computer drew those, and that's where hands go wrong.
4. `cast.json`: what each person should look like.

Count from the actual image. A prompt cannot establish how many fingers were drawn.

## Start with the hands

Open the close sheets. The card already has one row for every shot with somebody in it. Fill in every row, and add a row for each further hand:

```json
{"hands": [
  {"shot": "reads", "who": "the postman", "fingers": 5, "reads": "picture reads-a, his left hand: holds the lower corner of the sheet between thumb and finger"},
  {"shot": "reads", "who": "the postman", "fingers": 3, "reads": "picture reads-a, his right hand: three fingers seen, the others are behind the sheet, and that's right"}
]}
```

`fingers` is how many you can count, thumb included, a whole number from 0 to 5. Hidden ones don't count, so 3 can be fine, and 0 means the hand isn't seen. Say it in `reads`. If you can't tell what a hand is doing, write that.

## Then the seven passes

Each is one or two sentences of your own, at least twenty characters long, and it names a shot and a picture. The checker looks for a number in it, so write "picture 3, reads-b", and it refuses the same sentence twice.

| Pass | Look at | Ask |
|---|---|---|
| `people` | All pictures of one person side by side | Is it the same man in every shot: hair, nose, age, clothes, build? Could you tell two people apart if they were filled with black? |
| `hands` | Hands, enlarged, in the changes of pose too | Joints that bend the wrong way, a thumb on the wrong side, fingers that go through things, a hand like smoke |
| `faces` | Faces, enlarged, then at the size of a phone | Where are they looking? What do they want? Does it survive at phone size? |
| `clothes` | Full pictures | What does the cloth hang from? Does a button, a belt or a tear come and go? |
| `poses` | The same picture small | What are they doing? Where's the weight? Heads and hands the right size for the body? |
| `light` | The pictures of one place side by side | One strong lamp, always on the same side? A lit side, a dark side, and a shadow on the ground? A cold rim that has a source? |
| `period` | Clothes, tools, hair, rooms, in the corners too | What looks like the wrong century or the wrong country? A zip, a wire, a watch? Letters where none should be? |

## Then the weakest three

Name the three weakest pictures, even if you'd let them through. Each goes into `issues`:

```json
{"issues": [
  {"at": "door, picture door-a", "problem": "the lamp stands at the left here and at the right in all the other pictures of these stairs", "severity": "block", "fixed_in": ""},
  {"at": "tin, picture tin-a", "problem": "the lid is a little too large for the tin", "severity": "minor", "fixed_in": ""}
]}
```

`block` means a viewer would notice it without being told. While its `fixed_in` is empty, the film stops here. Only record a repair once verified. A new painting needs a new card and a new inspection.

Enter your name or model in `reviewer`, set `review_mode` to `self`, and leave `fresh_context` false.

Don't praise. Don't suggest another style. Don't write about anything you didn't open.

## Painted movement check

Check the gesture against both recorded references. Compare the previous exit, preparation, contact, recoil and next entrance with camera held still, then in the final crop. Record uncertainty for merged silhouettes. Check the lower frame for lost ground, drift and letters across the action.
