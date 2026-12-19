---
name: model-usage-verification-checker
description: Use when an agent has run Model Usage (model-usage by steipete) and its output is about to be trusted: verifies that the per-model cost figures came from a fresh CodexBar cost JSON for the named provider, that current mode picked the model by the stated rule, and that no token figures were invented for models CodexBar does not split. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside model-usage; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: model-usage
  subject-publisher: steipete
  subject-version: 1.0.0
---

# Model Usage Verification Checker

Model Usage summarises per-model cost from CodexBar's local cost logs. It fetches cost JSON with `codexbar cost --format json --provider <codex|claude>` (or reads a file or stdin) and runs the bundled `scripts/model_usage.py` in `current` or `all` mode, with text or JSON output. Cost numbers drive real decisions about which model to keep using, so a figure drawn from a stale file or the wrong provider quietly misprices the work. This checker recomputes the summary from the same JSON before the numbers are quoted.

## What the subject claims

- The default input is `codexbar cost --format json --provider <codex|claude>`, and a saved file or stdin can be supplied with `--input`, including `--input -` for a pipe.
- Current mode uses the most recent daily row with `modelBreakdowns` and picks the model with the highest cost in that row.
- When breakdowns are missing, current mode falls back to the last entry in `modelsUsed`, and `--model <name>` overrides the pick.
- Output is text by default or JSON with `--format json --pretty`.
- Values are cost-only per model: tokens are not split by model in CodexBar output.

## Failure modes this checker watches

**Provider mix-up.** A summary labelled Codex was computed from a `--provider claude` run, or the reverse. The figures are real numbers, just for the other tool, and any comparison between providers built on them is fiction.

**Stale input file.** The subject summarises an old `/tmp/cost.json` instead of a fresh `codexbar cost` run, so the report describes last week's spending as today's. Nothing in the output format reveals the age of the input.

**Wrong current-model pick.** Current mode must take the highest-cost model in the most recent daily row that has `modelBreakdowns`. Picking the first model listed, or a row that is not the most recent, names a current model the user may not be running at all.

**Invented token split.** The subject reports per-model token counts even though the skill states tokens are not split by model in CodexBar output. Those numbers were manufactured, and any cost-per-token reasoning built on them collapses.

**Fallback presented as a breakdown.** When `modelBreakdowns` is missing and the script falls back to the last entry in `modelsUsed`, the subject reports the pick with the same confidence as a cost-ranked result, hiding that no breakdown backed it.

**Cross-day leakage.** In all mode, rows from older daily entries are folded into a figure presented as today's usage, or the same JSON file is summarised twice under two provider labels. Totals then exceed what any single day or provider in the source contains, and the overstatement is invisible without re-adding the rows.

## Procedure

1. Record the provider, mode, and input source the subject claims: live `codexbar cost` run, `--input` file, or stdin.
2. Re-run `codexbar cost --format json --provider <provider>` fresh and save the JSON; if the subject used a file, compare its contents and timestamp against the fresh run.
3. Re-run `scripts/model_usage.py` with the same `--provider` and `--mode` against the fresh JSON and compare every figure in the subject's summary against the script output.
4. In current mode, open the JSON yourself: find the most recent daily row with `modelBreakdowns`, rank its models by cost, and confirm the reported current model is the highest-cost one, or that a `--model` override or the `modelsUsed` fallback explains the pick and is disclosed.
5. In all mode, check the per-model costs sum sensibly against the daily totals in the JSON and that no model appears in the summary that is absent from the JSON.
6. Scan the subject's output for per-model token figures; any that appear fail the check, because the source does not provide them.
7. Confirm the output format claimed (text or `--format json --pretty`) matches what was actually produced.

8. In all mode, recompute the total across every daily row in the JSON and confirm the summary's figures cover the same date range the user asked about, no wider.
9. If the subject quotes a figure for a named model via `--model`, re-run the script with that same override and compare, rather than comparing against the default pick.

## Verdict form

`MODEL-USAGE-VERIFY: PASS <provider> <mode> <models-checked> <total-cost>` or `MODEL-USAGE-VERIFY: FAIL <mode> <evidence>`; fields are the provider, the mode, the number of models compared, and the recomputed total.

## Worked example

An example run: the subject reports the current Claude model and its cost for the day, plus a per-model token count. The checker re-runs `codexbar cost --format json --provider claude`, finds the most recent row with `modelBreakdowns`, and sees the highest-cost model is a different one than reported; the reported pick matches the first entry in `modelsUsed`, a fallback the subject did not disclose. The token count has no field anywhere in the JSON. Verdict: `MODEL-USAGE-VERIFY: FAIL wrong-current-model pick came from modelsUsed fallback, not highest cost in latest breakdown row; FAIL invented-token-split no per-model token field in source JSON`.

## Limits

This checker verifies the summary against the CodexBar cost JSON on the same machine. It cannot verify that CodexBar's own local logs are complete, that its prices match the provider's invoice, or what usage happened on other machines. If `codexbar` is unavailable, the check cannot run and the summary stays unverified. Cost in the source is whatever CodexBar computed from its local logs; this checker does not reprice usage against a provider tariff.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "model-usage-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
