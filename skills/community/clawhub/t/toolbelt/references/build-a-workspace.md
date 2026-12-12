# Building a workspace

The playbook for setting up a workspace that other agents and people will rely on: a demo, a pilot, a
customer's first workspace, a team's shared one. It's written as steps because the order matters. Each
step feeds the next, and skipping the cold run in step 4 is how workspaces end up full of lessons nobody
needed.

## Contents

- Checklist
- Step 1: Agree the questions
- Step 2: Create the workspace
- Step 3: Load the data
- Step 4: Read the context, then ask cold
- Step 5: Fix failures, smallest fix first
- Step 6: Documents and graphs
- Step 7: Ask again
- Step 8: Hand over
- Building a demo
- Pitfalls

## Checklist

Copy this into your notes and tick it off:

```text
[ ] Questions agreed with the user (5–10, in their words), and the answer to each where they know it
[ ] Workspace created, named for the people who'll use it, questions kept in its description
[ ] Data loaded the way it should stay (copy, kept current, or in place); uploads finished
[ ] Context read; misleading names, types and descriptions fixed at the source
[ ] Every question asked cold through toolbelt_ask; failures written down with their cause
[ ] One fix per failure, smallest first; drafts listed for the owner
[ ] Every question asked again; all pass, or the ones that don't are explained
[ ] Handover sent: what's there, what waits for approval, what works, what doesn't
```

## 1. Agree the questions

Ask the user for the questions this workspace must answer, in the words the real users would type. Five to
ten is enough. Get the expected answer for any they already know; those become your test.

If the user can't name questions yet, it's fine to create the workspace and load the data first (with their
OK), then propose questions from what's there and confirm them before building anything else. Without
agreed questions you have no way to tell whether a lesson or a recipe helps.

## 2. Create the workspace

`toolbelt_create_namespace` with a name the users will recognise ("Grid Operations", not
"test-ns-3") and a description of what it's for. Ask before creating it.

Keep the agreed questions on the workspace itself, in its description under a `Questions:` line, one per
line. The description isn't fed to the planner, so it doesn't bias answers, and the questions survive
after this session ends.

A workspace's data goes to the install's default engine. Only pass `bindings` when the user asks for a
specific connection for a capability.

## 3. Load the data

Pick the method by how the data should stay, not by what's quickest today:

| The data should be | Do |
|---|---|
| A one-off copy from a file or inline rows | `toolbelt_save` (`asset_type` relational, CSV or JSON; or a document) |
| A copy from a database, warehouse or bucket, taken once | `toolbelt_create_data_source` if needed, then `toolbelt_register_asset` mode `once` |
| Kept current from that source | `toolbelt_register_asset` mode `keep_current` |
| A table already in the workspace's own database | `toolbelt_register_table` |
| A public dataset from the catalog | `toolbelt_list_public_assets`, then `toolbelt_add_public_asset` |

`toolbelt_save` takes the rows inline, as CSV or JSON text in `content`. Its `file_path` works only when the MCP server
runs on the same machine as the file, which isn't the case for the hosted service or most installs: read the file and
pass its text. For files too large to pass inline, ask the user to upload them in the console or to
connect the source as a data source.

