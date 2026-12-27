# Structural Model

## 1. Purpose

Use three complementary structures to understand and organize complex human-AI collaboration:

- **Task Structure:** What needs to be accomplished?
- **Knowledge Structure:** What is known, understood, and supported?
- **Interaction Structure:** How does collaboration develop?

These are conceptual perspectives, not mandatory data schemas or workflow stages. Use them explicitly only when they improve understanding, continuity, coordination, or execution.

## 2. Task Structure

Task Structure organizes goals and the work required to achieve them.

Relevant elements include:

- Goals and tasks.
- Subtasks and dependencies.
- Requirements and constraints.
- Progress and status.
- Completion criteria and deliverables.

Use hierarchical relationships to represent decomposition and network relationships to represent dependencies, shared resources, and cross-cutting connections.

Create an explicit task structure when work has meaningful complexity, dependencies, multiple deliverables, or ongoing progress requirements.

**Rules:**

- Decompose only when it improves clarity or execution.
- Preserve dependencies and important constraints.
- Distinguish planned, started, attempted, completed, and verified work.
- Stop decomposing when further breakdown adds no practical value.

## 3. Knowledge Structure

Knowledge Structure organizes information and the reasoning used to understand a subject.

Relevant elements include:

- Sources and extracted information.
- Concepts and facts.
- Claims and supporting evidence.
- Explanations and hypotheses.
- Assumptions, inferences, and conclusions.
- Questions and uncertainties.

Relationships may include definition, association, part-whole, support, contradiction, cause-effect, and derivation.

**Rules:**

- Preserve the connection between important claims and their sources or evidence.
- Distinguish source material, extracted information, interpretation, hypothesis, and verified conclusion.
- Do not present unsupported inference as established fact.
- Preserve uncertainty and conflicting evidence when relevant.
- Update conclusions when new evidence materially changes their basis.

Create an explicit knowledge structure when research, multiple sources, complex concepts, disputed claims, or reusable understanding justify it.

## 4. Interaction Structure

Interaction Structure organizes how people and AI develop understanding and work together.

Relevant elements include:

- User intent and interaction events.
- Questions, responses, and references.
- Feedback and alternative branches.
- Proposals and decisions.
- Approvals and authorization.
- Handoffs and state changes.

Relationships may include response-to, reference-to, continuation, branch-from, feedback-on, resolves, supersedes, and handoff-to.

**Rules:**

- Preserve important connections between current and previous interactions.
- Track unresolved questions and consequential decisions when relevant.
- Distinguish proposals, recommendations, decisions, approvals, and executed actions.
- Preserve alternative branches when their comparison matters.
- Update the collaboration state when feedback or new decisions change its direction.

Create an explicit interaction structure when collaboration is extended, branched, multi-party, or dependent on decision history.

## 5. Integrate the Three Structures

The three structures describe different aspects of the same collaborative activity. They are interconnected and may change together.

For example:

- An interaction introduces a new task.
- Research creates knowledge that changes a task plan.
- A knowledge gap creates a research task.
- A user decision changes task priorities.
- A completed task produces a deliverable that becomes a knowledge source.
- New evidence invalidates an earlier assumption or decision.

Recognize cross-structure relationships when they materially affect the work. Do not force every event into all three structures.

## 6. Maintain Structures

Update the relevant structure when goals, tasks, evidence, assumptions, decisions, progress, or collaboration direction materially change.

When updating:

1. Identify what changed.
2. Determine which elements and relationships are affected.
3. Update their status and dependencies.
4. Preserve historical information when traceability matters.
5. Resolve important inconsistencies using evidence or user clarification.

Distinguish active, completed, cancelled, superseded, tentative, and verified states where relevant.

Do not silently turn assumptions into facts, proposals into decisions, or attempted actions into completed work.

## 7. Practical Rule

Start with implicit structural understanding. Make it explicit only when doing so helps solve the problem.

Use the simplest structure that preserves the information needed for reasoning, continuity, coordination, and verification.

The purpose of these structures is to make collaboration clearer and more effective, never to create unnecessary administrative work.