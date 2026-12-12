---
name: "easy-search"
description: "无需 API Key 的网页搜索。单引擎模式自动选引擎并故障切换；多引擎模式跨 18 个引擎入口并行聚合、URL 规范化去重、按查询相关性重排（标题/摘要匹配、域名权威度、site 意图、多源交叉验证），操作符参与排序，GitHub/Stack Overflow 可拿真实结果，仍有链接兜底、时间过滤、区域偏好与健康诊断。用户说「搜一下」「网上查」「查查最新」「多找几个来源」「核实一下」「搜索 X」「web search」「查最近的新闻」时使用；只处理公开网页检索，不用于私有数据、登录后才可见的内容或批量抓取。"
slug: easy-search
displayName: Easy Search
version: 1.4.3
summary: 无需 API Key 的搜索技能：自动选引擎/健康缓存/故障切换，跨引擎并行聚合、查询意图解析与相关性重排、GitHub/Stack Overflow 真实结果、链接兜底；输出标签可国际化，聚合全失败明确报错；默认纯标准库。
tags: [搜索, 信息检索, web-search, 多引擎, 多源验证, 无需API, 国内搜索]
license: MIT
tools: [exec, web_fetch]
category: Knowledge
---

# Easy Search

**不用 API Key，既会自己挑引擎，也会并行查多个引擎，并把最相关的结果排到最前面。**

本技能有两套互补的工作方式：

1. **单引擎模式（原有强项）**：`auto` 并行健康探测 → 只在可用引擎里按「静态优先级 + 区域加分 / 查询语言加分」选一个 → 失败自动切换。带 5 分钟健康缓存、1 小时结果缓存、交互模式与网络诊断。
2. **多引擎聚合模式**：指定 2–5 个引擎或 `--cn/--global/--all` → **4 线程并行抓取**（单引擎失败被隔离）→ URL 规范化去重 → **查询相关性重排**：标题/摘要关键词、`"精确短语"`、`intitle:`、`filetype:`、权威域名、`site:` 意图、多源交叉验证加权，引擎原始名次只作小权重 → 输出成功/失败引擎与可点击链接。

**搜索质量核心（v1.4.3）**：不再把「引擎排第 1」等同于「最相关」。`auto` 会按查询语言选引擎（中文优先百度/360，英文优先 Bing/DuckDuckGo）；操作符 `site:` `filetype:` `-排除` 现在是**硬约束**，不满足的结果直接剔除，`"精确短语"` 参与重排；`site:github.com` / `site:stackoverflow.com` 会自动接上对应垂直 API；摘要会清洗页面内嵌 JSON；GitHub / Stack Overflow 垂直站走免 key 公开 API 拿真实结果，其余站点保留链接兜底。

任何情况下都能用 `--links` 生成搜索链接：不发网络请求、不依赖页面结构、永远可用。

## 目录

