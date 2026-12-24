# Draw people who hold together

Don't draw a body from memory. That's where bad hands, stiff cloth and one face on six people come from. Here Blender holds the pose, like the wooden figure on an artist's desk, and `tools/ink.py` draws over it in flat 2D. Nobody watching ever sees Blender.

You write what happens. The tools take care of the anatomy, and they tell you when a pose is impossible.

## The order of work

1. **Look.** Find a real reference for each person, garment, object and pose. Look at it, don't trace it, and note it in `refs`.
2. **Check the shelf.** `studio.py library` lists the poses, clothes, props and looks we already have. Use those first.
3. **Cast.** `studio.py cast FOLDER` draws a sheet for each person. Fix the person here, before any shot.
4. **Try.** `studio.py pose FOLDER s3 --at w12` gives one quick drawing. Change the recipe and try again until it reads.
5. **Grey version.** `studio.py rough FOLDER` cuts every shot to the recorded voice, in grey. A fresh context watches it. Finish nothing before the story reads in grey.
6. **Take.** `studio.py take FOLDER s3` makes the finished drawings and lists what's wrong with the body. A painted look draws its key frames first, has them painted, and only then draws for real: [painting](painting.md) has the steps. Fix the recipe, never the picture. Krita may be used for deliberate hand-painted finish or small cleanup after the pose and contacts pass; keep the layered source and register the exported edit with `studio.py seal`.
7. **Critic.** `studio.py sheet` and `studio.py card`, then [drawing-critic.md](../skills/drawing-critic.md) in a fresh context.

## The cast

One `cast.json` beside `claims.json`, shared by the reel and its long film. Write `"cast": "../cast.json"` in the record.

```json
{"people": [{"id": "tenant", "who": "the man who pays the rent", "only_his": "long ears and a stoop", "stoop": 6, "body": {"gender": 1, "age": 0.7, "muscle": 0.4, "weight": 0.3, "height": 0.5, "proportions": 0.55},
             "sliders": {"nose/nose-hump-incr": 0.7, "ears/ear-scale-incr": 0.7}, "hair": {"style": "cropped", "line": [1.4, 1.5]}, "beard": {"stubble": 1}, "brow": 0.0045, "wrinkles": 0.7,
             "skin": ["#B07B55", "#6A4238"], "wears": [{"use": "shirt_jeans", "colours": ["#8B8F7A", "#4E5663"]}, "shoes", "hair_short02"], "refs": [{"for": "the shirt collar", "ref": "newspaper photograph, 1962, page 4"}]}]}
```

- Two people have to differ in at least four ways: age, weight, nose, jaw, ears, hair. The checker measures it.
- Give each person one thing nobody else has, big enough to see in a black shape.
- Bodies say what happened to them. Hungry is `weight` under 0.3 and hollow cheeks. Tired is `stoop`.
- `age` runs from 0 to 1, and 0.5 is a man of twenty-five. The slider names are the file names in MPFB's `targets` folder, without `l-` or `r-`.

## The wardrobe

| For | On the shelf |
|---|---|
| Ancient Egypt | `kilt`, `long_kilt` |
| Village and city | `galabeya`, `dress`, `headscarf`, with `tarboush` and `turban` among the props |
| The last hundred years | `suit`, `shirt_jeans`, `jacket_jeans`, `tshirt_jeans`, `sweater_jeans`, `work_clothes`, `overalls`, `jacket_skirt`, `tshirt_jeans_woman`, `boots`, `shoes`, `shoes_black`, `trainers`, `fedora` |
| Hair | `hair_short01` to `hair_short04`, `hair_long01`, `hair_bob01`, `hair_bob02`, `hair_braid01`, `hair_ponytail01`, `hair_afro01`. With none of these it's painted on, cropped or `bald` |

- Kilts, robes and scarves are cloth, and the tool lets them fall. The rest is ready-made, bends with the body and costs no time.
- `colours` paints a ready-made garment, biggest part first. One colour each is enough, and the tool makes the shade. `report.json` lists the parts under `clothes`. Choose them from the film's palette, because the photo colours are only a start.
- A hat is a prop with `on`: `{"use": "tarboush", "on": "clerk.head"}`. Glasses and earrings work the same way.
- Check every garment against the year and the class of the person. A slim suit on a clerk in 1935 is wrong even when it's drawn well.
- For anything else, look in MakeHuman's packs, and take only the ones listed as CC0. The CC-BY ones need a credit line we have nowhere to put.

## The recipe for a shot

One file for each shot with somebody in it: `takes/s3.json`. `when` is a cue such as `w12+4`, or frames from the start of the shot.

