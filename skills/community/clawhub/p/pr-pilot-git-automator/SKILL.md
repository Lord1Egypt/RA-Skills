---
name: pr-pilot-git-automator
description: Automate Conventional Commits, GitHub PR descriptions, PR Risk Scores (0-100), and release changelogs from local git diffs — flags auth/schema risks and missing tests before merge.
version: 1.0.1
allowed-tools:
  - Read
  - Bash(python3 *)
  - Bash(git diff *)
  - Bash(git status *)
---

# PR-Pilot — Git Commit, PR Risk & Changelog Automator

Save 10 minutes on every commit and Pull Request. **PR-Pilot** analyzes your real local `git diff` deterministically to compute a **0–100 PR Risk Score**, catch missing test updates or sensitive auth/schema changes, and draft crisp Conventional Commits, GitHub PR descriptions, and release changelogs.

## When to Use This Skill

Activate this skill whenever the user wants to:
- Generate a clean **Conventional Commit** message (`feat(scope): ...`, `fix(scope): ...`) from staged or unstaged changes.
- Write a structured **GitHub / GitLab Pull Request Description** with Summary, Risk Assessment, Breaking Changes, and Reviewer Checklist.
- Audit a PR's **blast radius & risk score (0–100)** before merging to `main`.
- Compile a clean **Release Changelog** (`Added / Fixed / Changed / Security`) from recent commits.

---

## Step 1: Analyze the Real Local Git Diff

Always run the bundled zero-dependency Python analyzer first (never guess changed files):

```bash
python scripts/git_diff_analyzer.py --path . --mode staged
```

- If nothing is staged yet, inspect unstaged working changes:
  ```bash
  python scripts/git_diff_analyzer.py --path . --mode working
  ```
- To audit recent commits against `main` or `HEAD~1`:
  ```bash
  python scripts/git_diff_analyzer.py --path . --mode range --base HEAD~1
  ```

---

## Step 2: Review Risk Flags Before Drafting

Check the JSON output from `git_diff_analyzer.py`:
- **`HIGH_RISK` (65–100):** Highlight every sensitive file touched (`auth`, `billing`, `schema`, `migrations`, `Dockerfile`) and warn if source code changed with **0 test updates**.
- **`breaking_change: true`:** Explicitly call out migration/rollback steps in the PR description and add `!` to the Conventional Commit header.

---

## Step 3: Deliver Ready-to-Use Git Artifacts

Return all three sections cleanly formatted:
1. **Conventional Commit Message:** Ready-to-run `git commit -m "..."` (under 72 chars header + concise bullet body).
2. **GitHub PR Description (Markdown):**
   - `## Summary` (2–4 crisp bullets explaining *why*, not just *what*)
   - `## PR Risk Assessment` (`Score XX/100` · `LOW / MEDIUM / HIGH_RISK` + risk reasons)
   - `## Files Changed` (grouped logically with `+added / -deleted`)
   - `## Reviewer & Testing Checklist`
3. **Release Changelog Entry:** 1–3 user-facing bullets formatted for `CHANGELOG.md` / GitHub Releases.

---

## Security & Privacy Scope
- **Allowed Tools (Least Privilege):** `Read, Bash(python3 *), Bash(git diff *), Bash(git status *)`
- **Execution & Privacy Disclosure:** 100% offline read-only git diff analyzer; never pushes or modifies remote branches without explicit user approval.




