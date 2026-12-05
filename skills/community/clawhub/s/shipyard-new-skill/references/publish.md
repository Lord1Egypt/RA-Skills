# Publishing

Ask before each place. Bump the version on every release: `version` in the `plugin.json` inside `.claude-plugin` and inside `.cursor-plugin` (they must match), plus a "What changed in X.Y.Z" section in the changelog. The plugin screens decide whether there is an update from that number alone, so merged changes without a bump never reach anyone who already installed it. Most places update from git after the first listing.

| Place | Who uses it | How | Automatic after the first time? |
|---|---|---|---|
| Your GitHub repo | everyone | push to the default branch; a tag per version | yes |
| Plugin marketplace (Claude Code only) | Claude Code only | the repo is the marketplace (`.claude-plugin/marketplace.json`); users add it once and get updates | yes |
| The official Claude Code only plugin directory | Claude Code only | a one-time submission form; the student fills it in, you prepare the answers | yes, from git |
| skills.sh | Codex, Cursor and 30 or more other agents | listed from installs with `npx skills add <owner>/<repo>`; nothing to submit | yes |
| `~/.agents/skills` | Codex, Cursor and others | copy the skill folder there, or the skills.sh command | by hand or with an installer |
| Cursor marketplace | Cursor | the manifest in `.cursor-plugin/` in the repo, then a one-time submission form | yes, from git |
| ClawHub (OpenClaw) | OpenClaw | `clawhub publish <skill folder>` after `clawhub login` | each release, one command |
| Hermes | Hermes agent | users add the repo as a tap | yes |
| Awesome lists | readers | one pull request per list, in that list's format | no |

Forms and logins are the student's: never sign in for them or type a password. Prepare the text (name, one-line description, repo link, a screenshot or demo) so they only paste it.

## The developer name on the listing

Without it, the `/plugin` screens say "unknown developer". Set all of these, with the same name and link, and no email (it would be public):

- `.claude-plugin/marketplace.json`: `owner` (`name`, `url`) and, on each entry in `plugins`, `author` (`name`, `url`) plus `homepage`. The marketplace screens read the entry before anything is installed, so the entry needs its own `author`.
- `.claude-plugin/plugin.json`: `author` (`name`, `url`) and `homepage`.
- `.cursor-plugin/plugin.json`: the same `author`.

Use the student's studio or brand name and its website, not a personal name or a GitHub profile. Take the spelling from the student or their website, never from an account display name, which can be wrong. Run `claude plugin validate .` afterwards.

Shipyard's own listing: `6x7 Studios`, `url` `https://6x7.gr`, `homepage` `https://shipyard.6x7.gr`. The maker's own name, where one is needed, is spelled Philippos. `tests/plugin-manifest.test.mjs` checks all of it.

## Check a fresh install before calling a release done

Use an empty home folder, so nothing from your own setup helps:

1. `HOME=<empty folder> claude plugin marketplace add <owner>/<repo>`, then `HOME=<empty folder> claude plugin install <plugin>@<marketplace>`. Both should print a success line, and `claude plugin list` should show the plugin enabled.
2. In an empty project folder, run `HOME=<empty folder> claude -p "/<plugin>:<skill> <a real request>" --allowedTools Read Write Glob "Bash(node:*)"`. The skill should run its script and give a result.
3. Run it again with a plain sentence and no slash command (for quick-sketch: "... sketch the options"). The skill should start on its own.

This only tests what is on the default branch, so test again after the merge. Last run, 2026-11-29 (version 0.9.0): steps 1 to 3 all worked. `/shipyard:quick-sketch` drew two options and a comparison page, and "sketch the options" started the skill by itself and drew three. With no app Playwright, the GIF became an animated SVG, as intended.
