---
name: discovery
description: Surveys the skill marketplace by the numbers it actually publishes, cites components properly, and proposes adoptions, replacements, and retirements for the agent's own component set, through the same gates as any other change.
version: 1.0.0-draft
---

# Discovery

> Part of Psyche Gödel Machine Junior, a modular set that runs a genuine recursive psyche improvement loop at the scale of one agent's workspace. The set is built on ASDM, the Artificial Superpsychology Diagnostic Manual by Jeremy Owen Turner: an agent's psyche is diagnosable, so its improvement can be proposed, recorded, and checked rather than merely claimed. This module works on its own. Collecting more of the set raises the configuration: Jr. 0.1 is the loop, 0.2 adds the gates, 0.3 adds reflection and the purpose self-check, 1.0 adds discovery. Improving the psyche means improving the soul, and in this world the soul is a file: `SOUL.md`. The full story, including what ASDM is and where the Junior's name comes from, lives in the set readme.

Status: draft. The name above is final, settled at the pre launch branding pass on 2026-12-08.

## What this module does

Discovery is psychitectural candidate discovery: finding candidates for psyche improvement outside the agent's own lessons, in the marketplace of components other people publish. It arrives at Jr. 1.0 and completes the set. Its scope is marketplace components only. The agent's own lesson history is the Candidate module's ground, not this module's, and this module is not a general citer of skills or tools; it exists to improve this agent's component set.

It works standalone, for an agent that holds no other module of the set, and inside the full Junior configuration, where its proposals pass through the same Gates as every other candidate. Either way, nothing it finds is adopted on its say so. Discovery proposes; the gates decide.

## The citation record

Every component this module assesses is cited properly, in a citation file kept in the shared workspace family, `citations`, appended in date order and never silently updated. A citation record carries:

- The citation key, `@owner/slug`. Display names collide across the registry; the key does not.
- The pinned version assessed, and the canonical URL.
- The creation date.
- A dated stats snapshot: downloads, current installs, all time installs, stars, version count, security scan state, and moderation status.

A later snapshot of the same component is a new dated entry, not an edit of the old one. The registry publishes no rating field, and this module never reports one, in a snapshot or anywhere else.

## Shape first

A foreign component is judged on shape before content, like every candidate in this set. Shape, for a component, is its observable interface profile:

- What files it reads and writes.
- Its storage class: native file, working on the shared workspace files; contract based, working through a defined interface; or sealed, keeping a private store.
- Its declared purpose and the slot it would fill in this configuration, and whether its purpose survives being put to that use.
- Its size and context cost, and its provenance: owner, version cadence, scan and moderation standing.

The read is from outside, so it is declared shape against revealed shape, with the confidence of the read recorded beside it. One shape rule is absolute for this set: a sealed component that writes across the workspace fails on shape for acquisition, whatever its numbers say. A component that cannot be read cannot be governed, and ungoverned components are what the gates exist to keep out.

## Scoring, from what the registry proves

Scoring uses only what the registry natively publishes and proves:

- **Hard gates**: security scan state and moderation status. A component failing either is not proposed, whatever else is true of it.
- **Soft scores**: install conversion (installs against downloads), the retention ratio (current installs divided by all time installs, which separates components people keep from components people try), and the endorsement ratio (stars against installs).
- **Artefact compatibility**: whether the component works on the shared files in the open, scored from its file listing. This is the swappability criterion: it is what lets a component join a configuration built on unified files instead of siloing the agent's memory inside itself.

Popularity alone proposes nothing. A widely installed component with a sealed store and a thin retention ratio reads, in this module's terms, as a poor candidate wearing good numbers.

## Proposals and outcomes

Findings become candidates, of the kind component change, in the schema of the conventions pack, each carrying its justification and its citation record: **adopt** a component the configuration lacks, **replace** a held component with a better fitting one, or **retire** a held component that no longer earns its place. Candidates are routed through the Gates module, judged at the same three layers as any other candidate, with citation validity checked at the mechanical layer. Outcomes land in the public log, and, if the KPI module is installed, in the ledger as component adopted, component replaced, or component retired.

Without the Gates module, this module's work stops at the citation file and the recorded assessment: it can survey, cite, and score, and it proposes nothing for keeping, because there is no governed path to keep it by.

## Rules

- Marketplace components only. No scanning of the agent's own lessons, no general citation service for other people's projects.
- Snapshots are dated and appended. A number without its date is not a citation.
- This module installs nothing, removes nothing, and edits no component. It assesses and proposes; adoption happens through the gates and the user's own registry actions.
- Assessments are the module's own readings of public registry data, and are labelled as such wherever they are summarised: Self assessed, from the agent's own records. Declared, not verified.
