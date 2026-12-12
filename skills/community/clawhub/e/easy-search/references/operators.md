# 搜索操作符、时间过滤与 Bangs

脚本会自动做 URL 编码，且对 `:` `=` 保留原样，因此操作符可以直接写进查询词。手工拼 URL 时需把空格、中文、`&` 做百分号编码。

## 1. 通用操作符

| 操作符 | 含义 | 示例 | Google/必应 | 百度/360/搜狗 | DDG |
|---|---|---|---|---|---|
| `"词语"` | 精确匹配词组 | `"大语言模型" 幻觉` | ✅ | ✅ | ✅ |
| `OR` / `|` | 任一关键词 | `langchain OR llamaindex` | ✅ | 百度/360 用 `\|` | ✅ |
| `-词` | 排除关键词 | `python -snake` | ✅ | ✅ | ✅ |
| `site:域名` | 站内搜索 | `site:github.com transformer` | ✅ | ✅ | ✅ |
| `filetype:后缀` | 指定文件类型 | `年报 filetype:pdf` | ✅ | ✅ | 用 `f:pdf` |
| `intitle:词` | 标题含关键词 | `intitle:MCP 教程` | ✅ | ✅ | ✅ |
| `inurl:词` | URL 含关键词 | `inurl:docs api` | ✅ | 部分支持 | 部分支持 |
| `《作品名》` | 作品/书名号 | `《人类简史》 书评` | — | ✅ 百度 | — |

实用组合：

```text
site:docs.pytest.org fixture 报错        # 限定官方文档
RAG Evaluation filetype:pdf              # 找报告原文
"Connection reset" intitle:解决          # 找排错文章
大模型 评测 -广告 -推广                    # 降低软文干扰
```

操作符可叠加，多个条件之间用空格表示「且」。

## 1.1 操作符：硬约束 + 本地排序（v1.4.3）

操作符既原样转发给搜索引擎，也在本地做二次处理：

| 操作符 | 本地行为 |
|---|---|
| `site:域名` | **硬过滤**：只保留目标域名（含子域）结果；无匹配时明确提示改用 `--vertical` 或放宽条件 |
| `-排除词` | **硬过滤**：标题或摘要命中排除词的结果直接剔除 |
| `filetype:后缀` | **硬过滤**：只保留 URL 路径以该后缀结尾的结果；**同时参与重排**（命中后缀 +2 分，否则 -1 分） |
| `intitle:词` | 排序信号：标题命中 +6 分；摘要命中 +1 分 |
| `"精确短语"` | 排序信号：标题命中 +8 分；摘要命中 +3 分 |
| 普通关键词 | 标题命中 +4 分/词，摘要命中 +1.5 分/词（中文按 2-gram 匹配） |
| 权威域名 | `docs.python.org`、`github.com`、`stackoverflow.com` 等 +2.5 分 |
| 低质站特征 | 域名含 `spam`/`farm`/`promo-page` 等 -5 分；搜索引擎结果页与带登录/导航文案的首页直接剔除 |
| 多源命中 | 每多一个引擎命中 +3 分（交叉验证） |
| 引擎原始名次 | 仅小加权：最高 +2 分，第 5 名以后归零 |

因此 `site:github.com "asyncio" -tutorial` 在单引擎和聚合模式下都只返回 github.com 的结果；聚合模式检测到 `site:github.com` / `site:stackoverflow.com` 时会自动追加对应垂直 API（免 key），避免综合引擎忽略操作符后返回空结果。注意排序仍是启发式：关键词堆砌的站点仍可能排前，关键事实必须打开原文核实。

## 2. 时间过滤

脚本统一使用 `--time day|week|month|year`：

按代码路径区分（`TIME_FILTERS` 用于 HTML 抓取，`build_search_links` 用于链接输出）：

| 引擎 | 路径 | 实际参数 |
|---|---|---|
| Google | HTML 抓取 | `&tbs=qdr:d/w/m/y` |
| Bing | HTML 抓取 | `&filters=ex1:"ez1..ez4"`（仅 `bing`；`bing-cn` / `bing-int` 抓取时不加时间参数） |
| 百度 | HTML 抓取 | `&lm=1/7/30/365` |
| Google / Google HK | 链接输出 | `&tbs=qdr:d/w/m/y` |
| 搜狗 | 链接输出 | `&tsn=1/2/3/4`（天/周/月/年）；HTML 抓取路径不加参数 |
| DuckDuckGo | 库路径 / 链接输出 | `ddgs` 用 `timelimit=d/w/m/y`；链接用 `&df=d/w/m/y` |
| 其他引擎 | — | 无稳定公开短参数，用「关键词 + 年份」收窄 |

```bash
python3 scripts/search.py "AI 新闻" --time day --format md
python3 scripts/search.py "发布会" --engine baidu --time week
```

## 3. DuckDuckGo Bangs

在查询词中以 `!别名` 结尾或开头，DDG 直接跳到对应站点，比搜索引擎转一手更快：

| Bang | 目标 | Bang | 目标 |
|---|---|---|---|
| `!g` | Google | `!gh` | GitHub |
| `!so` | Stack Overflow | `!w` | 维基百科 |
| `!yt` | YouTube | `!b` | Bing |
| `!wa` | WolframAlpha | `!map` | 地图 |
| `!r` | Reddit | `!amz` | Amazon |

示例：`tensorflow cuda 版本对应 !gh` 直达 GitHub；`100 USD to CNY !wa` 直达计算入口。完整列表见 duckduckgo.com/bangs。

## 4. 构造查询词的经验

1. **语言匹配索引**：中文词给国内引擎（`--cn`），英文词给国际引擎；同一主题可双语各搜一轮。
2. **先宽后窄**：首轮只用 2–3 个核心词；结果发散再加 `""`、`site:`、`-排除词`。
3. **报错加引号**：把完整报错片段包起来，命中率显著提高。
4. **空结果改写**：换同义词、换语言、去掉次要词；不要原样反复提交。
5. **垂直站走 `site:` 绕行**：知乎、Stack Overflow、公众号直连反爬强，用综合引擎加 `site:` 更稳。
6. **事实核查用聚合**：`--engines bing-int,duckduckgo,baidu`，只采信多源命中；单源传闻标注「待核实」。
