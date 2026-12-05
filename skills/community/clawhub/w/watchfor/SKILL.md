---
name: watchfor
description: Connects OpenClaw to WatchFor (watchfor.io) uptime and infrastructure monitoring through its hosted MCP server (OAuth sign-in or an API key) and uses it well - what is down and why, monitors and alert rules for websites, APIs, SSL, DNS, cron jobs, MCP servers, game servers and Playwright journeys (35 check types), incidents, live diagnostics from 20 locations, maintenance windows, status pages and uptime/SLA reports. Use when the user asks whether a site or service is up, wants to start monitoring something with WatchFor, asks why they were paged, wants a DNS, TLS or ping check from another region, or when WatchFor tools are missing or answer 401/403.
homepage: https://watchfor.io/docs/api/mcp
metadata:
  openclaw:
    homepage: https://watchfor.io/docs/api/mcp
    envVars:
      - name: WATCHFOR_API_KEY
        required: false
        description: Optional WatchFor API key (wf_live_...) for headless Gateways that cannot do the OAuth sign-in. The Gateway sends it as an Authorization Bearer header to https://watchfor.io/api/mcp. Not needed when you sign in with OAuth.
---

# WatchFor

WatchFor checks websites, APIs, certificates, DNS, mail, cron jobs, MCP
servers, game servers, browser journeys and Linux servers from 20 locations
in 7 regions, and only calls a monitor **Down** once several locations
agree. A single failed check is **Degraded**, not an outage.

Everything below runs through one hosted MCP server,
`https://watchfor.io/api/mcp` (Streamable HTTP, 77 tools). This skill ships
no code and runs nothing locally.

## 1. Is it connected?

Look for the WatchFor tools. OpenClaw names MCP tools `<server>__<tool>`, so
with the server saved as `watchfor` they appear as `watchfor__get_summary`,
`watchfor__list_incidents` and so on (with Tool Search on, find them through
the tool directory). Call `get_summary`: an answer means you are connected
and signed in - continue with step 2.

- **No WatchFor tools at all** - the server isn't configured. Tell the user
  to set it up with [references/connect-openclaw.md](references/connect-openclaw.md)
  (OAuth sign-in, or an API key for headless Gateways), then start a new
  session. If the server is configured but tools are still missing, the
  agent may be on the `minimal` tool profile, which hides MCP tools.
- **401 "Authentication required"** - the Gateway hasn't signed in yet:
  the owner runs `openclaw mcp login watchfor` (or asks you to connect it
  in a direct chat) and approves WatchFor's consent screen.
- **401 "Invalid or revoked API key"** - the key is wrong, expired or
  revoked. A human creates a new one in the WatchFor dashboard
  (Settings -> API keys).
- **403 needing the write scope** - reads work, changes don't. Ask the
  user before asking for more access.
- **403 for an owner/admin action** - OAuth acts as the approving user; a
  member can read, acknowledge incidents, run diagnostics and write
  post-mortems, but not create, change, pause, resolve or delete.

Never ask the user to paste an API key into the chat.

## 2. Learn the account

1. `get_summary` - monitors by status, open incidents, hosts, expiring
   certificates and domains, monitors that would notify nobody.
2. `get_plan` - limits (`-1` = unlimited, `0` = feature off) next to live
   usage. Check it before promising a feature.
3. `get_monitor_types` with `type` (e.g. `{"type": "http"}`) before
   creating anything - target format, config fields and the exact alert
   metric strings.
4. `list_locations` - location ids and regions for `create_monitor`.

An API key belongs to one organization; an OAuth sign-in reaches every
organization the user belongs to. When numbers look wrong, check which
organization you are looking at first.

## 3. Pick the tools for the job

| The user wants | Start with |
| --- | --- |
| What's down, why was I paged | `get_summary`, `list_incidents` (`status=firing`), `get_incident`, `get_monitor_checks` (`success=false`), `get_check_details` |
| Who was told | `list_notifications`, `get_monitor` (`has_notification_route`), `get_on_call` |
| Is X working right now, from elsewhere | `diagnose_target` (DNS, propagation, TLS grade, headers, ping), or `run_diagnostic` for one check; `list_diagnostics` for the catalog and remaining allowance |
| Monitor something new | `get_monitor_types`, `list_monitors` (avoid duplicates), `create_monitor`, then `get_monitor` |
| Tune alerting | `list_alert_rules`, `get_suggested_thresholds`, `create_alert_rule`, `update_alert_rule` |
| Deploys and planned work | `list_maintenance_windows`, `create_maintenance_window`, `set_monitor_paused` |
| Act on an incident | `acknowledge_incident`; `resolve_incident` only once the cause is fixed |
| Customers' view | `list_status_pages`, `get_status_page`, `list_announcements` |
| How reliable were we | `get_report`, `get_incident_stats`, `get_monitor_uptime` |
| Who changed what | `list_activity` with `since` / `until` |

The server also offers prompt templates (diagnose, set up a monitor,
reliability report) and reference resources (the monitor-type catalog and
the OpenAPI spec).

## Rules

- Confirm before every change, and list what would go before any delete:
  deleting monitors, contacts or history is irreversible.
- Live diagnostics send real traffic from WatchFor's probes to the target
  and spend a metered allowance, so they need the write scope. Only public
  targets; don't loop - every answer carries `remaining`, and over the
  limit you get 429 with `Retry-After`.
- A diagnostic answer with `success: false` and an `error` is a finding
  (NXDOMAIN, closed port, expired certificate), not a failed call. Report
  it; don't retry.
- Errors are JSON `{"error": {"code", "message"}}` and the message names
  the allowed values. Fix the field it names and retry - don't guess enums.
- Never resolve an incident you haven't explained - acknowledge instead.
  State facts from the tools; mark guesses as guesses.
- Some settings are dashboard-only (notification channel setup, on-call
  schedules, muting alerts, renaming a host). Tell the user where to change
  them instead of retrying.
- Credentials stored on monitors are write-only and read back as
  `[redacted]`; never try to reveal them.

## More

- No account yet: the free plan needs no credit card - <https://watchfor.io>.
  The REST API, MCP and A2A work on every plan.
- Try without an account: `GET https://watchfor.io/api/v1/sandbox/summary`
  returns sample data in the real response shapes.
- Docs: <https://watchfor.io/docs/api/mcp> ·
  <https://watchfor.io/docs/api/authentication> ·
  <https://watchfor.io/agents.md>
- Eleven deeper workflow skills (monitoring, incident response,
  diagnostics, maintenance, status pages, reports, bulk operations, alert
  routing, game servers, browser checks):
  <https://github.com/watchfor-io/agent-toolkit>
