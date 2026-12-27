# Phosor AI — Agent Skill

**Privacy before submitting.** Phosor is an external service. Direct calls send the selected prompt, messages, photos, voice, video, reference URLs or training files to https://phosor.ai for processing. With New API, the selected relay also receives the request. Check each service's privacy and retention terms first. Use only material the user has permission to share, including permission from people depicted or recorded. Never send an entire conversation, unrelated files, private links or credentials as input. If the recipient, scope, consent or cost is unclear, ask before uploading or submitting. For advice or examples, keep data local and do not run a paid request.

## H3 Image v1

Read the Phosor bill in `task.billing` alongside `task.usage`. Flat responses use `billing`. List entries use `items[i].billing`. JSON responses and final SSE events include Phosor `billing`. For batches, match `billing.images[i].request_id` to each native job. Check `billing.credits_exact` for net credits and `billing.refunded_credits_exact` for refunds. Missing amounts are unknown. The batch ID is not a native job ID. Use `billing.images[i].billing` for each charge. Generation usage follows native Phosor v1. Images report successful image count. Videos report seconds and reference image count, with audio seconds when supplied. Read charges from `billing`.

Choose one workflow per generation. Use your Phosor key for either route.

- Native async, one image per request (`POST /api/v1/inference/submit`). Run `python3 scripts/phosor_client.py submit "A ceramic cup" --model minimax/h3/text-to-image --width 1024 --height 1024`. Use `status REQUEST_ID`, then `result REQUEST_ID` after completion.
- H3-compatible synchronous (`POST /v1/images/generations`). Send JSON on stdin. Use direct HTTP for streaming.

```bash
echo '{"model":"MiniMax-H3-Image","prompt":"A ceramic cup","size":"1024x1024","n":1}' | python3 scripts/phosor_client.py h3-image
```

The default is one image. Up to 10 images may run in groups. Inspect `usage.generated_images` and every item for a URL or error. Each image is billed separately. Failed submissions are refunded individually. A timeout can still result in charges. Never automatically retry the batch.

## H3 v2 video

Use `h3-v2` for `MiniMax-H3` and `MiniMax-H3-Turbo` video requests. The original New API Hailuo plugin v1.0.0-rc.52 uses `MiniMax-H3` only for this workflow. Never substitute Standard for Turbo or Image without permission.

For the MiniMax H3 official video format, see [H3 v2](references/api.md#minimax-h3-v2). For [New API Hailuo](references/api.md#new-api-hailuo), use the New API token and its task ID.

### Direct H3 v2 CLI

Set `PHOSOR_API_KEY`. Run from the Skill folder. Submit once with the selected v2 request body on standard input. The example creates one paid task. Replace `TASK_ID` with its returned `task_id`.

```bash
python3 scripts/phosor_client.py h3-v2 submit <<'JSON'
{"model":"MiniMax-H3","content":[{"type":"text","text":"An orange cube on a table."}],"duration":4,"resolution":"768P","ratio":"1:1"}
JSON
python3 scripts/phosor_client.py h3-v2 wait video TASK_ID
```

Use `query video TASK_ID` for a single check or `list video` to find recent tasks after an uncertain submission. All operations use the `h3-v2` prefix. The default wait is one hour. Exit 2 with `timed_out` means resume the same wait, never repeat submission. Exit 1 indicates failure or cancellation. Read the final JSON privately because it can contain temporary URLs. These commands do not save task IDs locally. Save your ID before waiting. Only after explicit approval, `h3-v2 delete video TASK_ID --confirm` cancels a queued task or removes a finished record. Removal does not refund a finished task.

**Skill version 2.0.0** · API v1.7.0 · updated 2026-12-21

Two version numbers, on purpose: the skill version tracks this package
(commands, docs, the bundled client), the API version tracks the gateway
contract. A skill release that only rewords docs or fixes the client does not
move the API version, and a gateway change does not force a skill release.

Verify what you installed: `python3 scripts/phosor_client.py --version`

## Quick Start

```bash
: "${PHOSOR_API_KEY:?Set PHOSOR_API_KEY privately first}"

# MiniMax H3 — Text-to-Video
python3 scripts/phosor_client.py submit "A cat walking on a beach" \
  --model minimax/h3/text-to-video --resolution-tier 480p --aspect 16:9 --duration 5

# MiniMax H3 Turbo — same input shape, faster variant
python3 scripts/phosor_client.py submit "A cat walking on a beach" \
  --model minimax/h3/text-to-video/turbo --resolution-tier 480p --aspect 16:9 --duration 5

# MiniMax H3 Image-to-Video (two-step: upload then submit)
python3 scripts/phosor_client.py upload-image photo.jpg
python3 scripts/phosor_client.py submit "The scene comes alive" \
  --model minimax/h3/image-to-video --image-url "images/img-xxx.jpg" \
  --resolution-tier 480p --aspect 16:9 --duration 5

# Choose Turbo for the same image-to-video mode
python3 scripts/phosor_client.py submit "The scene comes alive" \
  --model minimax/h3/image-to-video/turbo --image-url "images/img-xxx.jpg" \
  --resolution-tier 480p --aspect 16:9 --duration 5

# LLM chat with Qwen4-35B-A3B (synchronous, OpenAI-compatible; --stream for live text)
python3 scripts/phosor_client.py chat "Explain recursion in one paragraph." --max-tokens 300

# Check status / get result
python3 scripts/phosor_client.py status <request_id>
python3 scripts/phosor_client.py result <request_id>

# LoRA Upload (custom pre-trained)
python3 scripts/phosor_client.py upload-lora high_noise.safetensors low_noise.safetensors

python3 scripts/phosor_client.py save-lora <lora_id>

# Image Studio: AI product photography (secondary product surface, same API key)
python3 scripts/phosor_client.py upload-image product.jpg
python3 scripts/phosor_client.py studio-suite --image-url "<s3_url from upload>" \
  --layout-types "white_background,lifestyle_scene" --count-per-type 2
python3 scripts/phosor_client.py studio-status <job_id>
```

See [SKILL.md](SKILL.md#image-studio-product--model-photography) for the full Image Studio quick start (clothing/model suite, one-off edits like remove-bg/inpaint/translate).

For reference-to-video, use `minimax/h3/reference-to-video` or
`minimax/h3/reference-to-video/turbo` with one or more reference image/video inputs;
the full MiniMax H3 mode table and limits are in [SKILL.md](SKILL.md#minimax-h3-model-map).

## Requirements

- Python 3.7+ (stdlib only, no pip install needed)
- `PHOSOR_API_KEY` environment variable

## Commands

Run `python3 scripts/phosor_client.py --help` for the available commands, including saved-task recovery.

## Links

- [Phosor AI](https://phosor.ai)
- [API Documentation](https://docs.phosor.ai)


## Price and model coverage

The package includes GPT Image 2 pricing, LTX 2.3 discovery/submit guidance and Qwen4-35B-A3B LLM chat.
See `SKILL.md` and `references/api.md` for units and tier qualifications.
Model API, Image Studio and Drama have separate availability and billing contracts.
A configured rate is not a promise that the corresponding model is open.
Check the version inside your downloaded package. Website and registry release availability may differ.

## Recover saved task records

After upgrading or changing API keys, run `pending-sources` to list saved task files.
Use `import-pending <file>` to check access with the current key and import accessible
records. Original files are preserved. This operation only queries task status;
it does not submit generation jobs. Failed access checks are reported separately.

Reference URL flags accept a JSON array as well as legacy comma-separated values. Use JSON when a URL contains a comma. The `list` command returns the task-ID mapping directly.
