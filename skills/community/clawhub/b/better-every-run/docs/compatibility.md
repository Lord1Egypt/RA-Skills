# Where to find Better Every Run

The skill name is `ber`. The repository and ClawHub slug are `better-every-run`. The installer can use the shorter name for the directory.

| Client checked | What to look for |
| --- | --- |
| OpenClaw 2026.12.10 | `openclaw skills info ber --json` reports an eligible skill. |
| Codex CLI 0.155.1 | The app server lists `ber` as enabled in the project. Find Better Every Run in the skill picker. |
| Claude Code 2.1.119 | The client registers `ber` in its project commands. Type `/ber` in a fresh session. |
| OpenCode 2.3.2 | The local server's `skill.list` includes the project skill with ID `ber` once plugins finish loading. |

The checks used Node.js 24.22.1 and separate test directories. The skills CLI 1.10.1 installed copies into `.agents/skills/ber` for Codex and OpenCode and `.claude/skills/ber` for Claude Code. OpenClaw discovered the local package under `skills/better-every-run` in its workspace.

These checks cover discovery and local helper execution. They do not measure whether a particular model follows a rule in a later session. That session needs to read the file containing the approved change.

## Check the helper separately

Run this from a scratch project, substituting the path to the installed skill. The helper uses your current working directory for its local store.

```sh
node /path/to/ber/scripts/ber.js fix 'agent forgets to run tests -> report the test result'
node /path/to/ber/scripts/ber.js report
```

The report should show one local correction in a fresh project. If your agent sees an empty report, check which project it used. Keep the helper in its installation directory and run it from your project. Do not copy the lesson store into the installed skill.
