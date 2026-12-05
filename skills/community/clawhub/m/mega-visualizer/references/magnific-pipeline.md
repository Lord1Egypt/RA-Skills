# Magnific pipeline (MCP server: `magnific`)

How to generate on Magnific without losing prompt fidelity. With the companion skill Mega-AI Ad Automation
installed, its `references/step5-magnific.md` runs the board, the Status review loop, the downloads and the
credit ledger; this file still supplies the models, the fidelity rule and the placeholder convention.
Standalone, this file is the whole route.

Magnific's tool list is the source of truth: if a tool name here has changed, use the live one. Call
`magnific_start` at the start of each session: it reports the plan, the free generation slots per kind and
where results go.

## 1. Models
| Job | Model | How | Typical cost |
|---|---|---|---|
| Images (default) | GPT Image 2.5 low: `gpt-2-mini`, `quality: "low"`, `variant: "flare"`, 1k, 9:16 | Magnific MCP `spaces_run`, mode `singular`, one node at a time | ~15 cr |
| Images, free | Nano Banana 2 (`imagen-nano-banana-2-flash`) / 2.1 (`imagen-nano-banana-2-1`) | Relax (unlimited) mode in the Magnific web app, if the plan includes it; MCP runs are billed | 0 cr in Relax, ~4-8 min each |
| Video (default) | Wan 3.0 `wan-3-0`, 9:16, 720p, sound on | approved image on `references`; Blender previz on `video-reference` for camera path and timing; a recorded line on `audio` for lip-sync | ~100 cr/s; a video reference doubles it |
| Video fallback | Gemini Omni 1.2 Flash | only when Wan fails QA; avoid for children close to adults (moderation blocks and still charges) | price it with `simulate_spaces` first |
| Fix a flaw of 3 s or less | windowed Gemini modify | test once before relying on it | ~420 cr per 3 s |
| Not recommended | Kling | unreliable for this workflow in testing | |
| Only with the user's OK | Seedance 2.5 | expensive: a 30 s run is ~13,200 cr | |

Prices are Magnific credit prices at the time of writing; always confirm with `simulate_spaces` /
`creations_cost` before a paid run and tell the user the cost.

- Standalone, the `video-reference` input carries real product footage (motion control) or any layout previz
  clip you have; the Blender previz comes from the companion skill.
- Relax mode runs only from the web app. With the companion skill, its step 5 drives it through Claude in
  Chrome; standalone, the user runs Relax images in the web app.
- The prompt style is tuned to the two defaults. On another model, expect the look to shift and test one shot
  before a batch.

**Wan 3.0 facts that bite:**
- A video reference plus the output must stay within 30 s, so reference-guided pieces run 15 s at most. Chain
  longer shots on the real last frame of the previous piece.
- With a video reference, Wan does not lip-sync: a talking shot runs without one (approved image + audio).
- The `first-frame` and `last-frame` ports block every other reference: never wire them. The start image
  rides on `references`, and the prompt names it (skeletons B and B2, "Start frame").
- Hand actions and product moves get a real motion clip of about 10 s on `video-reference`.
- `simulate_spaces` does not show the video-reference doubling: add it yourself.
- When the product's own noise must not be heard, run its clips with `withSoundEffects: false`
  (brand-rules.md §1 rule 7).

**Spaces facts:**
- Wiring a `video-reference` into a Wan 3.0 node can reset its `duration` to 2 s. Re-check the duration with
  `spaces_get_nodes` right before every run.
- A creation node that holds a video outputs on `video-output`, not `output`: mention it as
  `@[<id>:<name>:video-output]`.
- A run started after a failed connection goes ahead without that input. Check every connection before
  running.
- A generator with several takes passes its last take downstream. To use another take as a reference, add a
  creation node of the picked take and wire that.
- Pass the Magnific project's folder reference on every generate and upload call: it does not persist between
  calls.

## 2. First session: set up and record
1. `account_balance`: confirm the account and the credits.
2. `images_models_list` and `video_models_list`: confirm the model IDs in §1. If a default model is missing,
   STOP and tell the user: the prompt style is tuned to these models and quality will shift on others.
3. `images_models_show` / `video_models_show` for the two defaults: record the maximum duration, the aspect
   ratios, how reference images are passed, whether a start frame and a target end frame are supported,
   whether audio references (lip-sync) and video references (motion control) are accepted, and any
   prompt-enhance, auto-prompt or "magic prompt" option.
4. The Magnific project that holds every generation: with the companion skill, the one in its settings
   (`magnific_project`); standalone, ask the user once.

Write the results into `magnific-notes.md` in the user's projects folder and read it at the start of each
session.

