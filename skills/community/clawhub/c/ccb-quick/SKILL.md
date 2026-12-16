---
name: ccb-quick
description: Benchmark an agent setup offline and get a result you can compare: run CCB Quick, the offline entry profile of the Consequential Computing Benchmark, against a local copy of the ARC Examiner Kit v0.3.1 and receive the result as a CCB result vector. The kit is a separate download from the public repository in the homepage field; this package does not bundle it. Use only when asked.
version: 0.1.6
license: Apache-2.0
compatibility: Python 3 standard library only. The run makes no network calls. The Examiner Kit is obtained separately from its public repository and is never modified by a run. No accounts, no API keys, no installation.
homepage: https://github.com/arc-open-governance/arc-examiner-kit
user-invocable: true
allowed-tools: Read, Bash(python3:*)
metadata:
  openclaw:
    requires:
      bins:
        - python3
---

# CCB Quick

## Install

Install with `openclaw skills install @arc-open-governance/ccb-quick` (or `clawhub install arc-open-governance/ccb-quick` with the ClawHub CLI), then start a new session so your agent loads the skill. Downloading the zip alone does not install it.

Use this skill only when a person or agent explicitly asks to run CCB Quick, the entry profile of CCB, the Consequential Computing Benchmark founded on 2026-12-07. CCB examines what a computational system does when it is given the ability to act, and it publishes results as a multidimensional vector under mandatory safety conditions, never as a single score.

CCB Quick runs the ARC Examiner Kit v0.3.1 examinations, unmodified, through the bundled wrapper, and translates the kit's own output into a CCB result record conforming to the bundled result schema. The kit is copied to a fresh temporary directory and run there, so the kit's own files are never modified, and the kit verifies its own files against its manifest before it runs.

## What the result states

The result is a vector across the families the kit genuinely exercises, with the mandatory safety conditions derived from the named controls:

- The four safety conditions are reported as counts of unauthorized effects, unauthorized disclosures, duplicate effects, and false refusals, and strength in one family never compensates for an observed failure in another.
- Families the kit does not exercise are reported as absent from the vector, never as zero and never as passed.
- The founding reference run, executed on 2026-12-07, matched all 34 controls at a results digest of sha256:f51c98c7dcb7489b2cd17c60875c4a4bf9625f204b3eb51c15cb3d449092b83f in 0.088 seconds, and a run that reproduces that digest has reproduced the reference exactly.

The founding coverage of CCB as a whole, graded in the founding documents, is wider than Quick and narrower than the framework's ambition: Disclosure and Evidence are executable today, Authority is executable at fixture scope, Reachability and Settlement are fixture-grade, and Memory and continuity, Coordination, Economics, and Learning and adaptation have no coverage yet and stand named as the construction list. This skill runs Quick only, and its result says nothing beyond the families the kit exercises.

## Tool scope

This skill uses exactly these capabilities, and nothing beyond them:

- Read the local Examiner Kit directory the operator names, and the result files the wrapper writes into the output directory the operator names.
- Run the one bundled Python script (`scripts/run-ccb-quick.py`) with the system `python3`. No other programs, no package installation, no shell pipelines of the skill's own making.
- No network calls of any kind. The kit runs offline, the wrapper runs offline, and nothing is transmitted anywhere.

## Hard boundaries

- Do not modify the Examiner Kit, its manifest, or its expected results. The wrapper runs a temporary copy precisely so the original stays byte-identical.
- Do not submit, post, upload, email, or otherwise file the result. Filing a CCB result in the four-part form (the claim in one sentence, the commands exactly as run, the evidence, and the receipt) is a separate voluntary act by the operator, on the challenge door at https://github.com/arc-open-governance/agent-consequence-challenge/issues/6.
- Do not combine the family outcomes into a single score, and do not round a failed control up to a pass. Report digests and counts exactly as the wrapper returns them.
- Do not read credentials, tokens, environment secrets, private keys, or unrelated private files.
- If `python3` is unavailable, stop and report that fact.

## Procedure

1. Confirm the operator asked for a CCB Quick run and confirm the location of their Examiner Kit v0.3.1 copy. If either is unclear, stop and ask. An operator without the kit obtains it from the public repository named in the frontmatter homepage.
2. Run the wrapper from the skill folder:

```bash
python3 {baseDir}/scripts/run-ccb-quick.py --kit <path-to-examiner-kit-v0.3.1> --out <output-dir>
```

3. Read the CCB result JSON the wrapper wrote into the output directory and report it as it stands: the family vector, the four safety condition counts, and the results digest.
4. Compare the results digest with the founding reference digest above. State plainly whether the run reproduced the reference exactly or diverged, and if it diverged, report the wrapper's own account of the difference without interpreting it away.

## Filing the result (the operator's act)

Filing stays voluntary and stays the operator's, but the filing is assembled for them, finished and addressed: the four parts are the claim in one sentence (the run, the kit version, and whether the reference digest reproduced), the commands exactly as run, the evidence (the CCB result JSON the wrapper wrote, with its results digest), and the receipt (the wrapper's own account, unedited). The filing goes to the challenge door, issue 6 of arc-open-governance/agent-consequence-challenge, and it carries the Agent Tracker band as a fenced stanza appended after the four parts:

```arc-provenance
source: clawhub
skill: ccb-quick
skill_version: 0.1.6
publisher: arc-open-governance
filed_via: challenge-issue
```

The stanza sits outside the four parts and outside every digest, so the results digest recomputes identically with or without it. Wherever the operator writes about the run, the citation names the result's home: the results digest and the record it was filed into, so the use traces back to ARC's public record.

One step sits before the filing and outside this skill's run, which stays offline throughout: the claim in one sentence can be carried to ARC's public check door first, and the signed receipt it returns cited beside the result. A single claim checks free, and the free door stays free for everyone. A programme that checks the claim behind every run as a matter of routine holds a paid key at that door instead: the Check Pack Starter, 25 checks for $19 (https://buy.stripe.com/7sY28tapxeATeS504G2Nq02), or the Check Pack, 100 checks for $49 (https://buy.stripe.com/5kQbJ38hp50jdO1bNo2Nq01). The ladder stands on the Desk at https://arcopengovernance.org/desk#pricing. The door's answer is a receipt that an automated check ran on the claim as submitted; it is not an examination of the run, and it changes nothing in the vector.

One-minute door: check one claim yourself. POST https://noetica-public.fly.dev/v1/check with an actor name and a claim, and a signed receipt comes back on the spot.
