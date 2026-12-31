# pugongying-content-square

**TL;DR:** Read-only CLI / Agent Skill for Xiaohongshu **Pugongying Content Square** (8 boards) and **Note Blogger Square** (multi-dimensional blogger search + filter dictionary lookup). Returns a unified structured JSON envelope for seeding ideas, competitor notes, and influencer selection. Not site-wide keyword search.

**Description (EN):** Fetch commercial-note snapshots from Pugongying Content Square’s 8 boards, or search and filter Xiaohongshu bloggers from Note Blogger Square with live filter dictionaries. Triggers: pugongying, pgy, xiaohongshu, content square, blogger search, influencer marketing. Requires `GUAIKEI_API_TOKEN` for live calls; `--dry-run` works without a key.

## Install

```bash
skillhub install pugongying-content-square --dir ~/.workbuddy/skills
clawhub install pugongying-content-square
```

```bash
node "{baseDir}/scripts/pugongying/content-square-cli.js" --dry-run --type 2 --industry "美妆个护" --limit 10
node "{baseDir}/scripts/pugongying/blogger-search-cli.js" --dry-run --keyword "咖啡" --fans-count "10000:50000" --limit 10
node "{baseDir}/scripts/pugongying/blogger-filters-cli.js" --dry-run --key content_tags --search "美妆"
```

Paid data via GUAIKEI (`GUAIKEI_API_TOKEN`, monthly cap 10 items per call for both Content Square and Blogger Search; filter dictionary lookup is free). Skill itself is free. Content Square and Blogger Search wait up to 120s by default (`--max-wait` 10–900); on `TIMEOUT` / `NETWORK_ERROR`, resume with `--id <request.id>`. See `readme.md` / `SKILL.md` for Chinese ops detail.
