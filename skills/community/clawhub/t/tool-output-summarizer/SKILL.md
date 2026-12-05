---
name: tool-output-summarizer
version: 1.0.1
description: "Summarize long tool outputs, logs, and API responses into the facts a decision needs, without dropping the one number that matters. Use when outputs exceed what a human or context window can hold."
---

# Tool Output Summarizer

## Overview

Summarization is lossy by design — the skill is choosing what to lose. This workflow extracts structure first (counts, errors, extremes, changes) and only then prose, so the summary stays faithful.

## When to use

When a log, search result, API response, or file dump is too long to read raw.

## Workflow

1. **Identify the decision** — what will be done differently based on this output?
2. **Extract the skeleton** — total counts, error/warning counts, first and last entries, min/max of key numbers
3. **Pull the anomalies** — failures, outliers, and anything that appears exactly once in a sea of repetition
4. **Compress the repetitive middle** — group identical or near-identical entries with counts
5. **Write the summary** — skeleton first, anomalies second, detail last; every figure traceable to the raw output
6. **Keep the raw output attached or linked** — a summary without its source is a claim

## Guardrails

- Never round a figure in a summary without marking it as approximate
- Never drop errors because the overall result was success
- If the output contradicts itself, report the contradiction instead of picking a side

## Output format

A summary: decision context, skeleton stats, anomalies, grouped detail, and a pointer to the raw output.

---

Part of the Manteclaw free skill series. These workflow skills are free forever; Manteclaw's paid automation tools (runnable code, not just prompts) live at payhip.com/Manteclaw.
