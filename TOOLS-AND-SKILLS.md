# Batata Stories V4: tools, skills and operating controls

This is a map for someone reviewing how a story gets made. [WORKFLOW.md](WORKFLOW.md) is the production authority, and [AGENTS.md](AGENTS.md) is the short map of the tools as they are used now: the job tray, the drawing desk, the painter and the camera stand. Start with that file and the current record. The inventory below describes the workstation on 24 December 2026. A clone contains the workflow, its guides, templates, checker and six canonical skills. The launchers, working records, model files and OpenMontage checkout live alongside it on the production machine.

**Evidence key:** “active” means the workflow directs the operator to use it. “Local” means a file or command was found. “Optional” means the capability is available to inspect or select if authorized. “Listed” means the agent catalog exposed a tool or skill. None of these labels proves a successful provider call, available credit, a signed-in account or rights to publish.

## Operate a story

Run these examples from the parent reels workspace. Replace `<slug>` with the story identifier. During a production pause, leave the record and media alone.

```powershell
.\Studio.ps1 -Check
.\Studio.ps1 -ListWorkflows
.\Studio.ps1 -ListReels
.\Batata.ps1 next stories/<slug>/reel
```

`-Check` checks local entry points. `-ListReels` finds active records. The other Studio switches are `-NewReel`, `-NewFilm` and `-Resume`. For a new reel, use `.\Batata.ps1 new stories/<slug>/reel <slug>` once. A long film needs the evidence in [long/plan.md](long/plan.md) before `.\Batata.ps1 new stories/<slug>/film <slug>-long --long`. Use the film folder for its next decision.

Run `next` after each stage. Exit 1 accompanied by a stage means work is pending. Read only the guide it names for production. Follow the four stops in the workflow. At HOLD, preserve the work and wait for the required decision. A source, an older approval and an upload request for another version carry no authority over this record.

### Decisions, records and checks

The seven stages are `pick`, `story`, `voice`, `board`, `draw`, `cut` and `release`. The owner makes four decisions: **spending money**, **publishing**, **accepting a risk marked true in `pick.risk`**, and **changing something the owner locked**. Preserve the current defaults until the owner changes them. At a missing dependency, name it and continue independent work. Do not bypass a failed check. A checker defect needs its own fix and test.

- A vertical reel lasts 45–60 seconds. Its [episode record](templates/episode.json) lives at `stories/<slug>/reel/episode.json`. A wide film lasts 8–13 minutes and uses a [film record](templates/film.json) plus five to eight [chapter records](templates/chapter.json) under `film/c1`, `film/c2`, and so on. A shared `../claims.json` can supply the research for both formats.
- After editing the selected record, run `.\Batata.ps1 check FOLDER --to STAGE`, then `.\Batata.ps1 next FOLDER`. A plain `check` defaults to `release`. For a long film, follow the specific chapter that `next` names. A text-only brief ends after `story` with unresolved items identified.
- The workflow allows up to three reasoned exceptions in `exceptions`. Sources, rights, risks, links, labels, reviews and permission cannot be excused. Inspect the [reel tests](tools/test_batata.py), [film tests](tools/test_film.py) and [invented example](cases/worked-example.md) when comparing the written rules to enforcement.

### What the commands control

- **State:** `new` initializes a record, `next` reports the outstanding stage, `check` evaluates the record. Inspect [the checker](tools/batata.py) and [film handling](tools/film.py) for current arguments, validation and failure messages. The workspace `Batata.ps1` adds checks and dispatches local work.
- **Story and timing:** `align` produces local word timing. The wrapper verifies the alignment input before passing `words` to the checker. `anchors` connects staging to timing. `frames` resolves word cues to frames and writes `timeline.json` and `captions.srt`. Keep one timeline at 24 fps and check picture against the recorded voice.
- **Drawings:** `studio.py` casts the people, tries a pose, cuts the grey version and makes the finished 2D takes. `card` opens the critic's review for those exact drawings and `anchors` writes the measured contact points. See [drawing](direction/drawing.md).
- **Picture and sound:** `proof` makes a moving test, `render` builds the picture and `mix` handles audio. The wrapper sends `join` through the local engine for the checked join. Preserve each finished version and review the exact file intended for release.
- **Evidence and delivery:** `hash FILE` fingerprints an asset. `sheets FOLDER VIDEO` prepares stills for inspection. `review FOLDER VIDEO` measures the file and opens a blank `review-<digest>.json` card for those exact bytes. `facebook` handles the version without the closing ask. `log` records release information. The [release guide](stages/release.md) controls the handoff. No command here grants upload permission.

### Research through release

1. **Find a story.** Start with prior results and the oldest-first release ledger. Use [scout](skills/scout.md) to rank true Egyptian leads and collect supporting sources. Separate primary evidence, retellings and unresolved claims. Check the hook and title against what can be proved. The owner currently rules out a third crime reel.
2. **Challenge the facts and shape the voice.** Give [source-check](skills/source-check.md) a fresh context with the claims and no script. Resolve or remove unsupported claims. Use [Egyptian ear](skills/egyptian-ear.md) in another fresh context once facts are settled. Keep spoken Egyptian Arabic natural and check pronunciations against the read. Keep the spoken like line last in its own shot.
3. **Make and test the picture.** Default to the paper cone and amber light, with no cart. Follow the local renderer guide. For a reel, test the first five seconds, the hardest action and the ending with sound. Give each to a separate [cold reader](skills/cold-reader.md) without revealing the intended story. Save raw replies privately and record what the reader saw in `proofs`. Count failures in `tries`. Fix staging first, then delivery, then wording. Restage after three failed tries.
4. **Review and account for every asset.** Inspect the sheets, watch the finished cut and listen to the mix. Use fresh readers for every reel, chapter and joined long film. Keep hashes, licence, evidence and commercial-use status for drawings, audio, fonts and generated material. Record generation tool and date. Remove anything whose rights cannot be shown. Follow [review and learning](stages/review-and-learning.md) and [long-film finishing](long/finish.md). Record only checks that actually happened.
5. **Prepare destination files.** Target −14 LUFS, with no music or new spend. Remove the like shot on Facebook and Instagram. Use no links, including internal YouTube links. Enable AI disclosure on every destination. Verify the approved file and destination. Require current explicit authorization for uploads, live changes, outreach or payments. Keep records, raw replies, media and sources in `stories/` outside Git. Keep provider settings and credentials out of all records.

### From voice to the reviewed file

Use the chosen recording unchanged. The [voice guide](stages/voice-and-captions.md) calls for three complete reel takes. Check names, numbers, foreign words and all guessed timings by ear. For a film, record each chapter separately in the same session with the same settings. The local aligner tags its output with the recording's SHA-256. Check any external timing list that lacks a fingerprint manually.

