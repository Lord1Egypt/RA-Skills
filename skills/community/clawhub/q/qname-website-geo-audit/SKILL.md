---
name: website-geo-audit
displayName: "网站 GEO 体检：AI 搜索可见性审计"
description: "输入一个公开网址，按 65 条规则检查网站能否被搜索引擎和 AI 搜索抓取、解析和引用，输出分数、证据和按收益排序的修复清单；可选生成 llms.txt 与 FAQ。只读不改站，不承诺排名；随附 Node.js CLI 本地运行。"
license: Apache-2.0
version: 1.0.0
compatibility: "本地审计需要 Node.js 18+ 和随附 CLI；不修改站点，不需账号或 API Key。只读扫描公开 http(s) 站点。"
---

# 网站 GEO 体检：AI 搜索可见性审计

AI 搜索为什么找不到你的网站？是正文靠 JavaScript 才出现、robots 把检索机器人挡在门外，还是页面缺少能让答案引擎直接引用的结构和证据？

给我一个公开网址，我会在本地运行 `dsh-geo` CLI，抓取页面和 `robots.txt`、`sitemap`、结构化数据，按 **65 条规则、5 个维度**输出可复现的体检分数、实际证据、平台参考分，以及一份按「改完能涨多少分」排序的修复清单。默认只读，不修改站点，不承诺排名或 AI 引用。

## 可以这样问

> 帮我体检一下 https://example.com，先不要改代码，告诉我最该先修什么。

> 我这个站为什么 AI 搜不到？给我一份 GEO 体检报告，并生成修复清单。

> 上周改完模板了，用上次的参考时间重新扫一遍，对比分数和回归项。

## 你会拿到什么

- 总分（0–100）和等级，以及五个维度：发现性、可解析性、可引用性、实体与信任、机器说明文件。
- 每条规则的通过、部分通过、失败和证据；不适用项不扣分。
- 可直接打开的 `.dsh-geo/report.md` 和 `.dsh-geo/latest.json`。
- 按预计涨分、修改成本和同根因分组的断点修复清单 `.dsh-geo/fix-plan.md`。
- 历史对比：分数变化、已修复项、回归项和仍未通过项。
- 需要时可生成 `llms.txt` 和从真实问答结构提取的 FAQ JSON-LD。

## 运行方式

技能包内已经带有 `dsh-geo 0.17.1` 的零依赖 CLI（只需要 Node.js 18+）。在工作区根目录运行，报告会写到当前目录的 `.dsh-geo/`：

```sh
node <skill-dir>/scripts/dsh-geo/bin/dsh-geo.js scan https://example.com --save --max-pages 6
node <skill-dir>/scripts/dsh-geo/bin/dsh-geo.js fix-plan
node <skill-dir>/scripts/dsh-geo/bin/dsh-geo.js history
node <skill-dir>/scripts/dsh-geo/bin/dsh-geo.js trend
node <skill-dir>/scripts/dsh-geo/bin/dsh-geo.js diff .dsh-geo/history/<before>.json .dsh-geo/latest.json
```

需要机器可读输出时给 `scan` 加上 `--json`。需要固定参考时间时使用 `--now 2026-06-15T00:00:00Z`；复扫时复用同一个时间，才能把代码改动和时间流逝分开。技能说明里的 `<skill-dir>` 替换成实际技能目录。

生成辅助文件只在用户要求时执行：

```sh
node <skill-dir>/scripts/dsh-geo/bin/dsh-geo.js generate-llms https://example.com
node <skill-dir>/scripts/dsh-geo/bin/dsh-geo.js generate-faq https://example.com
```

`generate-llms` 只从实际抓取到的标题和链接生成 `llms.txt`；`generate-faq` 只从问答式标题和正文提取 FAQ JSON-LD，没有合适结构时会失败退出。Google 明确不使用 `llms.txt`，FAQ 富结果也已收窄，不要把这两项说成 Google 排名手段。

## 工作流程

1. **确定目标站点**：用户给了网址就直接使用。用户说「我的站」时，先按以下顺序查找证据：`.dsh-geo/site.json` 中的 `url`、`package.json` 的 `homepage`（排除代码托管地址）、`package.json` 的 `repository`（GitHub Pages 推导）、仓库中的 `CNAME`。找到多个候选或只能猜时先问用户确认；不要自行挑一个站点扫描。扫描第三方站点前确认用户有权检查。
2. **运行只读扫描**：先运行 `scan <url> --save --max-pages 6`。如果用户只要摘要，可加 `--json` 或先不保存（去掉 `--save`，但修复清单需要最近一次保存的报告）。
3. **读取并报告真实结果**：以实际生成文件或 JSON 为准，报告总分、五维分数、最该先改的 3–5 条及其证据、涨分估计和未测试范围。扫描失败、被 robots 阻断或超时，要说明实际错误；不要伪造分数，也不要用 `--no-robots` 绕过限制。
4. **需要修复清单时**：运行 `fix-plan`，告诉用户 `.dsh-geo/fix-plan.md` 路径和排序逻辑：先看改完涨分最多的，同分先做成本低的，同根因的放在一起改。
5. **改完后复扫**：建议复用首次 `--now` 值，运行 `scan --save --now <同一时间>`，报告总分变化、已修复项和新出现的回归项。不要承诺修复一定提高排名或带来 AI 引用。

## 只读与安全边界

- **只读扫描**：工具不会修改站点、提交表单或执行页面 JavaScript；不要声称已经改好网站或保证搜索排名、流量、AI 引用。
- **默认只访问公开 http(s)**：回环、私网、链路本地、云元数据地址和跨站重定向会被拒绝。`--allow-private`、`--no-robots`、`--insecure-tls` 只用于用户明确拥有并在本地测试的站点；未经明确要求不要开启。
- **遵守 robots 和限速**：默认遵守 `robots.txt`，同主机请求间隔默认 250ms，页数默认 6 页。不要把 `--max-pages` 开得过大或对第三方站点做高频扫描。
- **报告可能含页面摘录**：`.dsh-geo/` 文件只留在本地；分享或上传 CI artifact 前先检查是否含不想外发的正文片段。
- **不索取密钥**：CLI 不需要账号、Cookie、API Key 或支付信息；不要把令牌写进参数或报告。
- 扫描结果衡量的是「结构准备度（readiness）」，不是真实排名、曝光或引用结果。真实曝光和引用应查看 Google Search Console、Bing Webmaster、百度搜索资源平台等平台。

## 边界与来源

本技能基于开源项目 `cobola/dsh-geo` v0.17.1（Apache-2.0）打包其零依赖 CLI 子集。规则目录和评分版本随包保存在 `references/RULES.md`；规则与 CLI 版本变化时，需要同步更新本技能并重新验证。若需要 MCP 工具或 DSH 插件界面，可另行使用 `npx -y @cobola/dsh-geo mcp` 或原插件。
