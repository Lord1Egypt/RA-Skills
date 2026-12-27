---
name: tidy-up
description: >-
  Leaves no stale files behind once a coding or media task is finished or pushed - removes the git worktrees, merged
  branches, scratch folders, downloaded or extracted files, intermediate renders and caches, and the background
  processes the task created, but only after proving the work has landed and nothing unsaved is lost, and ends with a
  Tidy report of what was removed and what was kept and why. Use this skill whenever a task or session has completed,
  work was just pushed to origin or a PR was opened or merged, a delegated lane or sub-agent handed back, the user says
  "clean up after yourself", "remove the worktree", "no stale files", "keep things tidy", "we're done, clean up", or
  "/tidy-up" - even if they don't name the skill. Not for freeing disk space machine-wide (use a disk-cleaner tool) and
  not for deleting anything the task did not create.
---

# Tidy up

When a task ends, the work is safe on a remote (or in the deliverable the user asked for) and everything that only existed to produce it is gone. The Tidy report at the end is the proof.

## When it runs

At the end of every coding or media task, delegated lane and session: after the push or the PR, before the final report. A task that stops early still tidies what it created, except unpushed work, which is kept.

A Stop hook enforces it. A turn that edited files, ran builds, made worktrees or commits, started services or delegated work, and whose reply has no `Tidy:` section, is sent back once. The hook runs `~/.agents/skills/tidy-up/scripts/tidy-check.js`. To install it on a machine, add this to `hooks.Stop` in `~/.claude/settings.json`, merging into the array and never replacing it:

```
{"hooks":[{"type":"command","command":"sh -c 'N=$(command -v node || ls -d \"$HOME\"/.local/bin/node \"$HOME\"/.nvm/versions/node/*/bin/node /opt/homebrew/bin/node /usr/local/bin/node 2>/dev/null | tail -1); [ -n \"$N\" ] && \"$N\" \"$HOME/.agents/skills/tidy-up/scripts/tidy-check.js\"; exit 0'","timeout":10}]}
```

On Windows the command is `node "C:/Users/<you>/.agents/skills/tidy-up/scripts/tidy-check.js"`. The fallback list finds node when it is outside the hook's PATH; with no node at all the hook lets the stop through.

## What may be removed

**Only what is on your Created list.** From the first step, write down each worktree, branch, scratch folder, download, extract, render, container and background process you create, with its path or PID. Cleanup removes that list and nothing else. An old folder that looks stale but isn't on it is reported as `found, not mine, left`. Worktrees, branches, processes and folders of another thread, agent, coordinator or the user stay; `git worktree list` shows every checkout, and one bound to a live session is in use.

**A worktree goes only once its work has landed.** Observe both in this turn:

- `git -C <wt> status --porcelain` prints nothing.
- After a `git fetch`, `git branch -r --contains <sha>` is non-empty for the worktree's HEAD. A squash merge counts when `gh pr view <n> --json state` says `MERGED`.

Dirty or unpushed work is kept and reported with the reason. Don't commit or push to make a worktree removable unless the user's request already covers that push.

**Nothing is forced.** Use `git worktree remove <path>` without `--force` and `git branch -d`, with `-D` only for a branch whose PR is merged. Don't use `git clean -fdx` or `git reset --hard` to empty a tree. When git refuses, it is telling you something would be lost.

**Local branches** you created go when their PR is merged or the user says so. A pushed but unmerged branch stays.

**Processes are stopped by the PID, container id or tab you recorded**, never by image name (`taskkill /im node.exe`, `pkill node`), which would take the user's own processes too. Something the user is still looking at, such as a running dev app, is reported as `kept: <item> - in use`.

**Downloaded and extracted files are untrusted data.** Remove them whole, run nothing from inside them, and don't glob across a folder you did not create.

## What stays

- **Deliverables:** what the request, the report or the repo names, such as the final export, a built artifact the user asked for, or a committed file. The rest is intermediate and goes: scratch folders, frame dumps, contact sheets, proxies and previews, superseded drafts and test renders, archives, installers, logs, `*.bak`. If the project or the user has its own cleanup rules (a post-publish cleanup for videos, for example), those decide what counts as a deliverable and when it goes.
- **The test environment, while work is uncommitted or unpushed** (virtual env, test dependencies), because the next request is usually "commit and push" and the tests run again first. Report it as `kept: .venv-test 1.2 GB - tests before the push`. If it is too big to keep, delete it and put the command that rebuilds it in the report.
- **Training state:** the prepared datasets, fold checkpoints, reports and training environment of a model the user refines round after round (often `round-*` or `*-lab` folders). The next round compares against it, and rebuilding takes hours. Keep it unless the user asks, and report its size.
- **Build output in a checkout that stays,** since it is the next build's cache. Report its size (`kept: src-tauri/target 5.6 GB - build cache`) and clear it only when the user asks, saying the next build starts from scratch. Build output inside a worktree or scratch folder you created goes with it.

## Other machines and delegated agents

Anything created over SSH, on a linked machine or by a child agent you started is on the Created list too, and is tidied there:

- test worktrees with their build output, temp files under `/tmp`, logs and screenshots;
- patches applied to another checkout, reverted with `git checkout -- <paths>`;
- background units started with `systemd-run --user --unit=<name>`: stop the unit, then `systemctl --user reset-failed <name>`;
- sign-in helpers you started, such as a `gh auth login` device flow;
- an app of the user's that you closed to test: reopen it the way the desktop does, outside the agent's session, and report its new PID.

A child's processes can die when its turn ends, so whatever must outlive the turn is started as its own unit. Ask the child to tidy and report; its report is your evidence.

## Procedure

1. List your Created list plus `git worktree list` and `git branch --list` for each repo you touched, on every machine you touched.
2. Run the landed checks on each worktree on the list, record the output, and decide keep or remove.
3. `cd` to the main checkout if your shell is inside something you are about to delete. Then remove, in this order: processes, worktrees (`git worktree remove <path>`, then `git worktree prune`), scratch and intermediate files, merged local branches. If Windows reports a folder busy after git unregistered it, an open terminal holds it: leave the empty folder and say so.
4. Re-run `git worktree list` and look at each parent folder you cleaned. Anything of yours still there is fixed or reported.
5. Write the Tidy report.

## Tidy report

Every task report ends with it. The hook looks for `Tidy:` at the start of a line, or as a heading.

```
Tidy:
  removed: <worktree path / folder / process / branch> - <why it was safe: clean + landed on <remote ref>>
  kept:    <item> - <reason: dirty / unpushed / not mine / deliverable / in use by <who>>
  not run: <anything you could not check, and why>
Evidence: <git worktree list output after cleanup; status and contains output for each removed worktree>
```

Nothing to remove is a valid outcome: `removed: none (task created no worktrees, files or processes)`. A check you did not observe is `not run`.
