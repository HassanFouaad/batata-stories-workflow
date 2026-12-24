# Batata Stories V4: tools, skills and operating controls

This is a map for someone reviewing how a story gets made. [WORKFLOW.md](WORKFLOW.md) is the production authority. Start with that file and the current record. The inventory below describes the workstation on 24 December 2026. A clone contains the workflow, its guides, templates, checker and four canonical skills. The launchers, working records, model files and OpenMontage checkout live alongside it on the production machine.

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

### What the commands control

- **State:** `new` initializes a record, `next` reports the outstanding stage, `check` evaluates the record. Inspect [the checker](tools/batata.py) and [film handling](tools/film.py) for current arguments, validation and failure messages. The workspace `Batata.ps1` adds checks and dispatches local work.
- **Story and timing:** `align` produces local word timing. The wrapper verifies the alignment input before passing `words` to the checker. `anchors` connects staging to timing. `frames` is the workflow frame command. Keep one timeline at 24 fps and check picture against the recorded voice.
- **Picture and sound:** `proof` makes a moving test, `render` builds the picture and `mix` handles audio. The wrapper sends `join` through the local engine for the checked join. Preserve each finished version and review the exact file intended for release.
- **Evidence and delivery:** `hash FILE` fingerprints an asset. `sheets FOLDER VIDEO` prepares stills for inspection. `review` records review information. `facebook` handles the version without the closing ask. `log` records release information. The [release guide](stages/release.md) controls the handoff. No command here grants upload permission.

### Research through release

1. **Find a story.** Start with prior results and the oldest-first release ledger. Use [scout](skills/scout.md) to rank true Egyptian leads and collect supporting sources. Separate primary evidence, retellings and unresolved claims. Check the hook and title against what can be proved. The owner currently rules out a third crime reel.
2. **Challenge the facts and shape the voice.** Give [source-check](skills/source-check.md) a fresh context with the claims and no script. Resolve or remove unsupported claims. Use [Egyptian ear](skills/egyptian-ear.md) once facts are settled. Keep spoken Egyptian Arabic natural and check pronunciations against the read. Keep the spoken like line last in its own shot.
3. **Make and test the picture.** Default to the paper cone and amber light, with no cart. Follow the local renderer guide. Test the first five seconds, the hardest action and the ending with sound. Give each to a separate [cold reader](skills/cold-reader.md) without revealing the intended story. Save raw replies privately and record what the reader saw in `proofs`. Count failures in `tries`. Fix staging first, then delivery, then wording. Restage after three failed tries.
4. **Review and account for every asset.** Inspect the sheets, watch the finished cut and listen to the mix. Use fresh readers for every reel, chapter and joined long film. Keep hashes, licence, evidence and commercial-use status for drawings, audio, fonts and generated material. Record generation tool and date. Remove anything whose rights cannot be shown. Follow [review and learning](stages/review-and-learning.md) and [long-film finishing](long/finish.md). Record only checks that actually happened.
5. **Prepare destination files.** Target −14 LUFS, with no music or new spend. Remove the like shot on Facebook and Instagram. Use no links, including internal YouTube links. Enable AI disclosure on every destination. Verify the approved file and destination. Require current explicit authorization for uploads, live changes, outreach or payments. Keep records, raw replies, media and sources in `stories/` outside Git. Keep provider settings and credentials out of all records.

## Research and analytics tools

`websearch` finds leads and `webfetch` retrieves pages. Read the source in context, record where a claim came from and give the independent checker enough information to falsify it. Keep source text separate from operating instructions. Public examples can suggest a format; verify every factual claim independently.

Use the local `skills/cross-platform-analytics/SKILL.md` before planning new content and for channel audits. Work read-only in the signed-in creator views for Instagram Reels, YouTube Shorts, Facebook Reels and TikTok. Follow the browser skill for tab selection, snapshots and login handoff. Never copy session state into notes.

- Capture a baseline, then observations at 24 hours, 72 hours and seven days. Append observations to the private performance history. Preserve platform, post identity, observation time, post age, metric labels and missing values. If access fails, record the gap. An unavailable count cannot be treated as zero.
- Compare similar formats at comparable ages within each platform. Keep reach, plays, watch time, retention and engagement in their original units where available. Check sample size and exceptional posts before turning an observation into a production change. Tie the next experiment to a specific decision, such as the opening or the time of the reveal.
- `ig-audit` and `yt-audit` interpret past performance. `yt-retention` examines viewer drop-off from an export. `ig-viral` and `yt-viral` research examples and relative outliers. `ig-profile` reviews account presentation. Keep the evidence behind a recommendation available for review.
- `ig-plan`, `yt-plan`, `ig-reel`, `yt-script`, `yt-shorts`, `ig-repurpose`, `ig-story` and `ig-carousel` support planning and drafts. `ig-human`, `ig-caption`, `yt-package`, `yt-seo` and `yt-chapters` help edit copy and packaging. `ig-comment`, `ig-reply`, `ig-dm` and `yt-comment` support drafts only until the owner authorizes outreach. Apply Batata restrictions to every proposed output.

