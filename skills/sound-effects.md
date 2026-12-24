---
name: batata-sound-effects
description: Plans and checks sound effects for Batata Stories reels and chapters. Use when spotting contact, ambience and silence, clearing recordings, or auditioning a mix before a proof or cut.
---

# Sound effects for the current cut

Work from the current record, its selected narration and its `timeline.json`. Keep the original take, recordings, evidence and auditions private. No music or new spend.

1. Mark each sound's purpose. Use `space` for a quiet place, `contact` for a visible touch and `turn` once for the change. Preserve room for breaths. For a silent turn, end the preceding beds at the cue and note the gap. A silent file on top of a playing bed cannot mute it.
2. Check the local library first. Use `own` with recording date and device, `cc0` or `public-domain` with the exact recording's licence page saved. Reject unidentified material, music in the background and unclear commercial rights. If something is missing, list it privately as pending. Never claim it was heard or cleared.
3. Trim a copy to its audible start and planned end. Keep the source. Put the edit inside the story, hash that file with `hash FILE` and record its `id`, relative `file`, `sha256`, `licence`, `evidence` and `commercial: true` in `assets`. Use one row per distinct edit. Repeated plays can share an asset.
4. Put each play in `sounds` using its asset ID and a word or named cue. For a latch closing at `w31-2`, use `{"asset":"latch","job":"contact","at":"w31-2","db":-12}`. Run `frames` again. Check the impact against the drawing at 24 fps. Trim lead-in if the strike is late. Recheck after any voice or picture change.
5. Run `mix FOLDER audition-01.wav`, then `mix FOLDER audition-02.wav --fx-db -2` to compare. Carry the chosen offset into `proof` and `render`. Listen under the words and on a phone. If one consonant disappears, lower that effect. Keep intentional quiet clear of tails.
6. Measure the encoded result with `review`: 48 kHz, −14 LUFS ±1, true peak below −1 dBTP. Check the shorter version's final sound as well. A changed mix needs a new file and fresh review.

Return a cue list with shot, word cue, resolved frame if known, job, asset, rights evidence, level and outstanding edits. Report measurements and listening observations separately. Leave frames empty until the actual take is timed.
