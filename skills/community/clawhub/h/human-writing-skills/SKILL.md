---
name: human-writing-skills
description: Multilingual AI humanizer and writing toolkit for natural prose, fiction craft, and long-form continuity. Routes to human-writing, fiction-craft, and longform-studio; pairs optionally with CLI/MCP.
---

# Advanced Human Writing & AI Humanizer

Choose the smallest skill needed for the task. All three modular skills under `skills/` work standalone with zero Python installation; when the plugin/MCP server (`human-writing-mcp`) or CLI (`human-writing-skills`) is installed, pair them with deterministic linting, fidelity checks, and the **Human Writing Studio** UI (`open_writing_studio`).

## Skill Routing

| Task | Skill | Scope |
| :--- | :--- | :--- |
| General writing, de-AI cleanup, rewrite fidelity, news/academic/formal/self-media | [`human-writing`](skills/human-writing/SKILL.md) | 去AI味、AI文本润色、风格对齐、语义保真审查 |
| Fiction & webnovels: dialogue, subtext, physical continuity, character ledger, earned endings | [`fiction-craft`](skills/fiction-craft/SKILL.md) | 小说润色、小说续写、人物对白审查、生硬结尾审查、AI式结尾审查 |
| 10,000+ char/word outline drafting, multi-agent queues, whole-book chunked audits | [`longform-studio`](skills/longform-studio/SKILL.md) | 多Agent长篇写作、大纲驱动、分块审查、全书一致性 |

## Two Deliberate Layers

1. **Skills Layer (`skills/<name>/SKILL.md`)**: Lean, token-efficient craft instructions and progressive-disclosure `references/`. Zero runtime dependencies.
2. **Executable Plugin / CLI Layer (`humanwriting/`)**: Optional deterministic checks (`lint_text`, `get_style_statistics`, `verify_protected_content`, `verify_fidelity`), verified multi-agent long-form queues (`plan_long_form_writing`, `plan_long_form_audit`), and the interactive **Human Writing Studio** MCP App / DSH Web view (`open_writing_studio`).

Never invent facts, borrow truth from style samples, or claim detector evasion / authorship proof from lint scores.
