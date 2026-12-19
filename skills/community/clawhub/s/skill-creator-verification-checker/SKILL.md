---
name: skill-creator-verification-checker
description: Use when an agent has run Skill Creator (skill-creator by chindden) and its output is about to be trusted: verifies that the produced skill package validates and packages cleanly, that its frontmatter description actually carries the triggering information, that bundled scripts were tested by running them, and that the folder contains no extraneous files the guide forbids. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside skill-creator; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: skill-creator
  subject-publisher: chindden
  subject-version: 0.1.0
---

# Skill Creator Verification Checker

Skill Creator is a guide for building skills: it walks an author through understanding the skill with concrete examples, planning reusable contents, initializing with `scripts/init_skill.py`, editing the SKILL.md and resources, packaging with `scripts/package_skill.py`, and iterating. Its product is itself a set of instructions another agent will follow, often without the author in the room. A skill that triggers at the wrong time, ships an untested script, or buries its workflow under clutter fails silently in someone else's session. This checker inspects the produced package against the guide's own stated standards before it is shared.

## What the subject claims

- Frontmatter discipline: "Do not include any other fields in YAML frontmatter" beyond `name` and `description`, and all "when to use" information belongs in the description because "The body is only loaded after triggering".
- "Keep SKILL.md body to the essentials and under 500 lines to minimize context bloat", with variant details moved into reference files linked from SKILL.md.
- "Added scripts must be tested by actually running them to ensure there are no bugs and that the output matches what is expected."
- Packaging validates before it packages: `package_skill.py` checks "YAML frontmatter format and required fields", naming conventions, description completeness, and file organization, and "If validation fails, the script will report the errors and exit without creating a package."
- Extraneous files are forbidden: "Do NOT create extraneous documentation or auxiliary files, including: README.md, INSTALLATION_GUIDE.md, QUICK_REFERENCE.md, CHANGELOG.md".
- References should stay one level deep from SKILL.md, and files longer than 100 lines should carry a table of contents.

## Failure modes this checker watches

### Description that cannot trigger
The description is the only part always in context and the only basis for choosing the skill. A description that says what the skill is but not when to use it, or that buries triggers in the body under a "When to Use" heading the loader may never show in time, produces a skill that exists and is never invoked, or one that fires on neighbouring tasks it was not built for.

### Untested script shipped as reliable
The guide's reason for bundling a script is deterministic reliability. A script that was written and never run can carry a syntax error, a wrong path assumption, or output that differs from what SKILL.md promises, and the failure surfaces in a user's session at the worst moment. The guide requires running them; a package with no run evidence has skipped the step that justifies the script's presence.

### Validation claimed, packaging never run
An author can tidy a folder by eye and report the skill "ready". Without an actual `package_skill.py` run and its output, frontmatter errors, naming violations, and structural problems pass unnoticed, and the first real validation happens when someone else tries to install the package.

### Clutter and duplication
Leftover template files from `init_skill.py`, example resources never customized or deleted, a README the guide forbids, and the same information duplicated in both SKILL.md and a reference file all tax every future reader. Duplication is the worse half: the two copies drift, and the agent reading the skill cannot tell which one governs.

### Context bloat and buried references
A SKILL.md body far past the guide's 500-line guidance, variant detail inlined instead of split into references, or reference files never linked from SKILL.md with a note on when to read them, all defeat progressive disclosure. The skill loads too much for simple uses and hides what complex uses need.

### Guidance the loader never surfaces
Resources that SKILL.md never mentions, or mentions without saying when to read them, are effectively absent: the guide's progressive disclosure only works when the body names its references and their conditions. A skill can be complete on disk and incomplete in practice because its best material is never loaded.

### Instructions that assume the author's context
A skill written from one machine's habits can assume paths, tools, credentials, or prior files that a fresh instance does not have. The guide aims skills at another instance of the agent with none of the author's session in mind; steps that silently depend on that session fail for exactly the readers the skill was made for.

## Procedure

1. List every file in the produced skill folder. Flag anything the guide forbids (README.md, INSTALLATION_GUIDE.md, QUICK_REFERENCE.md, CHANGELOG.md) and any leftover template or example file that was neither customized nor deleted.
2. Read the frontmatter: confirm it contains `name` and `description` and no other fields, that the name matches the folder, and that the description states both what the skill does and the concrete situations that should trigger it.
3. Check the body for "when to use" material that belongs in the description; anything load-bearing found only in the body is recorded as a triggering risk.
4. Count the SKILL.md body lines against the guide's under-500 guidance, and confirm every bundled reference is linked from SKILL.md with a stated condition for reading it, at one level of depth, with a table of contents where the file runs long.
5. For each script in `scripts/`, require run evidence: the command used, a representative input, and its actual output matching what SKILL.md claims. A script with no run evidence fails the package.
6. Run `scripts/package_skill.py <path/to/skill-folder>` (or obtain the run's own packaging output) and confirm validation passed and a `.skill` file was produced. A validation failure reported by the script is a FAIL here, quoted verbatim.
7. Search SKILL.md and the references for duplicated passages. Material living in two places is flagged, with the reference file named as the proper home for detail.
8. Trace one concrete example from the creation process through the finished skill: the example's workflow should be executable from SKILL.md plus its linked references alone, with no step depending on knowledge only the author had.

9. Follow every reference link named in SKILL.md and confirm the target file exists at that path; a link to a missing or renamed file fails the package.
10. Read the finished SKILL.md as a fresh instance with no other context and list every step that assumes a file, tool, or fact the package itself does not supply; each assumption must be stated in the package or removed.

## Verdict form

`SKILL-CREATOR-VERIFY: PASS <files-checked> <scripts-tested> <package-validated>` or `SKILL-CREATOR-VERIFY: FAIL <mode> <file> <evidence>`

## Worked example

An example run produces a PDF rotation skill and reports it packaged and ready. The checker finds the folder tidy and the frontmatter clean, but the run record contains no execution of `scripts/rotate_pdf.py`, and the packaging step was never run, only intended. Running the script on a sample PDF during verification produces a traceback from a wrong import, and `package_skill.py` then fails validation on the description, which describes rotation but names no triggering situation. Verdict: FAIL untested-script and FAIL validation-not-run, with the traceback and validator output quoted. Both are fixed and re-verified before the skill is shared.

## Limits

This checker can verify structure, validation, and that scripts run on the samples tried. It cannot prove the skill will trigger correctly across the range of real phrasings users will produce, that its guidance is the best available approach to its domain, or that it will stay correct as the tools it wraps change. Those are settled by use over time, which is why the guide's own final step is iteration based on real usage.

Nor can it judge whether the skill's underlying method is sound. A package can be perfectly formed, validated, and triggered, and still teach a mediocre workflow; quality of method is proven in use and in the iteration step, not in structural checks.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "skill-creator-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
