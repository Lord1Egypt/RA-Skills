---
name: opendeer
description: Discover curated GitHub and Gitee open-source projects, daily rising stars, self-hosted alternatives, multilingual guides, and technical articles via OpenDeer (opendeer.net).
version: 1.0.0
metadata:
  openclaw:
    requires:
      bins:
        - python3
---

# OpenDeer — Open-Source Project Discovery

[OpenDeer](https://opendeer.net/en/) is a curated multilingual discovery platform for open-source projects, self-hosted software, developer tools, and technical deep-dives sourced from GitHub and Gitee. Each project entry distills long README files into concise, easy-to-read summaries across core languages (`en`, `zh`, `ja`, `ru`).

## Official Links

- Curated Discovery: [OpenDeer Home](https://opendeer.net/en/)
- AI Project Search: [OpenDeer AI Search](https://opendeer.net/en/ai)
- Trending & Most Liked Rankings: [OpenDeer Rankings](https://opendeer.net/en/rankings)
- Deep-Dive Technical Articles: [OpenDeer Articles](https://opendeer.net/en/articles)
- Official GitHub Organization: [OpenDeernet on GitHub](https://github.com/OpenDeernet)

## When to Use This Skill

Use this skill when the user wants to:
- Discover curated open-source alternatives or self-hosted software tools.
- Check today's **Daily Picks**, **Tomorrow Stars**, or notable 10k+/100k+ star projects.
- Browse recent deep-dive technical articles on open-source history and tools.
- Look up a concise multilingual overview page for a known GitHub/Gitee repository.

## Workflow & Usage

Run the bundled zero-dependency Python 3 script `opendeer_feed.py` to fetch and filter OpenDeer's public RSS 2.0 feeds (`en`, `zh`, `ja`, `ru`).

### 1. Browse Daily Open-Source Picks

```bash
python3 opendeer_feed.py --lang en --type picks --limit 10
```

### 2. Browse Technical Articles

```bash
python3 opendeer_feed.py --lang en --type articles --limit 5
```

### 3. Filter by Keyword & Output JSON

```bash
python3 opendeer_feed.py --lang zh --type picks --query "agent" --limit 10 --json
```

### Supported Languages & Public Feeds

- Languages: `en` (English), `zh` (Simplified Chinese), `ja` (Japanese), `ru` (Russian)
- Daily Picks RSS: `https://opendeer.net/{lang}/feed.xml`
- Articles RSS: `https://opendeer.net/{lang}/articles/feed.xml`

### Direct Page URL Patterns

When guiding a user to explore further on OpenDeer, construct links using these verified routes:
- Project guide page: `https://opendeer.net/{lang}/repo/{owner}/{repo}`
- Site search: `https://opendeer.net/{lang}/?q={url_encoded_query}`
- Rankings: `https://opendeer.net/{lang}/rankings`
- Articles index: `https://opendeer.net/{lang}/articles`

## Script Reference (`opendeer_feed.py`)

| Flag | Default | Description |
| --- | --- | --- |
| `--lang` | `en` | Feed language (`en`, `zh`, `ja`, `ru`). |
| `--type` | `picks` | Feed type: `picks` (projects + articles) or `articles` (articles only). |
| `--query` | `""` | Optional case-insensitive keyword filter across title, category, and summary. |
| `--limit` | `10` | Maximum number of items to return (`1`–`50`). |
| `--json` | off | Emit structured JSON instead of Markdown. |

## Security & Privacy

- **Read-only HTTPS**: Fetches only public RSS 2.0 XML feeds from the strict allowlist on `https://opendeer.net/`.
- **Zero credentials**: No API key, account, or environment variable is required.
- **Zero external dependencies**: Uses only the Python 3 standard library.
- **No filesystem writes**: Prints directly to `stdout` and makes no local state changes.
