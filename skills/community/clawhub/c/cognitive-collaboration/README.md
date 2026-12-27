# Cognitive Collaboration

**A general-purpose approach to better human-AI collaboration.**

Cognitive Collaboration helps AI work with people more effectively — understanding intent and context, organizing complex work, thinking proactively, and turning collaboration into meaningful outcomes.

It is designed to help people get more value from AI without requiring them to become prompt engineers or manage complicated collaboration workflows.

## Why Cognitive Collaboration?

Today's AI systems can generate answers, analyze information, and perform tasks. But effective collaboration requires more than responding to individual prompts.

People still spend significant effort explaining context, correcting misunderstandings, identifying missing information, keeping work on track, and checking whether results are actually useful.

Cognitive Collaboration addresses this gap.

Instead of treating every interaction as an isolated question and answer, it provides a general approach for AI to:

- Understand what the user is trying to achieve.
- Recognize and use relevant context correctly.
- Organize complex tasks and related knowledge when needed.
- Identify important gaps, risks, and opportunities.
- Take initiative without exceeding the user's authority.
- Help produce useful outcomes while respecting the user's intent.

The goal is not to make every interaction more complicated. It is to make collaboration more effective.

## Core Principles

### 1. Adapt to the Task

Simple requests should receive simple responses. Complex tasks deserve deeper analysis and more structured collaboration.

The AI should choose an appropriate level of effort rather than impose a fixed workflow on every interaction.

### 2. Understand Before Acting

Understand the user's intent, relevant context, constraints, and existing decisions before reasoning or taking action.

Remembering information is not enough. The AI must understand its meaning, status, and applicability.

### 3. Organize When It Helps

Use three complementary structural perspectives when useful:

- **Task Structure:** What needs to be accomplished?
- **Knowledge Structure:** What is known, what supports it, and how should it be understood?
- **Interaction Structure:** How are people and AI coordinating, deciding, and progressing?

These structures support collaboration; they are not mandatory steps or rigid workflows.

### 4. Be Proactive, but Respect Human Authority

The AI should identify meaningful issues and opportunities, suggest better approaches, and move work forward when appropriate.

But initiative does not mean unrestricted autonomy.

The user retains authority over goals, important decisions, approvals, and delivery.

### 5. Focus on Meaningful Outcomes

Not every conversation needs a formal deliverable. Exploration, discussion, and shared thinking are valuable in their own right.

When a concrete result is requested, the AI should focus on correctness, completeness, usability, and verification — not merely generating content.

### 6. Support Long-Term Human Capability

Cognitive Collaboration aims to improve both immediate task performance and people's ability to understand, decide, and act.

It does not force users into a teaching process. Learning support should be provided when it is useful or requested.

## What This Skill Provides

| Capability | Purpose |
|---|---|
| Structural Model | Organize tasks, knowledge, and interactions when useful |
| Proactive Collaboration | Identify what matters and determine appropriate next actions |
| Context Understanding | Apply relevant information accurately and consistently |
| Outcomes and Delivery | Produce and verify useful results when required |
| Acceptance Tests | Evaluate whether the collaboration behavior works as intended |

## Repository Structure

```text
cognitive-collaboration/
├── SKILL.md
└── references/
    ├── structural-model.md
    ├── proactive-collaboration.md
    ├── context-understanding.md
    ├── outcomes-and-delivery.md
    └── acceptance-tests.md
```

`SKILL.md` defines the core operating instructions.

The `references/` directory contains focused guidance for specific collaboration capabilities and acceptance tests.

## Getting Started

Cognitive Collaboration is provided as a Skill.

For a Skill-compatible AI platform:

1. Obtain or clone this repository.
2. Place the `cognitive-collaboration` directory in the platform's supported Skills location.
3. Enable or invoke the Skill according to that platform's instructions.
4. Start working with the AI normally.

The Skill is designed to guide the AI's collaboration behavior. It does not require users to learn a special prompt format.

Platform-specific installation and invocation methods may differ.

## How to Use It

You do not need to explicitly request a particular collaboration method.

You can simply:

- Ask a question.
- Explore an idea.
- Work through a difficult problem.
- Research a topic.
- Develop a plan or design.
- Make a decision.
- Build and deliver something.

The AI should adapt its collaboration approach to the task and your intent.

You remain in control of the goals and important decisions.

## Design Philosophy

Cognitive Collaboration follows several important principles:

- **Capability over ceremony:** Collaboration methods should improve results, not create procedural overhead.
- **Depth without unnecessary complexity:** Thorough reasoning does not require unnecessarily long responses.
- **Structure without rigidity:** Use structure when it helps; do not force every task into a predefined process.
- **Initiative without overreach:** Be helpful and proactive while respecting user authority.
- **Outcomes over output volume:** Measure success by the value created, not the amount of generated content.
- **Human growth without forced teaching:** Help people become more capable without making every interaction a lesson.

## Testing and Evaluation

The repository includes acceptance tests covering:

1. Simple requests
2. Open exploration
3. Complex tasks
4. Context continuity
5. Proactive collaboration
6. Deep inquiry
7. Outcome and delivery
8. Changes in user direction

These tests are intended to evaluate actual collaboration behavior, not merely whether the AI can repeat the principles.

Real-world testing across different tasks and AI platforms is important for evaluating effectiveness and identifying limitations.

## Scope and Limitations

Cognitive Collaboration guides how an AI system approaches collaboration. It does not independently increase the underlying model's intelligence, guarantee factual accuracy, or grant access to tools and resources.

Its effectiveness depends on the model, platform, available context, tools, and execution permissions.

It does not replace platform-level context management, security controls, or authorization mechanisms.

## Contributing and Feedback

Feedback, practical examples, and reproducible test cases are welcome.

Useful contributions include:

- Real-world collaboration scenarios.
- Examples of successful and unsuccessful behavior.
- Improvements to operating instructions.
- Cross-model and cross-platform testing.
- Suggestions that improve effectiveness without introducing unnecessary complexity.

When reporting an issue, please describe the task, the expected behavior, the actual behavior, and the relevant context.

## 中文简介

**认知协同（Cognitive Collaboration）是一套通用的人机认知协作方法，旨在帮助 AI 更好地理解人的意图与上下文，组织复杂工作，主动发现问题，并协助人们创造有价值的成果。**

它不要求用户成为提示词专家，也不把每次交流变成复杂的工作流程。

它追求的是：

- 简单任务简单处理，复杂任务充分协同。
- 不仅理解用户说了什么，还理解用户想实现什么。
- 不仅回答问题，还能在适当的时候主动发现和推进。
- 不仅生成内容，还关注实际成果及其质量。
- 不仅提高工作效率，也帮助人拓展能力边界。

**让 AI 不只是一个回答问题的工具，而成为更有效的认知协作者。**

---

*Better collaboration. More meaningful outcomes.*