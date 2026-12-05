# WeChat Science Writing

An agent skill for researching, writing, revising, formatting, and saving evidence-led science and ideas articles for WeChat Official Accounts.

## What It Does

- Finds and verifies papers, DOI metadata, retractions, and open-access figures
- Turns evidence into a reader-focused long-form structure
- Improves titles, openings, section logic, mobile rhythm, and conclusions
- Removes common AI-writing patterns
- Produces WeChat-ready HTML segments
- Optionally prepares a cover and saves a draft with browser automation

It does not impose a publication name, fixed brand, fixed heading format, fixed ending, or fixed cover design.

## Install

With Skills CLI:

```bash
npx skills add StevePan-912/wechat-science-writing -g
```

With ClawHub:

```bash
npx clawhub install wechat-science-writing
```

Manual use: copy this directory into your agent's skills directory.

## Requirements

- Python 3.10 or newer for the helper scripts
- Pillow for `scripts/compose_cover.py`
- A browser automation tool only when saving to the WeChat draft box
- WeChat editor login when browser draft actions are requested

## Example Prompts

```text
Use $wechat-science-writing to research and draft a 4000-word WeChat article about AI and scientific discovery.
```

```text
Use $wechat-science-writing to fact-check, edit, and prepare this Markdown article for a WeChat draft.
```

```text
Use $wechat-science-writing to format this article, create a 2.35:1 cover, and save it to the draft box.
```

## Structure

```text
SKILL.md
agents/openai.yaml
references/
  editor-workflow.md
  paper-research.md
  style-guide.md
  writing-craft.md
scripts/
  compose_cover.py
  prepare_wechat_segments.py
```

## Safety and Rights

Use only lawful full-text sources and figures with clear reuse permission. The skill defaults to saving a draft, not public publishing.

## License

MIT
