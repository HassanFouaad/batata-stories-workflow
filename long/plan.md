# Plan and write a long film

8 to 13 minutes, 1920 × 1080 at 24 fps, five to eight chapters. Same storyteller, painted pictures and standards of proof as the reels. Check the [wide picture requirements](picture.md#the-frame) before committing to a production schedule.

Every example here is invented. Use the shape, never the story.

## Does this story deserve ten minutes?

Most don't. A reel earns a long film when people ask for more and the story has all three of these:

- **A second version.** Somebody tells it differently.
- **An after.** Something happened to these people later that changes how we see it.
- **Paper.** Letters, court files, maps or headlines we can show being handled.

Look at real responses to the released reel. Three people asking the same thing is a strong lead. Check all three ingredients above before proposing a film. If you're guessing what people would ask, or all you can add is detail, leave it as a reel.

Only once it's earned, start the film with `new FOLDER ID --long` and run `next FOLDER`. Name the reel and what people actually asked in `pick.from_reel`, without audience identifiers. Write at least two questions the reel couldn't answer in `pick.reel_left_out`. Keep the evidence privately. Do the [pick and risk checks](../stages/pick-and-package.md) for this film. No approval travels from the reel.

Choose one [painted look](../direction/looks.md) for the entire film. Write its key in `film.json` as `treatment`, replacing any template placeholder. In `treatment_why` name the shot that needs it. Describe the cast once and keep it across the chapters.

## Sell it before you write it

People choose a long film from a small picture and a line of text. Write three distinct title and cover pairs in `package.tests`. Compare the three privately at thumbnail size. A live test needs its own permission and a check that the account offers it.

| The idea | Title | Cover text |
|---|---|---|
| The question | مين اللي كان بيدفع الإيجار؟ | عشرين سنة إيجار |
| The object | المفتاح اللي محدش استخدمه | مفتاح مين؟ |
| The person | الراجل اللي خاف من شقته | خاف من إيه؟ |

The cover text never repeats the title. Keep each title within 60 characters and the cover within five words. Show one face, hand or object, big enough to read on a phone. No links or answers in any version.

```json
{"pick": {"from_reel": "empty-flat: people kept asking who had the key", "reel_left_out": ["who had the key?", "what did his daughter find?"], "crime": false},
 "package": {"tests": [{"title": "مين اللي كان بيدفع الإيجار؟", "cover_text": "عشرين سنة إيجار"},
                       {"title": "المفتاح اللي محدش استخدمه", "cover_text": "مفتاح مين؟"},
                       {"title": "الراجل اللي خاف من شقته", "cover_text": "خاف من إيه؟"}]}}
```

## Build the rope

One big question holds the film up. Each chapter opens a smaller question and answers it, and the answer makes the next chapter necessary.

| `role` | Where | Its job |
|---|---|---|
| `opening` | First | The strongest moment, what's odd about it, and by 0:30 one line that promises what the film will answer (`promise_line`) |
| `build` | | Who they were, what they wanted, how it started to go wrong |
| `reversal` | Once, 35 to 70 percent of the way in | Something we believed turns out to be false |
| `other-side` | After we've picked a side | The other person's version, told so fairly that they'd nod |
| `answer` | Last, or the one before | The big question answered, and what it cost |
| `after` | Last, if it's needed | What became of them |

```json
{"chapters": [{"id": "c1", "role": "opening", "title": "الشقة اللي ورا الباب", "question": "why pay for a flat you never enter?",
               "answer": "somebody else had the key", "opens_next": "then who was it?"}]}
```

Use `c1`, `c2` and so on, matching the folders. The public `title` goes into the chapter list: at most 40 characters, no links, no answer. Put the ID of the line that makes the promise in `film.json` as `promise_line`. Check the last word of that line finishes by 0:30 in the real recording of `c1`.

**Test it.** Read only `question` and `opens_next` aloud, in order. A stranger should want the last one. If you can lift a chapter out and nobody misses it, lift it out.

## Write it

Use [story.md](../stages/story.md) for the voice, the sources and the Egyptian. A film this long needs about 1,100 to 1,700 words, 180 to 260 in each chapter. What changes:

- **Breathe.** Once a chapter, stop talking for two or three seconds and let the picture carry it. Explain pauses over 2.5 seconds in the chapter's `pauses`.
- **Say where we are.** After a heavy stretch, one short line: «كده إحنا عارفين حاجتين. وناقصنا واحدة.»
- **Something new every 15 to 20 seconds.** Check `adds` for repetitions across the chapters. Give the viewer at least two distinct hopes or fears per chapter and six across the whole film.
- **Introduce people by what they do.** Never with a list of facts.
- **Never read a document out.** Show it, and say what it changes.
- **End on something open.** Every chapter does, except the last.
- **Let him have an opinion.** Three to eight `insight` lines in the whole film, at most two per chapter. The story's last words are his. The like line follows them, once, in its own last shot at the end of the last chapter.

Ten minutes of claims needs at least four distinct sources, one of them a primary document. The other side gets its own sources and its best argument. Be as careful with the dead as you'd be if they could answer. Keep the claims in `film.json` or point `claims` at a shared list. A reel's research opt-out never carries over. Check sources yourself with [source-check](../skills/source-check.md), then review spoken lines with [egyptian-ear](../skills/egyptian-ear.md). Keep both records.

Give each chapter its own `answer_terms` and `reveal_line`. The film's `answer_terms` stay out of every chapter before the answer, and out of the titles.
