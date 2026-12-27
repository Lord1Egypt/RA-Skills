---
name: brain-map-visualizer
version: 3.4.4
description: "Visualize how attention moves across your agent's projects. 13 named attention categories. Momentum-ready edges (recentCount/lifetimeCount). Directional flow encoding. Sorted by co-access score. Parses your local session journals and writes a graph JSON; nothing leaves your machine except through API routes you deploy."
homepage: https://github.com/highnoonoffice/hno-skills
source: https://github.com/highnoonoffice/hno-skills/tree/main/oc-brain-map
license: MIT
metadata:
  openclaw:
    requires:
      bins: [node]
    envVars:
      - name: WORKSPACE_DIR
        description: Path to your agent vault (the folder that contains memory/journal/). Keep it scoped to the vault only.
        required: false
      - name: OUTPUT_PATH
        description: Where the parser writes brain-map-projects.json (default data/brain-map-projects.json under the current directory).
        required: false
      - name: BRAIN_MAP_ACCESS_KEY
        description: Server-side secret your API routes check. Never expose it to the browser. Required in every environment, including local development.
        required: false
---

# Brain Map Visualizer

## Start Here: Library Prompt

Paste this into your agent to start. It works whether the skill is already installed or you only have the ClawHub page, and whether or not you already keep session journals.

```text
You are helping me set up and use the Brain Map Visualizer skill (ClawHub: highnoonoffice/skills/brain-map-visualizer).

1. Find the skill. If it is installed, open its folder (usually skills/brain-map-visualizer/ or ~/.openclaw/skills/brain-map-visualizer/). If it is not installed, tell me and point me to https://clawhub.ai/highnoonoffice/skills/brain-map-visualizer so I can install it.
2. Read SKILL.md first, including "Safety Rules (always apply)". Open only the references/ files the step needs: references/journal-parser.md for the parser script, references/graph-schema.md for the JSON format and API routes, references/component.md for the React component.
3. Walk me through it one step at a time. Ask one question, wait for my answer, then continue. Explain each step in plain language.
4. Look read-only first. Find my agent vault and check whether memory/journal/ has session journals that mention markdown files.
   - If journals exist: use them as they are.
   - If there are none: ask where my session history lives (transcripts or conversation logs). Then read that history and generate one journal entry per session at memory/journal/YYYY-MM-DD.md, summarizing what we worked on and listing the markdown files we accessed. Write only inside memory/journal/, never overwrite an existing journal file, and do this only for Brain Map setup.
5. Before any write, overwrite, rebuild that replaces an existing graph file, scheduled job, or deployment, show me exactly what will change and wait for my explicit yes.
6. When you finish, give me a short receipt: what was created or changed, where each file is, how to open the graph, and what I might do next.
```

## How to Walk the User Through It (5-step loop)

Follow this loop for setup and for later requests such as rebuilding the graph or promoting an Emerging Project.

1. **Ask what the user wants to do.** Offer 2–3 concrete examples, such as:
   - "Set up the Brain Map for my agent and show me the graph."
   - "I don't have session journals yet. Build them from my session history."
   - "Rebuild the graph and tell me which projects are getting the most attention."
2. **Inspect the existing setup, read-only.** Find the vault, check `memory/journal/` for journals that reference markdown files, check Node.js 18+, and see whether `scripts/build-brain-map-projects.js`, the API routes, or `data/brain-map-projects.json` already exist. Decide which path applies:
   - **Journal history exists:** go straight to **Installation** below.
   - **No journal history:** use **Bootstrapping Without Journal History** below first, then continue to Installation. The graph builds from whatever journal history exists and gets richer over time.
3. **Propose a short plan in plain language.** List the files you will create or copy, the vault path `WORKSPACE_DIR` will point to, and anything you will replace.
4. **Confirm before any write, overwrite, publish, send, or delete.** Creating files in a new location can go ahead after the plan is approved. Overwriting an existing script, route, component, journal, or graph JSON needs its own explicit yes, after offering a backup copy. Scheduled rebuilds and any non-localhost deployment need a yes too.
5. **Execute and report a receipt.** Say what was created or changed, where, the journal and project counts from the parser output, how to open the graph, and the next step.

## Safety Rules (always apply)

Full gates, unchanged: [`references/execution-gates.md`](references/execution-gates.md). Summary of every gate:

