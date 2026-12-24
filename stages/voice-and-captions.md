# Voice, captions and sound

## Record

The channel's voice is always Charon in Egyptian Arabic. Use the approved local Charon route and keep its pronunciation and delivery consistent across the whole film. Before any remote request, check that the current record or owner authorizes the spend and that the route's cost or free allowance is known. A general instruction to use Charon does not remove a no-spend limit. Direct it. A flat read usually has a flat instruction behind it. Write `voice.read` the way you'd talk to an actor:

> احكيها لصاحبك على القهوة بالليل، بصوت واطي ومن غير حماس مذيعين. هدّي قبل آخر جملة، وخد نفس قبل آخر كلمة.

Record the whole script in one go, three times, and keep the take that sounds like somebody remembering. A long film is recorded chapter by chapter, all in one session with the same settings, one file for each chapter. Check names, numbers and foreign words by ear. Leave the chosen file untouched. The record holds its fingerprint, so a new file means new word times.

Plan at least one real silence and say why it's there. The checker flags any gap over 1.2 seconds that has no reason.

Leave at least half a second before the like line, because Facebook's version of the film ends there. If the voice runs straight into it, add the quiet to the file before you time the words.

```json
{"pauses": [{"after": "w88", "why": "he hears the key turn"}]}
```

## Time the words

Run your aligner on that exact file, then `words FOLDER ALIGN.json`. The tool lays the heard times over the script, builds the captions and marks every word the aligner missed. Listen to those and correct them in `words.json`. Never type a word time from imagination.

Work at 24 frames a second unless the brief says otherwise. Both released films are 24, drawn poses gain nothing from 30, and 30 costs a quarter more frames to draw and render.

Every other time hangs on a word: `w12`, `w12.out`, `w12+4`, or a cue you've named in `cues`. The start frame is included and the end frame isn't. `frames` turns all of it into `timeline.json`, and that's the only clock the renderer reads.

## Captions

For a reel:

- One block, centred, right to left, inside x 192 to 888 and y 1040 to 1248.
- 64 px, heavy weight, dark outline, two lines at most. That's room for five words or 34 characters, whichever comes first.
- Every word holds its place from the caption's first frame and shows up when it's spoken. Nothing reflows.
- Colour one word per caption at most (`key`): the one the sentence is about.
- The tool breaks at the sense and never across a sentence. Change a break by editing `g`.
- The answer starts a new caption at the reveal.
- `frames` also writes `captions.srt` from the same record. Upload it where the platform takes a subtitle file, and leave it switched off over burned-in captions.

A long film has no captions in the picture. The tool groups its words into full subtitle lines of up to 76 characters, and `frames` writes one file for the whole film.

The box comes from the clear areas in Meta's and Google's guides for vertical ads. Neither publishes one for ordinary posts, so look at a private upload on your own phone and adjust it once.

## Sound

No music, ever. Use [sound effects](../skills/sound-effects.md) to plan cues, clear each recording and check the mix.

| `job` | What it does | How much |
|---|---|---|
| `space` | Tells us where we are: a stairwell, a night street, rain on tin | One quiet bed per place |
| `contact` | Makes a touch real: a key, paper, a latch, a coin | Only where we see the touch, on its exact frame |
| `turn` | Marks the moment things change, often by stopping everything | Once |

```json
{"sounds": [{"asset": "key-turn", "at": "w31-2", "job": "contact"}]}
```

Recording our own is best. A phone in a quiet kitchen gives the channel a library it owns: paper folded and torn, a key, a latch, a drawer, a match, a spoon in a glass, steps on tile and sand, cloth, a coin, a suitcase, a tin lid, a pencil, a chair. Note the date and the device as evidence and use the licence `own`. Otherwise use CC0 or public-domain sounds and save the page that says so. Good places to look: Freesound with the licence filter set to Creative Commons 0, the CC0 section of OpenGameArt, Kenney's audio packs, and Wikimedia Commons files marked public domain or CC0. Read the licence on the sound's own page every time. Leave the BBC sound effects archive alone: its free licence covers personal, educational and research use, and a channel that earns is none of those.

Keep sounds under the voice. If one hides a consonant on a phone speaker, turn it down. Aim for −14 LUFS, one either way, with peaks under −1 dBTP at 48 kHz. YouTube turns louder files down and leaves quieter ones quiet. `review` measures both on the finished file. Mixing must never change the script, the words or the cuts.

## Artwork tools

The approved drawing desk and Museum treatment are the source of the film's artwork. Cloudflare image generation is optional for a specific background or texture when it can be separated into layers and inspected against the palette and shot plan. It must not generate or stand in for identifiable people, the motorcycle, or a finished scene. Check the local Cloudflare plan and daily allowance before requesting anything; record the saved image's provenance and rights metadata. Do not make a request when the budget is unknown or the current brief says no spending. Krita is available for hand painting or small corrections to drawings made by the desk. Keep the layered source, export a new version, and use `studio.py seal` so the edit is fingerprinted and reviewed. Never paint over a pose or contact problem to conceal it; fix the shot recipe first.
