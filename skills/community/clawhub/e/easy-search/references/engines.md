# 搜索引擎目录、优先级与选择策略

本文件描述 easy-search v1.4.3 的**实际代码行为**；脚本 `scripts/search.py` 内置同一份注册表。URL 中 `{query}` 代表已编码的查询词，`{num}` 代表结果条数。与旧文档的差异见文末「版本变更记录」。

## 1. 引擎目录（18 个入口）

分组取自代码中的 `ENGINE_GROUPS`：`--cn` = 7 个国内直连；`--global` = 国际组 10 个 + 计算型入口 1 个 = **11 个**；`--all` = 全部 18 个。

### 国内直连组（7 个，`--cn`）

| id | 引擎 | 优先级 | URL 模板 | 特点 / 已知问题 |
|---|---|---|---|---|
| `bing-cn` | 必应中国 | 92 | `https://cn.bing.com/search?q={query}&ensearch=0` | 结构稳定，抓取首选；`u=a1` base64 跳转可解 |
| `bing-int` | 必应国际（国内入口） | 88 | `https://cn.bing.com/search?q={query}&ensearch=1` | 大陆直出国际/英文结果 |
| `sogou` | 搜狗 | 85 | `https://www.sogou.com/web?query={query}&num={num}` | 微信/知乎收录；`/link` 解包、偶发验证码 |
| `weixin` | 微信搜索 | 82 | `https://weixin.sogou.com/weixin?type=2&query={query}` | 公众号文章公开网页入口；风控严格，失败即停 |
| `so360` | 360 搜索 | 60 | `https://www.so.com/s?q={query}&pn=0&rn={num}` | 中文资讯/问答交叉验证；真实 URL 直出 |
| `baidu` | 百度 | 40 | `https://www.baidu.com/s?wd={query}&rn={num}` | 中文最全、反爬最强；真实 URL 取 `mu=` 属性 |
| `shenma` | 神马搜索 | 45 | `https://m.sm.cn/s?q={query}` | UC/阿里系移动长尾内容 |

### 国际组（10 个）

| id | 引擎 | 优先级 | URL 模板 | 特点 / 已知问题 |
|---|---|---|---|---|
| `duckduckgo` | DuckDuckGo | 100 | `https://duckduckgo.com/html/?q={query}` | 装 `ddgs` 最稳；无库走 HTML，主端点失败自动换 lite |
| `startpage` | Startpage | 95 | `https://www.startpage.com/do/search?q={query}` | 隐私导向；国内常不可达 |
| `bing` | Bing | 90 | `https://www.bing.com/search?q={query}&count={num}` | 覆盖广；同网络时好时坏，偶有无关填充结果 |
| `brave` | Brave | 80 | `https://search.brave.com/search?q={query}` | 独立索引；国内 TLS 握手常超时 |
| `ecosia` | Ecosia | 78 | `https://www.ecosia.org/search?q={query}` | 基于 Bing 索引，反爬宽松，Google 平替 |
| `google` | Google | 70 | `https://www.google.com/search?q={query}&num={num}` | 英文/官方文档覆盖广；失败加 `&gbv=1` 基础版 |
| `google-hk` | Google 香港 | 68 | `https://www.google.com.hk/search?q={query}&num={num}` | Google 备用入口，中文权重略高 |
| `yahoo` | Yahoo | 55 | `https://search.yahoo.com/search?p={query}` | 英文/日文资讯、老站收录 |
| `yandex` | Yandex | 50 | `https://yandex.com/search/?text={query}&numdoc={num}` | 俄语与部分地区结果 |
| `qwant` | Qwant | 30 | `https://www.qwant.com/?q={query}` | 欧盟隐私引擎；脚本抓取成功率低 |

### 计算型入口（1 个，计入 `--global`）

| id | 名称 | 优先级 | URL 模板 | 说明 |
|---|---|---|---|---|
| `wolframalpha` | WolframAlpha | 20 | `https://www.wolframalpha.com/input?i={query}` | 数学、单位、汇率、日期；只给链接，不做网页结果解析 |

示例：`100 USD to CNY`、`integrate x^2 dx`、`days until 2027-01-01`。在 DuckDuckGo 查询词尾加 `!wa` 也可直达。

