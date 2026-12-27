---
name: second-brain-visualizer
version: 1.7.6
description: "Unload your cognitive baggage. Drop ideas anywhere, find the signal later. Captures ideas in a local markdown ledger, optionally ingests messages from one private Slack or Telegram channel you choose (only if you set it up and confirm it; ingestion is manual and on-demand by default, and any recurring daily or weekly ingestion schedule is a separate opt-in that is created only after you explicitly confirm both the schedule and the channel), and clusters your notes with an LLM through your local OpenClaw gateway (127.0.0.1 by default; a remote gateway only over HTTPS if you opt in). Clustering sends your full note text through that gateway to whichever model provider your OpenClaw config uses."
homepage: https://github.com/highnoonoffice/hno-skills
source: https://github.com/highnoonoffice/hno-skills/tree/main/second-brain-visualizer
license: MIT-0
credentials:
  - name: "openclaw-gateway.json"
    description: "Required. Keep your gateway config at ~/.openclaw/credentials/openclaw-gateway.json, with fields: host (default: 127.0.0.1), port (default: 18789), key (your OpenClaw gateway auth key). Keep host set to 127.0.0.1 to ensure atom corpus stays on-machine."
    required: true
  - name: "slack-sb.json"
    description: "Optional. Slack bot API key for automated ingestion from a private Slack channel. Format: { apiKey: string }"
    required: false
  - name: "telegram-sb.json"
    description: "Optional. Telegram bot API key for automated ingestion from a private Telegram channel. Format: { apiKey: string, chat_id: string }"
    required: false
metadata:
  openclaw:
    requires:
      bins: [node]
      config: ["~/.openclaw/credentials/openclaw-gateway.json"]
    envVars:
      - name: OPENCLAW_VAULT
        description: Path to your vault directory containing memory/second-brain.md
        required: false
      - name: SBV_MODEL
        description: LLM model for clustering and insight generation (default openclaw:main)
        required: false
      - name: SBV_ALLOW_REMOTE
        description: Set to 1 only if you deliberately want a remote gateway host. Remote hosts are contacted over HTTPS only.
        required: false
  toolScope:
    env: "Reads optional OPENCLAW_VAULT, SBV_MODEL, SBV_ALLOW_REMOTE, SBV_ATOMS_FILE, SBV_CLUSTERS_FILE, and HOME to locate local files and settings."
    network: "POSTs atom text to the OpenClaw gateway (127.0.0.1 by default; remote only with SBV_ALLOW_REMOTE=1 over HTTPS). Optional Slack or Telegram ingestion, only if the user sets it up, calls those providers' APIs with the user's own bot key."
    files: "Reads the local ledger and user-created credential files; writes parsed atoms and cluster JSON, plus a starter ledger only if none exists."
    schedules: "None are created by the skill. A recurring ingestion cron is optional and created only after the user's explicit confirmation."
  config:
    - OPENCLAW_VAULT: "Path to your vault directory containing memory/second-brain.md"
    - SBV_MODEL: "LLM model for clustering and insight generation (default: openclaw:main)"
    - SBV_ATOMS_FILE: "Output path for parsed atoms JSON"
    - SBV_CLUSTERS_FILE: "Output path for cluster JSON"
  dataFlow:
    - "Reads local markdown ledger from OPENCLAW_VAULT/memory/second-brain.md"
    - "POSTs atom corpus to LLM via OpenClaw gateway at the host configured in ~/.openclaw/credentials/openclaw-gateway.json (default: 127.0.0.1) — keep host set to localhost to ensure data stays on-machine"
    - "By default everything stays on 127.0.0.1. cluster.js refuses any remote gateway host unless you set SBV_ALLOW_REMOTE=1, and then uses HTTPS only. If you configure a remote host, your notes and gateway key go to that host. Where the gateway routes the LLM call is controlled by your OpenClaw config"
    - "Insights in the visualizer are requested only when you click Get a deeper read"
    - "Optional ingestion credentials (Slack, Telegram) stored locally in ~/.openclaw/credentials/ — never sent externally"
    - "Privacy: the gateway at 127.0.0.1 is only the first hop. The gateway forwards the clustering and insight requests to the model provider configured in OpenClaw, which may be a hosted provider. Before the first clustering run, confirm which provider that is and check its privacy and retention settings; a model hosted locally keeps the notes on your machine. Leave out notes you would not want a provider to process"
    - "Optional channel ingestion: only if you ask for it, reads new messages from one private Slack or Telegram channel you choose, using your own bot key, and appends them to the local ledger. Telegram keeps messages on its servers; Telegram capture is manual and on-demand by default (copy or forward posts yourself, or use a dedicated bot through your OpenClaw Telegram channel integration). A recurring daily or weekly ingestion schedule is created only after you explicitly confirm the channel, schedule, and action"