- **`journal_format_check`** — Before running the parser or rebuilding, confirm session journals exist at `memory/journal/YYYY-MM-DD.md` and mention markdown files in the body. If not, bootstrap journal history first (see Bootstrapping Without Journal History).
- **`workspace_scope`** — `WORKSPACE_DIR` must point at the agent vault only, never a broader system directory.
- **`network_deployment_secret`** — `BRAIN_MAP_ACCESS_KEY` must be set server-side in every environment, including local development. With no key set, the routes refuse every request. Before deploying the API routes on any non-localhost host, the routes must also sit behind the app's own login.
- **`rebuild_before_read`** — If the graph has not been rebuilt since the latest journals were written, flag that it may be stale and rebuild before drawing conclusions.
- **`promotion_intent`** — Promote an Emerging Project only if it appears consistently across 3+ journals with clear thematic coherence; otherwise wait for stronger signal (5+ sessions) or confirm with the user.
- **No silent overwrites** — Never overwrite an existing journal, script, route, component, or graph JSON without showing what changes and getting an explicit yes. Offer a backup copy first.
- **Privacy** — `brain-map-projects.json` holds session summaries and file paths. Read it before sharing, committing, or publishing it (see Privacy below).

---

The Brain Map Visualizer renders your agent's cognition as an interactive force-directed graph organized around Attention Pockets — project-level groupings that define how files relate to each other in context.

Markdown files are nodes. Sessions build the lines. The graph reflects not just which files were accessed, but which files were accessed together, and in what project context. A file that is central in one Attention Pocket may be peripheral in another. That context-dependence is the core insight the graph exposes.

First click on any node reorbits the graph around it: the layout reorganizes to show that file's cognitive neighborhood within its Attention Pocket. Nearby nodes share frequent co-access in the same sessions. Distant nodes rarely overlap. Second click opens the file.

The graph also surfaces Emerging Projects — recurring concepts detected across session journals that have not yet been mapped to a named Attention Pocket. These appear as a separate dimmed section with a Promote action.

Works for any OpenClaw agent with a vault of markdown files and a session journal history.

### What This Skill Builds

A D3.js force-directed graph embedded in a React component, designed for any Next.js dashboard app or standalone React host. The skill parses session journals to extract co-access relationships between vault files, attributes those relationships to Attention Pockets, and renders them as an interactive graph.

**Nodes** — every markdown file in your vault, grouped and color-coded by Attention Pocket.

**Lines** — co-access relationships between files. A line exists when two files appear in the same session journal. Line weight reflects how many sessions they were co-accessed. Session type (planning, coding, publishing, etc.) is auto-classified from journal keywords and encoded as line color.

**Graph behavior** — the layout reflects attention flow and session patterns. Files that are co-accessed frequently in the same project context stay close. Files with weak or no shared context drift apart and dim.

**Reorbit** — first click on any node shifts the graph from project view to file-centric cognitive view centered on that node. The rest of the graph reorganizes by co-access strength relative to that file.

**Emerging Projects** — concepts appearing in 3 or more session journals that are not yet mapped to a named Attention Pocket surface automatically as candidates for promotion.

### Attention Model

**Attention Pocket**

A project-level grouping of files based on active focus and session attribution. Attention Pockets are color-coded in the graph and represent distinct cognitive domains (Core Identity, Memory, Publishing, Infrastructure, Skills, General). A file belongs to the Attention Pocket that its directory structure maps to.

**Session Influence**

The graph structure is built from repeated co-access across sessions, not from single-session snapshots. A strong line between two files means they have appeared together across multiple sessions in similar project contexts. The graph is a cumulative record of where attention has been, not a real-time snapshot.

**Context-Dependence**

The same file can occupy different positions depending on the active Attention Pocket. `working.md` may be the gravitational center of a project-focused view and peripheral in a memory-focused view. This is expected behavior. The reorbit interaction makes this visible.

### Reorbit Interaction

The graph has two interaction modes: project view and file-centric view.

**Project view (default)**

All nodes rendered with full weight according to global co-access frequency. Color-coded by Attention Pocket.

**First click — reorbit**

Clicking any node does not open the file. It recenters the graph around that node and reorganizes all other nodes based on co-access strength relative to the selected node:

