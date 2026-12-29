# Repurpose pack

Use when an approved piece should become several standalone formats, such as captions, threads, newsletters, emails, scripts, carousels, articles, or business documents.

## Preconditions

- The source `final.md` exists and its `qa.md` decision is PASS. If not, run QA first or stop.
- `sources.json` exists and every claim in the source is traceable.
- The target list is known. Default target list: caption, thread, newsletter, email, script, carousel. Add or replace with any format from `config/formats.json`.

## Steps

1. Read `references/repurposing.md`, `channels.md`, and the format guide for each target. Load `skills/not-just-x/SKILL.md` for writing and editing.
2. Build a selection matrix: target format, intended channel, the one finding or moment from `final.md`, evidence ids, and format limits.
3. Update `content.json` targets or pass `--targets a,b,c` to `node tools/kit.mjs prompt repurpose --workspace <dir> --targets ...`.
4. For each target not identical to the primary format, write `repurpose/<format>.md` using the matching template structure and language. Each piece stands alone and adds no facts.
5. Check every output:

```text
node tools/kit.mjs check repurpose/<format>.md --format <format> --mode content
node tools/kit.mjs validate .
```

6. Run QA over the pack if requested: verify numbers, names, dates, quotes, and qualifiers against `final.md` and `sources.json`, and check that no piece repeats another piece's job.
7. Hand off the list of files and at most three notes. No publishing.

## Hard rules

- Do not cut the long text mechanically. Select one finding per piece.
- Do not translate labels or language sentence by sentence. Write for that format and audience.
- Do not add hashtags, tags, emoji, engagement bait, or personal stories absent from the source.
- Do not fill a missing fact from memory. Cut or mark a gap.
