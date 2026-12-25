# The draw stage: paint it, then put it under the camera

Every picture of every film is a painting. A painter makes it. The camera stand then lays it under one camera: it frames it for a phone, makes the people live, adds fire, smoke, dust and light, writes the captions and mixes the sound. This is the only way we draw. People built in 3D were tried, and the owner rejected them.

This page is the whole stage, in this order:

1. How a command is written
2. The eleven steps
3. Framing for a phone
4. Two ways to make a figure live
5. Every line of `stand.json`
6. What the checker wants
7. When it looks wrong

Four pages go with it. [Looks](looks.md) says which look and gives its words for the painter. [Drawing](drawing.md) says what a good painting is and has the eight checks. [Painter](../skills/painter.md) has the messages that work, word for word. [Motion](motion.md) says how a painted shot lives.

## How a command is written

Work in PowerShell, from the workspace root. The tool comes first, then the film's folder, then the rest:

```powershell
$film = "stories/my-story/reel"
.\Batata.ps1 stand $film still w12+4
```

The launcher steps into that folder before it starts the tool. So every file name after the folder is counted from inside it: write `art/plates/reads-a.jpg`, not the long path.

A tool's own help writes the same line as `stand.py still FOLDER w12+4`. It means the same.

Put quotes round numbers with commas: `--crop "0.15,0.54,0.7,0.11"`. Without quotes PowerShell cuts them into pieces and the tool stops.

No shell on this computer? Leave the same line as a small file in `stories/_jobs/todo` ([AGENTS.md](../AGENTS.md) says how). For `stand` the folder is a full stop, which means "here". `inbox`, `look` and `cut` take no folder at all.

```json
{"job": "tool", "record": "my-story/reel", "tool": "stand", "args": ["still", ".", "w12+4"]}
```

## The eleven steps

Keep the order. Each step costs less than the one after it, so a mistake found early costs minutes and not an evening. The times were measured on the owner's computer.

| | Do this | With | Time |
|---|---|---|---|
| 1 | Take the look the board chose | `stand.json`, `look` | a minute |
| 2 | Describe the people in words | `cast.json` | |
| 3 | Plan every picture before one is painted | `pictures.json` | |
| 4 | Paint them all in one sitting | the painter | 4 pictures in 4 to 5 minutes |
| 5 | Bring them in, judge them, measure them | `inbox take`, `look sheet --grid` | seconds |
| 6 | Write every shot | `stand.json` | |
| 7 | Draw the pictures between two poses, count what moves | `stand between`, `stand alive` | about 2 seconds a picture |
| 8 | Look, fix, look again | `stand still`, `stand shot` | 2 seconds a frame, 20 for a shot of 4 seconds |
| 9 | Show a fresh reader the board | `stand board` | half a minute |
| 10 | Let a fresh critic count the hands | `stand card` | |
| 11 | Make the film | `stand film` | about 5 minutes for one minute of film |

Show the owner one good painting as soon as you have it, in the same hour. They once waited hours, and then the look was wrong. Say what each picture is: a test, a painting, or a frame of the finished film.

### 1. The look

Copy `templates/pictures.json` and `templates/stand.json` into the film's folder. Write the look's name in three places: `treatment` in the record, and `look` in both files. The name is a key of `library/looks.json`, such as `dark-novel`. A film has one look from the first shot to the last.

### 2. The people

Write `cast.json` beside the record and put `"cast": "cast.json"` in the record. The painter can't remember a person you didn't describe. So every person gets one sentence, `paint`, and that sentence goes into every request, unchanged.

```json
{"people": [
  {"id": "postman", "who": "the postman who reads to her", "only_his": "a thick grey moustache and a missing jacket button",
   "paint": "a broad postman of about fifty with a thick grey moustache, tired kind eyes, a worn blue uniform jacket with one button missing",
   "body": {"age": 0.6, "weight": 0.7, "muscle": 0.4, "height": 0.5}, "hair": "short, grey", "beard": "moustache",
   "refs": [{"ref": "S3, photo of a postman in uniform, Cairo, 1960s", "use": "jacket, cap, bag"}]},
  {"id": "mother", "who": "the mother who can't read", "only_his": "a black headscarf with one white thread",
   "paint": "a small thin woman of about seventy, deep lines round the mouth, bright watchful eyes, a black headscarf with one white thread",
   "body": {"age": 0.9, "weight": 0.2, "muscle": 0.1, "height": 0.2}, "hair": "covered", "beard": "none",
   "refs": [{"ref": "S4, photo of a woman on her stairs, Shubra, 1960s", "use": "headscarf, dress"}]}
]}
```

