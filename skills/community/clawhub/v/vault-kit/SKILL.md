---
name: vault-kit
homepage: https://github.com/KenLuo888/llm-wiki-vault
metadata: {"openclaw":{"emoji":"📚"}}
description: "Chinese: 维护自增长 Markdown/Obsidian 知识库时用：先跑只读报告（孤儿页、待编译队列），再生成目录索引、主题枢纽与大目录 README；生成文件不改，改源头。English: Use when maintaining a self-growing Markdown/Obsidian vault — run read-only reports first (orphans, ingest queue), then generate folder indexes, theme hubs and large-folder READMEs; never edit generated files, fix the source."
---

# vault-kit

Bilingual skill for the vault-maintenance half of [llm-wiki-vault](https://github.com/KenLuo888/llm-wiki-vault).

## Why / 为什么

**English:** A knowledge base that grows itself. Every run finds orphan pages, surfaces uncompiled sources, and regenerates indexes and theme hubs — so the vault gets easier to navigate the longer you use it. Not another folder scheme; a maintenance loop. Essential for anyone who thinks in Markdown.

**中文：** 一个会自己长大的知识库。每次运行都会找出孤儿页、列出未编译原文、重建索引与主题枢纽——用得越久，库越好找。不是又一套文件夹，而是一套维护闭环。凡是用 Markdown 思考的人，人人必备。

## Install / 安装

```bash
clawhub install vault-kit
cp config.example.json vault.config.json
# edit vault / indexDirs / themes, or point VAULT_CONFIG at your config
```

Scripts and `config.example.json` are bundled inside this skill folder. Run every command below from the folder that contains this `SKILL.md` (for example `skills/vault-kit/`). · 脚本与配置样例已随 skill 打包；下面所有命令都在本 `SKILL.md` 所在目录执行（例如 `skills/vault-kit/`）。

## English

**When to use** — the user asks to organize a vault, compile sources, find orphan pages, find uncompiled raw notes, or refresh indexes and theme hubs.

**Workflow**

1. Confirm the vault root and `vault.config.json` (`VAULT_CONFIG` may point elsewhere).
2. Run read-only reports first: `node bin/vault.mjs orphans` and `node bin/vault.mjs queue`.
3. Generate artifacts after the reports look sane: `index`, `themes`, `hubs` (hubs rewrites README files).
4. Report every path touched and every unverified claim.

**Commands**

```bash
node bin/vault.mjs index      # _index.md per configured folder
node bin/vault.mjs orphans    # pages with no inbound wikilinks
node bin/vault.mjs queue      # raw sources not yet compiled
node bin/vault.mjs themes     # wiki theme hubs + backlink blocks
node bin/vault.mjs hubs       # README indexes for large folders
```

**Guardrails**

- A script never promotes `draft` to `current`; only the human decides.
- Generated files (`_index.md`, `theme-*.md`, hub README) are disposable. Fix the source.
- Orphan detection counts links from `Home.md`, `README.md` and `_index.md`.
- Compilation uses four checks: explicit marker, explicit wikilink, filename token overlap, manual allowlist.
- Answer with a path, or say not found. Do not answer from memory.

## 中文

**何时使用** — 用户要求整理知识库、编译资料、找孤儿页或未编译的 raw，或刷新索引与主题枢纽时。

**流程**

1. 先确认库根目录和 `vault.config.json`（可用 `VAULT_CONFIG` 指向别处）。
2. 先跑只读报告：`node bin/vault.mjs orphans`、`node bin/vault.mjs queue`。
3. 报告正常后再生成：`index`、`themes`、`hubs`（会重写 README）。
4. 报告每个改动路径和每条未核实结论。

**命令** — 同上方代码块，命令一致。

**红线**

- 脚本不得把 `draft` 升成 `current`，只有人能拍板。
- `_index.md`、`theme-*.md`、枢纽 README 都是可重建的；要改就改源头。
- 孤儿统计必须把 `Home.md`、`README.md`、`_index.md` 的入链算进去。
- 判断 raw 是否已编译要四重核对：标记、双链、文件名长词、人工豁免。
- 回答必须给路径；没查到就说没查到，不凭印象编。