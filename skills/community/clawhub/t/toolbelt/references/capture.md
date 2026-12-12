# Capturing what a session taught

How to keep lessons, knowledge facts, the semantic model, verified answers, saved queries and recipes,
and how to write each one so it surfaces when it should.

## Contents

- Choosing the slot
- Lessons
- Knowledge facts
- The semantic model (metrics, dimensions, joins)
- Verified answers
- Saved queries
- Recipes
- Timeline records
- Reviewing drafts as the owner
- Owner API quick reference

## Choosing the slot

Ask what the thing *is*, not where it's easiest to put:

- **How to behave** here, in a situation that recurs: a **lesson**.
- **What something means** or who owns it: a **knowledge fact**.
- **How a number is calculated**, or how two tables relate: the **semantic model**.
- **One question that must come out exactly right**: a **verified answer**.
- **A question asked again with different inputs**: a **saved query**.
- **Several steps worth running again**, or on a schedule: a **recipe**.
- **Something that happened or was found**, worth knowing next week: a **timeline record**.

Nothing fits? Then it probably doesn't need keeping. Say what you found in your reply and move on.

Common mistakes:

- A lesson that restates a column description. Fix the description at the source instead.
- A lesson that is really a definition ("revenue means completed jobs only"). That's a knowledge fact;
  the SQL planner reads definitions, while lessons coach behaviour.
- A timeline record holding a rule. Records are history; nobody is coached by them.
- A saved query for a question asked once.

## Lessons

A lesson coaches every agent in the workspace. Toolbelt matches it against the question (and against raw
SQL and saved-query calls) and injects it only when its trigger fits, so the trigger is the part that
matters most.

**Propose** (a member) with `toolbelt_lesson_propose`, or, when the user owns the workspace, write it
active with `POST /api/namespace/:id/lessons` (`title`, `triggerPattern`, `whatToDo`, `whatToAvoid`). The
fields mean the same:

| Field | Write it as |
|---|---|
| `title` | A short name a person scans in a list: "Aircraft are identified by HexID" |
| `trigger` | The situation, in the words a question would use: "counting, tracking or naming aircraft" |
| `what_to_do` | The instruction, concrete enough to act on: "Identify an aircraft by HexID. Count distinct HexID for aircraft counts." |
| `what_to_avoid` | The mistake it prevents: "AircraftID and FlightID are always 0 in this feed; never group or count by them." |

Good lessons share a shape: one situation, one instruction, the reason in a clause, and a named column or
value where there is one.

| Weak | Strong |
|---|---|
| "Be careful with timestamps." | Trigger: "questions about the last hour or 'now'". Do: "The feed lands about 90 minutes behind. Use the latest `event_time` in the table as 'now', not the clock." |
| "Use the right table for efficiency." | Trigger: "pump efficiency or pump health". Do: "Read `pump_health`; it is the owner's curated table." Avoid: "Recomputing from raw `sensor_readings` rows; their values are stored as text." |
| "Remember the user prefers charts." | Not a workspace lesson. A personal preference belongs in your own memory, not the shared workspace. |

Propose a lesson when the user corrects an answer and says the rule holds generally ("always", "never",
"here we…"), or when the same failure shows up on two different questions and the user agrees on the
fix. Don't propose from a single failure you diagnosed alone; ask first.

Check `toolbelt_lesson` before proposing. If an active lesson nearly covers it, tell the user and suggest
they edit that one in the console rather than adding a second.

## Knowledge facts

The governed knowledge model holds business truth: terms and their meaning, synonyms, ownership,
business units, rules, and corrections to the document graph. `toolbelt_ask` uses approved facts when it
plans and cites them in the answer.

**Propose**: `toolbelt_knowledge_propose`.

```text
kind=node        name="Active customer"  type="term"
                 definition="A customer with at least one completed job in the last 90 days."
                 alt_labels=["live customer", "current customer"]
                 evidence="User, 2026-12-09: 'active means a completed job in the last 90 days'"

kind=edge        from_name="Field Operations"  to_name="jobs"  label="owns"

kind=correction  node1="Pump Station 4"  node2="Harbor District"  label="located_in"
                 action="replace"  replacement_label="serves"
```

Always fill `evidence` with where the fact came from. A reviewer approves faster when they can see the
source, and a fact without one invites doubt later.

Use node types people will recognise: `term`, `kpi`, `business_unit`, `process`, `system`, `policy`.

## The semantic model (metrics, dimensions, joins)

The semantic model tells the SQL compiler how to calculate things: a **metric** is one aggregate over
one column, a **dimension** is a column you slice by, a **join** is how two tables relate. Toolbelt drafts
these itself after every context refresh, from the tables' structure. Your job as the builder is mostly to
**review the drafts**, approve the right ones and add what's missing.

