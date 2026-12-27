# Working with Other Skills

LoopPilot carries checked work through execution, verification, adaptation, and
stopping. A domain Skill supplies the method for its part of that work. Use both
within the current Goal and Plan, with one accountable task owner. Loading several
Skills does not itself require delegation or Full Loop Mode.

## Select and Read

Use the smallest relevant set from the host's confirmed available Skills. Follow
an explicit user selection and read the actual entrypoint before applying it.
Read supporting references only for the current concern. A catalog entry proves
availability of a reference, not successful loading or compatible behavior.

For ongoing or resumed work, verify the current path and content. Record a version
or digest when reproducibility matters, especially across hosts or sessions. Do
not use an old Handoff as proof that a Skill is still installed. Select only
available capabilities; selection does not authorize installing a missing Skill.

## Use One Plan

Keep the existing host Goal, Plan, Todo, and task status authoritative. Map the
domain Skill's actions, prerequisites, and verification to the relevant Plan step.
Reuse completed evidence that still applies to the current deliverable and rerun
checks invalidated by a change. Create a Plan only when none exists and work needs
one, following [initialization](../SKILL.md#3-initialize-and-mode-selection).

The domain Skill determines its applicable method, format, and quality checks.
LoopPilot supplies the execution loop and evidence and stopping requirements.
Neither replaces the other's required checks. A Skill-specific work product or
checklist may support a step, but MUST NOT become a competing parent Plan or
lifecycle authority. Select Mode from actual risk and coordination evidence using
the [mode rules](mode-selection-and-escalation.md).

## Resolve Scope and Authority

Apply the instruction hierarchy established by the host and applicable repository
rules. A newer user instruction controls the task's scope; revise the same Plan
and stop cancelled work. Combining Skills grants no extra tool, filesystem,
credential, delegation, commit, publishing, or sending permission. Before an
external action, verify its specific current authorization.

Preserve all compatible requirements. When requirements genuinely conflict, first
apply their governing priority and scope. If that leaves an unresolved conflict
that blocks correct work, pause the affected action, name the competing
requirements, and request the smallest clarification. Continue independent
authorized work. Do not resolve a conflict by silently dropping a required check
or weakening an authority boundary.

If an unavailable Skill is required for the user's outcome, record the missing
prerequisite and block dependent work. If it is optional, use available host
capabilities and disclose the substitution and its limits. Follow the same bounded
failure and recovery rules as any other step; changing Skill names is not a
material change that justifies repeating a failed action.

## Verify and Report

Verify the deliverable against the user's criteria, the domain Skill's applicable
checks, and LoopPilot's evidence and stopping requirements. Preserve actual
outputs and failures. When terminal rendering garbles non-ASCII source text, read
exact UTF-8 bytes before drafting or checking; never guess, reconstruct, or
paraphrase unreadable numbers, terms, or qualifiers, and block affected work if
lossless reading is unavailable. Once final deliverable bytes pass all required
checks, stop promptly and report rather than re-running equivalent checks on
unchanged files. Report completed work, observed verification, remaining gaps, an
explicit Stop reason, and the next action.

A successful combined task supports only its observed host/model/loading and
Skill-content boundary. It does not certify all Skills, other hosts, independent
review, or a causal improvement over a control. Separate maintenance checks from
real task behavior and label planned runs as unverified. The
[host capability rules](host-capabilities.md) still apply.

## Example Requests

These requests illustrate composition; they are not recorded evaluations. Replace
the domain Skill with an actual available one.

```text
Use LoopPilot and the selected coding Skill to repair this failure.
Keep the current Plan, follow that Skill's implementation method, run the required
checks, and report the actual result and any unfinished criteria.
```

```text
Use LoopPilot and the selected writing Skill to finish this report.
Check the brief, facts, structure, and format. Prepare the final local document
within the current scope and report verification and the reason for stopping.
```
