---
name: chat-inbox
homepage: https://github.com/KenLuo888/llm-wiki-vault
metadata: {"openclaw":{"emoji":"🗂️"}}
description: "Chinese: 把任意聊天通道（微信/Telegram/Slack/Discord/webchat 等）的入站消息采集并分拣到 Markdown 收件箱时用：JSONL 采集 → 规则分拣 → 待办/工作/生活/想法；含 audit、selftest、纠错与排障。English: Use when capturing inbound messages from any chat channel (WeChat, Telegram, Slack, Discord, webchat) and triaging them into Markdown inbox drawers — JSONL capture, rule-based triage, todo/work/life/ideas sections, with audit, selftest, correction and troubleshooting."
---

# chat-inbox

Bilingual skill for the one-entry inbox half of [llm-wiki-vault](https://github.com/KenLuo888/llm-wiki-vault). **WeChat is an example, not a requirement.**

## Why / 为什么

**English:** A knowledge base that grows itself starts with capture. One entry, many drawers: every message from every channel lands in append-only JSONL first, then gets sorted into todo / work / life / ideas — with an audit trail and a path for every item. Essential for anyone who lives in chat and thinks in Markdown.

**中文：** 会自己长大的知识库，从「先接住」开始。一个入口，多个抽屉：所有通道的消息先落只增 JSONL，再按待办 / 工作 / 生活 / 想法分拣——每条都有路径、可审计。凡是在聊天里做决定、用 Markdown 想事情的人，人人必备。

## Install / 安装

```bash
clawhub install chat-inbox
cp config.example.json vault.config.json
# optional capture plugin:
openclaw plugins install --link "<skill-dir>/plugin/chat-inbox" --force
```

Scripts, the config example, and the optional OpenClaw plugin are bundled inside this skill folder. Run every command below from the folder that contains this `SKILL.md` (for example `skills/chat-inbox/`). · 脚本、配置样例和可选采集插件都已随 skill 打包；下面所有命令都在本 `SKILL.md` 所在目录执行（例如 `skills/chat-inbox/`）。

## English

**When to use** — the user wants messages from one or more chat channels archived into drawers, a todo list, or a daily inbox page.

**Pipeline**

```
inbound message -> JSONL (append-only, fail-open) -> rules/prefixes -> Markdown drawers -> human review
```

**Channel-agnostic** — the triage script reads `<captureRoot>/<channel>/raw-YYYY-MM-DD.jsonl` for every name in `inbox.channels`. Use `telegram`, `slack`, `discord`, `webchat`, `wechat`, or anything else. With multiple channels, lines are labelled with their source.

**Commands**

```bash
cd <skill-dir>                 # folder containing this SKILL.md
node bin/vault.mjs triage
node scripts/inbox-triage.mjs --audit
node scripts/inbox-triage.mjs --selftest
node scripts/inbox-triage.mjs --dry-run
```

**Rules**

- Prefixes are deterministic: `w:` work, `l:` life, `t:` todo, `i:` idea. No prefix falls back to keyword rules.
- Every archived item gets a receipt with a path. No path means not filed.
- Generated pages are disposable; correct the rules or the raw input, never the output.
- Audit invariant: `rawRows = ignored + filed + unparsed`. Exit code 2 means malformed rows.
- Any producer can append JSONL; OpenClaw is optional.

## 中文

**何时使用** — 用户要把一个或多个聊天通道的消息归档成抽屉、待办清单或当日收件箱页时。

**流水线**

```
入站消息 -> JSONL（只增、fail-open）-> 规则/前缀 -> Markdown 抽屉 -> 人验收
```

**不限微信** — 分拣脚本按 `<captureRoot>/<channel>/raw-YYYY-MM-DD.jsonl` 读取，`inbox.channels` 里写什么就分什么。多个通道时每行标出来源。

**命令** — 同上方代码块。

**规则**

- 前缀是确定性开关：`w:` 工作、`l:` 生活、`t:` 待办、`i:` 想法；无前缀才走关键词。
- 每条归档必须带回执和路径；没有路径 = 没归档。
- 生成页可丢弃；改规则或改 raw，不手改输出。
- 对账恒等式：`rawRows = ignored + filed + unparsed`；退出码 2 表示有坏行。
- 任何工具都能追加 JSONL 接入，OpenClaw 不是必须的。