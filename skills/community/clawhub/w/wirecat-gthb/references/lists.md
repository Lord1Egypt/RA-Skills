# Pull requests, commits and releases by field

`pulls list`, `commits list` and `releases list` read the copy `sync` made, offline, newest first. Use a list to
narrow by state, author or date, and to count; use `pulls search` to find by words.

```sh
gthb <profile> pulls list state:open author:<login> --json
gthb <profile> pulls list 'merged>=7d' --json  # newest merge first
gthb <profile> pulls list 'repo:"o/r"' 'created>=2026-11-01' --json
gthb <profile> commits list repo:<name> 'date>=2026-11-01' --json
gthb <profile> commits list author:<login or e-mail> 'path:"src/auth/"' --json
gthb <profile> releases list repo:<name> --json
```

- Pull requests: `repo:`, `state:` (`open`, `closed`, `merged`; repeat it for several), `author:`, `created:`,
  `updated:`, `merged:`. `closed` is closed without merging: `gh pr list --state closed` also counts merged ones.
- Commits: `repo:`, `author:`, `date:`, `path:` (a file, or a folder and everything under it). A commit inside a pull
  request matches `path:` by the pull request's files.
- Releases: `repo:`, `date:`.
- `owner/name`, a path and a login with `[` (`"dependabot[bot]"`) go in quote marks; a repository's name alone does
  not. A term with `>`, `<`, `[` or a space goes in quote marks for the shell: `'merged>=7d'`,
  `'date:[2026-11-01 TO 2026-11-30]'`. A time takes `7d`, `2026-11-01` or such a range, read in the computer's time
  zone; `meta.windows` gives the window in UTC. One `repo:` and one `author:` per list.
- Page with `--limit` and `--page` while `page.has_more` is true.
- A commits list says in `missing` from what date the copy holds commits (the first sync walks 30 days back), and
  when that history is still being read. Older commits come from the `api` group.
- A repository the copy does not hold is an error that names the ones it holds; an unknown author is an error with
  near logins, if any. Neither is an empty list.
- Each row's `ref` opens with `pulls show`, except a commit's.

## Summaries, live

One or two requests each; each names its scope and window, and `missing` what it left out.

- `repos branches <owner/name> --unmerged --before-time 90d`: stale branches whose work never landed.
- `repos force-pushes <owner/name> --since 30d`: force pushes and the commits each one dropped.
- `repos stats <owner/name> --since 90d`: pull request age, time to review and merge, review load, issue close time,
  check failures, release gaps.
- `people activity <login> --since 14d`: what one person did in the owner's repositories.
- `api graphql '<query>' --variables '<json>'`: any other read in one GraphQL request; writes, code and diffs are
  refused.