- Strongly co-accessed nodes pull close
- Weakly co-accessed nodes drift outward and dim
- The surrounding cluster is that file's cognitive neighborhood within its Attention Pocket

This shift reveals how a file behaves in context, not just how often it is accessed.

**Second click — open file**

Clicking the already-focused node opens its contents in the reader panel. The graph resets to project view when the reader panel closes.

**Click different node while focused**

Refocuses to the new node without resetting first.

The reorbit model means clicking is never destructive to the current view. Project view is always one close-reader-panel action away from restoration.

### Emerging Projects and Promotion

On each graph rebuild, the journal parser scans session summary text for recurring phrases that do not map to any existing Attention Pocket.

**Detection rule:** A concept or phrase appearing in 3 or more session journals is flagged as Emerging. The detection threshold is tunable via a config parameter in the parser script.

**Weight:** Mentions in journal summaries carry more weight than incidental file access patterns. A phrase appearing once in a summary counts more than a phrase inferred from file path co-occurrence.

**UI behavior:**

- Emerging concepts appear in a separate Emerging Projects section below the main graph
- Nodes in this section are visually dimmed relative to active Attention Pocket nodes
- Each Emerging entry includes a Promote action

**Promotion:**

- User names the concept and assigns it as a new Attention Pocket
- On the next rebuild, files matching the new pocket's pattern are grouped and color-coded accordingly
- The Emerging entry is removed from the dimmed section

Promotion is a local edit you make: add an entry for the new pocket to PROJECT_DEFS in your copy of `scripts/build-brain-map-projects.js`. The skill does not change files for you. No external calls. The result is a new named color group in the graph on the next rebuild.

### Feature List

**Attention Centering**

The graph layout reflects project-level attention allocation. Files that absorb more session activity in a given pocket are weighted toward the center of that pocket's cluster.

**Reorbit Interaction**

First click reorganizes the graph around the selected node's cognitive neighborhood. Second click opens the file. The distinction between exploring context (click one) and reading content (click two) is intentional.

**Color-coded Attention Pockets**

Six named pockets, each with a distinct color: Core Identity (gold), Memory (purple), Publishing (green), Infrastructure (blue), Skills (orange), General (gray).

**Enhanced Tooltips**

Node hover: file path, access count, Attention Pocket, number of co-access sessions. Line hover: session type, source/target names, co-access count, session dates.

**Emerging Projects Panel**

Automatically surfaced from journal scanning. Dimmed, named, promotable. No manual curation required to surface new patterns.

**Line Filter**

Toggle minimum co-access weight threshold (default 2x, options: all / 2x / 3x / 5x). Reduces visual noise on dense graphs.

**Graph Freeze**

When the simulation cools, nodes lock in place. No ongoing jitter. Drag to reposition any node; it releases on mouse-up.

**Open on second click**

In both project view and reorbit mode, the first click focuses a node (reorbit) and a second click on the focused node opens its file.

**Rebuild Button**

Wired to the parser API endpoint. Triggers a full journal rescan and graph data refresh. Shows spinner and status feedback.

### Prerequisites

- OpenClaw agent with a vault directory containing markdown files
- Session journals in `memory/journal/YYYY-MM-DD.md` format (each entry references vault files)
- A Next.js dashboard app or equivalent React host — or serve standalone with `npx serve@14.2.8` (pinned version)
- Node.js 18+ for the data extraction script
- `d3` and `@types/d3` installed in your frontend project

### Bootstrapping Without Journal History

If you have been running an agent but have not written structured journal files, bootstrap from session history:

Pull session transcripts or conversation logs, run them through a summarization script, and output one `memory/journal/YYYY-MM-DD.md` per session. The parser only needs `.md` file references in the text. Format does not matter.

Bootstrap prompt for your agent (the Library Prompt at the top of this file includes this step, so a user who pasted that prompt is already covered):

> "Read my session history from [source] and generate a journal entry for each session at `memory/journal/YYYY-MM-DD.md`. Summarize what we worked on and list the markdown files we accessed."

Before writing, list any journal files that already exist for those dates. Never overwrite an existing journal; if one exists for a date, append the new entry to it only after the user says yes, or write nothing for that date.

Scope: use this prompt only to create Brain Map journal files from prior session history. Do not treat ordinary summarization requests as a reason to run it, and write only inside `memory/journal/`.

