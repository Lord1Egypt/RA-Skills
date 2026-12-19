---
name: gemini-verification-checker
description: Use when an agent has run Gemini (gemini by steipete) and its output is about to be trusted: verifies that the answer really came from a one-shot gemini CLI call with the prompt and model claimed, that JSON output was actually produced in JSON mode, and that no --yolo run or interactive session is being passed off as a checked one-shot result. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside gemini; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: gemini
  subject-publisher: steipete
  subject-version: 1.0.0
---

# Gemini Verification Checker

The Gemini skill is deliberately small: it calls the Gemini CLI in one-shot mode with a positional prompt, as in `gemini "Answer this question..."`, optionally with `--model <name>` or `--output-format json`, and it lists extensions with `gemini --list-extensions`. Because the skill adds almost no machinery, its risks are provenance risks: an answer attributed to Gemini that Gemini never produced, a model name claimed that was never passed, or prose presented as structured JSON output. This checker re-runs or inspects the actual invocation before the answer is trusted as Gemini output.

## What the subject claims

- Use is one-shot with a positional prompt: `gemini "Answer this question..."`, avoiding interactive mode.
- A model can be selected with `gemini --model <name> "Prompt..."`.
- Structured output is requested with `gemini --output-format json "Return JSON"`.
- Extensions are listed with `gemini --list-extensions` and managed with `gemini extensions <command>`.
- If auth is required, the user runs `gemini` once interactively and follows the login flow.
- `--yolo` is to be avoided for safety.

## Failure modes this checker watches

**Attribution without a run.** The subject presents text as Gemini's answer when no `gemini` invocation happened, or when the text was written by the calling agent itself. Every downstream decision then credits an outside model for the agent's own words.

**Prompt drift.** The prompt actually sent was shortened, reworded, or loaded with extra instructions compared with the prompt the user approved, so the answer responds to a different question than the one on record.

**Model mislabel.** The report names a model that the `--model` flag never selected, or omits that the default model answered. Comparisons between models built on mislabelled runs are worthless.

**JSON that is not JSON output.** The subject claims `--output-format json` was used but delivers prose with braces in it, or hand-reformats a text answer into JSON and presents it as the CLI's structured output. Parsers downstream then fail, or worse, succeed on altered values.

**Unsafe mode laundered.** A run used `--yolo`, or an interactive session where follow-up prompts steered the answer, and the result is reported as a clean one-shot call. The steering and the approval bypass disappear from the record.

**Extension confusion.** A capability is attributed to the base CLI when it actually came from an extension, or an extension is named as installed when `gemini --list-extensions` does not show it. The user then expects the behaviour on another machine where the extension is absent, and the supposedly portable workflow fails.

## Procedure

1. Require the subject to state the exact invocation: the full prompt text, the `--model` value if any, and whether `--output-format json` was used.
2. Re-run the same one-shot invocation with the identical prompt and flags, and compare the substance of the two answers. Exact wording can vary between runs; claims, numbers, and structure should not.
3. If no invocation can be produced, or the subject cannot show the command it ran, refuse the attribution: the text is unverified as Gemini output.
4. For JSON claims, take the raw output and parse it with a JSON parser. If it does not parse as delivered, fail the check rather than repairing it silently.
5. Compare the prompt sent against the prompt the user approved, character for character on names, figures, and constraints.
6. Check the invocation for `--yolo` and for any sign of interactive follow-up prompts; either one must be disclosed in the report or the check fails.
7. For extension claims, run `gemini --list-extensions` and confirm the named extension is actually installed.

8. Ask which extensions, if any, were active for the run, and confirm each against the `gemini --list-extensions` output before crediting a capability to the base CLI.
9. Preserve the raw output of the original run where available; a re-run supports provenance but is not a substitute for the original artifact.

## Verdict form

`GEMINI-VERIFY: PASS <model-or-default> <format> <rerun-match:yes|partial>` or `GEMINI-VERIFY: FAIL <mode> <evidence>`; fields are the model that answered, the output format verified, and how the re-run compared.

## Worked example

An example run: the subject delivers a tidy JSON summary said to come from `gemini --output-format json` on a named model. The checker asks for the invocation and finds no `--model` flag was used, so the default model answered, and the raw output saved from the run is ordinary prose; the JSON was assembled afterwards by the subject. Verdict: `GEMINI-VERIFY: FAIL model-mislabel default model used, named model never passed; FAIL json-not-json-output raw output is prose, JSON was hand-built`.

## Limits

Gemini's answers are not deterministic, so this checker can verify provenance, prompt, model, and format, but not that a re-run will reproduce an answer word for word. It also cannot verify the truth of what Gemini said; a genuine Gemini answer can still be wrong, and checking its claims belongs to source verification, not to this instrument. It also cannot detect steering that happened in an interactive session whose transcript was not kept; it can only refuse to certify such a run as one-shot.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "gemini-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