```json
{"look": "pencil", "camera": [{"from": [2.5, -2.7, 1.0], "at": [0, -0.1, 0.6], "lens": 56}], "lamp": {"from": [0.75, -0.55, 0.85]},
 "props": [{"use": "floor"}, {"use": "letter", "keys": [{"at": [0.05, -0.35, 1.15], "z": [0, -0.4, 0.9]}]}],
 "people": [{"who": "tenant", "at": [0, 0], "facing": 20, "keys": [{"when": 0, "pose": "stand"}, {"when": "w12", "pose": "tired", "hands": {"R": {"hold": "letter", "at": 0.5}}, "ease": "slow_in"}]}]}
```

- People face −Y, and +X is their left. Numbers are metres on a body whose hips are 0.94 m up. The tool scales them to each person.
- `pose` comes from the library. Anything written beside it changes only that part.
- `hold` closes the hand on an object finger by finger. The object leads and the hand follows, so move the object.
- Hang everything that matters on a word.

## The place behind them

Give the shot a second recipe with nobody in it, `takes/s3-place.json`, and draw it once with `studio.py take FOLDER s3-place`. It uses the camera and the lamp of `s3`, so the floor, the walls and the light agree.

```json
{"props": [{"use": "floor"}, {"id": "back", "use": "wall_door", "keys": [{"at": [0, 1.9, 0]}]}, {"use": "bench", "keys": [{"at": [0.6, 1.5, 0]}]}, {"use": "jar", "keys": [{"at": [-1.2, 0.8, 0]}]}]}
```

- Build only what the camera sees: two walls, one opening, and three objects that belong to this person.
- Whatever he touches or passes behind goes in his own recipe, not in the place.
- A place is drawn from one spot, so the camera of that shot stays still. To push in, scale the finished layers in the edit, the people a little more than the place.
- To move the camera through a place, build it inside the take instead: a prop with `"build"` and `"set": true`, such as `{"id": "temple", "build": "temple", "options": {"steps": 2}, "set": true}`. `tools/sets.py` builds grounds, walls, gates, columns, steps, roofs and rooms from a few numbers, and they are drawn with the people in every frame.
- An object is a few boxes and tubes. A tube is a list of heights and radii, and `"curved": true` makes a jar of it.

## What a good drawing has

| | |
|---|---|
| Size | Grown people are seven to eight heads tall. The hand is as long as the face. Stand back with a long lens: a wide lens close to a body gives a big head on small legs |
| Hands | You can say what each one is doing. Nothing passes through anything |
| Weight | It sits over one foot, or on what he's leaning on. The shoulders tilt against the hips |
| Face | The eyes look at something in the scene. The brows and mouth agree with the line being spoken |
| Cloth | It hangs from the shoulders, the belt or the knee. If it could stand up without him, it's wrong |
| Lines | Thin, tinted and gone where the light hits. No black border round people. The owner asked for this |
| Light | One strong light with a direction, so every body has a lit side, a dark side and a shadow on the ground. The face is lit, or it's dark for a reason you can say aloud |
| Detail | Last, and only where we're meant to look |

## When the tool complains

| It says | Do this |
|---|---|
| can't reach | Move the hips or the object. Stretching never looks right |
| twisted, or bends at the wrist | Turn the object, then try another `elbow` direction |
| isn't really holding it | Check that the prop has a `handle`, and that `at` is on it |
| sinks into the object | Make the handle thinner, or hold it somewhere else |
| goes through the cloth | Start the shot in an easier pose, slow the move down, or choose looser cloth |
| heads tall, hand to face | Go back to the cast. Don't fix it in the shot |

Three failed tries mean the staging is wrong. Come closer, hide the contact, or cut.

## Add to the shelf

When a pose, garment or object works, put it in the film's `new.json` and run `studio.py keep FOLDER poses NAME`. It goes to `library.json` beside the ledger, and the next film starts with it. People stay in their own story.

## Set up, once for each computer

1. Blender 4.2 or later. Everything here was tested on 4.5.18 and 5.3.
2. MPFB, the free body generator, installed as an **extension**. Copied into the old add-ons folder it fails with `The "package" does not name an extension`.
3. The clothes: MakeHuman's CC0 pack called «MakeHuman system assets», unzipped into the folder that `doctor` names.
4. `python tools/studio.py doctor`. It draws one man and says what's missing.

```powershell
& "C:\Program Files\Blender Foundation\Blender 4.5\blender.exe" --command extension install-file -r user_default -e mpfb-2.0.18.zip
python -m pip install numpy opencv-python-headless
python tools\studio.py doctor
```

Next: [how things move](motion.md).