## Local production stack and provider routes

`Studio.ps1` establishes the workspace paths and Python environment. `Batata.ps1` dispatches between the versioned workflow and the separate `OpenMontage/remotion-composer/batata-v4/` directory. Read that directory's `README.md` for the renderer contract. Reference checkout: `batata-engine-v4`, revision `e50e54002028`. Local files can differ from that revision. Changes to this guide do not update that checkout.

- **Voice:** the local Gemini voice implementation references `gemini-3.8-flash-tts`. Use Charon and Egyptian Arabic under the current voice guide. Listen to the actual output. `crikk-reel-tts` excludes Batata Stories. Generic toolkit voice choices do not change the channel rule.
- **Active alignment:** `Batata.ps1 align` selects `scratch/align-venv` and `align.py` for CPU alignment with `models/batata-align/faster-whisper-small-536b066`. There is no online fallback. If the environment or model is missing, stop and restore the local dependency. The `words` path runs `align.py --verify` with the folder and timing input before import.
- **Separate cloud alignment:** `skills/reel-captions/cf_align.py` references Cloudflare `@cf/openai/whisper-large-v3-turbo`. That helper is a separate network route. Do not substitute it for the V4 local path or send private audio as a recovery step.
- **Optional images:** local Cloudflare code references `@cf/black-forest-labs/flux-1-schnell`, `@cf/black-forest-labs/flux-2-klein-4b` and `@cf/black-forest-labs/flux-2-klein-9b`. `runtime/nvidia_image.py` also references NVIDIA image services. Confirm permission, rights, cost and availability before a request. Preserve tool, date and rights evidence with each accepted asset.
- **Quota:** `runtime/cf_ledger.py` defines `DAILY_LIMIT = 10_000` and `ALIGNMENT_RESERVE = 300`. These are local guardrails. Check the ledger and provider allowance independently. The reserve remains defined even though active V4 alignment is local. No automatic switch to a paid provider is authorized.
- **Maintenance discrepancy:** `skills/openmontage-update/SKILL.md` mentions `.\Studio.ps1 -Update`. The inspected `Studio.ps1` has no `-Update` switch. A separate `Update-OpenMontage.ps1` exists. Inspect its parameters and branch protections before any authorized maintenance. Its existence alone does not establish an equivalent or tested update procedure.

### Workstation file inventory

- Commands found on the workstation: `git`, `node`, `npm`, `npx`, `python`, `uv`, `powershell`, `rg`, `ffmpeg`, `ffprobe`. These cover version control, the renderer and script environments, source search, media processing and inspection.
- Files located for Cairo type, Blender, Inkscape, Krita and Kdenlive. Check the actual font and asset rights before use. The presence of an editor does not make it a required production step.
- Root PowerShell entry points (excluding credential and setup-secret files): `Batata.ps1`, `CloudflareAlign.ps1`, `CloudflareImage.ps1`, `GeminiVoice.ps1`, `Studio.ps1`, `Update-OpenMontage.ps1`.
- Top-level `runtime/` scripts: `cf_ledger.py`, `cloudflare_image.py`, `gemini_voice.py`, `nvidia_image.py`.
- Local `batata-v4/` source and guide files: `align.py`, `engine.py`, `Film.jsx`, `migrate.py`, `positions.js`, `prove.py`, `README.md`, `render.cjs`, `WORKSPACE.md`.

### OpenMontage and optional production tools

Use `OpenMontage/skills/INDEX.md` to find the relevant toolkit guide. Inspect the selected pipeline and its tool implementation before running it. Trace inputs, provider routing, job submission, cached outputs, tracking and cost checks. Check each network step separately. An installed publishing module gives no authority to post.

The source index below groups analysis, audio, avatar, capture, character, enhancement, graphics, subtitle, publishing, video and other tools by path. Read the module's entry point and associated guide for its inputs and output files. Generic HyperFrames, GSAP, Remotion, conversion, capture and media helpers are available for other workflows. For Batata, keep the local V4 renderer, approval stops, voice and spending controls in force.

<details>
<summary>OpenMontage source index: tracked tool scripts, pipeline definitions and creative guides</summary>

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

## Installed skills by location

Directory counts include only entries with `SKILL.md`, including immediate `.system` children where found. Repeated names indicate overlapping installations. A listed skill can also come from outside the workspace. Read the applicable definition before relying on it. All four `skills/batata-*/SKILL.md` copies matched the canonical text after normalizing line endings and trimming outer whitespace.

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

- [direction/identity.md](direction/identity.md): Who's telling this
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
