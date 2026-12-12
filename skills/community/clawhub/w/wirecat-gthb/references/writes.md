# Writes to issues, pull requests and projects

Each command below runs on a new profile. Its key is its path (`issues.update`, `pulls.comments.reply`), and the
owner may set it, or a group such as `pulls`, to `ask` or `deny`. Assigning someone other than the sign-in's user to
an issue takes `issues.assign-others`, which is `deny` until the owner allows it; on a pull request only
`pulls.update` decides, so add an assignee only when the owner named that person. `--dry-run` shows the target and the change,
and sends nothing.

`config set writes off` (this tool) or `writes.all off` (every WireCat tool) refuses every write with
`permission.ceiling`; only the owner turns it on. A refused write is a `permission_error` whose message ends with the
fix the owner runs: a `config set` line, or for
GitHub's own 403 the page where the sign-in gets Issues and Pull requests: Read and write. Show it; do not run it.

## Issues

- `issues comments create <owner/name#n> --text '<text>'`: a comment, in the owner's words.
- `issues update <owner/name#n>`: `--title`, `--description`, `--status Closed` (`"Closed as not planned"`,
  `"Closed as duplicate"`, `Open`), `--add-label`, `--remove-label`, `--label` (replaces all), `--assignee`
  (replaces all assignees; empty clears).
- `issues create --team <owner/name> --title '<title>'`, with `--description`, `--label`, `--assignee`.

## Pull requests

- `pulls comments create <owner/name#n> --text '<text>'`: a comment on a pull request's conversation.
- `pulls comments reply <owner/name#n> <comment> --text '<text>'`: a reply in a review thread. `<comment>` is the
  `external_id` of the thread's first comment, as `pulls show` prints it; a reply to a reply is refused and names the
  first comment.
- `pulls update <owner/name#n>`: `--status open|closed`, `--add-label`, `--remove-label`, `--add-assignee`,
  `--remove-assignee`, each repeatable; the rest is kept. A merged pull request takes no status, and a label must be
  one the repository has.

## Projects

`sync` copies the projects of the organizations that own the chosen repositories. A personal account's projects are
out of reach of every gthb sign-in (GitHub gives them to classic tokens only): say so, do not retry. Read
first: `projects list`, `projects fields list <project>` (choices), `projects rows list <project>` (values by field
name; `archived:true` for archived rows). A row is what GitHub calls a project item. A project is `octo-org/5` or its
title; a row is its id from `rows list`, or its issue's `owner/name#n` with `--project` when it sits in several.

- `projects rows add <project> <owner/name#n>`: an issue or pull request of a copied repository.
- `projects rows update <row> --field Status=Done`: repeat `--field` for more. Text, a number, a day `YYYY-MM-DD`, or
  a choice's or iteration's name; `--field Due=` clears it. Fields GitHub fills (title, assignees, labels) are refused.
- `projects rows archive <row>`: off the board, back from GitHub's archive.
- `projects rows remove <row>`: gone with its values for good. Its key `projects.rows.remove` is `ask`: pass
  `--yes` only when the owner said yes to this removal.

A `permission_error` from GitHub here means the sign-in lacks the organization's Projects permission; its message
names where the owner grants it.

No command merges, approves or writes code.
