# 🧐 `~/.lens`: Personal Identity

This directory holds your live identity for the [LENS](https://github.com/capachow/lens-skill) agent skill across **Google Antigravity**, **OpenClaw**, **Claude Code**, and **OpenAI Codex**. You can edit the YAML files by hand at any time, or update them in chat (*"Add to my LENS that..."*, *"Focus my LENS"*, *"Distill my LENS"*).

> **Keep `~/.lens/` Private:** If you back up or sync this directory with Git, always use a **private** repository.

## Identity & State Files

| File | Role | Description |
| :--- | :--- | :--- |
| **`~/.lens/AXIOM.yaml`** | **The Truth (What)** | Objective facts about your life and work: biography, inner circle, daily hardware and tools, infrastructure, active projects, and career history. |
| **`~/.lens/ETHOS.yaml`** | **The Nature (Who)** | How you think and weigh trade-offs: core doctrines, conditional `decision_heuristics` (*when X conflicts with Y, prioritize X*), risk boundaries, conflict style, taste, and quality standards. |
| **`~/.lens/MODUS.yaml`** | **The Voice (How)** | How you write and speak: verbatim `voice_anchors`, `contextual_registers` (peer, critique, long-form, diplomatic), sentence rhythm, punctuation habits, and humor. |
| **`~/.lens/SCOPE.json`** | **Local Settings** | Machine-local settings (ignored by Git alongside `TRACE.txt`): tracks your LENS version, PII anonymization toggle, remote Git sync toggle, interview phase, schedule runners, distillation hour offset, enabled sources, and model settings. |
| **`~/.lens/TRACE.txt`** | **Scrubbed Buffer** | Local rolling 24-hour buffer of your recent messages harvested across enabled AI tools by `scripts/distillation.js` and scrubbed of secrets and pasted noise (any message tagged with `#private` is skipped, and `TRACE.txt` is never tracked by Git). |

## Configuring `~/.lens/SCOPE.json`

Edit `~/.lens/SCOPE.json` to change how LENS harvests, schedules, and calibrates on this machine:

```json
{
  "meta": {
    "version": "2.3.1",
    "installed": "2026-02-07",
    "anonymize": false,
    "push": false
  },
  "interview": {
    "phase": "onboarding",
    "questions": 15,
    "runner": "openclaw",
    "model": "default"
  },
  "distillation": {
    "runner": "openclaw",
    "model": "default",
    "offset": 0,
    "sources": [
      "antigravity",
      "claude",
      "codex",
      "openclaw"
    ]
  }
}
```

* **`meta.version` & `meta.installed`**: Tracks your active LENS version and original `YYYY-MM-DD` install date (`SCOPE.json` updates automatically across upgrades while preserving your install date and settings).
* **`meta.anonymize`** (`false` by default): URLs, API keys, private keys, passwords, SSNs, card/bank numbers, and IPs are always scrubbed before saving `~/.lens/TRACE.txt`. Set `"anonymize": true` to also strip emails, phone numbers, street addresses, dates of birth, and social handles.
* **`meta.push`** (`false` by default): If `~/.lens/` is a Git repository, `--commit` always commits distilled identity changes locally. Set `"push": true` to automatically pull remote changes before reading and push updates to your private remote after each commit (if conflicting edits touch the same lines across machines, rebase aborts cleanly and reports the affected files rather than overwriting either change).
* **`interview.phase` & `interview.questions`**: `questions` counts down remaining calibration questions across `onboarding` (`15`, 2x daily) and `stabilizing` (`22`, 1x daily) before switching to `habitual` (`"questions": true`, 1x weekly).
* **`interview.runner` & `distillation.runner`**: Controls which platform runs the recurring background schedule on this machine (`"antigravity"`, `"claude"`, `"codex"`, `"openclaw"`, or `"none"` to disable that schedule). Auto-detected on initial bootstrap so multiple installed tools on the same machine never run duplicate jobs.
* **`interview.model` & `distillation.model`**: Set to `"default"` so each platform uses its active default model, or set a specific model identifier to override scheduled runs.
* **`distillation.offset`** (`0` by default): Hour offset after 3:00 AM (`0` = `0 3 * * *`, `1` = `0 4 * * *`). If multiple machines share a `~/.lens/` Git remote with `"push": true` and run distillation at the same hour, the trailing machine automatically shifts its local `offset` by `+1` hour so each machine gets its own time slot.
* **`distillation.sources`**: Controls which local AI platforms `scripts/distillation.js` harvests from (`"antigravity"`, `"claude"`, `"codex"`, `"openclaw"`). All four are enabled by default, and any platform not installed on this machine is skipped automatically.

## Syncing Across Machines

Because `~/.lens/` keeps `SCOPE.json` and `TRACE.txt` ignored by Git on each machine while tracking only your distilled identity files (`AXIOM.yaml`, `ETHOS.yaml`, `MODUS.yaml`, and `README.md`), you can sync one LENS across multiple machines (such as a Mac workstation and a Linux OpenClaw server) through a private Git repo without runner or schedule conflicts. On a new machine, clone `~/.lens/` first, run `scripts/bootstrap.js` (which detects your calibrated YAML nodes and creates a local `SCOPE.json`), and set `"push": true` in `~/.lens/SCOPE.json` (plus `"interview.runner": "none"` on secondary machines if you only want one device asking scheduled interview questions):

```bash
git clone <your-private-lens-repo-url> ~/.lens
node /path/to/lens-skill/lens/scripts/bootstrap.js
```
