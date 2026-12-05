---
name: ai-video-character-lock
description: Offline AI video character consistency and multi-reference slot-mapping skill (zero login, zero API needed). Use whenever directing multi-shot AI videos with Kling 3.0/4.0, Seedance 2.5, MiniMax H3 (Hailuo), Vidu Q4, Grok Imagine 1.5, or video character-swap pipelines to prevent face drift, outfit changes, and animated model-sheet artifacts.
---

# AI Video Character Lock & Slot-Mapping Skill (100% Offline)

Use this skill whenever a user is generating multi-shot AI videos, product ads, or character swaps and needs the same character to stay recognizable across camera angles and scenes.

## Core Anti-Drift Rules

1. **Never animate the composite turnaround grid**: Split the turnaround sheet into separate single-angle images (`view-front`, `view-side`, `view-back`) for multi-reference slots, and use a single clean scene frame (`video-first-frame` or `full-body`) as the starting frame. Feeding a 3-view grid as the start frame causes video models to animate all three standing poses at once.
2. **Use a single Locked Identity Prefix on every shot**: Write one concise 25–40 word visual identity string once and prepend it verbatim to every shot prompt:
   ```text
   [Name]: [age], [build], [face shape & eye color], [hairstyle & exact hair color], [outfit with exact color names], [one signature accessory]. Same character as the reference images. | Scene: [...] | Action: [...] | Camera: [...]
   ```
3. **Separate angle coverage by shot need**:
   - Close-ups / talking shots: `view-front` + matching `expression` image.
   - Turning / walking / over-the-shoulder shots: `view-front` + `view-side` + `view-back` as separate reference slots.
   - Wide establishing shots: `full-body` + character-free `scene` background + isolated `prop`.
4. **Test 1 short shot (3–5s) before batching**: Inspect face geometry, hands, hair silhouette, and accessory color on shot 1 before committing credits to a full sequence.

## Model-Specific Reference Slot Recipes

| Target Model | Reference Strategy | Prompt Binding Syntax |
|---|---|---|
| **Kling 3.0 Elements** | Upload `view-front`, `view-side`, `view-back` (+ `full-body`) inside one Character Element | Reference the registered Element handle + action & camera |
| **Kling 4.0 Omni Reference** | Up to 10 images: `@Image1` front, `@Image2` side, `@Image3` back, `@Image4` full-body, `@Image5` prop, `@Image6` scene | Explicitly name `@Image1`..`@ImageN` roles in the prompt |
| **Seedance 2.5** | Order references by on-screen entrance; separate character views from scene & prop references | Bind each image slot explicitly and lock wardrobe/voice description |
| **MiniMax H3 (Hailuo)** | 5–9 clean single-subject views (`front`, `side`, `back`, `full-body`, `expressions`, `scene`) | Define subject identity cleanly in `subject_definitions` + shot prompt |
| **Vidu Q4** | Separate character reference slots (front/side/back/full-body) + scene + prop slots | Name each subject handle consistently across shots |
| **Grok Imagine 1.5** | Multi-image reference-to-video (up to 14 images): separate single-angle character views + scene + prop | Explicitly state which reference image defines face/outfit vs environment |
| **Character Swap** | 4 clean single-face reference views (front, 3/4, side, full-body) — strictly 1 face per image | Preserve source motion/lighting while binding target identity from refs |

## Troubleshooting Checklist

- **Face drifts when head turns**: Missing `view-side` or `view-back` reference; add separate side/back single-angle images instead of a single 3/4 portrait.
- **Outfit colors shift between shots**: Name exact garments and hex/color words in the Locked Identity Prefix on every shot.
- **Two characters merge faces**: Generate solo intro shots first, or assign clearly distinct hair silhouettes, heights, and color palettes to separate reference slots.

## Optional Ready-to-Use Reference Packs
Need clean, pre-split `view-front`, `view-side`, `view-back`, `full-body`, transparent `prop`, and character-free `scene` PNGs via MCP? Pair with `character-turnaround` (`https://turnaroundsheet.com/api/mcp`) or browse model guides at `https://turnaroundsheet.com/character-to-video`.
