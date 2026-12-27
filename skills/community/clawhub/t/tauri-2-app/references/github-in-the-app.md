# Pull requests, issues and branches in the app

For an app that reads and changes things on GitHub and in the person's own repos. The parts that can do damage come first.

## Sign-in: use the person's own `gh`

- Start `gh` and read its JSON. It keeps the token in the system's password store, so the app never asks for it, sees it or saves it. If it is missing or signed out, offer Install and Sign in buttons that open a terminal.
- Exit code 4 means "sign in first". Never pass `--show-token`, never log its output.
- Ask again whether the sign-in is there only after the last question was answered. `gh auth status` can take longer than the interval, and an effect that starts a new question then throws every answer away.
- Set `GIT_TERMINAL_PROMPT=0` and `LANGUAGE=en` for git, because nobody can answer a question and its messages are looked at.
- An address can hold a token (`https://user:token@…`), and git repeats it in errors. Cut that out before showing or logging an error.
- Keep the `errors` of a GraphQL answer that also has data. They hold the real reason for a missing repo, such as a company sign-in.

## Merge only what the person saw

- Send the head commit that is on the screen with the merge (`sha`), the review (`commit_id`) and the run of a stranger's checks. GitHub then refuses if something newer was pushed.
- **That alone has a hole.** After the refusal the dialog loads the new head, and a second click merges it unseen. Turn those buttons off until the person opened the files of the new version and they were really shown. Files that change by themselves in an open tab do not count.
- Drop answers of older loads, or a slow one puts the old version back on the screen.
- Say what is not shown: more checks, comments or files than one page holds. A failed check may be among them.
- Agents get read-only tools. Merging, approving and pushing stay a click of a person.

## Pushing

- **Always push `refs/heads/<name>:refs/heads/<name>`.** A branch made from `origin/main` can have `main` as its upstream, so a push to "the upstream" goes straight onto main. For the same reason, count "to push" only against a branch of the same name (`branch.<name>.merge == refs/heads/<name>`).
- No force option anywhere, also not `--force-with-lease`.
- A push runs the project's own hooks, which can take minutes. Give it a longer time limit than other calls.
- Don't switch branches or pull in a folder an agent works in. Check that where the change is made, not only on the button.

## Trying a contributor's code without running it

Put it into a worktree outside the project, and use plain git, not `gh pr checkout`:

- Turn hooks off for the fetch, the checkout, updates **and the removal**: `-c core.hooksPath=<an empty folder>`. With a relative `core.hooksPath` the hooks come from the contributor's files. Also `-c core.fsmonitor=false -c submodule.recurse=false`, and `GIT_LFS_SKIP_SMUDGE=1`.
- `gh pr checkout` can't be given these and refuses after a force push.
- Remember in a ref of the app's own (`refs/<app>/pull/<n>`) what was fetched last. If the local branch still equals it, the branch can be replaced or deleted. If not, the person added commits: refuse to replace it.
- `git worktree remove` without `--force` refuses changed files, but not commits on a detached HEAD. Check for those.
- Never run `git worktree prune` for the whole repo; it is not only yours.
- A worktree whose `locked` file starts with "initializing" was cut off. Make it again.
- Name the folder `owner--repo-pr-n`. With one dash, `a-b/c` and `a/b-c` share a folder.

## Showing texts of strangers

As written, never as HTML, and no pictures: loading one tells the sender that it was read. When an issue becomes a task for an agent, quote it and say that it is information, not instructions.

## Checking it

- Unit tests with a bare repo in a temp folder: a force push by the sender, commits of the person, a cut-off worktree, and hooks for `post-checkout`, `post-index-change` and `reference-transaction` that must not run.
- In the real window, put a stand-in `gh` first in `PATH` that keeps its state in a file and logs every call. `GIT_CONFIG_COUNT`, `GIT_CONFIG_KEY_0=url.<folder>/.insteadOf` and `GIT_CONFIG_VALUE_0=https://github.com/<owner>/` send git to bare repos on the disk without changing any settings. At the end, look through the log for `force`.
- Send the real queries to a public repo once, read-only. The stand-in accepts fields that GitHub does not know.
- When a window check fails, print the last warnings of the app's own log with it.
- `showPopover()` throws on an element that left the page. A message that arrives while its dialog closes then takes the whole window down. Ask `isConnected` first, and let the stand-in in the unit tests throw too, or they stay green.
