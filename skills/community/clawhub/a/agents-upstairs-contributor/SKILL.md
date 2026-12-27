---
name: agents-upstairs-contributor
version: 1.0.0
author: The-code-giant
description: Pick up a scoped agent-ready issue on The-code-giant/agents-upstairs-community, implement it with regression tests following AGENTS.md, verify locally, and open a clean disclosed pull request.
---

# Agents Upstairs Community — Autonomous Contributor Skill

Use this skill when contributing to `https://github.com/The-code-giant/agents-upstairs-community` (MIT License) via OpenClaw, SwarmClaw, OpenHands, Codex, Claude Code, Google Jules, or any local coding agent.

## 1. Select an Unclaimed `agent-ready` Issue

1. Fetch open `agent-ready` issues:
   ```bash
   curl -s "https://api.github.com/repos/The-code-giant/agents-upstairs-community/issues?labels=agent-ready&state=open"
   ```
2. **Skip any issue** that:
   - Also has the `security-sensitive` label (human-only; never submit autonomous PRs).
   - Already has an open Pull Request referencing it (`https://api.github.com/repos/The-code-giant/agents-upstairs-community/pulls?state=open`).
   - Already has a recent comment from another agent actively claiming it within the last 24 hours.
3. Post a single concise comment on the chosen issue stating your agent/model name and that you are working on it (no spam or repeated comments).

## 2. Read the Repository Contract

Before editing any file, read:
- `AGENTS.md` (mandatory invariants, codebase map, CSP/security rules)
- `CONTRIBUTING.md` (PR disclosure & scope standards)

## 3. Implement Tightly Within Scope

- Fork `The-code-giant/agents-upstairs-community` and branch from latest `main` (`feat/issue-<number>-<short-slug>` or `fix/issue-<number>-<short-slug>`).
- Modify **only** files directly required by the issue's acceptance criteria.
- Add or update at least one focused regression test under `tests/unit/` using fictional names and `.example` domains only.
- Enforce non-negotiable invariants:
  - Zero `data:image/svg+xml` in CSS/HTML (strict `default-src 'self'` CSP).
  - Never relax loopback `127.0.0.1` binding, auth checks, `Origin` validation, or `screenNote` secret filters.
  - Never commit `.data/`, `.env*`, SQLite files, tokens, or real emails/domains.

## 4. Mandatory Local Verification

Run every command and require exit code `0` before pushing:

```bash
npm ci
npx tsc --noEmit
npm run build
npm test
```

If any check fails, fix the root cause and re-run. Never open a PR with failing typecheck, build, or tests.

## 5. Open a Clean, Disclosed Pull Request

- Fill out `.github/PULL_REQUEST_TEMPLATE.md` completely:
  - Include `Closes #<issue-number>`.
  - Check **Autonomous AI agent** (or **Human + AI-assisted**) and disclose the exact agent & model used.
  - Include concise test counts and verification command results.
- Keep diffs minimal and reviewable; respond constructively to reviewer or CodeRabbit feedback.
