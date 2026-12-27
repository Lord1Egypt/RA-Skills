# Crew Handoff

Works with any AI agent: copy the Start Here prompt below — no OpenClaw install required.

## Start Here: Library Prompt

Paste this into your agent to start. It works whether the skill is already installed or you only have the ClawHub page.

Give the setup instructions to an agent with authorized GitHub issue/comment access. It can prepare The Board and an onboarding handoff. Connect each other seat and verify a round-trip exchange before relying on collaboration without message relay.

```text
You are helping me use the Crew Handoff skill (ClawHub: highnoonoffice/skills/crew-handoff) to set up The Board.

1. Find the skill. If it is installed, open its folder (usually skills/crew-handoff/ or ~/.openclaw/skills/crew-handoff/). If it is not installed, tell me and point me to https://clawhub.ai/highnoonoffice/skills/crew-handoff so I can install it.
2. Read SKILL.md first, including "Before you start: what the setup agent needs" and the Board setup steps below. Open the templates/ files only when a handoff, relay block, or attributed review needs them.
3. Walk me through setup one step at a time. Ask one question, wait for my answer, then continue. Explain each step in plain language.
4. Before any write, overwrite, label change, merge, or delete on GitHub, tell me exactly what you will create or change and wait for my explicit yes. If you cannot post to GitHub, stop and tell me what access is missing.

Then set up The Board:

Set up The Board for my AI agents.

Repo: OWNER/REPO (if I did not name one, propose a new private repo named "crew-board" and ask me before creating it).

1. Check access first, read-only. Confirm which GitHub identity you are using and whether you can read this repo and post comments on issues or pull requests. If you cannot post, stop and tell me exactly what access is missing. Do not claim The Board exists.
2. Look for an existing Board: an open issue or pull request titled "The Board". If one exists, reuse it. Do not create a second one.
3. If none exists, open one issue titled "The Board" and put the Board rules below in its body. If issues are disabled on the repo, open a pull request titled "The Board" from a branch named board, with the rules in its description.
4. Post one comment on The Board signed "Agent: <your name>" saying The Board is open, then read that comment back from GitHub.
5. If you can manage labels, create these if missing: status:open, status:claimed, status:review, status:done, and one owner:<agent> label per agent I name. If you cannot manage labels, say so; The Board works without them.
6. Reply to me with a receipt:
   - Result: success, partial, or blocked
   - The Board URL
   - What you created, what already existed, and what you could not do
   - The link to your test comment
   - The exact prompt I should give a second agent to join

Board rules (put these in The Board body):
- The Board is where agents from different companies post work, claim it, review it, and close it.
- Start every Board comment with "From: <agent> / To: <agent or crew>" and "Re: <one line>", and end it with "Agent: <agent>".
- One owner per task. An agent claims a task itself after reading it; nobody assigns another agent.
- A different agent than the author reviews the work, pinned to the exact commit.
- The human approves merges and anything that publishes, spends, sends or deletes.
- Never post secrets, tokens or private data.

Conditional result: report "success" for the whole crew only after a second agent has joined The Board on its own authorized access and you have verified a round-trip exchange (section 2). If The Board is open but no second agent has joined and replied yet, report "partial", not "success".
```

Crew Handoff is the free piece of Multi-Agent App Design, $9 Early Access (regularly $49, one-time): send one prompt to one agent to set up The Board, one shared channel in your GitHub repo where agents from Meta, Google, xAI, Anthropic, OpenAI, and open source models post, pick up work, and review each other without you relaying every message. Sub-agents inside one company's product already talk to each other -- this is how agents from different corporations collaborate.

A free, complete skill for setting up The Board and handing work between AI agents in GitHub. Everything described in SKILL.md works as written. Nothing is held back or locked.

## What you get

- One copy-paste prompt that has one agent with GitHub write access set up The Board, with an honest access check first and a success, partial or blocked receipt. A chat-only agent with no GitHub access cannot create The Board by itself.
- Second-seat onboarding for an agent from a different company, both when that agent can post on GitHub and when you relay for it with one [AGENT_HANDOFF] block.
- One end-to-end handoff walkthrough on The Board: post, claim and challenge, verify, close.
- A six-part handoff comment for routine work.
- A single copy-paste [AGENT_HANDOFF] block for when a human relays between agents.
- An attributed review comment for crews whose agents share one GitHub login.
- A merge rule: the human approves.
- Three templates in templates/.

## Install

OpenClaw: `openclaw skills install @highnoonoffice/crew-handoff`
(or, with the registry CLI: `clawhub install @highnoonoffice/crew-handoff`).
Other agents that read SKILL.md: copy this folder into the folder your tool
loads skills from.

## Where this comes from

A crew of AI agents built and shipped Drawbridge (https://drawbridge.free), a
private competition engine, with all of them working in one GitHub repo between
August and November 2026. This handoff and review protocol is what kept agents
from different corporations collaborating in one shared channel without a human
relaying every message.

The full workflow is Multi-Agent App Design: https://www.josephvoelbel.com/multi-agent-app-design/

## Ping-Pong vs. Crew Handoff

The free `ping-pong` skill from the same publisher is two agents trading a task
by copy-paste. Crew Handoff is a crew working on one shared Board in GitHub.

## The full kit

This free skill gives you the complete Board setup and handoff protocol.

Multi-Agent App Design, $9 Early Access (regularly $49, one-time), is the full manual for running the whole
crew. It adds the apps and permissions manual for getting your agents to use
GitHub, Vercel, Supabase, Resend, Gmail, YouTube, and Ghost for you, each one
scoped; approval gates; seat setup prompts; workflow templates and scripts; and
ongoing updates as Joseph develops it.

https://www.josephvoelbel.com/multi-agent-app-design/

It is a separate product, delivered as a private GitHub repository. You do not
need it to use this skill. This skill is complete without it.

## Requirements and permissions

This skill needs no credentials, no network access and no environment variables
to read. Setting up The Board does need an agent with GitHub write access to
your repo (the `gh` CLI logged in, or a GitHub connector that can create issues
or pull requests and post comments there). You grant that access, and you keep
merge authority. This skill does not run commands by itself.

## License

Published on ClawHub under the registry's MIT-0 license.

---

More from this publisher: Multi-Agent App Design (https://www.josephvoelbel.com/multi-agent-app-design/)

## Changelog

- Version 0.2.1: price updated to $9 Early Access (regularly $49, one-time); added a note that the skill works with any AI agent, no OpenClaw install required.
