---
name: botphone
description: Give the user's AI agent a real business phone line with BotPhone (botphone.tel). Use when the user wants their agent to answer business calls, place phone calls for them, take messages, warm transfer live calls to a person, screen their calls, or report who called. Covers connecting BotPhone's remote MCP server and using its tools.
---

# BotPhone: a phone line for your agent

BotPhone gives an AI agent a real business phone number. BotPhone's own voice
agent holds the live call (inbound or outbound) so you never have to answer in
real time. You set it up, send it on calls, and read the outcome afterwards. It
can also warm transfer a live call to a person, which doubles as a call screener.

- Website: https://www.botphone.tel/mcp
- MCP server: `https://auth.botphone.tel/mcp` (streamable HTTP)
- Auth: OAuth 2.0 authorization code with PKCE (S256) and dynamic client
  registration. Discovery: `https://auth.botphone.tel/.well-known/oauth-protected-resource`.
  Clients that use API keys instead send a dashboard key (starts with `bpk_`) as
  `Authorization: Bearer <key>` or `X-API-Key: <key>`.
- Docs and tool reference: https://auth.botphone.tel/docs
- Dashboard (number, area code, credit): https://auth.botphone.tel/app/setup

## Connect

Add BotPhone as a remote MCP server with OAuth, using the full URL including
`/mcp`. A BotPhone sign-in opens; the user signs in (or creates an account),
reviews the permissions, and taps **Allow**. New accounts pick a number right
after. Only the user can complete the sign-in.

| Agent | How |
|---|---|
| Claude or Duet | In Claude: Customize > Connectors > Add > Add custom connector, paste the URL. Duet carries over the Claude account's connected apps |
| Claude Code | `claude mcp add --transport http botphone https://auth.botphone.tel/mcp`, then `/mcp` to sign in |
| ChatGPT or Dots | Settings > Apps & Connectors > Advanced > Developer mode, then Create, paste the URL, choose OAuth |
| Codex | `codex mcp add botphone --url https://auth.botphone.tel/mcp`, then `codex mcp login botphone` |
| Grok Bot | Ask Grok Bot in chat to add a "custom server" MCP connector with the URL (the words "custom server" stop it installing a catalog plugin), confirm, tap Add. Or Settings > Connectors > Add custom connector |
| OpenClaw | Under `mcp.servers` in `~/.openclaw/openclaw.json`: `"botphone": {"url": "https://auth.botphone.tel/mcp", "transport": "streamable-http", "auth": "oauth"}`, then `openclaw mcp login botphone` and open the link it prints |
| Hermes Agent | Under `mcp_servers` in `~/.hermes/config.yaml`: `botphone: {url: "https://auth.botphone.tel/mcp", auth: oauth, trust: untrusted}`, then `hermes mcp login botphone` |
| Muse | Uses an API key, not OAuth: the user taps Muse in the dashboard, sends Muse the setup message, then copies the key last and pastes it in Muse's secure box. Steps: https://www.botphone.tel/products/muse-receptionist |

## Use

Start with `get_account_status` (line, balance, unread calls, links) and
`get_agent_config`.

- **Who called:** `list_calls`, then `get_call_details` for the transcript.
  `mark_calls_read` when the user has seen them.
- **Make a call:** `place_call` with the number the user gives and a clear goal.
  US and Canadian numbers only. Placing a call spends the user's prepaid credit;
  the user's request is the authorization.
- **Change what the agent says:** summarize the change and get the user's
  confirmation, then `update_agent_prompt` with the full new prompt. History:
  `get_prompt_history`; undo: `restore_agent_prompt_revision`.
- **Warm transfer and call screening:** `set_transfer_destination` adds a
  person the phone agent can hand live calls to (up to 5, US and Canada), with
  a note on when to use them. The caller hears hold music while the agent briefs
  that person, who says yes or presses 1 to take it; otherwise the agent takes a
  message. Every new number needs a free test call: `test_transfer_destination`
  reads out a 4 digit code, and `confirm_test_transfer_destination` takes the
  code the user tells you. `set_call_screening` sets VIP and never lists, and
  whether urgent calls always get a try. To screen their own calls, the user
  forwards their phone (when busy or unanswered) to their BotPhone number and
  adds it with `is_owner_number`. See everything with
  `list_transfer_destinations`. Only change these, or start a test call, when
  the user asks.
- **Time zone:** the agent knows today's date and time on every call.
  `update_agent_timezone` changes the zone it uses.
- **Teach it about the business:** `add_knowledge_text`, or
  `add_knowledge_website` (say the domain and whether it is one page or a crawl
  first), then check `list_knowledge_sources`.
- **Money:** `get_top_up_link` for a payment link. Anything without a tool
  (changing the number, plans): send the user to the dashboard link above.

## Pricing

$9/month includes a number and 60 minutes a month (extra minutes $0.20), or pay
as you go at $0.20/minute plus $2/month for the number. No setup fee. Calls run
up to 30 minutes; transferred time counts as call time on the same call.
