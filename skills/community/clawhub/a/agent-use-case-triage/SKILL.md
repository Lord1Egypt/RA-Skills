---
name: agent-use-case-triage
description: >-
  Use when someone has a proposed or backlogged AI agent use case (or a list of
  them) and needs to decide whether it should be an agent at all and whether it
  is ready to build: "should this be an agent?", "which of these agent ideas do
  we build first?", triage or rank an agent backlog, is this workflow
  agent-shaped, go or no-go before scoping an enterprise agent, even if they
  never say "triage". Scores 15 questions (technical fit, commercial fit, build
  readiness) with a bundled script and returns a verdict per case: Build,
  Delay, Redirect or Backlog, with next steps and a ranked list. Not for
  designing or building the agent or its prompts, auditing an agent that
  exists (use agent-audit), a solo operator's first AI team (use
  ai-team-blueprint), evals for a live loop (use skill-eval-suite), or a
  business strategy decision (use strategy-memo). Judges and recommends only;
  never builds, deploys or contacts anyone.
version: 0.1.0
metadata:
  openclaw:
    requires:
      anyBins:
        - python3
    homepage: https://skillsmith.tech/
---

# agent-use-case-triage

Decide, before anyone builds, whether a candidate use case should be an AI
agent and whether it is ready to build. The two-checkpoint triage comes from
Anthropic's forward deployed engineering team, in the article
[How Anthropic's engineers turn ideas into AI agents](https://claude.com/resources/articles/how-anthropics-engineers-turn-ideas-into-ai-agents)
(Notes from the Field, written by Abby Sticha with the FDE team). This skill
restates that first step in its own words and adds the scoring script. It is an
unofficial reading, not affiliated with or endorsed by Anthropic.

Run the script from the skill folder: `python3 scripts/triage.py`. It needs
`python3` and nothing else. `references/checklist.md` has the full question
wording and how to answer each. `references/next-steps.md` covers what to do
after a Build verdict. Open `references/trigger-cases.md` only when tuning this
description.

## Ground rules

- **Rule out the simpler tool first.** Per step, ask whether an existing
  product, plain code, an ML model or one API call would do it better. Fully
  deterministic work becomes code, not an agent. Say so plainly.
- **Answers come from the user, not from you.** Never fill in a question to make
  a verdict come out. An unanswered question stays `unknown`, the script returns
  NEED_ANSWERS, and you ask.
- **Quote the evidence.** For each `yes`, note what the user said that supports
  it (a named SOP, a baseline number, a named owner). A `yes` with no evidence
  gets downgraded to `partly` and the user is told why.
- **The script decides the verdict.** Do not overrule it. If you think the rules
  are wrong for this case, say that and explain; leave the verdict as printed.
- **A verdict is advice, not approval.** The skill never starts a build, files
  an access request, books time or messages anyone.
- **Scores are this skill's own rule.** The article gives the questions and the
  four routes; the 0 to 2 scoring, the threshold of 7 out of 10 on each axis and
  the two hard stops are ours. Say that when someone asks where the numbers came
  from.

## Procedure

1. **Frame the case.** One sentence each for the trigger, the inputs and what
   done looks like. If the user cannot write them, that is a finding
   (`definability` is `no`), not a reason to guess.
2. **Check the simpler options.** Ask which steps are fixed rules and which need
   judgment. Set `simpler_option` to `existing_product`, `plain_code`,
   `ml_model` or `single_call` when one of them clearly covers the whole job,
   otherwise `none`.
3. **Ask the 15 questions** in three short batches (technical, commercial,
   readiness). `python3 scripts/triage.py --questions` prints them. Technical and
   commercial answers are `yes`, `partly`, `no` or `unknown`; readiness answers
   are `in_place`, `dated` (a firm date exists), `missing` or `unknown`.
4. **Write the case file.** `python3 scripts/triage.py --template` gives a blank
   case. Put several cases in a JSON list to triage a backlog.
5. **Run it.** `python3 scripts/triage.py cases.json` (add `--json` to
   post-process). Exit code 2 means bad input; fix the file, do not guess.
6. **Report per case:** the verdict, both scores, the grid label, each blocker
   and each `no` answer with the evidence behind it, and the next steps the
   script prints. For a backlog, give the ranked list first, then the detail.
7. **Stop at the verdict** unless asked to go further. If the user wants to
   continue on a Build case, use `references/next-steps.md`.

## The four verdicts

| Verdict | Means | Typical next move |
| --- | --- | --- |
| Build | Agent-shaped and ready | Start day-one access and security work; open the requirements doc |
| Delay | Agent-shaped, not ready | Close the missing items with owners and dates; keep on the roadmap |
| Redirect | Not agent-shaped, ready | Use the simpler tool; do not scope an agent |
| Backlog | Not agent-shaped, not ready | Park with a revisit trigger |

## Pre-send checklist

- [ ] All 15 answers came from the user; none were guessed.
- [ ] Each `yes` has evidence, or was downgraded and the user told.
- [ ] The verdict is exactly what the script printed.
- [ ] Blockers, `no` answers and next steps are listed.
- [ ] The source article is credited and the scoring is called our own rule.
- [ ] Nothing was built, requested, booked or sent.
