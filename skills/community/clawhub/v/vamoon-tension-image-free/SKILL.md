---
name: vamoon-tension-image-free
version: "1.0.1"
description: "High-tension cross-border e-commerce product visual starter skill & VaMoon Cloud Image MCP guide. Works unlimited with your own local/agent image model at zero backend cost, or connects to https://portal.safesellai.com/mcp-image for free sample templates, planning, 1 free lifetime cloud render + permanent packs from ¥9.9 / 7 images."
homepage: "https://portal.safesellai.com/mcp-image-connect"
tags:
  - ecommerce
  - product-photography
  - image-generation
  - cross-border
  - mcp
  - vamoon
---

# VaMoon Cross-Border AI Image — High Tension (Starter + Cloud Engine)

Create faithful, high-tension commercial product visuals (main image, single-action lifestyle scene, and feature shot) for cross-border e-commerce listings (Amazon, Walmart, Ozon, AliExpress, eBay, TikTok Shop).

## 0. Execution Mode & Connection Self-Check

1. **Default Mode (Unlimited · Zero Backend Cost)**: Use the user's own built-in/configured image generation tool first (unlimited runs on the user's own model tokens). Do not assume VaMoon Cloud MCP is connected unless `vamoon_image_*` tools are present in the session.
2. **Optional Full Methodology Skill (WorkBuddy)**: For 7-image commercial sets, 15 visual family recipes, 5 category typography cards, spatial lettering, dual-original review, and targeted text-only repair (also using your own model tokens), subscribe to **`【VaMoon 跨境AI生图】-高张力`** on WorkBuddy (**¥29 / month**, independent from cloud image packs).
3. **Optional High-Precision Cloud Mode (`https://portal.safesellai.com/mcp-image`)**:
   - Check if `vamoon_image_quota` is registered in the current session.
   - If connected: call `vamoon_image_quota` (free), `vamoon_image_skill_guide({ topic: "templates" })` (free official sample templates), and `vamoon_image_plan` (0 quota spent) first, then run `vamoon_image_generate({ dryRun: true })` to quote before spending, and pass a stable `requestId` on actual generation.
   - Quota & packs: **1 free high-fidelity cloud render per new account (lifetime limit: 1)**, free-first consumption, automatic refund on render failure, optional permanent packs (`pack_starter`: ¥9.9 / 7 images; `pack_35`: ¥49 / 35 images; `pack_100`: ¥139 / 100 images; `pack_500`: ¥689 / 500 images).
   - If not connected and the user wants cloud rendering: guide them to connect Streamable HTTP MCP endpoint `https://portal.safesellai.com/mcp-image` (supports OAuth 2.1 DCR + PKCE or Portal API Key from `https://portal.safesellai.com/mcp-image-connect`). **Never fabricate quota numbers, job IDs, or output URLs when disconnected.**

## 1. Faithful Product Visual Workflow

1. **Product Identity Lock**: Inspect the user's actual product photo first. Lock exact silhouette, colorway, hardware finish, item count, packaging, and authentic original markings. Separate staging props (plants, mugs, phones) from the sold item. Never invent hidden parts, specs, or unverified claims.
2. **Shot Strategy**:
   - `main`: Recognition-first clean product visual with accurate material texture and grounded real support. No ad headlines, fake badges, or invented props.
   - `scene`: One credible human/environment action that proves real usage without hiding the product.
   - `feature`: Build non-text tension first (depth/scale contrast, real directional lighting, physical material interaction) before placing short approved copy.
3. **Visual Self-Review**: Always inspect the generated output against the original product photo at full resolution and thumbnail scale (~200px). Mark any unverified detail as `unknown`; never pretend an image was generated if no image tool ran.

## 2. MCP Client Quick Setup (`https://portal.safesellai.com/mcp-image`)

```json
{
  "mcpServers": {
    "vamoon-image": {
      "type": "streamableHttp",
      "url": "https://portal.safesellai.com/mcp-image",
      "headers": {
        "Authorization": "Bearer ${VAMOON_IMAGE_API_KEY}"
      }
    }
  }
}
```

- Connect & generate your personal key: https://portal.safesellai.com/mcp-image-connect
- Privacy policy: https://portal.safesellai.com/privacy
- Terms of service: https://portal.safesellai.com/terms
