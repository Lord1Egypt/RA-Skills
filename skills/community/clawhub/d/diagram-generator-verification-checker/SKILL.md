---
name: diagram-generator-verification-checker
description: Use when an agent has run Diagram Generator (diagram-generator by matthewyin) and its output is about to be trusted: it verifies that the saved .drawio, .mmd, or .excalidraw file matches the requested diagram type, format, and direction, that its elements and edges faithfully carry the source content, and that the JSON specification passed the skill's own quality gate. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside diagram-generator; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: diagram-generator
  subject-publisher: matthewyin
  subject-version: 1.1.7
---

# Diagram Generator Verification Checker

The diagram-generator skill turns a user's intent into a structured JSON specification and delegates file generation to the `mcp-diagram-generator` MCP server, producing Draw.io (`.drawio`), Mermaid (`.mmd`), or Excalidraw (`.excalidraw`) files. It runs an intake (diagram type, output format, layout direction, usage context), dispatches to exactly one playbook per diagram type, applies format defaults, and passes a quality gate before calling `generate_diagram`. A diagram is a claim about a system or a process drawn in boxes and arrows; a dropped element or a reversed edge reads just as confidently as a correct one. This checker inspects the saved file against the request before the picture counts as the thing it depicts.

This checker is an independent read, not a rerun of the work for its own sake.
It takes the subject's reported output as a claim, gathers the strongest
evidence the subject's own artifacts can offer, and compares the two.
Where they agree, the output can be trusted and quoted onward.
Where they disagree, the disagreement is named with its evidence, and the
output goes back for correction before it reaches anyone who would act on it.

## What the subject claims

- Supported outputs are Draw.io `.drawio`, Mermaid `.mmd` or markdown Mermaid content, and Excalidraw `.excalidraw`, written under default paths `diagrams/{format}/` unless a custom filename or output path is given.
- The workflow requires the MCP tools `mcp__mcp-diagram-generator__get_config`, `mcp__mcp-diagram-generator__generate_diagram`, and `mcp__mcp-diagram-generator__init_config` to be available before generation.
- Exactly one primary playbook is selected per diagram type, such as `references/playbook-network-topology.md`, `references/playbook-flowchart.md`, or `references/playbook-swimlane.md`.
- Format defaults are fixed by type: network topology and architecture default to Draw.io, flowcharts and sequence, class, and ER diagrams to Mermaid, swimlanes to Draw.io horizontal, and whiteboard sketches to Excalidraw.
- The JSON specification requires `elements` to be an array, IDs to be unique, and edges to be top-level elements, never inside `children`.
- The pre-generation quality gate checks format against intake, explicit `diagramType`, layout direction in coordinates, explicit geometry for complex Draw.io and Excalidraw diagrams, and valid container hierarchy.
- The response discipline is to confirm diagram type, format, direction, and output file, and to provide the saved file path without pasting the full JSON unless asked.

## Failure modes this checker watches

**Content dropped in translation.** Turning prose into a JSON specification is a compression step, and elements that were in the request can quietly fail to become elements in the spec. The rendered diagram is clean, complete-looking, and missing a component the user named.

**Edges reversed or misattached.** An edge whose source and target are swapped reverses the meaning of a flow or a dependency while keeping the picture plausible. In a network topology or an approval swimlane, a reversed arrow is a false statement about how the system works.

**Format and direction drift.** A flowchart requested for a Word document that arrives as a horizontal Draw.io file, when the defaults call for vertical Mermaid, forces the user to redo layout work and signals the intake answers were not honored. The file exists; the brief was not followed.

**Hierarchy and geometry defects.** Child coordinates are relative to the direct parent, and containers must fit child bounds plus padding. A spec that ignores this produces overlapping, clipped, or misnested elements, and network diagrams that break the environment to datacenter to zone to device nesting misstate the topology's structure.

**Edit applied to the wrong base.** For existing-file work, generating from a fresh spec instead of editing the named `.drawio` or `.excalidraw` file discards the user's prior work while claiming to revise it. The output path may even match while the content lineage does not.

**Confirmation without inspection.** The skill's own gate requires inspecting the saved file after generation. A reply that confirms type, format, and path from the request alone, without opening the file, passes rendering failures and empty outputs as finished diagrams.

**Playbook rules skipped for the diagram type.** Each playbook carries the layout and connector rules for its type, from swimlane handoff conventions to network topology nesting. A spec built from the generic schema alone, without the selected playbook, can validate structurally while violating the conventions that make that diagram type readable and correct.

## Procedure

1. Recover the intake record: diagram type, format, layout direction, usage context, and the requested filename or output path. Every later comparison is against this record.
2. Open the saved file at the reported path and confirm it exists, is non-empty, and carries the right extension and internal format markers for `.drawio`, `.mmd`, or `.excalidraw`.
3. List the elements in the file and compare them against the components named in the user's request, one by one. Every named component missing from the file is listed in the verdict.
4. List the edges and check each source and target against the relationships in the request. Flag reversed or misattached edges by element name.
5. Confirm the format and direction match the intake answers or the documented defaults for that diagram type, and note any usage-context override that was claimed.
6. For container diagrams, verify the hierarchy: children nested under the right parents, coordinates relative to the parent, and for network topology the environment, datacenter, zone, device order preserved.
7. Check the specification properties the quality gate names: unique IDs, edges at top level and not inside `children`, explicit `diagramType`, and explicit geometry for complex Draw.io or Excalidraw output.
8. For edits, diff the new file against the original and confirm the requested changes are present and unrelated content survived.
9. Confirm the agent's reply stated the type, format, direction, and saved path, and that any validation command it cites (such as `npm run test:diagrams` for server changes) was actually applicable.
10. Confirm the selected playbook for the diagram type was actually read and its named rules (nesting, connector, or lane conventions) are visibly honored in the file.
11. Refuse to pass a diagram whose saved file was not opened and compared against the request.

## Verdict form

`DIAGRAM-GENERATOR-VERIFY: PASS` or `DIAGRAM-GENERATOR-VERIFY: FAIL <mode> <evidence>` with fields: requested type, format, and direction, saved file path and format confirmed, elements expected vs found, edges checked and any reversed, hierarchy check result, and edit diff result where applicable.

## Worked example

A user asks for a swimlane diagram of an approval workflow across three departments and receives a tidy `.drawio` file. The checker lists the edges and finds the handoff between the second and third lanes drawn backwards, so the diagram shows the finance team sending the request to the team that actually sends it to finance. The verdict is `DIAGRAM-GENERATOR-VERIFY: FAIL edge-reversed handoff edge source and target swapped between lanes two and three`. The spec is corrected and regenerated, and the recheck confirms the flow direction before the file is shared.


A diagram earns trust the way any drawing of a system does: someone who was not holding the pen walks its arrows and finds they all point the way the system actually flows.

## Limits

This checker verifies the file against the request as stated; if the request itself misdescribed the system, a faithful diagram of a wrong description still passes. Visual quality judgments such as whether a layout is beautiful are outside its evidence, though overlap and clipping defects are checkable. It cannot verify diagrams the MCP server rendered through paths that left no file to inspect.


It also cannot re-render proprietary formats beyond reading their file structure and content; a full visual proofread in the native editor remains a human-scale check for high-stakes diagrams.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "diagram-generator-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
