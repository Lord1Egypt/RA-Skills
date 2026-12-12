# CLI cheatsheet — DCC-MCP gateway

Default profile: `local`. Remote gateways are selected with
`dccmcp gateway set <name>` or one-off `--gateway <name>`.
Local calls use direct MCP for compatibility unless `--require-gateway` (or
`DCC_MCP_CLI_REQUIRE_GATEWAY=true`) is set. Add a stable
`--agent-session-id <task-id>` whenever Gateway stats are required evidence.

Primary tool: `dccmcp` — the CLI is the **default path for every
shell-capable AI agent**. Native MCP is the fallback for MCP-only clients or an
explicit user choice.

## CLI setup

Install the independent [official DCC-MCP CLI](https://github.com/dcc-mcp/dcc-mcp-cli#install)
after the user authorizes setup. Use the applicable operating system installer
or the package manager that owns an existing installation. The CLI release
provides the installer and verifies the binary against its release manifest.

For standalone installations before 0.23.2, use the official installer with
the existing CLI directory. On Linux, this also recovers 0.23.0 and 0.23.1 if
the binary lost its execute bit. On standalone 0.23.2 and later, use
`dccmcp update check` to inspect available releases and `dccmcp update` after
the operator authorizes upgrading. The next operational launch applies the
verified update. Update Server and DCC-CUA through their separate releases.

Once the CLI is available, run `dccmcp list` and use `dccmcp doctor` for
readiness errors.

## Discovery and health

| Command | Purpose |
|---------|---------|
| `dccmcp dcc-types` | List adapter-backed DCC identifiers from the resolved catalog without starting a gateway |
| `dccmcp dcc-types --offline` | Use a valid local catalog cache or the bundled release snapshot |
| `dccmcp dcc-types --catalog path/to/catalog.yml` | Inspect a studio or test catalog through the same typed contract |
| `dccmcp list` | Ensure the local loopback gateway, then list local DCC instances from the FileRegistry |
| `dccmcp doctor` | Report profile, registry, local inventory, direct-control readiness counts, gateway daemon status, and server binary diagnostics without launching services |
| `dccmcp search --query "create sphere" --dcc-type maya --limit 20` | Search local instances directly through MCP in the `local` profile; this form remains compatible with released CLI builds |
| `dccmcp search --require-gateway --query "create sphere" --dcc-type maya --limit 20` | Fail closed unless the local gateway serves the control request; use this route for measured workflows |
| `dccmcp list --gateway pcA` | List DCC instances through a named remote gateway profile |
| `dccmcp health` | Check gateway liveness; CLI auto-starts loopback gateway targets |
| `dccmcp gateway register https://host:19293 --name pcA` | Persist a named remote gateway profile |
| `dccmcp gateway list` | Inspect configured remote profiles and the active selection |
| `dccmcp gateway set pcA` / `dccmcp gateway set local` | Switch active gateway profile |
| `dccmcp gateway daemon start` | Start the explicit local machine-wide daemon; default idle timeout is `0`, so it stays alive with no DCC backend |
| `dccmcp gateway daemon restart` | Stop the pidfile-tracked daemon, then start it again with the same persistent default |
| `dccmcp gateway daemon stop` | Stop the pidfile-tracked local daemon |
| `dccmcp gateway daemon status` | Explicit local daemon lifecycle check with registry dir, PID file, health URL, and CLI version |
| `dccmcp components status dcc-buddy` | Check installed `dcc-buddy-daemon` / `dcc-buddy` companion component status (parallel to `dcc-cua`) |
| `dccmcp components ensure dcc-buddy` | Install or repair `dcc-buddy-daemon` on demand (consent-gated; connects gateway/CLI/adapters to **DCC Buddy**) |
| `dcc-buddy daemon [--skin voxy]` | Start `dcc-buddy-daemon` on interactive desktops (check `dcc-buddy --help` before using `ensure`/`--guardian`, which are not in released `v0.2.2`) |
| `dcc-buddy status --json` | Query the running `dcc-buddy-daemon` Protocol v2 state (`\\.\pipe\dcc-buddy-v1` / `~/.dcc-mcp/buddy.sock`; `< 2 ns` no-op on producers when absent or `DCC_BUDDY_DISABLE=1`) |
| `dccmcp list --pretty` | Human-readable JSON |

## Continuation identity

On a continuation, `dccmcp list` identifies registered routes, not process
liveness. Preserve the exact prior instance and document/scene, then run
`dccmcp doctor` if the row is absent or not ready. A zero `live_instances` count
does not prove the GUI application is closed. If the original task had an
authorized DCC-CUA process/document, use bounded metadata discovery and reattach
that exact target instead of launching a replacement.

Stats and UI Control session IDs are logical workflow/control identifiers. They
are not OS process IDs and cannot stand in for an instance, PID, HWND, or
document identity. Never synthesize a value or substitute one identifier for
another. A new instance/document is valid when the user explicitly requests an
independent new task or agrees after the original target is proven
unrecoverable. See [continuation identity](CONTINUATION.md).

## Capability workflow

| Command | Purpose |
|---------|---------|
| `dccmcp search --query "create sphere" --dcc-type maya --limit 20` | Find tools with a natural-language phrase |
| `dccmcp describe <slug>` | Inspect schema |
| `dccmcp call <slug> --require-gateway --agent-session-id task-42 --json '{"radius":2}'` | Invoke one tool through the measured gateway route with a stable task-scoped stats identifier |
| `dccmcp call <slug> --require-gateway --agent-session-id task-42 --json '{"radius":2}' --meta-json '{"lease_owner":"workflow-42"}'` | Invoke a measured tool call on an instance leased by this workflow |
| `dccmcp call <slug> --require-gateway --wait --wait-timeout-secs 600 --json '{}'` | Wait inside the CLI for an asynchronous job instead of spending agent calls on status polling |

`dcc-types` reports the release catalog, not running instances. Entries include
their canonical `dcc_type`, adapters, version/source data when available, and
`catalog_install_available`. Unknown/custom DCC identifiers remain valid at the
core boundary even when no catalog install plan exists.

The targeted `dcc-types --dcc-type <dcc>` form also reads the local
FileRegistry and returns the versioned zero-instance decision. A zero
`live_instances` count proves only that no matching live local row was found;
package state, project bootstrap, custom-fork compatibility, and real-host
effects remain independent. Follow its read-only `next_action` exactly. A
custom catalog is not labeled as the released public catalog, and its
installation URL is not copied into the public decision.

### Result views (pending Core release)

The CLI result-view change is not available in every installed release. Check
`dccmcp --help` before using `--raw-result`, `--select` or
`--show-maintenance`; do not install or update a CLI without authorization.

On builds with these flags, `call` prints structured results once by omitting
only unannotated JSON text blocks equal to `result.structuredContent`. Distinct
text, media, errors and artifact references remain. Use `--raw-result` for a
legacy consumer that needs the text mirror. MCP wire and SDK results retain
both compatibility representations: prefer `structuredContent`, with text
decoding only as a fallback. Do not save both as separate copies.

Use `--output json` for programs or `--output toon` for agents. Both use the
same result view. Repeat `--select /result/structuredContent/context/result`
or another RFC 6901 pointer to query fields or artifact references. Output has
a `selected` map keyed by the pointers; absent fields are null. Keep stdout
and stderr separate and check the exit code even when selecting fields.
Call/list/search/describe maintenance metadata is opt-in through
`--show-maintenance`; `--quiet` aliases `--no-update-maintenance`.

Keep run/checkpoint/acceptance records and original errors. Refer to an
existing metrics artifact instead of copying its payload into each response.
Do not infer failed acceptance from an unevaluated default false: retain the
original field plus any explicit `not_evaluated`, `pass` or `fail` state.
CLI projection does not establish fresh native acceptance or change a
physical result. Adapter/caller save policy remains adapter-owned.

### Publish DCC FileRefs for review

On Gateways with review publications, select the Gateway endpoint with
`dccmcp --base-url <gateway-origin>` for search, describe and call. Search
for `artefact_publication__publish` with `--dcc-type gateway`. Describe the
returned slug, then call it with a title, `project_id`, `job_id`, and a
`files` object keyed by relative attachment names. Pass the FileRef from
the tool result. Include its producing `instance_id` for a raw
`artefact://sha256/…` URI, or use the qualified URI from Gateway
`resources/list`. The producer must serve artefact resources during import.
For a standalone producer, enable this with
`dcc-mcp-server serve --enable-artefact-resources` and the tool's registry directory.

Give reviewers `version_url` for sign-off or `url` to follow the current
head. For another revision, pass the same review `id` and its
`expected_version`. After a conflict, read the head before revising.
Discover `artefact_publication__list` to find current reviews by
`project_id`, versions produced by `job_id`, or the history of an `id`.
Use `artefact_publication__read` with `id` and `version` to reopen an
exact manifest after the producing DCC exits. The browser library is at
`/reviews/` on the same Gateway.

### Job strategy and recovery

Read `metadata.dcc.jobStrategy` from `search` or `describe`; do not infer it
from prompt length:

- absent or `monolithic` is one indivisible host call and is suitable only for
  expected-short work.
- `chunked` advances bounded adapter-authored steps on host event-loop ticks.
  Call it once, preserve the returned core `job_id`, and poll status.
- `isolated` returns an adapter operation ID with a typed status tool. Use it
  for long native work that must remain queryable after adapter restart.

Never split arbitrary Python or native DCC code. Automatic selection means
choosing among tools whose authors declared these contracts.

A transport timeout does not prove cancellation or failure. Preserve every
known operation ID, do not replay the mutation, and re-run `list` with bounded
backoff. A live-owned `unreachable` registry row is recoverable and must not be
treated as deletion. When the same instance becomes ready, query the core job.
For an `isolated` operation, rediscover its typed status tool and query the
operation ID even after adapter restart.

`call --wait` keeps polling the same job across transient gateway connection,
404, 429, 502, 503, and 504 failures until the total wait timeout. It emits
`control_plane_reconnecting` and adds `wait_recovery` after recovery; neither
path resubmits work. A 410 lifecycle response becomes
`tracking_status=owner_exited`. Read `previous_status`, `retryable`, and
`recommended_next_action` instead of treating every missing route as 503.

Async responses identify the wrapper as `core_job_id` with
`job_id_owner=core`; legacy `job_id` is the same Core ID. A direct or terminal
Core call may expose a second `adapter_job_id`. `call --wait` resolves the Core
wrapper and automatically follows `adapter_job.poll` on the same instance when
the declared status tool is synchronous, read-only, idempotent, and declares a
string `job_id` as its only required input. Every other input must be optional
and safe when omitted. Never pass an adapter ID to `jobs_get_status`, and do not assume
Core parent cancellation propagates to it. Missing/unsafe poll metadata,
non-canonical status, or a different returned ID fails closed without replay;
inspect `wait` and `tracking_status` instead of treating the launch as terminal.

If owner death or remote TTL expiry removes the row, wait for an explicitly
authorized DCC restart, then use the replacement instance and fresh
`search`/`describe` results. Old instance IDs, slugs, direct URLs, and core jobs
must not be reused; active core jobs become `interrupted`. Never silently replay
a non-idempotent mutation.

## Post-task evidence

After acceptance, query only the task scope:

```bash
dccmcp stats --range 24h --dcc-type maya --session-id task-42
```

Read `stats_coverage` before the aggregate. Gateway stats exclude
`local_mcp_direct`; `configured_route_recorded=false` means the configured
single-call route was not measurable. A `total_calls` value of `0` means there is no
telemetry evidence, not that no calls occurred. Feed the JSON
plus bounded task and validation summaries to the `review_skill_improvement`
prompt in `dcc-mcp-skills-creator`; do not include raw prompts, secrets, private
paths, or full tool payloads.

## Failure findings and public-safe bundles

```bash
dccmcp feedback route finding.json --json
dccmcp feedback bundle reviewed-finding.json --json
dccmcp feedback bundle reviewed-finding.json \
  --install-report install-report.json --json
dccmcp feedback bundle reviewed-finding.json \
  --dcc-pid 4321 --log-dir /safe/log/root --host-error-lines 50 --json
dccmcp feedback file reviewed-finding.json --json
# Only after reviewing the plan and receiving explicit user authorization,
# execute the returned next_step.argv exactly.
```

`route` resolves exact ownership without a Gateway. `bundle` also avoids
Gateway auto-start, but uses an already reachable endpoint for the stable
public-safe issue report when the Finding has a request id. Run it only after
human review has set `redaction_status.mode=public-safe` and every exclusion
flag to true. The host-error source is one exact regular file, capped at 256
KiB and at most 200 requested records; raw messages, tracebacks, metadata,
paths, tokens, and PID are excluded. When `install --execute --json` produced a
terminal report, save that single stdout object and pass it with
`--install-report`. The bundle accepts only a regular non-symlink file up to
256 KiB whose DCC/core/adapter identity matches the Finding, then projects only
public-safe Install SOP v1 fields. Invalid or mismatched input fails closed.
The raw report is validated against the published Draft 2020-12 schema first,
including mutually exclusive `command`/`file_edit` next steps. Public output
redacts sensitive option/value pairs, relative and absolute paths, and all URL
schemes; it omits `file_edit.content` and the input report path.
Treat `unavailable` components and `complete=false` as incomplete evidence.
Keep raw issue reports and host logs local, and never infer permission to create
or attach to an external issue. A
failed `DccServerBase.start()` is available through `feedback list`/`export` as
a `needs-review` startup Finding without a request id; review and redact its
exception-derived observed text before using `route`, `bundle`, or `file`.
`file` is read-only unless `--yes` is paired with exactly one explicit decision
and the complete authorization binding from the plan. It searches the routed
repository by fingerprint before title keywords. The replay binds the canonical
Finding path, canonical catalog path or exact bundled-catalog sentinel, Finding
content SHA-256, fingerprint, repository, and catalog SHA-256, then rechecks
that binding and the exact match immediately before a write. Every `gh` call is
pinned to `github.com`, limited to 30 seconds, and started in an owned process
tree; a timeout terminates and reaps the full tree under bounded pipe cleanup.
Issue/comment bodies above 65,536 Unicode scalar values are rejected before
tracker I/O. Exact conflicts, drift, closed issues, tracker errors, and
ambiguous candidates stop the command. Never auto-select keyword-only results,
reconstruct the replay argv, or add `--yes` without user authorization.

## Install and marketplace

| Command | Purpose |
|---------|---------|
| `dccmcp install --dcc-type maya` | Build an auditable adapter install plan with a catalog-pinned wheel URL, version, SHA-256, and machine-readable `next_steps` |
| `dccmcp install --dcc-type maya --python "<mayapy>" --execute` | Execute the verified wheel after consent; roll back on failure and verify the installed package version |
| `dccmcp install --dcc-type maya --dcc-path "<maya-executable>"` | Supply a non-standard DCC executable/application path when the host is not found automatically |
| `dccmcp marketplace search --query "maya rigging" --limit 20` | Find installable Skill packages with released and current CLI builds |
| `dccmcp marketplace inspect <package_name>` | Inspect the selected skill package metadata before installing |
| `dccmcp marketplace install <package_name> --dcc maya --reload` | Install an exact package ID and ask running Maya adapters to re-scan skill paths |
| `dccmcp marketplace install <package_name> --target game:the-bazaar` | Install a typed CUA Profile for a generic application target; no DCC reload is requested |
| `dccmcp reload-skills --dcc-type maya` | Ask running Maya adapters to re-scan installed skill paths |
| `dccmcp marketplace update <package_name> --dcc maya` | Update an installed skill package from the catalog |
| `dccmcp marketplace add-repo <repo> --commit <40-hex-oid> --dcc maya` | Install a direct repository source only at the reviewed immutable commit; `--list` may omit the commit |
| `dccmcp marketplace uninstall <package_name> --reload` | Remove an installed skill package; infer its DCC when it is installed for one DCC and refresh the adapter |

After adapter package install, follow the plan's `next_steps`: read the
adapter-maintained `install.md` when `read-install-instructions` is present,
start or enable the DCC host plugin, run `doctor`, and confirm the sidecar
self-registered with `dccmcp list`.
If `install_policy.auto_install_enabled=false`, stop and show
`install_policy.prompt`; the studio pipeline owns adapter deployment.
`list` keeps live diagnostic rows visible; `search`, `describe`, `load-skill`,
`call`, and `reload-skills` only route to rows ready for local CLI control. A
per-DCC sidecar row is routable once `direct_control.ready=true`; if a row is
booting or `dispatch_status=unavailable`, inspect
`direct_control.diagnostics.failure_stage`, `failure_reason`, `host_rpc_*`, and
any log paths, then run `wait-ready` or `doctor` before calling tools.
Marketplace search and inspect do not require a live DCC instance. Always query
the CLI before recommending a marketplace Skill. If the first query is empty,
retry once with fewer capability words or without the DCC filter; never invent
a package name. Inspect unfamiliar packages before a consent-gated mutation;
an exact known ID can be installed directly, and `--dcc` can be omitted for a
single-DCC package. Prefer install `--reload`; after updates or installs without
that flag, run `reload-skills`, then use `load-skill` if needed.

## Example: inventory

```bash
# CLI (primary)
dccmcp list
dccmcp health

```

## Example: search

```bash
# CLI (primary)
dccmcp search --query "create sphere" --dcc-type maya --limit 10

```

## Example: describe

```bash
# CLI (primary)
dccmcp describe maya.a1b2c3d4.maya_primitives__create_sphere

```

## Example: call

```bash
# CLI (primary)
dccmcp call maya.a1b2c3d4.maya_primitives__create_sphere \
  --require-gateway \
  --agent-session-id task-42 \
  --json '{"radius":2.0}'

```

## Slug rules

- Slugs are returned by `search`; local and remote modes use the same
  `dcc.instance.tool` shape.
- Do not invent slugs from DCC names or tool names.
- Re-run `list` and `search` after a DCC restart.

## Common errors

| Symptom | Action |
|---------|--------|
| CLI not found | Follow the [official CLI setup](#cli-setup) after user approval |
| Gateway health fails | Run `dccmcp doctor` and inspect the CLI JSON/stderr. Agent-control and endpoint/admin/update commands auto-ensure only loopback gateway targets. For remote profiles or `--base-url`, auto-start is not possible. Ask before installing adapters or launching GUI DCC apps |
| `gateway_stats_recorded=false` | The call used compatibility direct MCP. If stats are required, repeat the workflow with `--require-gateway --agent-session-id <task-id>`; do not infer from the partial stats count |
| `--agent-session-id` conflicts with `--meta-json` | Keep one exact task ID. `--agent-session-id` owns `_meta.agent_context.session_id`; UI Control's argument-level `session_id` is a different scoped UI session |
| `total == 0` | For a continuation, diagnose and reattach the authorized target. For a new task, start or enable a DCC adapter, then re-run `dccmcp list` |
| Listed row is booting or `dispatch_status=unavailable` | Read `direct_control.recommended_next_action` and `direct_control.diagnostics`, then run `dccmcp wait-ready --dcc-type <dcc> --instance-id <id>` or `dccmcp doctor`; do not call tools until `direct_control.ready=true` |
| `unknown-slug` | Re-run `search`; the instance may have restarted |
| `instance-offline` | Read `previous_status`: `never-registered` is 404, temporary unroutability is 503, and `exited` / `host-died` / `heartbeat-timeout` is 410. Preserve any job ID and never replay a mutation blindly |
| `invalid-params` | Fix the JSON object per `describe` output |
| `instance-leased` / `lease-owner-mismatch` | Pass the exact workflow owner with `--meta-json`, or select another instance; do not guess another owner's value |
