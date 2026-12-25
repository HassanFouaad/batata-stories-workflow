# Voice, captions and sound

## Record

The channel's voice is always Charon in Egyptian Arabic, the same voice in the whole film and in every film. Leave a `voice` job ([AGENTS.md](../AGENTS.md) says where). The owner's job tray records it, because only the tray can open the keys:

```json
{"job": "voice", "record": "my-story/reel", "takes": 3}
```

It speaks `lines` from the record, in order, and writes `voice-01.wav`, `voice-02.wav` and `voice-03.wav`. Only the free allowance. When it's used up the job says so and stops: wait until tomorrow. "Use Charon" isn't a permission to pay, and not a permission to open another account.

Direct it. A flat read usually has a flat instruction behind it. Write `voice.read` the way you'd talk to an actor:

> احكيها لصاحبك على القهوة بالليل، بصوت واطي ومن غير حماس مذيعين. هدّي قبل آخر جملة، وخد نفس قبل آخر كلمة.

The job reads that line. To get three different takes, give it three directions instead: `"direction": ["…", "…", "…"]`.

Record the whole script in one go, three times, and keep the take that sounds like somebody remembering. A long film is recorded chapter by chapter, all in one session with the same settings, one file for each chapter. Leave the chosen file untouched and write its name in `voice.file`. The record holds its fingerprint, so a new file means new word times.

**You can't hear which take is good.** So do what you can. The job's result says how fast each one is (`words_a_second`): around 2.3 is a calm storyteller. Time all three, and drop one that skips a word. Take the calmest of the rest and go on. Give the owner the three files, ask which one sounds right, and ask them to listen to names, numbers and foreign words. Until somebody has listened, write «ما سمعتش» beside it.

Plan at least one real silence and say why it's there.

```json
{"pauses": [{"after": "w88", "why": "he hears the key turn"}]}
```

### Keep the narration moving

Before timing the board, check the gaps in the narration on its own. Look for repeated stops, especially in the opening, and quiet left after the last syllable. Background sounds can hide a long break in the voice. For reels, start around 0.45 to 0.70 seconds between sentences. Give a question or reveal a little more room if it helps. Keep natural breaths and the speaker's pace.

Run `check --to voice`. On a reel, V5 warns about an unexplained gap over 1 second and stops the film over 1.2 seconds. Check the waveform around the words it names. Trim unused quiet. If the pause earns its place, record the preceding word and why in `pauses`.

Keep **at least half a second** between the story and the like line. The last shot starts after that half second, before the like line is heard. Facebook and Instagram end at that cut. Leave at least half a second after the last syllable on the full version too.

Keep the original take, word times and record. Edit a new numbered WAV. Cut inside the quiet, well clear of both words, and save the exact cuts in the private story history. Re-align the edit and run `words`. For silence-only edits, compare against the original times shifted by the exact samples removed. Check that the audio of each word stayed intact. Rebuild `frames`, review the captions, shot lengths and sound cues, then remix. Have a person listen to the joins before release. Mark any unheard edit «ما سمعتش».

## Time the words

Leave an `align` job for the chosen file. A speech model on this computer finds every word of the script in the recording. The voice never leaves the computer, and 55 seconds of it take about 80 seconds:

```json
{"job": "align", "record": "my-story/reel"}
```

It writes `align-voice-01.json`. In its result it names the words it isn't sure about and every pause over 0.8 seconds. Then:

```powershell
.\Batata.ps1 words $film "$film/align-voice-01.json"
```

`words` lays the heard times over the script, builds the captions and marks every word that wasn't found. Those need an ear: somebody listens and corrects them in `words.json`. The words the aligner doubts need one too. If nobody can listen, look at the neighbours: a doubtful word between two sure ones can only be a little wrong. Say in the review which words nobody checked. Never type a word time from imagination.

Work at 24 frames a second unless the brief says otherwise. Our released films are 24, drawn poses gain nothing from 30, and 30 costs a quarter more frames to make.

Every other time hangs on a word: `w12`, `w12.out`, `w12+4`, or a cue you've named in `cues`. The start frame is included and the end frame isn't. `frames` turns all of it into `timeline.json`. It's the one clock, for the picture, the captions and the sound.

## Captions

For a reel:

- One block, centred, right to left, inside x 192 to 888 and y 1040 to 1248.
- 64 px, heavy weight, dark outline, two lines at most. That's room for five words or 34 characters, whichever comes first.
- Every word holds its place from the caption's first frame and shows up when it's spoken. Nothing reflows.
- Colour one word per caption at most (`key`): the one the sentence is about.
- The tool breaks at the sense and never across a sentence. Change a break by editing `g`.
- The answer starts a new caption at the reveal.
- The camera stand sets them, and they look the same in every look. Look closely at one caption of every film: the letters are joined and run from right to left. They once came out as single letters, back to front.
- `frames` also writes `captions.srt` from the same record. Upload it where the platform takes a subtitle file, and leave it switched off over burned-in captions.

A long film has no captions in the picture. The tool groups its words into full subtitle lines of up to 76 characters, and `frames` writes one file for the whole film.

The box comes from the clear areas in Meta's and Google's guides for vertical ads. Neither publishes one for ordinary posts, so look at a private upload on your own phone and adjust it once.

## Sound

No music, ever. [Sound effects](../skills/sound-effects.md) shows how to place them, how loud, and how to prove the rights.

| `job` | What it does | How much |
|---|---|---|
| `space` | Tells us where we are: a stairwell, a night street, rain on tin | One quiet bed per place |
| `contact` | Makes a touch real: a key, paper, a latch, a coin | Only where we see the touch, on its exact frame |
| `turn` | Marks the moment things change, often by stopping everything | Once |

```json
{"sounds": [{"asset": "key-turn", "at": "w31-2", "job": "contact"}]}
```

Take them from our own kit first: 81 free sounds catalogued in `library/sounds.json`; on the owner's computer the files and their evidence sit beside it in `library/sounds`. What the kit doesn't have, somebody can record with a phone in a quiet kitchen: paper torn, a drawer, a spoon in a glass, a tin lid, a chair. Note the date and the device as evidence and use the licence `own`. Otherwise use CC0 or public-domain sounds and save the page that says so. Good places to look: Freesound with the licence filter set to Creative Commons 0, the CC0 section of OpenGameArt, Kenney's audio packs, and Wikimedia Commons files marked public domain or CC0. Read the licence on the sound's own page every time. Leave the BBC sound effects archive alone: its free licence covers personal, educational and research use, and a channel that earns is none of those.

Keep sounds under the voice. If one hides a consonant on a phone speaker, turn it down. Aim for −14 LUFS, one either way, with peaks under −1 dBTP at 48 kHz. YouTube turns louder files down and leaves quieter ones quiet. `review` measures both on the finished file. Mixing must never change the script, the words or the cuts.