> `--global` 的真实入口数是 **11**（国际组 10 + WolframAlpha），不是 10。

## 2. 垂直站点（9 个，`--vertical`）

| id | 站点 | URL 模板 | 结果方式 |
|---|---|---|---|
| `github` | GitHub | `https://github.com/search?q={query}&type=repositories` | **免 key 公开 API 真实结果**（失败降级为链接） |
| `stackoverflow` | Stack Overflow | `https://stackoverflow.com/search?q={query}` | **免 key Stack Exchange API 真实结果**（失败降级为链接） |
| `zhihu` | 知乎 | `https://www.zhihu.com/search?type=content&q={query}` | 仅链接 |
| `bilibili` | 哔哩哔哩 | `https://search.bilibili.com/all?keyword={query}` | 仅链接 |
| `toutiao` | 今日头条 | `https://so.toutiao.com/search?keyword={query}` | 仅链接 |
| `juejin` | 掘金 | `https://juejin.cn/search?query={query}` | 仅链接 |
| `scholar` | Google 学术 | `https://scholar.google.com/scholar?q={query}` | 仅链接 |
| `baiduxs` | 百度学术 | `https://xueshu.baidu.com/s?wd={query}` | 仅链接 |
| `weibo` | 微博 | `https://s.weibo.com/weibo?q={query}` | 仅链接 |

GitHub / Stack Overflow 的真实结果来自 `search_vertical()`（公开 REST 接口，不需要也不猜测任何凭证）；有速率限制，失败时返回带原因的降级提示，仍保留搜索链接。其余垂直站不解析网页列表，只生成链接。

聚合模式还会**自动接入**垂直 API：查询含 `site:github.com` 或 `site:stackoverflow.com` 时，即使没有显式 `--vertical`，也会把对应垂直站加入本轮抓取，避免综合引擎忽略操作符后返回空结果。

## 3. auto 选择与区域/语言加分

`auto` 只探测 `HEALTH_CHECK_ENGINES` 中的 9 个核心引擎（duckduckgo / startpage / bing / sogou / brave / google / so360 / yandex / baidu），避免首次查询等太久。微信、神马、Ecosia 等用 `--engines` 显式选择或 `--cn/--global` 分组使用。

1. 并行探测核心引擎，各发一条 `test` 查询，超时为 `--timeout` 的一半。
2. 健康结果缓存 5 分钟；未在期限内返回的记为不健康。
3. 只在健康引擎里排序。`region=auto`（默认）时用**查询语言加分** `language_bonus`：中文查询优先 `baidu`/`so360`（`bing` 降权），英文查询优先 `bing`/`duckduckgo`/`startpage`（百度/搜狗降权）；显式 `--region cn|global` 时用 `REGION_BONUS` 覆盖语言偏好。
4. 全部失败时退回 `bing` 并给出代理提示（仅当错误文本确实是网络/传输失败）。

区域加分：

| region | 加分 | 适用 |
|---|---|---|
| `auto`（默认） | 无区域加分；按查询语言给 `language_bonus` | 语言感知选引擎，中文不再落到 Bing |
| `cn` | bing +60、bing-cn +65、bing-int +60、sogou +60、weixin +55、so360 +55、baidu +50、shenma +40 | 大陆网络，优先国内可达引擎 |
| `global` | 无 | 显式声明国际网络 |

故障切换顺序同样用 `engine_score(engine, region, lang)` 排序。

## 4. 多引擎聚合模式

`--engines bing-cn,baidu,sogou`、`--cn`、`--global`、`--all` 触发聚合：

1. **默认 4 线程并行**抓取（`ThreadPoolExecutor`，`max_workers = min(引擎数, 4)`）；单引擎失败被隔离，失败原因写入 `engines_failed`。仅 `--no-parallel` 时串行，按 `--delay`（最小 0.5 秒）间隔。
2. URL 规范化去重：忽略 `www.` 与 `utm_*`/`spm`/`fbclid` 等跟踪参数，保留真实查询参数。
3. `results[].engines` 记录命中该结果的引擎；多源交叉验证加权。
4. 相关性重排：标题/摘要关键词、`"精确短语"`、`intitle:`、`filetype:`、权威域名、`site:` 意图、排除词、多源命中共同参与打分；引擎原始名次只作小加权。
5. `site:`/`filetype:`/`-排除` 是**硬过滤**，不满足的结果直接剔除；若结果被全部过滤，输出 `hint` 提示放宽条件。
6. 最终按 `--results` 截断；`search_links` 始终保留，便于人工复核。
7. **所有引擎都失败且没有任何结果**时，输出顶层 `error` 字段，退出码为 1；只要有一条结果，退出码就是 0。

