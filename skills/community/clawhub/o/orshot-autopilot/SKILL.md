---
name: orshot-autopilot
description: "Social media autopilot with Orshot: the user gives a topic or niche once, and a post goes out on its own every day or every few days, each one freshly designed for its topic (posts, carousels, stories, reels), rendered and saved as a draft or scheduled to their accounts. Sets the whole job up in one conversation and runs it with the best scheduler the agent has: Claude scheduled tasks, Cowork, ChatGPT and Codex scheduled tasks, Cursor and Copilot automations, OpenClaw automations, Hermes cron or system cron, or an Orshot Workflow when the data comes from a sheet, a store or a feed. Use when: \"post every day about X\", \"put my instagram on autopilot\", \"run this every week\", \"a new carousel every Monday\", \"daily post from my blog\", \"keep posting while I'm away\", \"make this recurring\", \"automate my content\". NOT for one post or one batch (use orshot-social-media-content, orshot-carousel or orshot-video-generator) or for only scheduling posts that already exist (use orshot-social-media-scheduler)."
homepage: https://orshot.com/agents/skills/autopilot
license: MIT
metadata:
  author: Orshot
  version: "1.0.0"
  mcp-server: orshot
  openclaw:
    emoji: "🔁"
    homepage: https://orshot.com/agents/skills/autopilot
    primaryEnv: ORSHOT_API_KEY
    requires:
      env: []
      bins: []
    envVars:
      - name: ORSHOT_API_KEY
        required: false
        description: Orshot API key. For REST calls from the user's own code, or as a Bearer header for unattended runs that cannot sign in (cron, CI). Not needed over the hosted MCP server with OAuth.
---

# Orshot Autopilot: a topic in, a fresh post out, on its own

A post the user has to ask for every time is a chore. Autopilot turns one good post into a job: on a cadence, the agent picks the next topic, designs a post for it, renders it and saves or schedules it to the user's accounts, with nobody in the chat.

This skill owns the job: the setup, the schedule and the run. The design craft of each format stays in its own skill (`orshot-social-media-content`, `orshot-carousel`, `orshot-video-generator`), which every run follows.

## What people ask for

- "Post a tip about plant care on Instagram every morning."
- "Every Monday, a LinkedIn carousel from our latest blog post."
- "Make one of these every day, but don't make them all look the same."
- "A market recap card for X every weekday at 5 pm."
- "Keep my TikTok going with a slideshow every two days while I travel."
- "This worked. Can it just keep doing this?"

## Pick the road first

| The job | Road |
| --- | --- |
| A topic or niche, a new post each time (written and designed per run) | **Agent routine**: this agent runs the job on a schedule. Sections below. |
| The same design every time, new data from a sheet, Airtable, Notion or a feed | **Orshot Workflow**: no agent per run. `orshot` skill, `references/recurring-automation.md`, Road A. |
| Fires on an event: a new Shopify product, a new row, a new listing | **Orshot Workflow** with that trigger. Same page. |
| The user already runs n8n, Make or Zapier | Add Orshot to the flow they have: same page, Road B. |
| This agent cannot run anything on a schedule | **Batch ahead**: design and schedule the next 7 to 14 posts now (step 6). |

A routine costs the user's own agent usage per run and Orshot credits per render. A workflow costs only render credits. Prefer the workflow whenever nothing in the post needs to be written or designed per run.

## Step 1: set the job in one pass

Ask only what you cannot infer, in one message, with a default for each:

1. **Topic source.** Ideas you write from their niche (default), a list they paste, their blog or RSS feed, or news on a subject.
2. **Format and platform.** 4:5 post, carousel, story or 9:16 reel, and where it goes. Default: what they just made.
3. **Cadence and time.** Daily, weekdays, every 2 or 3 days, weekly. Their timezone. `orshot_get_best_time_to_post` picks the hour when they have no preference.
4. **Look.** Same style, new layout each run (default: one look, never the same post twice); the exact same design with new words; or a fresh concept every time.
5. **Approval.** Review: each run saves a draft they approve. Auto: each run schedules the post. Default: review for the first week, then auto if they say so.

Brand: `orshot_get_brand_kit`, or their website. Never ask for what the brand kit already holds.

## Step 2: make the first post now, in this chat

The first run happens live. It proves the job and sets the look:

1. Design and render it with the format's skill. Read its thumbnails, fix what is off, render.
2. Show it. One change round at most.
3. Accounts: `orshot_list_social_accounts`. Missing one? `orshot_connect_social_account` where the tool exists (send the link, check once when they say done); otherwise the dashboard link from `orshot_publish_social_post`.
4. Save it with `orshot_publish_social_post` as a draft, or scheduled for the next slot.
5. Make a folder for the job's templates: `orshot_create_template_folder` named `Autopilot: <job name>`, and move the template in.

That template is the job's **style reference**. Note its id, the workspace id (`activeWorkspaceId` from `orshot_auth_status`), and its style values from the design you just wrote: palette hex, fonts and sizes, margins, series device. They go in the spec's Style line.

## Step 3: write the job spec

A scheduled run starts with an empty conversation. Everything it needs goes in one self-contained prompt. Fill the template in `references/job-spec.md`: workspace id, brand, topic source, format, style reference id, look mode, accounts by id, approval mode, the standing approval in the user's words, and the run steps. Show it to the user in a few lines and get a yes.

