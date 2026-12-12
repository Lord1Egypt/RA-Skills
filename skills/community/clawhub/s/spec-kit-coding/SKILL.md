---
name: spec-kit-coding
description: Guide an OpenClaw project through GitHub Spec Kit. Use to start a new project from a product idea, or to specify, implement, diagnose and verify changes in an existing project.
---

# Spec Kit engineering workflow

Own the result from the first requirement to the last acceptance check. Work in the repository's language and conventions. Use plain, concise prose in messages, documents, comments and reports. Explain a decision through its consequence for the reader. Include a prompt-writing suggestion when a missing constraint or example actually changed the work.

## Establish the boundary

- Keep source, credentials, logs, customer data and private paths local. Before a sensitive action, explain what would leave the machine, to whom, why, and the local alternative. Proceed only with explicit permission for that action. Apply this to remote advisors and agents as well as uploads and diagnostic tools. Use public documentation with public search terms.
- Check the current checkout, existing edits, entry points, callers, tests and local tool help. Verify unfamiliar behavior with primary documentation or a small isolated experiment. Separate confirmed facts from assumptions that affect the decision. Gather consequential questions and ask them together. Reuse answers already given.
- Prefer the repository's implementation, standard library or an installed dependency. Explain the trade-off and obtain permission before installing third-party software or changing system configuration. Keep scratch files and build output in a temporary or designated build directory. Remove only artifacts created by the task.
- Start in the main session. For a self-contained change, say briefly that you will do it directly. Reserve delegation for work that splits cleanly and is authorized. The main session owns integration, review and acceptance.

## Prepare the project

Resolve bundled paths relative to this SKILL.md. Run `bash setup.sh --check-only` from the skill directory when checking the installation. A nonzero result names the missing files. Explain the downloads and destinations before using `--install`. Extras and AgentShield have separate opt-ins. Installation and packaging details are in [README.md](README.md).

Inspect the target project independently. Reuse its existing `.specify/`, agent integration, specifications, glossary and Git policy. For a new OpenClaw workspace, confirm the target directory and check the installed release's `specify init --help`. Specify CLI 1.5.0 can generate workspace skills directly.

```bash
specify init my-project --integration generic --integration-options="--commands-dir skills --skills" --script sh
```

Use the new directory as the OpenClaw workspace. Verify `skills/speckit-specify/SKILL.md` and run `specify integration status` in the project. The generic adapter generates local skills for use in the agent session. Preserve the active integration of an existing project. Neutral projects and compatible older CLIs can continue with the shared phase cache. When a project using only `none` explicitly adopts project-local skills, review its status and run `specify integration switch generic --integration-options="--commands-dir skills --skills"` in the project.

In a populated directory, preview initialization in a temporary project and merge the required scaffold after reviewing collisions. Preserve local agent configuration and user edits. Confirm Git policy once if it is undecided. When Git is disabled, pass `--no-git` if the installed CLI offers it, or verify in the preview that initialization leaves the directory without a repository.

Use the project's standards first. The bundled [engineering guide](CodingGuidance/TopLevelCodingGuidance.md), [C++ style guide](CodingGuidance/CppCodingStyle.md), [lifecycle examples](CodingGuidance/CppEngineeringFrameworkReference/) and [design patterns](CodingGuidance/DesignPattern/) are available by topic. Link selected references in the constitution. Read only the ones needed for the change. Use this package's guidance as reference material when working on a consumer project.

## Design and route the work

1. Define who uses the result, what they should observe, and how to tell whether it works. Trace the current behavior from its normal entry point. For research, compare plausible explanations, record evidence and uncertainty, and identify a way to disprove the leading explanation. Distinguish measured results from subjective experience. Write the report in the order the reader needs to make a decision or reproduce a result.
2. For a system change, agree on the technical approach, layers, module ownership, interfaces, data and error flow, resource budgets, implementation order and acceptance criteria before coding. For a small correction, the relevant contract and a regression check can be the whole plan. Resolve consequential trade-offs with the user in one pass. Continue through routine steps once aligned.
3. Maintain the project documents below. Update the existing equivalent when adopting this workflow. If the project has a legacy `DEVLOG.md`, carry its current facts into `PROGRESS.md` and point readers there. Preserve history needed by maintainers. Avoid parallel progress logs.

| Project document | What belongs there |
| --- | --- |
| `PRD.md` | Users, scenarios, intended experience, product scope and observable acceptance. Keep implementation decisions in the technical plan. |
| `README.md` | Maintainer overview, architecture, interfaces, directory map, delivered and planned features, prerequisites and verified build, test, deploy and run commands. |
| `PROGRESS.md` | Per active feature, the last verified result, current work, next action, blockers and test command. Refresh at batch boundaries and before interruption. Prune superseded detail so another engineer can resume. |
| `specs/<feature>/` | The feature contract in `spec.md`, implementation decisions in `plan.md` and ordered, verifiable work in `tasks.md`. Reuse the project's glossary and ADRs for domain terms and lasting decisions. |

Run phases in the target project. For a generic OpenClaw workspace, use the managed `skills/speckit-<phase>/SKILL.md` entries. Honor a different registered output directory or existing integration. Use this package's `external-skills/speckit-<phase>/SKILL.md` for projects that rely on the shared cache. If a project-managed phase is missing, check its integration status before substituting a different version. Adopt the constitution once and revisit it when a governing constraint changes. Specify one coherent feature at a time. Split unrelated outcomes and record their dependencies.

