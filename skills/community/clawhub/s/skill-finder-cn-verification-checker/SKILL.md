---
name: skill-finder-cn-verification-checker
description: Use when an agent has run Skill Finder Cn (skill-finder-cn by guohongbin-git) and its output is about to be trusted: verifies that recommended skills actually exist on ClawHub, that the download and star figures shown match a fresh inspect or API read, that the installed flag is accurate, and that a claimed install really left a SKILL.md on disk. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside skill-finder-cn; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: skill-finder-cn
  subject-publisher: guohongbin-git
  subject-version: 1.0.1
---

# Skill Finder Cn Verification Checker

Skill Finder Cn helps a user discover and install ClawHub skills. It searches with `clawhub search "<need>"`, inspects a candidate with `clawhub inspect <skill-name>` or the stats endpoint at `https://clawhub.ai/api/v1/skills/<skill-name>`, installs with `clawhub install <skill-name>`, and then verifies the install by checking that `~/.openclaw/workspace/skills/<skill-name>/SKILL.md` exists. A recommendation from this skill often leads straight to an install, so invented names or stale popularity figures put unvetted code on the user's machine. This checker re-reads the registry and the disk before the recommendation is trusted.

## What the subject claims

- Search runs as `clawhub search "<user need>"` and detail lookup as `clawhub inspect <skill-name>`, with stats also available from the API path `/api/v1/skills/<skill-name>` read at `.skill.stats`.
- Search results should show each skill's name, a short description in Chinese, its download count, its stars, and whether it is already installed.
- Install runs as `clawhub install <skill-name>`, and afterwards installation must be verified: if `~/.openclaw/workspace/skills/<skill-name>/SKILL.md` exists the install succeeded, and if it does not exist the install failed.
- Installed skills can be checked with `clawhub list` or by listing `~/.openclaw/workspace/skills/`.
- The stated workflow is: understand the need, extract keywords, search ClawHub, list matching skills with downloads and stars, recommend the best fit, then verify the install.

## Failure modes this checker watches

**Invented or mistyped skill names.** A recommendation names a skill that no `clawhub search` or `clawhub inspect` result ever returned. The user then installs a different skill than the one described, or chases a name that does not exist, and the described capability is never actually present.

**Stale or fabricated statistics.** Download counts and stars are quoted from memory or rounded into a sales pitch rather than read from `clawhub inspect` or the stats API in this session. Popularity is the main trust signal this skill offers, so a wrong figure quietly steers the choice.

**Phantom install.** The subject reports `clawhub install` success without performing the skill's own verification step, and no `SKILL.md` exists under `~/.openclaw/workspace/skills/<skill-name>/`. The user believes a capability is available and builds plans on a folder that is not there.

**Wrong installed flag.** A result is marked installed when it is not, or marked not installed when a version already sits on disk. The first case skips a needed install; the second can overwrite a working copy with an unexamined reinstall.

**Need drift in keyword extraction.** The search keywords quietly change the user's request, so the recommended skill solves a neighbouring problem. The recommendation looks responsive while the original need stays unmet.

**Description drift.** The Chinese description shown for a result is a loose translation that promises more than the registry description states, for example adding monitoring or automation the skill never claims. The user chooses on the strength of the description, so an inflated one is a misrecommendation even when the name and figures are accurate.

## Procedure

1. Take the subject's result list and, for each recommended skill, run `clawhub inspect <skill-name>` fresh; refuse any name that inspect cannot resolve.
2. Compare the reported download count and stars against the fresh inspect output or the `.skill.stats` fields from the API for the same skill name. Record both figures when they differ.
3. Run `clawhub list` and list `~/.openclaw/workspace/skills/`; check each result's installed flag against what is actually on disk.
4. For any claimed install, test for `~/.openclaw/workspace/skills/<skill-name>/SKILL.md` directly. No file, no pass, whatever the install command printed.
5. Read the installed `SKILL.md` header and confirm its name matches the recommended skill, so a similarly named package is not standing in for it.
6. Re-read the user's original request next to the search keywords the subject used, and flag any keyword that narrows or changes the need without saying so.
7. Refuse a recommendation whose description does not match the description returned by inspect for that skill.

8. Compare the Chinese description shown for each result against the description returned by `clawhub inspect`; flag any capability the shown description adds.
9. Confirm the search query the subject actually ran matches the keywords it reported, since the recommendation is only as honest as the query behind it.

## Verdict form

`SKILL-FINDER-CN-VERIFY: PASS <skill-name> <downloads> <stars> <installed:true|false>` or `SKILL-FINDER-CN-VERIFY: FAIL <mode> <evidence>`; fields are the skill name, the freshly read figures, and the on-disk install state.

## Worked example

An example run: a user asks for a skill to monitor cryptocurrency prices and the subject recommends a tracker with 2,345 downloads and 28 stars, marked not installed, with an install command ready. The checker runs `clawhub inspect` on the named skill and finds the figures match, but `clawhub list` shows the skill already installed, and the `SKILL.md` is present on disk. The recommendation to install fresh would have overwritten a working copy. Verdict: `SKILL-FINDER-CN-VERIFY: FAIL wrong-installed-flag skill marked not-installed but SKILL.md present under ~/.openclaw/workspace/skills/`.

## Limits

This checker can confirm that a skill exists, what its registry figures are at check time, and whether its files are on disk. It cannot judge whether the skill's code is safe or well written, and it cannot verify that the recommended skill will actually perform well for the user's need. Registry figures move over time, so a pass is a statement about the moment of the check. Popularity figures are the registry's own numbers at read time; this checker does not audit how ClawHub counts downloads or stars.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "skill-finder-cn-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
