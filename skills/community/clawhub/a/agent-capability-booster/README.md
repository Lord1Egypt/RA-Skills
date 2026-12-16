# DAPE · Direction-Aware Prompt Expansion v1.2.1

**Choose the direction. Let your agent explore, build, and deliver.**

DAPE discovers high-impact choices, aligns them through native human-in-the-loop interaction when available, and transforms selected directions into an internal execution brief. It then performs the authorized task, validates results, and delivers the artifact. Prompt-only is an explicit mode, not the default.

DAPE separates human-owned decisions about direction and value from agent-owned professional exploration, execution, and verification. Users no longer need to copy an expanded prompt and send it back to the same agent. The instructions are in English; the agent communicates in the user's language.

## Installation

- Codex: unzip the Codex package and put its `direction-aware-prompt-expansion` directory into an enabled skills directory (for example `%USERPROFILE%\.agents\skills\`). Back up the old version and replace the same-name directory rather than keep two active copies. Start a new conversation if the old skill is cached. Invoke `$direction-aware-prompt-expansion`.
- OpenClaw: place the directory containing `SKILL.md` in the actual agent workspace `skills/direction-aware-prompt-expansion/`. Use the host's enabled invocation mechanism. The ClawHub release ZIP has `SKILL.md` at its root.

## Examples

`$direction-aware-prompt-expansion Improve the artistic expression of the three chapters in the existing Youjing-3D.html. Preserve realistic 3D swimming and go beyond palette swaps.`

The agent should first clarify any consequential unresolved directions via native questions if available and permitted, then implement the authorized upgrade. No full prompt is returned unless requested.

`$direction-aware-prompt-expansion Expand this prompt only; do not execute it.` explicitly selects prompt-only.

## Codex interaction limitation

Native `request_user_input` depends on the client, active collaboration mode, and actually exposed tools. DAPE cannot enable tools or switch modes. If using Plan Mode, finish alignment, then use the client's normal implementation handoff; do not mutate files inside Plan Mode. See `references/codex-hitl.md`.

## Changes in v1.2.1

- English core instructions, metadata, reference documents, and user-facing documentation.
- Retains the v1.2.0 workflow, invocation name, permission boundaries, and acceptance cases. Multilingual test inputs are preserved as test data.

## Behavior introduced in v1.2.0

- EXECUTE by default for actual task requests. The expanded brief is internal.
- Native HITL first for consequential unresolved directions when allowed; fallback respects host constraints.
- Provenance checks distinguish original user preferences from prior AI design decisions.
- A pre-execution gate and selective mid-execution gate; no unnecessary approvals for implementation details.
- Cross-domain direction scan and explicit prompt-only and plan-only routing.
- Completion requires real outcomes and available verification, not merely a prompt.

No external services, scripts, configuration edits, or automatic permission changes. The package includes 30 behavioral acceptance cases and multilingual example inputs. These are test specifications, not results of live Codex or OpenClaw execution tests.
