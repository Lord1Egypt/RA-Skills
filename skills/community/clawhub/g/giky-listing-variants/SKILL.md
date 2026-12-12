---
name: giky-listing-variants
description: "A merchandising team needs mockups for approved colorways before a photo shoot. Uses Giky API image-to-image with a live quote and an approval step."
license: MIT-0
---

# SKU variant board

Use this workflow when a user asks for the following outcome. A merchandising team needs mockups for approved colorways before a photo shoot.

**Service** [Giky API](https://gikyapi.com/) · [Model catalog](https://gikyapi.com/api/catalog) · [Hosted MCP setup](https://gikyapi.com/mcp-server/)

## Inputs

One packshot, real color swatches, variant IDs and unchanged details. Work from the supplied brief and ask for any missing detail that affects the quote or the review.

## Workflow

1. Prepare the brief. Keep the reference angle and material. Use one brief per approved variant. Treat color fidelity and variant mapping as review criteria.
2. Use the Giky MCP endpoint `https://gikyapi.com/mcp`. Call `list_models` for the media kind and `get_model` for an available model with a `image-to-image` schema. The example candidate is `seedream-5-lite`. Read its current capabilities, required fields and exact price row. Replace the example reference URL with the approved input. Supply only fields allowed by the live schema. The catalog and these discovery tools are public.
3. Return a plan and itemized USD and credit quote before any generation. Match operation, resolution, duration and all row conditions. Multiply second-based rates by duration and include any applicable per-input-image fee. If a price or setting is ambiguous, finish the plan and resolve the mismatch before quoting a runnable task.
4. For an approved run, use a privately authenticated MCP connection (OAuth with task write/read permissions and adequate allowance, or a Giky API key in client secret settings). Submit each approved item with `create_task` using `confirm_charge: true` and a stable unique `idempotency_key`. Keep the original key and payload for uncertain submissions. Track the task ID with `get_task` and collect returned output URLs after success.
5. Return images keyed to variant IDs, with a note where swatch fidelity needs human approval. For a quote-only request return the plan, live settings and quote. For a failed task return the recorded status and error plus any completed outputs.

## Example model input

```json
{
  "prompt": "Keep the bag construction, hardware and angle. Change only the fabric to the approved navy swatch description. Keep the studio light neutral.",
  "aspect_ratio": "1:1",
  "resolution": "2K",
  "image_urls": [
    "https://example.com/approved-reference.png"
  ]
}
```

## Authentication, cost and limits

Generation uses prepaid credits at 100 credits per USD. Account balance, current availability, model feature constraints, OAuth allowance and content review can affect execution. Direct REST integrations require a Giky API key. Keep credentials out of prompts and output. Save approved results promptly to user-controlled storage and leave external publishing to the user. See https://gikyapi.com/docs/mcp/ and https://gikyapi.com/docs/billing/.
