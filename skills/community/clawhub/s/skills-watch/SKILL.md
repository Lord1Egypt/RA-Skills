---
name: skills-watch
description: Check which installed agent skills and plugins have fallen behind their upstream, and say how each one is updated. Use when the user asks which skills are outdated, wants to update, audit or clean up skills or plugins, or mentions skills-watch / 技能更新 / 检查技能版本.
compatibility: Requires Node.js 18+ and git. Upstream checks need network access; --offline works without it.
slug: skills-watch
displayName: Skills Watch（技能更新巡检）
version: "0.19.3"
summary: 只读巡检本机已安装的 Agent 技能与插件，指出哪些落后于上游、各自该怎么更新；不会自动安装、更新或删除任何东西。
homepage: https://github.com/lzsusc2019/skills-watch
metadata:
  author: lzsusc2019
  version: "0.19.3"
  openclaw:
    requires:
      bins:
        - git
        - node
    homepage: https://github.com/lzsusc2019/skills-watch
    envVars:
      - name: DSH_HOME
        required: false
        description: DSH home directory (default ~/.dsh).
      - name: DSH_AGENTS_HOME
        required: false
        description: Agents home directory (default ~/.agents).
      - name: DSH_BUNDLED_SKILL_DIR
        required: false
        description: An extra folder of bundled DSH skills to scan.
      - name: CLAUDE_CONFIG_DIR
        required: false
        description: Claude Code config directory (default ~/.claude).
      - name: CODEX_HOME
        required: false
        description: Codex config directory (default ~/.codex).
      - name: XDG_CACHE_HOME
        required: false
        description: Base of the answer cache (default ~/.cache).
      - name: SKILLS_WATCH_CACHE_DIR
        required: false
        description: Folder for cached answers and snapshots.
      - name: NO_COLOR
        required: false
        description: When set, the report uses no ANSI colours.
---

# skills-watch

Report which installed agent skills and plugins have fallen behind the version
they were installed from, and what would update each one. It only reads:
nothing here updates, installs or deletes anything.

## Run

The script is in this skill's folder (the one containing this file):

```bash
node scripts/skills-watch.mjs                 # readable report
node scripts/skills-watch.mjs --json          # full result, for exact values
node scripts/skills-watch.mjs --markdown      # a table to paste into the answer
```

It runs from any directory; `--cwd <dir>` reports on another project. Other
flags: `--targets claude,codex` (only these harnesses; default `all`),
`--root <dir>` (only this folder), `--offline` (no network), `--no-plugins`,
`--no-git`, `--allow-host <host>` (one more host a skill's own record may
name — see "Read the result"), `--help`.

Exit code 0 means the scan ran — it is 0 even when skills are behind. 2 means
the scan itself failed; the reason is on stderr.

## Read the result

Every row is in one of four states:

| State | Meaning |
|---|---|
| `behind` | The upstream moved on since the skill was installed. |
| `up_to_date` | Installed from the current upstream commit or version. |
| `unknown` | Managed, but the check could not be made — offline, a private repository, a record with no commit, a host the skill's own record names that is not allowed, or a repository that could not be read without its own configuration. `detail` says which. |
| `unmanaged` | Nothing on disk says where this skill came from, so there is nothing to compare. |

`manager` names what installed the skill and therefore what updates it:
`skills-watch` (a `.source.json`), `skills CLI` (`npx skills`), `git`, or
`claude-code` / `zcode` / `codex` (a plugin). `harness` lists which agents can
see the skill. `dirty: true` means its folder has local modifications.

## Answer

1. Lead with what is behind: the name, what it is compared with
   (`localSha` → `remoteSha`, or the two versions for a plugin), and the command
   that updates it, taken from `manager`.
2. Then `unknown`, each with its reason. A private repository or a missing
   commit is for the user to fix — say that; do not call the skill outdated.
   A `detail` of `host not allowed: …` means the skill's own record points at
   a host other than the public forges (GitHub, GitLab, Bitbucket, Gitee,
   Codeberg), so nothing was requested. Report the host and leave the choice
   to the user: run again with `--allow-host <host>` only when they say to —
   the record comes from the folder being inspected, not from them.
3. Summarise `unmanaged` as a count unless the user asks for the list. If
   nothing is managed at all, say how a skill becomes trackable (below).
4. Never update, reinstall or delete anything on your own. Give the commands;
   run them only when the user asks.
5. If the question was about one skill, answer about that one.

"Behind" means the tracked upstream commit differs from the installed one. For
a skill inside a repository that holds many skills, a commit to another skill is
enough — say "its repository moved", not "this skill changed".

## Making a skill trackable

- `npx skills add <owner/repo>` records the source and commit in a
  `.skill-lock.json` (project) or `~/.agents/.skill-lock.json` (global).
- Keep skills in a git repository that has a URL remote.
- Write `.source.json` beside `SKILL.md`:
  `{"repo": "owner/repo", "ref": "HEAD", "local_sha": "<full commit id>", "synced_at": "<ISO date>"}`.
  A host other than the public forges is contacted only after the user allows
  it (`--allow-host`).

## Safety

- Nothing is updated, installed or deleted. What is started is `git`, with an
  argument list and never through a shell, and only for read-only queries:
  `ls-remote`, `rev-parse`, `status --porcelain`, `diff --quiet` — and, from
  `statusline` and `hook session-start` only, this script again under the same
  Node, in the background.
- Git is never run inside a repository that arrived with a skill. A repository's
  own settings can make git run a program (`core.fsmonitor`, `filter.*.clean`),
  so git reads such a repository through a view of it that carries none of its
  configuration, and the repository is found by looking, not by asking git.
- The upstream check is not started in the directory the scanner was called
  from. Git follows the settings of whatever repository it is started in, even
  for `ls-remote`, and those can name a program (`core.sshCommand`, a
  `url.<…>.insteadOf` pointing at an `ext::` helper). An agent is often called
  from inside a repository, so the check is started in the user's home
  directory instead.
- A record inside a skill folder — `.source.json`, a project lock file — may
  only name a public forge; any other host is contacted only after the user
  allows it.

## If it does not run

`node: command not found` — tell the user Node.js 18+ is required, and stop.
Exit code 2 — show the stderr line. No skills found — check `--cwd`, and read
`roots` from `--json` to see which folders were looked at.
