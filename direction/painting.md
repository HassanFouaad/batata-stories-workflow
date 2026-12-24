# Paint the key frames

The drawing desk gives every shot a true body in a true place. Pose, camera and light are right, and nothing is beautiful yet. A painter then paints one frame of the shot, the key, and the desk pins that painting to the moving bodies and walls. A shot is one or two paintings that move, not a hundred drawings.

Use this for a look that has to feel painted by hand, such as `nocturne`. The `pencil` and `museum` looks don't need it.

What the owner asked for, and what every picture is judged by: no dummies and nothing malformed, true sizes and body proportions, strong light with real shadows.

## The order of work

1. **Model sheets.** One picture of each person: three heads and three whole figures on a plain ground. Every painting of that person is made with the sheet beside it, so a face stays the same from shot to shot. `plates.py sheets FOLDER --queue`
2. **Keys.** Write `"keys": [{"when": 36}]` in the take: the frame that will be painted.
3. **Plan before paint.** Put `{"scale": 1, "on": 6}` in `draft.json` beside the record and draw the take. It costs a minute and says, before a single painting is paid for, where the key frames don't reach: "the key frames show too little of the people in drawings 0 to 26". Fix the take until it says nothing.
4. **Key pictures.** `stand.py keys FOLDER SHOT` puts each key under its sky, as `art/keys/SHOT-0.png`. Look at them on one sheet. If a key looks wrong, the painting will too.
5. **Paint.** `plates.py queue FOLDER` leaves the picture jobs in the tray. `plates.py tickets FOLDER` writes the same request as a page any painter can follow.
6. **Line up.** `repaint.py FOLDER` bends each painting back onto its drawing and measures what is left. A painting that doesn't fit is refused, and that key is painted again.
7. **Look.** `plates.py status FOLDER`, then key, painting and lined-up painting side by side with `look.py sheet`.
8. **Draw for real.** Empty `draft.json` and draw the take. Any drawing the paintings don't cover is listed as a problem, and a take with problems isn't finished.

## Where to put the key

The painting only knows what its key frame shows.

- Put the key where the camera sees the most, which is usually the first frame of a push-in. Whatever the camera shows later has to be inside the key. Give the take `"over": 1.1` for room at the edges.
- Keep every body within a small move of its painted pose: breathing, a turn of the head, a hand that opens, a step, cloth in the wind. The back of a head that was painted from the front has no paint.
- A big change of pose is a second key: `"keys": [{"when": 20}, {"when": 70}]`. Both are painted, and they meet over a few frames half way between them.
- The face that matters is in the key, lit, and above the caption box.

## Bodies that look right

- Stand back and use a long lens. A lens of 60 to 90 from two and a half metres or more keeps heads and hands their true size. A wide lens close to a body gives a big head on small legs, and so does a camera high above somebody near it.
- Keep the camera near eye level. Look down or up steeply only at a thing, not at a person.
- Fix the person in the cast, never in the shot. `studio.py cast` measures heads tall and hand to face.
- A painting that changes a body doesn't line up, and `repaint.py` refuses it.

## Light that carries the picture

- One strong light and a direction you can say aloud. Put it to the side or behind, so every body has a lit side, a dark side and a shadow on the ground.
- A rim from the other side cuts people out of the dark.
- Fire is small and warm and reaches a metre. Moonlight is cold and everywhere. Never both on the same cheek.
- Say the light in the painter's words too: where it comes from, what it throws its shadow on.

## What to say to the painter

`paint.json` beside the record holds the words. The top of `tools/plates.py` shows its form. Every request has the same four parts.

1. What kind of picture: a frame from a hand-drawn animated feature film with painterly lighting, clean line with dark blue outlines, strong directional light and deep cast shadows.
2. What must not change: the framing, the camera angle and the pose of the first image, the position and size of every head, hand, foot and object, and the direction of the light.
3. Who: the second image is the model sheet of this person, so give them exactly that face, hair and clothes.
4. What this shot shows, in plain words, once.

What we learned the hard way:

- Words such as paper, watercolour and sketch bring white borders. Say that the picture fills the whole frame from edge to edge.
- "Moonlight from the upper left" paints a moon. Say that the moon itself is not in the picture when it isn't.
- Say how many people there are, and describe each by the one thing nobody else has.
- A body follows the model sheet more than the words. Draw the sheet with the body the story needs.
- A pose the painter can't read comes back as a different pose. Fix the key, not the words.
- One seed and one size for a whole film, so the paintings belong together.

## Painters

- **The job tray**, with `image` jobs: FLUX.2 Klein through the owner's Cloudflare account, about forty pictures a day for free.
- **A browser the owner signed in**, Gemini for example: hand over the pictures a ticket lists, say the ticket's words, save the result under the ticket's name. [painter](../skills/painter.md) has the steps.
- **A person** in Krita, over the key frame.

Whoever paints, the plate is saved as `art/plates/KEY.png`, the next try as `KEY-b.png`, and the newest wins.

## What a good plate has

| | |
|---|---|
| Fit | Lined up, it sits within three pixels of the drawing. Heads, hands and feet are where the body is |
| People | The count is right, each face matches its sheet, and every body has its true proportions |
| Light | The lamp and the moon are where the take put them. Shadows fall away from the light. Warm only near fire |
| Edge | Paint to all four edges. No border, no signature, no letters |
| Nothing new | No moon, window, person or object that the take doesn't have |

Next: [how things move](motion.md).