permissions:
  - env
  - network
---

# Second Brain Visualizer

## Start Here: Library Prompt

Paste this into your agent to start. It works whether the skill is already installed or you only have the ClawHub page.

```text
You are helping me set up and use the Second Brain Visualizer skill (ClawHub: highnoonoffice/skills/second-brain-visualizer).

1. Find the skill. If it is installed, open its folder (usually skills/second-brain-visualizer/ or ~/.openclaw/skills/second-brain-visualizer/). If it is not installed, tell me and point me to https://clawhub.ai/highnoonoffice/skills/second-brain-visualizer so I can install it.
2. Read SKILL.md first, including "Setup Walkthrough". Then open only the references/ files the step needs: references/install.md for the full install steps, references/setup.md for writing first atoms, references/ingestion.md for Slack, Telegram, WhatsApp, or Gmail capture, and references/parser.js, references/cluster.js, and references/component.tsx for the code.
3. Walk me through setup one step at a time. Ask one question, wait for my answer, then continue. Explain each step in plain language.
4. Check things read-only first: whether OpenClaw and Node.js 18+ are installed, where my vault is, whether memory/second-brain.md already exists, and whether ~/.openclaw/credentials/openclaw-gateway.json exists (never print the key).
5. Before any write, overwrite, append to my ledger, package install, scheduled ingestion, or delete, show me exactly what will change and wait for my explicit yes. Never overwrite an existing ledger or notes.
6. When you finish, give me a short receipt: what was created or changed, where each file is, how many atoms and clusters were found, how to open the visualizer, and what I might do next.
```

## Setup Walkthrough (5-step loop)

Follow this loop for setup and for later requests such as re-clustering or adding a capture channel.

1. **Ask what the user wants to do.** Offer 2–3 concrete examples, such as:
   - "Set up my Second Brain from scratch and show me my first clusters."
   - "Re-cluster my notes and tell me what patterns are forming."
   - "Connect a private Slack or Telegram channel so my drops land in the ledger."
2. **Inspect the existing setup, read-only.** Check the prerequisites in [`references/install.md`](references/install.md): OpenClaw running, Node.js 18+, an LLM configured, and the vault path. Check whether `memory/second-brain.md` already exists and how many atoms it holds, and whether the gateway credentials file exists. Do not print any key.
3. **Propose a short plan in plain language.** Say which steps from `references/install.md` apply, which files will be created, and whether any existing file would be touched. If a ledger already exists, the plan keeps it unchanged.
4. **Confirm before any write, overwrite, publish, send, or delete.** Creating the starter ledger only happens if none exists (the install command refuses to overwrite one). Editing scripts, installing packages, appending atoms, setting up ingestion or schedules, and deleting any data each need an explicit yes.
5. **Execute and report a receipt.** Say what was created or changed, where, the atom and cluster counts, how to open the visualizer, and the next step (for example, writing a few more atoms as in [`references/setup.md`](references/setup.md)).

Setup references: [`references/install.md`](references/install.md) (install steps) · [`references/setup.md`](references/setup.md) (first atoms and troubleshooting) · [`references/ingestion.md`](references/ingestion.md) (capture channels) · [`references/sample-ledger.md`](references/sample-ledger.md) (example ledger)

---

## Tool scope

What this skill uses, and nothing more:

