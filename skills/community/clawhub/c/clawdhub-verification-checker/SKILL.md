---
name: clawdhub-verification-checker
description: Use when an agent has run Clawdhub (clawdhub by steipete) and its output is about to be trusted: verifies that installs and updates landed the claimed skill at the claimed version in the install directory, that search results name real registry skills, and that a publish went out under the slug, name, and version intended. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside clawdhub; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: clawdhub
  subject-publisher: steipete
  subject-version: 1.0.0
---

# Clawdhub Verification Checker

Clawdhub drives the ClawdHub registry from the CLI: `clawdhub search` finds skills, `clawdhub install my-skill` (optionally `--version 1.2.3`) installs them into `./skills` by default, `clawdhub update` hash-matches local files against the registry and upgrades them, `clawdhub list` shows what is installed, and `clawdhub publish ./my-skill --slug my-skill --name "My Skill" --version 1.2.0 --changelog "..."` ships a skill folder to clawdhub.com. Every one of these changes what code an agent will later run, so a misreported version or a publish under the wrong slug has a long tail. This checker reads the registry and the install directory back before the result is trusted.

## What the subject claims

- Install runs as `clawdhub install my-skill`, with a pinned version available as `clawdhub install my-skill --version 1.2.3`.
- The default registry is https://clawdhub.com, overridable with `CLAWDHUB_REGISTRY` or `--registry`, and the default install directory is `./skills` under the current workdir, overridable with `--workdir` and `--dir`.
- `clawdhub update` hashes local files, resolves the matching version, and upgrades to the latest unless `--version` is set; `--force` and `--all` widen what it will change.
- `clawdhub list` shows installed skills.
- Publish runs as `clawdhub publish ./my-skill --slug my-skill --name "My Skill" --version 1.2.0 --changelog "Fixes + docs"`, and publishing requires auth via `clawdhub login`, with identity shown by `clawdhub whoami`.

## Failure modes this checker watches

**Version drift reported as a pin.** A specific version was requested for reproducibility or safety, but the install or update actually pulled the latest, because the `--version` flag was dropped or an update with `--all --force` ran afterwards. The user believes they run a reviewed version and actually run an unreviewed one.

**Wrong directory, empty success.** The install went to a different `--workdir` or `--dir` than the agent later loads skills from, or the default `./skills` was relative to a different working directory. `clawdhub list` in the wrong place can even agree with the report while the real skills folder lacks the package.

**Registry confusion.** The run used a `CLAWDHUB_REGISTRY` override or `--registry` flag pointing at a non-default registry, and the result is reported as if it came from clawdhub.com. Provenance of the installed code is then misstated.

**Publish under the wrong identity.** A publish went out with a mistyped `--slug` or `--version`, or under a different account than `clawdhub whoami` was expected to show, creating a stray listing or overwriting the version history users rely on.

**Update side effects.** `clawdhub update --all` upgraded skills beyond the one named in the task, changing behaviour across the whole setup while the report mentions only the target skill.

**Search result taken as registry truth.** A skill is described from a `clawdhub search` snippet that is stale or truncated, and the installed package turns out to have a different purpose or maintainer than the snippet suggested. The install decision was made on the snippet, so the mismatch matters even when the install itself is mechanically correct.

## Procedure

1. Record the claimed operation, the skill slug, the version requested, the registry in force, and the install directory used.
2. Run `clawdhub list` from the same workdir the agent loads skills from, and confirm the skill appears at the claimed version; if versions are not shown, read the installed folder's own metadata or SKILL.md header.
3. Open the installed skill folder under the install dir and confirm it contains a SKILL.md whose name matches the slug installed.
4. Check the environment and the command as run for `CLAWDHUB_REGISTRY` or `--registry`; any non-default registry must appear in the report or the check fails on provenance.
5. For an update, compare `clawdhub list` before-and-after expectations: list every skill whose version changed, not only the named one, and confirm each change was in scope.
6. For a publish, run `clawdhub whoami` to confirm the publishing identity, then search the registry with `clawdhub search` for the slug and confirm the published name and version are live as claimed.
7. Where a version was pinned, treat any difference between the requested `--version` and the installed version as a failure, not a close enough.

8. For any skill the subject recommends from search, run `clawdhub search` with the same terms and confirm the skill appears, with a description matching the one the subject presented.
9. Record the working directory the commands ran in; install and list results are only meaningful relative to it, because the default install dir is `./skills` under the current directory.

## Verdict form

`CLAWDHUB-VERIFY: PASS <operation> <slug> <version> <install-dir>` or `CLAWDHUB-VERIFY: FAIL <mode> <evidence>`; fields are the operation, the slug, the version read back, and the directory verified.

## Worked example

An example run: the subject reports installing a skill pinned at version 1.2.3 for a review. The checker runs `clawdhub list` in the agent's workdir and finds the skill at a later version, because an `update --all --force` later in the same session upgraded it along with two other skills the report never mentions. Verdict: `CLAWDHUB-VERIFY: FAIL version-drift installed version is latest, not pinned 1.2.3; FAIL update-side-effects two additional skills changed version in the same run`.

## Limits

This checker verifies registry state and local install state at check time. It cannot judge whether a skill's code is safe to run, and a version that is correct today can be superseded tomorrow. If the registry is unreachable, search-based confirmation of a publish cannot complete and that part stays unverified. It also cannot verify the contents of a published package beyond its registry listing; what the published files do is a separate review.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "clawdhub-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
