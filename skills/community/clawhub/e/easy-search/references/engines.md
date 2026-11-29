# 搜索引擎目录、优先级与选择策略

本文件是 easy-search 的引擎参考。脚本 `scripts/search.py` 内置同一份注册表。URL 中 `{query}` 代表已编码的查询词，`{num}` 代表结果条数。

## 1. 引擎目录（18 个入口）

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

### 国际组（10 个，`--global`）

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

### 计算型入口（1 个）

| id | 名称 | 优先级 | URL 模板 | 说明 |
|---|---|---|---|---|
| `wolframalpha` | WolframAlpha | 20 | `https://www.wolframalpha.com/input?i={query}` | 数学、单位、汇率、日期；只给链接，不做网页结果解析 |

示例：`100 USD to CNY`、`integrate x^2 dx`、`days until 2027-01-01`。在 DuckDuckGo 查询词尾加 `!wa` 也可直达。

## 2. 垂直站点（9 个，`--vertical`，仅链接）

| id | 站点 | URL 模板 |
|---|---|---|
| `github` | GitHub | `https://github.com/search?q={query}&type=repositories` |
| `stackoverflow` | Stack Overflow | `https://stackoverflow.com/search?q={query}` |
| `zhihu` | 知乎 | `https://www.zhihu.com/search?type=content&q={query}` |
| `bilibili` | 哔哩哔哩 | `https://search.bilibili.com/all?keyword={query}` |
| `toutiao` | 今日头条 | `https://so.toutiao.com/search?keyword={query}` |
| `juejin` | 掘金 | `https://juejin.cn/search?query={query}` |
| `scholar` | Google 学术 | `https://scholar.google.com/scholar?q={query}` |
| `baiduxs` | 百度学术 | `https://xueshu.baidu.com/s?wd={query}` |
| `weibo` | 微博 | `https://s.weibo.com/weibo?q={query}` |

垂直站点直连抓取常被拒。**通用绕行**：在综合引擎用 `site:域名 关键词`，例如 `site:zhihu.com 大模型面试`、`site:stackoverflow.com asyncio timeout`。

## 3. auto 选择与区域加分

`auto` 只探测 `HEALTH_CHECK_ENGINES` 中的 9 个核心引擎（duckduckgo / startpage / bing / sogou / brave / google / so360 / yandex / baidu），避免首次查询等太久。新增的微信、神马、Ecosia 等用 `--engines` 显式选择或 `--cn/--global` 分组使用。

1. 并行探测核心引擎，各发一条 `test` 查询，超时为 `--timeout` 的一半。
2. 健康结果缓存 5 分钟；未在期限内返回的记为不健康。
3. 只在健康引擎里排序：`score = ENGINE_PRIORITY[engine] + REGION_BONUS[region][engine]`。
4. 全部失败时退回 `bing` 并给出代理提示。

区域加分：

| region | 加分 | 适用 |
|---|---|---|
| `auto`（默认） | 无 | 网络畅通、不介意首次探测耗时 |
| `cn` | bing +60、bing-cn +65、bing-int +60、sogou +60、weixin +55、so360 +55、baidu +50、shenma +40 | 大陆网络，优先国内可达引擎 |
| `global` | 无 | 显式声明国际网络 |

故障切换顺序同样用 `engine_score(engine, region)` 排序。

## 4. 多引擎聚合模式

`--engines bing-cn,baidu,sogou`、`--cn`、`--global`、`--all` 触发聚合：

1. 顺序请求每个引擎（默认间隔 1 秒，不并发、不批量扫取）。
2. 单引擎失败不影响其他引擎，失败原因写进 `engines_failed`。
3. URL 规范化去重：忽略 `www.` 与 `utm_*`/`spm`/`fbclid` 等跟踪参数，保留真实查询参数。
4. `results[].engines` 记录命中该结果的引擎；多源命中排在前面。
5. 最终按 `--results` 截断；`search_links` 始终保留，便于人工复核。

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

## 6. 结构性限制

- **HTML 解析依赖页面结构**：引擎改版即失效，表现为 `FAIL (no results)`；可用 `--links` 兜底。修复需更新 `EXTRACTORS`。
- **时间过滤只对部分引擎生效**：`TIME_FILTERS` 覆盖 google/google-hk、bing、baidu；sogou 与 duckduckgo 走统一 `--time` 参数；其他引擎用「关键词 + 年份」。
- **缓存键含引擎名**：单引擎缓存 1 小时；聚合模式逐引擎复用同一缓存，`--no-cache` 可强制刷新。
- **垂直站与计算型入口只给链接**：不解析网页列表，避免误把导航链接当结果。
