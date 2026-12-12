# Open Plantbook publish notes

Use these notes when reviewing or publishing the `openplantbook` skill to ClawHub/OpenClaw Hub.

## Listing copy

- Display name: `Open Plantbook`
- Slug: `openplantbook`
- Owner: `@slaxor505`
- Author: `Slava Pisarevskiy`
- Version: `1.1.0`
- Short description: `Schema-first Open Plantbook API workflows`
- Homepage: `https://open.plantbook.io/docs/`
- Suggested tags: `plants`, `openplantbook`, `api`, `home-assistant`, `care-data`

Suggested long description:

```text
Open Plantbook gives agents a schema-first workflow for the Open Plantbook API. It can search plants, retrieve detail and care fields, and create authenticated user plants from schema-aligned dossier JSON without relying on an SDK or scraped HTML. The skill fetches the live OpenAPI schema before operations where endpoint shape or payload validation matters, keeps secrets out of output, and treats write/delete actions as external changes that need explicit user intent.
```

Suggested 1.1.0 changelog:

```text
New helper commands: list (all your user plants), update and delete (with --dry-run), schema, and detail for several plants in one run. Each run has a call budget (default 20 calls, 2 seconds apart) and stops cleanly on throttling, so an agent cannot lock your account. The env file must be private and owned by you. Security fix: the helper refuses HTTP redirects, so credentials never reach another host. Fixes a crash on Windows with non-ASCII plant names. API responses are treated as untrusted data and never trigger writes.
```

Version history: ClawHub already has 1.0.1 to 1.0.3 (republishes of the same text). 1.0.4 was never published. The next release is 1.1.0, and the repo, tag, manifests and ClawHub use the same number.

Suggested first changelog:

```text
Initial ClawHub release: schema-first API guidance, direct-HTTP Python helper for search/detail/create, credential-source handling, and publishing notes.
```

## Package contents

Include:

- `SKILL.md`
- `agents/openai.yaml`
- `scripts/openplantbook_cli.py`
- `references/publish-notes.md`
- `skill-card.md`

Exclude:

- `README.md`
- `requirements.txt`
- `scripts/__pycache__/`
- `*.pyc`
- `.env`, `*.env`, credentials, logs, or local test dossiers

The helper is intentionally direct-HTTP only and has no SDK dependency.

## Feature surface

Headline workflows:

- Search Open Plantbook plants by scientific/common name or alias.
- Retrieve plant details and care fields through `include=care`.
- Create user plants from Open Plantbook-schema-aligned dossier JSON.

Advanced guidance only:

- Update/delete user plants through schema-backed direct HTTP.
- Sensor upload integration.

Do not present sensor upload as a primary user feature unless Open Plantbook exposes a sensor history/status read API.

## Credential model

Public listing should say:

- The setup credential field should be labeled `Open Plantbook credential`, not `API key`.
- A plain credential value is treated as `OPENPLANTBOOK_API_KEY` for read/search/detail workflows.
- OAuth write workflows need client credentials, preferably as JSON: `{"client_id":"...","client_secret":"..."}`.
- The helper keeps its existing env vars: `OPENPLANTBOOK_API_KEY`, `OPENPLANTBOOK_OAUTH_CREDENTIALS`, or split `OPENPLANTBOOK_CLIENT_ID` plus `OPENPLANTBOOK_CLIENT_SECRET`.
- `OPENPLANTBOOK_OAUTH_CREDENTIALS` may also accept `client_id:client_secret` as a shorthand fallback, but JSON is the documented canonical form.
- The helper can also read the private local env file documented in `SKILL.md`.

Never publish credentials, local env files, generated logs, or session transcripts with the skill.

## Security review gate before publish

Every publish or republish to ClawHub/OpenClaw Hub must pass a security review before the publish command is run.

Review checklist:

- The canonical skill uses only the portable credential contract: `OPENPLANTBOOK_API_KEY`, `OPENPLANTBOOK_OAUTH_CREDENTIALS`, `OPENPLANTBOOK_CLIENT_ID`, `OPENPLANTBOOK_CLIENT_SECRET`, and optional explicit `OPENPLANTBOOK_ENV_FILE`.
- OpenClaw-specific secret paths, config paths, and local filesystem details appear only in adapter documentation such as `OPENCLAW.md`, never in the packaged canonical skill.
- No real credentials, tokens, OAuth client secrets, private env files, logs, transcripts, generated caches, local dossiers, or private test data are included.
- Credential examples use placeholders only, such as `{"client_id":"...","client_secret":"..."}`.
- The packaged helper sends credentialed requests only to `https://open.plantbook.io` and does not support an environment-selected API base URL.
- Write/delete behavior still requires explicit user intent and reports API errors without leaking credential values.
- Package contents match the expected file list below.

Run these scans from the repository root and review any output before publishing:

```bash
PLATFORM_PATTERN='OPENCLAW|openclaw|[.]config|/home/|/Users/|apiKey|(^|[[:space:]/])[.]env($|[[:space:]/])|[*][.]env'
CREDENTIAL_PATTERN='client_secret|OPENPLANTBOOK_API_KEY|OPENPLANTBOOK_OAUTH_CREDENTIALS|token'
rg -n "$PLATFORM_PATTERN" skills/openplantbook -g '!**/references/publish-notes.md'
rg -n "$CREDENTIAL_PATTERN" skills/openplantbook
find skills/openplantbook -name '__pycache__' -o -name '*.pyc' -o -name '.env' -o -name '*.env'
```

The `find` command should produce no output. The `rg` commands may show documented metadata, placeholders, and env-var names; investigate anything that looks like a local filesystem path, platform-specific config path, or literal secret value.

## Validation before publish

Run from this repository root:

```bash
python3 tools/check.py
python3 skills/openplantbook/scripts/openplantbook_cli.py --help
find skills/openplantbook -type f | sort
```

Expected file list:

```text
skills/openplantbook/SKILL.md
skills/openplantbook/agents/openai.yaml
skills/openplantbook/references/publish-notes.md
skills/openplantbook/scripts/openplantbook_cli.py
skills/openplantbook/skill-card.md
```

The frontmatter follows the Agent Skills spec. The one extension is `metadata.openclaw`, a nested object that ClawHub and OpenClaw read for gating (`requires`) and UI (`emoji`, `homepage`). Strict spec validators may flag that nested value; ClawHub requires it. `tools/check.py` allows it on purpose.

ClawHub publishes every skill under MIT-0. This repository stays MIT; that is compatible, but the ClawHub listing will show MIT-0.

## Publish command template

Install/login to the standalone ClawHub CLI before publishing:

```bash
clawhub login
clawhub whoami
```

Then publish from the workspace:

```bash
clawhub skill publish ./skills/openplantbook --version 1.1.0
```

Select owner `@slaxor505` if the CLI prompts for an owner. ClawHub publishes under:

```text
https://clawhub.ai/slaxor505/skills/openplantbook
```

The package stays hidden from normal install/download surfaces until ClawHub review and security checks finish.
