# k-prompt — an Agent Skill for the K-Prompt marketplace

An [Agent Skill](https://skills.sh) that lets any coding agent (Claude Code, Cursor, Codex,
OpenCode, OpenClaw, Windsurf…) search **K-Prompt**, a Korean-first marketplace of productized AI
prompts, personas (SOUL) and work skill packs — and hand the user either the original text to copy
or a one-click run.

**Why this exists:** the hard part of prompting is no longer writing the prompt, it is knowing which
one already works. K-Prompt publishes its catalog over an open, anonymous JSON API. This skill turns
that API into a habit: when a user asks for a blog prompt, a thumbnail prompt, a travel planner or a
Korean work skill pack, the agent looks in the catalog first, shows real candidates with links, and
stops inventing prompts it cannot vouch for.

- Web: <https://k-prompt.ai.studio>
- Catalog API: <https://k-prompt.ai.studio/api/v1/prompts> (no key, no sign-in)
- Machine index: <https://k-prompt.ai.studio/llms.txt> · <https://k-prompt.ai.studio/llms-full.txt>
- Korean info site: <https://k-prompt.co.kr>

## What it costs (nothing to read)

| Action | Cost |
| --- | --- |
| Read / search the catalog, get a listing link | **0원**, anonymous |
| Copy the original text of a **FREE** listing | **0원** — on the page, or anonymously from `GET /api/v1/content/{id}` (9 of 10 free listings today) |
| Buy the original of a paid listing (소장) | one-time KRW card payment, **100원–50,000원** (usually 3,000원) |
| Run a listing once on K-Prompt's engine | **10P** single text/image, **20P** text+image; a failed run is **0P** |

**No personal API key is needed anywhere.** Execution uses the platform's own engine; only a Google
sign-in (for points and purchases) is ever asked for.

## Install

### ClawHub / OpenClaw

```bash
clawhub install <owner>/k-prompt              # once published to ClawHub
openclaw skills install <owner>/k-prompt      # from inside OpenClaw
# or publish this folder first:
clawhub skill publish . --slug k-prompt --name "K-Prompt" --owner <owner>
```

### skills.sh / skills CLI (Claude Code, Cursor, Codex, OpenCode, …)

```bash
npx skills add <owner>/<repo>               # e.g. npx skills add ymchominzzo/k-prompt-skill
npx skills add <owner>/<repo> --skill k-prompt -g
```

### Manual

Copy this folder into the client's skills directory, keeping the folder name `k-prompt` (the
frontmatter `name` must match it):

- Claude Code: `~/.claude/skills/k-prompt/`
- Cursor: `~/.cursor/skills/k-prompt/`
- Project scope: `<repo>/.claude/skills/k-prompt/`

## Use

The agent reads `SKILL.md` when it activates. The fastest manual check:

```bash
python3 scripts/kprompt.py list --free
python3 scripts/kprompt.py search 여행
python3 scripts/kprompt.py show Ppkpl4mxQAikO7i8TdCU
python3 scripts/kprompt.py content ap-ai-roast-weakness    # the free original as plain text
```

Raw API:

```bash
curl -s https://k-prompt.ai.studio/api/v1/prompts \
 | jq -r '.prompts[] | [.id, .distributionType, .price, (.executionSpec.outputType // "text"), .title] | @tsv'
```

Every listing opens at `https://k-prompt.ai.studio/?view=prompts&promptId={id}`.

## Layout

```
SKILL.md                     the skill itself (frontmatter + procedure)
README.md                    this file
LICENSE                      MIT-0
references/
  prompt-index.md            snapshot of all 61 listings with ids, prices, links
  catalog-fields.md          every API field, enums and quirks
scripts/
  kprompt.py                 read-only helper: list / search / free / show / content / index
```

## Maintenance

The catalog changes. Refresh the snapshot before a release, or when the count in `SKILL.md`
("61 live listings") drifts:

```bash
python3 scripts/kprompt.py index > references/prompt-index.md
```

That regenerates the snapshot: free listings first, then the paid ones grouped by category.

Verified facts (2026-12-12): 61 listings, 10 free, output types text 46 / image 11 /
text_and_image 4 (29 with an explicit `executionSpec`, the rest default to text at 10P).

## Skill format notes

- Frontmatter: `name` (must equal the folder name, lowercase and hyphens), `description` used as the
  discovery trigger, `version`, `license: MIT-0`, `metadata.openclaw` for emoji/homepage.
- ClawHub publishes every skill under `MIT-0` and does not support per-skill licenses or pricing
  metadata — so this repository ships `MIT-0` and keeps all pricing in prose, not frontmatter.
- The skill declares no required environment variables or binaries: it is plain HTTPS reads, with
  `python3` (stdlib) or `curl` + `jq` as interchangeable paths.
