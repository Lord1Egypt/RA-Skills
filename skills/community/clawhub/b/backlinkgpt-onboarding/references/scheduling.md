# Scheduling the routine

These are three optional jobs. Each one starts by loading its skill, reads the workspace profile and agent state from BacklinkGPT, and ends with the report. State lives in BacklinkGPT (`get_agent_state` / `set_agent_state`, reminders, deal records), so a job needs no files between runs and can move between platforms.

| Job | Default schedule | Prompt |
| --- | --- | --- |
| Daily run | Working days, 07:00 in the user's zone | Daily prompt below |
| Reply check | Working days, 12:00 and 16:00 | Reply prompt below |
| Weekly report | Mondays, 08:00 | Weekly prompt below |

Confirm the time zone, days, destination and allowed actions with the user for each job. A report can contain contact details. Default to the current private chat. A schedule does not grant permission to send, spend or change tool permissions. If a tool needs approval while the user is away, report the pending action instead.

## Prompts

For all three jobs, replace `<where>` with a destination explicitly approved for that job and private to the user (private chat, Slack DM, Telegram DM or email to the user). Never post reports to shared channels. If privacy or permission is uncertain, hold delivery and ask the user privately.

For daily and reply checks, create one job per approved time. Replace `<days>`, `<HHmm>` and `<zone>` in each saved prompt with the approved weekdays, that job's fixed local time and IANA time zone. For example, the two weekday reply jobs each use Monday through Friday in Europe/Berlin, one with 1200 and one with 1600. Keep the same slot on retries. If available, pass the original scheduled date too. Never combine both times under one static prompt. For frequent checks such as hourly runs, a scheduler that supplies the original scheduled timestamp and time zone on every run and retry can use one repeating job instead. Replace the fixed slot line with the scheduler's original scheduled timestamp and approved zone for each occurrence.

When upgrading older jobs, inspect their schedules first. Keep jobs with reliable occurrence metadata or a complete fixed slot in the prompt. A saved schedule alone is enough only when the scheduler identifies the running job by ID or unique name, the workspace and mode match, and the agent can read its days, single time and zone. Otherwise show the user the replacement prompts below and get approval before changing the schedule. Pause the old job before enabling its replacements. Start on the next scheduled day if the old job already ran today. Keep the existing days, time zone, permissions and private destination.

Daily:

```text
Scheduled slot: <days> at <HHmm> in <zone>. Run my BacklinkGPT link building for this slot. Load the daily-link-routine skill (installed, or call get_skill with name daily-link-routine) and follow it in mode daily. My standing instructions are in get_workspace_profile; state is in get_agent_state. Post the report to <where>. Never pay, and never send anything my workspace profile does not approve.
```

Reply check:

```text
Scheduled slot: <days> at <HHmm> in <zone>. Run the daily-link-routine skill from BacklinkGPT in mode replies (load it with get_skill if it is not installed). Answer what my standing approvals cover, draft the rest for me, and post the report to <where>. If nothing needs me, output only [SILENT].
```

Weekly:

```text
Load the link-building-report skill from BacklinkGPT (get_skill if not installed) and write my weekly report for the last 7 days against the 7 before. Post it to <where>.
```

Answering a report: the user replies in the same chat or thread with the item numbers (`LB1 yes, LB2 skip`). A platform that starts each run in a fresh session finds the open items with `get_agent_state` (namespace `routine`, key `needs-you`), so the answer works there too.

## Per platform

Use the scheduler the user already has. Check that the selected workspace is available in that environment. Start with a read-only preview in the current chat, then let the user review the output and approve each recurring task.

- In **Claude Code and Claude desktop**, scheduled tasks can run locally or in the cloud. A local task depends on the machine being available. Cloud tasks need a connector on the account even when a local connection works.
- In **Codex**, use Automations. Choose the correct project and check the next run time.
- In **ChatGPT**, use Scheduled tasks if the connected app is available there. Otherwise keep a reminder to run the prompt manually.
- In **Hermes and OpenClaw**, use the built-in scheduler in the profile that owns the connection. For a scheduler using five-field cron, the example times above are `0 7 * * 1-5`, `0 12 * * 1-5`, `0 16 * * 1-5` and `0 8 * * 1` in the user's time zone.
- In **Other clients**, if scheduled tasks cannot use the connector or preserve permissions, run the prompts manually.

Check the scheduler's task list for duplicates and verify the next run with the user. Show where to pause or remove each job. If a connection expires, leave the affected job paused until the user signs in again.