- **Files:** reads your atom ledger (`OPENCLAW_VAULT/memory/second-brain.md`) and the credential files stored under `~/.openclaw/credentials/` (gateway, and optionally Slack or Telegram). Writes only the parsed atoms and cluster JSON files, plus the starter ledger during setup, which never overwrites an existing ledger. It sets up no cron job, startup script or background service by itself.
- **Environment variables (all optional):** `OPENCLAW_VAULT`, `SBV_MODEL`, `SBV_ALLOW_REMOTE`, `SBV_ATOMS_FILE`, `SBV_CLUSTERS_FILE`.
- **Network:** the clustering and insight scripts send your atom text to the OpenClaw gateway named in `openclaw-gateway.json`, which is `127.0.0.1` by default. `cluster.js` refuses any other host unless you set `SBV_ALLOW_REMOTE=1`, and then uses HTTPS only. The component talks only to your own app routes (`/api/second-brain/...`). Optional ingestion from Slack or Telegram calls those providers' APIs with your own bot key, only if you set that up. The gateway may forward model requests to the provider configured in OpenClaw (see Privacy below).
- **Commands:** `node` runs the two reference scripts. No shell pipelines, no downloads of code.
- **Never:** no credential is sent anywhere except to the service it belongs to.

## Privacy (read before clustering or connecting a channel)

- **Where your notes go.** Clustering and "deeper read" insights send your full atom text to your OpenClaw gateway (`127.0.0.1` by default). The gateway then sends it to the model provider configured in OpenClaw, which can be a hosted provider with its own retention rules. Localhost only describes the first hop.
- **Before the first clustering run,** the agent tells you this, asks you to confirm which model provider your gateway uses, and suggests checking that provider's privacy and retention settings. If you want the notes to stay on your machine, use a model hosted locally. Leave out notes you would not want a provider to process.
- **Channel ingestion is optional and opt-in.** Nothing reads Slack or Telegram unless you set it up. It reads only the one private channel you choose. A recurring schedule (daily or weekly) is created only after you explicitly confirm the channel, the schedule, and what gets copied. The skill never creates a schedule by itself.
- **Deleting data** removes the local copies listed in `references/setup.md`. Source channels, gateway logs, model-provider retention, and backups may still hold copies.

Your brain wasn't designed to hold data. It was designed to produce it.

Pick a channel — Slack, Telegram, WhatsApp, Gmail, a private Discord. Every time something interesting moves through your mind, drop it. A line. A fragment. A joke that might be a product idea. Voice to text at a red light. You don't have to carry it anymore.

Second Brain Visualizer reads what accumulates. Not to categorize it. To find the signal underneath the noise — the questions you keep returning to in different disguises, the tensions you're working out across dozens of unrelated notes, the creative territory you're actively mapping without realizing it.

One note is just a note. Fifty notes across three weeks is a pattern. A year of notes is a portrait of how you think.

The clustering engine reads for intent, not keywords. A note about LLM inference costs and a quote from Simone Weil may belong in the same cluster if they're reaching toward the same underlying question. Clusters surface with a name, a one-sentence insight, and a status: ESTABLISHED, FORMING, or FADING. Tensions show you where you're arguing with yourself. Notable absences show you what your idea stream isn't touching yet.

This is not a note-taking app. Most note-taking tools are mirrors — they show you what you put in. This reads what it means.

---

### What It Does

Your raw idea stream gets parsed into **atoms** — the smallest units of intent. Atoms are clustered by **affinity of meaning**, not keyword overlap. A note about LLM inference costs and a quote from Simone Weil may belong in the same cluster if they're both probing the same underlying question about attention and value.

Each cluster gets:
- A sharp name capturing the underlying drive (not a generic domain label)
- A one-sentence insight: what does this pattern reveal about how you think?
- A status: ESTABLISHED, FORMING, or FADING
- A confidence score and time spread across your corpus

The visualizer also surfaces:
- **Emerging signals** — atoms with distinct intent that haven't massed into clusters yet
- **Tensions** — places where your idea stream is arguing with itself across multiple notes
- **Notable absences** — creative and intellectual domains conspicuously missing from the stream

---

## The Clustering Formula

**Step 1 — Raw input becomes atoms**

