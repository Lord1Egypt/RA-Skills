<div align="center">

# Skill Dispatcher

**Get your AI to actually use the skills you installed.**

It indexes every skill you have installed. Before each task, the AI checks the index, picks the skills that fit, says how it will use them, and then starts.

[Website and live demo](https://yun-baibai.github.io/skill-dispatcher/en/) · [Skill library demo](https://yun-baibai.github.io/skill-dispatcher/demo.html?lang=en) · [Case study (Chinese)](docs/case-study.md) · [中文](README.md)

[![test](https://github.com/Yun-BaiBai/skill-dispatcher/actions/workflows/test.yml/badge.svg)](https://github.com/Yun-BaiBai/skill-dispatcher/actions/workflows/test.yml)
![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-2c3c86)
![zero dependencies](https://img.shields.io/badge/dependencies-zero-2c3c86)
[![MIT](https://img.shields.io/badge/license-MIT-e3b65a)](LICENSE)
[![skills.sh](https://img.shields.io/badge/skills.sh-npx%20skills%20add-111111.svg)](https://www.skills.sh/yun-baibai/skill-dispatcher/skill-dispatcher)

<img src="docs/images/landing-hero-en.png" alt="Hero demo: picking the right skill out of a wall of installed skills" width="900">

</div>

## Why

Once you have dozens or hundreds of skills, most of them sit unused. Most agents only remember a skill when your wording happens to match its description.

Skill Dispatcher does not install new skills. It makes the ones you already have get used:

- **Checks the index first.** Ask for "a quarterly review deck" and the agent searches the index, says "using the pptx skill, it produces a real .pptx file", and then starts.
- **A short look, not the whole thing.** The purpose line from `--find` often settles it; otherwise `--peek <name>` shows purpose, sections, opening, scripts and path in a few hundred words. Empty stubs, mismatched templates and skills with missing dependencies are dropped on the spot. Only the chosen skills are read in full.
- **Splits multi-step tasks into stages**, one main skill per stage, and says up front which stage has no fitting skill and what it needs from you.
- **A skill library you can see.** Building the index also writes `SKILLS-LIBRARY.html`, a local page to search everything you have installed. "Most used" sorts by use count; "Never used" lists what you installed but never touched, handy for cleanup.
- **Health check.** Duplicate names, broken links and folders without a `SKILL.md` are reported on every rebuild.

Works with Claude Code, Codex, Gemini CLI, Cursor, Trae and any other agent that reads `SKILL.md`. Needs only Python 3, no other dependencies.

## Install in one step: send this to your agent

No commands to remember. Copy this and send it to the AI tool you use; it knows where its own skills folder and instructions file are, and installs it itself:

```text
Please install the skill-dispatcher skill: https://github.com/Yun-BaiBai/skill-dispatcher
1. Download this repository into your global skills folder, in a folder named skill-dispatcher. Without git, download the ZIP and unzip it.
2. Add this line to your global instructions file (for example CLAUDE.md, AGENTS.md, GEMINI.md, or the user rules in your settings):
When starting a task and no skill in your list is an obvious fit, or you are unsure which one applies, read skill-dispatcher's SKILL.md and follow its routine to search the skill index; when you do, say which skills you will use before starting and log the result in its SKILLS-NOTES.md.
3. Rebuild the skill index as its SKILL.md describes, then tell me how many skills I have, which look broken, and where the skill library is.
If you do not support skills (SKILL.md), just tell me instead of forcing it.
```

Restart your AI tool once afterwards so the rule takes effect. Then work as usual; after installing new skills, say "rebuild the skills index".

## Installing it yourself

If you would rather not hand it to the agent, or want to see exactly what it does, follow these three steps.

### 1. Put the folder in your skills directory

**Recommended (one command across agents via `skills.sh`):**

```bash
npx skills add Yun-BaiBai/skill-dispatcher
```

Or place the folder manually in your tool's skills directory:

| Tool | macOS / Linux | Windows |
| --- | --- | --- |
| Claude Code | `~/.claude/skills/` | `%USERPROFILE%\.claude\skills\` |
| Codex / generic | `~/.agents/skills/` | `%USERPROFILE%\.agents\skills\` |
| Gemini CLI | `~/.gemini/skills/` | `%USERPROFILE%\.gemini\skills\` |
| Cursor | `~/.cursor/skills/` | `%USERPROFILE%\.cursor\skills\` |

For other tools, use their own skills folder; if unsure, ask the agent.

```bash
git clone https://github.com/Yun-BaiBai/skill-dispatcher ~/.claude/skills/skill-dispatcher
```

```powershell
git clone https://github.com/Yun-BaiBai/skill-dispatcher "$env:USERPROFILE\.claude\skills\skill-dispatcher"
```

No git? Use **Code → Download ZIP**, unzip, rename the folder to `skill-dispatcher`, and move it into the folder above.

### 2. Add one line to your agent's global instructions (don't skip)

```text
When starting a task and no skill in your list is an obvious fit, or you are unsure which one applies, read skill-dispatcher's SKILL.md and follow its routine to search the skill index; when you do, say which skills you will use before starting and log the result in its SKILLS-NOTES.md.
```

| Tool | Where |
| --- | --- |
| Claude Code | `~/.claude/CLAUDE.md` |
| Codex | `~/.codex/AGENTS.md` |
| Gemini CLI | `~/.gemini/GEMINI.md` |
| Cursor | Settings → Rules → User Rules |

No skill can force itself to run. Without this line, the agent only remembers the dispatcher when your wording happens to match its description.

### 3. Build the index

Say **"rebuild the skills index"**. Within seconds the agent tells you how many skills you have and which look broken, and writes the skill library:

<img src="docs/images/skill-library-en.png" alt="Skill library: search your installed skills by what you want to do" width="900">

## Case study

[The dispatcher picked design skills to redesign its own website](docs/case-study.md) (Chinese). In brief:

- Out of 138 installed skills it found 7 candidates, read only the top of each, and chose `impeccable` plus `ui-ux-pro-max`, saying why the others were dropped.
- `impeccable` named the first version's problem: cream ground, serif headline and terracotta accent, the most common AI default look.
- The page was rebuilt, reviewed by an independent agent, fixed, and each skill's result was logged to the notes.

The case study also covers a routing test on 1,613 skills.

## Running the script yourself

Use `python` or `py` instead of `python3` on Windows.

```bash
python3 scripts/index_skills.py --list-default-roots          # which folders get scanned
python3 scripts/index_skills.py --write-index                 # build or rebuild the index and the library page
python3 scripts/index_skills.py --check                       # is the index out of date? (exit code 1 if so)
python3 scripts/index_skills.py --find "edit a video"         # the skills most related to a task, best first (6 by default)
python3 scripts/index_skills.py --peek pptx                   # a short look at one skill
python3 scripts/index_skills.py --search-online "remove image background"   # skills on skills.sh that fill a gap (lists only, installs nothing)
python3 scripts/index_skills.py --write-index ~/my-skills     # add a custom folder; later rebuilds keep it
python3 scripts/index_skills.py ~/my-skills                   # scan one folder, print JSON
```

The script only reads your skills and never changes a skill's files. It follows links only at the top level of a skills dir, never inside a skill repo, so a repo cannot steer the scan elsewhere on the disk or pull a private file into the index. The only files it writes are `SKILLS-INDEX.md`, `SKILLS-LIBRARY.html` and `.skills-inventory.json` in its own folder, and only with `--write-index`.

## How is this different from agent-token-saver-skill-router?

[agent-token-saver-skill-router](https://github.com/Supersynergy/agent-token-saver-skill-router) also indexes installed skills and routes tasks to them, but it aims to cut prompt tokens: a script scores skills by keyword and returns zero or one by default. Skill Dispatcher aims to get forgotten skills used: `--find` ranks candidates, then the agent takes a short look (`--peek`) where unsure and decides, announces the plan and logs notes. Its scorer treats a whole Chinese sentence as one word; ours cuts Chinese into two-character pieces and maps common words across languages. On the same computer's skill library (it scanned 170 skills, the dispatcher 139; `pptx` was in both), for "make a quarterly review PowerPoint deck" it picked `receiving-code-review`, while `--find` ranked `pptx` first; for the same request in Chinese it picked nothing.

We borrowed three of its good ideas in v0.3.0: down-weighting words that many skills share, preferred skills that win close calls, and skipping backup or disabled skill folders.

## Languages

It works in any language. The agent answers in the user's language and writes notes in it. Script output, the index and the skill library are in English or Chinese to match the system (`--lang en` / `--lang zh` to choose). When searching, the agent always tries English keywords too, since most skills are described in English, so requests in Japanese, Spanish and others still find them. In `SKILLS-NOTES.md`, `- Preferred` and `- 首选` both mark a preferred skill.

## Token cost

Idle, the dispatcher costs only its one-line description in the skill list (about 140 tokens). A routing pass reads SKILL.md (about 1,600 tokens), one or two `--find` results (about 350 each) and a `--peek` per unsure candidate (300–400 each): roughly 3,000 tokens in total. Rebuilding, note-keeping and online search instructions live in `reference/` and are read only when needed.

## Limits

- When a skill in the agent's list is an obvious fit (`pptx` for a deck), the agent uses it directly and skips the index. That is by design: the dispatcher is for the skills that are easy to forget. In our tests, even a rule saying "always check the index" was skipped in that case; forcing it every time needs a Claude Code prompt hook.
- It can miss a skill whose description is vague. When nothing fits, the agent says so.
- The index is a snapshot: rebuild after installing or removing skills (`--check` tells you).
- It does not judge skill quality, and it never installs a skill on its own. When nothing installed fits, it searches skills.sh (sending only a few English keywords) and lists candidates; the user decides what to install.
- Use counts come from local Claude Code, Codex and Antigravity session logs (honoring `CLAUDE_CONFIG_DIR` and `CODEX_HOME`). Only counts and dates are kept, never log text; turn it off with `--no-usage`.
- Skills bundled inside Claude Code plugins live elsewhere and are not indexed (Claude still sees them).
- With only a dozen skills you probably don't need it: most agents already show every skill's description to the model.

## License

[MIT](LICENSE)
