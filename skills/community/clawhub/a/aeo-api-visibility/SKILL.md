---
name: aeo-api-visibility
description: Run a no-key AI visibility audit on a public website, or use a connected AEO API account to compare brand mentions and citations in AI search answers. Use for AEO audits, competitor comparisons, and page improvement priorities.
homepage: https://aeoapi.dev
---
# AEO API: AI search visibility and optimization

AEO API gives agencies and software platforms APIs for AI search visibility and optimization. Track your brand across 12+ AI search engines using recorded data in a connected AEO API account; a public website audit is a separate workflow.

Start with the question: do you need a snapshot of one website, or a comparison across tracked prompts, competitors and dates? A public website audit and a connected account report answer different questions.

## Audit one public website
1. Use the existing AEO API public MCP connection at https://api.aeoapi.dev/mcp/public (Streamable HTTP, no login, API key or account credits). If not connected, give setup instructions; do not replace it with a browser search or guess the output.
2. Confirm the public domain with the user. Call `start_public_audit` with that domain. Keep the returned audit ID and access token private; do not print them, include them in links, or ask the user to paste them.
3. Poll `get_public_audit` with the returned ID and token, waiting at least the supplied `poll_after_seconds` and never less than three seconds. Do not start a second audit to poll. If limited or unavailable, report the status and stop; on completion use the report actually returned.
4. Name the audited domain and report date if provided. Distinguish cached reports from fresh scans where indicated. Summarize two or three findings and the first page to improve, explaining the evidence. An audit is not proof of mentions on every AI search engine.

## Compare an account's recorded answers
Use the existing account MCP at https://api.aeoapi.dev/mcp, with its configured OAuth or API key. Never ask for secrets in chat. Account features and collection can require a paid plan or credits. If no connection is available, offer the free public audit instead.
- Use tool discovery to confirm the available read tools and parameters. Narrow to a brand, date range, prompts and engines; compare like with like. Work from recorded answers and citation URLs, not a new general web search.
- For a client report, show prompt, engine, brand or competitor mentioned, cited URL, and period when available. Mark missing observations as unknown; they are not zero mentions. Explain the most useful next page improvement.
- Creating collection jobs, generating paid content, changing tracked brands/prompts, or publishing a draft are separate actions. Do not take them unless the user requests the specific action and understands any cost.

Website: https://aeoapi.dev  
Docs: https://aeoapi.dev/docs  
Contact: https://aeoapi.dev/contact  
MCP source: https://github.com/aeo-api/aeoapi-mcp