The numbers in `body` run from 0 to 1. The checker compares them, with `hair` and `beard`, and stops when two people share more than seven tenths of them. Make two people differ in at least four things: age, weight, height, hair. Look at something real for each one and write it in `refs`.

### 3. The plan

Write down every picture the film needs before the first one is painted. One row is one picture. Read the list from top to bottom: it should already tell the story.

```json
{"look": "dark-novel",
 "tail": "Vertical 9:16. Everything important is in the upper half of the picture, and the bottom third is only dark ground fading into black ink. The edges fall into rough black ink, no white corners, no text, no signature.",
 "pictures": [
  {"name": "reads-a", "shot": "reads",
   "ask": "A close shot at eye level on the stone stairs of an old Cairo house at night, 1962. A broad postman of about fifty with a thick grey moustache and a worn blue uniform jacket with one button missing sits on a step and holds a blank sheet of paper in both hands, close to a small brass oil lamp on the step at the right. His lips are parted as if he speaks the words aloud, his brow is worried. The lamp lights his face, his hands and the paper from the right in hot amber, and the left half of his face sinks into blue-black shadow."},
  {"name": "reads-b", "shot": "reads",
   "ask": "Your picture of the postman with the blank sheet of paper, painted again as it looks two seconds later: exactly the same camera, stairs, lamp, light and colours, and the same man in the same place. What changes: he has lowered the sheet to his chest and looks up, past the camera, lips closed, as if somebody had just caught him. Nothing else changes."},
  {"name": "tin-a", "shot": ["tin", "like"],
   "ask": "A very close shot from above on a dented biscuit tin on a kitchen table at night. An old woman's two thin hands with deep lines hold the lid half open. Inside lies a neat stack of folded blank pages. The same small brass oil lamp stands at the right and throws hot amber light on her fingers and on the edges of the pages. Everything else is blue-black shadow."}
 ]}
```

- `name` is what the file will be called. Two moments of one shot are `NAME-a` and `NAME-b`.
- `shot` is one id from the board, or a list when one picture serves several shots.
- `ask` is the request in full, in the words you will send. The checker wants at least sixty characters. A good one has three to six sentences.

How many? One for every shot, and two for every shot in which somebody acts for longer than 1.2 seconds. A film of 21 shots needed 34. That's nine messages of four, and about 45 minutes of painting.

### 4. The painting

Follow [painter](../skills/painter.md). Gemini in the owner's browser always comes first. Paint one picture, look at it, show it, then paint the rest.

### 5. Bring them in and look

```powershell
.\Batata.ps1 inbox $film waiting
.\Batata.ps1 inbox $film take reads-a reads-b tin-a door-a
.\Batata.ps1 look $film sheet proofs/sheet-1.jpg art/plates/reads-a.jpg art/plates/reads-b.jpg --high 1000 --across 2 --grid
```

`take` gives the newest picture to the last name, the one before it to the name before, and so on. So name them in the order you downloaded them. Each painting gets a note beside it, `NAME.json`: where it came from, when, and its fingerprint. Never repair a painting in its place, because the fingerprint no longer fits and the checker stops. Ask the painter again, or save the repaired copy into the workspace's `inbox` folder and `take` it under a new name.

Open the sheet. Judge every picture with the eight checks in [drawing](drawing.md), and throw out the ones that fail now. Then read the places off the grid. It rules each picture in tenths, across and down: a lamp at `0.72, 0.38` is 72 hundredths from the left and 38 from the top. Write down the lowest important thing, the highest one, every lamp and fire, and the middle of every chest.

Give every painting its row in the record's `assets` and its id in the shot's `art` ([review and learning](../stages/review-and-learning.md) has the row).

