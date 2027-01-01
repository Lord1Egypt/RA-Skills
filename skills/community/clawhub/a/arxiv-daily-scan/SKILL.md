---
name: arxiv-daily-scan
version: "1.3.0"
homepage: https://github.com/z-Zihan/awesome-skills
allowed-tools: Bash(python3:*), Read, Write
description: >
  arXiv 每日选题分诊。拉取指定类目的最新条目，按关键词组打分排序，自动与 seen
  文件去重（新 id 回写，下次不再出现），输出 Markdown 摘要（标题/编号/日期/星级
  /摘要截断）。适合「每天扫一眼新论文、只看和主线相关」的固定流程，把手工
  curl+解析固化成一条命令。Daily arXiv triage: fetch newest entries in chosen
  categories, score against keyword groups, dedupe via a seen-file, write a
  Markdown digest. Read-only except the seen-file and digest.
  触发词：arxiv 扫描, 论文分诊, 每日论文, arxiv digest, 论文去重, paper triage,
  扫最新论文, arXiv 日报。
---

# arxiv-daily-scan — arXiv 每日选题分诊

## 语言规则

**检测用户使用的语言，全程使用同一语言输出。**

---

# 中文版

## 核心用途

「每天扫一遍 arXiv 新条目、只看相关方向」是研究者维护知识库的固定流程，但手工做每轮都要重复抓列表、正则解析、人工去重。本 skill 把它固化成一条命令：抓取 → 关键词组打分 → seen 文件去重 → Markdown 摘要。已在真实 arXiv API 上双跑验证（首跑 8/20 入选、次跑 20/20 去重）。

## 网络与安全边界

- 唯一允许的网络访问：`http://export.arxiv.org/api/query`（arXiv 官方导出 API，只读 GET）；不访问任何其它域名，不上传任何数据
- 本地写入仅两处：`--out` 摘要文件与 `--seen` 去重文件；不读用户其它数据
- seen 文件是累积状态（只追加不删除），放在用户指定的路径，由用户控制生命周期

## 适用场景与触发条件

- 固定周期（每天/每次轮询）扫 arXiv 新条目做选题分诊；
- 维护某个方向的阅读清单，要求「见过的不再出现」。

**不触发**：按 id 精确取单篇（直接用 export API 的 id_list 更合适）。

## 输入

- 必要：`--out` 摘要输出路径；`--seen` 去重文件（一行一个 arXiv id，可不存在）。
- 可选：`--categories`（默认 cs.AI,cs.CL）、`--max` 拉取条数（默认 200——**必须覆盖所选类目一整天的投稿量**，cs.AI/cs.CL 每天百篇以上；日更节奏下调小会静默漏掉同日较早的投稿）、`--keywords` 关键词组（逗号分隔，组内 `|` 分同义词，命中一组得 1 分）、`--keywords-file` 关键词组文件（每行一组，`#` 注释，覆盖 `--keywords`——把主线关键词档案持久化，日更共用一份）、`--exclude` 排除词组、`--snippets` 摘要截断长度。

## 执行步骤

1. 确定本轮关键词组——按当前主线方向写组，而不是堆单词（例：`agent,harness|scaffold,eval|benchmark`）。
2. 跑 `python3 scripts/arxiv_scan.py --out <digest.md> --seen <seen.txt> --keywords "<组>"`。
3. 阅读 digest（按星级降序），决定哪些展开细读；**是否纳入内容由人/Agent 判断，脚本只做初筛**。
4. seen 文件由脚本自动追加本轮全部 id（含低分与被排除的——它们同样不该在下轮重复出现）。

## 输出

Markdown 摘要：头部统计（拉取/去重/入选数）+ 按分数降序的条目（标题加粗、编号、日期、星级、摘要截断）。

## 异常处理与限制

- 抓取失败自动重试最多 3 次（5s/10s 退避，覆盖连接超时与 HTTP 429 限流），重试时可用 `--proxy` 在直连与代理之间交替（两条通道各坏过一次：直连超时、代理限流），仍失败才 exit 1；arXiv 限流通常稍后即恢复（seen 已写 id 不会丢）。
- 只做初筛：关键词打分会漏掉标题摘要都没提关键词的相关论文——关键词组要随主线定期修订。
- 去重按「编号去掉版本号」匹配；同一篇更新版本不会重复出现。
- 除 seen 文件与 digest 外只读，不发数据到第三方。

## 验收标准

- 真实 API 双跑：首跑有入选条目；同参数次跑全部去重（fresh=0）。
- 关键词命中数正确反映为星级（★1–5）。

---

# English

## Purpose

Fix the daily "scan arXiv, keep only what matters" ritual into one command: fetch newest entries in chosen categories, score title+abstract against keyword groups (comma-separated groups, `|` for synonyms, one hit per group), dedupe against a seen-file (new ids appended automatically), and write a Markdown digest sorted by score.

## Steps

Define keyword groups per your current focus, run the script with `--out` and `--seen`, read the digest (star-sorted), and decide what to read in full — the script only pre-screens. The seen-file grows with every fetched id (including low-scored ones), so repeated runs stay clean.

Read-only except the seen-file and the digest. Network failures exit 1; arXiv rate limits resolve on retry.
