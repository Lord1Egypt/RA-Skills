---
name: adapt-skills
description: Fits a set of skills written by others to the current project - choosing which to install, collecting the facts they look up into one "Project facts" section of the project's own instructions, and settling conflicts with existing rules. Use when a skill pack has just been added, when a skill asks for something the project does not say, or when asked to adapt, trim or update skills.
---

# Adapt skills

Skills written elsewhere describe a typical project. Fit them to this one without editing them where you can, so a
later update of the pack can replace them. This work changes only the project's instructions file and which skills are
installed: do not run project commands, contact people or change settings to find an answer, unless asked.

## The work

1. **Choose.** Read each skill's description. Install those that match work this project really does; leave out the
   rest (a release skill for a project that never publishes; a Windows skill with no Windows machine).
2. **Collect the facts** in [references/project-facts.md](references/project-facts.md), which lists what these skills
   look up, where to find each and a default. Answer from the project: README, AGENTS.md or CLAUDE.md, CI configuration,
   build files, branch list, issue tracker. For skills from elsewhere, search them for "the project's" and "its
   instructions" instead.
3. **Write them down** under one heading, "Project facts", in the project's instructions file (AGENTS.md, CLAUDE.md,
   else README): one line per fact, only facts a chosen skill uses.
4. **Ask the owner only what the project cannot tell**, all at once, as numbered questions with a proposed default
   ([format](../coordinate-with-teammates/references/decision-questions.md)). Write the answers under Project facts. A
   fact nobody can supply is written as the default and marked "default".
5. **Resolve conflicts.** The project's own rule wins. When a rule and a skill disagree, follow the rule and drop the
   skill's duplicate; when two skills do one job, keep the one the project already uses. Point to a skill from the
   instructions rather than copying its text.

## Traps

- Never invent a fact. A guessed test command or branch name is worse than the stated default.
- Edit a skill only when it is wrong for the whole project (a step that cannot be done here, a name that misleads); a
  fact belongs in Project facts. How to record an edit so the pack can still be updated:
  [references/editing-a-skill.md](references/editing-a-skill.md).
- A skill that grants authority (merge, publish, delegate) grants it only as far as the project and the person allow.

## Done when

You tried one real small task with the adapted skills (one you were asked to do anyway, if there is one) and wrote
down every instruction that could not be followed: a command that does not exist, a role nobody has, an action you are
not allowed to take. Each is a missing fact (add it), a wrong skill (edit it) or a skill to drop. The task ran without
a question the instructions should have answered.

## Read more

- [references/project-facts.md](references/project-facts.md): when collecting facts.
- [references/editing-a-skill.md](references/editing-a-skill.md): when a skill itself must change, and when updating
  the pack.