### 6. Write every shot

This is a whole shot, as it stands in `templates/stand.json`: a frame, a painting, a second pose, a lamp and a camera that comes a little closer.

```json
{"look": "dark-novel",
 "shots": {
  "reads": {
   "frame": {"at": [0.5, 0.52], "zoom": 1.06},
   "plates": [
    {"file": "art/plates/reads-a.jpg", "part": "postman", "past": {"sides": "b"}, "until": 30,
     "stir": [{"at": [0.42, 0.44], "reach": 0.22, "size": 0.01, "every": 72}]},
    {"file": "art/plates/reads-b.jpg", "part": "postman", "past": {"sides": "b"}, "when": 30, "over": 10, "ease": "slow_in",
     "stir": [{"at": [0.42, 0.44], "reach": 0.22, "size": 0.01, "every": 72}]},
    {"lamp": {"at": {"on": [0.72, 0.38]}, "size": 34}}
   ],
   "move": [{"when": 0.0, "at": [0.5, 0.5], "zoom": 1.0}, {"when": 1.0, "at": [0.48, 0.5], "zoom": 1.08}]
  }
 }}
```

Read it aloud: the postman reads for 30 frames and his chest rises and falls. Then he looks up, and that takes 10 frames. The lamp on the painted wick flickers and lights him. The camera comes closer the whole time. The dust and the dark edges come from the look, so they aren't written here.

Do the hardest shot first. If that one works, the others will.

### 7. Draw the pictures between the poses, and count

```powershell
.\Batata.ps1 stand $film between
.\Batata.ps1 stand $film alive
```

`between` draws the pictures that carry a figure from one pose to the next, wherever a later pose has an `over`. Run it again after you change `over`, `on`, `ease` or a painting. It only draws what's missing, and when it runs for the whole film it moves pictures nobody asks for any more to `art/layers/between/unused`. `alive` names what moves in each shot besides the camera. Fewer than three is a still picture, and a still picture isn't a shot.

### 8. Look, fix, look again

```powershell
.\Batata.ps1 stand $film still w3+4 w9 2.5s
.\Batata.ps1 stand $film shot reads
.\Batata.ps1 look $film frames proofs/watch-reads.jpg proofs/reads.mp4 --every 0.25 --across 8
.\Batata.ps1 look $film sheet proofs/caption.jpg stills/00032.jpg --high 300 --crop "0.15,0.54,0.7,0.11"
```

`still` makes finished frames, with captions, in `stills`. A frame can be a number, seconds such as `2.5s`, or a cue such as `w9+4`. `shot` makes a small film in `proofs`. You can't watch a film play, so spread it on a sheet with `look frames` and compare neighbours. A sheet shows framing, poses, a jump and a held frame. It can't show rhythm, a flicker or a stutter, so never write that you saw those. The last line looks closely at one caption: the Arabic letters must be joined and run from right to left.

### 9. The board, for a fresh reader

```powershell
.\Batata.ps1 stand $film board
```

It writes `proofs/board.jpg`, one frame of every shot, in order, without words. Give it to a fresh context that knows nothing about the story ([cold reader](../skills/cold-reader.md)). Ask what happened, who wanted what, and where it got boring. Write the reader's own words into `proofs.animatic`, and `"animatic": "proofs/board.jpg"` into the record. If the reader tells another story than yours, change the pictures now. After the film is made it costs an evening.

### 10. The critic's card

```powershell
.\Batata.ps1 stand $film card
```

It opens `drawings-….json` for exactly these paintings. A fresh context that made none of them fills it in with [drawing critic](../skills/drawing-critic.md). Run `between` before this step: the drawn pictures belong to the card too, and a new painting always needs a new card.

### 11. The film

```powershell
.\Batata.ps1 stand $film film
```

It mixes the sound to −14 LUFS and writes `master-01.mp4`, then `master-02.mp4`, and never writes over an old one. It also writes `mix.wav` and `anchors.json`. Name the new file in `candidate`. The rest is the cut stage: [review and learning](../stages/review-and-learning.md).

## Framing for a phone

