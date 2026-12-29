# Chinese language pack (zh)

This pack adds Simplified Chinese as a workspace language (`--lang zh`). It covers workspace templates and editorial notes. The sentence-level anti-slop and humanizer rules belong to the vendored `not-just-x` skill: read `skills/not-just-x/SKILL.md` (from this file: `../../skills/not-just-x/SKILL.md`) and the Chinese language reference it names, normally `skills/not-just-x/references/language/chinese.md`. Do not copy or reinterpret those rules here.

## Start a Chinese workspace

```text
node tools/kit.mjs init ./campaign --lang zh --format article --channel blog --title "社区维修站"
node tools/kit.mjs prompt draft --workspace ./campaign
```

Templates in `templates/zh/` use Chinese brief headings accepted by `validateBrief`: 目标, 受众, 格式与渠道, 语言与语域, 核心信息, 证据与来源, 行动号召, 限制条件, 成功指标. The QA template keeps the machine-readable `Decision: PASS` line; `tools/kit.mjs validate` accepts `Decision: PASS` and rejects `REVISE` or `BLOCKED`.

## Editorial notes

- Choose Simplified or Traditional Chinese from the brief and keep it consistent. The `not-just-x` reference currently targets Simplified Chinese; do not silently mix scripts.
- Keep one register through the piece. Formal documents keep complete sentences and standard terms; social posts can be direct without becoming slangy.
- Write numbers, dates, names, and units exactly as the source gives them. Chinese word counts in `tools/kit.mjs` count each Han character as one unit, so format limits are stricter than English word counts. Check the format contract and adjust length.
- Headings for structured formats use the English or Indonesian section aliases in `config/formats.json` unless a Chinese alias is listed there. Article, caption, thread, carousel, and script formats are language-neutral; use the required headings and keep Chinese body text natural.
- Keep citations, links, and source notes next to the claim. Do not add Chinese-language sources that were not opened.
- Punctuation follows Chinese usage: full-width commas and periods in prose, no space before punctuation, and consistent quotation marks. Keep code, URLs, and file paths in their original form.

## Boundaries

- The language pack contains no personal data, recordings, or third-party assets.
- Official evaluation sets remain English and Indonesian. Changing a case or adding a Chinese evaluation case requires the normal freeze and review process in `evals/README.md`.
- `not-just-x` updates arrive through the normal sync workflow; do not edit vendored files by hand.