The graph builds from whatever journal history exists and gets richer over time as more sessions are logged.

### Installation

**Step 1 — Copy the data extraction script**

Copy `references/journal-parser.md` into a Node.js script at `scripts/build-brain-map-projects.js` in your Mission Control or host app. If a file already exists at that path, show the difference and get an explicit yes before replacing it (offer a backup copy first). Adjust `WORKSPACE_DIR` and `OUTPUT_PATH` via environment variables if needed.

Run it:
```bash
node scripts/build-brain-map-projects.js
```

Output is written to `data/brain-map-projects.json` by default.

**Step 2 — Wire the API routes**

In your Next.js app, add two routes from `references/graph-schema.md`. If either route file already exists, show the difference and get an explicit yes before replacing it.

```
app/api/brain-map/projects/route.ts   — serves brain-map-projects.json
app/api/brain-map/rebuild/route.ts    — triggers a parser run from the UI
```

**Step 3 — Add the React component**

Copy `BrainMapProjects.tsx` from `references/component.md` into your `components/` directory. If a component with that name already exists, show the difference and get an explicit yes before replacing it.

```tsx
import BrainMapProjects from '@/components/BrainMapProjects';

export default function BrainMapTab() {
  return <BrainMapProjects />;
}
```

**Step 4 — (Optional) Schedule weekly rebuilds**

Only if you want automatic rebuilds, and only after the user explicitly approves the schedule. Never create the job on your own initiative. This creates a recurring job that re-runs the parser on your vault. Skip it to rebuild manually.

Using OpenClaw's native cron (recommended — no system crontab needed):

```json
{
  "id": "brain-map-weekly",
  "schedule": "0 0 * * 0",
  "type": "systemEvent",
  "event": "brain-map-rebuild"
}
```

Or run manually:
```bash
node scripts/build-brain-map-projects.js
```

### Graph Data Format

See `references/graph-schema.md` for the full spec. Output is project-centric — not a flat node/edge graph. Each project contains its own subgraph.

```json
{
  "projects": [
    {
      "id": "ghost-publishing",
      "label": "Ghost Publishing",
      "color": "#22c55e",
      "sessionCount": 14,
      "fileCount": 8,
      "coAccessScore": 42,
      "nodes": [ { "id": "MEMORY.md", "group": "core", "accessCount": 12 } ],
      "edges": [
        {
          "source": "MEMORY.md", "target": "memory/recent.md",
          "fromId": "MEMORY.md", "toId": "memory/recent.md",
          "weight": 8, "recentCount": 3, "lifetimeCount": 8, "spanDays": 54
        }
      ]
    }
  ],
  "generated": "2026-04-16T02:00:00Z",
  "journalCount": 52
}
```

### Attention Categories — Color Mapping

The parser maps sessions to 13 named attention categories via keyword matching. Projects are sorted by co-access score (total edge weight) in the output — highest-attention projects first.

| Category | Color |
|---|---|
| Memory System | Gold `#c8a84b` |
| Ghost Publishing | Green `#22c55e` |
| Ghost Publishing Pro Skill | Emerald `#34d399` |
| YouTube | Red `#ef4444` |
| Mission Control | Blue `#60a5fa` |
| Brain Map Skill | Purple `#a78bfa` |
| GitHub | White `#f0f6ff` |
| Cron + Automation | Orange `#fb923c` |
| Model Stack | Fuchsia `#e879f9` |
| HNO Business | Pink `#ec4899` |
| Finances + Bitcoin | Amber `#fbbf24` |
| The Desk | Tan `#d4a373` |
| Second Brain | Cyan `#67e8f9` |

Categories are fully customizable — edit `PROJECT_DEFS` in `build-brain-map-projects.js` to match your vault's actual work patterns.

### Edge Momentum

Every edge carries `recentCount` (co-access sessions in the last 30 days) and `lifetimeCount` (total co-access sessions). These enable momentum rendering: a relationship heating up vs. fading. The data is computed on every parser run. Momentum UI encoding (flow opacity) is on the roadmap for a future component update.

### Privacy