Name tables for what a row is (`grid_outages`, `site_readings`), and give every dataset a description
that says what one row means, the grain, and anything surprising ("one row per 15-minute reading; values
before 2026-03 are estimates").

Large uploads run in the background. `toolbelt_jobs` view `upload` shows progress; don't start building on
a table that's still loading.

Connector credentials stay with the user: ask them to create the data source in the console if it needs a
password, rather than passing secrets through chat.

## 4. Read the context, then ask cold

Call `toolbelt_context`. Read it the way a new analyst would and fix what would mislead one:

- A column whose name or type lies: epoch numbers in a `BIGINT` that are really times, numbers stored as
  text, an `id` column that's always 0.
- Two tables that look alike with no description saying which is curated.
- Codes with no explanation (`status = 3`).

Fix these at the source where you can: rename, cast, add descriptions. Then refresh the context
(`POST /api/namespace/:id/context/refresh`, or re-read it after the change lands). Source fixes help every
tool at once; lessons only help where they match.

Then run **every agreed question through `toolbelt_ask`** before adding anything. For each, note: right,
wrong, or no answer, and the cause when wrong (wrong table, wrong filter, wrong time window, a term it
didn't know, a calculation it got wrong).

## 5. Fix failures, smallest fix first

Work down this ladder and stop at the first rung that fixes the failure:

1. **The data or its description**: a clearer name, a type, a description saying which table is curated.
2. **A knowledge fact**: the term it didn't know, a synonym, who owns what.
3. **The semantic model**: approve the drafted metric, dimension or join it needed; add a missing metric.
4. **A lesson**: a convention it can't infer ("the feed lands 90 minutes late; use the latest row as now").
5. **A verified answer**: for a question that must come out exactly right every time.
6. **A recipe**: when the right answer needs a derived table (a rollup, a scorecard, a cleaned copy). Pair it
   with a lesson that points at the curated table.

One fix per failure. Shapes and examples for each are in [capture.md](capture.md).

If you aren't the owner, rungs 2 and 4 become proposals and the rest become suggestions to the owner. Say
so; don't stall.

## 6. Documents and graphs

**Documents.** Before loading documents into a new domain, look at the extraction ontology
(`toolbelt_kg_ontology`). If the domain has its own vocabulary (equipment, sites, roles, contracts), set
entity and relation types that match it with `toolbelt_kg_ontology_set`, then load. Changing it afterwards
means a rebuild. Short rule or definition documents extract poorly; put that kind of content into lessons
and knowledge facts instead.

**Graphs from tables.** If the data has node and edge tables (a network, a hierarchy, a supply chain), add
them as a graph so `toolbelt_graph` can follow paths and rank nodes (owner):

```json
POST /api/namespace/$NS/asset/new/graph
{ "name": "equipment_graph",
  "description": "Sites, cabinets and batteries, linked by what feeds what.",
  "nodes": { "table": "equipment_nodes", "id": "node_id", "name": "label", "type": "kind" },
  "edges": { "table": "equipment_links", "from": "from_id", "to": "to_id", "label": "relation" },
  "directed": true }
```

Then check one path or neighbour query through `toolbelt_graph` returns what the user expects.

## 7. Ask again

Every agreed question, through `toolbelt_ask`, after all fixes. Compare against the expected answers from
step 1. A question that passed in step 4 can break after a change, so re-run them all, not just the ones
you fixed.

If something still fails, stop after two or three attempts at it. Write down what you tried and what you
think the cause is, and tell the user. A workspace with one honest gap beats one with five speculative
lessons.

For saved queries and recipes you created, call them once as an agent would (`toolbelt_saved_query`,
`toolbelt_recipe`) and check the rows.

## 8. Hand over

Tell the user, briefly:

- What's in the workspace: tables, documents, graphs, and what each is for.
- What waits for their approval: each proposed lesson and fact, by title, and where to approve them
  (the workspace's Lessons and Knowledge pages in the console).
- The questions that now work, and any that don't, with the reason.
- Anything scheduled: recipes and when they run.

Record the setup on the timeline too (`toolbelt_record`, event_type `decision`): what was built and why.
The next agent will find it there.

## Building a demo

A demo is a workspace with an audience. The steps above still apply; add these.

- **Real data only.** Use the customer's data, or a public dataset whose licence allows the use (check it and say
  which licence). Never invent rows to make a story work; a demo found to run on made-up data costs more than a
  plain one.
- **Pick questions that show range**: one plain count, one that needs a definition or a lesson, one across a
  document and a table, one on a map or a graph if the data has places or links. Four to six is enough.
- **Pin every demo question.** Save a verified answer for each (with its paraphrases), so the numbers can't drift
  between your rehearsal and the meeting.
- **Rehearse as the audience.** Run every question once from a fresh agent session, and from a non-owner account if
  the workspace will be shared. Check the answer and how long it took.
- **Hand over a demo script**: the questions in order, the answer each should give, and what each one shows. Keep the
  questions on the workspace description as well, so they're there next time.

## Pitfalls

Seen often enough to check for every time:

- **"Now" in a lagging feed.** Data that lands late makes "last hour" questions return nothing. Find the
  latest timestamp in the table; if it trails the clock, that's a lesson.
- **Unbounded scans.** A question with no time window over a big table can run for a long time. Keep
  example queries and recipes bounded by time.
- **Recipes that append.** A rebuild step without `"mode": "replace"` duplicates the table on every run.
- **Stale context.** After changing tables or descriptions, refresh the context before testing again.
- **Curated vs raw.** When both exist, `toolbelt_ask` may compute from raw rows. A description on the
  curated table plus a lesson pointing at it settles that.
- **Testing only as the owner.** A shared workspace runs other people's queries under the workspace's own
  database role. If others will use it, ask the user to try one question from a shared account.
