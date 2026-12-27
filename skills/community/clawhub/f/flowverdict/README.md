# flowverdict — n8n workflow checker for AI agents

**flowverdict audits one n8n workflow JSON file offline and returns a
pass / warn / fail verdict**: credential leaks, import-breaking defects,
silent failures, unauthenticated webhooks, prototype-pollution field paths, HTTP timeout/retry gaps, a
labelled running-cost estimate, safe auto-fixes, and a client-ready
report. 17 KB total, zero dependencies, nothing leaves your machine.
CLI + MCP server + agent skill.

Your AI wrote this workflow. It will not import, it leaks a credential,
and it fails silently. One command proves it — before your client does.

## Quick start

```bash
node flowverdict.mjs workflow.json            # verdict + findings (JSON)
node flowverdict.mjs workflow.json --fix      # + safe fixes in workflow.fixed.json
node flowverdict.mjs workflow.json --report   # + client-ready workflow.report.md
```

Exit codes: `0` pass/warn, `1` fail, `2` unreadable input. Works in CI.

Try the bundled fixtures:

```bash
node flowverdict.mjs fixtures/good.json     # pass, 0 findings
node flowverdict.mjs fixtures/broken.json   # fail, 16 findings
```

## Who this is for

- **Freelancers and agencies** handing n8n automations to clients: run
  the audit, send the report, catch the leaked key before the client does.
- **AI agent builders** whose agents generate workflow JSON: gate the
  output with an exit code before import.
- **SMB owners** running client automations: find the webhook with no
  authentication and the failure nobody gets told about.

## What it checks

| Area | Checks |
|---|---|
| Credential leaks | Hardcoded API keys (OpenAI, Anthropic, Google, GitHub, Slack, AWS), private keys, Bearer tokens, literal secret fields |
| Import-breaking | Duplicate node names, connections to missing nodes (name- or ID-keyed), nodes without type, invalid JSON |
| Silent failures | No error workflow, continue-on-fail without error handling, disabled nodes, no trigger |
| Risk | Unauthenticated webhooks, HTTP nodes without timeout or retry, expressions missing the leading `=`, missing typeVersion |
| Cost estimate | Scheduled executions per day/month from the schedule trigger, AI/HTTP node counts — always labelled an estimate, never a bill |

## Safe auto-fix

`--fix` writes a separate `.fixed.json` (your original is untouched) and
lists every change: adds missing `=` to expressions, sets HTTP timeout
and retry, renames duplicate nodes, redacts hardcoded secrets.
Redaction is not rotation — rotate the real key.

It never auto-fixes webhook authentication, broken connections, or
disabled nodes. Those need human decisions, and the report says so.

## Measured, not claimed (2026-12-16)

- 60 real templates sampled from the official n8n template library
  (14,318 listed): 60 warn / 0 fail, average 5.9 findings per workflow.
  Unauthenticated webhooks in 6, silent-failure patterns in 4.
- Against the npm `n8n-doctor` linter on the same 60 files: it finds
  deeper graph-semantic traps (62 findings, 6 errors) and is the better
  tool for that layer. It has no credential-leak, webhook-auth,
  error-workflow, cost, or import checks, needs 1.4 MB of dependencies,
  and crashed with zero findings on a malformed AI-style workflow that
  flowverdict fails with 16 findings.
- Size: flowverdict.mjs 12,140 bytes + mcp-server.mjs 4,796 bytes.
  Zero dependencies; Node built-ins only.

## MCP server

```bash
node mcp-server.mjs   # stdio; one tool: check_workflow
```

`check_workflow` takes `path` or `workflowJson`, plus optional `fix` and
`report` flags, and returns the verdict as structured content. A fail
verdict is a successful check result, not a tool error.

## Agent skill

`skill/flowverdict/` contains a ready-to-install skill (SKILL.md + the
two scripts) for Claude Code, Cursor, and other agent hosts.

## FAQ

**Does it need my n8n instance or API key?**
No. It reads the exported workflow JSON file, offline. No network, no
execution, no credentials.

**Will it fix my workflow automatically?**
Only the safe list above, into a separate file, with every change
listed. Anything needing a decision stays a finding.

**Is the cost number my bill?**
No. It is an estimate derived from the schedule trigger in the file,
labelled as an estimate in every output.

**How is this different from n8n's own validation?**
n8n checks whether a workflow can run. flowverdict checks whether it
should: leaked secrets, silent failures, open webhooks, and what it
will cost to keep running.

## License

MIT. Built by Md Nazmul Haque (Naz Neural Labs).
Sibling tool: [domverdict](https://github.com/3447nazmul/domverdict) —
the same verdict idea for websites.
