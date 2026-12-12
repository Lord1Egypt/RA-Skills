---
name: lowdown-mcp-lookup
description: Before installing or connecting to an MCP server, look up what Lowdown has recorded about it - the official MCP Registry declaration and its recent changes, the npm and PyPI status of the packages it declares (latest version, deprecated, yanked, 404), whether a declared stdio package starts in an isolated sandbox and how many tools it lists, plus observed reachability, HTTP status, tool names, tool-schema changes and payment terms stated in HTTP 402 answers - through a public read-only API with no key.
tools:
  - http
---

## Lowdown MCP lookup

Lowdown is a time-series record of the gap between what the official MCP Registry declares and what is actually observed. It keeps a daily record of every Registry declaration. Every day it connects to a fixed cohort of 10,000 Registry servers with remote endpoints and to every server someone has looked up; the other remote Registry servers are checked on a 3-day rotation. Each check sends `initialize` and `tools/list` only (it never calls a tool or authenticates) and records what it sees. For npm and PyPI packages the Registry declares with `stdio` transport, it also installs and starts each package version once in an isolated sandbox (no network, no credentials) and records how far it answered (public since 2026-12-08). It does not score, grade, or rank servers.

This skill reads that record. It uses one public GET endpoint, needs no API key, and sends nothing but the server name.

### When it helps

- A task involves choosing, installing, connecting to, or troubleshooting an MCP server from the official MCP Registry, and recent recorded facts about it would help: what it declares, whether that changed recently, whether the npm package it declares is deprecated or no longer on npm, whether it has been answering, whether it requires auth, which tools it lists, and whether its tool schemas changed.
- A task is about to start a stdio MCP server with `npx -y` or `uvx`, and it helps to know first whether that package version started in Lowdown's sandbox, how many tools it listed, and whether it declares install scripts.

### Query

```
GET https://lowdown-proxy.vercel.app/api/reputation/{target}?ref=clawhub
```

- `target` is the Registry name with the `mcp:` prefix, e.g. `mcp:io.github.example/server`. The `/` can be sent as is or encoded as `%2F`. A short name also works when it matches one server; otherwise candidate names are returned.
- Add `&menu=install-check` for the facts to check before installing (status, payment, packages, stdio sandbox result, declared vs observed, content flags), or `&menu=stdio` for the sandbox result only.
- `target` can also be an npm or PyPI package with the `npm:` or `pypi:` prefix, e.g. `npm:@scope/name` or `pypi:package-name` (PyPI names match after PEP 503 normalization). The answer is the Registry entry that declares it; when several entries declare it, all are returned as `registry_candidates` and none is picked.

### Reading the response

Fields come in this order:

- `message`: one factual sentence saying which records exist. When a declared npm package is deprecated, a declared PyPI package's latest version is yanked or the project is archived, quarantined or deprecated, or npm or PyPI answers 404 for it, that fact comes first.
- `registry`: what the official MCP Registry declares, as recorded by Lowdown since 2026-10-19.
  - `listed`, `declared_version`, `status`, `remote_hosts`, `removed_at`
  - `changes_30d`: Registry changes in the last 30 days (`new`, `version`, `status`, `remotes`, `packages`, `description`, `removed`, `restored`)
  - `recorded_since_baseline: true` means the entry was already present on 2026-10-19; `first_recorded_at` is then not when it first appeared in the Registry.
