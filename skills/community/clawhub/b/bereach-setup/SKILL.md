---
name: bereach-setup
description: "Connects BeReach to Claude, installs the skills and clears old memory rules that fight them. Use at first setup, when a BeReach tool does not answer, or when drafts keep ignoring corrections."
---

# BeReach setup

Not a step of the outreach: when `bereach_status` answers, go straight to linkedin-outreach-method. Use
this only for one of the three cases below. Menu names change: if the app shows another label, follow
the app.

## 1. A BeReach tool does not answer

- No BeReach tool at all: fetch https://bereach.ai/llms.txt and follow its setup for where Claude runs (a
  hosted Claude or ChatGPT: the user adds the connector; Claude Code, Codex, Cursor: Claude adds it and
  hands over the sign-in link). No other steps. It cannot be fetched: give the user this line to paste in
  a new chat: `set up bereach - https://bereach.ai/llms.txt`.
- A plan is required: give the link the reply names; with no link, the free trial at
  https://chat.bereach.ai/onboarding?funnel=people_search&from=landing. Signing in again does not fix it.
- LinkedIn is not connected: the link the refusal carries, else https://chat.bereach.ai/connect/linkedin.
  Ask for it at the first exchange: people who connect on day one come back far more often. Searching and
  writing go on meanwhile.

## 2. A skill is missing

The loop needs linkedin-outreach-method and linkedin-messages. The pack installs all six at once; use one
path only:

- Claude Code: `npx skills add bereach-ai/linkedin-prospecting-skills -g -y`
- Claude app: Customize > Plugins > Add > Add marketplace, paste `bereach-ai/linkedin-prospecting-skills`
- Only install skills from a source the user trusts.

## 3. Drafts keep ignoring the skills or the user's corrections

Old rules about tone, length or who to reach, kept in Claude's memory or instructions, override the skills
without saying so.

1. Read what is visible: every such rule in context (memory, profile and project instructions), and each
   BeReach entry (`bereach_memory_list`, `fullContent: true`). What Claude cannot see, the user pastes:
   Settings > Your Claude > Manage (memory) and Instructions.
2. List only the rules that contradict linkedin-messages or the saved voice, each with one verdict: delete,
   or move to its one home. Homes: how they write is the `playbook` (linkedin-voice); what they sell and the
   persona cards are `offering`; who to reach is the searches (`bereach_find_people`), never a memory.
3. One answer from the user settles the list. Nothing is deleted before it.
4. Then: a BeReach entry is removed with `bereach_memory_save`, its type and scope, `remove: true`; never
   remove the only playbook before its replacement is saved. `offering` and `user-profile` replace the whole
   entry on a save: read in full, merge, save. Memory topics and instructions are deleted by the user on
   screen; deleting old chats does not delete what they taught.

This never holds up the outreach: the invitations and the messages go on while it is sorted.
