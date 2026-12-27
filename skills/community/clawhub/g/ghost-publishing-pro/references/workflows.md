# Ghost Publishing Workflows (index)

The 18 workflows are split across four files so each can be read in full:

- `references/workflows-publishing.md` : Workflows 1-6: publish, migrate, batch update, images, imports, video posts
- `references/workflows-content-and-newsletters.md` : Workflows 7-13: formatting, newsletter strategy, agent patterns, analytics, webhooks, SEO, multi-site
- `references/workflows-audit-and-performance.md` : Workflows 14-15: site audit and content performance
- `references/workflows-excerpts-seo-and-send.md` : Workflows 16-18: excerpts, GSC indexing repair, newsletter for an already-published post

All requests in these workflows go to the Ghost site URL in your credentials file, using your own Admin API key. The safety rules in SKILL.md and the full gates in `references/execution-gates.md` (confirmation before deletes, including tags, and newsletter sends, opt-in for automation, backup and confirmation before routes or redirects uploads) apply to every workflow.