**不要默认 `--all`**：18 个引擎既慢又容易触发风控。日常 2–4 个，事实核查 3–5 个。

## 5. 可用性现状（2026-11 实测）

| 引擎 | 状态 | 说明 |
|---|---|---|
| duckduckgo | 可用（装 ddgs 时最稳） | 无库走 HTML，限流时可能 0 结果 |
| sogou / so360 / baidu | 可用 | 专用解析器；baidu 的 `/link` 解包需登录 Cookie，故取 `mu=` 属性 |
| bing / bing-cn / bing-int | 不稳定 | 解析已按现行结构重写，反爬软拦截时好时坏 |
| weixin / shenma | 未纳入健康探测 | 显式选择；微信遇验证码立即停止 |
| startpage / google / google-hk / ecosia | 国内不可验证 | 需代理环境实测后再更新解析规则 |
| brave / yandex / qwant | 国内不可达或不可验证 | 失败会如实报告并给链接 |
| github / stackoverflow | 公开 API 可用（有速率限制） | 免 key；失败降级为搜索链接 |

## 6. 结构性限制

- **HTML 解析依赖页面结构**：引擎改版即失效，表现为 `FAIL (no results)`；可用 `--links` 兜底。修复需更新 `EXTRACTORS`。
- **时间过滤按路径区分**（代码实际行为）：
  - HTML 抓取路径（`TIME_FILTERS`）：只有 `google`（`&tbs=qdr:d/w/m/y`）、`bing`（`&filters=ex1:"ez1..ez4"`）、`baidu`（`&lm=1/7/30/365`）会加参数；`bing-cn` / `bing-int` **不会**加时间参数。
  - 链接生成路径（`build_search_links`，用于 `--links` 与 `search_links`）：`google`/`google-hk` 加 `&tbs=qdr:`，`sogou` 加 `&tsn=1/2/3/4`（天/周/月/年），`duckduckgo` 加 `&df=d/w/m/y`。
  - DuckDuckGo 库路径（装 `ddgs`）用 `timelimit=d/w/m/y`。
  - 其他引擎没有稳定公开短参数，只能用「关键词 + 年份」。
- **缓存键含引擎名**：单引擎缓存 1 小时；聚合模式逐引擎复用同一缓存，`--no-cache` 可强制刷新。
- **垂直站与计算型入口**：GitHub / Stack Overflow 用公开 API 取真实结果；其余垂直站与 WolframAlpha 只给链接。

## 7. 版本变更记录（本文件相对旧版）

| 主题 | 旧文档说法 | v1.4.0+ 实际行为 |
|---|---|---|
| 聚合抓取 | 顺序请求，默认间隔 1 秒、不并发 | 默认 4 线程并行；`--no-parallel` 才串行 |
| 垂直站 | 9 个「仅链接」 | GitHub / Stack Overflow 免 key 真实 API 结果，失败降级为链接；其余 7 个仍仅链接 |
| `--global` 入口数 | 10 个 | 11 个（含 WolframAlpha 计算入口） |
| 搜狗时间过滤 | 与 duckduckgo 一起「走统一 `--time` 参数」 | HTML 抓取不加时间参数；仅 `--links` / `search_links` 加 `&tsn=1/2/3/4` |
| auto 排序 | `ENGINE_PRIORITY + REGION_BONUS` | `region=auto` 时按查询语言加 `language_bonus`（v1.4.2） |
| 操作符排序 | 未说明 `intitle:` | `intitle:` / `filetype:` 参与本地重排（v1.4.3） |
| 全失败退出码 | 未说明 | 顶层 `error` + 退出码 1（v1.4.3） |
