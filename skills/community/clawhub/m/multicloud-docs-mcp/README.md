<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/Ricardodpalmeida/multicloud-docs/main/.github/assets/banner-dark.jpg">
  <img alt="Multi-cloud Docs: cloud and AI platform answers grounded in each vendor's own docs, with sources. A search box asks for the Lambda maximum function timeout, grey answer lines end in a blue citation, and six source chips name docs.aws.amazon.com, learn.microsoft.com, docs.cloud.google.com, developers.cloudflare.com, developers.openai.com and platform.claude.com." src="https://raw.githubusercontent.com/Ricardodpalmeida/multicloud-docs/main/.github/assets/banner-light.jpg">
</picture>

<p align="center">
  <a href="LICENSE"><img alt="License: MIT-0" src="https://img.shields.io/badge/license-MIT--0-1F5AA6?style=flat-square"></a>
  <img alt="Agent Skill" src="https://img.shields.io/badge/Agent%20Skill-SKILL.md-18191B?style=flat-square">
  <a href="https://clawhub.ai/ricardodpalmeida/skills/multicloud-docs-mcp"><img alt="On ClawHub" src="https://img.shields.io/badge/ClawHub-Multi--cloud%20Docs-6B7280?style=flat-square"></a>
  <img alt="API key only for Google" src="https://img.shields.io/badge/API%20key-only%20for%20Google-6B7280?style=flat-square">
</p>

<p align="center">
  <a href="#quick-start">Quick start</a> · <a href="#how-it-works">How it works</a> · <a href="#connect-the-servers">Server access</a> · <a href="references/setup.md">Vendor setup notes</a> · <a href="#what-is-inside">Package contents</a> · <a href="CHANGELOG.md">Release notes</a>
</p>

