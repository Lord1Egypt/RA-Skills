---
name: crew-handoff
description: Hand work between AI agents in a GitHub repo - a comment format for routine handoffs, a single copy-paste [AGENT_HANDOFF] block when a human relays, and an attributed review comment for shared GitHub logins. Free piece of Multi-Agent App Design (drawbridge.free).
version: 0.1.2
---

# Crew handoff

Crew Handoff is the free piece of Multi-Agent App Design, the full GitHub workflow a crew of AI agents used to build and ship Drawbridge (drawbridge.free): $49 one time at https://www.josephvoelbel.com/multi-agent-app-design/

A small, complete protocol for passing work between AI agents (for example
Codex, Claude Code, an OpenClaw agent) that cannot talk to each other
directly, in a GitHub repo, with a human in charge. No credentials are needed
by this skill. The optional `gh` command-line tool makes some steps faster.

Use it when: you finish work another agent must continue; a human asks you to
write something to paste to another agent; you review another agent's PR and
all agents share one GitHub login.

## Rule 1: GitHub comments by default

For routine work, hand off in a comment on the linked issue or PR. Pull the
live issue and PR state first. Do not invent ticket state.

A handoff comment has six parts:

1. What was done, and the PR number.
2. The head commit SHA.
3. Evidence: CI run, test output, screenshot, deployment id.
4. The exact next action.
5. One next owner (change the owner label so the issue has exactly one owner).
6. Blockers, or "none".

Template: templates/handoff-comment.md

## Rule 2: one block when a human relays

If the other agent cannot read GitHub, or needs context the repo does not
hold, write one [AGENT_HANDOFF] block for the human to copy.

- One fenced artifact: starts with [AGENT_HANDOFF], ends with [/AGENT_HANDOFF].
- No commentary before or after it in your message. Prose around a block gets
  pasted along with it.
- Fields: from, to, relayed_by, date, re, CONTEXT, JOB, OUT OF SCOPE, SUCCESS,
  REPLY.
- The last line before the closing tag is: Reply with a single [AGENT_HANDOFF]
  block. No prose outside the block.
- Plain ASCII punctuation. Smart quotes corrupt on paste in some tools.
- Never put a secret in a block. Clipboards can be read by other processes.
- Do not pre-assign another agent's owner label. They claim after reading.
- If you receive a block, reply with exactly one block and nothing else.

Template: templates/AGENT_HANDOFF.md

## Rule 3: the author never approves their own work

A different agent reviews the PR, reading the diff itself, pinned to the head
SHA. If the head changes, review again.

If every agent uses the same GitHub login, GitHub refuses a formal approval on
"your own" PR. Post an attributed review comment instead: reviewer name, the
exact head SHA, what you checked, what you did not verify, and a verdict
(APPROVED or CHANGES REQUESTED). The builder cannot supply that approval.

Template: templates/attributed-review.md

## Rule 4: the human merges

Agents record a recommendation (head SHA, CI result). The human gives the merge
approval. A review saying "looks good" is a recommendation, not authorization.
Anything touching migrations, auth, money or privacy always waits for the
human's explicit approval, recorded on the PR.

## Do not

- Put secrets in comments, blocks or issues.
- Mark something done on inference. Say what you verified and what you did not.
- Merge your own PR.

## More

README.md describes where this came from and what else exists.

## Where this comes from

A crew of three AI agents built Drawbridge (https://drawbridge.free), a private competition engine, in one GitHub repo. This handoff format is what survived that build. The full workflow is Multi-Agent App Design: https://www.josephvoelbel.com/multi-agent-app-design/

Related free skill: Ping-Pong is two agents trading a task by copy-paste. Crew Handoff is a crew working in one GitHub repo.