The captions stand between 54 and 65 % of the frame's height, and the dark band under them begins at 49 %. Below 75 % the apps lay their own buttons. So everything that matters, every face, every hand and the thing the shot is about, belongs between 6 and 47 % of the height. The one thing to look at (`focus` on the board) starts no higher than 15 %, because the phone's own bar is up there.

A painter puts people in the middle of the picture whatever you ask. So measure, don't guess. All numbers are parts of the picture, from 0 at the top to 1 at the bottom.

1. Read the lowest important thing off the grid. Call it `low`.
2. Choose a zoom. 1.0 shows the whole painting, 1.1 is a little closer.
3. `frame.at[1] = low + 0.03 / zoom`. Now `low` lands at 47 %.
4. Check the top. A thing at height `y` lands at `0.5 + (y - frame.at[1]) × zoom`. The highest important thing must land at 0.06 or lower down the frame.

An example. In the painting the hair starts at 0.30 and the hands end at 0.67. With zoom 1.0, `frame.at[1]` is 0.67 + 0.03 = 0.70. The hair lands at 0.5 + (0.30 − 0.70) = 0.10. Good.

- If the important things need more than 43 % of the height, they can't all be above the captions. Let the camera go from one to the other during the shot (`move`), or let the less important one sink into the band.
- **The window may run past the bottom of the painting.** It shows `frame.at ± 0.5 / zoom`. Write `"past": {"sides": "b"}` on the painting, and it runs out into the dark page. Without it the last row of paint is smeared into long stripes.
- **Never past the top**, and past a side only with that side in `past`. This is how far `at` can go from 0.5 before the window leaves the painting: nowhere at zoom 1.0, 0.03 at 1.06, 0.045 at 1.1, 0.065 at 1.15, 0.08 at 1.2.
- **Check the end of the move too.** There the zooms multiply and the places add up: the thing lands at `0.5 + (y − (frame.at[1] + move.at[1] − 0.5)) × frame.zoom × move.zoom`. A push-in is how hands slide under the captions.
- **Above a zoom of 1.2 in all**, frame and move together, the painting gets soft. That's fine for the last second of a move that arrives somewhere. For a shot that stays there, ask the painter for a closer picture.
- Texts in the picture and captions stay inside x 192 to 888 and y 288 to 1248, in pixels of a frame of 1080 × 1920.

## Two ways to make a figure live

Use one of them in every shot with a person. Fire and dust don't make a person live.

**Two poses.** Two paintings of the same shot are two plates with the same `part`. The later one's `when` is the earlier one's `until`, exactly the same number. With `over` on the later one, `stand between` draws the pictures from one to the other. A small move, a head that lifts or two steps closer, comes out as real drawing. A hand that travels far smears. Give a far move only 6 to 8 frames, so it reads as speed, or paint the moment in the middle as a third pose. Without `over` the pose changes in one clean cut.

**One painting and `stir`.** Soft round spots of one painting move by themselves: a chest that breathes, a head that sinks, cloth in the wind. With `every` the spot swings to and fro. With `go` it moves once, and that counts as acting. [Motion](motion.md) has the amounts that hold.

**When a figure has to move apart from the place**, for example a guard in the foreground that the camera slides past, cut it out. Ask the painter for the same picture with nobody in it ([painter](../skills/painter.md)), bring it in as `gate-empty`, then:

```powershell
.\Batata.ps1 cut $film lift gate-a gate-empty --as guard-a --only "0.6,0.3,0.4,0.7"
```

Whatever differs between the two becomes `art/layers/guard-a.png`, with the shadow it throws. `--only` keeps one part of the picture: left, top, width, height. Lay the empty painting first and the layer after it:

```json
{"shots": {
  "gate": {
   "plates": [
    {"file": "art/plates/gate-empty.jpg", "past": {"sides": "b"}},
    {"fire": {"at": {"on": [0.63, 0.54]}, "size": 100, "wide": 1.5}},
    {"file": "art/layers/crew-a.png", "part": "crew", "deep": 0.3, "about": [0.38, 0.76], "breathe": {"size": 0.004}},
    {"file": "art/layers/guard-a.png", "part": "guard", "deep": 0.5, "about": [0.86, 0.93], "planted": true, "sway": {"turn": 0.3, "every": 64}}
   ],
   "move": [{"when": 0.0, "at": [0.5, 0.5], "zoom": 1.0}, {"when": 1.0, "at": [0.5, 0.49], "zoom": 1.06}]
  }
 },
 "contacts": [{"id": "k1", "a": "gate.guard", "b": "gate.guard.ground", "from": "w3", "to": "w3+30", "px": 3}]}
```