List the drafts:

```bash
scripts/tb GET "/api/namespace/$NS/knowledge?type=metric,dimension,join&status=draft"
```

Approve one (node or edge id from that list):

```bash
scripts/tb POST "/api/namespace/$NS/knowledge/nodes/$ID/status" '{"status":"active"}'
scripts/tb POST "/api/namespace/$NS/knowledge/edges/$ID/status" '{"status":"active"}'   # a join
```

Reject a wrong one with `{"status":"archived"}`; it won't be drafted again.

Add a metric or a dimension the drafts missed (owner; born active):

```json
POST /api/namespace/$NS/knowledge/nodes
{ "type": "metric", "name": "Completed revenue",
  "definition": "Revenue from completed jobs only.",
  "ref": { "expression": "SUM(amount)", "table": "jobs_completed", "timeColumn": "completed_at", "unit": "USD" } }

{ "type": "dimension", "name": "Region",
  "ref": { "table": "jobs", "column": "region", "kind": "category" } }
```

Rules the server enforces: a metric `expression` is exactly one aggregate over one column (`COUNT(*)`,
`COUNT(DISTINCT x)`, `SUM(x)`, `AVG(x)`, `MIN(x)`, `MAX(x)`). A filtered metric ("completed only") is a
metric over a view or a recipe-built table that already holds the filtered rows. Dimension `kind` is one
of `category`, `time`, `geo`, `id`.

Joins are drafted between the tables' own key relationships. Approve the drafted ones; if one is missing,
the cleanest fix is usually to make the relationship visible in the data (matching key names, a declared
key) and refresh the context, rather than hand-writing the edge.

## Verified answers

A verified answer pins one question to SQL a person checked. `toolbelt_ask` reuses it when a new question
matches, and uses close ones as worked examples. Use it for the handful of questions that must never
drift: the board metric, the number in the demo, the compliance count.

```json
POST /api/namespace/$NS/verified-answers
{ "question": "How many active customers do we have?",
  "paraphrases": ["active customer count", "number of live customers"],
  "sql": "SELECT COUNT(DISTINCT customer_id) AS active_customers FROM jobs WHERE status = 'Completed' AND completed_at >= CURRENT_DATE - INTERVAL '90' DAY",
  "verify": true }
```

`verify: true` runs the SQL first. If it fails, the answer is saved as a draft and the response carries
`verifyError`. Fix the SQL and call `POST …/verified-answers/$ID/verify`.

Only verify SQL whose result the user has looked at and agreed with.

## Saved queries

A saved query is named, parameterised SQL the owner approved. Agents see it as a tool, call it with typed
arguments, and the statement runs exactly as written. Use one when the same question comes up with
different inputs: a site, a date range, a customer.

```json
POST /api/namespace/$NS/saved-queries
{ "name": "site_outages",
  "description": "Grid outages at one site between two dates, longest first. Use for 'outages at <site>' questions.",
  "sql": "SELECT site_id, started_at, ended_at, duration_min FROM grid_outages WHERE site_id = :site AND started_at >= :from_date AND started_at < :to_date ORDER BY duration_min DESC",
  "params": [
    { "name": "site", "type": "string", "required": true, "description": "Site id, e.g. S-014" },
    { "name": "from_date", "type": "date", "required": true },
    { "name": "to_date", "type": "date", "required": true } ],
  "rowLimit": 1000,
  "preferInAsk": true }
```

- `name`: lowercase, digits, underscores, 3 to 48 characters, not starting `toolbelt_`. It becomes the tool
  name, so make it a verb phrase or a noun agents will recognise.
- `description`: what agents read to choose it. Say what it returns and the questions it answers.
- Placeholders are `:name`, declared in `params`. Types: `string`, `integer`, `number`, `boolean`, `date`,
  `timestamp`, `enum` (with `enumValues`). A placeholder can't stand in for a table or column.
- `preferInAsk: true` lets `toolbelt_ask` use it for matching questions.
- Test before saving: `POST …/saved-queries/validate` with the same body checks it without saving.

## Recipes

A recipe is a sequence of steps the server runs in order, the same way for every caller, on demand or on
a schedule. Use one to build a derived table worth keeping (a daily scorecard, a cleaned copy, a rollup)
or to run a fixed multi-step check.