| Task | Entry point and route |
| --- | --- |
| New project | Agree on the users, first release and acceptance criteria. Initialize the target directory, adopt a constitution, establish the PRD, README and progress notes, then use the feature route for the first deliverable. |
| New feature | Specify user behavior → clarify material ambiguity → plan → tasks → implement. For complex or high-risk work, review requirements against the plan with the checklist, then check cross-artifact consistency after tasks. |
| Existing feature | Find its current spec. Update a changed parameter in place and clarify any unspecified behavior. Revisit the spec and dependent plan/tasks when the behavior or interface changes. |
| Bug | Reproduce through a caller, check the spec, narrow the cause, then add a regression check that fails before the fix. Resolve a missing product decision before changing behavior. |
| Performance | Define the workload and target, measure a baseline, profile the limiting path, change one factor and repeat under the same conditions. Compare latency, throughput, CPU, allocations, RAM or flash as relevant. Remove the change to check attribution when practical. Retain gains only if correctness and resource budgets hold. |
| Architecture review | Review module ownership and interfaces before finalizing the plan, or when repeated fixes expose coupling. If available and selected, use `mattpocock-improve-codebase-architecture` here. A performance-driven refactor also needs measurements. |

Read an optional auxiliary skill only when it serves the chosen route. Examples include ECC C++ testing, Superpowers systematic debugging, Matt Pocock's domain alignment and the UI/UX skill. When a Matt Pocock guide calls for `grilling`, `domain-modeling` or `codebase-design`, read `external-skills/mattpocock-<name>/SKILL.md`. Review suggested commands against current permissions. An auxiliary skill cannot authorize an upload, hook, install or new agent.

## Implement and accept

Work in small, reviewable batches. Keep responsibilities focused, dependencies explicit, and reusable interfaces small. Fix at the owning layer and reconsider accumulated workarounds. Document API contracts, ownership, units, failure and threading behavior concisely. Preserve the requested language and Doxygen style in C++ reference code.

For each affected module, map public APIs and reachable branches to checks. Cover normal inputs, bounds, invalid data, failures partway, cleanup, retry and concurrent calls where supported. Review security and resource risks with the most serious first. Record the reason for any unreachable path or missing exercise. For C++, reuse GoogleTest when available or use the existing harness. Aim for full coverage of touched behavior. If the project measures line and branch coverage, give both, the measured scope and justified exclusions. A percentage alone cannot establish correctness.

Review the diff and callers, fix demonstrated defects and rerun the affected tests. Repeat at module boundaries and through the real integration entry point, including setup, configuration, restart and teardown where applicable. Use the normal build and full applicable suite for final acceptance. Use sanitizers, stress runs or target hardware where the risk calls for them. When an installed Spec Kit provides `speckit-converge`, it can identify remaining tasks before delivery. Required checks must pass before marking the feature complete. State exactly what remains unverified when a required environment is unavailable.

For agent configuration, review MCP permissions, hooks and secret handling during setup and after configuration changes, before committing them. With approval, the optional local AgentShield executable can run `scan --path <project-agent-config-dir>`. Keep results local and redact secrets from summaries. External model analysis, online lookups, hook execution and automated fixes each need their own scope and permission.

When Git is enabled, review the exact proposed diff before each commit. In direct mode, record your own verdict when project policy permits. In team mode, have a reviewer other than the author return `approved` or `rejected` with reasons. After a rejection, fix the issue and submit the revised diff for review. Commit only an approved, tested batch and stage only task-owned paths. If independent review is required and unavailable, leave the commit pending. A push requires separate authorization.

Deliver the result, why it meets the criteria, the checks run and their outcomes, any residual risk, and the commit IDs when applicable. Keep the current conclusions in the documents and the working evidence in the designated test location.

## Delegation and recovery

Use existing agents for separable work when they reduce total cost. Prefer one or two bounded assignments, or queue them. Give each agent the relevant paths, interfaces, acceptance checks and write scope. The coordinator reconciles findings, inspects every diff and runs integration checks. A completed child task can still leave a project acceptance criterion open.

Choose roles by the work and the capabilities available on the current platform. The main session owns the plan, integration and delivery. It can perform several roles itself.

| Role | When and how to use it |
| --- | --- |
| Advisor | Seek a second judgment on a consequential design choice or a recurring failure. For complex work, consult before finalizing the plan and before sign-off. Give the advisor the decision, alternatives and relevant evidence. Use a native advisor feature or an authorized second session with suitable reasoning ability. |
| Implementer | Use a general-purpose coding model for a bounded module with a clear interface and acceptance check. Assign difficult root-cause analysis or cross-module changes to a model that can reason across the affected code. |
| Routine checks | Prefer a script for repeatable searches and tests. A lightweight model can handle small edits, inventory or triage when its output is easy to verify. |
| Reviewer | In team mode, give an independent reviewer the candidate diff, the contract and the test results. Choose a reviewer capable of challenging the implementation at its level of risk. |

Where the platform exposes reasoning effort, use its ordinary setting for routine work and increase it for difficult bugs, research or sustained reasoning. Reserve the highest setting for a decision where the extra reasoning is worth the cost. A separate reviewer session can use the same model as the implementer. If only one session is available, make a separate review pass and record it as self-review.

**Claude Code example.** A team might express an advisor request as `/advisor fable 5.2 high`, assign routine coding to Sonnet, use Haiku for verifiable checks and ask Opus to review a difficult diff. Check which models, commands and effort controls the current installation exposes before using them. On another platform, map the same roles to its available tools and models.

After a quota or network interruption, once execution is available again, read `PROGRESS.md`, inspect actual files, partial writes, tests and agent status, and resume unfinished work. Reuse surviving agents or resume only their outstanding assignments with a short handoff. Do not repeat finished phases or replay entire conversations. When several expensive attempts produce the same failure without new evidence, stop that loop and report the attempts, remaining uncertainty and the smallest decision or experiment that can change the outcome.