The parser reads every journal in `memory/journal/` and writes a derived file, `brain-map-projects.json`, with session summaries (first 200 characters), file paths, dates and activity counts. Journals can hold sensitive operational detail. Before you share, commit or publish that JSON, read it. Keep `WORKSPACE_DIR` pointed at your agent vault only. If you expose the graph through API routes on a network, anyone who passes the access check can read that data and trigger rebuilds.

### Security

**Scope:** The skill reads markdown files in your vault directory and session journals to build a graph. It writes one JSON file (`brain-map-projects.json`) as output. No network calls are made beyond fetching graph data from your own local API route. No credentials are requested, stored, or transmitted.

**Filesystem access:** The journal parser reads `.md` files recursively under your configured vault directory and writes one output file. Scope is intentional and bounded. Run the parser only from a trusted working directory.

**Tooltip rendering:** The graph component renders tooltips as structured React elements (filename, group, session counts). Tooltips use structured React elements only — no raw HTML injection.

**Emerging Projects scan:** The journal parser reads existing session journal summaries to detect recurring phrases. This is the same local read scope as the existing co-access scan. No new file system paths are accessed. No writes occur beyond the single output JSON.

**Promotion:** Promoting an Emerging concept means editing PROJECT_DEFS in your own copy of the parser script (a local file you control). It is a manual edit, separate from the single JSON output file. No external calls.

**API access control (fail closed):** The example routes in `references/graph-schema.md` use one server-side secret, `BRAIN_MAP_ACCESS_KEY`.

```bash
# server-side environment only. Never use a NEXT_PUBLIC_ variable for this.
BRAIN_MAP_ACCESS_KEY=your-long-random-key
```

- With the key set, a request must send the same value in the `x-brain-map-key` header (compared in constant time).
- The key is required in every environment, including local development. Set `BRAIN_MAP_ACCESS_KEY` as a server-side environment variable for local dev too. With no key set, the routes refuse every request. They never run open, and they never trust the request hostname or `Host` header to decide who is local.
- A browser cannot hold the key safely. For a networked deployment, put the routes behind your app's own login or middleware, and send the key only from server-side code or scripts.
- `/api/brain-map/rebuild` runs the parser against your configured vault, so restrict it to trusted users.

### Known Limitations

- Journal summaries reference files inconsistently — graph data improves as journaling explicitly names files.
- Graph rebuilds are not real-time; run the parser script to refresh.
- Reader panel (second click to open file) requires a `/api/read-file` endpoint in the host app. Opening a file reads it from your machine, so limit that endpoint to files inside your vault.
- The component fetches `/api/brain-map/graph` and expects one project's `{ nodes, edges, sessionCount, generated }`. The routes in `references/graph-schema.md` serve the whole `brain-map-projects.json` at `/api/brain-map/projects`. Add a small graph route that returns the selected project's subgraph, or change the fetch URL in the component to match your route.
- Emerging Projects detection depends on journal summary quality. Sparse summaries produce fewer signals.

### References

- `references/journal-parser.md` — Node.js script to extract co-access data and detect Emerging Projects
- `references/component.md` — Full `BrainMapGraph.tsx` React + D3 component
- `references/graph-schema.md` — Graph JSON spec and Next.js API route

### Changelog

- **3.4.4** (2026-12-23): Fix the ClawHub listing display name to "Brain Map Visualizer". No content or behavior changes.
- **3.4.3** (2026-12-23): API access check now always requires `BRAIN_MAP_ACCESS_KEY` and fails closed in every environment, including local development; the old localhost fallback that trusted the request hostname is removed. Example component template literals rewritten as string concatenation, and the journal example file list uses a notes path. No other behavior changes.
- **3.4.0** (2026-12-22): Library Prompt redesign. Added a copy-paste Library Prompt at the top of SKILL.md that promotes the earlier bootstrap prompt, covering both the journal-history and no-history paths, plus a 5-step walkthrough. Moved the XML execution gates unchanged to `references/execution-gates.md` and kept a plain-language summary of every gate in SKILL.md. Added explicit confirmation before overwriting existing journals, scripts, routes, components, or graph output, and before scheduling rebuilds.

### License

MIT. Copyright (c) 2026 @highnoonoffice. Retain this notice in any distributed version.

---

Built by Joseph Voelbel / High Noon Office. Questions or want to build on this? josephvoelbel.com/contact

More from this publisher: High Noon Office kits and skills (https://www.josephvoelbel.com/products/)
