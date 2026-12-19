---
name: mcporter-verification-checker
description: Use when an agent has run Mcporter (mcporter by steipete) and its output is about to be trusted: verifies that the tool called was the tool intended (server, tool name, and arguments checked against the schema from mcporter list --schema), that config and auth changes were the ones requested, and that machine-readable claims rest on --output json results. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside mcporter; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: mcporter
  subject-publisher: steipete
  subject-version: 1.0.0
---

# Mcporter Verification Checker

Mcporter is a CLI for working with MCP servers directly. It lists servers and their tool schemas with `mcporter list` and `mcporter list <server> --schema`, calls tools with `mcporter call <server.tool>` in selector, function, URL, or stdio form, manages OAuth and configuration with `mcporter auth` and `mcporter config`, runs a daemon, and generates CLIs and TypeScript types from servers. Its output is the result of live tool calls against real services: issues filed, data read, changes made. A call aimed at the wrong server, built with mistyped arguments, or summarized from a partial result can create or corrupt real records while looking like a success. This checker verifies the call against the schema and the config before the result is trusted.

Mcporter sits between the agent and live services, so its output inherits the authority of the services themselves. That makes the exact call the unit of verification: server, tool, arguments, and the response they produced, all reconstructible after the fact.

## What the subject claims

- Discovery comes first: `mcporter list` shows servers, and `mcporter list <server> --schema` shows a server's tools and their expected arguments.
- Calls take several forms: selector syntax such as `mcporter call linear.list_issues team=ENG limit:5`, function syntax, a full URL form, a stdio form with `--stdio`, and a JSON payload with `--args '{"limit":5}'`.
- Config lives at `./config/mcporter.json` by default, overridable with `--config`, and is managed through `mcporter config list|get|add|remove|import|login|logout`.
- Auth is explicit: `mcporter auth <server | url> [--reset]` performs OAuth for a server or URL.
- The subject advises: "Prefer `--output json` for machine-readable results", and codegen is available through `mcporter generate-cli`, `mcporter inspect-cli`, and `mcporter emit-ts`.

- The daemon has its own lifecycle, `mcporter daemon start|status|stop|restart`, and code generation produces inspectable artifacts through `mcporter generate-cli --server <name>` and `mcporter emit-ts <server> --mode client|types`.

- The quick start is three commands: `mcporter list`, `mcporter list <server> --schema`, and `mcporter call <server.tool> key=value`.
- Type generation is part of the surface: `mcporter emit-ts <server> --mode client|types` produces client or type definitions from a server.
- The config command family includes `import` and `login` and `logout` alongside list, get, add, and remove, so the configured server set can change in more ways than a single add.

## Failure modes this checker watches

**Call built without the schema.** Argument names and types in mcporter calls are easy to guess wrong, and many servers coerce or ignore unknown fields instead of erroring. A call invented from memory can silently query or write with defaults the agent never intended, and the returned data still looks plausible.

**Selector ambiguity across servers.** The same tool name can exist on several configured servers, and ad-hoc URL or stdio calls bypass the configured list entirely. A result attributed to the production server may have come from a test server, or from a server the agent spun up inline and never named in its report.

**Argument syntax slips.** The selector form mixes `key=value` and `key:value` in the subject's own examples, and function syntax embeds values in a quoted string. A value parsed as the wrong type, a limit read as a string, a title truncated at a quote, can change what the tool actually did while the command line still reads as intended.

**Config or auth change wider than requested.** `mcporter config add`, `import`, and `auth --reset` change which servers the agent can reach and with whose credentials. An unreported config edit means later calls in later sessions run against a different server set than the user believes is configured.

**Prose result trusted over the JSON.** Without `--output json`, results arrive as formatted text that an agent can misread, truncate, or summarize past what the server returned. Counts, IDs, and statuses quoted from a prose rendering are weaker evidence than the same fields parsed from JSON.

**Generated CLI trusted without inspection.** A CLI produced by `generate-cli` wraps a server's tools as commands. If it is used without `mcporter inspect-cli` or a schema comparison, a server that changed since generation can be called through a stale wrapper whose arguments no longer match the live tools.

## Procedure

1. Recover the exact `mcporter call` command behind the result: server, tool, argument form, and every argument value. Compare the tool and arguments against `mcporter list <server> --schema` output for that server.
2. Confirm the server named in the call is the server the task intended, and that it resolves through the active config (`mcporter config list`, noting any `--config` override). Flag any ad-hoc URL or `--stdio` call that the report did not disclose.
3. Re-run read-only calls with `--output json` and compare the fields the report quotes (IDs, counts, statuses) against the parsed JSON. A mismatch fails the result.
4. For write calls, verify the effect at the target: read the created or changed record back through a separate call and confirm its fields match the intended arguments.
5. Diff the config before and after the run where config or auth commands appear. Every `config add`, `remove`, `import`, or `auth` action must correspond to something the user asked for.
6. Check daemon state with `mcporter daemon status` when calls behaved inconsistently, and confirm the report did not attribute a daemon failure to the target server.
7. Refuse to pass a result whose originating call cannot be reconstructed exactly.

8. If the result came through a generated CLI, inspect it with `mcporter inspect-cli` and confirm its commands still map to the live server's current schema before passing the result.

9. For function syntax calls, re-read the quoted string character by character against the intended values; quoting is where titles and filters most often change meaning.
10. Confirm the response's server identity where the output carries it, and treat a result with no identifiable origin server as unverified.
11. Record the exact call in the report, so a later reader can replay the read-only version and compare.

## Verdict form

`MCPORTER-VERIFY: PASS` or `MCPORTER-VERIFY: FAIL <mode> <evidence>` with fields: server and tool called, arguments match schema (yes/no), result re-read as JSON (yes/no), write effect read back (yes/no or n/a), config changes all requested (yes/no).

## Worked example

An example run: an agent reports it filed an issue with `mcporter call "linear.create_issue(title: "Bug")"` and quotes a confirmation. The checker compares against `mcporter list linear --schema` and finds the tool requires a `teamId` argument the call never supplied, and re-running the lookup as JSON shows no new issue on the intended team; the call created it on the server's default team instead. The checker issues FAIL call-built-without-schema, evidence: missing required argument in the schema and the read-back located the issue on the wrong team. The report is corrected and the issue moved before anyone acts on the link. The agent reissues the call with the required argument, reads the created issue back as JSON, and only then reports it.

The corrected report quotes the issue ID and team from the JSON read-back, and the exact call is recorded so the result can be replayed.

## Limits

This checker verifies calls against schemas, config, and read-backs. It cannot judge whether calling the tool was a good idea, cannot see servers reached outside mcporter in the same task, and cannot guarantee a server implemented its own tool correctly; it can only show the call and the response agree. It also cannot vouch for data a server returned that was already wrong at the source; agreement between the call, the schema, and the response is what this checker establishes, nothing more.

Schemas describe shape, not meaning: an argument can be validly typed and still be the wrong team, project, or account. The read-back step is what catches those, and where a tool offers no read path, this checker says so rather than passing the write on faith.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "mcporter-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
