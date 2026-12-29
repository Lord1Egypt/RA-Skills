---
name: zebracat-workflows
description: |
  Make Zebracat videos on a schedule with Workflows: a workflow finds ideas for a niche, takes the
  link or idea the user gives it each time, remakes trending or viral videos of the niche, or plans
  a week of videos from one ask; each video is posted to the user's accounts, held for their OK, or
  kept in their videos. Also: approve, skip or change the upcoming drafts, run one now, pause,
  resume, read what a workflow made.
  Use when the user says "post a video every Monday", "make me a video a day about X", "plan my
  week of videos", "a week of TikToks for my shop", "remake what is trending in my niche", "I will
  send you a link each day", "pause my autopilot", "what is waiting for my OK", "approve this
  week's videos", "what did my workflow make".
  Not for: one video now (zebracat-video), one image or clip (zebracat-media), a long video cut
  into clips (zebracat-repurpose), posting one finished video (zebracat-video).
allowed-tools: Bash, WebFetch, Read, Write, mcp__zebracat__*, mcp__plugin_zebracat_zebracat__*, mcp__claude_ai_Zebracat__*
metadata:
  version: "1.4.3"
  homepage: https://zebracat.ai
  argument-hint: "[what to post, and how often]"
  openclaw:
    requires:
      env: [ZEBRACAT_API_KEY]
    primaryEnv: ZEBRACAT_API_KEY
---

# Zebracat Workflows 🦓

A workflow makes videos for the user on a schedule. They say where each video's idea comes from,
what kind of video, when, and what happens to it: posted to their connected accounts, held for
their OK, or kept in their videos. It is the dashboard's **Autopilot** page: a workflow made here
shows there, and the other way round. Say **Autopilot** to the user; the tools and the API say workflow.

**Docs for agents:** https://api.zebracat.ai/docs/guides/workflows.md · API base
`https://api.zebracat.ai/api/v1/public/`

## Try this first

> Make me a video every Monday, Wednesday and Friday about home coffee tips, and ask me before each one posts.