`shots` belongs in `stand.json` and `contacts` in the record. It costs one more painting and more care, so use it when the camera's move needs the depth. Two whole paintings need no cutting at all.

## Every line of stand.json

### The film

| Key | What it says |
|---|---|
| `look` | a key of `library/looks.json`. What stands there under `stand` lies under everything you write |
| `all` | lies under every shot |
| `shots` | one entry for every shot, under its id from the board |
| `captions` | how the words look. All our films share this. Touch only `band` (see below). The rest: `size` 64, `weight` 800, `line` 1.45, `fill` white, `key` the amber of a stressed word, `edge` and `thick` the dark outline, `font` |

Any other key at the top is ignored, so `about` is a good place for a note.

First comes the look, then `all`, then the shot. What stands in braces `{ }` is joined key by key: `"dust": {"count": 90}` keeps the look's colour. A list or a single value replaces the earlier one. `null` switches a thing off: `"dust": null`.

### Time

| You write | It means |
|---|---|
| `30` | 30 frames after the shot begins. 24 frames are one second |
| `0.5` | half way through the shot. `0.0` is its start and `1.0` its end. The point matters: `1` is the second frame |
| `"w12+4"`, `"answer"`, `"2.5s"` | a moment of the film: four frames after word 12 begins, a cue, or seconds |

Rows with a `when` go in order of time. A value holds before the first row and after the last. `ease` stands on the row being arrived at and says how: `soft` (slow at both ends, the default), `line` (even), `slow_in` (fast at first, then settles), `slow_out` (starts gently, arrives fast), `over` (goes a little too far and comes back), `hold` (waits, then jumps).

### A place

| You write | It means |
|---|---|
| `{"on": [0.72, 0.38]}` | a spot on the painting. It moves with the painting when the camera moves. Use it for every lamp and fire |
| `{"on": [0.72, 0.38], "deep": 0.5}` | the same, on a nearer layer. Give it that layer's `deep` |
| `[0.5, 0.2]` | a spot on the screen. It stays when the camera moves |

### A shot

| Key | Left out | What it does |
|---|---|---|
| `plates` | | the pictures and the living things, laid in the order you write them. The first is at the back |
| `frame` | the whole painting | `{"at": [x, y], "zoom": z}`: which part of the painting the shot shows |
| `move` | none | the camera: rows of `when`, `at`, `zoom`, `turn` (degrees, clockwise), `ease`. `at` `[0.5, 0.5]` is wherever `frame` looks. Write `at` and `zoom` in the first row too. A value that stands only in the last row holds for the whole shot |
| `parallax` | 0.6 | how much more a near layer moves than the wall. Only for layers with a `deep` |
| `hand` | 1.5 | an unsteady hand, in pixels. 0 for a page, a map or a sign |
| `knock` | none | `[{"when": 14, "power": 9}]`: the picture jolts on an impact and is still again after ten frames |
| `behind` | the look's | the colour of the page where no picture lies |
| `light` | none | rows of `when` and `gain`: the whole picture gets darker or brighter. 1 is as painted. `[1, 0.9, 0.8]` is warmer |
| `band` | the look's | the dark band under the captions: `dark` 0.6, `from` 0.49 and `to` 0.69 (parts of the height), `soft` 0.07, `rough` 0.012, `below` 1 (0 lets the picture come back under it). A shot's own `band` replaces the whole one. `null` takes it away |
| `grade` | the look's | leave it to the look. `ink` black brush edges 0 to 1, `vignette` dark corners 0.34, `bloom` glow round bright things 0.30, `bloom_at` how bright a thing must be to glow 168, `contrast` 1.07, `saturation` 1.06, `lift` the colour of black, `grain` 3.2, `gain` 1 |
| `dust`, `mist`, `beams`, `flying`, `flames`, `glows` | the look's `dust` | the living things below, laid over all the plates. `dust` is one `{ }`, the others are lists `[{ }]` |

