# Evidence: the lane, honestly

One page, so anyone can check the claims. Nothing here is quoted
anywhere in the skill without its source and date.

## The lane (checked 2026-11-12)

Feedback tools are everywhere, and almost all of them need a model, a
subscription, or both.

### GitHub skills (code search "feedback-triage in:path SKILL.md", 111
results)

- **civitai/civitai `.claude/skills/feedback-triage/SKILL.md`**, read
  in full: a prompt-only workflow for Discord threads, DMs and support
  tickets. Classify (bug / feature request / decision needed), dedupe,
  write a private file with attribution and tracker links plus a
  sanitized public file for docs/. No CSV input, no scoring, no code,
  no tests. Manual work, guided by a prompt.
- **rlaope/oh-my-hermes `skills/omh-feedback-triage/SKILL.md`**, read
  in full: a prompt-only Hermes workflow skill. Cluster customer
  signals, rank a cluster by DISTINCT customers reporting it (one
  customer counted once), severity, and whether a workaround exists,
  then recommend the next workflow. No CSV, no CLI, no code, no tests.
  Its ranking rule is the rule this skill computes from data.
- **majiayu000/claude-skill-registry**: mirrors the same skill names
  in a registry. No implementation.
- **hashgraph-online/awesome-codex-plugins `docs-feedback-triage`**: a
  docs-feedback skill inside a plugin list. Different problem.

### GitHub repos (repo search "feedbackops in:name", 10 results)

- **maksalarina12/feedbackops-ai** (1 star): "AI customer-feedback
  triage demo: n8n workflow + Gemini (free tier) + deterministic
  routing + Next.js". A demo app, not a skill, and it needs Gemini.
- **swindar-zhou/FeedbackOps**, **rishabhsharmahq/FeedbackOps**,
  **hjung3113/FeedbackOps**, **liuy63930-hash/feedbackops-mvp** (all 0
  stars): feedback dashboards and an AI agent platform. SaaS-style,
  not a local CLI.

### Agensi site search

- **Design Feedback Triage** (client-feedback-triage, free, 5 uses):
  turns design-client comments into a source-linked revision queue.
  Text-only, conversation-based, for designers. No CSV, no themes, no
  ranking.
- **OSS Maintainer Persona** ($39): persona plus 4 skills including
  an issue triager. GitHub issues for open-source maintainers, not a
  customer feedback CSV.
- **Weekly Review Coach** ($39): backlog grooming. Different problem.

### npm (web search, 2026-11-12)

- **Usero** (feedback board, SaaS): widget, public board with votes,
  imports from app reviews and Intercom, CSV export. A hosted product.
- **ticketlens** (Jira CLI): scans Jira tickets. Different problem.
- **@jfrk/pony** (repo inbox triage): agent-native project workspace.
  A project tool, not a feedback CSV report.
- **BitVea Feedback** (preview deployment toolbar): pins notes on a
  preview. Different problem.
- **@botiverse/hands-cli**: reads feedback and crash tickets from a
  hosted app. Different problem.

### PyPI (web search, 2026-11-12)

- **produckai-mcp-server**: AI-powered feedback analysis, semantic
  clustering, themes, PRDs. Needs an MCP server and a model; clustering
  100 items costs about $0.20.
- **getsift**: scrapes public channels, clusters complaints with
  sentence embeddings + UMAP + HDBSCAN, LLM analysis. Needs an
  OpenAI-compatible LLM endpoint.
- **obsei** (open source, self-hosted): Voice of Customer analytics,
  PII redaction, classification with a zero-shot model or an LLM,
  multilingual embeddings. The closest serious tool. It is a platform
  (serve, webhooks, MCP, Studio), not a one-file CLI, and it needs a
  model.
- **feedback-synthesis-mcp**: a 3-stage LLM pipeline (Haiku/Sonnet),
  ranked pain clusters. Paid, needs a model.
- **smartpipe-cli**: semantic pipes, `cluster` verb groups by meaning.
  Needs a model.
- **customer-discovery-agent**: Reddit pain-point scanner with Claude
  clustering. Different source, needs an API key.

## The method's provenance

Keyword classification and keyword themes are the oldest, simplest
form of text triage: visible rules, no model, same input always gives
the same output. The distinct-customer ranking rule is stated in the
oh-my-hermes feedback-triage skill and computed here from the data.
The 30-day recent window and the 5 / 2 / 1 demand bands are the
skill's own choices, stated as conventions in the themes guide, not
quoted as anyone else's standard.

## Figures deliberately NOT used

- No demand figures are quoted for this skill. There is no published
  benchmark for "how many feature requests does a small business get",
  and the skill does not invent one.
- No star counts are quoted as quality evidence. The lane section names
  repos and stars only so the reader can check the claims.
- No price is quoted for the SaaS boards (Canny, UserVoice,
  Productboard) because their pricing changes and was not verified
  live. Only the figures stated in the search results themselves are
  quoted (ProduckAI's $0.20 per 100 items).
