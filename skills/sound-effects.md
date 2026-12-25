---
name: batata-sound-effects
description: Plans and checks sound effects for Batata Stories reels and chapters, from the free sound catalogue in the workflow's library. Use when spotting contact, ambience and silence, clearing recordings, setting levels, or checking a mix before a proof or cut.
---

# Sound effects

The voice carries the film. Sound makes the picture real. No music, no new spend.

**You can't hear.** An agent can place a sound to the frame and measure how loud it is. It can't know whether the sound is right. So say "not heard yet" in the review, and ask the owner to listen once, on a phone, before the film goes out. Nobody has listened to the kit either. Its notes say `heard: false`, and that stays until a person has.

## Three jobs, and nothing else

| `job` | What it does | How many |
|---|---|---|
| `contact` | something visible touches something: a key, a step, a sheet of paper, a lid | wherever the viewer looks at a touch. One good one beats five |
| `space` | where we are: a night street, a quiet room, a fire | one bed for a place, sometimes two |
| `turn` | the moment the story changes. Often the best sound here is none | once |

If a sound has none of these jobs, leave it out. A whoosh on every cut is noise.

## 1. Walk through the film

Take the board and the timed words, and write a list: shot, what touches what, on which word. Then choose one bed for each place, and decide what happens at the turn.

**Silence is a choice you make.** Let the bed end exactly on the cue where the secret comes out, leave a second of nothing, and start another bed after it. A silent file laid on top mutes nothing. The bed itself has to stop.

## 2. Take it from the kit

`library/sounds.json` lists 81 free sounds with a `job`, a length and a `use`. Search it by word before you look anywhere else. The catalogue is public; the wav files and their evidence stay on the owner's computer in `library/sounds/`, outside Git:

```powershell
.\Batata.ps1 look $film find "door|knock" flow:library/sounds.json
```

- **Places** (they loop): `room-quiet`, `street-old-city`, `night-city-far`, `night-road`, `desert-night-wind`, `crickets`, `crowd-far`, `men-murmur`, `river-water`, `rain-steady`, `wind-gusts`, `fire-basket`, `oil-lamp-flicker`, `clock-tick`, `heartbeat` and more.
- **Touches**: doors, locks, steps on stone, wood and sand, paper, coins, glasses, a chisel, a stamp, a match, a pen, water, cloth.
- **Turns**: `low-hit`, `sub-rumble`, `riser-short`, `everything-goes-quiet`, `engine-cuts-out-then-crickets`.

On the owner's computer, copy what you use into the film, with its evidence. A finished film must never change because the kit did:

```powershell
New-Item -ItemType Directory -Force "$film/sounds" | Out-Null
foreach ($s in "room-quiet", "door-knock", "low-hit", "paper-fold") { Copy-Item "workflow/library/sounds/$s.wav", "workflow/library/sounds/evidence/$s.txt" "$film/sounds/" }
```

Every sound gets one row in `assets`. The `sha256` and the `licence` stand in `sounds.json`, ready to copy:

```json
{"assets": [{"id": "door-knock", "file": "sounds/door-knock.wav", "sha256": "<copy it from sounds.json>", "licence": "cc0", "evidence": "sounds/door-knock.txt", "commercial": true}]}
```

**Not in the kit?** A person can record it on a phone in a quiet kitchen: licence `own`, with the date and the phone as evidence. Or take one from a free library, if its page says CC0 or public domain, and save that page as evidence. Never something of unknown origin, never with music behind it, never "free for private use".

## 3. Put it in

```json
{"sounds": [
  {"asset": "room-quiet", "job": "space", "at": "0", "to": "w40", "db": -14, "fade": 0.5},
  {"asset": "door-knock", "job": "contact", "at": "w12", "db": -8, "pan": 0.3},
  {"asset": "low-hit", "job": "turn", "at": "w40+6", "db": -8, "duck": 0.3},
  {"asset": "paper-fold", "job": "contact", "at": "w70", "db": -8}
]}
```

| Key | Left out | What it does |
|---|---|---|
| `asset` | | the `id` of its row in `assets`. One row there, as many plays here as you like |
| `job` | | `contact`, `space` or `turn` |
| `at` | | when it starts: a word, a cue, a frame, `w12-2` |
| `to` | its own end | when it stops. A short sound loops until then without a seam |
| `db` | −14 | how loud. Nearer to 0 is louder |
| `fade` | 0.01, or 0.25 with `to` | seconds to come and go. 0.5 to 1 for a bed. 0.05 for a bed that breaks off at the turn |
| `pan` | 0 | −1 left, 1 right. Up to 0.4, and only where the picture has it. On a phone it's hardly heard |
| `duck` | 0.55 | how far it sinks while he speaks. 0 stays, 1 disappears |

**The frame of the touch is the frame of the sound**, or one earlier. Never later. Most of the kit begins at once. In some the moment comes later, and `use` says when: the chain in `chain-slides-to-the-ground` lands after 1.2 seconds. That's 29 frames, so it starts at `w31-29` for a landing on `w31`. `riser-short` ends on its moment, so start it 55 frames before.

## 4. How loud

These are starting points. They come from measuring: the mixer sets the voice first, and the kit's sounds are 5 to 15 dB apart.

| Sound | Start with |
|---|---|
| A touch in a pause | −8 |
| A touch under a word | −12 |
| A bed: room, street, night, wind | −14. A quiet room −18 |
| The four very quiet beds: `fire-basket`, `oil-lamp-flicker`, `clock-tick`, `hazard-lights-ticking` | −7 |
| `low-hit`, `everything-goes-quiet` | −8 |
| `sub-rumble`, `heartbeat` | −14. The mixer cuts everything under 55 Hz, and a phone plays little of the rest |

If one consonant of the voice disappears, the sound is too loud. The voice always wins.

## 5. Mix and check

```powershell
.\Batata.ps1 stand $film mix
.\Batata.ps1 stand $film shot door --sound
.\Batata.ps1 look $film frames proofs/watch-door.jpg proofs/door.mp4 --every 0.0417 --from 1.2 --to 1.6 --across 8
```

`mix` writes `mix.wav` and prints the loudness: −14 LUFS, and the peak must stay below −1. `stand film` does the same by itself. The last line shows ten neighbouring frames, so you can see on which one the hand really touches the door. Compare that with `at`. Do it again after every change of voice or picture.

A chapter of a long film uses the other engine: `.\Batata.ps1 mix FOLDER mix-01.wav --fx-db -2` turns all its effects down together.

## What you report

A list: shot, word, frame, job, sound, level, rights. Then what you measured. Then, apart from it, what nobody has heard yet. Leave a frame empty until the real take is timed, and never write that a sound fits when nobody has listened.

## Add to the kit

Put the wav in `library/sounds/`, its evidence in `library/sounds/evidence/`, and one row in `library/sounds.json` with the same keys as its neighbours. The folders stay local and ignored by Git; only the catalogue row is public. Peaks −3 dB, loops −6 dB. Set `heard` to `true` only when a person has listened to it and liked it.
