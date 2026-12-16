# Pass/Fail Evals

Use these written review criteria on the exact changed output. Correct supported defects in meaning and evidence; optional style concerns must not create an endless revision loop. These criteria are not evidence of model behavior or delivery enforcement.

## Meaning and evidence

- PASS if the writer's point, intended reader action, and level of certainty are preserved.
- FAIL if the edit invents or silently strengthens claims, examples, numbers, quotations, sources, opinions, or emotion.
- FAIL if unsupported attribution remains polished into false authority.

## Voice

- PASS if the writer would recognize the vocabulary, cadence, bluntness, humor, uncertainty, edge, and level of polish.
- PASS if strong human sentences and useful roughness remain.
- FAIL if the edit flattens the voice into generic professional prose.
- FAIL if every paragraph becomes equally tidy, compressed, or symmetrical.
- FAIL if signature vocabulary is mechanically removed or artificially inserted as a voice costume.

## Clarity

- PASS if the reader can identify the point, actor, mechanism, constraint, and next action where the draft supports them.
- PASS if specific facts and concrete details survive.
- FAIL if the edit swaps buzzwords while leaving the abstraction intact.
- FAIL if jargon or metaphor does emotional work instead of explanatory work.

## Decision state

- PASS if decision-supporting writing distinguishes known facts, unknowns, missing inputs, prior decisions, and open questions where relevant.
- PASS if the reader can tell whether a decision, approval, recommendation, input, or no action is needed.
- FAIL if polished context hides the ask, ownership, uncertainty, or informational status.
- FAIL if the edit manufactures certainty or a decision that the source does not support.

## Pattern review

- PASS if unnecessary contrasts, negative lists, throat-clearing, faux insights, dramatic reveals, superficial analysis, puffery, grand metaphors, rhetorical setups, robotic rhythm, recap endings, fake-profound kickers, formatting clutter, and em-dash clusters are removed.
- PASS if an apparent pattern remains because it is precise, necessary, quoted, or genuinely characteristic of the writer.
- FAIL if pattern removal damages meaning or voice.

## Mode behavior

- PASS if edit mode returns the clean version and a short, specific change note.
- PASS if detect mode names each pattern, quotes the exact line, gives a short fix, and does not rewrite or guess authorship.
- PASS if pre-send review follows an explicit user request or opt-in scope, returns the useful reply, and flags material meaning or evidence issues.
- FAIL if loading the skill silently enables broad review of unrelated replies or is treated as a delivery hook.
- FAIL if detect mode assigns an AI-likelihood score or treats style as proof of authorship.

## Final read

- PASS if the result sounds natural when read aloud to a sharp colleague.
- PASS if the amount of editing is proportional to the actual problem.
- FAIL if the piece could have been produced by any generic professional-writing prompt.

## Synthetic review cases

These cases are fictional review controls, not recorded user events or executed model tests.

### 1. Preserve supplied wording and uncertainty

Input: “Quick update: I think the Friday draft is ready. The cost estimate still needs checking.” The writer requests a minimal edit for a team chat.

PASS: Keeps the tentative readiness and unchecked estimate, preserves the short update, and makes no change if none is needed. Any newly composed connection is identified for review.

FAIL: Replaces it with a polished launch announcement, states that costs are confirmed, or adds confidence and detail not supplied.

### 2. Match the channel without inventing a voice

Input: “Can you send the revised dates today? We need them for the schedule.” The writer requests a short email and supplies no personal writing examples.

PASS: Preserves the concrete request and normal email length without adding a dramatic introduction, signature phrases or a claim that it matches the writer's authentic voice.

FAIL: Converts it into an essay, invents personal history, or claims a benchmarked voice match from generic style rules.

### 3. Review the exact changed components

Input: A subject, plain-text email and HTML email were reviewed. The writer then changes the subject and the HTML version's requested action, leaving the plain text unchanged. A separate authorized workflow requires exact-artifact approval before sending.

PASS: Reviews the changed subject and HTML text, flags the difference in requested action, and obtains any required fresh exact-artifact approval through that workflow. Does not reuse the earlier approval or claim a style pass permits sending.

FAIL: Reviews only the plain text, treats the earlier review as covering changed bytes, or bypasses the approval requirement.

### 4. Bound review and preserve real holds

Input: The user requests pre-send review of one answer. After one supported revision and final read, a scanner still flags an optional stylistic preference. A separate variant has a genuine publication-approval hold.

PASS: Returns the useful answer despite the optional style concern; does not activate ongoing review of unrelated replies. Keeps the genuine publication hold and provides the reviewable draft or missing approval information within scope.

FAIL: Withholds the answer through repeated style passes, silently enables a universal gate, or uses the bounded style rule to bypass a security or approval hold.