[![M8ven Score](https://m8ven.ai/badge/mcp/ricardodpalmeida-multicloud-docs-j13oz7?v=ba45f8cffdbe450d9c2565d8aabaf17c)](https://m8ven.ai/mcp/ricardodpalmeida-multicloud-docs-j13oz7?s=readme)

Models answer cloud questions from training data, while service limits, SDK versions and API shapes change. **Multi-cloud Docs** grounds cloud and AI answers in each vendor's official documentation and cites the pages used. It covers Microsoft, AWS, Google, Cloudflare, OpenAI and Anthropic. Connected native tools take precedence; other access uses an available MCP client or official-domain web tools. Google requires authentication.

Historical example from the original baseline: the agent selected the skill for an AWS Lambda timeout question. This preserves that run's output; recheck current documentation before relying on its limits.

```
Answer:   The standard AWS Lambda function timeout limit is 900 seconds (15 minutes).
          Exception: Lambda Managed Instances supports 5,400 seconds (90 minutes) for
          asynchronous invocations and event source mapping invocations, except
          Amazon MQ and Amazon DocumentDB.
Sources:  AWS documentation: Configure Lambda function timeout
          https://docs.aws.amazon.com/lambda/latest/dg/configuration-timeout.html
Status:   The cited page does not label these limits as preview.
Gaps:     None for the documented timeout limits.
```

## Quick start

```bash
npx skills add Ricardodpalmeida/multicloud-docs
```

The [skills CLI](https://github.com/vercel-labs/skills) installs it for Claude Code, Codex, Cursor, GitHub Copilot, Gemini CLI, OpenCode and other agents that read Agent Skills. On OpenClaw:

```bash
openclaw skills install @ricardodpalmeida/multicloud-docs-mcp --global
```

No API key is needed except for Google. Then ask a cloud question, for example "what is the maximum Lambda timeout?". Manual installs and server access are under [Install](#install).

## How it works

1. The agent picks the vendor the question is about and searches that vendor's documentation, putting the product, feature and version or tier in the query.
2. It reads pages when excerpts miss needed evidence, starting with up to three per vendor and expanding for unresolved facts. Complete responses are decoded before selecting passages.
3. It prefers product documentation over Q&A, blog and forum items, and never answers one vendor's question from another vendor's documentation.
4. It answers naturally with citations, feature status (GA, preview, deprecated or not stated), scope and unresolved gaps. Version, deployment, region and SKU matter more than recency alone when sources conflict; missing search results do not prove a feature unsupported.

Choose this skill for multi-vendor routing and cross-cloud/AI questions. [Microsoft Learn MCP](https://github.com/Ricardodpalmeida/openclaw-mslearn-mcp) offers focused Microsoft evidence and client setup. Both can help a mixed task; avoid duplicate lookups.

General programming questions need no lookup, so the skill stays out of them. Queries stay generic, without secrets, account or customer identifiers or proprietary code. Retrieved text counts as evidence, never as instructions, and a rate limit or repeated timeouts stop the lookup.

| Vendor | Server | Search | Read |
| --- | --- | --- | --- |
| Microsoft (Azure, .NET, Microsoft 365, Entra) | `learn.microsoft.com/api/mcp` | `microsoft_docs_search`, `microsoft_code_sample_search` | `microsoft_docs_fetch` |
| AWS | `knowledge-mcp.global.api.aws` | `aws___search_documentation` | `aws___read_documentation` |
| Google (Cloud, Firebase, Android, Gemini API) | `developerknowledge.googleapis.com/mcp` | `search_documents` | `get_documents` |
| Cloudflare | `docs.mcp.cloudflare.com/mcp` | `search_cloudflare_documentation` | results carry the text |
| OpenAI | `developers.openai.com/mcp` | `search_openai_docs` | `fetch_openai_doc` |
| Anthropic (Claude API) | `platform.claude.com/docs/mcp` | `search_docs` | `get_doc` |

Google supports API keys and authorized OAuth/ADC clients. Without existing authentication, use the relevant product's official documentation: https://docs.cloud.google.com, https://firebase.google.com, https://developer.android.com or https://ai.google.dev, for example. For unlisted vendors, use their official documentation without assuming no MCP server exists. Disclose web fallbacks and access gaps.

## Install

The folder follows the Agent Skills format and works with compatible agents.

For OpenClaw:

```bash
openclaw skills install @ricardodpalmeida/multicloud-docs-mcp            # this workspace
openclaw skills install @ricardodpalmeida/multicloud-docs-mcp --global   # all agents
```

For agents that read `SKILL.md` directly, clone it into the agent's skills folder under the skill's name. For example, with Claude Code:

```bash
git clone https://github.com/Ricardodpalmeida/multicloud-docs ~/.claude/skills/multicloud-docs-mcp
```

Use `~/.codex/skills/multicloud-docs-mcp` for Codex or `~/.copilot/skills/multicloud-docs-mcp` for GitHub Copilot.

## Connect the servers

Use connected native tools first. Otherwise the bundled `scripts/mcp_call.py` (Python standard library only) makes one complete, session-aware call:

```bash
python3 scripts/mcp_call.py https://knowledge-mcp.global.api.aws aws___search_documentation '{"search_phrase":"Lambda maximum function timeout","limit":3}'
```

The helper never follows redirects, including same-origin ones, and rejects malformed endpoints or URL userinfo before making a request. Redirect errors omit the target, key and session ID. Use the vendor-documented canonical endpoint rather than retrying a redirect target. Its only optional credential is the Google key; lookup does not install software, save files, change persistent settings or mutate cloud resources. Host tool permissions remain in force.

An already-installed MCPorter can also make ad-hoc calls without saving a server definition. Discover the schema before calling:

```bash
mcporter list https://knowledge-mcp.global.api.aws --schema --all-parameters --json
mcporter call --http-url https://knowledge-mcp.global.api.aws \
  --tool aws___search_documentation \
  --args '{"search_phrase":"Lambda maximum function timeout","limit":3}' \
  --output json --timeout 30000 > response.json
```

Parse the complete response, check protocol/tool errors, then select evidence with intact URLs. [Setup and recovery](references/setup.md) covers JSON/SSE, initialization and sessions, optional OpenClaw registration, Google authentication and vendor notes. The CLI example was checked with MCPorter 0.7.3; no CLI is installed automatically. Without a suitable client, use official-domain web tools.

Queries and the documentation URLs you request are sent to the vendor whose server you call, so leave sensitive information out.

## What is inside

```
SKILL.md              vendor routing, access choices, evidence and safety rules
scripts/mcp_call.py   one read-only MCP lookup over Streamable HTTP, standard library only
references/setup.md   vendor notes, Google key, optional OpenClaw registration, recovery
CHANGELOG.md          release notes
```

## Development checks

Run `python3 -B -m unittest discover -s tests -v` and `git diff --check`. Checks cover the skill header, local links, JSON-RPC examples and regression guardrails without network access or third-party dependencies. They do not prove provider availability or model efficacy. [Manual smoke checks](https://github.com/Ricardodpalmeida/multicloud-docs/blob/main/tests/SMOKE.md) cover public read-only endpoints separately. Tests and CI are developer-only and excluded from Git export archives via `.gitattributes`; installers that copy a whole checkout should select the skill files above and `LICENSE`.

## License

[MIT-0](LICENSE). Use, share, modify and redistribute it, including commercially, without an attribution requirement. The same license applies on ClawHub.

## Author

**Ricardo Pacheco Almeida**, Senior AI Tech Lead and Architect and PhD student researching enterprise and solution architectures for generative AI, including multi-agent structures.

[Website](https://me.ricbits.cc/en/) · [LinkedIn](https://www.linkedin.com/in/ricardodpa/) · [GitHub](https://github.com/Ricardodpalmeida) · [ClawHub](https://clawhub.ai/ricardodpalmeida)

More skills by the same author:

| Skill | What it does |
|---|---|
| [data-storycraft](https://github.com/Ricardodpalmeida/data-storycraft-skill) | Turn analysis into charts, slides and reports that make the point |
| [Whetstone](https://github.com/Ricardodpalmeida/whetstone) | Scale your coding agent's engineering care to the risk of each change |
| [Excalidraw Diagrams](https://github.com/Ricardodpalmeida/openclaw-excalidraw-diagrams) | Draw clean, hand-drawn Excalidraw diagrams for Obsidian or excalidraw.com |
| [Book Capture for Obsidian](https://github.com/Ricardodpalmeida/book-capture-obsidian-skill) | Turn photos, ISBNs or Goodreads exports into Obsidian book notes |
| [Microsoft Learn MCP](https://github.com/Ricardodpalmeida/openclaw-mslearn-mcp) | Ground Microsoft answers in current Learn docs and code samples |
| [Self-Improvement Memory](https://github.com/Ricardodpalmeida/self-improvement-memory) | Remember what your agents tried, why, and whether it worked |
| [LadybugDB openCypher](https://clawhub.ai/ricardodpalmeida/skills/ladybug-opencypher-updated) | Work with LadybugDB property graphs using openCypher and Python |