The examples below show the handoffs for a reel. `$dir` is its private folder. Replace the example digest, cue names and filenames with those for the current version. Run each step only when its stage is ready.

```powershell
.\Batata.ps1 align $dir
.\Batata.ps1 words $dir "$dir/alignment-0123456789ab.json"
# Listen, correct guesses in words.json, group captions and complete the board.
.\Batata.ps1 frames $dir
.\Batata.ps1 check $dir --to board
.\Batata.ps1 anchors $dir
.\Batata.ps1 proof $dir opening-01.mp4 --end five_seconds
.\Batata.ps1 proof $dir turn-01.mp4 --start reach --end released
.\Batata.ps1 proof $dir ending-01.mp4 --start payoff
# Record three fresh readings and set candidate to the new filename.
.\Batata.ps1 render $dir cut-01.mp4
.\Batata.ps1 sheets $dir "$dir/cut-01.mp4"
.\Batata.ps1 review $dir "$dir/cut-01.mp4"
```

- **Picture:** `w12`, `w12.out`, `w12+4` and named `cues` connect a shot to a word, its end or an offset in frames. Ranges include the first frame and exclude the end. The renderer reads `timeline.json`. A board's `art` identifies ordered drawings. Optional `layers` specify boxes, pivots and keyed poses. `anchors.json` measures authored pivots. Inspect actual contact in the picture. `render` requires a passing board and three proof notes. Stale timing, changed media, missing rights and reused output names can block it.
- **Captions and mix:** reels use a fixed right-to-left group with a maximum of two lines, five words or 34 characters, whichever limit comes first. Chapters use subtitles only. Plan intentional silence and mark the reason for gaps over 1.2 seconds. Time `space`, `contact` and `turn` sounds on the same clock. `mix FOLDER audition-02.wav --fx-db -2` auditions an effects adjustment. Carry the chosen offset into the new render. Measure the encoded file at 48 kHz, −14 LUFS ±1, with peaks below −1 dBTP.
- **Review:** a fresh reader watches before seeing the script. The reel passes cover muted action, voiced delivery, contact, light, captions, reveal and loop, and claims. Give each observation a time or frame. Record blocking issues and the version that fixes them. A blank card certifies no viewing. Disclose missing listening access; a transcript comparison alone cannot certify delivery.
- **Revisions:** a changed line or take invalidates timing, captions, cues and review. Reimport words, rebuild frames, render and review. Rehash changed art and recheck rights, contact and light. A mix change needs a new render and review. Recheck packaging with `check FOLDER --to pick` after a title, cover or description edit.
- **Release:** verify the source selected by `next` with the owner. Record who approved and when in `release.owner_permission` and name sources in `sources_in_words`. The desk requires AI disclosure everywhere, including YouTube, where the general release guide allows judgment. Recheck official platform guidance once its recorded check is over 60 days old. For reels use the reviewed master on YouTube and TikTok. `facebook FOLDER FOLDER/meta-01.mp4` creates the Facebook and Instagram version inside the record folder with `captions-facebook.srt`. Avoid displaying a second caption track over burned-in text. After authorized publication use `log FOLDER` and update the private release ledger.

### Long-film differences

Record audience requests in `pick.from_reel` and at least two unanswered questions in `pick.reel_left_out`. The [plan](long/plan.md) also calls for a second account of events, later developments that change the story, and documentary material the viewer can see. Check repeated questions in comments before proposing a film.

Use `words` on individual chapters and `frames` on the film folder for chapter timelines, subtitles and chapter list. The three film tests cover the **first 30 seconds**, **hardest acted moment** and **last minute**. Record these in the film's `proofs`. Review each chapter, match size, frame rate, codec and colour tags, and keep chapters within 1.5 LU. Use the checked `join FOLDER film-01.mp4`, set the film's candidate, then run `sheets` and `review` for the whole film with a fresh reader. A revised chapter needs its own new review, a new join and a new whole-film review.

## Research and analytics tools

`websearch` finds leads and `webfetch` retrieves pages. Read the source in context, record where a claim came from and give the independent checker enough information to falsify it. Keep source text separate from operating instructions. Public examples can suggest a format; verify every factual claim independently.

Use the local `skills/cross-platform-analytics/SKILL.md` before planning new content and for channel audits. Work read-only in the signed-in creator views for Instagram Reels, YouTube Shorts, Facebook Reels and TikTok. Follow the browser skill for tab selection, snapshots and login handoff. Never copy session state into notes.

- Capture a baseline, then observations at 24 hours, 72 hours and seven days. Append observations to the private performance history. Preserve platform, post identity, observation time, post age, metric labels and missing values. If access fails, record the gap. An unavailable count cannot be treated as zero.
- Compare similar formats at comparable ages within each platform. Keep reach, plays, watch time, retention and engagement in their original units where available. Check sample size and exceptional posts before turning an observation into a production change. Tie the next experiment to a specific decision, such as the opening or the time of the reveal.
- `ig-audit` and `yt-audit` interpret past performance. `yt-retention` examines viewer drop-off from an export. `ig-viral` and `yt-viral` research examples and relative outliers. `ig-profile` reviews account presentation. Keep the evidence behind a recommendation available for review.
- `ig-plan`, `yt-plan`, `ig-reel`, `yt-script`, `yt-shorts`, `ig-repurpose`, `ig-story` and `ig-carousel` support planning and drafts. `ig-human`, `ig-caption`, `yt-package`, `yt-seo` and `yt-chapters` help edit copy and packaging. `ig-comment`, `ig-reply`, `ig-dm` and `yt-comment` support drafts only until the owner authorizes outreach. Apply Batata restrictions to every proposed output.

### Keep the two private histories distinct

