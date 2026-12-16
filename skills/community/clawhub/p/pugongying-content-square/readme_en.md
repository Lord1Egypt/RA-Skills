# pugongying-content-square

**TL;DR:** Read-only CLI / Agent Skill for Xiaohongshu **Pugongying Content Square** (8 boards). Returns a structured JSON envelope of commercial-note snapshots for seeding ideas, competitor notes, and influencer placement research. Not site-wide keyword search.

**Description (EN):** Fetch hot commercial notes from Pugongying Content Square’s 8 boards (product seeding, lead gen, e-commerce, collab, etc.). Triggers: pugongying, pgy, xiaohongshu, content square, influencer marketing. Requires `GUAIKEI_API_TOKEN` for live pulls; `--dry-run` works without a key.

## Install

```bash
skillhub install pugongying-content-square --dir ~/.workbuddy/skills
clawhub install pugongying-content-square
```

```bash
node "{baseDir}/scripts/pugongying/content-square-cli.js" --dry-run --type 2 --industry "美妆个护" --limit 10
```

Paid data via GUAIKEI (`GUAIKEI_API_TOKEN`). Skill itself is free. See `readme.md` / `SKILL.md` for Chinese ops detail.
