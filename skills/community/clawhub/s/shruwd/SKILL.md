---
name: shruwd
description: Track how a brand shows up in AI answers, and act on the findings, through Shruwd's MCP server.
version: 1.0.4
metadata:
  openclaw:
    primaryEnv: SHRUWD_API_KEY
    envVars:
      - name: SHRUWD_API_KEY
        required: false
        description: Shruwd API key (dashboard → Account → API keys). Only for the API-key and local setups; the hosted server with sign-in needs no key. Needs a Shruwd account; see https://shruwd.io/pricing.
      - name: SHRUWD_API_URL
        required: false
        description: API base URL for the local server. Defaults to https://shruwd.io/api/v1.
    homepage: https://shruwd.io
---

# Shruwd

Shruwd measures a brand's AI-search visibility: how often AI answers mention it, its share of
voice against competitors, and which AI crawlers read its site. This skill connects Shruwd's
MCP server (source: https://github.com/ilpr/shruwd-mcp, MIT) so you can set up a brand, track
prompts and competitors, and read results.

**External service.** Every tool call goes to shruwd.io and acts as the signed-in user, or as the
holder of the API key. The user needs a Shruwd account. Access is bound to one workspace and
carries the user's role in it.

## Setup

### Hosted, with sign-in (recommended)

The server runs at `https://shruwd.io/mcp` (Streamable HTTP), so there's nothing to install and
no key to store:

```bash
openclaw mcp add shruwd --url https://shruwd.io/mcp --transport streamable-http --auth oauth --oauth-scope "read write"
openclaw mcp login shruwd
openclaw mcp doctor shruwd --probe
```

`login` opens a browser. The user signs in to Shruwd and picks the workspace. Use
`--oauth-scope read` for read-only access. The user can revoke access in Shruwd under
Account → Connected apps.

### Hosted, with an API key (mcporter)

```bash
mcporter call 'https://shruwd.io/mcp.shruwd_get_workspace' --header 'Authorization=Bearer ${SHRUWD_API_KEY}' --name shruwd
```

Keep the single quotes so that mcporter reads `SHRUWD_API_KEY` from the environment, not the
shell.

### Local (stdio), pinned

```bash
openclaw mcp add shruwd --command npx --arg -y --arg shruwd-mcp@0.1.15 --env SHRUWD_API_KEY="$SHRUWD_API_KEY"
openclaw mcp doctor shruwd --probe
```

## Using it

1. Start with `shruwd_get_workspace` to see the plan, usage and existing brands.
2. New brand: `shruwd_create_brand` (workspace owner only). Its response says whether it planted a
   first measurement, which starts by itself within minutes of the first prompts and covers only
   what exists then. So add the competitors first with `shruwd_add_competitor`, then every prompt in
   one `shruwd_add_prompts` call. On the free plan that first measurement is the only one a domain
   ever gets, and `snapshot: "already_taken"` means this brand gets none.
3. A cycle completes over the following day. Check `shruwd_list_cycles` after about fifteen minutes,
   then about once an hour, never in a loop. It lists the newest first: skip `pending` cycles and
   read the newest one that has started. At `complete` or `partial` the results are in (say so if
   partial). `failed` or `skipped_quota` means no new numbers: say that, and don't report older ones
   as new. Use `shruwd_run_measurement` only after a change worth measuring, since every cycle spends
   the plan's run allowance for the period. Don't use it to start a new brand.
4. Read the results with `shruwd_get_visibility`, `shruwd_get_visibility_series` and
   `shruwd_get_crawlers`. On `shruwd_get_visibility`, `engine: "all"` gives the mention rate on every
   engine the brand measures in one call, for an overview. Share of voice, named first, question
   types and the per-prompt rows are per engine: call once for each engine the plan measures
   (`shruwd_get_workspace` lists them) and report each separately. Rates and share of voice come with
   a 95% interval and n. Quote the interval with every rate, and don't call one rate higher than
   another when their intervals overlap. `insufficient_data` means fewer than ten answers: say "not
   enough data yet", never 0%.
5. Visibility also gives the brand's mention rate per question type (buying questions apart from
   how-to ones) and, for each tracked company, how often it's the first of them an answer names.
6. `shruwd_list_findings` gives the diagnosed causes, each with what to change and where. Present one
   with `confidence: "heuristic"` as a possible cause to test, since it could not be confirmed. On
   plans that cap visible findings, `locked` counts the rest: say how many are withheld.

Nothing is hard-deleted. Archiving a brand stops scheduling and keeps its history, removing a
prompt deactivates it, and removing a competitor closes it as of now.

Full docs: https://shruwd.io/docs/api/mcp-server · Machine-readable: https://shruwd.io/llms.txt
