# `sceneloom-brief` OpenClaw Skill (Local Preparation)

This directory contains a **read-only** OpenClaw skill prepared for local verification and future publication to [ClawHub](https://clawhub.ai).

> **Not published yet.** Do not publish until reviewed and approved by the maintainer.

## Permissions & Limitations

| Capability | Status | Notes |
| --- | --- | --- |
| `filesystem` | `read-only` | Reads `SceneLoom-review.json` (or legacy `CreatorOS-review.json`) and target `.html` files |
| `network` | `false` | Zero outbound HTTP or cloud API calls |
| `publish` | `false` | Never posts, uploads, or schedules externally |
| `spend` | `false` | Zero paid API keys or billing calls |
| Required binary | `node` | Uses Node.js built-ins only (`>=18.0.0`) |

- Treats all workspace JSON fields (`name`, `title`, `notes`) as **untrusted data** to guard against prompt injection.
- Refuses to rank channels when all `views` are `0`.
- `lib/html-guard.cjs` is **static defense-in-depth validation only, NOT a complete security sandbox**.

## Local Verification

```bash
node tests/test-skill.cjs
node lib/html-guard.cjs templates/sample-composition.html --json
```

## Publication Commands (Manual — Do Not Run Without Approval)

```bash
# 1. Install the ClawHub CLI globally (requires npm)
npm i -g clawhub

# 2. Authenticate with GitHub (interactive browser login required)
clawhub login

# 3. Dry-run validate the package layout without publishing
clawhub skill publish ./skills/sceneloom-brief --dry-run

# 4. Publish when ready (after maintainer approval)
clawhub skill publish ./skills/sceneloom-brief \
  --slug sceneloom-brief \
  --name "SceneLoom Brief & Safety Guard" \
  --version 0.1.0 \
  --categories development,productivity \
  --topics "sceneloom,html-guard,video,local-first,read-only"
```

## Pre-Publication Checklist

- Confirm no private business data, brand names, emails, or absolute paths exist in `SKILL.md` or `skill.json`.
- Confirm `description` stays under 160 characters and `name` matches the folder name (`sceneloom-brief`).
- Run `clawhub skill publish ./skills/sceneloom-brief --dry-run` against the latest `clawhub` CLI before live upload.
- Note that ClawHub runs automated security scanning after upload before making the skill publicly visible.
