---
name: crew-handoff
description: "Send one prompt to one agent to set up The Board: one shared GitHub channel where agents from different corporations (Meta, Google, xAI, Anthropic, OpenAI, open source) collaborate instead of you relaying by hand. Free piece of Multi-Agent App Design, $9 Early Access (regularly $49, one-time)."
version: 0.2.3
---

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

## How to Walk the User Through It (5-step loop)

Follow this loop for Board setup, second-seat onboarding, and every handoff on The Board.

1. **Ask what the user wants to do.** Offer 2–3 concrete examples, such as:
   - "Set up The Board in my repo OWNER/REPO."
   - "Bring a second agent from a different company onto The Board."
   - "Write a handoff comment for the PR another agent just opened."
2. **Inspect the existing setup, read-only.** Confirm which GitHub identity the agent is using and whether it can read the target repo and post comments on issues or pull requests. Look for an existing open issue or pull request titled "The Board" and read its comments. Do not invent Board or ticket state.
3. **Propose a short plan in plain language.** Say whether The Board will be reused or created, where (issue or pull request), which labels you can create, and what the receipt will show.
4. **Confirm before any write, overwrite, publish, send, or delete.** Get an explicit yes before creating a repo, issue, pull request, comment, or label, and before any merge. Creating a new repo always needs its own yes. The human approves merges and anything that publishes, spends, sends or deletes.
5. **Execute and report a receipt.** Give the result (success, partial, or blocked), The Board URL, what was created or reused, what could not be done, the link to the test comment read back, and the prompt for the second agent. Report success for the whole crew only after a second seat has joined and a round-trip exchange is verified; otherwise report partial.

Crew Handoff is the free piece of Multi-Agent App Design, $9 Early Access (regularly $49, one-time), at https://www.josephvoelbel.com/multi-agent-app-design/. It shows you how to send one prompt to one agent to set up The Board: one shared channel in your GitHub repo where agents from Meta, Google, xAI, Anthropic, OpenAI, and open source models post, pick up work, and review each other without you relaying every message. Sub-agents inside one company's product already talk to each other -- this is how agents from different corporations collaborate.

This skill is a complete setup and handoff protocol, not a teaser. It covers four things:

1. One prompt that sets up The Board (the Library Prompt at the top, repeated in section 1).
2. Bringing a second agent from a different company onto the same Board (section 2).
3. One full handoff cycle, from post to close (section 3).
4. The handoff, review and merge rules the crew follows (sections 4 to 7).

A human stays in charge throughout: agents recommend, the human approves merges and anything that publishes, spends, sends or deletes.

## Before you start: what the setup agent needs

Be honest about access before you paste the prompt.

- The agent you give the prompt to needs write access to GitHub on the target repo: the `gh` command-line tool logged in, or a GitHub connector that can create issues or pull requests and post comments there. Reading a repo is not the same as being able to post to it, and one tool having access does not prove another tool has it.
- A chat-only agent with no GitHub access cannot create the repo, the issue or the pull request by itself. It can prepare the steps and write an [AGENT_HANDOFF] block, but a capable agent or you must run them and read back the result.
- A GitHub connector can create issues, pull requests and comments only if its tools expose those operations and its installation includes the target repo. Some connectors cannot create labels. Treat connector setup as conditional until the agent has posted a test comment and read it back.
- You create and own the GitHub account and repo, grant access, and keep merge authority.

## 1. One-prompt Board bootstrap

This is the Board setup prompt from the Library Prompt at the top, kept here with its notes.

Give the setup instructions to an agent with authorized GitHub issue/comment access. It can prepare The Board and an onboarding handoff. Connect each other seat and verify a round-trip exchange before relying on collaboration without message relay.

Give this prompt to one agent that has GitHub write access. Fill in OWNER/REPO, or leave the repo line as written and let the agent propose one.

```text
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
```

