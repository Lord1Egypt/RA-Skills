# Repo-Based Component Audit (Plugins, Memory Providers, MCP Servers)

For a GitHub repo whose code runs inside or has access to the agent runtime (Hermes plugin, memory provider, MCP server, docker stack). The four passes still run in the same order; the mechanics below replace the registry-specific ones — there is no registry copy to compare against, so the CLONE is the integrity baseline (record the HEAD commit hash immediately; it is both the audit baseline and the install target).

## Phase 1 — Provenance (git, not registry)
- Shallow clone to scratch (`git clone --depth 50`); note HEAD hash, tags (`git tag -l`), commit recency, contributor count, and a committed LICENSE file (not just a badge in the README).
- Tracked secrets: `git ls-files | grep -E '(^|/)\.env$'` must come back empty; eyeball `.env.example` for real-looking key material (long tokens, provider prefixes) — a placeholder is fine, a live key is a fail.
- Tag-to-HEAD delta: fetch the tag (`git fetch --depth 100 origin refs/tags/<tag>:refs/tags/<tag>`), then `git log --oneline <tag>..HEAD`. If the delta contains security fixes, the tag is the WEAKER choice — install from the audited HEAD commit, never from the moving branch.

## Phase 2 — Security (read in this order)
1. **Entry scripts** — everything the one-liner runs (quickstart/install). Read fully; `set -eu`, loopback binds, and explicit dependency checks are the good shape.
2. **The code that lands inside the runtime** — for a plugin, find the installer command (e.g. an `install-hermes` handler) and read exactly which files it copies, then read those files fully. The manifest is not the component.
3. **External network surface of the code**: `grep -rhoE "https?://[a-zA-Z0-9./_-]+" src/ config/ scripts/ | sort | uniq -c | sort -rn` — classify EVERY hit: local/loopback, container-internal, opt-in behind a user-provided key, on-demand (explicit command), or undeclared. Undeclared + data-bearing = fail. Doc examples in READMEs count as disclosed.
4. **Dynamic execution in the runtime-resident code**: `eval`, `exec`, `subprocess`, `os.system`, base64-blob-fed interpreters. A stdlib-HTTP-client-only implementation is the good shape.
5. **Installer write scope**: where do the install commands write? A global dir visible to every profile (e.g. `$HERMES_HOME/plugins/`) vs profile-scoped — the user must know the blast radius before wiring anything in.
6. **Data flow by design**: enumerate what conversation data the component ingests (turn sync, memory mirroring, bootstrap import) and where it is embedded/stored BY DEFAULT. Verify the default embedder is local, not a hosted provider — a hosted default is external data flow.
- Bootstrap imports that read the agent's home (sessions, memory, skills, cron): run them in DRY-RUN mode and present a manifest (counts by source) before anything is accepted. This is the user-approval gate, not a technical step.

## Phase 3 — Portability (live machine, not README)
- Verify prerequisites against the live system (container runtime, WSL state, listening ports, python version). The README's requirement list is a claim, not a fact — a "requires X" you can confirm or kill in one probe.
- Resolve the repo's DEFAULT BRANCH before building any raw source URL — guessing `main` on a `master` repo 404s the whole docs pull.
- Check declared service ports against what is actually listening on this machine (loopback-only publishing is a portability plus).
- Windows: a WSL2 install needs a reboot before distros appear; Docker Desktop is an elevated install (admin terminal) — hand those exact commands to the user, don't attempt them inline.

## Phase 4 — Correctness (host contract against the INSTALLED runtime)
- Verify the claimed host API against the installed runtime, not the README: locate the host package on this machine (e.g. `find` under the agent install dir for the provider base-class module) and grep for the exact base-class methods the component implements. A missing method is an import/runtime failure no README shows.
- Post-install config check: the generated config (URL, port, key path) must match what the stack actually SERVES. A fallback-URL mismatch degrades the integration silently (offline/spool behavior) instead of failing loudly — verify the generated values against the live endpoints.
- Round-trip probe (store → search) plus a degradation check: after a healthy turn, the offline spool file must be empty/growing-not.

## Pitfalls
- The README's own install advice ("use a reviewed release tag") can be the vulnerability: security fixes regularly land on the branch after the last tag. Tag-to-HEAD delta first, always.
- `pipx install git+<repo>` in an entry script pins NOTHING — it installs moving HEAD. Install from a frozen local clone of the audited commit instead.
- A "clean" grep surface is necessary, not sufficient: the classification step (why each URL exists, who triggers it) is where undeclared telemetry hides.
