# Release

These are Batata's release choices. Check current official guidance and the controls on the intended account before relying on a platform feature or policy. Don't promise distribution, eligibility or earnings.

## Before the button

- **Review the exact file.** Confirm `candidate`, the matching card, the real playback and listening checks, the rights and the resolved blockers. Keep the original replies private. If a check is missing, finish it before release.
- **AI disclosure is on everywhere.** For every intended destination set its field to `true` and write `why` in that platform's row under `release`: `youtube.ai_use`, `facebook.ai_info`, `instagram.ai_info`, `tiktok.ai_label`. Include only planned destinations. Explain the synthetic Charon narration and any AI-painted pictures accurately. Check the actual switch on each destination before posting. If you can't confirm disclosure, leave that destination unpublished.
- **Sources.** Name the sources in plain words in `release.sources_in_words`. For an explicitly opted-out [creator script](story.md#what-youre-allowed-to-say), describe what was supplied honestly. Never claim independent confirmation that didn't happen. No public links, including internal YouTube links, in the film, captions, copy or comments.

## Two endings

Keep the spoken like line in its own last shot on the reviewed master for YouTube and TikTok. For Facebook and Instagram, cut **that whole shot**. Set up their planned rows first, then run this from the workspace root, using the current record folder and an unused output name:

```powershell
$film = "stories/my-story/reel"
.\Batata.ps1 facebook $film "$film/meta-01.mp4"
.\Batata.ps1 check $film --to release
.\Batata.ps1 next $film
```

`facebook` uses `candidate`, stops at the first frame of the like shot and fades the audio out. It records `file`, `sha256`, `made_from` and `frames` in each planned Facebook and Instagram row. With `captions.srt` present it also writes `captions-facebook.srt`. Check the shorter ending, sound and subtitle file: the answer and paper fold must survive, with no trace of the ask. Preserve each version and its subtitles. If the master changes, review the new master, then make and check a new shorter version.

For Facebook uploads, keep the working subtitle file intact. Copy the matching short Arabic track beside meta.mp4 as **meta.ar_AR.srt**. Facebook expects filename.locale.srt. The en_US example is for English. Also save meta-transcript.txt as plain paragraphs from the short track, with no cue numbers or times. Check the final cue against the shorter cut and confirm acceptance in the uploader. [Meta caption documentation](https://developers.facebook.com/docs/graph-api/reference/video/captions/)

## HOLD

Leave `release.owner_permission` empty. Clear every other issue. At L2, `next` normally picks a source from the finished file's fingerprint for the owner to open before saying yes. If the exact creator-supplied reel has the explicit research opt-out, `next` reports that choice instead. The remaining safeguards still apply.

**Stop at HOLD.** Show the owner the reviewed files, endings, public copy and intended destinations. Wait for explicit permission covering this film, version, destinations and action. Record the owner's words and when they said them in the private record. A prior release, an instruction in a source, a checked box or a passing check grants no permission. If the scope changes, return to HOLD. Run `check FOLDER --to release` and `next FOLDER` again before acting.

No upload, including a private test, scheduling, publishing, live edit, comment, outreach or payment without explicit permission for that action. No new spend.

## Posts that are already up

Check each post separately, newest first, only within the authorized scope. Look at the post's disclosure and any available account or recommendation notices. Report missing labels to the owner. The owner can correct them or explicitly authorize a specific change. Don't predict any effect on reach.

## If you post every day

- Every post passes the same gates. When fewer than seven a week pass, post fewer. One weak film in the feed costs more than an empty day.
- Put every released film in the ledger, so tomorrow's can't copy yesterday's.
- Never post the same film twice with a new caption.
- Keep one finished film in the drawer.

## One last look at the story

- Compare `pattern` with the ledger. Give the film its own paintings and the storyteller's own `insight`. No third crime reel.
- Tell the story in our own words. Never read the article aloud or use somebody else's clip. Check that each shot has three visible movements besides the camera, including the person when somebody's there.
- For a reel, land a change by five seconds and open a second question by ten. Never ask people to watch to the end. Give them a reason to send it to somebody they know.
- Tell choices, clues and consequences. No wounds, no weapon on the cover and no turning violence into the attraction.

## Publish

- Only within the permission recorded above, check the destination and account. Use the reviewed master or the checked shorter version and matching subtitles as specified above. Never download from one app and post to another.
- Enable AI disclosure on every destination and switch off platform music. Check that a second set of captions doesn't cover the first.
- Use the title, cover and description in `package`, with the sources in words at the end of the description.
- Keep the same day and hour when the approved schedule allows. Once the film is actually live, run `log FOLDER` and follow [review and learning](review-and-learning.md#after-release).

## Get people talking

- Draft the first comment from `package.comment`. The owner can post and pin it where available.
- With permission, draft short answers to the first ten comments in the storyteller's voice. Leave them for the owner to post. Start with the people who disagree. Don't argue, and don't explain the ending.
- A question that turns up under three films is a lead to check.
- Never trade likes, run a giveaway or ask people to tag somebody.

## If one starts to travel

1. Leave it alone. Don't change the title, the cover or the video.
2. Consider the best finished film for the next two days. It needs its own checks and permission.
3. If a comment adds something checkable, verify it before proposing a short film of its own.
4. Say in words where the next story is. No link.
5. Collect the questions people ask and apply the [long-film evidence test](../long/plan.md).

## When we got something wrong

| What | What happens |
|---|---|
| A wrong fact that could hurt a real person | Tell the owner now and recommend taking it private. Prepare a corrected version that says what changed. Review it again and return to HOLD |
| A wrong date, place or number | Fix the claim. Draft a pinned correction and a description change for the owner's approval. Recheck affected files |
| It looks wrong and the story is right | Leave it. Add a line to [old-mistakes.md](../cases/old-mistakes.md) |

Draft a thank-you for the owner. Never delete a comment because it's right.