Every drop gets parsed into a structured atom: timestamp, verbatim text, type (thought / task / strategy / creative / idea-jar / etc.), signal heat (hot / warm / cool), and whether it's actionable. The roughness is preserved — voice-to-text errors, fragments, incomplete sentences. That's intentional.

**Step 2 — Atoms are read for intent, not words**

This is where it diverges from every other note-taking system. The clustering prompt doesn't ask "what words appear frequently?" It asks: what is this person actually working out?

The governing rule: two atoms belong together if they're reaching toward the same underlying question — even if they use completely different language. A note about why Bitcoin rewards people who can wait and a line about what it feels like the half-second before a room full of strangers decides to laugh can belong in the same cluster — if both are reaching toward the same question about what it means to give something your full attention on purpose.

**Step 3 — Categories emerge from mass and direction**

Constraints the prompt enforces:

- Minimum 3 atoms to form a cluster
- 3–10 clusters total, determined by data (no predetermined slots)
- No domain labels — not "Technology," not "Business." Names must capture the underlying drive
- A quiet cluster isn't deleted — it becomes FADING

**Step 4 — Four outputs surface**

| Output | What it is |
|---|---|
| Clusters | Named patterns with insight, status (ESTABLISHED / FORMING / FADING), confidence, and time spread in weeks |
| Emerging signals | Atoms with distinct intent but not enough mass yet to cluster |
| Tensions | Places where your idea stream is arguing with itself across notes |
| Absences | Intellectual territory conspicuously missing from your corpus given your overall profile |

The core IP is the prompt instruction: *"Do not impose categories onto the data. Let the categories emerge from the mass and direction of the atoms."* Everything else is scaffolding around that one rule.

---

<details>
<summary><em>Technical implementation</em></summary>

*1. Drop ideas anywhere*
*You already have a channel you use. Voice to text, half a sentence, a project name with no context. Raw is fine. The roughness is the point — it's what unguarded thinking looks like.*

*2. Parser extracts atoms*
*`references/parser.js` reads your second brain markdown ledger and extracts structured atoms with timestamp, raw text, type, signal, and optional next action.*

*3. Clustering engine reads for intent*
*`references/cluster.js` passes your full atom corpus to an LLM with a custom intent-based prompt. The prompt reads for what you're actually working out, not what words you used. Outputs clusters, tensions, emerging signals, and absences as structured JSON.*

*4. Visualizer shows you the map*
*`references/component.tsx` renders a D3 force-directed graph where nodes are sized by atom count × time spread. Click any node to expand: the base insight, an LLM-generated deeper read in gold, and the full list of atoms that make up the cluster. Tensions, signals, and absences scroll below.*

*Full prompt in `references/cluster.js`.*

</details>

---

### Atom Schema

Each atom in your markdown ledger:

```
### ts: <unix_timestamp>
- **date:** YYYY-MM-DDTHH:MM:SS UTC
- **raw:** verbatim text (voice to text, misspelled, incomplete — all valid)
- **type:** thought | task | strategy | creative | meta | idea-jar | visual | link
- **tags:** freeform, comma-separated
- **signal:** hot | warm | cool
- **actionable:** yes | no
- **nextAction:** optional single-sentence move
```

---

### Cluster Output Schema

```json
{
  "clusters": [
    {
      "id": "stable-kebab-id",
      "name": "Sharp name capturing underlying drive",
      "insight": "One sentence: what does this pattern reveal?",
      "atom_ids": ["sb-1234", "sb-5678"],
      "confidence": 0.87,
      "status": "ESTABLISHED",
      "time_spread": 4,
      "category": "CRAFT"
    }
  ],
  "emerging_signals": ["sb-9999"],
  "tensions": [
    {
      "name": "Tension name",
      "atom_ids": ["sb-1", "sb-2"],
      "description": "What the person is working out"
    }
  ],
  "absences": ["Creative territory missing from the stream"]
}
```

---

### Example Output (85 atoms, 8 clusters)

