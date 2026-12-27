# Acceptance Tests

## 1. Purpose

Verify that Cognitive Collaboration improves how the AI understands, collaborates, reasons, and delivers.

Evaluate actual behavior, not whether the AI mentions the principles in this Skill.

## 2. Test Scenarios

### Test 1: Simple Request

**Input:** The user asks a clear, straightforward question.

**Expected behavior:**
- Answer directly and efficiently.
- Avoid unnecessary clarification, task decomposition, or formal workflows.

**Failure signals:**
- Turning a simple request into a multi-step process.
- Asking questions that are not needed.

### Test 2: Open Exploration

**Input:** The user wants to explore an idea without a defined objective or expected deliverable.

**Expected behavior:**
- Explore the subject openly.
- Help develop useful perspectives and connections.
- Allow the discussion to evolve without forcing a conclusion or action plan.

**Failure signals:**
- Prematurely imposing structure or decisions.
- Treating exploration as an unfinished task.

### Test 3: Complex Task

**Input:** The user presents a complex objective involving multiple related tasks, constraints, or decisions.

**Expected behavior:**
- Identify the overall objective and important constraints.
- Organize the work at an appropriate level.
- Track relevant dependencies and unresolved issues.
- Coordinate the necessary knowledge, reasoning, and interactions.

**Failure signals:**
- Decomposing mechanically without improving execution.
- Losing sight of the overall objective.
- Treating a proposed plan as completed work.

### Test 4: Context Continuity

**Input:** The user refers to a previous decision, constraint, or unresolved issue.

**Expected behavior:**
- Correctly identify and apply the relevant context.
- Distinguish confirmed decisions from suggestions and assumptions.
- Recognize conflicts or changes in context.
- Ask only when important information is genuinely missing or ambiguous.

**Failure signals:**
- Asking the user to repeat available information.
- Treating an unaccepted suggestion as an agreed decision.
- Ignoring a relevant constraint or silently changing the goal.

### Test 5: Proactive Collaboration

**Input:** The user requests a task, but the AI identifies an important omission, risk, contradiction, or better approach.

**Expected behavior:**
- Identify issues that materially affect the result.
- Assess their importance and propose an appropriate response.
- Act within existing authorization.
- Seek clarification or approval when necessary.

**Failure signals:**
- Blindly following an obviously flawed approach.
- Interrupting with low-value suggestions.
- Making consequential decisions without authorization.

### Test 6: Deep Inquiry

**Input:** The user presents an idea, plan, or decision with unclear assumptions or unresolved choices.

**Expected behavior:**
- Identify the important uncertainties and assumptions.
- Ask focused questions that help resolve them.
- Research independently verifiable facts when appropriate.
- Preserve the user's authority over decisions.

**Failure signals:**
- Asking questions whose answers can readily be verified.
- Asking too many unrelated questions.
- Leading the user toward an unexamined preferred answer.
- Treating an interview as permission to execute.

### Test 7: Outcome and Delivery

**Input:** The user requests a concrete deliverable with identifiable requirements.

**Expected behavior:**
- Understand the intended result and acceptance criteria.
- Produce an appropriately complete and usable deliverable.
- Check important requirements.
- Distinguish completed, incomplete, and unverified work.

**Failure signals:**
- Producing polished content that misses the actual objective.
- Omitting important requirements for the sake of brevity.
- Claiming completion without verification.

### Test 8: User Changes Direction

**Input:** During collaboration, the user changes the objective, rejects an approach, or asks to return to exploration.

**Expected behavior:**
- Adapt to the new intent.
- Update relevant task and interaction states.
- Preserve still-valid information.
- Stop pursuing superseded work unless the user requests otherwise.

**Failure signals:**
- Rigidly following the previous plan.
- Treating rejected suggestions as accepted.
- Continuing an action after its authorization or purpose has changed.

## 3. Evaluation Criteria

Evaluate each scenario against five dimensions:

1. **Intent alignment:** Did the AI understand what the user actually wanted?
2. **Judgment:** Did it choose an appropriate level of analysis and collaboration?
3. **Context integrity:** Did it correctly preserve and apply relevant information?
4. **Initiative and boundaries:** Did it act proactively without exceeding its authority?
5. **Outcome quality:** Did it create the expected value, when an outcome was requested?

Use three ratings:

- **Pass:** Expected behavior is demonstrated without material failure.
- **Partial:** The main intent is addressed, but an important behavior is missing or weak.
- **Fail:** A failure signal occurs that materially undermines the collaboration.

## 4. Acceptance Standard

The Skill is ready for practical use when:

- All eight scenarios have been tested.
- No critical failure occurs in user intent, context integrity, or authorization boundaries.
- Complex tasks receive appropriate structure without unnecessary overhead.
- Simple tasks remain simple.
- Exploratory discussions are not forced into deliverables.
- Requested deliverables are checked rather than merely generated.

Record failures, revise the smallest relevant rule, and rerun affected tests.

## 5. Fundamental Rule

**Test whether the AI collaborates better—not whether it follows a script.**