`roomy`, `sky` and a flying thing's `fixed` belong to older films drawn in 3D. Leave them out.

### A picture in `plates`

The first picture in the list is the ground of the shot. All the others are fitted to its size, and cut-out figures are lifted off it. So a whole painting comes first.

| Key | Left out | What it does |
|---|---|---|
| `file` | | `art/plates/NAME.jpg`, or `art/layers/NAME.png` |
| `part` | | the figure's name. Two plates with one `part` are two poses of one person |
| `when`, `until` | the whole shot | the first frame it's there, and the first frame it's gone |
| `fade` | 1 | in how many frames it comes and goes. 1 is a clean cut |
| `over` | none | on a later pose: in how many frames the figure gets there through drawn pictures. It's whole that many frames after its `when`, so leave room for that |
| `on` | 2 | with `over`: how many frames each drawn picture stays. Two is how drawn films do it |
| `ease` | `soft` | with `over`: how the change runs. `line` for a walk |
| `lift` | 8 | with `over`, for cut-out layers only: how different a spot must be to belong to the figure. Lower it when parts are missing, raise it when wall comes along |
| `past` | no | `{"sides": "b", "soft": 0.07}`: the picture runs out into the page at these sides, `l r t b`. `true` is all four |
| `stir` | none | a list of soft spots that move, see below |
| `go` | none | the whole layer moves once: rows of `when`, `shift` `[across, down]` in parts of the picture, `size` (1 is as painted), `turn`, `ease` |
| `bob` | none | the rise and fall of a walk: `{"high": 0.004, "every": 24}`. `every` is two steps |
| `sway` | none | a slow turn to and fro: `{"turn": 0.4, "shift": 0, "every": 80}` |
| `breathe` | none | a slow swell of the whole layer: `{"size": 0.006, "every": 84}` |
| `about` | `[0.5, 1]` | the spot a layer turns and grows about, and stands on. For a figure: between the feet |
| `deep` | 0 | how near a layer is. 0 is the far wall, 1 is right in front of the camera |
| `planted` | no | `true` keeps the `about` spot on its place on the ground while the camera moves |
| `shadow` | none | cut-out layers only: `{"to": [0.5, 0.45], "dark": 0.5, "soft": 10}`. `to` is how far right and how far down the shadow of a point falls for every unit it stands above the feet. `base` is the line of the feet when it isn't the lowest thing. A list makes two: a long one, and a short dark one under the feet |
| `blur` | 0 | out of focus, in pixels, or rows of `when` and `blur` to pull the focus |
| `gain` | 1 | brighter, darker or warmer (`[1.1, 1, 0.9]`), so paintings made apart belong together |
| `haze` | none | `{"colour": "#0A1222", "much": 0.25}`: night air in front of a far layer |

`bob`, `sway` and `breathe` also take `seed`, any number. Give two people different ones, or they breathe together like a choir.

### A spot in `stir`

| Key | Left out | What it does |
|---|---|---|
| `at` | | the middle of the spot, in parts of the painting |
| `reach` | 0.1 | how far it goes, as a part of the painting's width. `[0.2, 0.1]` is across, and down as a part of the height |
| `size` | 0 | 0.01 swells it by one in a hundred |
| `turn` | 0 | degrees, clockwise |
| `shift` | `[0, 0]` | in parts of the painting: 0.004 is about four pixels across |
| `every` | | swings to and fro once in that many frames |
| `go` | | moves once instead: rows of `when`, `shift`, `turn`, `size`, `ease` |
| `seed` | 0 | shifts its timing |

### Living things

Each one is a line in `plates`: `{"lamp": {"at": {"on": [0.72, 0.38]}}}`. Its place in the list says what stands in front of it. `when`, `until` and `fade` go beside the name, not inside: `{"lamp": {…}, "when": 20, "fade": 8}`. Sizes are pixels of the film when the zoom is 1, and they grow with the camera.

