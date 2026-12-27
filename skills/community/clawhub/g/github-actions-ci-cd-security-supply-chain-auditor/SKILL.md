---
name: github-actions-ci-cd-security-supply-chain-auditor
description: Zero-dependency offline GitHub Actions CI/CD security and supply-chain auditor. Scans workflow YAML files read-only against 6 deterministic security and efficiency rules (GHA-001 to GHA-006) detecting script injection, pull_request_target pwn-request checkouts, unpinned mutable actions, write-all GITHUB_TOKEN permissions, missing job timeouts, and missing concurrency cancellation. Computes a 0-100 Supply-Chain Score and exports Markdown and JSON reports.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# GitHub Actions CI/CD Security & Supply-Chain Auditor

An enterprise-grade, 100% offline, zero-dependency security and cost-efficiency auditor for `.github/workflows/*.yml` files. Catches supply-chain attacks, script injections, overly broad `GITHUB_TOKEN` scopes, and runaway runner billing before workflows merge to `main`.

## When to Use This Skill

- Before merging any pull request that adds or modifies `.github/workflows/*.yml`.
- During repository security audits to pin third-party actions to immutable 40-character commit SHAs and enforce least-privilege `permissions:`.
- To eliminate wasted CI runner minutes from missing `timeout-minutes` and missing `concurrency` cancellation.

## GitHub Actions Security Rule Matrix (GHA-001 to GHA-006)

| Rule ID | Check Name | Severity | What It Detects |
| :--- | :--- | :--- | :--- |
| `GHA-001` | Expression Script Injection | Critical | Untrusted GitHub event fields (`github.event.issue.title`, `pull_request.title`, `comment.body`, `head_ref`) interpolated directly inside `run:` shell commands. |
| `GHA-002` | `pull_request_target` Pwn-Request | Critical | `pull_request_target` trigger combined with checking out untrusted PR head code (`github.event.pull_request.head`). |
| `GHA-003` | Unpinned Third-Party Action | High | `uses: owner/action@tag` (e.g., `@v4`, `@main`, `@master`) instead of an immutable 40-char commit SHA. |
| `GHA-004` | Excessive `GITHUB_TOKEN` Permissions | High | `permissions: write-all` or missing explicit least-privilege `permissions:` block. |
| `GHA-005` | Missing Job Timeout | Medium | Workflow lacks `timeout-minutes:`, risking 6-hour hung runners and unexpected CI charges. |
| `GHA-006` | Missing PR Concurrency Cancellation | Low | `pull_request` workflow lacks `concurrency:` with `cancel-in-progress: true`. |

## CLI Usage

### 1. Audit a Repository's Workflows Directory
```bash
python3 app.py audit --path ./.github/workflows --out ./gha_report.json --md ./gha_report.md
```

### 2. Run Isolated Self-Test Suite (5 Tests)
```bash
python3 app.py self-test
```

## Security & Privacy Scope

- **100% Offline & Read-Only Scan:** Zero network requests, zero GitHub tokens, and zero code execution of workflow steps.
- **Strict Secret & Symlink Guard:** Skips symlinks (`followlinks=False`), `.env*`, `*.pem`, `*.key`, and SSH key filenames.
- **Isolated Self-Tests:** `self-test` executes strictly inside `tempfile.TemporaryDirectory()` and leaves zero files behind.
