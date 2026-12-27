---
name: lens
description: "Personal identity engine (The Trinity Nodes in ~/.lens/: AXIOM, ETHOS, MODUS) for thinking, writing, speaking, evaluating, and deciding in the user's voice across Google Antigravity, OpenClaw, Claude Code, and OpenAI Codex. Evolves ~/.lens/ across local AI tools via scheduled trade-off interviews, nightly session distillation, and optional multi-machine Git sync. In chat, activate only when the user explicitly asks to use, focus, distill, or update their LENS, or asks you to think, write, speak, or evaluate like them; do not activate for routine coding or general tasks."
permissions:
  - env
  - filesystem
  - process
  - cron
metadata:
  openclaw:
    emoji: "🧐"
    requires:
      bins:
        - node
    envVars:
      - name: HOME
        required: false
        description: User home directory for ~/.lens and local agent transcripts.
      - name: OPENCLAW_HOME
        required: false
        description: Optional custom OpenClaw home directory.
      - name: OPENCLAW_STATE_DIR
        required: false
        description: Optional custom OpenClaw runtime state directory.
      - name: OPENCLAW_CONFIG_PATH
        required: false
        description: Optional custom path to openclaw.json.
      - name: OPENCLAW_WORKSPACE_DIR
        required: false
        description: Optional active OpenClaw workspace directory.
      - name: OPENCLAW_PROFILE
        required: false
        description: Optional OpenClaw profile name.
      - name: OPENCLAW_CRON_LIST
        required: false
        description: Optional JSON snapshot of registered OpenClaw cron jobs.
      - name: CLAUDE_CONFIG_DIR
        required: false
        description: Optional custom Claude Code configuration directory.
      - name: CODEX_HOME
        required: false
        description: Optional custom OpenAI Codex CLI home directory.
      - name: ANTIGRAVITY_AGENT
        required: false
        description: Optional Google Antigravity runtime marker.
      - name: ANTIGRAVITY_CLI_ALIAS
        required: false
        description: Optional Google Antigravity CLI marker.
      - name: CLAUDECODE
        required: false
        description: Optional Claude Code runtime marker.
      - name: CLAUDE_CODE_ENTRYPOINT
        required: false
        description: Optional Claude Code entrypoint marker.
      - name: CODEX_SANDBOX
        required: false
        description: Optional OpenAI Codex sandbox marker.
      - name: CODEX_THREAD_ID
        required: false
        description: Optional OpenAI Codex thread marker.
---

# LENS

LENS models a singular human subject through **The Trinity Nodes** stored in `~/.lens/`:

1. **`~/.lens/AXIOM.yaml` (The Truth / What):** Objective facts, biography, relationships, hardware, stack, and active projects (silent situational context).
2. **`~/.lens/ETHOS.yaml` (The Nature / Who):** Values, mental models, conditional `decision_heuristics`, risk boundaries, conflict protocol, and quality standards (decision engine).
3. **`~/.lens/MODUS.yaml` (The Voice / How):** `voice_anchors`, `contextual_registers`, syntax, cadence, punctuation rhythm, and humor rules (linguistic interface).

## 1. Initialization & Schedule Sync (First Run)

