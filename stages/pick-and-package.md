# Pick the story and package it

Decide what a stranger will see before anybody writes a script. If the first frame, the cover and the title don't make them want this story, a better script won't save it.

Every story starts as a reel. A long film comes later, and only if the reel earned it: [plan.md](../long/plan.md) says how to tell.

## Find leads

Look for one person, one decision and one thing you can draw. Good ground in Egypt:

- letters, telegrams and cassettes sent home from abroad
- stations, trains and lost luggage
- weddings that went wrong
- stamps, signatures and people declared dead on paper
- hoaxes, impersonators and small cons where nobody got hurt
- closed cases from the old papers: a plan with one hole in it, a long chase, a forger undone by one detail
- neighbours, landlords and the flat nobody opened
- trades that have disappeared
- the first time something arrived: a lift, a telephone, a television

Look in newspapers and magazines of the time, court reports, memoirs and digitised archives. A story that only lives on social media is a lead. It isn't a source.

Use [scout](../skills/scout.md) to go from six leads to three, then to one. Drop leads about a harmed child, a live case or a private person who may still be alive and never spoke publicly. Drop a story whose best moment is violence. Write the two losers and why they lost in `pick.instead_of`. If the owner supplied the story, add an exception for P10 that says so. A supplied story still needs a score and a risk check.

## Score it

| | 0 | 1 | 2 |
|---|---|---|---|
| `retell` | Needs background first | Takes two breaths | A friend could repeat it at dinner |
| `feeling` | "Interesting" | You feel something once | You can name the feeling, and so could your mother |
| `picture` | People talking | One strong image | The key moment is clear with the sound off |
| `proof` | Rumour | One solid source | A primary document, or two sources that didn't copy each other |
| `safe` | Graphic, a child harmed, a live case | Needs careful wording and owner review | No identified safety concern in the material reviewed |

Seven out of ten passes, with no zero in `proof` or `safe`. Score the losers as well. If all three come out equal, you're being polite. Put the winner in `pick.retell` in 25 words or fewer. Name the want, obstacle, cost and feeling.

## Why would anyone send it?

Name the person they'd send it to, and pick one reason:

- «ده إنت بالظبط»: it's somebody they know
- «فاكر؟»: it brings back a time they shared
- «مش هتصدق»: they need somebody else to see it too
- «شوف الناس»: it restores a little faith
- «خد بالك»: it protects somebody

## Package it

| | Rule |
|---|---|
| First frame | Somebody in the middle of doing something. Clear at thumbnail size, with no title over it |
| Cover | Five words or fewer, asking what the film answers |
| Title | The odd thing, stated plainly. Under 45 characters, because feeds cut long ones |
| Description | Two plain sentences saying who and where. No links and no «تابعونا» |
| Tags | Three to five words somebody would really search for |
| First comment | One question about a choice somebody in the story made. Two sensible people would answer it differently |

«إنت كنت هتقولها؟» is a question. «منشن صاحبك» is bait, and the checker refuses it. Keep links out of every public field, even links to our own videos. Save the comment as a draft; posting it needs permission.

These titles are invented. Use the shape, never the story.

| Weak | Stronger |
|---|---|
| قصة غريبة من الستينات | دفع الإيجار عشرين سنة وما فتحش الباب |
| أغرب لص في تاريخ مصر | الحرامي اللي غسل المواعين |
| لن تصدق ماذا كتب الشهود | تلات شهود بخط واحد |

Write five. Show each one with the cover to a fresh context that knows nothing about the film. Ask what it's about and how it ends. Drop any title where they guess the ending or expect a different film.

## Don't make the last film again

`pattern` records how the film works. The checker compares it with the last films of the same format in `ledger.json`. It refuses three matches out of four with either of the last two, and a third film in a row with the same shape, opening, turn or ending.

Set `pick.crime` to true or false. Check the release history yourself. No third crime reel, even if its pattern passes.

| `shape` | What drives it |
|---|---|
| `mistake` | Somebody gets one small thing wrong and has to live with it |
| `strange-request` | Somebody asks for something nobody asks for |
| `knew-all-along` | The person being fooled isn't |
| `came-back` | Something returns after everyone gave up on it |
| `long-promise` | A promise kept far past the point of sense |
| `wrong-name` | The wrong person gets the letter, the blame or the reward |
| `small-thing` | An object worth nothing decides everything |
| `two-versions` | Two people remember it differently, and both have a reason |
| `perfect-plan` | Somebody plans everything, and one thing wasn't in the plan |
| `closing-in` | One is looking and one is hiding, and the gap keeps shrinking |
| `deadline` | It has to be done before a set hour, and the hour keeps coming |

The last three run on suspense. [story.md](story.md) has a section on writing them.

- `opening`: what we meet first. `act`, `object`, `line`, `place` or `sound`
- `turn`: what carries the change. `face`, `object`, `place`, `document` or `time`
- `ending`: what we leave on. `consequence`, `irony`, `object`, `gesture`, `silence` or `name`

Choose one [painted look](../direction/looks.md) for `treatment`. Name the shot it makes possible in `treatment_why`. Confirm the choice at the board stage and use the same key in `pictures.json` and `stand.json`.

## Mark the risks

Set all five `pick.risk` flags to true or false: a minor, a living private person, an open case, a public figure, a medical claim. One true answer means stop. Record the owner's actual decision in `pick.risk.owner_decision` and follow it. A score can't clear a risk. The [four stops and HOLD](../WORKFLOW.md#the-four-stops-and-hold) apply throughout.
