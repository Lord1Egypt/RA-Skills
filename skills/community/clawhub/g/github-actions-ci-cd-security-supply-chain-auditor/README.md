# GitHub Actions CI/CD Security & Supply-Chain Auditor

A zero-dependency, 100% offline security and cost-efficiency scanner for `.github/workflows/*.yml` files. Detect expression script injections, `pull_request_target` pwn-request checkouts, unpinned mutable third-party actions, `permissions: write-all`, missing `timeout-minutes`, and missing PR concurrency cancellation.

## Quick Start

```bash
# 1. Run isolated 5-case self-test suite
python3 app.py self-test

# 2. Audit your repository's GitHub Actions workflows
python3 app.py audit --path ./.github/workflows --out ./gha_report.json --md ./gha_report.md
```
