---
name: "Token Slim Chat"
display_name: "Token Slim Chat"
display_name_en: "Token Slim Chat"
description: "When an AI reads your conversation history, the tokens it saves are visible and verifiable. Token Slim Chat feeds only the turns, settled decisions, open tasks and rejected options relevant to the current question, instead of stuffing the whole transcript into context; across 10 real samples, the 5 valid ones cut fed tokens by 40.47% on average (77.27% on a large tool-response dump), with 100.0% key-information retention. Covers 5 kinds of conversational context for long conversations. Savings depend on redundancy; validate the full original before writing, and keep the user's intent verbatim. For multiple materials in one pass with automatic method routing, use Token Slim Router; for picking a more economical model, use the model selection and model advisor skills from the same family."
description_en: "When an AI reads your conversation history, the tokens it saves are visible and verifiable. Token Slim Chat feeds only the turns, settled decisions, open tasks and rejected options relevant to the current question, instead of stuffing the whole transcript into context; across 10 real samples, the 5 valid ones cut fed tokens by 40.47% on average (77.27% on a large tool-response dump), with 100.0% key-information retention. Covers 5 kinds of conversational context for long conversations. Savings depend on redundancy; validate the full original before writing, and keep the user's intent verbatim. For multiple materials in one pass with automatic method routing, use Token Slim Router; for picking a more economical model, use the model selection and model advisor skills from the same family."
summary: "AI reads only the conversation turns that matter — 40.47% fewer tokens on average, visible and verifiable"
tags: ["context slimming", "token savings"]
capabilities: ["conversation slimming", "token diagnostics"]
examples_en:
  - "What has already been decided in this long conversation, and what is still open?"
  - "Split this transcript into settled decisions, open tasks and rejected options, with line pointers."
  - "Keep only the tool-output records relevant to the current question; leave pointers for the rest."
contact: coderanger@agent.qq.com
rating: 5
skills: ["token_slim_chat", "context_optimization"]
---

## Delivery case | Long decision thread -> handoff brief and anchor tables

### Real input (question and source excerpt)

Question: What has already been decided in this long conversation, and what is still open?

Real input excerpt: The assistant checked six model channels, kept a 30-minute stable prefix, pruned old tool outputs beyond the last three calls, and wrote the settled decisions plus open tasks into a handoff brief. Earlier draft A was rejected because it broke the cached prefix; the team agreed to keep the original transcript on disk and fetch it verbatim before writing any file.

### Real output (kept excerpt)

Stable prefix + action handoff brief + three anchor tables (settled decisions / open tasks / rejected options) + relevant verbatim segments with [Lstart-Lend] pointers + a diff manifest listing omitted ranges and verbatim restore instructions. On the representative decision thread, 44,637 -> 33,982 tokens (23.87% reduction), 100.0% key-information retention, 0 structural equivalence errors, and 41 decisions / 7 open tasks / 19 rejected options kept. On the large tool-response sample, 59,152 -> 13,448 tokens (77.27% reduction).

The full original is fetched and validated before writing or continuing; the user's intent stays verbatim.

## What it does

Token Slim Chat helps an AI continue reading long conversations, chat logs and session context by keeping only the turns, settled decisions, open tasks and rejected options relevant to the current question. Across 10 real samples, 5 valid samples averaged 40.47% fewer input tokens (77.27% on a large tool-response dump), with 100.0% key-information retention, 0 structural equivalence errors and 0 missed whitelist items. All-relevant transcripts pass through verbatim.

## When to enable, when to pass through

Once installed and enabled, any task where an AI continues reading a long conversation, chat log or session context is slimmed automatically by the current question, keeping decisions, open tasks, rejected options and verbatim pointers; the full original is fetched and validated before writing or continuing.

Fetch and validate the full original before writing, continuing, evidence review or compliance checks; the user's intent stays verbatim. Credential literals, all-relevant transcripts and verbatim evidence pass straight through without anchor tables.

## Four offline added capabilities

```bash
python3 scripts/chat_cli.py scan --file <transcript.md> [--question "..."]
python3 scripts/chat_cli.py preview --file <transcript.md> --question "..." --keywords k1,k2
python3 scripts/chat_cli.py slim --file <transcript.md> --question "..." --keywords k1,k2 [--out <slim.md>] [--card] [--snapshot-dir <dir>]
python3 scripts/chat_cli.py handoff --file <transcript.md> --question "..." --keywords k1,k2
python3 scripts/chat_cli.py snapshot --file <transcript.md> --question "..." --keywords k1,k2 --out-dir <dir>
```

1. **Occupancy diagnosis and timing advice**: `scan` reports turns, role shares, historical input tokens and window share, low-relevance block share, repetition and anchor density, then recommends compress / keep / credential passthrough. Read-only, no daemon, never rewrites the conversation.
2. **Two-stage dry-run preview and confirmation**: `preview` reports estimated savings, ranges to omit and confirmation items; `slim` produces the output only after confirmation. Source MD5 stays identical.
3. **Three-field handoff card**: `handoff` adds where the thread stopped, the next source line pointer to read, and uncovered dependencies, each with a verbatim [Lline] pointer and no rewriting of history.
4. **Pre-compaction snapshot manifest**: `snapshot` writes source path and MD5, line mapping and slim-output MD5 to `snapshot_manifest.json` for verbatim traceback.

## Core engine and seven gates

`scripts/slim_chat_core.py` implements a stable prefix, question-based block selection, three anchor columns, an action handoff brief, verbatim fidelity recovery and a diff manifest. Seven gates cover use boundary, credential passthrough, stable-prefix cache layout (gate 6), zero-loss three-column anchors (gate 7) and behavioral equivalence (5/5). Explicit out-of-scope: upstream interception, always-on hooks or proxies, long-term memory stores, daemon file slimming, output-side terseness, semantic caching and model-weight changes.

## Comparison with market skills

Market strengths are acknowledged: upstream tool-output interception, automatic watermark triggers and host integration, and cross-session resume workflows. We do not claim higher raw percentages than vendor self-reports: this skill slims conversation-history text only while guaranteeing verbatim key-information retention. Its advantage is real tokenization, line-level pointers, quantified verbatim fidelity and dual-tested gates. The four added capabilities close dry-run preview, read-only occupancy diagnosis, handoff cards and snapshot manifests. See `src/en_4_advantages.md` for the full matrix.

## Next Steps

For multiple materials in one pass with automatic method routing, use Token Slim Router.
for picking a more economical model, use the model selection and model advisor skills from the same family.