The yes in this chat is the approval the runs act on. A run can never post more widely than the spec says: same accounts, same cadence, same approval mode.

## Step 4: schedule it with the best tool this agent has

Use the strongest scheduler available here, in this order: one that runs in the cloud with the laptop closed, then one on this machine, then a batch. Exact steps per agent, and how to pause and edit each one, are in `references/routines.md`.

| Agent | Use |
| --- | --- |
| Claude Code | `/schedule` (cloud; the Orshot connector must be added at claude.ai so the cloud run has it) |
| Claude.ai, Claude Desktop, Cowork | A scheduled task: draft the name, schedule and job spec; the user clicks Schedule |
| ChatGPT, Codex | A scheduled task created from the chat |
| Cursor (Grok Build), GitHub Copilot | `/automate` with Orshot as the automation's MCP tool |
| OpenClaw, Hermes | `automations` (OpenClaw) or `cronjob` (Hermes) with the job spec as the message and Orshot enabled |
| Any agent CLI on the user's machine | cron or launchd running the CLI in print mode, Orshot signed in once beforehand |

Session loops (`/loop`, `CronCreate`) die with the session. Use them only to test a run, never as the job.

## Step 5: run it once, then hand over

1. Fire one run now ("Run now", or the CLI's run command). It must finish with no one in the chat.
2. Check: `orshot_list_social_posts` shows the new draft or scheduled post, and its render looks right.
3. Tell the user, in three lines: what runs and when, where the posts wait, and how to pause or change it (the exact place from `references/routines.md`).

## Step 6: no scheduler? Batch ahead

Plan 7 to 14 topics, design each post in the job's look, render, and save them with `orshot_publish_social_post` as `scheduled` at their slots (or drafts). Show them as one set and get one yes. Tell the user when the batch runs out, and that one message ("next two weeks") makes the next batch.

## Each run, in short

The full steps live in the job spec. In short:

1. **Workspace.** `orshot_set_active_workspace` with the spec's id; stop and report if it is refused.
2. **Next topic.** From the source in the spec. Read the last 20 posts on the account (`orshot_list_social_posts` with `accountId`, or `platform` while no account is connected) and never repeat a topic or a hook.
3. **Design.**
   - Same style, new layout: keep the spec's Style line (palette, fonts, type scale), read the style reference with `orshot_get_studio_template` and `design: true`, plan with `orshot_plan_design` for the new topic, build a new template in that style with a layout unlike the last post.
   - Same design: `orshot_get_studio_template_modifications` on the reference, then only new words and pictures. No new template.
   - Fresh concept: plan from scratch, inside the brand kit.
4. **Check.** Read the thumbnails and design checks; fix in one update. A post with cut text, a placeholder or someone else's brand is never saved as scheduled.
5. **Render** with `orshot_render_template`.
6. **Deliver** as the spec says: draft, or scheduled at the slot. Move the template into the job folder.
7. **Report** in two lines: topic, post id and status, or what stopped it.

Recipes for the jobs people automate most (daily brand feed, tips carousel series, news or market recap, product promos, seasonal packs, listing posts, faceless shorts) with their defaults: `references/recipes.md`.

## Safety

- The user's yes covers only the job in the spec. A new account, a higher cadence or a switch from review to auto needs a new yes in a chat.
- Auto mode schedules the post for its slot, not "publish now", so the user can still pull it from the queue.
- A run that fails or cannot check its design saves nothing as scheduled. It leaves a draft at most and says why.
- Credits: say what one run costs (renders, AI media if any) and what a month costs at the cadence, before scheduling. https://orshot.com/docs/definitions/credits-usage.md
- Never put an API key or token in a job spec, a repo or a scheduled task's text.

## Gotchas

1. A routine only sees connectors that exist where it runs. A Claude Code cloud routine needs the Orshot connector added at claude.ai; a server added only on the laptop is not in cloud runs.
2. The scheduler's Orshot connection can be approved for other workspaces than this chat's. Each sign-in picks its workspaces, so the claude.ai connector and the laptop can differ. The spec pins the workspace, so a run in the wrong one stops instead of posting there; if the test run reports the workspace is not authorized, the user signs in to Orshot again in that app's connector settings and ticks it.
3. A schedule with no topic source repeats itself. Every spec names where the next topic comes from.
4. `.prompt` keys and AI image tools are not available on every connection. A run writes its own copy and uses stock or the user's photos unless the spec says AI media is on.
5. Cron schedules in routines are often read in UTC. Convert the user's time and say it back in their timezone.
6. Pick odd minutes (9:07, not 9:00): runs on the hour start late on busy schedulers.
7. Some schedulers pause a run at any write until someone approves it, so a run can sit waiting at the save step. Check the first runs, pre-approve the Orshot tools where the scheduler allows it, and otherwise use review mode or batch ahead.
8. A run is about 15 tool calls and one to two minutes. Sonnet runs it well; pick it where the scheduler lets you choose the model.

Related skills: `orshot` (connection, REST, workflows), `orshot-design` (design craft), `orshot-social-media-content`, `orshot-carousel`, `orshot-video-generator` (the formats a run designs), `orshot-social-media-scheduler` (posting, best times, analytics).
