# Workflows: settings, sources, drafts and runs

From the API guide https://api.zebracat.ai/docs/guides/workflows.md. When this file and the
guide disagree, the guide is right.

## Where the ideas come from (`settings.source`)

| `source` | What each run makes | Needs |
|---|---|---|
| `ideas` | a new idea for one of the user's niches, different from the workflow's recent ones | `niches`: up to 5 |
| `input` | the next link, idea or script the user queued (`add_workflow_input`); with nothing queued the run waits (`needs_input`) | nothing at creation |
| `trending` | a fresh video from the Inspiration feed of the niches, remade for the niche | `niches` |
| `viral` | each week, drafts that adapt one viral video of the niche each (`viral` on the draft: its link, views, why it went viral) | `niches`, a weekly `schedule` |
| `feed` | the newest post of an RSS / Atom feed no earlier run made | `feed_url` |
| `planned` | made by `plan_videos`: a week of drafts from one ask, written each Sunday | the ask |

No repeats: a link or Inspiration video the workflow already made is never made again
(`youtu.be/x`, `youtube.com/shorts/x` and `youtube.com/watch?v=x` count as one video).

## Settings

| Key | Values |
|---|---|
| `schedule` | `{kind: "daily" or "weekly", time: "HH:MM", timezone: an IANA name, days: ["MON", …] for weekly}`; default every day at 09:00 UTC. Always send the user's timezone |
| `video` | optional: `seconds`, `quality` (`auto`, `quick`, `balanced`, `cinematic`), `aspect` (`vertical`, `horizontal`, `square`), `language`, `media_type`, `audio_mode`, `voice_id`, `style_id`, `uploads` (up to 8 of the user's pictures, `[{url, kind}]`). Left out, the plan chooses |
| `brand_id`, `notes` | one of the user's brands (`list_brands()`), and the user's own instructions for every video |
| `delivery` | `{mode: "publish" or "approve" or "library", platforms: [...]}` |
| `webhook_url` | an https URL that gets `workflow.video_made` after each video |
| `clone_mode` | `input` only: how a video link the user gives is remade (the clone modes of zebracat-video) |

`update_workflow` takes `name` and any part of `settings`; keys left out are kept. A new schedule
takes effect from its next slot. A longer video, a higher quality or more days a week changes what
the workflow spends: say so before sending it.

## What happens with each video (`delivery.mode`)

| `mode` | |
|---|---|
| `publish` | posted to `platforms` (the user's connected accounts, `list_social_accounts()`) with a title, caption and hashtags Zebracat writes. A failed post is recorded on the run and never fails the video |
| `approve` | "ask me first": each upcoming draft waits for the user's OK. An approved draft is made at its time and posted to `platforms` if any. A `feed` workflow waits with a plan instead (`decide_workflow_plan`) |
| `library` | kept in the user's videos (the default) |

Auto-approve is the delivery mode seen from the drafts: on is `publish` with `platforms`, or
`library` without; off is `approve`.

## Drafts (`list_workflow_drafts`, `list_upcoming_videos`)

`ideas` and `trending` workflows keep their next 5 videos as drafts; `planned` and `viral` keep
the week's. Each row: `id`, `at`, `status`, `due`, `title`, `text`, `link`, `source`.

| `status` | |
|---|---|
| `draft` | waits for the user's OK. When its time comes unapproved it waits (`due: true`) and is never made on its own |
| `approved` | made at its time (`approved_by`: `you` or `auto`) |
| `needs_input` | an `input` workflow with nothing queued |
| `making`, `posted`, `made`, `skipped`, `failed` | what a run did lately (`reason` on a skip) |

Actions (`act_on_workflow_draft`): `approve`, `unapprove`, `skip` (the drafts after it move up),
`another` (one small model call; then `undo` or `keep`), `restore` (an expired draft takes the
next free slot), `edit` with `text`.

A `planned` draft has `title`, `hook`, `outline` (3 to 5 lines), `format`, `pillar`, `why_now`
and its `source` (`trend`, `own_post` or `evergreen`). Show the title, hook and why now.

## Runs (`list_workflow_runs`)

Newest first. `status`: `queued`, `running`, `success`, `skipped`, `failed`, `waiting_approval`.
A made video has `project_id`, `video_url`, `title`, the `idea`, `link` or `item_id` it used, and
where it was `posted`. A skipped run has a `reason`: `needs_input`, `not_enough_credits`,
`nothing_new`, `waiting_for_approval`, `too_many_videos_generating`. Every run checks credits
first: a run short of credits is skipped and spends nothing.

## Workflows from the dashboard canvas

Listed with `source: "canvas"`. Here they can be read, run, paused, resumed, renamed and deleted;
their steps are edited on the dashboard.

## Example bodies (not run; each spends only when a video is made)

`create_workflow`, an idea a day held for the user's OK:

```json
{"name": "Our Instagram", "settings": {"source": "ideas", "niches": ["AI video tips"],
 "schedule": {"kind": "daily", "time": "10:00", "timezone": "Europe/Berlin"},
 "video": {"seconds": 30, "aspect": "vertical"},
 "delivery": {"mode": "approve", "platforms": ["instagram"]}}}
```

`create_workflow`, the user's own links twice a week, kept in their videos:

```json
{"name": "My links", "settings": {"source": "input",
 "schedule": {"kind": "weekly", "days": ["MON", "THU"], "time": "08:00", "timezone": "UTC"},
 "delivery": {"mode": "library"}}}
```

`plan_videos`: `{"ask": "TikToks for my coffee shop, 3 a week", "timezone": "Europe/Berlin"}`
