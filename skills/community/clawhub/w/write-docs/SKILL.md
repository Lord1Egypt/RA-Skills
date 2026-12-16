---
name: write-docs
description: Writes and restructures a project's documentation (README, docs pages, setup and runbook pages, agent instruction files such as AGENTS.md or CLAUDE.md) so a newcomer understands it, each fact has one home and nothing private reaches a public repository. Use when creating, changing, splitting or checking any doc, documenting a service, script or folder, or before a repository goes public.
---

# Write docs

Good docs answer: what is this, where is it, how do I run it, how do I change it, how do I get it back when it breaks,
and why was it built this way. Link the file or function instead of narrating code line by line; that goes stale.
The project's existing layout wins over the defaults below.

## Shape

- **README.md:** the project page, up to about 150 lines: what it is, where it lives, how it runs, how to change it,
  how to recover it, decisions and why, owner, links to topic files.
- **docs/<topic>.md:** one subject per file, named for it. Split a README past about 150 lines or a topic file past
  about 400; merge files under about 50.
- **Agent instruction file:** short, because it is read on every turn. What the project is, "read the README first",
  the rules never to break, the owner, and a "Project facts" section with the answers other skills look up (test
  command, target branch, who approves, where decisions are kept). Never a copy of the README. In a repository with
  several folders, a few lines per folder.

## Rules

- **One fact, one home.** Elsewhere, link. Two copies that disagree are the worst doc mistake.
- **Current state only.** History goes to version control or a changelog; keep the decision and its reason.
- **Update the doc in the change that alters what it describes.**
- **Never in a doc:** passwords, keys, tokens, private details about a person.
- **Read it as a newcomer on a phone.** Open with one or two sentences saying what it is, in words a stranger knows,
  with supported systems, version and maturity (for example alpha). Every "below", "here" and "this" points at
  something already named. Every command says what it does and where to run it. Define each term where it first
  appears. Drop "just", "simply", "obviously".

## Traps

- After fixing one unclear phrase, search all the docs for the same phrase.
- A public repository's history is public: check every commit, not only the tree
  ([references/public-checklist.md](references/public-checklist.md)). No machine or host names, addresses, ports,
  paths, personal names, accounts or email addresses (commit author lines and trailers included), no quotes from
  private conversations. State decisions in neutral words.

## Done when

A newcomer can follow it, every link resolves, each fact appears once, and the public checklist is clean.

## Read more

- [references/public-checklist.md](references/public-checklist.md): before a repository goes public, and on every commit.
- [references/restructuring.md](references/restructuring.md): when splitting, merging or moving docs.

## Credit

The newcomer-reading rules are adapted from the charles-eli14 skill in charles-skills by Charles Liu (MIT). See
NOTICE.md.
