---
name: imagifly-compare
metadata: {"openclaw":{"homepage":"https://imagifly.net/docs/agents/cli","requires":{"bins":["node"]},"envVars":[{"name":"IMAGIFLY_API_KEY","required":false,"description":"Optional alternative to CLI login. Generation with an API key requires a paid plan and consumes credits."}],"install":[{"kind":"node","package":"@imagifly/cli","bins":["imagifly"],"label":"Install the Imagifly CLI for online comparisons"}]}}
description: Compare one text prompt across 2–8 Imagifly image models, quote credit costs, and make a labeled comparison sheet with the originals. Use for multi-model image tests, 横评, 同词多模型生图, or requests like 用 GPT、香蕉、豆包各画一张拼在一起. Can also assemble existing local outputs without generating.
---

# Imagifly Compare

Reply in the user's language. Keep the same prompt, ratio and requested tier for every model. Preserve the order the user gave. If they just want to compare specifications or prices, stop after the quote. For existing images go straight to the local sheet step.

## Plan

Use the helper at `scripts/compare.cjs` relative to this file. In the examples `COMPARE` is its absolute path. Run from the user's working directory. Keep prompts, plans, job IDs and originals in a private working area outside the skill.

The helper needs Node.js 20+ and the `imagifly` command from `@imagifly/cli` for online work. Use the user's existing CLI login or configured `IMAGIFLY_API_KEY`. If authentication fails, point them to `imagifly auth login`. Never request a key in chat. The CLI can attempt daily check-in even on a catalog lookup. Image generation with an API key requires an active paid plan and consumes credits.

Write the agreed text verbatim to a UTF-8 prompt file. Check `imagifly models image` for current IDs when mapping names. GPT, 香蕉 and 豆包 usually mean `gpt-image-2`, `nano-banana-2` and `doubao-seedream-5-5`. Do not substitute an unavailable model. Propose this trio when no models were named. Choose 16:9 for wide banners or 1:1 for squares unless specified.

```sh
node "$COMPARE" plan --prompt-file prompt.txt --models gpt-image-2,nano-banana-2,doubao-seedream-5-5 --ratio 16:9 --out banner-round-1
```

Use a new directory each time. The plan fetches live prices and stores the prompt locally without submitting a generation. The catalog quotes the default tier only. This version quotes common default 1K text-to-image runs. If the request requires reference images, edits, or higher tiers, explain the limitation before changing scope.

Show the prompt, aspect ratio, tier, model labels, one image per model, estimated credits per image and total. Explain that generation sends the prompt to Imagifly. **Wait for explicit user approval of that quote.** A plan ID identifies the inputs, it does not grant permission.

## Generate and recover

Check that `sharp` is available before running. If missing, install the pinned dependency with `npm install --prefix "$SKILL_DIR" --ignore-scripts --no-audit --no-fund` when permitted, where `SKILL_DIR` contains this file. Existing local images need only Node and sharp.

After approval, pass the exact plan ID from the quote. The helper rechecks prices, submits one job per model in sequence, records IDs in `jobs.json` and downloads the original files. If the quoted terms change, show a fresh quote and ask again.

```sh
node "$COMPARE" run banner-round-1 --approve "$PLAN_ID"
```

Exit code 2 means an incomplete comparison. Check the job statuses and retain successes. For pending IDs after a timeout or a download problem, use the following command. It never submits new jobs.

```sh
node "$COMPARE" resume banner-round-1
```

If a submission is uncertain, check `imagifly image history --limit 10` locally for the corresponding prompt, model and time. Avoid exposing unrelated history. Recover a verified job with `imagifly image get --id "$ID" --out "$FILE"`. Never retry generation automatically. Tell the user which requests failed or were left unsubmitted. Get fresh approval for any remaining charges.

## Local sheet

For previously saved files or a hand-recovered batch, use the original model labels in the chosen order. Choose a new JPEG path.

```sh
node "$COMPARE" sheet --item "GPT-Image-2.6=gpt.png" --item "Nano Banana 3=banana.png" --out comparison.jpg
```

If the user prefers their configured Imagifly MCP connection, use `list_image_models` for the same quote and approval step. After approval call `generate_image` once per model with the same prompt, ratio and resolutionTier. Save each generation.id immediately, poll `get_image_generation` with that id, and download the first successful image for each model locally before using `sheet`. Keep signed URLs and credentials private. Use one submission method per job.

## Deliver

Show the sheet and link the full-size originals. Check the dimensions of the returned files. A shared 1K tier can yield different pixel sizes. Flag missing models or changed settings. Before commenting on visual quality, inspect every original against the user's actual criteria. Keep labels to model names and leave costs, branding and timing off the image.
