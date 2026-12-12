# Scheduling the job in each agent

Pick the first one that works where you are running, in this order:

1. **A cloud scheduler in this agent.** Runs with the laptop closed and reuses the Orshot sign-in the user already made.
2. **A scheduler on this machine.** Runs only while the computer is awake and the app or gateway is running. Say so.
3. **Batch ahead** (SKILL.md, Step 6). Works everywhere, because Orshot holds the scheduled posts and sends them itself.

Session loops (`/loop`, `/every`, `CronCreate`) end with the session. Use one to test a run, never as the job.

Every scheduler below runs the job spec (`job-spec.md`) as the prompt of a new, empty conversation. Before you hand over, check four things in a test run ("Run now", or the scheduler's run command): the `orshot_*` tools are there, the workspace step succeeds, the run reaches `orshot_publish_social_post` without stopping, and the new post shows in `orshot_list_social_posts`.

## The three things that break unattended runs

- **Orshot is not connected where the run happens.** A cloud run only sees connectors added in the product's web settings, not servers added on the laptop. If the test run has no `orshot_*` tools, fix the connection, not the prompt.
- **The connection is approved for another workspace.** Each Orshot sign-in picks its workspaces, so the scheduler's connection can differ from this chat's. The spec's WORKSPACE step stops the run if so. Fix: sign in to Orshot again in that app's connector settings and tick the workspace.
- **The run stops for approval.** Saving a post is a write, and some schedulers stop a run at a write until someone approves it. Pre-approve the Orshot tools where the scheduler allows it (below). Where it does not, tell the user each run waits for their tap, or use batch ahead.

<!-- directory-omit -->
## Runs where nobody can sign in: an API key

Cron, CI, a server or n8n cannot do the Orshot browser sign-in. They connect to `https://mcp.orshot.com/full` with an Orshot API key as a Bearer header instead: `Authorization: Bearer $ORSHOT_API_KEY`.

- The key comes from the workspace's API Keys page and belongs to that one workspace. The spec's WORKSPACE id must be that workspace.
- Keep the key in an environment variable or the tool's credential store. Never in the job spec, a repo or the task text.
- An API-key connection reads only a template's ids and dynamic fields, not its full design. The spec's Style line carries the look.

Claude Code, for a cron or launchd job (`orshot.json`, the key read from the environment):

```json
{"mcpServers": {"orshot": {"type": "http", "url": "https://mcp.orshot.com/full",
  "headers": {"Authorization": "Bearer ${ORSHOT_API_KEY}"}}}}
```

```bash
claude -p "<job spec>" --strict-mcp-config --mcp-config orshot.json \
  --permission-mode dontAsk --allowedTools "mcp__orshot__*"
```

Codex: `bearer_token_env_var = "ORSHOT_API_KEY"` in the `[mcp_servers.orshot]` block below, instead of `codex mcp login`. n8n: the MCP Client tool with Bearer auth and the key as the token.

<!-- /directory-omit -->
## Claude Code

**Cloud routine (best).** `/schedule` with the job, for example `/schedule every day at 8:37 Europe/London: <job spec>`. Claude asks a few questions and saves it to the account.

- Needs the Orshot connector added at https://claude.ai/customize/connectors (or from the Connectors directory). Servers added only on the laptop are not in cloud runs.
- No repository is needed: the job only uses the Orshot connector. Attach only that connector to the task.
- Shortest interval: 1 hour. Cron is read in UTC unless it starts with a timezone (`CRON_TZ=Europe/London 37 8 * * *`); say the time back in the user's timezone.
- Runs start in auto mode; a blocked action waits in the run's session. Test with `/schedule run`.
- List, edit, run and check history: `/schedule list`, `/schedule update`, `/schedule run`. Pause or delete: https://claude.ai/code/routines.
- Plans: Pro, Max, Ultra, Team, Enterprise (Team and Enterprise need Remote sessions turned on by the owner).

**Desktop app, local task.** Code tab > Scheduled > New task > "Only on this computer", or ask in a local Desktop session. Needs the app open and the computer awake ("Keep computer awake" in Settings). One catch-up run after a missed one.

<!-- directory-omit -->
**Headless on the user's machine.** A crontab or launchd job that runs `claude -p "<job spec>" --permission-mode dontAsk --allowedTools "mcp__orshot__*"`. Either sign Orshot in once interactively first (`claude mcp add --transport http orshot https://mcp.orshot.com/full`, then `/mcp`; print mode cannot do the sign-in itself), or use an API key (above). You write the file; the user installs it.
<!-- /directory-omit -->

## Claude.ai, Claude Desktop and Cowork

Scheduled tasks run in the cloud by default. In the chat, describe the task: name, how often, and the job spec as its instructions. Claude shows them, and the user clicks **Schedule**. Or: Scheduled in the sidebar > New task.

- Hourly, daily, weekdays, weekly or manual.
- Tasks use the same connectors as a normal chat. Test with "Run now" that the Orshot tools are there.
- If a normal chat asks before Orshot tools run, a task will wait too. Set the Orshot connector's tools to **Always allow** (Settings > Connectors > Orshot) before the first run.
- Manage on the Scheduled page: runs, edit, pause, delete, run now. An unanswered approval blocks that run.
- All paid plans.

## ChatGPT

Ask in the chat to create a scheduled task with the job spec as its prompt. The user manages it on the **Scheduled** page.

- Paid plans: up to hourly at exact times. Free and Go: once a day in a time window. Active tasks are capped per plan (3 to 15).
- A write (saving a post) may pause the task until the user approves it. Review mode fits this well: the user approves each draft anyway.
- Whether a custom connector such as Orshot runs inside a task is not documented. Test with the first run. If the run has no Orshot tools, batch ahead instead.

## Codex

Ask in a Codex chat to create a scheduled task (formerly automations) with the job spec. Runs use the default sandbox; `approval_policy = "never"` in `~/.codex/config.toml` lets them run unattended where policy allows.

Headless: cron with `codex exec`. MCP calls are cancelled in exec unless tools are approved, so add to `~/.codex/config.toml`:

```toml
[mcp_servers.orshot]
url = "https://mcp.orshot.com/full"
default_tools_approval_mode = "approve"
```

Add and sign in once: `codex mcp add orshot --url https://mcp.orshot.com/full`, then `codex mcp login orshot`. Then for example:

```cron
37 8 * * * cd ~/orshot-jobs && codex exec --skip-git-repo-check "<job spec>" >> autopilot.log 2>&1
```

## Cursor and Grok Build

Run the `/automate` skill in a local agent session: describe the schedule and paste the job spec, and add the Orshot MCP server as the automation's tool. Automations run as cloud agents and are billed per run.

- If the Orshot sign-in fails, the run continues without Orshot and does nothing. Check the first runs.
- Turn on or off in the Automations list. Delete is permanent.

## GitHub Copilot

- **Cloud agent automations** (github.com, repo > Agents > Automations > Create with agent; or `/automate` in VS Code). Hourly, daily or weekly. Orshot must be in the repository's MCP settings. Private and internal repositories only.
- **VS Code local automations:** `/automate`, any cron, needs VS Code or the local Agent Host running.
- Copilot CLI `/every` ends with the session.

## Gemini and Antigravity

- **Antigravity:** `/automation <description>` with the job spec. Unattended runs deny anything not granted, so grant the Orshot tools in the test run (`mcp(orshot/...)` grants).
- **Gemini app schedules:** create by asking. Custom connectors in scheduled runs are not documented: test, or batch ahead.

## OpenClaw

Use the `automations` agent tool (formerly cron), or the CLI:

```bash
openclaw automations add "37 8 * * *" --tz Europe/London --name orshot-autopilot \
  --session isolated --message "<job spec>" --tools "*"
```

- `--session isolated` gives each run a fresh session, which the job spec expects.
<!-- directory-omit -->
- Orshot: `openclaw mcp login orshot` once on the gateway.
<!-- /directory-omit -->
- Manage: `openclaw automations list | runs <id> | disable <id> | enable <id> | remove <id>`. Needs the gateway running.

## Hermes Agent

Use the cron tool from the chat:

```text
cronjob(action="create", name="orshot-autopilot", schedule="every day at 8:37",
        enabled_toolsets=["orshot"], prompt="<job spec>")
```

- `enabled_toolsets` must name the Orshot server, or the run has no Orshot tools. A run is blocked if that server never connected: sign in first with `hermes mcp login orshot`.
- Manage: `/cron list | pause | resume | run | remove <id>`, or `hermes cron ...`. Needs the gateway running (`hermes gateway start`).

## Grok

Ask in the chat to create an automation (daily, weekdays, weekly; no hourly) and @-mention the Orshot connector in it. Whether a custom connector runs in automations is not documented: test with Run now.

## n8n, Make and Zapier

For a job that must be written and designed each run, use their AI agent step with Orshot as an MCP client tool on a schedule trigger. For a job that only fills a template with new data, skip the agent: `orshot` skill, `references/recurring-automation.md`, Road B.
