# Local Deep Research (LDR) — OpenClaw Skill

> Multi-cycle deep research using a **locally-hosted** Local Deep Research (LDR) service for OpenClaw / ClawHub. Use this skill when you need comprehensive research with citations, literature reviews, competitive intelligence, or exhaustive web search with iterative question generation.

**Triggers:** explicit requests to run deep research through your local LDR instance — e.g. "deep research [topic] via LDR", "run an LDR job on [topic]", "literature review using my local LDR". Not for simple web lookups, quick factual questions, or brief summaries that don't need the LDR service.

---

## About this skill

This repository is the **OpenClaw / ClawHub skill** that lets your OpenClaw agent use a **local** [Local Deep Research (LDR)](https://github.com/LearningCircuit/local-deep-research) installation. You need LDR running on your machine (or a host you control) for the skill to work.

**LDR** is the AI-powered research backend: it performs deep, iterative research using LLMs and search engines, with proper citations. It runs locally (Docker, pip, or from source), typically on **port 5000**, and can use Ollama, SearXNG, and other components as described in the [LDR documentation](https://github.com/LearningCircuit/local-deep-research). Install and run LDR first (e.g. via [Docker](https://github.com/LearningCircuit/local-deep-research#option-1-docker) or [Docker Compose](https://github.com/LearningCircuit/local-deep-research#option-2-docker-compose-recommended)), then install this skill so OpenClaw can start research jobs, poll status, and fetch reports from your LDR instance.

---

## Before installing

- **Required**: `curl` and `jq` must be installed. The skill declares these in its manifest (`requires.bins`).
- **Environment / credentials**: The skill expects `LDR_BASE_URL` (default `http://127.0.0.1:5000`) and, if your LDR uses auth, `LDR_SERVICE_USER` and `LDR_SERVICE_PASSWORD` (or `LDR_USERNAME`/`LDR_PASSWORD`). These are declared in the skill manifest (`requires.env` / `primaryEnv`). Set them via **environment variables only** (shell profile or OpenClaw runtime config); the script reads no config files. Do not commit secrets.
- **Trust**: Only point `LDR_BASE_URL` at an LDR instance you control (e.g. localhost). All requests are pinned to that origin: the login URL must be same-origin and redirects are never followed. Plaintext `http://` is accepted **only for loopback** (`127.0.0.0/8`, `::1`, `localhost`); any other host, including private LAN, must use `https://` with certificate verification (`LDR_ALLOW_INSECURE_HTTP=1` is a warned development override).
- **Optional**: Review `scripts/ldr-research.sh`; for higher assurance, run the skill in an isolated environment with network restricted to your LDR host.

---

## Requirements

- A running **LDR** instance (e.g. `http://127.0.0.1:5000`)
- OpenClaw with network and shell permissions
- `curl` and `jq` on the host
- (If LDR has auth enabled) LDR account credentials — provided via **environment variables**, see below

---

## Quick start

1. **Install the skill** (e.g. via ClawHub or copy into your OpenClaw skills directory).
2. **Set LDR URL** (optional if using default):
   ```bash
   export LDR_BASE_URL="http://127.0.0.1:5000"
   ```
3. **If your LDR instance requires login**, set credentials via **environment variables** (see [Credentials](#credentials-sent-only-to-your-ldr-instance)):
   ```bash
   export LDR_SERVICE_USER="your-ldr-username"
   export LDR_SERVICE_PASSWORD="your-ldr-password"
   ```
4. Run research via the skill (e.g. "Research the latest developments in quantum computing").

---

## Credentials (sent only to your LDR instance)

LDR uses **form-based login with a CSRF token** (not HTTP Basic Auth). The script fetches the login page for a CSRF token and a short-lived login token, then POSTs the login form once. Your username and password are used **only** to log in to **your own** LDR instance (and for LDR’s per-user encrypted results).

- Credentials go **only** to the origin in `LDR_BASE_URL` — never to a third party, ClawHub, or GitHub. The script never follows redirects, and the login URL must share the same origin as `LDR_BASE_URL`, so credentials cannot be carried off to another host.
- The auth token lives in a temporary cookie jar that is deleted when the script exits; nothing auth-related is persisted.
- **Do not** put credentials in the skill config file or commit them to git.

### Recommended: environment variables

Export them in your shell, a shell profile, or the OpenClaw runtime environment:
```bash
export LDR_SERVICE_USER="openclaw_service"
export LDR_SERVICE_PASSWORD="a-strong-password"
```
The script reads **only** environment variables — it opens no option files and writes nothing to disk.

Use a **dedicated LDR user** (e.g. `openclaw_service`) for this skill so you can rotate that account without affecting your personal LDR login.

See `env.example` for variable names. Do **not** commit real credentials.

---

## Configuration

| Variable | Description | Default |
|----------|-------------|---------|
| `LDR_BASE_URL` | LDR service URL (all requests pinned to this origin) | `http://127.0.0.1:5000` |
| `LDR_LOGIN_URL` | Login page URL — must be same origin as `LDR_BASE_URL` | `$LDR_BASE_URL/auth/login` |
| `LDR_ALLOW_INSECURE_HTTP` | `1` = allow plaintext `http://` to a non-loopback host (development override; use `https://`) | — |
| `LDR_SERVICE_USER` | LDR account username (local auth only) | — |
| `LDR_SERVICE_PASSWORD` | LDR account password (local auth only) | — |
| `LDR_DEFAULT_MODE` | Research mode: `quick` (Quick Summary) or `detailed` (Detailed Report) | `detailed` |
| `LDR_DEFAULT_LANGUAGE` | Default output language for report/summary (e.g. `en`, `es`, `fr`, `de`, `zh`, `ja`) | — |
| `LDR_DEFAULT_SEARCH_TOOL` | Search tool: `searxng`, `auto`, `local_all` | `auto` |
| `LDR_API_STYLE` | Web API layout: `auto` / `classic` (LDR ≤ 1.10) / `v2` (LDR ≥ 2.0) | `auto` |

**Research modes:** Use `quick` for a short summary (faster); use `detailed` for a full report with full citations. You can override the output language per run with `--language` (e.g. `--language es` for Spanish).

`LDR_USERNAME` / `LDR_PASSWORD` are supported as fallbacks.

---

## Actions

The skill exposes these actions via `scripts/ldr-research.sh`:

| Action | Description |
|--------|-------------|
| `start_research` | Submit a query; returns `research_id`. |
| `get_status` | Check job status by `research_id`. |
| `get_result` | Fetch the full report when completed. |
| `poll_until_complete` | Block until the job completes or times out. |
| `cancel_research` | Request termination of a queued/running job. |
| `list_research` | List recent jobs from LDR history. |

See **SKILL.md** for input/output schemas and orchestration patterns.

---

## Project layout

```
local-deep-research-skill/
├── README.md           # This file
├── SKILL.md            # OpenClaw skill instructions (entry point)
├── env.example         # Example env vars (no secrets)
├── references/
│   ├── api.md          # LDR API reference
│   └── examples.md     # Usage examples
├── scripts/
│   └── ldr-research.sh # CLI for start/status/result/poll/cancel/list
└── tests/              # Dev-only suite in the source repo; intentionally not part of the published bundle
```

From the source repo, run the test suite before publishing (it spawns local mock servers only; see the `tests/` directory in the repo):

```bash
./tests/run_tests.sh   # 36 assertions: e2e both API generations, guards, curl isolation
```

Publish from an ephemeral staging dir built straight from git, so nothing
untracked ships in the bundle. `mktemp -d` creates a fresh private directory
(each run gets its own; no cleanup command is needed):

```bash
STAGE=$(mktemp -d)
git archive HEAD README.md SKILL.md LICENSE env.example references scripts | tar -x -C "$STAGE"
npx clawhub@latest publish "$STAGE" --slug local-deep-research --name "Local Deep Research" --version <next> --tags latest
```

---

## Troubleshooting

- **LDR not responding**  
  Check `LDR_BASE_URL` and that LDR is running: `curl "$LDR_BASE_URL/health"`.

- **Authentication failures**  
  LDR uses form login with a CSRF token, not Basic Auth. Ensure `LDR_SERVICE_USER` and `LDR_SERVICE_PASSWORD` (or `LDR_USERNAME`/`LDR_PASSWORD`) are set via environment variables. Run the script and look for "Login successful"; or open `LDR_LOGIN_URL` in a browser to confirm LDR’s login page works. Remember `LDR_LOGIN_URL` must stay on the same origin as `LDR_BASE_URL`.

- **Research stuck**  
  Check LDR logs and service health; consider timeout/restart if there’s no progress for a long time.

---

## Publishing (ClawHub / GitHub)

- **ClawHub:** From the skill root, run  
  `clawhub publish <staged-clean-copy> --slug local-deep-research --name "Local Deep Research" --version 1.1.0 --tags latest`  
  (Publish from a clean checkout or `git archive` extract — ClawHub bundles every file in the folder it is given; `.clawignore` directory rules are not honored by the CLI.)
  (Requires `clawhub login` first.)
- **GitHub:** Ensure `.gitignore` is in place so secrets are never committed. Clone or fork the repo as usual.

## License

MIT — see [LICENSE](LICENSE).

## Links

- [Local Deep Research (LDR)](https://github.com/LearningCircuit/local-deep-research) — The backend service this skill talks to (install on your machine, port 5000).
- [ClawHub](https://clawhub.ai/) — OpenClaw skill registry  
- [OpenClaw](https://docs.openclaw.ai/) — Documentation

## Author

[Edward Tsang](https://github.com/eplt) — blockchain & AI engineer. Open to consulting → [Email](mailto:edward@odw.ai) · [LinkedIn](https://www.linkedin.com/in/edwardtsang/)