## 3. Folders and the reference registry
Standalone, one folder per project:
```
<project>\
  refs\        reference images, real product photos and footage, REGISTRY.md
  prompts\     <Title> prompts v<N>.md: every prompt exactly as sent, plus the generation log
  review\      outputs next to their sources (SKILL.md §9)
  approved\    images\<shot>.png, videos\<shot>.mp4
```
With the companion skill, use its project folders instead (`5 magnific\prompts\`, `5 magnific\review\`,
`5 magnific\approved\`).

**Reference registry.** Every locked reference (avatar sheets, environment plates, prop sheets, start and end
frames, real product photos and footage) lives in `refs\` AND in Magnific.
- Upload a local file with `creations_upload_image` / `creations_upload_file` (or `creations_request_upload` →
  PUT → `creations_finalize_upload`), or find an existing one with `creations_search`.
- Record each one in `refs\REGISTRY.md`: `@Tag | file | Magnific creation ID | notes`.
- Every image and video generation goes under the user's Magnific project, never outside it.

## 4. The board: one Space per script
- Three sections, nothing else: **1 - REFERENCES** (rows: product, people, layout), **2 - REVIEW** (row 1
  images, row 2 videos, left to right in shot order), **3 - APPROVED** (the same two rows).
- Node names start with the shot number: "05 image - reading on the sofa", "05 video - reading on the sofa".
  No status words in names. Panel names lose ":" and "[ ]", so use " - ".
- Approval: the user says so in chat or sets Status on the generation. Read Status with `creations_get`
  (`reviewStatus.name`: Approved / Rejected; anything else means still waiting). Never set Status yourself, and
  never treat your own QA verdict as the user's. The user's words in chat beat the board.
- With the companion skill, its step 5 has the layout mechanics, the clean-up order and the downloads.

## 5. Prompt fidelity: the rule that protects quality
- The prompt written in the prompts file is the prompt sent. **Byte for byte.**
- Never paraphrase, summarise, shorten, translate, reorder, merge two prompts, drop the tail, or add "quality"
  words.
- If any prompt-enhance option exists, set it OFF on every call.
- If a call fails on length or content, report the exact error and propose a specific edit; never trim and
  retry silently.
- Retries use the identical prompt unless the user approves a change; log the version.

## 6. Placeholders
Prompt files carry readable markers: `@Woman1 <<<avatar ref>>>`, `@Kitchen <<<env ref>>>`,
`@Product <<<product ref>>>`, `@Start <<<image ref>>>`, `<<<attach 05 frame as env ref>>>`,
`<<<attach 05 line audio>>>`, `<<<TAG YOUR REAL PRODUCT FOOTAGE HERE>>>`. Each one means "attach this asset
here".
- **In a Space:** write the reference node's mention where the tag stands, e.g. `the woman in
  @[<node id>:<name>:output] <<<image ref>>>` (`video-output` for a node that holds a video). The mention wires
  the reference by itself.
- **With `images_generate` / `video_generate`:** test the convention once, then record the winner in
  `magnific-notes.md`. Run one known prompt both ways and compare with the result the user gets by hand in the
  Magnific web app:
  - Mode 1: keep the `@Tag` words in the text, remove only the `<<<...>>>` markers, and attach the assets as
    reference inputs in order of first mention.
  - Mode 2: replace each marker with the reference syntax the model's `*_models_show` documents (for example
    image index tokens).
  Use the mode that matches the manual result.

## 7. Generation order (every clip)
1. Show the user the final image and video prompt for the shot. Wait for "go".
2. Before the call, state the model ID, the aspect (9:16), the duration, the references attached (tags →
   creation IDs), the audio and motion references, and the cost (`simulate_spaces` or `creations_cost`, plus
   the video-reference doubling). Example: "05 video: Wan 3.0, 6 s, refs: approved 05 image, real product
   clip. About 1,200 cr (600 doubled by the video reference). Go?"
3. **Image.** Create the generator node with its full prompt in `spaces_create_node` (`mode`, `aspectRatio:
   "9:16"`, `resolution: "1k"`; GPT Image 2.5 also `quality: "low"`, `variant: "flare"`). Run it with
   `spaces_run` mode `singular`, never `downstream` (that would also run the video). Wait with
   `creations_wait`, look with `creations_read`, check it (SKILL.md §9), then show the user and wait for
   approval. Rejected → name the cause, propose the fix, wait.
4. **Video.** Build it from the approved image (on `references`, plus a target end image if the prompt names
   one), the other references, and the audio or motion reference. Video nodes take the model slug
   (`wan-3-0`), the duration, then the prompt. Wait, check it frame by frame (`video_view_frames`), then wait
   for approval.
5. **Log** it in the prompts file under the shot: prompt version, model, creation IDs, credits, status.
6. **Download** approved outputs to `approved\images\<shot>.png` or `approved\videos\<shot>.mp4`.

- A rejected shot is re-run in a NEW node with the fixed recipe. Never re-run a rejected node and never
  duplicate it: a duplicate carries the rejected picture.
- **Two strikes on one shot:** after the second failed paid run, change the input (the layout, the
  references, the route), not the wording. After a third, stop and give the user options.
- `images_generate` / `video_generate` are the fallback when a Space is not available; the same order
  applies.

## 8. Batch mode
Only when the user says "go all" for a list of shots: run the images for all of them first, show them
together, wait for approvals, then run the videos. Never chain image → video without an approval in between
unless the user says so.

## 9. Never
- Generate anything not picked (with the companion skill: anything not on the approved shot map).
- Spend credits on speculative variations.
- Overwrite a locked reference: a new version gets a new tag or a `-v2` suffix.