```json
POST /api/namespace/$NS/recipes
{ "name": "daily_site_scorecard",
  "description": "Rebuilds the site_scorecard table: outages and outage minutes per site over the last 30 days.",
  "params": [],
  "steps": [
    { "id": "score", "kind": "sql",
      "sql": "SELECT site_id, COUNT(*) AS outages, SUM(duration_min) AS outage_minutes FROM grid_outages WHERE started_at >= CURRENT_DATE - INTERVAL '30' DAY GROUP BY site_id" },
    { "id": "save", "kind": "save", "assetType": "relational", "name": "site_scorecard",
      "content": "{{ steps.score.rows }}", "mode": "replace",
      "description": "One row per site: outages and outage minutes over the last 30 days. Rebuilt daily at 06:00 UTC." }
  ],
  "cronExpression": "0 6 * * *",
  "scheduleEnabled": true }
```

- Step kinds: `sql`, `saved_query`, `function`, `tool`, `llm_map` (one model call per row), `assemble`,
  `save`, `record`. Up to 24 steps.
- Templates: `{{ params.<name> }}`, `{{ steps.<id>.rows }}`, `{{ steps.<id>.rows.<column> }}`,
  `{{ steps.<id>.row_count }}`, `{{ run.date }}`; `{{ row.<column> }}` only inside an `llm_map` prompt.
- **Use `"mode": "replace"` on a save step that rebuilds a table**, or every run appends a full copy.
- Give the saved table a `description`. It becomes the table's context, and it's how `toolbelt_ask` learns
  the curated table exists.
- Schedules are cron, read in UTC, and run as the recipe's creator. Ask the user's time zone and convert
  ("Monday 7am in Auckland" is `0 18 * * 0` in UTC during daylight saving). For "the previous 7 days",
  confirm whether that means a rolling week ending at the run or the last full Monday-to-Sunday week, and
  write the SQL to match.
- Run it once and read the result before you call it done: `POST …/recipes/$ID/run`, then
  `toolbelt_recipe_status` or `GET …/recipes/runs/$RUN_ID`.

When the curated table should win over raw data for some questions, pair the recipe with a lesson
("for outage counts per site, read `site_scorecard`").

## Timeline records

`toolbelt_record` keeps a short finding, decision or dated event on the workspace's timeline, attributed
to your agent. Use `event_type` `observation` for findings, `decision` for choices people made, `event`
for things that happened at a time (set `occurred_at`). Add `entity_name` so it shows up in
`toolbelt_entity` for that thing. Keep it to a few sentences, and pass an `idempotency_key` if you might
retry.

The test: would a teammate joining next week want to know this? If yes, record it. If it's a rule, it's a
lesson instead.

## Reviewing drafts as the owner

If the user owns the workspace and asks you to approve what agents proposed:

```bash
scripts/tb GET "/api/namespace/$NS/lessons" | jq '[.[] | select(.status=="draft")]'
scripts/tb POST "/api/namespace/$NS/lessons/$LID/enable" '{}'          # approve a lesson
scripts/tb GET "/api/namespace/$NS/knowledge/summary"                  # facts waiting
scripts/tb POST "/api/namespace/$NS/knowledge/nodes/$KID/status" '{"status":"active"}'
```

Show the user each draft and approve only the ones they say yes to. Approval is their decision, never a
batch you run on their behalf without looking.

## Owner API quick reference

All under `$TOOLBELT_URL`, with `Authorization: Bearer $TOOLBELT_TOKEN`. Owner-only unless noted.

| Do | Call |
|---|---|
| Write a lesson, born active | `POST /api/namespace/:id/lessons` `{title, triggerPattern, whatToDo, whatToAvoid}` |
| Approve or pause a lesson | `POST /api/namespace/:id/lessons/:lid/enable` · `/disable` |
| Add a knowledge node or edge | `POST /api/namespace/:id/knowledge/nodes` · `/edges` |
| Approve or reject a fact | `POST /api/namespace/:id/knowledge/nodes/:kid/status` `{status: active or archived}` |
| Draft terms from the data | `POST /api/namespace/:id/knowledge/llm-bootstrap` |
| Verified answer | `POST /api/namespace/:id/verified-answers` |
| Saved query: check, save | `POST /api/namespace/:id/saved-queries/validate` · `POST /api/namespace/:id/saved-queries` |
| Recipe: save, run | `POST /api/namespace/:id/recipes` · `POST /api/namespace/:id/recipes/:rid/run` |
| Add a graph from node and edge tables | `POST /api/namespace/:id/asset/new/graph` (see build-a-workspace.md) |
| Read the context again (write access) | `POST /api/namespace/:id/context/refresh` `{}` |

Edits use `PATCH` on the same paths with `ifRevision` from the last read; a stale edit comes back 409.
Read it again and retry rather than forcing it.
