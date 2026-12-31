---
name: getapi-image
description: Compare GetAPI image models, estimate USD cost, generate or edit images (Nano Banana, GPT-Image, Seedream, MiniMax H3, Qwen), and audit generation receipts.
license: MIT
metadata:
  author: getapi-pro
  version: "1.0.0"
  homepage: https://getapi.pro/skills/getapi-image
---

# GetAPI Image Generation and Editing

Generate or edit images via `getapi-mcp-server` with live model selection, mandatory pre-flight USD estimation, user approval before billing, optional local saving, and receipt auditing.

## When to Use

- The user asks to generate, edit, or compare images using GetAPI models (such as `google/nano-banana-3`, `openai/gpt-image-2.5-sunburst`, `bytedance/seedream-5.5`, `minimax/minimax-h3-image`, or Qwen Image).
- The user wants to save generated images locally or verify the settled USD charge of a previous image request via `generation_id`.
- Do not trigger for video generation (use `getapi-video`), pure pricing lookups across non-image models (use `getapi-pricing`), or image-only analysis tasks that do not call GetAPI.
- If the user only asks for prompt ideas or creative direction, write the prompt directly without calling generation tools.

## Prerequisites

- MCP server `getapi-mcp-server` configured via `npx -y getapi-mcp-server`.
- **Keyless steps**: `getapi_list_models` and `getapi_compare_pricing` work without an API key.
- **Billable steps**: `getapi_generate_image` and `getapi_get_generation_receipt` require `GETAPI_API_KEY` set in the MCP server environment (`https://getapi.pro/keys`). Never ask the user to paste an API key into chat, logs, or tool arguments.
- For reference image editing, pass only local file paths or HTTPS URLs explicitly provided by the user.

## Workflow

1. **List available image models** with `getapi_list_models({ kind: "image", limit: 50 })`. Keep exact model IDs including provider prefixes (for example `google/nano-banana-3`). If the user did not specify a model, suggest up to three options returned by the catalog and ask them to pick.
2. **Estimate cost before generating** with `getapi_compare_pricing({ model_ids: [selected_model], usage: { images: count } })`. Show the selected model, planned dimensions or tier, reference images to be sent, exact tool-returned USD rate, and estimated cost.
3. **Wait for explicit user confirmation** before calling `getapi_generate_image`. If the user only asked for a quote or preview, stop after step 2.
4. **Generate or edit once** by calling `getapi_generate_image` with only applicable parameters:
   - `model`: exact live image model ID (default `google/nano-banana-3`)
   - `prompt`: non-empty image generation or editing prompt
   - `image_size`: `"1K" | "2K" | "4K"` (for Nano Banana / MiniMax H3 Image)
   - `aspect_ratio`: `"1:1" | "16:9" | "9:16" | "4:3" | "3:4"` (for Nano Banana / MiniMax H3 Image)
   - `qwen_size`: string such as `"1024*1024"` or `"1664*928"` (for Qwen Image models)
   - `openai_size`: string such as `"1024x1024"` or `"1536x1024"` (for OpenAI GPT-Image models)
   - `reference_image_paths`: optional array of up to 5 local image paths explicitly authorized by the user
   - `reference_image_urls`: optional array of up to 5 public HTTPS image URLs for models that accept URLs (for example Qwen / MiniMax)
   - `output_path`: optional local path to save the finished image file
5. **Report exact output and receipt ID**. Return `savedPath` (when saved), `imageUrl`, `sizeBytes`, and `generationId`. Never invent URLs, local paths, or costs.
6. **Audit billing or handle uncertain outcomes** using `getapi_get_generation_receipt({ generation_id })`. If generation times out or returns an ambiguous error, do not retry blindly; check the receipt first and explain what is confirmed.

## Examples

### Pre-flight pricing and text-to-image generation

```text
User request: Generate a 16:9 2K editorial coffee bag photo using google/nano-banana-3 and save it to ./out/coffee.png. Quote the cost first.
Step 1: getapi_compare_pricing({ model_ids: ["google/nano-banana-3"], usage: { images: 1 } })
Step 2: Present the live USD rate and wait for the user to approve.
Step 3 (after approval): getapi_generate_image({
  model: "google/nano-banana-3",
  prompt: "Editorial studio photograph of a matte dark-green coffee bag on wet slate with soft morning window light, shallow depth of field, no watermark",
  image_size: "2K",
  aspect_ratio: "16:9",
  output_path: "./out/coffee.png"
})
Expected output: Real imageUrl or savedPath, byte size, and generationId for receipt verification.
```

### Multi-reference image editing

```text
User request: Edit ./assets/bottle.png onto a sunlit limestone pedestal using bytedance/seedream-5.5. Save to ./out/bottle-scene.png.
Step 1: Confirm the reference image path with the user and quote via getapi_compare_pricing.
Step 2 (after approval): getapi_generate_image({
  model: "bytedance/seedream-5.5",
  prompt: "Place the bottle from the reference image on a sunlit limestone pedestal with soft natural shadows, keep the label unchanged",
  reference_image_paths: ["./assets/bottle.png"],
  output_path: "./out/bottle-scene.png"
})
```

### Audit settled USD charge

```text
User request: Verify how much generation ID gen_abc123 actually cost.
Tool call: getapi_get_generation_receipt({ generation_id: "gen_abc123" })
Expected output: Exact settled USD charge, token or unit details, and status returned by /v1/generation.
```

## Limitations

- Remote generated media links expire after 24 hours by default; pass `output_path` or advise the user to download outputs promptly.
- `reference_image_paths` and `reference_image_urls` each accept at most 5 entries per call in `getapi-mcp-server@0.2.1`.
- Never fall back to placeholder SVGs, Python drawings, or unrelated image tools if `getapi_generate_image` is unavailable or returns an error.
- Never hardcode image prices from memory; always read live USD rates from `getapi_compare_pricing`.
- For the optional Ed25519-signed local runtime with OS keychain credential isolation, see [getapi.pro/skills/getapi-image](https://getapi.pro/skills/getapi-image).