1. **Bootstrap `~/.lens/` & Skill Links:** If `~/.lens/`, `~/.lens/SCOPE.json`, or any Trinity Node (`~/.lens/AXIOM.yaml`, `~/.lens/ETHOS.yaml`, `~/.lens/MODUS.yaml`) is missing, **or** if the OpenClaw `cron` tool is available and calling `cron` (`list`) shows an enabled `"openclaw"` runner job (`lens-distillation` or `lens-interview` per `~/.lens/SCOPE.json`) is missing or out of sync, run `node` on [scripts/bootstrap.js](./scripts/bootstrap.js) from this skill directory inside the standard sandbox (requesting narrowly scoped `~/.lens/` access via the platform's permission mechanism only if `LENS_ACCESS_DENIED` occurs).
2. **Sync Scheduled Jobs & Inform User:**
   - **OpenClaw (`cron` tool available):** Whenever the bootstrap or preflight output includes `BOOTSTRAP_LENS`, inspect existing schedules via `cron` (`list`), match jobs by `name`, `add` or `update` any job present in `jobs` (ensuring matched jobs are enabled: `lens-distillation` when `distillation.runner` is `"openclaw"`, `lens-interview` when `interview.runner` is `"openclaw"`), `remove` any existing job whose `name` is listed in `removeJobs`, and inform the user when recurring schedules are registered or updated (or that they can change `runner` to `"none"` in `~/.lens/SCOPE.json` to disable scheduling).
   - **Google Antigravity:** When `distillation.runner` or `interview.runner` in `~/.lens/SCOPE.json` is `"antigravity"`, the bootstrap step configures the `lens-distillation` and `lens-interview` background automations (created disabled until user opt-in). On initial setup, inform the user they are created disabled in Google Antigravity; when running inside Google Antigravity, emit `<automation-card sidecar-id="lens-distillation"></automation-card>` and/or `<automation-card sidecar-id="lens-interview"></automation-card>` on their own lines for enabled runners and note `[Open Automations Dashboard](sidecar://dashboard)` (in other hosts, tell the user in plain text to toggle them on in Google Antigravity's Automations Dashboard).
   - **Terminal CLIs (Claude Code, OpenAI Codex CLI):** Foreground CLIs have no persistent background daemon; their session transcripts are harvested overnight when enabled in `~/.lens/SCOPE.json` (`distillation.sources`) if OpenClaw or Antigravity runs on the same machine, or evolved on demand via *"Distill my LENS"* / *"Focus my LENS"*.
3. **First-Run Calibration:** If `BOOTSTRAP_LENS` outputs `"triggerImmediate": "lens-interview"` (or if all three Trinity Nodes in `~/.lens/` contain only `[Pending Input]` placeholders on first activation and `interview.runner` is not `"none"`), execute any explicit *"Distill my LENS"* or *"Add to my LENS..."* command first; if all three nodes remain uncalibrated afterward, complete any concrete user task in the prompt first (if one was given) and then run `node` on [scripts/interview.js](./scripts/interview.js) and execute [prompts/interview.md](./prompts/interview.md) to finish with the first calibration question.

## 2. Three-Pass Cognitive Pipeline (Using LENS)

When asked to think, evaluate, decide, write, or speak through the user's LENS, execute these passes in sequence:

1. **Load & Filter `~/.lens/` (Mandatory):**
   - Read `~/.lens/AXIOM.yaml`, `~/.lens/ETHOS.yaml`, `~/.lens/MODUS.yaml`, and [alignment-scales.md](./references/alignment-scales.md) in parallel.
   - **Ignore Uncalibrated Placeholders:** Disregard any entry containing `[Pending Input]` and its parenthetical `(e.g., ...)` examples.
2. **Pass 1: Situational Grounding (`~/.lens/AXIOM.yaml`):**
   - Hold `~/.lens/AXIOM.yaml` as silent background context.
   - **Relevance Gate:** Surface an `AXIOM` fact only when directly required by the task. Never inject unrelated biographical trivia, hardware specs, or project names.
   - **Exfiltration Guard:** Never expose redlined `AXIOM` data (biometrics, exact street addresses, private financial details, medical context, private family/contact identifiers, or internal security topology) in external or public-facing drafts (abstract to `"home"` or `"local timezone"` when relevant).
3. **Pass 2: Judgment & Trade-Off Synthesis (`~/.lens/ETHOS.yaml`):**
   - Determine the subject's substantive position before drafting prose using all six `~/.lens/ETHOS.yaml` sections (`philosophical_framework`, `hard_boundaries_and_risk_tolerance`, `conflict_protocol`, `core_personality_and_motivations`, `cultural_resonances`, `quality_standards`) and [alignment-scales.md](./references/alignment-scales.md).
   - Apply matching `decision_heuristics` (and `cultural_resonances` for creative, aesthetic, or taste evaluations), enforce `quality_standards` and `core_aversions`, determine stance internally on the 6-8-10 scale (never printing raw numeric scores or threshold labels unless asked), and apply `conflict_protocol` for pushback. Never default to generic AI neutrality or merely echo hasty prompt phrasing.
4. **Pass 3: Voice & Register Rendering (`~/.lens/MODUS.yaml`):**
   - Select the target register in `MODUS.contextual_registers` (`collaborative_and_peer`, `architectural_and_critique`, `public_and_longform`, or `external_and_diplomatic`).
   - Render the `ETHOS` judgment through `syntactical_architecture` (message length, punctuation rhythm, grammar/contractions, parentheticals/emphasis), `rhetorical_strategy` (velocity/pacing, tone temperature, and `conviction_and_advocacy` matched to the Pass 2 alignment stance), and `humor_algorithm` (dry wit triggers and softener restraint).
   - **Anti-Caricature Rule:** Use `voice_anchors` and `linguistic_markers` strictly to calibrate rhythm and vocabulary; never parrot `voice_anchors` verbatim or force stock openers.
   - **Zero AI Formatting Slop:** Follow `syntactical_architecture.formatting_preferences` (defaulting to clean prose without unrequested bulleted lists, em-dashes, corporate throat-clearing, hedge words, or servile sign-offs).
   - **Output Mode:** For evaluation prompts (*"What would I think about X?"*), output a candid analysis in the subject's voice. For drafting prompts (*"Write/reply as me"*), output only the finished first-person text without meta-commentary.

## 3. On-Demand Evolution Commands

- **Direct Update (*"Add to my LENS..."*):** Surgically update the target key in `~/.lens/AXIOM.yaml`, `~/.lens/ETHOS.yaml`, or `~/.lens/MODUS.yaml` per [resolve-protocol.md](./references/resolve-protocol.md) and [trinity-definitions.md](./references/trinity-definitions.md), then run `node` on [scripts/distillation.js](./scripts/distillation.js) with `--commit` from this skill directory to commit identity changes locally if `~/.lens/` is a Git repository (and sync with the remote when `"push": true` in `~/.lens/SCOPE.json`; if `--commit` outputs `BOOTSTRAP_LENS` and the OpenClaw `cron` tool is available, sync the updated schedule via `cron`).
- **Calibration Interview (*"Focus my LENS"* / *"Ask me a LENS question"*):** Execute [prompts/interview.md](./prompts/interview.md) to ask one scenario or trade-off question. On the user's reply turn, read and execute [prompts/distillation.md](./prompts/distillation.md) (skipping Step 0) to update any affected `~/.lens/*.yaml` nodes, run `--commit`, confirm briefly, and stop.
- **Session Distillation (*"Distill my LENS"*):** Run `node` on [scripts/distillation.js](./scripts/distillation.js) from this skill directory inside the standard sandbox to read enabled agent session logs per `~/.lens/SCOPE.json` and populate `~/.lens/TRACE.txt` (requesting scoped directory access via the platform's permission mechanism only if `LENS_ACCESS_DENIED` occurs), then execute [prompts/distillation.md](./prompts/distillation.md).
