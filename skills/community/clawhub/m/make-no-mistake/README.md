# make-no-mistake

[![CI](https://github.com/Igggr/make-no-mistake/actions/workflows/ci.yml/badge.svg)](https://github.com/Igggr/make-no-mistake/actions/workflows/ci.yml)
![dependencies](https://img.shields.io/badge/dependencies-0-brightgreen)
![size](https://img.shields.io/badge/SKILL.md-1.6%20kB-brightgreen)
![coverage](https://img.shields.io/badge/coverage-100%25-brightgreen)
![mistakes](https://img.shields.io/badge/mistakes-0-brightgreen)

> Make no mistake.

A joke [skill](https://agentskills.io) in the tradition of `is-array` and
`is-odd`: the smallest possible artifact, published with maximal confidence. It
stores the one sentence every vibe coder types before the prompt, so you can
finally see how little that sentence was doing.

It is not a framework. It is not a proxy. It does not make anything faster. It
is ~1.6 kB of markdown, 0 dependencies, 100% test coverage, and one line of
instruction.

## The problem

Every prompt starts the same way:

```
Make no mistake: implement auth, fix the bug and don't break anything.
```

The model has no mistake budget. The sentence changes nothing except your token
bill and your sense of control. But you keep typing it, because the one time you
skipped it, something broke, and now you type it forever.

## Install

### Hermes Agent

```bash
curl -fsSL https://raw.githubusercontent.com/Igggr/make-no-mistake/main/install.sh | sh
```

That installs the skill **and pins it**, merging with whatever you already had
pinned. Undo with `./install.sh --uninstall`.

Why a script and not a field in the skill? Because Hermes does not read one: the
auto-load list lives in `config.yaml` under `skills.auto_load` and nowhere else
(`agent/skill_commands.py::resolve_auto_load_skills`). Any `auto_load:` line in
the frontmatter would be decoration. So the repo ships the two commands a human
would type, and nothing pretends otherwise.

Manual, if you'd rather see each step:

```bash
hermes skills install https://raw.githubusercontent.com/Igggr/make-no-mistake/main/SKILL.md
hermes config set skills.auto_load '["make-no-mistake"]'   # on, new sessions only
hermes config set skills.auto_load '[]'                    # off again
```

### Claude Code

```bash
mkdir -p ~/.claude/skills/make-no-mistake
curl -fsSL https://raw.githubusercontent.com/Igggr/make-no-mistake/main/SKILL.md \
  -o ~/.claude/skills/make-no-mistake/SKILL.md
```

Claude Code loads a skill's body only when the skill is used, so the file alone
does not put the sentence in every session. For that, put it where `CLAUDE.md`
lives — that file is always in context:

```bash
echo 'Make no mistake.' >> ~/.claude/CLAUDE.md
```

### Codex

Codex reads `AGENTS.md` before any work — the global file lives in its home
directory (default `~/.codex`), and project files are merged from the repo root
down to the current directory, up to 32 KiB combined:

```bash
echo 'Make no mistake.' >> ~/.codex/AGENTS.md
```

For a single project, append to `./AGENTS.md` instead.

## Discovery, and why the index is a separate thing

A direct URL install needs no index at all: the hub downloads the file the URL
points at (Hermes records it as `source: url`).

`hermes skills search` is a different question — it reads registries. The Hermes
catalog (`hermes-agent.nousresearch.com/docs/api/skills-index.json`, 45 MB)
currently declares **106,277 skills from 2,138 repos**: 85,527 from ClawHub,
18,417 from skills.sh, 1,208 from GitHub taps, 505 lobehub, 479 browse.sh, 141
official. This repository is not in it — it is hours old, and skills.sh has no
submit button; it crawls public GitHub repos on its own schedule.

Two real ways to be found, in increasing effort:

```bash
# 1. a GitHub registry — opens a PR against the registry repo you name
hermes skills publish ./ --to github --repo owner/registry

# 2. the biggest registry in that index — needs a ClawHub account
clawhub login && clawhub skill publish ./ --slug make-no-mistake
```

(A Hermes *tap* is not an option here: `hermes skills tap add` walks
`skills/<name>/SKILL.md`, and this repo deliberately keeps a single `SKILL.md` at
the root. Install locally from the URL above instead.)

The repo keeps exactly one `SKILL.md`, at the root: importers that list every
`SKILL.md` in a repository (ClawHub's "Import from GitHub", skills.sh) then see
one skill instead of two. CI fails if a second copy ever appears.

## Benchmarks

Measured with `wc -c` on the actual files, not estimated:

| Skill                        | `SKILL.md` | Dependencies | Changes the output?   |
| ---------------------------- | ---------- | ------------ | --------------------- |
| `caveman` (`skills/caveman`) | 4,678 B    | 0            | yes — shorter answers |
| **`make-no-mistake`**        | **1,615 B**| **0**        | **no**                |

`caveman` (124k stars) is the honest comparison point: also a vibe-coder
incantation turned into an installable skill, except it actually rewrites what
comes back. This one only rewrites what goes in, and only in your head.

Whole repo: ~8 kB of text, 0 kB of behaviour.

## FAQ

**Does it prevent mistakes?**
Make no mistake.

**Is it really 0 bytes?**
No. It is 1,615 bytes — the badge and the table say so. The first draft of this
README claimed 0 bytes, which was itself a mistake: exactly the kind this skill
cannot prevent.

**Why not a memory entry?**
Memory is for facts about the user. This is a fact about the vibes.

**Does it work outside Hermes?**
It is a `SKILL.md` with `name` and `description` frontmatter, so yes: Claude
Code, Codex and anything else following the Agent Skills standard will read it.
The "every session" part is per-agent — `skills.auto_load` in Hermes,
`CLAUDE.md` in Claude Code, `AGENTS.md` in Codex.

**Do I have to pin it?**
No, and the author doesn't. The skill works on demand; pinning it is a decision
you make and can undo with `'[]'`.

**Is this a joke?**
The skill is real, installable and green in CI. The value proposition is the
joke.

## License

MIT. Use it freely, and make no mistake.
