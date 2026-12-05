# Mega-Visualizer

**Prompts that make AI footage look like a real phone video.** Paste an ad script, and Mega-Visualizer
breaks it into shots, offers picture ideas for each one, and writes the image and video prompts, in a fixed
field order with tested realism wording, so the people, the product and the light look filmed, not
generated.

Version 1.0.0

## What you get
- **The skill** (`SKILL.md`): the method from script to finished prompts, the prompt rules, and how to fix a
  result you don't like.
- **Prompt skeletons** (`references\prompt-skeletons.md`): the field order for image and video prompts.
- **Realism tails** (`references\tails.md`): tested closing wording for a casual phone look, used word for
  word.
- **Worked examples** (`references\gold-examples.md`): complete prompts to copy the pattern from.
- **Brand rules template** (`references\brand-rules.md`): fill it in once per product, so every prompt
  treats your product the same way.
- **Generation guide** (`references\magnific-pipeline.md`): models, settings and costs on Magnific.

## How it works
1. Paste a script or a hook, or describe the ad.
2. Claude cuts it into shots and offers picture options for each.
3. You pick ("1: 2; 3: 1&4; 5: skip"), and Claude writes the reference, image and video prompts.
4. If a result looks off, describe what's wrong and Claude rewrites the prompt with the reason.

Products are never described in words. They come from your real photos or footage, attached as a reference
and tagged `@Product`, so the product looks like itself in every shot.

## What you need
- Claude with skills: the Claude desktop app, Claude Code, or claude.ai
- For generating inside Claude: a Magnific account with MCP access (the prompts also work if you paste them
  into your generator by hand)

## Install
- Claude desktop app or Claude Code: copy the `mega-visualizer` folder into `%USERPROFILE%\.claude\skills\`.
- claude.ai: upload the zip as a skill in your settings.
- Then fill in `references\brand-rules.md` for your product.

## Quick start
- "Here's my script: ... Build the prompts."
- "Give me visual options for hook A."
- "Shot 3 looks fake. Redo the prompt."

## Works with Mega-AI Ad Automation
Mega-AI Ad Automation (sold separately) runs the whole production, from script to delivery. With both
installed, its shot map and Blender previews decide each frame, and Mega-Visualizer writes the prompts.

## License
For the person who bought it, including commercial work for you and your clients. No reselling or sharing.
See `LICENSE.txt`.
