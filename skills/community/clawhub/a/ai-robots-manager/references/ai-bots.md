# AI Crawlers Reference

The 9 AI bots this skill manages — the same set the companion
ai-visibility-audit skill checks. Two roles:

- **Search / user** bots fetch pages to answer a question now and cite
  sources. Blocking them removes the site from AI answers.
- **Training** bots collect pages to train models. Blocking them is a
  training-data policy choice; it does not by itself remove citations.

| User-agent | Operator | Role | What it does |
|---|---|---|---|
| OAI-SearchBot | OpenAI | Search | Indexes pages for ChatGPT Search results and citations |
| ChatGPT-User | OpenAI | User | Fetches a page when a ChatGPT user asks about it / shares a link |
| Claude-User | Anthropic | User | Fetches a page when a Claude user asks about it / shares a link |
| PerplexityBot | Perplexity | Search | Indexes pages for Perplexity answers and citations |
| GPTBot | OpenAI | Training | Collects pages that may be used to train OpenAI models |
| ClaudeBot | Anthropic | Training | Collects pages that may be used to train Anthropic models |
| Google-Extended | Google | Training | Controls use of content for Gemini training/grounding; separate from Google Search indexing (Googlebot) |
| CCBot | Common Crawl | Training | Builds the open Common Crawl dataset, widely reused for model training |
| Bytespider | ByteDance | Training | Collects pages for ByteDance AI products |

Notes:

- Google-Extended is a control token, not a separate crawler: it does
  not affect Google Search ranking or AI Overviews eligibility via
  Googlebot. Blocking Googlebot is a different decision entirely and
  this skill never touches it.
- User-triggered fetchers (ChatGPT-User, Claude-User) act on behalf of
  a person who asked; some operators state these may not always honor
  robots.txt the same way indexers do. The rules are still the correct
  signal to publish.
- robots.txt is voluntary. It governs well-behaved crawlers; it is not
  authentication and does not stop scrapers that ignore it.

## Preset matrix

| User-agent | `open` | `search-only` | `closed` |
|---|---|---|---|
| OAI-SearchBot | Allow: / | Allow: / | Disallow: / |
| ChatGPT-User | Allow: / | Allow: / | Disallow: / |
| Claude-User | Allow: / | Allow: / | Disallow: / |
| PerplexityBot | Allow: / | Allow: / | Disallow: / |
| GPTBot | Allow: / | Disallow: / | Disallow: / |
| ClaudeBot | Allow: / | Disallow: / | Disallow: / |
| Google-Extended | Allow: / | Disallow: / | Disallow: / |
| CCBot | Allow: / | Disallow: / | Disallow: / |
| Bytespider | Allow: / | Disallow: / | Disallow: / |

Choosing: `search-only` is the common middle ground — citable by AI
answers, not collected for training. `closed` also gives up AI-answer
visibility. `open` maximizes reach including training use.
