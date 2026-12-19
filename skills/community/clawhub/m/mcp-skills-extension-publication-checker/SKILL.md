---
name: mcp-skills-extension-publication-checker
description: Use when an MCP server publishes Agent Skills through the Skills extension (SEP-2640, MCP Python SDK 2.4) and the published set is about to be trusted, shipped, or relied on by clients: verifies the published skill set is complete and self-consistent, every listed file present, every served file's size and SHA-256 digest matching the server-published values, and each SKILL.md well-formed. Verification only; it does not publish skills.
version: 1.0.0
license: MIT-0
compatibility: Requires the server's published skill listing (names, files, sizes, SHA-256 digests) and read access to the served skill files, through the Skills client extension or an equivalent capture. No writes, no credentials.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: SEP-2640 Skills extension publication integrity
  news-keyed: MCP Python SDK v2.4.0 release, 2026-12-18
---

# MCP Skills Extension Publication Checker

The Skills extension (SEP-2640) lets an MCP server publish Agent Skills alongside its tools, and the Python SDK 2.4 client checks each file it downloads against the size and SHA-256 digest the server published. That check is the protocol growing a conscience: a skill is instructions an agent will follow, so a skill file that differs from what the server declared is not a cosmetic problem, it is different instructions than the ones that were vouched for. This checker performs the publication-side audit the client-side check assumes someone did: is the published set complete, is it self-consistent, and does what the server serves match what the server declared?

## What a Skills publication claims

- A set of skills, each with a name and description a client can list before reading anything.
- For each skill, a set of files, the SKILL.md and whatever it references.
- For each file, a published size and a published SHA-256 digest, the values the client will verify downloads against.
- Implicitly, that the digest was computed over the file the server actually serves, from the directory the server was pointed at, at the version the operator believes is live.

## Failure modes this checker watches

### The digest of a different file
The manifest was generated from a staging copy, an editor's unsaved buffer, or a tree with different line endings than the served tree, so every digest is honestly computed and honestly wrong. Clients fail verification on a publication the operator believes is healthy. Line-ending drift between the tree that was digested and the tree that is served is the classic form of this failure.

### The listed file that is not there
The listing names a file the server cannot serve: a reference renamed, a resource left out of the deployed directory, a path that resolves on the author's machine and nowhere else. The skill lists cleanly and breaks at read time, in the client's hands.

### The served file that is not listed
A file reachable in the skill directory but absent from the published set. It carries no digest, so no client check covers it, and instructions can ride in through a file nobody vouched for.

### The malformed SKILL.md
Frontmatter that does not parse, a name or description missing or mismatched with the listing, a body that references files the set does not contain. The skill passes a digest check byte for byte and still cannot do the job it describes.

### The stale publication
The directory on disk moved on (a skill edited, a file added) while the server still publishes the earlier listing and digests. Everything verifies, against a version of the skill the operator no longer intends to teach.

## Procedure

1. Capture the published listing exactly as a client sees it: skill names, descriptions, file lists, and for each file its published size and SHA-256 digest.
2. Read every listed file through the same path a client uses. For each: confirm it is served at all, compute its size and SHA-256 over the served bytes, and compare against the published values byte for byte.
3. Walk the served skill directories for files no listing names, and walk each SKILL.md for references to files the set does not contain.
4. Parse each SKILL.md: frontmatter well-formed, name and description present and matching the listing, body coherent with the files shipped beside it.
5. Compare the published set against the operator's source directory of record. Any difference in either direction is reported as staleness, with the differing files named.

## Verdict form

`SKILLS-PUBLICATION: PASS` or `SKILLS-PUBLICATION: FAIL <mode> skill=<name> file=<path> published=<size/sha256> served=<size/sha256>` or `SKILLS-PUBLICATION: UNVERIFIABLE <missing input>`.

## Worked example

A server publishes three skills. Listing and downloads agree on two. The third skill's SKILL.md digest mismatches: the published digest recomputes exactly when the served file's CRLF line endings are converted to LF, which identifies the cause in one step: the manifest was generated from a checkout with different line endings than the deployed tree. The publication is regenerated from the served bytes, the digests land, and the finding is recorded as a digest-of-a-different-file failure, not as client flakiness, which is what three days of download errors had been attributed to before the check ran.

## Limits

- The checker verifies that served bytes match published digests and that the set is complete and well-formed. It does not judge whether a skill's instructions are good, safe, or worth following; integrity is the floor, not the ceiling.
- The Skills extension is beta in SDK 2.4 and its API is provisional. The checker audits a publication as served today; a later SDK minor release may change the listing format, and the checker's capture step names the format it read.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "mcp-skills-extension-publication-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
