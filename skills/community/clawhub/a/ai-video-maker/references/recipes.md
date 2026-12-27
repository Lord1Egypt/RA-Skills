# Creative recipes

These are plans for user-authorized work, not authorization to spend. Keep the
same actual payload between quote and creation, and use a fresh private recovery
state file for each new logical video. Never create a new task to recover a timeout.

## Product showcase from an image

User: “Animate this product image for a short showcase.”

1. Use their actual image. Ask what feature to highlight only when missing.
2. Write a motion-focused prompt using [prompting.md](prompting.md). Default to
   MiniMax, five seconds, 720p Turbo and 16:9 unless they specified otherwise.
3. With the connection's `firstVideo.flowId`, quote using `--action quote
--firstVideoFlow <flow_id> --scenario product --payload '<json>'`.
   The JSON must contain `content` and `imageUrl`, never `image`.
4. Show the actual quote, settings and balance. After sufficient spending approval,
   use the same arguments without `--action quote`, adding `--approved true
--maxCredits <approved_limit> --stateFile <absolute_private_state_path>`.
5. Deliver the actual playable URL, known charge and 24-hour saving reminder.
   A supplied photo does not guarantee perfect product lettering in every frame.

## Vertical social clip from an idea

User: “Make a five-second vertical clip of a bicycle in a rainy city.”

Use the user's topic and 9:16. Keep the action readable within five seconds.
Use the same quote/approval workflow with `--scenario social` and a `content`
payload. Preserve explicitly requested duration or resolution and quote that
configuration; do not substitute the setup verification quote.

## Compare two openings for an existing ad

Ask for the ad and the main benefit if missing. For a previous task, use
`--action getTask --taskId <task_id>` on its connection. Require a completed
video with an accessible `data.output.url`. If it expired, ask for a new public
link. Keep the original aspect ratio or ask if unknown. Never upload private
files or put signed URLs in a chat response.

Draft two complete prompts using the same ad as `referenceVideoUrl`. Change the
opening action and keep the product and settings consistent. Explain that each
result is a separate new clip. The original ad stays unchanged. The example
below is only for someone who selected the AI Video Maker demo.

```sh
node "$SKILL_ROOT/scripts/run-workflow.mjs" --action quoteHooks --payload '{"referenceVideoUrl":"https://aivideomaker.ai/videos/home-h3/dialogue.mp4","aspectRatio":"16:9","openings":["At the same cafe, the creator glances at the clock as her coffee cools. One slow push in. Quiet cafe sounds.","At the same cafe, the creator smiles as a finished video plays on her phone. One slow push in. Quiet cafe sounds."]}'
```

Show both ideas, their individual costs, total and balance. Stop for quote-only
requests. A successful quote does not verify that the provider can fetch the ad.
For a chosen opening, remove `openings` and put that exact prompt in `content`.
Keep the reference and settings. Requote with `--action quote --firstVideoFlow
<unused_flow_id> --scenario hook` and the single payload. Wait for spending
approval and follow the same budget and retry rules as the product recipe.
For a returning user without an unused flow, use the regular `--model minimax`
quote and submission workflow with a new idempotency key and private state file.
Do not reuse the original ad's key. Never infer approval for both from a choice.

## A transition between two frames

User: “Connect these opening and closing images.”

Confirm which image is first if ambiguous. Use the normal MiniMax workflow with
`content`, `imageUrl` and `lastFrameUrl`. Explain the motion connecting them;
do not mix in reference arrays. Quote, use the approved maximum and preserve a
stable key in a private state file. Do not claim the first-video product guide
provides an editing or assembly engine.

## A complete narrated or captioned production

Plan scenes and requested audio/captions before generation. This skill generates
individual clips; it does not assemble them or supply a dedicated TTS/subtitling
pipeline. Explain the additional tools needed. If a suitable authorized workflow
exists, quote each clip, track the total approved budget and inspect the first
clip before making the rest. Never deliver loose clips as a completed edited film.
