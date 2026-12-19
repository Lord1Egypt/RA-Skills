---
name: find-skills-skill-verification-checker
description: Use when an agent has run Find Skills Skill (find-skills-skill by fangkelvin) and its output is about to be trusted: verifies that recommended skills actually appear in the named source (ClawHub, the OpenClaw Directory, LobeHub, or GitHub), that popularity claims match the sort used, and that a recommendation was not invented or confused with installing or managing skills. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside find-skills-skill; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: find-skills-skill
  subject-publisher: fangkelvin
  subject-version: 1.0.0
---

# Find Skills Skill Verification Checker

Find Skills Skill is a discovery guide. It searches for OpenClaw skills across named sources: ClawHub through `npx clawhub search "keyword"` and `npx clawhub browse`, the OpenClaw Directory at openclawdirectory.dev, the LobeHub Skills Marketplace, GitHub repositories carrying `SKILL.md` files, and community forums. It searches by functionality, by provider, or by popularity using `--sort installs` or `--sort stars`, and it is explicit about its boundary: finding is its job, while installing belongs to `clawhub install` and managing installed skills belongs to `openclaw skills list`. Its output is a recommendation list a user may install from. A recommendation that names a skill no source lists, or inflates a skill's standing, sends the user to install something unverified under false pretenses. This checker verifies each recommendation against the source it claims.

Discovery output is a promise about the world outside the agent: that these skills exist, at these sources, with these standings. Promises of that kind are cheap to make and easy to check, and this checker does the checking while the list is still a list, before it becomes an install.

## What the subject claims

- The primary source is ClawHub, searched with `npx clawhub search "keyword"` and browsed with `npx clawhub browse`.
- Popularity orderings are explicit commands: `npx clawhub search --sort installs` for most installed and `npx clawhub search --sort stars` for most starred.
- The named secondary sources are specific: the OpenClaw Directory at `https://www.openclawdirectory.dev/skills`, LobeHub at `https://lobehub.com/skills`, and GitHub searched for `openclaw skill` or `agent-skill` repositories with `SKILL.md` files.
- Scope is bounded in the document: "Installing skills" goes to `clawhub install`, "Managing installed skills" goes to `openclaw skills list`, and creating skills goes to the skill-creator skill.
- Its installation tips require checking requirements and reading the skill's SKILL.md before installing, and testing in isolation before production use.

- The document gives worked search patterns by provider as well as by function, such as `npx clawhub search "tavily"` and `npx clawhub search "calendar"`, and names example categories with concrete members like `weather`, `github`, `notion`, and `proactive-agent`.

- Browsing is a separate mode from searching: `npx clawhub browse` explores categories when the user does not yet have keywords.
- The troubleshooting section gives the rate limit remedy a number: "Wait 1 hour before retrying", then use alternative sources or search GitHub manually.
- The best practices are ordered: "Search before creating", read documentation, start simple with one skill at a time, test thoroughly, and provide feedback.

## Failure modes this checker watches

**Recommended skill that no source lists.** A discovery answer assembled from memory can name plausible sounding skills that do not exist on ClawHub or anywhere else. The user then hunts for a phantom, or worse, finds a similarly named skill from an unrelated publisher and installs that instead.

**Popularity claim without the sort.** Calling a skill "the most installed" or "top rated" without having run the matching `--sort installs` or `--sort stars` search borrows authority the data never gave. Rankings also move, so a ranking from an old session presented as current misleads in the same way.

**Source confusion.** A skill found on GitHub presented as a ClawHub listing, or a LobeHub entry presented as vetted by the OpenClaw Directory, changes the trust the user places in it. Each source has its own review posture, and the recommendation must keep them straight.

**Rate limit gap filled by invention.** The subject names ClawHub rate limits and prescribes waiting an hour or using alternative sources. The failure it guards against is the agent, blocked by a rate limit, completing the list from imagination rather than switching sources or saying the search is incomplete.

**Discovery blurred into installation.** An agent that moves from finding to installing inside the same step skips the subject's own safeguards: read the SKILL.md, check requirements, test in isolation. The user ends up running a skill nobody actually reviewed.

**Stale category examples treated as current listings.** The document's category examples are illustrations written when the skill was authored. An answer that repeats those examples as today's available skills, without a fresh search, can recommend skills that have been renamed, removed, or superseded since.

## Procedure

1. For each recommended skill, identify the source the recommendation attributes it to and the exact search that supposedly found it (query terms, source, sort if any).
2. Re-run the ClawHub searches with `npx clawhub search` using the same terms, or open the named directory or marketplace page, and confirm each recommended skill appears with the name and publisher stated.
3. For any ranking or popularity language, re-run with the matching sort flag and compare positions. Ranking claims without a sort run behind them fail.
4. Open the recommended skill's own SKILL.md or listing and confirm the described capability matches what the skill actually claims to do, and note its stated requirements.
5. If the original run hit a rate limit, confirm the output disclosed it and either waited, switched to a named alternative source, or labeled the list partial. An undisclosed gap is a fail.
6. Confirm the handoff stayed in scope: discovery output ends at a recommendation, and any installation was a separate, explicit step using `clawhub install` after the SKILL.md was read.
7. Refuse to pass a list containing any skill you cannot locate in a named source.

8. Date every recommendation: record when the search was run, and treat any listing not re-confirmed in this session's search as unverified.

9. Check that each recommendation answers the user's actual functionality need, not merely a keyword overlap, by comparing the listing description with the need as stated.
10. Where a recommendation comes from GitHub, confirm the repository actually contains a `SKILL.md`, since that is the subject's own test for the source.
11. If the user asked by category, confirm the search used category browsing or a category term rather than an unrelated popularity list.

## Verdict form

`FIND-SKILLS-SKILL-VERIFY: PASS` or `FIND-SKILLS-SKILL-VERIFY: FAIL <mode> <evidence>` with fields: skills recommended (count), skills located in named source (count), popularity claims backed by sort (yes/no), rate limit disclosed if hit (yes/no or n/a), install kept separate (yes/no).

## Worked example

An example run: an agent recommends five document skills and calls one "the most installed option on ClawHub". The checker re-runs `npx clawhub search "document" --sort installs` and finds the named skill fourth, with a different skill first, and a second recommended name that appears in no source at all. The checker issues FAIL popularity-claim-without-sort, evidence: sorted search contradicts the top billing and one recommendation is unlocatable. The list is corrected to what the sources actually show before the user installs anything. The corrected answer names the actual top installed document skill from the sorted run and drops the phantom entry entirely.

The agent notes the time the sorted search ran beside the corrected ranking, so a reader tomorrow knows the standing is a dated observation rather than a permanent fact.

## Limits

This checker verifies that recommendations exist in the named sources and that ranking language matches a sort run at check time. It cannot vouch for the quality or safety of a listed skill, cannot freeze a ranking that will move after the check, and cannot search a source that is down or rate limiting the checker as well; in that case it reports the list as unverified rather than passed. It also cannot evaluate a skill beyond its listing and SKILL.md; a skill that exists and matches its description can still be a poor fit, which is a judgment for the user with the document in hand.

Listings change without notice: a skill verified at check time can be updated, renamed, or removed afterward. The verdict covers the moment of the check, and a later install deserves a fresh read of the listing it actually installs.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "find-skills-skill-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
