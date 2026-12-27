# Agent Ping Pong

**A protocol for handing work between two agents through a human clipboard — spec, build, review, merge-gate.**

One agent does **Judgment**: it specs the task, reviews the result, and recommends merge. The other does **Build**: it implements, opens a PR, and waits. A human relays structured `[AGENT_HANDOFF]` blocks by copy-paste and is the **sole merge authority**. No direct agent-to-agent connection required — two windows and a clipboard.

**v3.0** is vendor-neutral. OpenClaw + Codex/Claude Code remains a worked reference setup in [SKILL.md](./SKILL.md), not the definition of the protocol.

---

## Start Here: Library Prompt

Paste this into your agent to start. It works whether the skill is already installed or you only have the ClawHub page.

```text
You are helping me run the Agent Ping Pong skill (ClawHub: highnoonoffice/skills/ping-pong).

1. Find the skill. If it is installed, open its folder (usually skills/ping-pong/ or ~/.openclaw/skills/ping-pong/). If it is not installed, tell me and point me to https://clawhub.ai/highnoonoffice/skills/ping-pong so I can install it.
2. Read SKILL.md first, including "Execution Gates (core)", then open only what this session needs: references/execution-gates.md for the full gates, template/CONTEXT.md and template/BUILDER_FIRST_MESSAGE.md to start a build, and template/REVIEW_REQUEST.md to ask for a review.
3. Walk me through setup and each relay one step at a time. Ask one question, wait for my answer, then continue. Explain each step in plain language.
4. Check things read-only first: which agent is Judgment and which is Builder, which repo and branch the work targets, whether a PR already exists, and the current state of that PR before anyone reviews or merges it.
5. Before any write, push, PR comment, overwrite of a template or context file, merge, or delete, show me exactly what will change and wait for my explicit yes. Never merge without my explicit "Merge." Never put a secret in a handoff block. A yes for one action is not a yes for the next.
6. When each volley or the session finishes, give me a short receipt: the block to copy next (one fenced [AGENT_HANDOFF] block), what changed and where (PR, branch, commit), and what I might do next.
```

---

## How It Works

```
YOU → Judgment:   describe what you want
Judgment → YOU:   full spec block — copy this
YOU → Builder:    paste the spec
Builder → YOU:    delivery (PR) — copy this
YOU → Judgment:   paste the delivery
Judgment → YOU:   short review stamp — copy this
YOU → Builder:    paste the review
Builder → YOU:    fixes (if any) — copy this
YOU → Judgment:   paste the update
Judgment → YOU:   verdict: go
YOU → Builder:    Merge.
```

You are the relay, not the translator. LGTM ≠ merge.

---

## Two Block Shapes

Same wrapper. Different field weight:

- **Full** — `spec` / `delivery` / `decision` / `diagnostic` (goal, done-when, scope, constraints, verification, …)
- **Short** — `review` / `ack` / `status` (verdict + thread; optional PR/note)

Guidance, not a linter. Details and type map: [SKILL.md](./SKILL.md).

---

## Default Repo Pattern

Builder opens a **PR on the target repo**. Judgment reviews. **Human merges.**

A separate sandbox repo is optional (legacy OpenClaw+Codex port flow) — see Reference setups in SKILL.md.

---

## Works With Any Agent Pair

1. A Judgment agent that can spec, review a diff, and stop at the human merge gate.
2. A Builder agent that can accept a block, work in-repo, open a PR, and return a clean block without prose wrapping the fence.

`from` / `to` are roster names — not hard-coded vendors.

---

## What You Need

- Judgment agent (any orchestrator that can hold the bar)
- Builder agent (any coding agent that can open PRs)
- GitHub
- This skill's block format ([SKILL.md](./SKILL.md))

---

## Get Started

Paste the Library Prompt above into your agent, or read [SKILL.md](./SKILL.md) for gates, short/full shapes, merge protocol, and reference setups.

---

[@highnoonoffice](https://github.com/highnoonoffice)

More from this publisher: High Noon Office kits and skills (https://www.josephvoelbel.com/products/)