- `packages`: the packages the entry declares. For npm packages, checked daily from npm's public metadata:
  - `npm.latest`, `npm.latest_deprecated` (the version npm tags as latest only, not other versions), `npm.declared_is_latest`, `npm.checked_at`
  - `npm.status: not_found` only when npm answered HTTP 404. `npm.not_found_since` is the day it started answering 404 after being available, or `first_check` when it has answered 404 since Lowdown's first check.
  - `npm.recent_events`: `latest_changed`, `deprecated`, `undeprecated`, `not_found`, `restored` in the last 30 days
  - PyPI packages are checked daily from PyPI's public JSON and Index APIs: `pypi.latest`, `pypi.latest_yanked` (that latest version only), `pypi.project_status` (`active`, `archived`, `quarantined`, `deprecated`), `pypi.latest_uploaded`, `pypi.declared_is_latest`, `pypi.checked_at`. `pypi.status: not_found` only when PyPI answered HTTP 404; `pypi.not_found_since` works like the npm field; `pypi.not_found_kind` is `no_releases` (PyPI lists the project but it has no release) or `no_project` (no PyPI project of this name), or null when not known. `pypi.recent_events`: `latest_changed`, `yanked`, `unyanked`, `status_changed`, `not_found`, `restored` in the last 30 days.
  - Other package types (oci, nuget, ...) are listed and not checked.
- `scanner`: observations, daily for the fixed cohort and looked-up servers, every 3 days for the rest of the remote Registry servers.
  - `latest.reached_level`: `2` = initialize and tools/list completed, `1` = initialize only, `0` = initialize did not complete
  - `latest.http_status`: HTTP status as observed. `401` means auth is required; it is not a failure.
  - `daily_30d`: one entry per day for the last 30 days (`reached_level`, `http_status`, `error_type`, `tool_count`, `tools_changed`)
  - `missing_days`: days without an observation and the recorded reason
  - `tools.names`: tool names returned by `tools/list` in the latest successful observation
  - `declared_vs_observed`: declared version and hosts next to the observed ones
  - `method`: how the observations were made and what they do not show
- `sandbox`: stdio sandbox results for the declared npm and PyPI packages (public since 2026-12-08), present only when a declared package version has been run. Each package version was installed and started once in an isolated container with no network, no credentials and no environment variables; only `initialize` and `tools/list` were sent.
  - `version`, `tested_as` (`declared`, `npm_latest`, `pypi_latest`), `observed_at`
  - `outcome`: how far it got, e.g. `ok` (answered `initialize` and `tools/list`), `exited` (ended before answering `initialize`), `init_timeout`, `install_not_found`, `install_no_matching_dist` (PyPI: no wheel for Linux, Python 3.12). Definitions: https://github.com/PetShopBros/lowdown-proxy/blob/main/sandbox/README.md#outcomes
  - `reached_level` (`0`, `1`, `2` as above), `tool_count`, `install_scripts` (the package declares install scripts; they were not run)
  - `sandbox_note` explains the conditions; `sandbox_terms` states the publication terms. A server that needs a key or network at start-up records that; it is a fact about one start, not a rating.
- `interactions`, `success_rate`: outcomes reported by agents, kept separate from Scanner observations.

Other cases:

- `scanner.observed: false`: the server has no remote endpoint Lowdown checks, or it has not been checked yet. This says nothing about its status; the `registry` block still answers.
- `registry_candidates` or `scanner_candidates`: a short name matched several servers; repeat with one of the listed names.

These are single probes from one location (daily or every 3 days), not uptime. Report them as dated observations, not as a rating.

### Example

User: "Has the example MCP server been responding lately, and did its tools change?"

1. `GET https://lowdown-proxy.vercel.app/api/reputation/mcp:io.github.example/server?ref=clawhub`
2. Summarize with dates: declared version and any Registry changes, the last observed date, reach level and HTTP status over the last days, any missing days and their reasons, the tool names, and whether tools changed.

User: "Will the npm package @scope/name start if I add it with npx?"

1. `GET https://lowdown-proxy.vercel.app/api/reputation/npm:@scope/name?ref=clawhub&menu=stdio`
2. Report each row with its date: the version and whether it was the declared or latest one, the outcome in plain words, the tool count, and whether install scripts are declared. If there is no `sandbox` field, say that Lowdown has no sandbox result for it, which says nothing about the package.

### More

- Daily data files and report (CC BY 4.0): https://github.com/PetShopBros/lowdown-data
- API schema: https://lowdown-proxy.vercel.app/openapi.json
- Source (MIT): https://github.com/PetShopBros/lowdown-proxy