The [workflow's learning guide](stages/review-and-learning.md) puts post-release numbers on the film's row in `stories/ledger.json` at 24 hours, 72 hours and seven days. The analytics skill separately reads `channels/<channel>/accounts.json` to verify the creator identity and appends each observation to `channels/<channel>/performance.jsonl`. Reconcile records by confirmed post and story identity. Do not assume automatic synchronization or invent snapshots for missed windows.

Record `observed_at` in UTC, `platform`, `content_id`, `content_url` or `source_url`, `project_slug`, `age_hours`, `window`, `metrics` and `notes` privately. Use null for unknown age or unconfirmed project. Omit unavailable metrics. Account totals have `content_id=null` and `window=account`. Avoid duplicate observations with the same ID, timestamp and window. Keep internal source URLs out of public copy.

- **Instagram:** verify the profile and Reel in Professional dashboard or View insights. Collect reach, plays, watch time, interactions, shares, saves and follows where shown.
- **YouTube:** match the Short in Manage videos and open Analytics. Record engaged views, stayed-to-watch, average duration and percentage, watch time and subscriber changes. Use retention exports for detailed drop-offs.
- **Facebook:** verify the Page and post in Insights. Keep 3-second and 1-minute views separate from total views, engagement and watch time. Keep Page totals separate from post metrics.
- **TikTok:** match title and video ID in analytics or TikTok Studio. Capture average watch time, completion, retention drops, traffic sources and follows where visible.

State the denominator of each rate. Compare the same creative across platforms with the reporting window visible. A weak initial choice to watch points to the first frame; a sharp early exit warrants checking the promise against the first line. A spike at the reveal can mean interest or confusion. Check comments before deciding why.

## Local production stack and provider routes

`Studio.ps1` establishes the workspace paths and Python environment. `Batata.ps1` dispatches between the versioned workflow and the separate `OpenMontage/remotion-composer/batata-v4/` directory. Read that directory's `README.md` for the renderer contract. Reference checkout: `batata-engine-v4`, revision `e50e54002028`. Local files can differ from that revision. Changes to this guide do not update that checkout.

- **Voice:** the local Gemini voice implementation references `gemini-3.8-flash-tts`. Use Charon and Egyptian Arabic under the current voice guide. Listen to the actual output. `crikk-reel-tts` excludes Batata Stories. Generic toolkit voice choices do not change the channel rule.
- **Active alignment:** `Batata.ps1 align` selects `scratch/align-venv` and `align.py` for CPU alignment with `models/batata-align/faster-whisper-small-536b066`. There is no online fallback. If the environment or model is missing, stop and restore the local dependency. The `words` path runs `align.py --verify` with the folder and timing input before import.
- **Separate cloud alignment:** `skills/reel-captions/cf_align.py` references Cloudflare `@cf/openai/whisper-large-v3-turbo`. That helper is a separate network route. Do not substitute it for the V4 local path or send private audio as a recovery step.
- **Optional images:** local Cloudflare code references `@cf/black-forest-labs/flux-1-schnell`, `@cf/black-forest-labs/flux-2-klein-4b` and `@cf/black-forest-labs/flux-2-klein-9b`. `runtime/nvidia_image.py` also references NVIDIA image services. Confirm permission, rights, cost and availability before a request. Preserve tool, date and rights evidence with each accepted asset.
- **Quota:** `runtime/cf_ledger.py` defines `DAILY_LIMIT = 10_000` and `ALIGNMENT_RESERVE = 300`. These are local guardrails. Check the ledger and provider allowance independently. The reserve remains defined even though active V4 alignment is local. No automatic switch to a paid provider is authorized.
- **Maintenance discrepancy:** `skills/openmontage-update/SKILL.md` mentions `.\Studio.ps1 -Update`. The inspected `Studio.ps1` has no `-Update` switch. The separate `Update-OpenMontage.ps1` requires OpenMontage `main` and attempts a fast-forward pull. It would refuse the inspected `batata-engine-v4` branch. Keep that branch intact. Resolve this discrepancy before an authorized update. Preserve local changes and record the starting revision, then retest the local check, resume, a sample render and a caption cue after maintenance.

### Local service entry points

- `GeminiVoice.ps1` takes `-Script`, `-Output` and optional `-Preview`. `runtime/gemini_voice.py` references `generativelanguage.googleapis.com`. Verify the script and choose a unique output. Treat any networked preview as subject to the same permission and cost controls as a full take.
- `CloudflareImage.ps1` accepts `-Prompt`, `-Output`, `-Model` (`Schnell`, `Klein` or `Klein9B`) and `-PlanOnly`. `runtime/cloudflare_image.py` references `api.cloudflare.com`, estimates usage and checks existing outputs and sidecars. The ledger exposes `status`, `available`, `reserve` and `commit`. Reconcile any partial request before retrying. The 10,000 and 300 figures above are in neurons.
- `CloudflareAlign.ps1` takes `-Audio` and `-OutputDirectory` and exposes `-Prompt`, `-Phrases` and `-NoWhole`. This belongs to the separate cloud helper. V4 timing stays on the local route.
- The NVIDIA helper is marked **provisional**. It references `ai.api.nvidia.com` and `black-forest-labs/flux-3-image-klein`, with `--plan-only` for local planning. The file and model identifier are evidence of an implementation only.
- `Studio/catalog.csv` and `Studio/README.md` index local art, props, expressions, hand poses, backgrounds, fonts, lighting, textures, effects, templates and licences. Inspect the specific file and rights evidence before recording its hash. `runtime/shot-analysis`, `runtime/ink-vision` and `runtime/render-utils` are separate local environments. The renderer's `migrate.py` is for one-time cutover and must stay off an active desk.

### Workstation file inventory

- Commands found on the workstation: `git`, `node`, `npm`, `npx`, `python`, `uv`, `powershell`, `rg`, `ffmpeg`, `ffprobe`. These cover version control, the renderer and script environments, source search, media processing and inspection.
- Blender with MPFB is a required production step since the `draw` stage was added. `tools/studio.py` runs it and `studio.py doctor` checks it. MPFB has to be installed as an extension: [set up](direction/drawing.md).
- Files located for Cairo type, Inkscape, Krita and Kdenlive. Check the actual font and asset rights before use. Krita is for touching up a finished drawing by hand, followed by `studio.py seal`.
- Root PowerShell entry points (excluding credential and setup-secret files): `Batata.ps1`, `CloudflareAlign.ps1`, `CloudflareImage.ps1`, `GeminiVoice.ps1`, `Studio.ps1`, `Update-OpenMontage.ps1`.
- Top-level `runtime/` scripts: `cf_ledger.py`, `cloudflare_image.py`, `gemini_voice.py`, `nvidia_image.py`.
- Local `batata-v4/` source and guide files: `align.py`, `engine.py`, `Film.jsx`, `migrate.py`, `positions.js`, `prove.py`, `README.md`, `render.cjs`, `WORKSPACE.md`.

### OpenMontage and optional production tools

Use `OpenMontage/skills/INDEX.md` to find the relevant toolkit guide. Inspect the selected pipeline and its tool implementation before running it. Trace inputs, provider routing, job submission, cached outputs, tracking and cost checks. Check each network step separately. An installed publishing module gives no authority to post.

The source index below groups analysis, audio, avatar, capture, character, enhancement, graphics, subtitle, publishing, video and other tools by path. Read the module's entry point and associated guide for its inputs and output files. Generic HyperFrames, GSAP, Remotion, conversion, capture and media helpers are available for other workflows. For Batata, keep the local V4 renderer, approval stops, voice and spending controls in force.

### How OpenMontage chooses tools

The toolkit's `skills/INDEX.md` points to `tools/tool_registry.py` for runtime discovery. Inspect its capability catalog and the selected tool's provider before relying on this snapshot. `tts_selector`, `image_selector` and `video_selector` route generic requests. Use `tools/provider_routing.py`, `provider_jobs.py`, `provider_pricing.py` and `cost_tracker.py` to trace selection, submitted jobs and cost accounting. `lib/pipeline_loader.py` and `lib/checkpoint.py` are starting points for tracing a generic pipeline. Batata's stage state stays in the V4 records.

The `skills/pipelines/` directories hold guides for animation, avatar, character, cinematic, clip, documentary, explainer, hybrid, localization, podcast, screen-demo and talking-head work. The desk has no top-level `OpenMontage/pipelines/` directory. The publishing module found under `tools/publishers/` is `export_bundle.py`. Verify any delivery route separately.

<details>
<summary>Provider identifiers and supporting files in the separate checkout</summary>

These identifiers come from literal `provider` assignments in tracked tool source. They include local processors, selectors, stock sources and remote services. A dynamic provider can be absent. Audio and music entries are part of the generic toolkit inventory; Batata uses no music.

- `tools/`: `fal.ai`, `minicut`, `openmontage`.
- `tools/analysis/`: `azure`, `dashscope`, `ffmpeg`, `ffprobe`, `local`, `mediapipe`, `mistral`, `multi`, `transformers`, `whisperx`, `youtube-transcript-api`, `yt-dlp`.
- `tools/audio/`: `azure`, `cartesia`, `comfyui`, `dashscope`, `doubao`, `elevenlabs`, `fal.ai`, `ffmpeg`, `fish_audio`, `freesound`, `gemini`, `google`, `google_tts`, `grok`, `heygen`, `inworld`, `kling_official`, `local`, `microsoft_mai`, `minicut`, `mistral`, `openai`, `piper`, `pixabay_music`, `realtime_audio`, `selector`, `suno`.
- `tools/avatar/`: `heygen`, `kling_official`, `sadtalker`, `wav2lip`.
- `tools/capture/`: `cap`, `ffmpeg`, `selector`.
- `tools/character/`: `openmontage`.
- `tools/enhancement/`: `codeformer`, `ffmpeg`, `mediapipe`, `minicut`, `realesrgan`, `rembg`.
- `tools/graphics/`: `atlas_cloud`, `atlascloud`, `bfl`, `blender`, `bria`, `bytedance`, `comfyui`, `dashscope`, `fal`, `flux`, `google_imagen`, `grok`, `hunyuan_cloud`, `ideogram`, `kling_official`, `local_diffusion`, `manim`, `mermaid`, `meshy`, `microsoft_mai`, `minimax`, `multi`, `openai`, `pexels`, `pixabay`, `pygments`, `qwen_local`, `recraft`, `replicate`, `selector`, `threejs`.
- `tools/publishers/`: `local`.
- `tools/subtitle/`: `openmontage`.
- `tools/video/`: `ark`, `atlascloud`, `bmts-lite`, `cogvideo`, `comfyui`, `ffmpeg`, `gemini_omni`, `grok`, `heygen`, `higgsfield`, `hunyuan`, `hunyuan_cloud`, `hyperframes`, `kling`, `kling_official`, `ltx`, `ltx-modal`, `minimax`, `openai`, `openmontage`, `pexels`, `pika`, `pixabay`, `remotion`, `replicate`, `runway`, `seedance`, `selector`, `veo`, `volcengine`, `wan`.
- `tools/video/stock_sources/`: `archive_org`, `coverr`, `dareful`, `envato`, `esa`, `jaxa`, `loc`, `nara`, `nasa`, `noaa`, `openverse`, `pexels`, `pixabay`, `pond5`, `unsplash`, `videvo`, `wikimedia`.

Supporting files and provider contracts:

- `lib/`: `asset_cache.py`, `checkpoint.py`, `clip_embedder.py`, `config_model.py`, `corpus.py`, `delivery_promise.py`, `env_loader.py`, `events.py`, `hyperframes_style_bridge.py`, `media_profiles.py`, `paths.py`, `pipeline_loader.py`, `playbook_generator.py`, `scoring.py`, `shot_prompt_builder.py`, `slideshow_risk.py`, `source_media_review.py`, `variation_checker.py`, `verify_scene_pacing.py`.
- `tools/_comfyui/`: `client.py`, `metadata.py`.
- `tools/_kling/`: `account.py`, `callbacks.py`, `client.py`, `elements.py`, `errors.py`, `media.py`, `omni.py`, `schemas.py`.
- `tools/provider_contracts/`: `atlas_refresh.json`, `bfl_flux3.json`, `fal_models.json`, `heygen_catalog.json`, `ltx_refresh.json`, `pika_h3_flex.json`, `replicate_refresh.json`.

</details>

<details>
<summary>OpenMontage source index: tracked tool scripts, pipeline guides and creative guides</summary>

Paths below are relative to the separate checkout. Test, example, dependency and credential files are excluded. A module may be an internal helper. Check its caller before treating it as a command or a service.

- `skills/`: `INDEX.md`.
- `skills/core/`: `color-grading.md`, `ffmpeg.md`, `hyperframes.md`, `remotion.md`, `subtitle-sync.md`, `whisperx.md`.
- `skills/creative/`: `3d-world-generation.md`, `animated-drawing.md`, `animation-pipeline.md`, `bg-remove-usage.md`, `broll-planning.md`, `cinematic.md`, `commercial-product-video.md`, `data-visualization.md`, `diagram-gen-usage.md`, `enhancement-strategy.md`, `face-restore-usage.md`, `image-gen-usage.md`, `image-provider-usage.md`, `ink-theater.md`, `lip-sync-usage.md`, `long-form.md`, `manim-usage.md`, `music-gen-usage.md`, `scene-detect-usage.md`, `screen-recording.md`, `short-form.md`, `sound-design.md`, `stock-sourcing-usage.md`, `storytelling.md`, `talking-head-gen-usage.md`, `typography.md`, `upscale-usage.md`, `video-editing.md`, `video-gen-prompting.md`, `video-stitching.md`, `video-understand-usage.md`.
- `skills/creative/prompting/`: `grok-prompting.md`, `hunyuan-prompting.md`, `ltx-prompting.md`, `seedance-prompting.md`, `sora-prompting.md`, `veo-prompting.md`.
- `skills/meta/`: `animation-runtime-selector.md`, `bespoke-composition.md`, `capability-extension.md`, `checkpoint-protocol.md`, `creative-intake.md`, `onboarding.md`, `reviewer.md`, `skill-creator.md`, `taste-direction.md`, `video-reference-analyst.md`, `voice-performance-director.md`.
- `skills/pipelines/animation/`: `asset-director.md`, `compose-director.md`, `edit-director.md`, `executive-producer.md`, `idea-director.md`, `proposal-director.md`, `publish-director.md`, `research-director.md`, `scene-director.md`, `script-director.md`.
- `skills/pipelines/avatar-spokesperson/`: `asset-director.md`, `compose-director.md`, `edit-director.md`, `executive-producer.md`, `idea-director.md`, `publish-director.md`, `scene-director.md`, `script-director.md`.
- `skills/pipelines/character-animation/`: `asset-director.md`, `character-design-director.md`, `compose-director.md`, `edit-director.md`, `executive-producer.md`, `proposal-director.md`, `publish-director.md`, `research-director.md`, `rig-plan-director.md`, `scene-director.md`, `script-director.md`.
- `skills/pipelines/cinematic/`: `asset-director.md`, `compose-director.md`, `edit-director.md`, `executive-producer.md`, `idea-director.md`, `proposal-director.md`, `publish-director.md`, `research-director.md`, `scene-director.md`, `script-director.md`.
- `skills/pipelines/clip-factory/`: `asset-director.md`, `compose-director.md`, `edit-director.md`, `executive-producer.md`, `idea-director.md`, `publish-director.md`, `scene-director.md`, `script-director.md`.
- `skills/pipelines/documentary-montage/`: `asset-director.md`, `compose-director.md`, `edit-director.md`, `executive-producer.md`, `idea-director.md`, `scene-director.md`.
- `skills/pipelines/explainer/`: `asset-director.md`, `compose-director.md`, `edit-director.md`, `executive-producer.md`, `idea-director.md`, `proposal-director.md`, `publish-director.md`, `research-director.md`, `scene-director.md`, `script-director.md`.
- `skills/pipelines/hybrid/`: `asset-director.md`, `compose-director.md`, `edit-director.md`, `executive-producer.md`, `idea-director.md`, `publish-director.md`, `scene-director.md`, `script-director.md`.
- `skills/pipelines/localization-dub/`: `asset-director.md`, `compose-director.md`, `edit-director.md`, `executive-producer.md`, `idea-director.md`, `publish-director.md`, `scene-director.md`, `script-director.md`.
- `skills/pipelines/podcast-repurpose/`: `asset-director.md`, `compose-director.md`, `edit-director.md`, `executive-producer.md`, `idea-director.md`, `publish-director.md`, `scene-director.md`, `script-director.md`.
- `skills/pipelines/screen-demo/`: `asset-director.md`, `compose-director.md`, `edit-director.md`, `executive-producer.md`, `idea-director.md`, `publish-director.md`, `scene-director.md`, `script-director.md`.
- `skills/pipelines/talking-head/`: `asset-director.md`, `compose-director.md`, `edit-director.md`, `executive-producer.md`, `idea-director.md`, `publish-director.md`, `scene-director.md`, `script-director.md`.
- `tools/`: `atlas_client.py`, `atlas_models.py`, `base_tool.py`, `cost_tracker.py`, `fal_media.py`, `minicut_cli.py`, `minicut_tool.py`, `provider_jobs.py`, `provider_pricing.py`, `provider_routing.py`, `schema_media.py`, `tool_registry.py`.
- `tools/analysis/`: `audio_energy.py`, `audio_probe.py`, `azure_stt.py`, `composition_validator.py`, `dashscope_asr.py`, `face_tracker.py`, `frame_sampler.py`, `mistral_stt.py`, `scene_detect.py`, `transcriber.py`, `transcript_fetcher.py`, `video_analyzer.py`, `video_downloader.py`, `video_understand.py`, `visual_qa.py`.
- `tools/audio/`: `audio_enhance.py`, `audio_mixer.py`, `azure_tts.py`, `cartesia_tts.py`, `comfyui_music.py`, `dashscope_tts.py`, `doubao_tts.py`, `elevenlabs_soundtrack.py`, `elevenlabs_tts.py`, `fal_elevenlabs_music.py`, `fal_elevenlabs_tts.py`, `fish_audio_tts.py`, `freesound_music.py`, `gemini_tts.py`, `google_music.py`, `google_tts.py`, `grok_tts.py`, `heygen_catalog_tts.py`, `heygen_tts.py`, `heygen_voice_convert.py`, `inworld_tts.py`, `kling_tts.py`, `mai_tts.py`, `minicut_music.py`, `minicut_music_fit.py`, `minicut_sfx.py`, `minicut_tts.py`, `mistral_tts.py`, `music_gen.py`, `music_library.py`, `openai_tts.py`, `piper_tts.py`, `pixabay_music.py`, `realtime_audio.py`, `suno_music.py`, `tts_selector.py`.
- `tools/avatar/`: `heygen_avatar.py`, `kling_avatar.py`, `kling_lip_sync.py`, `lip_sync.py`, `talking_head.py`.
- `tools/capture/`: `cap_recorder.py`, `screen_capture_selector.py`, `screen_recorder.py`.
- `tools/character/`: `character_animation.py`.
- `tools/enhancement/`: `bg_remove.py`, `color_grade.py`, `eye_enhance.py`, `face_enhance.py`, `face_restore.py`, `minicut_upscale.py`, `upscale.py`.
- `tools/graphics/`: `atlas_3d.py`, `atlas_image.py`, `atlas_refresh_image.py`, `bfl_image.py`, `blender_world.py`, `bria_fal_image.py`, `bria_image.py`, `code_snippet.py`, `comfyui_image.py`, `dashscope_image.py`, `diagram_gen.py`, `fal_3d.py`, `flux_image.py`, `flux3_fal_image.py`, `flux3_replicate_image.py`, `gemini_fal_image.py`, `gemini_replicate_image.py`, `google_imagen.py`, `grok_image.py`, `hunyuan_image.py`, `ideogram_fal_image.py`, `ideogram_image.py`, `image_gen.py`, `image_selector.py`, `kling_o3_fal_image.py`, `kling_official_image.py`, `local_diffusion.py`, `mai_image.py`, `math_animate.py`, `meshy_3d.py`, `minicut_image.py`, `minimax_image.py`, `openai_fal_image.py`, `openai_image.py`, `pexels_image.py`, `pixabay_image.py`, `qwen_image_21.py`, `recraft_image.py`, `seedream_image.py`, `threejs_asset_catalog.py`, `threejs_world.py`.
- `tools/graphics/templates/`: `blender-world-runtime.py`.
- `tools/graphics/templates/threejs_world/`: `world-runtime.js`.
- `tools/publishers/`: `export_bundle.py`.
- `tools/subtitle/`: `subtitle_gen.py`.
- `tools/video/`: `atlas_video.py`, `auto_reframe.py`, `bmts_lite.py`, `bmts_lite_runner.py`, `clip_cache.py`, `clip_search.py`, `cogvideo_video.py`, `comfyui_video.py`, `corpus_builder.py`, `direct_clip_search.py`, `flux3_video.py`, `gemini_omni_fal.py`, `gemini_omni_video.py`, `green_screen_composite.py`, `green_screen_processor.py`, `grok_video.py`, `h3_max_video.py`, `happywan_fal_video.py`, `heygen_video.py`, `higgsfield_video.py`, `hunyuan_cloud_video.py`, `hunyuan_video.py`, `hyperframes_compose.py`, `jimeng_video.py`, `kling_o3_fal_video.py`, `kling_official_video.py`, `kling_video.py`, `ltx_api_video.py`, `ltx_video_local.py`, `ltx_video_modal.py`, `minimax_fal_video.py`, `minimax_video.py`, `pexels_video.py`, `pika_video.py`, `pixabay_video.py`, `remotion_caption_burn.py`, `runway_video.py`, `seedance_ark.py`, `seedance_replicate.py`, `seedance_video.py`, `showcase_card.py`, `silence_cutter.py`, `sora_video.py`, `veo_video.py`, `video_compose.py`, `video_selector.py`, `video_stitch.py`, `video_trimmer.py`, `vidu_video.py`, `wan_atlas_video.py`, `wan_fal_video.py`, `wan_replicate_video.py`, `wan_video.py`.
- `tools/video/stock_sources/`: `archive_org.py`, `base.py`, `coverr.py`, `dareful.py`, `esa.py`, `jaxa.py`, `loc.py`, `mixkit.py`, `nara.py`, `nasa.py`, `noaa.py`, `openverse.py`, `pexels.py`, `pixabay_video.py`, `pond5_pd.py`, `unsplash.py`, `videvo.py`, `wikimedia.py`.

</details>

## Agent tools and connected interfaces

The agent can read files (`read`), find paths (`glob`), search text (`grep`), edit (`patch`), run local commands (`shell`), ask for a decision (`question`), load instructions (`skill`) and use web research. `subagent` requires explicit delegation instructions. Use fresh contexts for the independent readings required by the workflow. Never invent an independent result.

`execute` is the entry point for the session's tool catalog. Use `search({ namespace: ... })` inside it for exact action names and signatures, following any pagination. Check again on a different machine or session. Do not assume that a visible namespace has a working connection.

- `browse`: use `browse:browse` first for real-browser work. Use `status`, `tabs`, `snapshot`, `navigate` and `screenshot` for inspection, and `handoff` for sign-in. Form actions, uploads, recording, network inspection and browser settings require separate attention to scope and privacy. Keep analytics read-only.
- `playwright`: browser automation and checks in its own available browser context. Verify the selected browser and account before use.
- `context7`: `resolve-library-id` and `query-docs` for current technical references. Separate product documentation from evidence for story claims.
- `elasticsearch` and `kibana`: optional data search, dashboards and visualizations. Verify the data source and field names first. No connection to the private creator history is assumed. Dashboard creation is a live change.
- `automation`: `list`, `create`, `pause`, `resume`, `update`, `delete`. Observation windows are a collection plan. Check for an existing job and obtain authorization before scheduling or editing one.
- `opencode` and `rune`: session, worktree, model discovery and user-interface controls. Keep workflow Git operations scoped to `workflow/`. `image_retry` exposes read-only image retry diagnostics.
- `generate_image`, `generate_video` and `classify`: listed generation and classification interfaces. Generation requires an explicit request and cost clearance. Automated labels cannot stand in for source verification, listening or fresh-reader review.

<details>
<summary>Action names by integration in this session</summary>

The names below are relative to the namespace. They describe discovery only. Check access, the selected account and any side effects before use. Keep administrative, posting and other write actions outside a read-only review.

- `automation`: `create`, `delete`, `list`, `pause`, `resume`, `update`.
- `browse`: `click`, `console`, `demonstrate`, `dialog`, `drag`, `emulate`, `eval`, `fill`, `handoff`, `hover`, `navigate`, `network`, `press`, `recording`, `screenshot`, `screenshot_diff`, `scroll`, `select`, `settings`, `snapshot`, `status`, `tabs`, `type`, `upload`, `wait_for`, `webmcp`.
- `context7`: `query-docs`, `resolve-library-id`.
- `elasticsearch`: `analyze_text`, `create_data_stream`, `create_index`, `delete_alias`, `delete_by_query`, `delete_data_stream`, `delete_document`, `delete_index`, `general_api_request`, `get_alias`, `get_cluster_health`, `get_cluster_stats`, `get_data_stream`, `get_document`, `get_index`, `index_document`, `list_aliases`, `list_indices`, `put_alias`, `search_documents`.
- `image_retry`: `status`.
- `opencode`: `list_mcp_events`, `list_mcp_resources`, `models`, `read_mcp_resource`, `session.create`, `session.interrupt`, `session.move`, `session.prompt`, `session.rename`, `worktree_create`, `worktree_list`, `worktree_remove`.
- `playwright`: `browser_click`, `browser_close`, `browser_console_messages`, `browser_drag`, `browser_drop`, `browser_emulate_media`, `browser_evaluate`, `browser_file_upload`, `browser_fill_form`, `browser_find`, `browser_handle_dialog`, `browser_hover`, `browser_navigate`, `browser_navigate_back`, `browser_network_request`, `browser_network_requests`, `browser_press_key`, `browser_resize`, `browser_run_code_unsafe`, `browser_select_option`, `browser_snapshot`, `browser_tabs`, `browser_take_screenshot`, `browser_type`, `browser_wait_for`.
- `rune`: `browser_cdp`, `browser_close`, `browser_evaluate`, `browser_file`, `browser_files`, `browser_focus`, `browser_highlight`, `browser_navigate`, `browser_open`, `browser_screenshot`, `browser_snapshot`, `browser_tabs`, `knobs_list`, `knobs_reset`, `knobs_set`, `open_diff`, `open_file`, `open_terminal`, `settings_get`, `settings_set`.
- `kibana`, add and create: `activate_fork`, `add_case_comment`, `add_esql_metric_panel`, `add_esql_table_panel`, `add_esql_xy_panel`, `add_library_panel`, `add_panel`, `bulk_reassign`, `bulk_unenroll`, `bulk_upgrade`, `check_fleet_permissions`, `copy_saved_objects_to_spaces`, `create_agent_policy`, `create_alert_rule`, `create_case`, `create_connector`, `create_dashboard`, `create_data_view`, `create_detection_rule`, `create_exception_item`, `create_exception_list`, `create_or_update_role`, `create_output`, `create_package_policy`, `create_short_url`, `create_space`, `create_synthetic_monitor`, `create_synthetic_param`, `create_synthetic_private_location`, `create_value_list`, `create_value_list_item`, `create_visualization`.
- `kibana`, delete through fork: `deactivate_fork`, `delete_agent_policy`, `delete_alert_rule`, `delete_apm_agent_config`, `delete_case`, `delete_connector`, `delete_dashboard`, `delete_data_view`, `delete_detection_rule`, `delete_exception_item`, `delete_exception_list`, `delete_output`, `delete_package_policy`, `delete_panel`, `delete_role`, `delete_runtime_field`, `delete_short_url`, `delete_space`, `delete_stream`, `delete_synthetic_monitor`, `delete_synthetic_param`, `delete_synthetic_private_location`, `delete_value_list`, `delete_value_list_item`, `delete_visualization`, `describe_data_view`, `disable_alert_rule`, `disable_detection_rule`, `disable_streams`, `duplicate_exception_list`, `enable_alert_rule`, `enable_detection_rule`, `enable_streams`, `execute_connector`, `export_exception_list`, `export_saved_objects`, `find_detection_rules`, `find_exception_items`, `find_exception_lists`, `find_saved_objects`, `find_timelines`, `find_value_list_items`, `find_value_lists`, `fork_stream`.
- `kibana`, get: `get_agent`, `get_agent_policy`, `get_agent_status_summary`, `get_alert_rule`, `get_alerting_health`, `get_apm_agent_config`, `get_case`, `get_connector`, `get_dashboard`, `get_default_data_view`, `get_detection_rule`, `get_enrollment_key`, `get_exception_list`, `get_fleet_settings`, `get_kibana_stats`, `get_kibana_status`, `get_output_health`, `get_package`, `get_package_policy`, `get_prepackaged_rules_status`, `get_role`, `get_saved_object`, `get_space`, `get_stream`, `get_stream_ingest`, `get_synthetic_monitor`, `get_task_manager_health`, `get_upgrade_status`, `get_uptime_settings`, `get_visualization`.
- `kibana`, import through list: `import_exception_list`, `import_saved_objects`, `install_package`, `list_agent_diagnostics`, `list_agent_policies`, `list_agent_tags`, `list_agent_versions`, `list_agents`, `list_alert_rules`, `list_apm_agent_configs`, `list_apm_environments`, `list_apm_sourcemaps`, `list_cases`, `list_connectors`, `list_data_views`, `list_detection_rule_tags`, `list_enrollment_keys`, `list_fleet_server_hosts`, `list_installed_packages`, `list_outputs`, `list_package_categories`, `list_package_policies`, `list_packages`, `list_roles`, `list_rule_types`, `list_spaces`, `list_streams`, `list_synthetic_monitors`, `list_synthetic_params`, `list_synthetic_private_locations`, `list_uninstall_tokens`.
- `kibana`, remaining actions: `mute_alert`, `mute_alert_rule`, `overwrite_exception_list`, `overwrite_saved_objects`, `overwrite_saved_objects_in_spaces`, `reassign_agent`, `replace_detection_rule`, `request_agent_diagnostics`, `resolve_short_url`, `resync_streams`, `search_apm_annotations`, `search_dashboards`, `search_detection_alerts`, `search_visualizations`, `set_default_data_view`, `set_stream_processing`, `set_stream_retention`, `share_saved_objects_to_spaces`, `snooze_alert_rule`, `test_synthetic_monitor`, `unenroll_agent`, `uninstall_package`, `unmute_alert`, `unmute_alert_rule`, `unshare_saved_objects_from_spaces`, `unsnooze_alert_rule`, `update_agent_policy`, `update_agent_tags`, `update_alert_rule`, `update_alert_rule_api_key`, `update_case`, `update_connector`, `update_dashboard`, `update_data_view`, `update_detection_rule`, `update_exception_list`, `update_output`, `update_package_policy`, `update_panel`, `update_space`, `update_synthetic_monitor`, `update_synthetic_param`, `update_synthetic_private_location`, `update_visualization`, `upgrade_agent`, `upsert_apm_agent_config`, `upsert_runtime_field`.

</details>

## Installed skills by location

The inventory below predates two additions. Install [drawing critic](skills/drawing-critic.md) as `batata-drawing-critic` and [sound effects](skills/sound-effects.md) as `batata-sound-effects` beside the other four Batata skills. Copy each file as `SKILL.md` inside its named directory.

The workspace has 48 skill names, including `reel-captions`, which was absent from the exposed session list. The OpenMontage installations even use different spellings for `video-toolkit` and `video_toolkit`. Directory counts include only entries with `SKILL.md`, including immediate `.system` children where found. Repeated names indicate overlapping installations. A listed skill can also come from outside the workspace. Read the applicable definition before relying on it. All four `skills/batata-*/SKILL.md` copies matched the canonical text after normalizing line endings and trimming outer whitespace.

- `skills` (48): `batata-cold-reader`, `batata-egyptian-ear`, `batata-scout`, `batata-source-check`, `crikk-reel-tts`, `cross-platform-analytics`, `gsap-core`, `gsap-timeline`, `hyperframes`, `hyperframes-animation`, `hyperframes-cli`, `hyperframes-core`, `hyperframes-creative`, `hyperframes-media`, `hyperframes-registry`, `ig-audit`, `ig-caption`, `ig-carousel`, `ig-comment`, `ig-dm`, `ig-human`, `ig-plan`, `ig-profile`, `ig-reel`, `ig-reply`, `ig-repurpose`, `ig-story`, `ig-viral`, `media-use`, `motion-graphics`, `music-to-video`, `openmontage-update`, `remotion`, `remotion-best-practices`, `remotion-to-hyperframes`, `video-edit`, `website-to-video`, `yt-audit`, `yt-chapters`, `yt-comment`, `yt-edit`, `yt-package`, `yt-plan`, `yt-retention`, `yt-script`, `yt-seo`, `yt-shorts`, `yt-viral`.
- `.agents/skills` (48): same directory names as `skills`.
- `.claude/skills` (48): same directory names as `skills`.
- `OpenMontage/.agents/skills` (105): `3d-asset-generation`, `acestep`, `agents`, `ai-video-gen`, `atlas-cloud`, `avatar-video`, `azure-speech-to-text`, `beautiful-mermaid`, `bfl-api`, `canvas-procedural-animation`, `character-animation-qa`, `character-rigging`, `comfyui`, `create-video`, `crikk-reel-tts`, `d3-viz`, `dashscope`, `doubao-tts`, `elevenlabs`, `faceswap`, `ffmpeg`, `fish-audio-tts`, `flux-best-practices`, `framer-motion`, `gemini-omni`, `grok-media`, `gsap-core`, `gsap-frameworks`, `gsap-performance`, `gsap-plugins`, `gsap-react`, `gsap-scrolltrigger`, `gsap-timeline`, `gsap-utils`, `heygen`, `hyperframes`, `hyperframes-animation`, `hyperframes-cli`, `hyperframes-core`, `hyperframes-creative`, `hyperframes-media`, `hyperframes-registry`, `ig-audit`, `ig-caption`, `ig-carousel`, `ig-comment`, `ig-dm`, `ig-human`, `ig-plan`, `ig-profile`, `ig-reel`, `ig-reply`, `ig-repurpose`, `ig-story`, `ig-viral`, `kling-official`, `lottie-bodymovin`, `ltx2`, `lyria`, `manimce-best-practices`, `manim-composer`, `manimgl-best-practices`, `media-use`, `minimax-h3`, `motion-graphics`, `music`, `music-to-video`, `pika-h3-flex`, `playwright-recording`, `pose-library-design`, `provider-model-refresh`, `provider-refresh-oct23`, `remotion`, `remotion-best-practices`, `remotion-to-hyperframes`, `seedance-2-0`, `seedance-2-5`, `setup-api-key`, `sound-effects`, `speech-to-text`, `svg-character-animation`, `synthetic-screen-recording`, `tailwind-design-system`, `text-to-speech`, `threejs-animation`, `threejs-fundamentals`, `threejs-geometry`, `threejs-interaction`, `threejs-lighting`, `threejs-loaders`, `threejs-materials`, `threejs-postprocessing`, `threejs-shaders`, `threejs-textures`, `threejs-world-generation`, `vercel-composition-patterns`, `vercel-react-best-practices`, `video-download`, `video-edit`, `video-toolkit`, `video-translate`, `video-understand`, `visual-style`, `web-design-guidelines`, `website-to-video`.
- `OpenMontage/.claude/skills` (62): `acestep`, `agents`, `ai-video-gen`, `avatar-video`, `azure-speech-to-text`, `beautiful-mermaid`, `bfl-api`, `create-video`, `crikk-reel-tts`, `d3-viz`, `elevenlabs`, `faceswap`, `ffmpeg`, `flux-best-practices`, `framer-motion`, `heygen`, `ig-audit`, `ig-caption`, `ig-carousel`, `ig-comment`, `ig-dm`, `ig-human`, `ig-plan`, `ig-profile`, `ig-reel`, `ig-reply`, `ig-repurpose`, `ig-story`, `ig-viral`, `lottie-bodymovin`, `ltx2`, `manimce-best-practices`, `manim-composer`, `manimgl-best-practices`, `music`, `playwright-recording`, `remotion`, `remotion-best-practices`, `setup-api-key`, `sound-effects`, `speech-to-text`, `tailwind-design-system`, `text-to-speech`, `threejs-animation`, `threejs-fundamentals`, `threejs-geometry`, `threejs-interaction`, `threejs-lighting`, `threejs-loaders`, `threejs-materials`, `threejs-postprocessing`, `threejs-shaders`, `threejs-textures`, `vercel-composition-patterns`, `vercel-react-best-practices`, `video_toolkit`, `video-download`, `video-edit`, `video-translate`, `video-understand`, `visual-style`, `web-design-guidelines`.
- `~/.agents/skills` (26): `agent-sdk-create-agent`, `automate`, `autopilot`, `canvas`, `create-hook`, `create-rule`, `create-skill`, `create-subagent`, `goal`, `loop`, `migrate-to-skills`, `new-repo`, `onboard`, `origin`, `rename-chat`, `review`, `review-bugbot`, `review-security`, `sdk`, `share`, `shell`, `split-to-prs`, `statusline`, `update-cli-config`, `update-cursor-settings`, `visualize`.
- `~/.codex/skills` (7): `create-statusline`, `imagegen`, `match-settings-to-the-task`, `openai-docs`, `review-agent`, `skill-creator`, `skill-installer`.

**Exposed in the documentation session (71):** `agent-sdk-create-agent`, `automate`, `autopilot`, `batata-cold-reader`, `batata-egyptian-ear`, `batata-scout`, `batata-source-check`, `browse:browse`, `canvas`, `context7:context7-mcp`, `create-hook`, `create-rule`, `create-skill`, `crikk-reel-tts`, `cross-platform-analytics`, `gsap-core`, `gsap-timeline`, `hyperframes`, `hyperframes-animation`, `hyperframes-cli`, `hyperframes-core`, `hyperframes-creative`, `hyperframes-media`, `hyperframes-registry`, `ig-audit`, `ig-caption`, `ig-carousel`, `ig-comment`, `ig-dm`, `ig-human`, `ig-plan`, `ig-profile`, `ig-reel`, `ig-reply`, `ig-repurpose`, `ig-story`, `ig-viral`, `loop`, `media-use`, `motion-graphics`, `music-to-video`, `new-repo`, `opencode`, `openmontage-update`, `origin`, `remotion`, `remotion-best-practices`, `remotion-to-hyperframes`, `report`, `review-bugbot`, `review-security`, `sdk`, `share`, `split-to-prs`, `statusline`, `update-cli-config`, `update-cursor-settings`, `video-edit`, `visualize`, `website-to-video`, `yt-audit`, `yt-chapters`, `yt-comment`, `yt-edit`, `yt-package`, `yt-plan`, `yt-retention`, `yt-script`, `yt-seo`, `yt-shorts`, `yt-viral`.

## Guides in this repository

These links are for independent review. During production use the stage selected by `next`.

- [direction/directing.md](direction/directing.md): Direct it
- [direction/drawing.md](direction/drawing.md): Draw people who hold together
- [direction/identity.md](direction/identity.md): Who's telling this
- [direction/motion.md](direction/motion.md): Make it move
- [direction/museum.md](direction/museum.md): Museum · ستايل المتحف
- [direction/pencil.md](direction/pencil.md): Pencil · ستايل القلم
- [direction/performance.md](direction/performance.md): Acting, camera, light and weight
- [long/finish.md](long/finish.md): Finish, publish and learn from a long film
- [long/picture.md](long/picture.md): Picture for a long film
- [long/plan.md](long/plan.md): Plan and write a long film
- [stages/pick-and-package.md](stages/pick-and-package.md): Pick the story and package it
- [stages/release.md](stages/release.md): Release
- [stages/review-and-learning.md](stages/review-and-learning.md): Test, review and learn
- [stages/story.md](stages/story.md): Write the story
- [stages/voice-and-captions.md](stages/voice-and-captions.md): Voice, captions and sound

## Questions for the independent reviewer

1. Which approval and release conditions does the checker enforce, and which depend on an operator? Trace what changes if a reviewed output is replaced.
2. Can another operator reproduce a release from the record, asset evidence, voice, timing and renderer revision? Identify dependencies absent from a fresh checkout.
3. Where can network use, billing or disclosure occur? Check whether each entry point honors the same limits and whether the cloud alignment reserve is still needed.
4. Which performance comparisons survive differences in post age, platform definitions and missing observations? Identify one measurable change to test next.
5. Which mirrored skills or launchers can drift? Reconcile the maintenance switch before relying on it. For each improvement, cite the file, expected effect, risk and a way to verify it without publishing.

**Verification boundary:** this inventory records source inspection, local file and command discovery, and session listings. Provider authentication, live analytics access, balances, billing, model availability, render quality and end-to-end operation were not tested for this documentation pass. Refresh the inventories after workstation or toolkit changes. Keep credentials, private configuration, source material and story records outside this repository.
