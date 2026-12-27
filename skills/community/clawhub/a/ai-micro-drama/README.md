# ai-micro-drama

A Claude skill that takes you from an idea to a posted vertical AI micro-drama series, made with any popular AI video generator: Higgsfield, Kling, Seedance, Veo, Grok Imagine, MiniMax Hailuo, Wan, Runway, Luma and others. It covers genre research, titles, a series bible, character and location reference images, shot plans, copy-ready video prompts, an edit checklist and an upload package.

## What's inside

```
ai-micro-drama/
└── SKILL.md    # the whole workflow: generator profiles, production spec, stages, prompt templates, story rules
```

The skill works one stage per reply and stops for your approval before anything that spends generation credits.

## Works with your video generator

Stage 0 asks which tool and model you use, checks its current limits (clip length, 9:16, native audio, reference images, voice references) and fits the clip plan and prompts to it. The skill includes a reference table of popular models as of December 2026, and covers platforms that host several models, such as Higgsfield. For models without native audio, it adds a separate voice and lip-sync step.

## Install

**Any agent (skills CLI, listed on [skills.sh](https://skills.sh)):**

```bash
npx skills add aimwear23/ai-micro-drama
```

**Claude apps (claude.ai / desktop):** zip the `ai-micro-drama` folder, then add it under Settings → Capabilities → Skills.

**Claude Code:** copy the folder into `~/.claude/skills/` (personal) or `.claude/skills/` in a project:

```bash
git clone https://github.com/aimwear23/ai-micro-drama.git ~/.claude/skills/ai-micro-drama
```

## Try it

- "Which micro-drama genres are doing well right now? Pick one for me."
- "Give me 5 titles for a revenge drama about a cleaner who inherits the company."
- "Write the series bible for 'The Maid Owns the Tower'."
- "I use Higgsfield with Seedance. Make the shot plan and prompts for episode 1."
- "Switch the series from Veo to Kling and redo the clip plan."

## Production spec

Vertical 9:16, 2-minute episodes and 3 episodes per series by default. Clip length follows your model (up to 15 seconds by default), so a 2-minute episode is 8 clips at 15 seconds or 15 clips at 8 seconds. Every clip uses reference images so faces, wardrobe and sets stay consistent.

## Principles

All characters are original and fictional: no real people, celebrities, existing franchises or brand logos. Every upload carries the platform's AI-generated content label, and each series is a distinct story with its own cast.

## License

MIT
