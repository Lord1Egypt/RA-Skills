# CLI registry — detection, auth signals, and tier-3 probes

What `scripts/scan.sh` checks per CLI (tiers 1–2, zero tokens) and the exact live probe
to run for tier 3. A probe you did not run leaves the status `unverified`.

## Probe classification (applies to every CLI)

Run the probe once with a 120s timeout. Classify by what you observed:

| Observation | Model status | Evidence to record |
|---|---|---|
| exit 0 and output contains `ok` | `verified` | probe command + "replied ok" |
| error naming the model, plan, or permission ("model not found", "invalid model", "not included in your plan", 403) | `unavailable` | first error line, quoted |
| login/credential error ("not logged in", "unauthorized", 401, "invalid API key", "authentication") | set the CLI's `auth.status` to `unauthenticated`; every model → `blocked-by-auth` | first error line, quoted |
| quota/rate-limit error ("quota exhausted", 429, "rate limit") | `quota-exhausted` — the account IS active; exclude from routing this scan, quote the reset time if given | first error line, quoted |
| usage/flag error | retry once after fixing the flag from `<cli> --help`; second failure → `unknown` | the usage error, quoted |
| timeout or network error | `unknown` — never `unavailable` | "probe timed out after 120s" |

A probe costs a few tokens. Classify from the output text, not the exit code alone: some CLIs
exit 0 while printing an error, and a probe piped through `tail`/`head` reports the pipe's exit.

**Resolving what `default` is.** Record both sources when you have them:

1. **Config read** (scan.sh does this): the `default_model` field on the CLI entry, from the
   config paths listed per CLI below. An absent key means the CLI's built-in default, which is
   not readable locally, so the field says `unknown`.
2. **Probe banner:** when the probe output prints the resolved model (opencode's
   `<agent> · <model>` header, codex's `model: ...` session line), record it as `resolved_id`
   on the `default` model entry. It beats config, because it is what ran. With neither, leave
   `resolved_id` off rather than guessing an id.

## claude (Claude Code)

- **Invocation for consumers:** `agent-tool` — sub-agents spawned via the Agent tool use the current session's auth, so probes here verify the plan (e.g. is fable included), not connectivity.
- **Auth heuristics (scan.sh):** env `ANTHROPIC_API_KEY` → `~/.claude/.credentials.json` (Windows/Linux) → `oauthAccount` in `~/.claude.json` (covers macOS Keychain storage).
- **Seed models:** the tier aliases `haiku sonnet opus fable`, which resolve at spawn time; dated model ids go stale.
- **Probe:** `claude -p "Reply with exactly: ok" --model <alias>`

## codex (OpenAI Codex CLI)

- **Auth heuristics:** `codex login status` output → `~/.codex/auth.json` → env `OPENAI_API_KEY`.
- **Default model:** `model =` in `~/.codex/config.toml`; probe banner prints a `model: ...` session line.
- **Seed models:** `default` only; add explicit `-m <id>` probes only if the user asks for a specific model.
- **Probe:** `codex exec --skip-git-repo-check "Reply with exactly: ok"`

## gemini (Gemini CLI)

- **Auth heuristics:** env `GEMINI_API_KEY` → env `GOOGLE_API_KEY` → `~/.gemini/oauth_creds.json`.
- **Default model:** `"model"` key in `~/.gemini/settings.json`; gemini silently falls back from pro to flash under quota pressure, so the configured model is not guaranteed.
- **Seed models:** `default`.
- **Probe:** `gemini -p "Reply with exactly: ok"` (specific model: add `-m <id>`)

## copilot (GitHub Copilot CLI)

- **Auth heuristics:** `~/.copilot` config dir presence only — always `unknown` until probed.
- **Default model:** `"model"` key in `~/.copilot/config.json`.
- **Seed models:** `default`.
- **Probe:** `copilot -p "Reply with exactly: ok"` — flag surface changes between releases; on a usage error, check `copilot --help` and retry once.

## opencode

- **Auth heuristics:** `~/.local/share/opencode/auth.json`.
- **Default model:** `"model"` key in `~/.config/opencode/opencode.json` (a project-local `opencode.json` can override it — the scan reads the global one); probe banner prints `<agent> · <model>`.
- **Seed models:** `default`.
- **Probe:** `opencode run "Reply with exactly: ok"`

## qwen (Qwen Code)

- **Auth heuristics:** `~/.qwen/oauth_creds.json` → env `DASHSCOPE_API_KEY` → env `QWEN_API_KEY`.
- **Default model:** `"model"` key in `~/.qwen/settings.json`.
- **Seed models:** `default`.
- **Probe:** `qwen -p "Reply with exactly: ok"` (gemini-cli fork, same flag surface; specific model: add `-m <id>`)

## ollama (local models)

- **No account, no probe:** every model `ollama list` shows is `verified` at scan time. If `ollama list` fails with the binary present, the server isn't running (auth `unknown`, not `unauthenticated`).
- **Invocation:** `bash` (`ollama run <model> "<prompt>"`).

## Adding a CLI

1. In `scan.sh`: add an `auth_<name>()` heuristic (check files/env *names*, never print values) and a `scan_cli <name> auth_<name> "<seeds>" bash` line.
2. Add a section here: auth signals, seed models, probe command.
3. Rerun the skill — the new CLI flows into the inventory and (if its default probe verifies) into `routing.bash_workers`.
