# Easy Search

无需 API Key 的网页搜索工具。保留自动选引擎、健康缓存、故障切换、区域偏好、交互模式和网络诊断；具备跨引擎并行聚合、查询意图解析与相关性重排、GitHub/Stack Overflow 免 key 真实结果、链接兜底。默认只用 Python 标准库，`ddgs` / `requests` 为可选增强。

## 能做什么

- **单引擎强项**：`auto` 并行健康探测（缓存 5 分钟），只在可用引擎里按优先级 + 区域加分选一个；失败自动切换；结果缓存 1 小时；交互模式 `-i`；网络诊断 `--diagnose`
- **多引擎聚合**：`--engines` / `--cn` / `--global` / `--all` 挑 2–18 个引擎，4 线程并行抓取（失败隔离）、URL 规范化去重、按查询相关性重排，输出成功/失败引擎与每条结果的来源
- **18 个引擎入口**：7 个国内直连（必应中国/国际、百度、搜狗、360、微信、神马）+ 10 个国际（Google/Google HK/DDG/Startpage/Bing/Brave/Ecosia/Yahoo/Yandex/Qwant）+ WolframAlpha 计算入口
- **9 个垂直站点**：GitHub、Stack Overflow 走免 key 公开 API 返回真实结果；知乎、B 站、今日头条、掘金、Google/百度学术、微博仅链接（`--vertical`）
- **链接兜底**：`--links` 零网络请求，永远输出可点击搜索 URL
- **操作符参与排序**：`site:` `filetype:` `"精确"` `-排除` `intitle:` 不只转发给引擎，也参与本地相关性打分；标题/摘要命中、权威域名、多源交叉验证均加权，引擎原始名次只作小权重
- **四种输出**：JSON（默认）/ Markdown / CSV / 纯文本

## 不能做什么 / 不保证

- 不检索私有数据、内网、个人文件、登录后或付费墙内容
- 不做批量抓取、监控或采集
- 不抓取并阅读结果正文，只取搜索结果页的标题、链接与摘要
- 不保证结果准确、完整、时效；关键事实请打开原链接核实
- 规避验证码、模拟登录、绕过站点风控
- 单次最多 20 条，没有翻页

## 安装

```bash
# 必需：Python 3.8+（默认零第三方依赖，无需 API Key）
# 可选增强：pip install -r requirements.txt   # ddgs、requests
```

## 快速开始

```bash
python3 scripts/search.py "Python asyncio tutorial"                      # 单引擎，JSON
python3 scripts/search.py "AI 新闻" --region cn --time day --format md   # 国内网络
python3 scripts/search.py "国产大模型 发布" --engines bing-cn,baidu,sogou --format md
python3 scripts/search.py 'site:github.com "asyncio" -tutorial' --format md      # 操作符参与排序
python3 scripts/search.py "asyncio" --vertical github,stackoverflow --format md # 真实垂直结果
python3 scripts/search.py "大模型 发布" --cn --time day --format md
python3 scripts/search.py "RAG 评测 filetype:pdf" --links --format md    # 零网络链接
python3 scripts/search.py --check-engines
python3 scripts/search.py --diagnose
python3 scripts/search.py -i
```

单引擎 JSON 输出：

```json
{
  "query": "Python asyncio tutorial",
  "engine": "duckduckgo",
  "method": "ddgs library",
  "results": [{"title": "...", "url": "https://...", "snippet": "..."}],
  "total": 5,
  "search_links": {"duckduckgo": "https://..."}
}
```

聚合模式 JSON 额外包含 `mode: "aggregate"`、`engines_ok`、`engines_failed`、`result_count`、每条结果的 `engines` 与 `search_links`。

失败时返回 `error` 与 `hint`，退出码 1；参数错误退出码 2；链接模式退出码 0。

## 最佳实践

| 场景 | 建议 |
|---|---|
| 不知道用哪个引擎 | 保持 `auto`，让健康检查决定 |
| 国内网络、auto 慢 | 加 `--region cn`，或设置 `ALL_PROXY` |
| 中文内容 | `baidu` / `sogou` / `so360` / `weixin` 更贴地；被反爬时换 `auto` |
| 事实核查 / 选型对比 | `--engines bing-int,duckduckgo,baidu`，只采信多源命中 |
| 要最新消息 | `--time day` + `bing-cn` / `duckduckgo` |
| 网络全挂 | `--links` 生成链接，浏览器手动打开 |
| 同一查询反复搜 | 默认走缓存（1 小时），`--no-cache` 强制刷新 |

## 代理

```bash
export ALL_PROXY="http://127.0.0.1:7890"
python3 scripts/search.py "your query"
```

## 文档

- [SKILL.md](SKILL.md) — 调用规范、边界、FAQ 索引
- [references/engines.md](references/engines.md) — 引擎目录、优先级、垂直站与可用性
- [references/operators.md](references/operators.md) — 操作符、时间过滤与查询构造
- [references/troubleshooting.md](references/troubleshooting.md) — FAQ 与排障

## License

MIT License