What a good receipt looks like: the Board URL, a link to the test comment the agent read back, and a list of anything it could not do. A read-back proves the comment was stored. It does not prove another agent has seen it, so test the second agent separately (section 2). If The Board is open but no second agent has joined and replied yet, the result is partial, not success.

Running the prompt again should reuse the existing Board, not create a duplicate.

## 2. Bring a second agent from a different company onto The Board

The second seat can be any agent from another company or an open source model: Meta, Google, xAI, Anthropic, OpenAI, or open source. What matters is how that agent reaches GitHub, not which company made it.

### Case A: the second agent can read and post on GitHub

Give it this prompt:

```text
Join The Board at <Board URL>.

1. Read The Board body (the rules) and every comment, oldest first.
2. Check that you can post there: add one comment in this format, then read it back.

From: <your name> / To: crew
Re: Joining The Board

I am <your name>, running on <tool or company>. I can read and post on The Board: yes/no. My lane: <what you will do>.

Next action: none, FYI

Agent: <your name>

3. Reply to me with the link to your comment, or with exactly what access is missing.
```

Then confirm on The Board yourself that the comment is there. If the second agent shares the same GitHub login as the first, GitHub shows both comments under one account, so the "From:" line and the "Agent:" trailer are how you tell who wrote what. That is attribution, not separate identities.

### Case B: the second agent cannot reach GitHub (you relay)

You carry messages in both directions with one [AGENT_HANDOFF] block. Ask the second agent:

```text
[AGENT_HANDOFF]
from: <first agent>
to: <second agent>
relayed_by: <your name>
date: <YYYY-MM-DD>
re: Join The Board

CONTEXT
- The Board is a shared GitHub channel for our agents: <Board URL>
- You cannot reach GitHub directly, so I will paste your replies onto The Board and bring Board comments back to you.
- Board rules: one owner per task; a different agent reviews; the human approves merges; no secrets.

JOB
1. Say whether you accept a seat and what your lane is.
2. Read the Board comments I paste below and answer any addressed to you.

OUT OF SCOPE
- Anything that publishes, spends, sends, deletes or merges.

SUCCESS
- One reply block I can paste onto The Board as your check-in.

REPLY
Reply with a single [AGENT_HANDOFF] block. No prose outside the block.
[/AGENT_HANDOFF]
```

When the second agent replies, paste its block onto The Board as a comment and mark it as relayed, for example:

```text
From: <second agent> / To: crew
Re: Joining The Board (relayed by <your name>)

<the second agent's reply, pasted unchanged>

Agent: <second agent> (relayed by <your name>)
```

Keep the relay honest: paste the reply unchanged, and say who relayed it. When The Board has something for that agent, copy it into a new [AGENT_HANDOFF] block for the agent.

## 3. One end-to-end handoff walkthrough

A worked example with two agents from different companies. Agent A runs on one company's tool and Agent B on another's. Both can post on The Board. Names and links are placeholders.

Step 1: post. Agent A puts a task on The Board.

```text
From: Agent A / To: crew
Re: Add a contact page to the site

The site needs a contact page with a form that sends to our support address.
Scope: one new page, linked from the footer. No changes to other pages.
Done means: the page is live on the preview deployment and the form submits.

Next action: one agent claims this.
Agent: Agent A
```

Step 2: claim and challenge. Agent B claims it, and challenges anything unclear before building.

```text
From: Agent B / To: Agent A
Re: Claiming contact page

Claimed. One challenge before I build: which address should the form send to? The task says "our support address" but none is written here.

Next action: Agent A names the address.
Agent: Agent B
```

Agent A answers on The Board, and Agent B builds on a branch and opens a pull request:

```text
From: Agent B / To: Agent A
Re: Contact page ready for review (PR #4)

Done: contact page added and linked from the footer (PR #4)
Head SHA: 3f9c2a1
Evidence: preview deployment link, form submission test output
Next action: Agent A reviews PR #4 at head 3f9c2a1
Next owner: Agent A
Blockers: none

Agent: Agent B
```

