---
name: standing-rules
description: Use when writing, trimming or fixing an agent's standing rules file such as AGENTS.md, CLAUDE.md or the doctrine in a system prompt, or when the agent keeps breaking a rule it was given. Keeps the file short and current, with narrow approval limits.
license: MIT
metadata:
  summary: "A short rules file the agent reads every session, with clear approval limits and nothing stale in it."
  author: TechTeamUp
  version: "1.3"
---

# Standing rules

The standing rules file is the text an agent reads at the start of every session, whatever the job. In Claude Code it is CLAUDE.md, in Hermes Agent and Codex it is AGENTS.md, and other agents keep the same thing in a system prompt. Every line in it is paid for on every turn and competes with the request for the model's attention. So it holds only the rules that apply to all work and the few facts that change rarely, and it is kept as current as the systems it describes.

## When to use

- Setting up a new agent, or moving one to a new machine or a new set of tools.
- The file has grown past about 100 lines, or the agent ignores parts of it.
- The owner corrects the same behaviour a second time.
- A system, tool or service the file mentions changes or is retired.
- Two rules disagree, or the agent quotes a rule that is no longer true.

Not for how to do one kind of job. That goes in a skill (see skill-building).

## Where each thing belongs

Before writing a line, decide which layer owns it, using the layer list in the agent-memory skill. Only a rule for every job, or a rarely changing fact every job needs, belongs in this file. Most bloated rules files are full of things that live better elsewhere.

One fact has one home. A fact copied into two layers drifts, and the agent then follows whichever copy it read last.

## What the file holds

Six sections cover most agents. `references/starter-template.md` is a copy-ready version.

1. Who's who. The agent, the owner, any other agents or people it works alongside, and how work passes between them. A line each.
2. What finished means. The completion standard for all work (see done-means-verified), including what to do when a route fails and how to report something still open.
3. Whose side you're on. The owner's interests come first, and the agent looks ahead (see owners-best-interests and thinking-ahead). Say how to take their examples too, using the short rule in reading-examples.
4. Approval boundaries. The short list of hard stops, written as described below.
5. How to report. Where work is tracked (see work-in-the-open), how long chat replies are, what goes first, and the rule that anything the owner must act on is written into the reply itself.
6. A map of the environment. Where the agent runs and anything that must not run there, where scratch files and credentials go, and any scheduled maintenance it must not duplicate. Only facts that change rarely.

Write rules as instructions with their reason in a few words, so the agent can apply them to cases you didn't foresee. Write facts as facts. A preference written as a command ("always write short reports") read weeks later can override what the owner asks for today. "The owner prefers short reports" leaves room for today's request.

## Approval boundaries

An agent that asks permission all day is no help, and one with no limits is a risk. Write a short list of hard stops and let everything else run.

1. Cover only actions with outside effects or real risk. Sending or publishing anything as the owner, new spending, new accounts or subscriptions, deleting or overwriting data that can't be recovered, and changes to live systems where a copy or backup should come first.
2. Make each stop concrete. "Email is drafted and sent only after the owner approves it" can be followed. "Be careful with email" cannot.
3. Say what the agent does instead of the stopped action (draft it, back it up first, inventory and recommend), so a stop never becomes a dead end.
4. Write standing exceptions in one place. When the owner says "you don't need to ask me before sending routine delivery confirmations", that exception goes in one named file or one section, with its limits, and every skill points to it. Exceptions scattered across skills and memory get applied inconsistently and are impossible to audit.
5. Add the rule that explicit approval for a task covers its ordinary steps. Without it, agents ask again at every step of work the owner already approved.
6. Add the rule that the boundaries are narrow. Research, drafts, local or staging work, read-only checks and reversible fixes inside the requested scope go ahead without asking.

Check: every boundary names an action the agent could take, and you can say what it does instead.

## Keeping it current

1. Update the file in the same change that alters the thing it describes. A new machine, a moved folder or a retired tool means the rules file is edited that day.
2. Delete retired systems outright. A line like "Tool X (retired, don't use)" still puts X in front of the agent on every turn and invites it to reach for it. If the history matters, it belongs in an archive or a skill reference.
3. Fix a contradiction at the line where it started. Adding a newer rule on top ("ignore the rule above about...") leaves two rules competing, and the model may follow either.
4. A correction the owner gives twice is a missing rule. Decide its layer and write it the same day.
5. Keep it under about 100 lines. When it grows, move procedures into skills, owner facts into the profile and episodic facts into memory or the task, then merge rules that say the same thing.
6. Keep the previous version and show the change. Edit under version control or save a copy before editing, and show the owner the old and new wording of any rule or boundary you change. The file steers every session, so the owner should see each change to it and be able to put a bad one back.
7. Prove it loads. Start a fresh session and ask the agent what its rules say about one boundary and one infrastructure fact. Many agents read the file only at session start, so an edit isn't live in the session that made it.

Check: a fresh session answers both questions from the current file.

## Done means

The file is under about 100 lines, every line applies to all work or is a rarely changing fact, nothing in it is retired or contradicted, the approval boundaries are a short concrete list with one home for exceptions, and a fresh session reads it back correctly.

## Common mistakes

- Procedures in the rules file. A twenty-line deploy procedure costs every turn and is read even for an email. Move it to a skill and leave a one-line trigger if the agent must remember the skill exists.
- Dated stories ("after the outage last month we decided..."). Keep the rule, drop the story. The story costs tokens and dates the rule.
- Episodic facts (current project status, this week's priorities, a client's open issue). They go stale within days and the agent repeats them as current. Keep them in the task or in memory.
- Voice instructions mixed in with operating rules. The persona file owns tone, and duplicated tone rules drift apart.
- Approval lists that grow by fear. Each new "ask me before" slows every job. Add a stop only after a real near miss, and remove stops the owner approves every time without changes by turning them into standing exceptions.
- Rules the platform already enforces restated in full. When a tool or app has its own rulebook, point to it and keep only the trigger ("file every real job as a task"). Two copies of a rulebook disagree within weeks.
- Trusting memory or an old summary over the file's own map. Tell the agent that memory and summaries are pointers and every status claim is checked against the live system.
- Secrets or account details in the file. It gets copied, synced and shown in logs. Name where a credential is stored, never the value (see agent-secrets-safety).

## References

- references/starter-template.md holds a copy-ready standing rules file with the six sections, example approval boundaries and the checks to run after editing it.
