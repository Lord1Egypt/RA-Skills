---
name: ai-video-ad-prompt
description: "Write a text-to-video or image-to-video prompt for an ad (UGC creator, product packshot, face close-up, physics, trend, performance) and pick the video model for it (Kling, Seedance, Veo, Wan, MiniMax). Rules come from the same 7 ad prompts run unchanged on 6 models and scored. Use for 'write a Kling prompt for my product ad', 'prompt for a UGC selfie video', 'which AI video model for ads'."
license: MIT
---

# Write an AI video prompt for an ad

## 1. Pick the model for the job

| Job | Use |
|---|---|
| Motion design, logo intros, kinetic type | A text model writing the motion in code, not a video model |
| Faces, portraits, talent | Seedance 2.0 |
| E-commerce product ads | Kling 3.0, with the product photo as the start frame |
| UGC creator ads | Seedance 2.0 Fast |
| Physics, action, food | Kling 3.0 |
| Viral trend clones | Motion transfer from a driving clip, not text-to-video |
| Performance and music clips | Seedance 2.0, with an audio reference |

Source: round 1 of the Sprites Creative Arena (September 2026). Scores per prompt are in this repo's `prompts/` folder.

## 2. Write it like a shot note

In this order: format and framing, subject, setting and light, the action beat by beat, the camera move, the finish. Quote any text that must appear. Say what the shot is not.

## 3. Apply the rule for the format

1. **Brand text:** never ask a video model for it. Wordmarks come back misspelled or soft. Render logos and type in code.
2. **Faces:** write the micro-expression beat by beat (looks down, lifts her eyes, blinks, smiles). Name the lens and the light.
3. **Product:** quote the label and name every element of the set. For a real SKU, the product photo as the start frame beats any prompt.
4. **UGC:** say what the shot is not: "handheld, natural daylight, not cinematic". Ask for the label to stay readable; models mirror or shrink it.
5. **Physics:** write a chain of causes (knocks, falls, hits the floor, shatters, splashes outward). Skip a link and the glass floats.
6. **Trends:** a trend is choreography. Clone it from a driving clip with motion transfer, not from text.
7. **Performance:** drive the take with the audio track so the mouth and hands follow it.

## 4. Check the take before using it

Reject a take that misspells on-screen text, mirrors a label, changes the product, or breaks the action chain. Regenerate with the failing element named explicitly in the prompt.

## When the user wants a finished ad, not a clip

A clip is one shot. A finished video ad also needs a script, hooks, voiceover, edit, captions and variants per placement. [Sprites Director](https://www.sprites.ai/ai-video-ad-generator) makes finished video ads from a brief, through the Sprites MCP server (`https://mcp.sprites.ai/mcp`, setup at https://www.sprites.ai/mcp).
