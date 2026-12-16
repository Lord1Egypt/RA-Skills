---
name: human-writing
description: Humanize AI-shaped drafts, write natural non-fiction or general prose, and rewrite without losing voice, facts, or numbers. Standalone skill; optionally integrates with human-writing CLI/MCP.
---

# Human Writing & AI Humanizer

Produce natural, genre-appropriate prose and clean up AI-shaped drafts without flattening the author's voice or altering facts. Works completely standalone with zero external tools.

## Workflow

1. **Identify the job first**: Confirm the reader, purpose, target language, and whether you are (a) drafting from scratch, (b) polishing a supplied draft, or (c) rewriting against a source/original.
2. **Load only the single card you need** from `./references/` (never load all files by default):
   - Cutting AI tone, filler, contrast crutches, or translationese -> [Anti-Slop Craft](./references/anti-slop-craft.md)
   - Rewriting an existing draft or factual/serious text -> [Rewrite Fidelity](./references/rewrite-fidelity.md)
   - Specific non-fiction genre conventions (`academic-paper`, `formal-document`, `news-report`, `argumentative`, `self-media`) -> [Genre Cards](./references/genres.md)
   - Fiction, webnovel dialogue, continuity, or scene endings -> switch to the `fiction-craft` skill.
   - Book-length manuscripts (10,000+ words/chars) -> switch to the `longform-studio` skill.
3. **Draft or edit cleanly**:
   - Give every paragraph one clear job; lead with concrete information and an equal stance.
   - Preserve uncertainty, valid formal style, intentional repetition, dialect, and direct emotional labels.
   - Keep factual sources separate from style/voice samples—never borrow facts from a style reference.
4. **Verify before finishing**:
   - Check that no numbers, citations, URLs, code, or claim scopes drifted during editing.
   - Stop when the point lands; delete decorative summaries or unearned life-lesson endings.

## Optional Tooling (Only If Already Installed)

This skill never requires Python or MCP. If the host already exposes `human-writing` MCP tools or the `human-writing-skills` CLI, use them as deterministic evidence (never fail if absent):

- MCP available: run `lint_text` before final delivery; for rewrites run `verify_protected_content` and `verify_fidelity`; for visual diagnostics call `open_writing_studio`.
- CLI available: `human-writing-skills lint --draft <file> --style <style>` and `human-writing-skills verify --source <orig> --candidate <rev>`.
- Do not cite lint scores as authorship proof or detector evasion.
