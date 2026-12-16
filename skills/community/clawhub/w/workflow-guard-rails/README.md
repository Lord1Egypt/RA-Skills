# Workflow Guard Rails

Review multi-step agent workflows for false success, duplicate effects, unsafe recovery, and drift. The skill gives a decision with evidence and a list of unresolved checks. It does not run the workflow or perform the actions being reviewed.

## Provide the review inputs

Include the intended outcome and success criteria, the last verified checkpoint, proposed side effects and their approval status, any retry limits, and available independent validation results. Include a previous successful baseline for drift checks. Provide only the evidence needed for the review, with sensitive details removed.

No companion setup is required. The skill uses the evidence supplied in the current task. It does not acquire external material, start a process, access local files, or persist audit records and rules.

## Seven checks

1. **Pre-execution:** Is the intended action in scope, authorized, and measurable?
2. **Checkpoint:** Which state is safe to resume from, and what remains unknown?
3. **Side effects:** Which actions must stay on hold pending validation or approval?
4. **Retry:** Is retry allowed, and could it repeat an effect?
5. **Validation:** Is there independent evidence that the output meets the criteria?
6. **Audit:** What happened, and how does it compare with the last successful run?
7. **Failure rules:** What draft guard would prevent this confirmed failure next time?

## Example

A scheduled report had 12 expected sections. The supplied independent check found 11, and distribution is still pending. The review returns **hold**, identifies the failed count check, and reports distribution as pending. A confirmed failure can produce a draft guard in the report, but it does not update standing policies.

## Limitations

A favorable verdict is not authorization. The workflow owner controls action execution, persistence, and policy changes. If a prior outcome is unknown, provide authoritative evidence before evaluating a replay.
