---
name: 2cmd-help
description: "Quick reference for 2cmd's modes, skills, and commands. One-shot display."
homepage: https://github.com/2cmddev/2Cmd
license: MIT
---

# 2Cmd Help

Display this reference card when invoked. One-shot, do NOT change mode,
write flag files, or persist anything.

Reply in the user's language, including reports and their headings. Keep code, commands and file names as they are.

## Levels

| Level | Trigger | What change |
|-------|---------|-------------|
| **Hindsight** | `/2cmd hindsight` | Works as usual, without the rules, then suggests improvements. You decide. |
| **Reuse First** | `/2cmd` | The smallest complete change, a check where the logic needs one, and a reply that names what was skipped and any risk. Default. |
| **Pushback** | `/2cmd pushback` | Also questions the request and pushes back before building. |
| **Scout** | `/2cmd scout` | For new features, pages and technology choices: shows up to 3 outside references and waits for the user to choose. Needs web search. |

Level sticks until changed or session end.

## Skills

| Skill | Trigger | What it does |
|-------|---------|--------------|
| **2cmd** | `/2cmd` | Lazy mode itself: least new code, clear replies that name skipped work and risks. |
| **2cmd-review** | `/2cmd-review` | Quality review of a diff: bugs, security, load, missing tests, speed, what to cut. Each finding says what goes wrong and how to fix it. Add `fix` to fix the findings, `commit` to also commit, `push` to also push. |
| **2cmd-audit** | `/2cmd-audit` | The same quality review for the whole repo, ranked. |
| **2cmd-debt** | `/2cmd-debt` | Harvest `shortcut:` comments into a tracked ledger. |
| **2cmd-gain** | `/2cmd-gain` | Measured-impact scoreboard: less code, less cost, more speed. |
| **2cmd-help** | `/2cmd-help` | This card. |

In Codex CLI and the IDE extension, invoke skills with `$2cmd:2cmd`,
`$2cmd:2cmd-review`, or `$2cmd:2cmd-help`. Claude Code and OpenCode use the
slash-command forms above (OpenCode ships all six as slash commands).

## Deactivate

Say "stop 2cmd" or "normal mode". Resume anytime with `/2cmd`.
`/2cmd off` also works.

## Update or turn off 2Cmd

- Update: new versions come out on https://2cmd.dev. Copy the install command there and run it again. In DSH, Paseo and the 2Cmd apps, "Check for updates" in 2Cmd's settings compares versions first.
- Turn off or remove: each tool does it for its plugins. Claude Code: `/plugin`, then 2cmd under Installed. DSH and Paseo: their Plugins page. Codex, Gemini CLI, Qwen Code, OpenCode and the others: their own plugin or extension command.
- The 2Cmd apps for Codex, ZCode, Orca and T3 Code: the 2Cmd on switch at the top of 2Cmd's settings puts back the app's own message box.

## Band (Claude Code)

`/2cmd band` hides the band above the prompt, the same command brings it back.
`/2cmd band on` and `/2cmd band off` set it directly. The level stays.
`/2cmd band import` adds your past Claude Code sessions (cost, agent time, tokens) to the board.

## Configure Default Mode

Default mode = `reuse`, auto-active every session. Change it:

**Environment variable** (highest priority):
```bash
export TWOCMD_DEFAULT_MODE=pushback
```

**Config file** (`~/.config/2cmd/config.json`, Windows: `%APPDATA%\2cmd\config.json`):
```json
{ "defaultMode": "hindsight" }
```

Set `"off"` to disable auto-activation on session start, activate manually
with `/2cmd` when wanted.

Resolution: env var > config file > `reuse`.

## Update

This is 2Cmd. Run `claude plugin marketplace update 2cmd`, then `claude plugin update 2cmd@2cmd`, and restart Claude Code.

## Language

The panel and board come in 11 languages. Change `language` in the plugin's settings, then restart Claude Code.

## More

Full docs + examples: https://github.com/2cmddev/2Cmd