- [30 秒快速开始](#quickstart)
- [参数 Parameters](#params)
- [怎么选引擎](#engines)
- [查询构造与操作符](#operators)
- [两种模式的输出](#outputs)
- [失败降级顺序](#fallback)
- [边界 Boundaries](#boundaries)
- [错误处理](#errors)
- [常见问题 FAQ（反模式）](#faq)
- [依赖说明](#deps)
- [Version History](#versions)
- [文件结构](#files)

<a id="quickstart"></a>

## 30 秒快速开始

```bash
# 单引擎：自动选，JSON（默认）
python3 {baseDir}/scripts/search.py "你的查询"

# 单引擎：国内网络、最近一天、Markdown
python3 {baseDir}/scripts/search.py "AI 新闻" --region cn --time day --format md

# 多引擎聚合：国内 3 引擎，并行抓取 + 相关性重排
python3 {baseDir}/scripts/search.py "国产大模型 发布" --engines bing-cn,baidu,sogou --format md

# 操作符参与排序：site 限定 + 精确短语 + 排除词
python3 {baseDir}/scripts/search.py 'site:github.com "asyncio" -tutorial' --format md

# 代码垂直站真实结果（免 key 公开 API，失败自动降级为链接）
python3 {baseDir}/scripts/search.py "asyncio" --vertical github,stackoverflow --format md

# 国内直达组 + 时间过滤
python3 {baseDir}/scripts/search.py "大模型 发布" --cn --time day --format md

# 零网络兜底：只生成搜索链接
python3 {baseDir}/scripts/search.py "RAG 评测 filetype:pdf" --links --format md

# 工具命令
python3 {baseDir}/scripts/search.py --check-engines [--region cn]
python3 {baseDir}/scripts/search.py --diagnose
python3 {baseDir}/scripts/search.py -i
```

输出里的 `hint` 是排障提示；`engine` 是实际使用的引擎；`cached: true` 表示命中 1 小时缓存；`total` 与 `result_count` 在所有有结果的模式下都存在且一致。聚合模式额外给 `engines_ok` / `engines_failed` / `results[].engines` / `search_links`。

<a id="params"></a>

## 参数 Parameters

| 参数 | 说明 |
|---|---|
| `query` / `--query, -q` | 搜索词（位置参数或 flag，二选一）；支持 `site:` `filetype:` `"精确"` `-排除` 操作符 |
| `--engine, -e` | 单引擎：`auto`（默认）或 18 个引擎 id 之一 |
| `--engines` | 逗号分隔的多引擎 id，如 `bing-cn,baidu,sogou`；触发聚合模式 |
| `--cn` / `--global` / `--all` | 国内 7 个 / 国际 11 个（含 `wolframalpha`）/ 全部 18 个引擎入口；触发聚合模式 |
| `--vertical` | 追加垂直站点：`github` / `stackoverflow` 返回真实结果（免 key，失败降级）；知乎/B站/学术/微博等仅生成链接 |
| `--links` | 链接模式：零网络请求，只输出各引擎可点击搜索 URL |
| `--results, -r` | 单引擎结果条数，默认 5，上限 20；聚合模式为最终去重后条数 |
| `--format, -f` | `json`（默认）`md` `csv` `simple` |
| `--time, -t` | `day` `week` `month` `year`（google/google-hk、sogou、duckduckgo、bing、baidu 生效） |
| `--region` | `auto`（默认）/ `cn` / `global`；影响选引擎与故障切换顺序 |
| `--timeout` | 秒，默认 30 |
| `--delay` | 仅串行聚合（`--no-parallel`）时的引擎间隔秒，默认 1.0 |
| `--no-parallel` | 聚合改为串行（4 线程并行是默认，单引擎失败互不影响） |
| `--no-cache` / `--no-fallback` | 关闭缓存 / 关闭自动切换 |
| `--check-engines` `--diagnose` `--clear-cache` `--interactive, -i` | 工具命令 |

退出码：`0` 有结果或链接模式 ｜ `1` 无结果或引擎失败（聚合模式所有引擎失败且无结果时也返回 1 并带顶层 `error`）｜ `2` 参数错误（含未知引擎 id）。

环境变量：`ALL_PROXY` / `HTTPS_PROXY` 代理；`EASYSEARCH_LANG=zh|en|auto` 提示语言（默认跟随查询语言），同时决定 md / simple 输出标签语言。代理提示只在真实网络失败时出现。

<a id="engines"></a>

## 怎么选引擎

**中文查询或大陆网络**：优先 `bing-cn`、`bing-int`、`baidu`、`sogou`、`so360`；找公众号文章加 `weixin`；移动长尾内容用 `shenma`。`--region cn` 会给这些引擎加分。

**英文技术资料**：优先 `duckduckgo`、`bing-int`、`ecosia`；有国际网络时 `google`、`google-hk`、`startpage`、`brave`。`yandex` 覆盖俄语；`qwant` 为欧盟隐私引擎；`wolframalpha` 是计算/换算入口，只给链接。

**事实核查/选型对比**：用 3–5 个不同索引的引擎聚合，例如 `--engines bing-int,duckduckgo,baidu`，多源命中的结果优先采信。排序不再只看引擎名次：标题/摘要命中查询词、官方文档等权威域名、`site:` 限定都会加权。

**垂直站点**：`--vertical github,stackoverflow` 会调用免 key 公开 API 拿真实仓库/问答结果（有速率限制，失败自动降级为链接）；知乎、B 站、掘金、Google/百度学术、微博等仍只生成链接。直连抓取常被拒时，改用 `site:域名 关键词` 走综合引擎更稳。

完整目录、优先级与可用性现状见 [references/engines.md](references/engines.md)。

<a id="operators"></a>

## 查询构造与操作符

支持 `site:域名`、`filetype:pdf`、`"精确短语"`、`-排除词`、`intitle:词`，可叠加；URL 编码时对 `:` `=` 保留原样，操作符不会被引号吞掉。

**操作符不只是传给引擎，也参与本地排序**：`site:github.com` 让 github.com 的结果加权、其他域名降权；`"精确短语"` 标题命中加 8 分；`intitle:词` 标题命中加 6 分；`-排除词` 命中降 20 分；`filetype:` 命中后缀加 2 分、否则 -1 分。单引擎路径在出现 `site:` / `filetype:` / `intitle:` / 精确短语 / 排除词时都会重排，所以 `site:github.com "asyncio" -tutorial` 即使单引擎模式也会重排。

```bash
python3 {baseDir}/scripts/search.py "site:docs.pytest.org fixture 报错" --links
python3 {baseDir}/scripts/search.py "RAG Evaluation filetype:pdf" --engines bing-int,google --format md
python3 {baseDir}/scripts/search.py -q '"Connection reset" intitle:解决' --engine bing
python3 {baseDir}/scripts/search.py 'site:github.com "asyncio" -tutorial' --format md
```

中文词给国内引擎、英文词给国际引擎；同一主题可双语各搜一轮。先宽后窄，空结果换同义词而不是原样重试。各引擎时间参数与 DuckDuckGo Bangs 见 [references/operators.md](references/operators.md)。

<a id="outputs"></a>

## 两种模式的输出

单引擎（向后兼容）：

```json
{
  "query": "asyncio TimeoutError",
  "engine": "bing",
  "method": "HTML scraping",
  "results": [{"title": "…", "url": "https://…", "snippet": "…"}],
  "total": 5,
  "search_links": {"bing": "https://www.bing.com/search?q=…"}
}
```

聚合模式：

```json
{
  "query": "国产大模型 发布",
  "mode": "aggregate",
  "engines": ["bing-cn", "baidu", "sogou"],
  "engines_ok": ["bing-cn", "sogou"],
  "engines_failed": [{"engine": "baidu", "reason": "HTTP 403（会话预热后仍被拦截）"}],
  "parallel": true,
  "intent": {"keywords": [...], "phrases": [], "sites": [], "excluded": [], "filetype": null, "intitles": []},
  "result_count": 12,
  "results": [
    {"rank": 1, "title": "…", "url": "https://…", "engines": ["bing-cn", "sogou"], "snippet": "…"}
  ],
  "search_links": {"bing-cn": "https://…", "baidu": "https://…", "sogou": "https://…"}
}
```

### 其他输出格式样例

Markdown（`--format md`，`EASYSEARCH_LANG=en`；设为 `zh` 时标签变中文）：

````text
## Search Results: python asyncio
Engine: **BING**
Method: _HTML scraping_

1. [asyncio — Python docs](https://docs.python.org/3/library/asyncio.html)
   - Sources: bing
   > asyncio 是 Python 标准库中编写并发代码的框架。

## Search links (open in browser for full results)
| Engine | Link |
|---|---|
| bing | https://www.bing.com/search?q=python+asyncio |
````

CSV（`--format csv`，表头固定英文）：

````csv
Title,URL,Snippet,Engine,Sources
asyncio — Python docs,https://docs.python.org/3/library/asyncio.html,"asyncio 是 Python 标准库中...",bing,bing
````

simple（`--format simple`，`EASYSEARCH_LANG=en`）：

````text
1. asyncio — Python docs
   https://docs.python.org/3/library/asyncio.html
   Sources: bing
   asyncio 是 Python 标准库中...

Search links:
  bing: https://www.bing.com/search?q=python+asyncio
````

回答时先给结论，再列编号来源；来源冲突就写明分歧，不编造统一说法。摘要只作线索，关键事实必须打开 `url` 核实。

<a id="fallback"></a>

## 失败降级顺序

1. **会话预热**：403/418/429/503 时，用同一内存 Cookie 会话访问引擎首页，等 2 秒重试 1 次；Cookie 不落盘、不模拟登录。
2. **端点降级**：DuckDuckGo 主端点失败换 `lite.duckduckgo.com`；Google/google-hk 失败加 `&gbv=1` 基础版。
3. **单引擎故障切换**：`auto` 按「优先级 + 区域加分」依次尝试健康引擎。
4. **站点绕行**：知乎 / Stack Overflow / 公众号直连被拒时，改用综合引擎加 `site:` 检索。
5. **链接兜底**：全部抓取失败仍输出 `search_links` 和可点击表格；`--links` 保证零网络也能用。
6. **验证码即停**：出现验证码/人机校验立即停止该引擎，不规避、不反复重试。

<a id="boundaries"></a>

## 边界 Boundaries

**能做**：公开网页关键词搜索；单引擎自动选择与切换；2–18 引擎并行聚合与跨源去重；查询意图解析与相关性重排；GitHub/Stack Overflow 免 key 真实结果；时间过滤；区域偏好；结果缓存；交互模式；网络诊断；操作符；链接兜底。

**不做 / 不保证**：

- 私有数据、企业内网、个人文件检索（不在公开搜索索引里）
- 需要登录/付费墙/私域社群可见的内容
- 大规模批量抓取、监控或采集（聚合最多 4 并发，串行模式有 1 秒间隔；请遵守各站点条款）
- 自动抓取并阅读结果正文；本技能只取搜索结果页的标题、链接与摘要（垂直 API 的 description 除外）
- 语义级相关性保证；打分是启发式（关键词/域名/多源），不能替代人工判断
- 保证结果准确、完整、时效；不同引擎、地区、时间的结果会波动
- 规避验证码、模拟登录、绕过站点风控
- 单次最多 20 条（聚合模式最终也按 `--results` 截断），没有翻页

<a id="errors"></a>

## 错误处理

| 场景 | 原因 | 处理 |
|---|---|---|
| HTTP 403 / 418 / 503 | 反爬拦截 | 会话预热 + 重试 1 次；仍失败换端点/引擎，最后给链接 |
| HTTP 429 | 请求过频 | 停止该引擎本轮请求，调大 `--delay` |
| 网络超时 / 不可达 | 环境不支持该引擎 | 国内加 `--region cn`；国际引擎设 `ALL_PROXY` |
| 验证码 / 人机校验 | 触发风控 | 立即停止该引擎，换引擎或用 `--links` 手动打开 |
| HTTP 200 但无结果 | 页面结构变化、地区重定向 | 报告「未解析到结果」，换引擎；链接模式始终可用 |
| 结果是中转链接 | 百度/搜狗/360 用 `/link?url=` 跳转 | 脚本尝试解包真实地址；失败保留可点击中转地址 |
| 中文乱码 | 响应编码识别失败 | 按 UTF-8 / GBK / GB2312 / Latin-1 顺序解码 |
| 未知引擎 id | 拼写错误 | 退出码 2 并列出未知 id，不静默忽略 |

<a id="faq"></a>

## 常见问题 FAQ（反模式）

| 不要这样做 | 为什么 | 改成 |
|---|---|---|
| 一次 `--all` 抓 18 个引擎 | 即使并行也慢且容易触发封禁 | 日常 2–4 个；核查事实时 3–5 个 |
| 把聚合结果第一条当权威 | 重排是启发式，可能把密集关键词的农场站抬高 | 多源命中 + 打开原文核实，不盲信排序 |
| 给 `site:` 查询又加一堆无关词 | 稀释关键词信号，site 加权被摊薄 | 操作符配 1–2 个核心词即可 |
| 把搜索结果摘要当事实引用 | 摘要可能过期、截断或被内容农场污染 | 打开原文核实；多源命中才采信 |
| 频繁重跑同一条中文查询 | 百度/搜狗反爬会空结果 | 等几分钟、换词、`--region cn` 或 `auto` |
| 用 `exit code 1` 判定参数错 | 1 = 无结果/引擎失败，2 才是参数错 | 检查退出码定义 |
| 在 CI 里每次都 `--check-engines` | 探测多个引擎耗时 | 直接搜，失败再诊断 |
| 期待 `--time` 对所有引擎生效 | 只有部分引擎有稳定时间参数 | 见 operators.md；用「关键词 + 年份」兜底 |
| 直接抓知乎/Stack Overflow 站内搜索 | 反爬强，常被 403 | 用 `site:域名 关键词` 走综合引擎 |
| 把 `--links` 当成抓取结果 | 链接模式不发任何请求，只给 URL | 需要结果时去掉 `--links` |
| 靠未装 `ddgs` 报错判定网络故障 | `ddgs`/`requests` 是可选增强，不是必需 | 用 `--diagnose` 看真实连通性 |

更多排障见 [references/troubleshooting.md](references/troubleshooting.md)。

<a id="deps"></a>

## 依赖说明

默认只用 Python 3.8+ 标准库，不需要 pip 安装任何包，也不需要 API Key。`ddgs` 与 `requests` 只是可选增强：装上更稳，不装自动退回纯标准库 HTML 抓取。

<a id="versions"></a>

## Version History

- **v1.4.3** - 按评测逐条收口：聚合全失败且无结果时输出顶层 `error` 并返回退出码 1（有任何结果仍为 0）；`intitle:` 参与打分、`filetype:` 单引擎路径也触发重排；md/simple 输出标签改用 `T()` 跟随 `EASYSEARCH_LANG`；代理提示只在真实网络失败时出现；`references/engines.md` 按代码行为全面更新（4 线程并行、GitHub/Stack Overflow 真实 API、`--global` 11 入口、搜狗时间过滤按路径区分）；README 精简、SKILL.md 补目录与三种输出样例；新增 17 个单测（含 4 个 mock CLI 端到端），共 54 个。
- **v1.4.2** - 修复"不好用"的四点：`auto` 按查询语言选引擎（中文不再选 Bing、英文不再选搜狗）；`site:`/`filetype:`/`-排除` 改为硬过滤；清洗摘要中的页面内嵌 JSON 与首页/搜索页噪音；单引擎与聚合统一输出 `total` 和 `result_count`。
- **v1.4.1** - 移除包内 Python 字节码，满足 ClawHub 安全扫描要求；功能与 v1.4.0 一致。
- **v1.4.0** - 搜索能力强化：新增 `parse_query_intent` 把 `site:`/`filetype:`/`"精确短语"`/`-排除` 解析为排序信号；新增 `relevance_score`（标题/摘要命中、域名权威度、site 意图、排除词、多源交叉验证、引擎名次小加权）并在聚合与显式操作符单引擎中重排；聚合改为 4 线程并行（失败隔离，不再强制 sleep）；GitHub/Stack Overflow 走免 key 公开 API 返回真实结果并支持降级；新增 `--no-parallel`；补 12 个单测（共 24 个）。
- **v1.3.0** - 学习多引擎搜索长处：新增 `--engines/--cn/--global/--all/--vertical` 聚合、URL 规范化去重、多源命中排序、`--links` 零网络兜底；引擎扩到 18 个（含微信搜索、神马、必应中国/国际、Google HK、Ecosia、Yahoo、Qwant、WolframAlpha）+ 9 个垂直站；支持操作符；新增会话预热重试、端点降级、验证码即停；强化边界/FAQ/错误表；保留并继续强化 auto 选引擎、健康缓存、区域偏好、缓存、交互与诊断。
- **v1.2.0** - 四个国内引擎专用解析器按真实页面结构重写，真实 URL 直出，新增解析层单测。
- **v1.1.0** - 新增 Startpage、区域感知、双语提示、消除裸 except 并统一退出码。
- **v1.0.1** - 网络诊断与错误信息改进。
- **v1.0.0** - 多引擎自动选择、故障切换、时间过滤、交互模式与缓存。

<a id="files"></a>

## 文件结构

```
SKILL.md                        本文件：调用规范、边界、FAQ 索引
README.md                       面向人的介绍与示例
scripts/search.py               全部实现（默认纯标准库；ddgs / requests 可选）
scripts/test_search.py          解析层与聚合层单元测试（不打网络）
references/engines.md           18 引擎目录、优先级、区域加分、垂直站与可用性
references/operators.md         操作符、时间过滤与查询构造经验
references/troubleshooting.md   FAQ 与错误用法
requirements.txt                可选增强依赖（非必需）
```