| Thing | Keys, with what you get when you leave them out |
|---|---|
| `fire` | a brazier, a torch, a hearth: flame, glow, light on the painting, smoke and embers in one line. `at` the foot of the fire, `size` 110 its height, `wide` 1, `power` 1, `smoke` 1 (0 is none), `embers` 14, `seed`, `keys`. The light: `gain` `[0.55, 0.30, 0.10]`, `steady` 0, `waver` 1.5 |
| `lamp` | an oil lamp or a candle: a small flame, its glow and its light. `at` the wick, `size` 34, `power`, `seed`, `keys`, `gain` `[0.50, 0.28, 0.08]`, `steady` 0, `waver` 1.2 |
| `flame` | a flame alone. `at`, `size` 120, `kind` (write it: `fire` has tongues, `flame` is a small oil flame), `wide`, `colour`, `power`, `seed`, `keys` |
| `lit` | light that falls on the painting, without a flame: a fire outside the picture, a window. `at`, `size` 600 how far it reaches, `gain`, `steady` 0, `waver` 1.5, `power`, `seed`, `keys`, `over` `true` (it also falls on the layers in front) |
| `glow` | a soft round light in the air. `at`, `size` (must be given), `colour`, `power` 0.3, `flicker` 0, `seed`, `keys` |
| `mist` | low mist, in parts of the screen's height: `from` 0.5, `full` 0.8, `to` 1.05, `thick` 0.3, `colour`, `drift` 11, `seed` |
| `beam` | a shaft of light through dusty air, on the screen: `at` where it enters, `to` where it points, `wide` 0.12, `open` 0.9, `fall` 1.1, `power` 0.3, `colour` |
| `dust` | specks in the light: `count` 60, `power` 0.5, `size` 2.6, `colour`, `wind` `[14, -5]`, `box` `[0, 0, 1, 1]`, `seed` |
| `flying` | things that fly or fall: `kind` and `at`, then the table below |

`steady` is the light a fire adds to the painting all the time. The painter has already painted that light, so it stays 0 and only the wavering is added. Raise it for a lamp that's lit during the shot. `keys` lights a thing or puts it out: `[{"when": 0, "power": 0}, {"when": 6, "power": 1.3}, {"when": 14, "power": 1}]`.

| `kind` | What it is | How many | Speed | Lives, in seconds | Size |
|---|---|---|---|---|---|
| `chips` | bits of stone or wood under a blow | 26 | 620 | 0.8 | 9 |
| `sparks` | metal on stone, a welding rod | 30 | 520 | 0.6 | 2.6 |
| `grain` | poured grain, sand, sugar | 240 | 60 | 1.5 with its fall, 0.9 | 6 |
| `puff` | dust from a footstep or a closing book | 14 | 60 | 1.3 | 60 |
| `embers` | glowing bits over a fire | 22 | 60 | 2.4 | 2.6 |
| `smoke` | smoke over a fire or a chimney | 34 | 46 | 3.4 | 52 |

More keys for `flying`: `starts` (a list of moments; left out, it starts when its line begins), `loop` (born again after so many frames, so smoke never ends), `last` (spreads one throw over so many frames), `count`, `speed`, `pull` (down is above 0, up is below), `life`, `size`, `way` (degrees: −90 up, 0 to the right, 90 down), `spread` (degrees), `wide` 8, `drift`, `floor` (the height of the ground on the screen, so chips land), `colours`, `power` (puff and smoke), `light` (chips and grain), `seed`. These sizes don't grow with the camera.

### Words in the picture

They stand in the record, not in `stand.json`: `texts` ([performance](performance.md) has the row). The stand also reads how they look: `fontSize` 46, `weight` 700, `colour` `"#FFF1D2"`, and `plate` `true`, the dark plate behind them. The text is centred in its `box` and is never made smaller to fit. One Arabic letter needs about half the `fontSize` in pixels, so 20 letters at 46 need a box 460 wide.

### What lies over what

The plates in their order. Then mist, beams, flying things, flames, glows and dust written on the shot. Then the grade with its dark corners, ink edges and grain. Then the band, the texts and the captions. So nothing you write can cover a caption.

## What the checker wants

`.\Batata.ps1 next $film` names the first thing that's missing. These are the codes of this stage.