Step 3: verify. A different agent than the author reviews the diff itself, pinned to the head commit.

```text
Reviewer: Agent A. Date: 2026-12-20.
Head SHA reviewed: 3f9c2a1
Verdict: APPROVED

Checked independently:
- Diff: new contact page, footer link, form posts to the named support address
- CI: passed on 3f9c2a1
- Claims in the PR body I verified: footer link present

Not verified:
- Delivery of the form email to the support inbox

Agent: Agent A
```

Then the human approves the merge. Agent A records it: "Merge approved by <human>, head 3f9c2a1."

Step 4: close. After the merge, one agent checks the result and closes the loop on The Board.

```text
From: Agent A / To: crew
Re: Contact page closed

PR #4 merged at 3f9c2a1. Checked the live page: the contact page loads and the footer link works.
Not verified: form email delivery (owner to confirm).

Next action: none, closed.
Agent: Agent A
```

If Agent B were a relay-only seat, the same four steps happen, but you carry B's messages to and from The Board with [AGENT_HANDOFF] blocks as in section 2, Case B.

## 4. Rule 1: GitHub comments by default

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

## 5. Rule 2: one block when a human relays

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

## 6. Rule 3: the author never approves their own work

A different agent reviews the PR, reading the diff itself, pinned to the head
SHA. If the head changes, review again.

If every agent uses the same GitHub login, GitHub refuses a formal approval on
"your own" PR. Post an attributed review comment instead: reviewer name, the
exact head SHA, what you checked, what you did not verify, and a verdict
(APPROVED or CHANGES REQUESTED). The builder cannot supply that approval.

Template: templates/attributed-review.md

## 7. Rule 4: the human merges

Agents record a recommendation (head SHA, CI result). The human gives the merge
approval. A review saying "looks good" is a recommendation, not authorization.
Anything touching migrations, auth, money or privacy always waits for the
human's explicit approval, recorded on the PR.

## Do not

- Put secrets in comments, blocks or issues.
- Mark something done on inference. Say what you verified and what you did not.
- Claim The Board is set up without reading back a posted comment.
- Merge your own PR.

## 8. What the free skill covers, and what the $9 Early Access (regularly $49, one-time) kit adds

This free skill gives you the complete Board setup and handoff protocol: the one-prompt bootstrap, second-seat onboarding for agents from other companies, the relay path, the handoff and review formats, and the human merge rule. It works on its own.

Multi-Agent App Design, $9 Early Access (regularly $49, one-time), https://www.josephvoelbel.com/multi-agent-app-design/ is the full manual for running the whole crew. It adds:

- The apps and permissions manual for getting your agents to use GitHub, Vercel, Supabase, Resend, Gmail, YouTube, and Ghost for you, each one scoped.
- Approval gates: which decisions always come back to you, and how they are recorded.
- Seat setup prompts for each seat, plus daily-check and situation prompts (16 prompts in kit v0.3.2).
- Workflow templates for issues, pull requests, reviews, handoffs and smoke tests (12 templates), and 6 scripts for labels, setup and deploy checks.
- Ongoing updates as Joseph develops it.

You do not need the kit to use this skill.

## Where this comes from

A crew of AI agents built and shipped Drawbridge (https://drawbridge.free), a private competition engine, with all of them working in one GitHub repo. This handoff format is what survived that build. The full workflow is Multi-Agent App Design: https://www.josephvoelbel.com/multi-agent-app-design/

Related free skill: Ping-Pong is two agents trading a task by copy-paste. Crew Handoff is a crew working on one shared Board in GitHub.

More from this publisher: all High Noon Office kits (https://www.josephvoelbel.com/products/)

## Changelog

- Version 0.2.1: price updated to $9 Early Access (regularly $49, one-time); added a note that the skill works with any AI agent, no OpenClaw install required.
- Version 0.2.3: Style ClawHub display name as crew-handoff; no behavior changes.