You get back what the workflow will do (source, days and time, where it posts, that each video
waits for the user's OK) and what each video spends. Nothing is created before the user's yes.

## Skill Announcement

> 🦓 **Using: zebracat-workflows** — setting up your videos on a schedule

## Files & Paths

| Operation | Path | Purpose |
|-----------|------|---------|
| Write | `WORKFLOW-<NAME>.md` (optional) | The workflow id and a one-line summary, for later sessions |

## Hard rules

1. **Every run spends.** Each video a workflow makes spends credits like a Generate (API dollars
   with a key). Before `create_workflow`, `run_workflow`, `resume_workflow`, `decide_workflow_plan`
   with `make`, and turning auto-approve on, tell the user what one video spends and how many a
   week the schedule makes, and ask. Read the amount from the tool's unconfirmed answer
   (`awaiting_confirmation`) or `get_pricing()`; never type a price from memory.
2. **Posts are public.** With `delivery.mode` `publish`, show the accounts it will post to
   (`list_social_accounts()`) and say that each video goes out without asking. When unsure, use
   `approve` ("ask me first").
3. **List before you create.** `list_workflows()` first: change the user's workflow rather than
   make a second one. Its `limit` is the plan's cap (`402 limit_reached` past it).
4. **Never invent input.** An `input` workflow with nothing queued waits (`needs_input`); ask the
   user for the next link or idea, do not make one up.
5. **Concise.** Say what will happen and when, in the user's timezone. No ids or payloads in chat.

## Transport Detection (pick one silently)

Full ladder: https://github.com/zebracatai/skills/blob/main/CLAUDE.md

1. **REST (API key)**: `ZEBRACAT_API_KEY` set. Send the
   REST calls below with the key (`X-API-KEY` header).
2. **MCP (OAuth, preferred)**: no key and the Zebracat MCP tools are available (a tool named
   `create_video` from the Zebracat server, under any prefix).
3. **Neither**: tell the user once how to connect MCP (`https://mcp.zebracat.ai/mcp`) or make a
   key at https://studio.zebracat.ai/developers.

> **Hard rule:** `ZEBRACAT_API_KEY` set ⇒ REST. Unset ⇒ MCP OAuth. Workflows are part of paid
> plans; where they are not open yet the calls answer `503` `unavailable`: say so and stop.

## The calls

| Job | MCP | REST (`/api/v1/public`) |
|---|---|---|
| List the user's workflows | `list_workflows()` | `GET /workflows` |
| Read one | `get_workflow(workflow_id)` | `GET /workflows/{workflow_id}` |
| Create one | `create_workflow(name, settings, active, confirmed)` | `POST /workflows` |
| Plan a week from one ask | `plan_videos(ask, timezone, …)` | `POST /workflows/plan` |
| Change it | `update_workflow(workflow_id, name, settings)` | `PATCH /workflows/{workflow_id}` |
| Make one video now | `run_workflow(workflow_id, confirmed)` | `POST /workflows/{workflow_id}/run` |
| Pause / resume | `pause_workflow(workflow_id)` / `resume_workflow(workflow_id, confirmed)` | `POST /workflows/{workflow_id}/pause` / `POST /workflows/{workflow_id}/resume` |
| What it made | `list_workflow_runs(workflow_id)` | `GET /workflows/{workflow_id}/runs` |
| Give it the next link or idea | `add_workflow_input(workflow_id, text)` | `POST /workflows/{workflow_id}/input` |
| Another next idea, or the user's words | `change_workflow_next_video(workflow_id, action, text)` | `POST /workflows/{workflow_id}/next` |
| Make or skip a waiting plan | `decide_workflow_plan(workflow_id, decision, confirmed)` | `POST /workflows/{workflow_id}/approval` |
| One workflow's drafts | `list_workflow_drafts(workflow_id)` | `GET /workflows/{workflow_id}/drafts` |
| Every workflow's drafts, by time | `list_upcoming_videos()` | `GET /workflows/drafts` |
| Approve, skip, change one draft | `act_on_workflow_draft(workflow_id, draft_id, action, text)` | `POST /workflows/{workflow_id}/drafts/{draft_id}` |
| Approve many drafts | `approve_workflow_drafts(items)` | `POST /workflows/drafts` |
| Auto-approve on or off | `set_workflow_auto_approve(workflow_id, on, confirmed)` | `POST /workflows/{workflow_id}/auto-approve` |
| Delete one | the dashboard (no MCP tool) | `DELETE /workflows/{workflow_id}` |

MCP calls that spend take `confirmed`: without it they answer `awaiting_confirmation` with what
they would do and change nothing. Show that answer, ask, then send the same call with
`confirmed=true`.

📖 **Settings, sources, drafts and run states → [references/workflows.md](references/workflows.md)**

## Flow

### 1 — What does the user want?

| The user says | Do |
|---|---|
| "plan my week of videos", "a week of TikToks for my shop" | `plan_videos` (step 3) |
| "a video a day about X", "every Monday about X" | `create_workflow`, `source: ideas` |
| "I will send you a link / idea each time" | `create_workflow`, `source: input` |
| "remake what is trending in my niche" | `create_workflow`, `source: trending` |
| "adapt the viral videos of my niche every week" | `create_workflow`, `source: viral` |
| "a video from each new post of my blog / feed" | `create_workflow`, `source: feed` with `feed_url` |
| "what is coming up", "what is waiting for my OK" | `list_upcoming_videos()` (step 5) |
| "pause it", "turn it back on", "make one now" | step 6 |

Always `list_workflows()` first (rule 3).

### 2 — Create

Gather, one or two questions at a time: the niche(s) or the source, the days and time **with the
user's timezone** (an IANA name such as `Europe/Berlin`), what happens with each video
(`publish`, `approve` or `library`; default `approve` when they did not say), and the accounts
for `publish`. Video picks (`seconds`, `aspect`, `quality`, `language`, `voice_id`, `brand_id`…)
are optional: anything left out, the plan chooses.

1. Send `create_workflow(name, settings)` without `confirmed`. It answers `awaiting_confirmation`.
2. Tell the user in one short block: what each video is about, when (days, time, timezone), what
   happens to each (posted to which accounts / waits for OK / kept), and what one video spends.
3. On their yes: the same call with `confirmed=true` (REST: `POST /workflows`). `active: false`
   creates it paused.
4. Optionally write `WORKFLOW-<NAME>.md`. Say when the first video comes (`next_run_at`).

A bad setting answers `400` with `field` naming it (e.g. `settings.schedule.time`): fix that one
field and ask again.

### 3 — Plan a week

`plan_videos(ask, timezone)` (REST `POST /workflows/plan`) makes a `planned` workflow. Writing the
plan is free; each draft spends only when it is made. The week is written in the background
(`state: planning`); after a few seconds `list_workflow_drafts(workflow_id)` shows each draft's
title, hook, outline and why now. Show them as a short list and ask which to approve. A new week
is written every Sunday from 18:00 in the user's timezone; unmade drafts of last week expire.

### 4 — Inputs and the next video

- `input` workflow: `add_workflow_input(workflow_id, text)` queues a link, idea or script. If a
  run was waiting for it, it starts now (`released: true`) and spends: say so before you send it.
  `409 already_used`: that link was made before; ask for another.
- `ideas` / `trending`: `change_workflow_next_video(workflow_id, "another")` swaps the next idea,
  `"edit"` with `text` puts the user's words in its place.

### 5 — Drafts and approvals

`list_upcoming_videos()` lists every workflow's upcoming drafts by time; `list_workflow_drafts`
one workflow's. Show each as: day and time, title, status. Then act on the user's word:

- `act_on_workflow_draft(workflow_id, draft_id, action)`: `approve`, `unapprove`, `skip`,
  `another` (then `undo` or `keep`), `restore` (an expired draft), `edit` with `text`.
- "Approve all": `approve_workflow_drafts(items=[{workflow_id, draft_id}, …])`.
- A draft whose time already came starts as soon as it is approved (`done.run_id`) and spends.
- A `feed` workflow in `approve` mode waits with a plan (`state: waiting_approval`):
  `decide_workflow_plan(workflow_id, "make")` (spends; confirm) or `"skip"` (free).
- Auto-approve (`set_workflow_auto_approve(workflow_id, on=true)`) makes every draft at its
  time without asking, and posts it when accounts are set. Ask first (rule 1 and 2).

### 6 — Run, pause, resume, read

- `run_workflow(workflow_id)` makes one real video now, whatever the schedule: confirm first.
- `pause_workflow` stops the schedule (a video being made finishes). `resume_workflow` starts it
  again from the next slot; a slot missed while paused never runs. Confirm before resuming.
- `list_workflow_runs(workflow_id)`: each run's `status` and, for a made video, `video_url` and
  `title`; a skipped run has a `reason`. Tell the user what was made and where it was posted.
- Deleting: REST `DELETE /workflows/{workflow_id}` or the dashboard; the videos it made stay.
  Ask before deleting.

## Errors

| Answer | Action |
|--------|--------|
| `402 limit_reached` | The plan's workflow cap: offer to change or pause one, or show the `upgrade_url`. |
| a run `skipped`, `not_enough_credits` | Nothing was spent. Show the `topup_url` or `upgrade_url` a 402 carries, or the plan's credits (`get_balance()`). |
| a run `skipped`, `needs_input` | Ask the user for the next link or idea (step 4). |
| a run `skipped`, `nothing_new` | The source had nothing new: suggest another niche or source. |
| `503 unavailable` | Workflows are not open for this account yet: say so. |
| `400` with `field` | Fix that field and ask again. |

## Hand-offs

- One video now → **zebracat-video**. A brand for the videos → **zebracat-brand** (then
  `brand_id`). A person in the videos → **zebracat-avatar** (then `uploads` in `settings.video`).
- Connecting a social account: https://studio.zebracat.ai/scheduling.
