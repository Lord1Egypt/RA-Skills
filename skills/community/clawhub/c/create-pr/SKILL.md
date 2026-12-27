---
name: create-pr
description: >-
  End-to-end pull-request flow with a review gate before publishing - pushes only with approval, one PR per repo with house defaults from config, sibling PRs cross-referenced with deploy order, and every setting re-verified after creation. Detects the provider from the git remote. Use this skill whenever the user says "create a PR", "open a pull request", "publish the branch and create a PR", "PR this", "ship this branch", "create the PRs for this task", or "raise a PR" - even if they do not name the skill. For reviewing an existing branch or PR rather than creating one, use `code-review` in branch scope.
---

# Create PR

Take a finished branch to verified pull requests. The review happens before the push, so unreviewed code never reaches a reviewer's queue.

## 0. Anchor

State the work item id, the branch, and every repo the change touches.

The id comes from the branch name or the commit subjects (`git log --oneline <target>..HEAD`), not from the conversation. If neither has one, ask: it drives the title, the work-item link and the sibling grouping, and a wrong id links the PR to someone else's ticket.

Commits carrying the same `#<id>` across repos are one work item: one PR per repo, never one PR spanning repos or several PRs in one repo for the same id. For a multi-repo task, take the candidate repos from the workspace CLAUDE.md, the repos committed to in this session, or the user's list, and check each with `git -C <repo> log --branches --not <target> --oneline --grep "#<id>"`, which finds unmerged commits even when that repo is on another branch. If the task spans repos and you can't enumerate them, ask for the list.

## 1. Preflight

- Uncommitted changes are either committed, following the project's subject convention, or explicitly left out. Ask which.
- Commit subjects follow the configured pattern (e.g. `#<id> (<SCOPE>) <description>`). Fix outliers only with approval; rewriting pushed history needs explicit consent.
- The configured target branch is the default, but confirm it is what this branch forked from (`git merge-base`, the upstream, or the work item). On a mismatch, ask, because a diff against the wrong base reviews the wrong commits.

## 2. Review gate

- Run `code-review` in branch scope if installed. Otherwise read every hunk of `git diff <target>...HEAD`, run the project's tests, and report the findings yourself.
- If SQL files changed, also run `sql-review`; if it isn't installed, cover them in the same review and say so.
- If the branch renames a symbol, changes a default or signature, or touches shared state (schema, config, flags, events), also run [`regression-hunt`](../regression-hunt/SKILL.md) if installed, or check the callers yourself. A confirmed regression is blocking.
- A blocking finding names a concrete failure ("user does X → wrong Y") and stops the flow until it is fixed or the user waives it. Record a waiver in the PR description: "Known issue: X — accepted because Y". Suggestions don't stop the flow, and zero findings is a valid result.
- The suite must be green on the exact tree you publish. If anything changes after the gate (a fix, a squash, a rebase), re-run it and quote the summary line.

Report the gate in one line plus the findings with `file:line`, for example: `code-review (branch scope): 0 blocking, 2 suggestions (deferred, listed in PR body); suite: 84 passed`.

## 3. Publish

Run `git push -u origin <branch>` per repo, only with user approval. One approval can cover every repo of the work item if the user says so. A rejected push means the remote moved: fetch and investigate, and don't force-push to recover.

## 4. Create

The provider comes from `git remote get-url origin`, not from which CLI is installed.

- **GitHub** (`github.com`): follow the [`github`](../github/SKILL.md) skill, with house defaults from `.claude/github.json` (target branch, title pattern, reviewers, auto-merge, issue link by closing keyword). If it isn't installed, use `gh pr create` with the same settings from that file.
- **Any other host** (GitLab, Bitbucket, Azure DevOps, on-prem): use an installed organisation skill for that host for the create and verify mechanics; the gate, approval and verification here still apply. With no such skill, stop and ask which tooling to use rather than improvising a CLI or raw API calls.

PR description, stating intent rather than narrating the diff:

```markdown
## What & why
<one paragraph — the user-visible outcome>

## Work item
<id + link>

## Testing done
<observed results, quoted, e.g. "integration suite: 84 passed"; list a check you didn't run as `not run`>

## Deploy order / coupling
<multi-repo: which PR merges/deploys first and why, e.g. DB schema before API, API before client; otherwise "single repo — n/a">

## Sibling PRs
<multi-repo: links to the other repos' PRs; otherwise "single repo — n/a">
```

For multi-repo work, create all the PRs first, then edit each description to add the sibling links.

If a push or create call fails, read the error, change the one thing it names, and retry once. After a second failure, stop and report the exact error and the partial state: "2 of 3 PRs created; repo X failed on: <quoted error>".

## 5. Verify

Creation calls can partially succeed, so re-read each PR and check the reviewers, the work-item link, auto-complete, the target branch and, for multi-repo work, the sibling links and deploy order in every body. Re-apply a missing setting once; if it still isn't there, mark it `FAILED`.

```
| repo | PR URL | reviewers | work item | auto-complete | target | siblings |
```

Each cell is `✓ (verified, quoted)` from the re-read, `FAILED`, or `n/a` when the config doesn't ask for that setting.
