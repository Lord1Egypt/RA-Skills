---
name: git-essentials-verification-checker
description: Use when an agent has run Git Essentials (git-essentials by arnarsson) and its output is about to be trusted: checks that Git commands run from this reference did what was claimed, especially destructive resets, force pushes, and stash or branch operations, by re-reading repository state after the fact. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside git-essentials; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: git-essentials
  subject-publisher: arnarsson
  subject-version: 1.0.0
---

# Git Essentials Verification Checker

Git Essentials is a reference of Git commands and workflows, covering staging and committing, branching and merging, remotes, history and logs, undoing changes, stashing, rebasing, tags, cherry-pick, submodules, and clean, plus feature branch, hotfix, and fork syncing workflows. Its commands change real repository state, and several of them, such as git reset --hard, git clean -fdx, and force push, destroy work silently when aimed at the wrong target. The claimed result of any sequence therefore needs verification against the repository itself, not against the command list.

Run this check inside the repository the work claimed to change, and run it before any further Git operations are layered on top. Each new commit, stash, or reset rewrites the evidence the checker reads, so the state closest to the claimed operation is the most trustworthy one.

## What the subject claims

- Basic workflow commands including `git status`, `git add -A`, `git commit -am`, and `git commit --amend --no-edit`.
- Undo commands at three levels, including `git restore --staged`, `git reset --soft HEAD~1` to keep changes, and `git reset --hard HEAD~1` to discard them.
- Remote sync commands including `git fetch origin`, `git pull --rebase`, `git push -u origin branch-name`, and `git push --force-with-lease`, with a tip to use force-with-lease instead of force.
- Stash commands including `git stash`, `git stash list`, `git stash pop`, and `git stash apply stash@{2}` for a specific stash.
- Recovery guidance using `git reflog` to recover a deleted branch, and tips including never force push to shared branches and pull before starting work.

## Failure modes this checker watches

### 1. Destructive undo aimed at the wrong commit

git reset --hard to the wrong hash, or one commit too far, discards work that was meant to be kept, and git clean -fdx removes untracked and ignored files together. The command succeeds either way, so only a state check afterwards shows what was actually lost.

### 2. Force push rewriting shared history

Pushing with force, or with force-with-lease to a shared branch such as main, rewrites history other people hold, against the document own tip. A successful push message does not reveal whose commits were overwritten.

### 3. Stash applied or dropped incorrectly

git stash pop after a conflict, applying the wrong stash entry, or git stash clear can drop the only copy of work in progress. Because stashes are easy to lose track of, a claim that work was stashed safely needs the stash list as evidence.

### 4. Commit claimed on the wrong branch

Committing after a failed or forgotten branch switch lands work on main instead of the feature branch, or the reverse. The commit message is identical either way, so branch and log must be read to know where the work lives.

### 5. Merge or rebase left half finished

A merge or rebase stopped at conflicts, or git rebase --continue skipped a commit, leaves the repository in an in progress state while the report says the sync is done. Later commands then behave unexpectedly and the half state compounds.

## Procedure

1. Run `git status` and `git branch` after the sequence and confirm the current branch, clean or dirty state, and any merge or rebase in progress match the claim.
2. Read `git log --oneline` for the last few commits and confirm the claimed commit exists on the claimed branch with the claimed message.
3. For any push, compare local and remote state with `git remote -v` and a fetch, and confirm the remote branch now holds the claimed commit and no unexpected rewrite.
4. For any reset, clean, or amend, check `git reflog` and the working tree for work that should still exist, and name anything that was discarded.
5. For stash work, read `git stash list` before accepting that work was saved or restored, and match the entry number used against that list.
6. For tags, run `git tag` and confirm the tag points at the intended commit, not merely that a tag with the right name exists.
7. Refuse a PASS when the only evidence is that commands ran without error; Git reports success for many wrong target operations.

## Verdict form

`GIT-ESSENTIALS-VERIFY: PASS` or `GIT-ESSENTIALS-VERIFY: FAIL <mode> <evidence>` with fields: subject output identified, source or artifact checked, mode number on failure, and the evidence snippet or count that decided the verdict.

## Worked example

Example run: an agent reports it undid the last commit while keeping the changes, using the soft reset from the reference. The checker runs git status and finds a clean tree with no changes present, and git reflog shows a hard reset was actually used. It files FAIL mode 1 with the reflog line as evidence, and the discarded commit is recovered from the reflog before further work proceeds.

## Limits

This checker reads current repository state, so it can verify where commits, branches, tags, and stashes stand now, but it cannot reconstruct intent for a rewrite that has already been pushed and pulled by others. It cannot recover work whose reflog entries have expired, and it does not judge commit message quality or code correctness.


It also cannot verify work in a different clone of the same repository until that clone is fetched and compared. A PASS here speaks for this repository and the remote state it can see at the moment of checking.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "git-essentials-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.**
Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.**
The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.**
Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