| Code | What it asks | How to fix it, and why |
|---|---|---|
| D0 | there's a cast | Fill `cast`. If nobody appears in the film, say so in `exceptions`. That skips the whole draw check, so do the eight checks with extra care |
| D1 | each person has `who`, `only_his` and one real reference, and no two are alike | Change age, weight, height or hair. Twins confuse a viewer at once |
| D2 | the plan: every shot has a planned picture, every painting in use is in the plan, every `ask` is written in full, `proofs.animatic` and `animatic` are filled | Pictures asked for one at a time don't match. A plan is how a film gets one place and one light |
| D3 | every shot has a painting, every file is there, and every painting is exactly as it arrived | Bring it in with `inbox take`. A painting that was changed by hand has lost its proof of where it came from |
| D4 | three things move besides the camera, and a figure is one of them when somebody is in the shot | A fire counts as two, its flame and its light. So does a lamp. Dust, mist, a beam and each flying kind count as one. Add a pose or a `stir` |
| D5 | somebody who is on screen longer than 1.2 seconds, with no `hold`, really does something | Paint the second pose, or give a `stir` or the layer a `go`. Breathing alone isn't acting |
| D6 | a fresh critic filled the card for exactly these paintings | No exception is possible. Run `stand card` again after every new painting |
| M3, M2 | a cut-out figure doesn't slide on its ground | Declare a contact between `SHOT.PART` and `SHOT.PART.ground`, as in the example above, and run `stand anchors`. Leave out frames in which it walks or sways sideways. A film of whole paintings has no layer that could slide, and says so once |
| M1, A1, A2 | three moving tests with a fresh reader, and rights for every file | [Review and learning](../stages/review-and-learning.md) |

The exception for a film of whole paintings, in the record:

```json
{"exceptions": [{"check": "M3", "reason": "Every shot is made of whole paintings, so there is no separate layer that could slide on its ground"}]}
```

## When it looks wrong

| You see | Why | Do this |
|---|---|---|
| Two flames, one over the other | The painter painted a flame, and the stand's flame lies beside it or is smaller | Read the wick off the grid, put `on` exactly there, and make `size` as high as the painted flame. A flame that takes 0.03 of the painting's height is 0.03 × 1920 = 58 |
| A flame that floats on a wall | The spot was guessed, or `on` was left out, so it doesn't move with the painting | Fire only where a lamp, a torch or a fire basket is painted |
| A smear between two poses | A hand or a head travels too far in one change | `over` 6 to 8, or paint the moment in the middle |
| Two half-transparent people at once | The poses fade into each other | Run `stand between`. Without `over`, leave `fade` out: a clean cut is better than a ghost |
| Feet that slide on the ground | A near layer moves more than the wall behind it | `"planted": true` with `about` between the feet |
| A face that swims like rubber | A `stir` spot that's too strong, or lies on the face | Middle of the spot on the chest, `size` 0.01, `reach` 0.2 |
| The whole crowd breathes together | One rhythm for all | Different `every` and `seed` for each |
| A caption on a face or on hands | The painting stands in the middle of the frame | Do the framing arithmetic, for the start and for the end of the move |
| Long stripes at an edge | The window runs past the painting | `past` with that side, or less `at` |
| White corners, a pale border, a torn page | The painter thought of paper | Ask again and say it: the edges fall into black ink, no white corners. `ink` 1 hides a thin border, not a corner |
| The picture is soft | More than 1.2 zoom in all | Ask for a closer painting |
| The view jumps in the first frame | `at` or `zoom` is missing in the first row of `move` | Write both in the first row |
| The man grows or shifts when the pose changes | The second painting has another camera | Lay both on one sheet with `--grid`. Ask again: exactly the same camera, the same people in the same places |
| Arabic letters stand apart or run the wrong way | Something other than this computer's stand set the text | Make every frame with words with `stand` here. Never type Arabic on a picture with another tool |
| A pale page glows like fog | The glow starts at a brightness the paper already has | `"grade": {"bloom_at": 235}` |
| The text runs out of its plate | It's longer than its box | A wider `box`, a smaller `fontSize`, or fewer words |

Next: [how a painted shot lives](motion.md).
