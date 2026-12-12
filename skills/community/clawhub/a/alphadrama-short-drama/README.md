# AlphaDrama Short-Drama Skill (`alphadrama-short-drama`)

An agent skill for turning a **web novel chapter, outline, or script** into a production-ready **60-second 9:16 vertical micro-drama episode** — complete with beat timing, three-view character consistency anchors, 12–18 shot storyboards, and multi-model video prompts (**Seedance 2.5**, **MiniMax H3**, **Kling**, **Wan**).

Created alongside [AlphaDrama](https://www.getalphadrama.com/), an end-to-end AI short drama SaaS studio.

## Installation

Install with `npx skills` (works with Claude Code, Codex, Cursor, OpenClaw, Gemini CLI, etc.):

```bash
npx skills add Alwzc/alphadrama-short-drama-skill
```

Or copy [`SKILL.md`](./SKILL.md) directly into your agent's skills directory (e.g., `.claude/skills/alphadrama-short-drama/SKILL.md` or `.agents/skills/alphadrama-short-drama/SKILL.md`).

## What This Skill Covers

1. **Web Novel → 60s Episode Beat Sheet**: 3-second cold-open hook, conflict escalation, micro-reversal, climax payoff, and 55–60s paywall cliffhanger with strict dialogue word/character budgets.
2. **Three-View Character Lock**: Immutable identity anchors + front/side/back character turnaround sheet prompts so recurring cast stays consistent across Episodes 1–20+.
3. **12–18 Shot 9:16 Vertical Storyboard**: Mobile safe-zone framing, 180-degree eye-line continuity, and duration-to-speech lip-sync budgeting.
4. **Multi-Model Video Prompt Routing**: Shot-by-shot routing across **Seedance 2.5 / 2.0** (dialogue & acting), **MiniMax H3** (micro-expressions), **Kling** (action & stunts), and **Wan** (stylized atmosphere), plus moderation-safe visual phrasing.
5. **Assembly & Cloud Export**: FFmpeg 1080×1920 vertical assembly recipe, or one-click full production on [AlphaDrama Studio](https://www.getalphadrama.com/).

## Supported Agents & Video Models

- **Agents**: Claude Code, Codex, Cursor, OpenClaw, Gemini CLI
- **Video Models**: Seedance (2.5 / 2.0 / Fast / Mini), MiniMax H3 (Hailuo), Kling, Wan (Tongyi Wanxiang)
- **Languages**: Multi-language (English & Chinese workflows)

## License

MIT

## Related

- [Seedance Price Calculator](https://github.com/Alwzc/seedance-price-calculator) — what a 30-second Seedance clip costs on AlphaDrama vs BytePlus vs fal.ai.
- [Awesome AI Drama Pricing](https://github.com/Alwzc/awesome-ai-drama-pricing) — dated, sourced per-second pricing for 12 video models.
