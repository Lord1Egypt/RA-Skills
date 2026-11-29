# Contributing to email-to-calendar

Contributions are welcome. The full development process (Definition of Done, requirements,
ADRs, CI) is in [CLAUDE.md](CLAUDE.md); this is the short version.

## Development setup

Clone the repository anywhere; the skill needs only `python3`, `bash` and `jq`. To try your
checkout as an installed skill, link or copy it into your OpenClaw skills directory
(by default `~/.openclaw/workspace/skills/email-to-calendar/`).

## Before opening a pull request

1. Run `script/verify`: it checks every wrapper's shell syntax, runs the unittest suite and the
   requirement/doc check. Everything must pass.
2. Bump `version` in the `SKILL.md` frontmatter, the single source of truth for the version:
   PATCH for fixes and tweaks, MINOR for features, MAJOR for breaking changes to the scripts or
   workflow.
3. Add a dated entry to `CHANGELOG.md` in the existing format.
4. Update `docs/requirements.md` and the docs your change touches.
5. Commit only the files you changed (`git add <paths>`, then review `git status` and
   `git diff --cached`), branch from `main`, and open a pull request against `main`. Fill in the
   PR template; CI must be green before merging.

## Publishing to ClawHub

The maintainer publishes merged versions from `main`; contributors do not. With the CLI
(`npm i -g clawhub`, Node >= 22) and a one-time `clawhub login`:

```bash
clawhub skill publish . --version X.Y.Z --slug email-to-calendar --dry-run
clawhub skill publish . --version X.Y.Z --slug email-to-calendar
```

`.clawhubignore` keeps development files (`CLAUDE.md`, `docs/`, `script/`) out of the published
skill. Never add a `package.json` with an `openclaw` key: the CLI then treats the repository as
a plugin and refuses to publish it as a skill. Skill metadata lives in the `SKILL.md`
frontmatter.

## File structure

| Path | Purpose |
|------|---------|
| `SKILL.md` | Main skill instructions (read by agents) |
| `SETUP.md` | User configuration guide |
| `BOOT.md` | Self-bootstrapping instructions |
| `CHANGELOG.md` | Version history |
| `LICENSE` | MIT license |
| `scripts/` | Shell script wrappers |
| `scripts/utils/` | Python utility modules |
| `scripts/tests/` | Unit tests |
| `references/` | Reference documentation |
| `docs/` | Requirements, architecture, ADRs, lessons (not published) |
| `script/` | Development scripts: verify, process checks (not published) |

## Testing

Tests use Python's built-in `unittest` module (no pip install required).

```bash
# Run all tests
./scripts/run_tests.sh

# Run a specific test file (via the runner)
./scripts/run_tests.sh test_date_parser

# Run with verbose output
python3 -m unittest discover -s scripts/tests -v
```

## Code style

- Shell scripts are thin wrappers that delegate to Python utilities
- Python utilities are in `scripts/utils/`
- Keep SKILL.md concise - move detailed docs to `references/`
