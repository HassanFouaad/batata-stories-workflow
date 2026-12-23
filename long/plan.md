# Plan and write a long film

8 to 13 minutes, 1920 × 1080, five to eight chapters. Same storyteller, same drawings and same honesty as the reels. This page covers what's different.

Every example here is invented. Use the shape, never the story.

## Does this story deserve ten minutes?

Most don't. A reel earns a long film when people ask for more and the story has all three of these:

- **A second version.** Somebody tells it differently.
- **An after.** Something happened to these people later that changes how we see it.
- **Paper.** Letters, court files, maps or headlines we can show being handled.

Name the reel and what people asked in `pick.from_reel`. Write at least two questions it couldn't answer in `pick.reel_left_out`. When three comments ask the same thing, you've found the film. If all you can add is detail, leave it as a reel.

## Sell it before you write it

People choose a long film from a small picture and a line of text. Make three pairs. YouTube can show all three to different people and keep the one that holds them longest, but only if they're three different ideas.

| The idea | Title | Cover text |
|---|---|---|
| The question | مين اللي كان بيدفع الإيجار؟ | عشرين سنة إيجار |
| The object | المفتاح اللي محدش استخدمه | مفتاح مين؟ |
| The person | الراجل اللي خاف من شقته | خاف من إيه؟ |

The cover text never repeats the title. The picture shows one face, hand or object, big enough to read on a phone.

```json
{"pick": {"from_reel": "empty-flat: people kept asking who had the key", "reel_left_out": ["who had the key?", "what did his daughter find?"], "crime": false},
 "package": {"tests": [{"title": "مين اللي كان بيدفع الإيجار؟", "cover_text": "عشرين سنة إيجار"}]}}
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

`title` is what YouTube shows in the chapter list, so it can't give the answer away.

**Test it.** Read only `question` and `opens_next` aloud, in order. A stranger should want the last one. If you can lift a chapter out and nobody misses it, lift it out.

## Write it

Use [story.md](../stages/story.md) for the voice, the sources and the Egyptian. A film this long needs about 1,100 to 1,700 words, 180 to 260 in each chapter. What changes:

- **Breathe.** Once a chapter, stop talking for two or three seconds and let the picture carry it.
- **Say where we are.** After a heavy stretch, one short line: «كده إحنا عارفين حاجتين. وناقصنا واحدة.»
- **Something new every 15 to 20 seconds.** The checker compares `adds` across all the chapters, so nothing gets told twice.
- **Introduce people by what they do.** Never with a list of facts.
- **Never read a document out.** Show it, and say what it changes.
- **End on something open.** Every chapter does, except the last.
- **Let him have an opinion.** Three to eight `insight` lines in the whole film. The story's last words are his. The like line follows them, once, at the end of the last chapter.

Ten minutes of claims needs at least four sources, one of them a primary document. The other side gets its own sources and its best argument. Be as careful with the dead as you'd be if they could answer.

Give each chapter its own `answer_terms` and `reveal_line`. The film's `answer_terms` stay out of every chapter before the answer, and out of the titles.
