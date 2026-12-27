# Long jobs, helpers and new chats

Read this before a long job, before handing work to a helper or a new chat, and when the chat is getting long. It keeps the student from carrying messages between chats or doing steps you could have asked for once.

## Before a long job

1. Right folder and branch: run `git status`.
2. Does the default branch publish on every push? Then work on a branch and a pull request only.
3. The tools and logins the job needs: run `node "${CLAUDE_PLUGIN_ROOT}/scripts/check-tools.mjs"`.
4. The keys it needs, by name: run `node "${CLAUDE_PLUGIN_ROOT}/scripts/secrets-check.mjs"`.
5. Can you report back to the student the way they expect (this chat, a message, a page)?

Ask for everything missing in ONE message, then start.

## Say the plan once

The goal in one line, the two or three riskiest assumptions, and the list of risky actions that need a yes: merge, database change, delete, spend. One yes covers that list. Then go, and do not ask again for anything on it.

## Checkpoint

Keep a "Work in progress" section in the app's existing `HANDOFF.md`, not a second file. It holds: the goal; what is done and how it was checked; what is in progress; the next three steps with exact commands; the branch and pull request; what is live, what is only merged, and what is only on this computer; what needs the student, with links. Update it after each step, so a new chat can pick up from it alone.

## Brief for a helper or a new chat

Give them, in this order: the folder; the branch; the task; what done means; what not to touch (branches that publish, keys files); the tools and keys needed, by name; how to report back; and a cheaper model when the work is mechanical. Add three shell notes:

- Quote any pattern that contains a star (`"*.md"`), or the shell may expand or reject it.
- Never wait with a long sleep. Use a tool's own wait option or a short loop that checks and stops.
- Read big files in parts.

## If you cannot report back

Keep working. Put the full result in `HANDOFF.md` and in your final message, and say which channel was missing.

## If you are the helper

Check the folder, the branch and the tools first. If something is missing, ask one specific question. Do not pass the work on to someone else.

## Two jobs on one repo

- One worktree and one branch per job.
- Look for open pull requests that touch the same files before you start.
- Before you stop, commit your work onto the open pull request's branch (with the student's yes, as for any commit).
- Before a merge, rebase onto the latest default branch and run the checks again.