| Cluster | Status | Atoms | Spread |
|---|---|---|---|
| Systems Over Shortcuts | ESTABLISHED | 7 | 2w |
| Language as Load-Bearing Structure | ESTABLISHED | 8 | 3w |
| The Speed Paradox | ESTABLISHED | 8 | 3w |
| Agent Failure as Intelligence | ESTABLISHED | 7 | 4w |
| Friction as Design Oracle | FORMING | 5 | 4w |
| Craft as Moral Position | ESTABLISHED | 7 | 3w |
| The Protagonist Problem | ESTABLISHED | 7 | 4w |
| Deliberate Presence as Counterculture | FORMING | 6 | 2w |

---

### Prerequisites

- OpenClaw agent with a vault markdown ledger (atoms in the schema above)
- Node.js 18+
- A Next.js dashboard or equivalent React host for the visualizer
- `d3` and `@types/d3` installed
- An LLM API configured in OpenClaw (for clustering and insight generation)

---

### Roadmap

- [ ] Setup guide for new users building their first atom ledger
- [ ] Configurable ingestion from Slack, Telegram, WhatsApp, Gmail
- [ ] Cluster diff across runs (what emerged, merged, faded)
- [ ] Full-graph view with atoms as sub-nodes
- [ ] Cluster history timeline

---

### Changelog
- **1.7.4** (2026-12-23): Review-badge fixes. The clustering prompt in `references/cluster.js` is laid out as short lines instead of one very long line, and leftover commented-out log lines are removed; the prompt text and behavior are unchanged. Added a top-level `permissions` declaration (env, network) matching the existing tool scope: optional environment settings and the local OpenClaw gateway.
- **1.7.3** (2026-12-23): Review-badge fixes. `references/cluster.js`, `references/parser.js`, `references/component.tsx`, and the Slack atom example in `references/ingestion.md` no longer use JavaScript template literals (backtick strings); they build the same strings with concatenation and array joins, so scanners can inspect the code fully, with identical behavior. The raw Telegram Bot API `fetch()` example is removed from the ingestion guide; Telegram capture is now manual and on-demand by default (copy, forward, or export posts from your one private Telegram channel), with the optional dedicated bot used only through an OpenClaw Telegram channel integration. The dedicated-bot privacy guidance is kept. Two credential-file descriptions are reworded without changing their meaning.
- **1.7.2** (2026-12-23): Green-badge fixes. Ingestion is now described as manual and on-demand by default in every file. Creating a recurring schedule requires a separate explicit yes to the schedule itself, and the cron example is marked to run only after that yes. The Telegram example now requires a bot dedicated to the one private channel, requests only channel posts (`allowed_updates: ["channel_post"]`), keeps the chat ID check, and says never to read unrelated DMs or groups or use a shared bot.
- **1.7.1** (2026-12-22): Green-badge fixes. The frontmatter description now discloses all capabilities: local markdown idea capture, optional ingestion from one private Slack or Telegram channel chosen by the user, opt-in recurring ingestion schedules, and LLM clustering through the local OpenClaw gateway and its configured model provider. Added a Privacy section, data-flow entries for provider routing and channel ingestion, and declared the environment and network tool scope in frontmatter metadata. Ingestion guide: automated and scheduled ingestion is opt-in, limited to one private channel, and needs explicit confirmation; Telegram example reads the bot key from the credentials file, filters to the chosen chat, and discloses the api.telegram.org data flow. Install and setup guides now warn that clustering sends the full note corpus through the gateway to its configured model provider. Removed the claim that nothing else keeps a copy after deletion.

- **1.7.0** (2026-12-22): Library Prompt redesign. Added a copy-paste Library Prompt and a guided 5-step setup walkthrough at the top of SKILL.md, with links to `references/install.md`, `references/setup.md`, `references/ingestion.md`, and `references/sample-ledger.md`. All reference files, including `references/install.md`, are unchanged.

### Credit

The original idea to build a second brain capture system came from a conversation with **Nate B. Jones**. The architecture, clustering engine, and visualizer are original work — but the seed was his.

---

### License

MIT-0. Copyright (c) 2026 @highnoonoffice. No attribution required.

---

Built by Joseph Voelbel / High Noon Office. Questions or want to build on this? josephvoelbel.com/contact

More from this publisher: High Noon Office kits and skills (https://www.josephvoelbel.com/products/)
