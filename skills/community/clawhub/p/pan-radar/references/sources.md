# 站点接口清单

在用的两个源（宝库、PanSou）都是公网 HTTP 服务，读接口无需鉴权。以下参数与返回结构均按 2026-12-08 实测。

| 顺位 | 站点 | adapter | 状态 |
|---|---|---|---|
| 1 | 宝库搜索（原「好搜」） | `baoku` | 启用（主源） |
| 2 | PanSou 公共镜像 | `pansou` | 启用（次源） |
| — | 好搜资源站（旧分片） | `haosou` | 停用，`-s haosou` 可单开 |
| — | 影视快搜 | `kuaisou` | **v0.2.2 已下线并移除代码**，见文末存档 |

`SOURCES[...]["priority"]` 决定顺位（1 最优先），也决定结果表里「来源」列的排列顺序。

## 0. 宝库搜索（原「好搜」，官方 REST API，**顺位 1 · 主力源**）

**适配器** `_search_baoku`　**直链** ✅（`with_links=1` 直接给 `links[]`）

站点 `https://baoku.us.ci`，接口域名 `https://api.baoku.us.ci`。文档页 `https://baoku.us.ci/docs`，
另有 `GET /llms.txt`（给大模型的说明）、`GET /openapi.json`、`POST /mcp`（JSON-RPC：`search_resources` / `get_resource` / `list_categories`）。

```http
GET https://api.baoku.us.ci/api/search?q=微信&with_links=1&page_size=20&page=1&sort=relevance
```

| 参数 | 说明 |
|---|---|
| `q` | 关键词 ≤64 字符；为空返回最新资源 |
| `category` | 分类精确匹配，中文名（见 `/api/categories`） |
| `platform` | `quark` / `baidu` / `139` / `guangya` / `direct` / `other`，单值 |
| `page` / `page_size` | 默认 1/20，`page_size` ≤50，`page*page_size` ≤500 |
| `sort` | `relevance`（默认）或 `updated` |
| `with_links` | `1` = 结果里直接带 `links[]`（platform/url/pwd） |
| `format` | `json`（默认）或 `text`（省 token 的纯文本） |

返回：

```json
{"ok":true,"total":6,"page":1,"page_size":3,"took_ms":125,"with_links":true,
 "items":[{"id":"73bb9eeda64af741","title":"Android 微信(WeChat)v8.0.49 Google版",
           "category":"安卓应用","tags":[],"platforms":["baidu","quark"],"size":"",
           "updated_at":"2026-12-04T00:18:46+08:00","cover":"https://...","score":10,
           "links":[{"platform":"baidu","url":"https://pan.baidu.com/s/1387_...","pwd":""},
                    {"platform":"quark","url":"https://pan.quark.cn/s/d622237c190c","pwd":""}]}]}
```

其它接口：`/api/hot?limit=30&with_links=1`（推荐）、`/api/resource/{id}`（详情，额外带 `source` `source_url` 与 `links[].alive`）、
`/api/categories`（57 个分类与数量）、`/api/stats`、`/api/ai?q=`（精简文本）、`/health`。

实测（2026-12-08）：`/api/stats` 为 3130 条有链接资源 / 9444 条总索引 / 3222 条链接 / 55697 tokens；
分类头部为 安卓游戏 891、安卓应用 757、安卓软件 592、steam移植手游 231、RPG 122、影音视听 91、影视 43。

四个必须知道的坑：

1. **中文是 bigram 倒排**：搜「流浪地球」返回的是「共生地球」「《流浪地球》」混着，脚本必须按标题本地复核。
   实测几部常见作品名（含同名的书与影视）都是 0 条——**它偏软件/游戏/电子书，影视覆盖很弱**（影视分类仅 43 条）。
2. **多词查询服务端直接返回 0**：`q=Photoshop` → total=3，但 `q=Photoshop 2024` / `q=Photoshop2024` / `q=Office 2021` 全是 total=0。
   空格与「词+版本号」组合会把 bigram 序列打断。脚本已加退化：整串 0 条时用最长 token 重搜一次，再用原词在本地复核
   （`_baoku_fetch` 的 `match_kw`），所以「Photoshop 2024」不会因为服务端特性而漏查。
3. **提取码占位符 `a1b2` 仍在**：如 `pan.baidu.com/s/1TGq9y4hDQZnd5Lp6OW4_BQ?pwd=a1b2`，脚本会剥掉 `pwd=` 并标注"站点未给有效提取码"。
   ⚠️ 占位符有时只出现在**链接上**而 `pwd` 字段为空，判断必须两边都做（v0.2.2 已修）。
4. **`links[].alive` 不可信**：抽样 13 条链接全部是 `alive:1`，没有出现过 0，不能当验链结果用。
5. **限流**：匿名每 IP 60 次/分钟，带 `X-API-Key` 600 次/分钟；超限 429 + `Retry-After`。同查询 5 分钟缓存（CF 也缓存），**不要加随机参数绕过**。

`platform` 除了网盘还有 `direct`（第三方直链，`ht.kfcrm.com/down.php?o=…`，会跳出站外）和 `google_play`；
搜索结果里还出现过 `xunlei`，说明接口的 platform 枚举比文档写的宽。

## 1. PanSou 公共镜像（**顺位 2**）

**适配器** `_search_pansou`　**直链** ✅

镜像列表（脚本内并发竞速，谁先给出真实命中就用谁）：

| 镜像 | 状态（2026-12-08 复测） |
|---|---|
| `https://so.252035.xyz` | **502，已从列表剔除** |
| `https://so.qlf.net.cn` | 正常，影视/夸克/磁力召回最好（首选） |
| `https://pan.andwitcom.com` | 正常但常返回 0 条（备援） |
| `http://bbs.52jscn.com` | 502，已停用 |

请求：

```http
POST {mirror}/api/search
Content-Type: application/json

{"kw": "流浪地球", "res": "all", "src": "all", "cloud_types": ["quark"]}
```

**必须用 `res=all` 而不是 `res=merge`。** merge 会把 `work_title` 丢掉，而 `work_title`
才是「这条链接具体是什么规格」的信息源——`note` 只重复消息标题。实测对比某长剧：

| 字段 | 值 | 评价 |
|---|---|---|
| `note`（merge 层） | `某剧 第二季（2024）` | 只有作品名，无法区分版本 |
| `work_title`（results 层） | `某剧 第二季（2024） - 🔥🔥《某剧》【4K】【国语.中字】【WEB-DL】【1-2季合集】` | 真实规格都在这 |

返回（`res=all` 时同时给 `results` 和 `merged_by_type`）：

```json
{"code":0,"data":{"total":108,
 "results":[{"title":"某剧 第二季（2024）","content":"评分: 7.9 | 年份: 2024 | 海报: https://... | 详情页: https://...",
   "datetime":"2026-12-08T08:00:00+08:00","tags":["影视"],
   "links":[{"type":"quark","url":"https://pan.quark.cn/s/xxx","password":"",
             "work_title":"某剧 第二季（2024） - 🔥【4K】【全36集】","datetime":"0001-01-01T00:00:00Z"}]}],
 "merged_by_type":{"quark":[{"url":"...","note":"...","datetime":"2026-12-01T14:20:54Z"}]}}}
```

四个必须知道的坑：

1. **一条消息能带 255 个链接。** 实测某长剧 97 条消息 → 514 个链接（放大 5.3 倍），
   其中两条消息贡献了 419 个（255 + 164），它们是**同一部剧的 419 份不同分享**，不是重复。
   脚本全部收下并按作品分组，`_MAX_LINKS_PER_MSG = 200` 只是防爆炸的兜底。
2. **链接自带的 `datetime` 常常是 `0001-01-01`**（插件没返回分享时间），要能回落到消息层的 `datetime`。
   消息层的日期是可靠的：实测 415/415 全部有效。
3. **`total > 0` 不代表搜到了东西。** 镜像经常返回一堆热门兜底资源，标题里根本没关键词。
   脚本用"标题/消息标题必须含关键词"做真实命中校验。
4. 参数有效性（实测，别再试一遍）：

| 参数 | 有效 | 说明 |
|---|---|---|
| `cloud_types: ["quark"]` | ✅ | 某长剧全量 415 条 → 209 条。用户的网盘偏好直接下发，省一半流量 |
| `filter: {include/exclude}` | ❌ | 传了不减少（415 → 415） |
| `tags` 字段 | ❌ | 出现过 `下载:0`、`做种:7`、`完成:995` 这种垃圾值 |
| `images` 字段 | ⚠️ | 该镜像 110/110 全空，没有封面图 |
| `content` 里的评分/年份/海报 | ⚠️ | 只有部分源写（某部作品 97 条里 3 条有），按「有则显示」处理 |

## 2. ~~影视快搜~~（v0.2.2 已下线，代码已移除）

2026-12-08 按用户决定下线，理由是**覆盖高度重叠但增量太小**：只有本站自有分享（约 350 部作品 / 435 条资源，
`/v1/stats`），以夸克为主、百度已停止新增；宝库 + PanSou 已覆盖它的绝大部分命中，而它每次搜索都要多一次请求、
多一个失效点。若日后要恢复，接口形态存档如下：

```http
GET https://kuaisou.us.ci/v1/search?kw=关键词&page=1&page_size=50
```

返回 `{"ok":true,"total":1,"items":[{"title":"某剧第二季","year":2024,"type":"tv","resources":[
{"pan_type":"quark","quality":"2160p","share_url":"https://pan.quark.cn/s/…","passcode":null,
"size_bytes":25250341121,"file_count":14,"availability":"active"}]}]}`

- 附属：`/v1/titles/{id}`、`/v1/catalog/search?kw=`、`/v1/stats`、`/api/health`。
- 坑：兼容入口 `GET /api/search?kw=` 是**扁平**返回、无 `data` 包装，写死 `data.merged_by_type` 的客户端会踩坑。

## 3. 好搜资源站（旧分片接口，默认停用）

> ⚠️ 与「宝库搜索」是同一批数据的两种出口。`haosou.us.ci` 仍在运行（2026-12-08 实测 `index-posts.json` 593,784 B / 3218 条，md5 未变），
> 但取链要靠 `posts/{n}.json` 分片或详情页，比宝库的 `/api/search?with_links=1` 麻烦得多。
> 因此 `SOURCES["haosou"]["enabled"] = False`，默认不参与搜索；需要时 `-s haosou` 单独启用。

**适配器** `_search_haosou` + `hydrate_haosou`　**直链** ✅（官方 JSON 里就有，不用抠网页）

### 3.1 搜索引擎用：全站索引

```http
GET https://haosou.us.ci/index-posts.json
```

全站索引，数组，3218 条（2026-12-08），单条 **固定 7 元，不含任何链接**（实测全文 477 KB，"pan." 出现 0 次、"pwd" 0 次、"url" 0 次）：

```
[id, 标题, 分类编号, 路径标识, 日期, 封面, 网盘数组]
[103364, "遗忘之丘第三轴心汉化下载-…1.0.11", 2, "ywzqdszxhhxzy…", "2026-12-08", "/img/6b/….webp", ["quark","139"]]
```

- **只在标题中匹配关键词**（站点约定），不匹配正文。
- 分类编号：`1` 安卓软件、`2` 安卓游戏、`3` 电脑软件、`4` 电脑游戏、`5` 影音软件、`6` TV软件、`7` TV影视、`8` 电视直播、`9` 其他、`0` 未分类。
- 实测分布：安卓软件 1467、安卓游戏 1202、电脑软件 242、影音软件 169、电脑游戏 75、电视直播 42、TV影视 11、TV软件 10。
- 网盘分布：`quark` 2789、`baidu` 532、`139` 375、`guangya` 43。
- 索引缓存 30 分钟（`~/.cache/pan-radar/haosou-index.json`）。

### 3.2 取链接用：正文分片（**这才是链接的真正来源**）

```http
GET https://haosou.us.ci/posts/{n}.json      # n = (id - 100001) // 300
```

一个分片约 **870 KB**，覆盖该区间最多 300 个帖子，每条含完整字段：

```json
{"100001": {
  "s": "shawarma-legend",          // 路径标识
  "b": "<div class=\"single-article__content\">…</div>",  // 正文 HTML
  "c": "/img/…webp", "d": "1796262746",
  "dl": [                        // ← 网盘链接就在这里
    {"p":"baidu","u":"https://pan.baidu.com/s/1bXyg…?pwd=a1b2","c":"a1b2","l":"百度网盘下载","w":1},
    {"p":"quark","u":"https://pan.quark.cn/s/1448c0e7eed9","c":"","l":"夸克网盘下载","w":1}
  ],
  "cat": "安卓游戏", "tags": ["steam移植手游"]
}}
```

- `dl` 是**已解析的数组**（不是字符串），字段：`p` 网盘、`u` 链接、`c` 提取码、`l` 按钮文案、`w` 权重。
- **一请求覆盖 300 条**：10 个命中通常只需 1–2 个分片。这比逐条抓详情页快，也少 10 倍请求。
- 分片缓存 30 分钟（`~/.cache/pan-radar/haosou-posts-{n}.json`）。
- ⚠️ **占位提取码坑**：老帖的 `c` 和 `u` 里的 `pwd=` 都是占位符 `a1b2`（分片 0 里 32/55 条百度链接如此）。遇到必须清掉，去 `l` 里找 `提取码: xxxx`，找不到就留空并标注"站点未给有效提取码"——**绝不能把 `a1b2` 当提取码给用户**。
- 实测 `103364` 分片与详情页给出的链接完全一致，分片可信。

### 3.3 兜底：详情页

```http
GET https://haosou.us.ci/p/{id}          # 数字 id
```

- 10–12 KB，正文 `<a class="u" href="真实网盘链接">`，可正则提取。
- ⚠️ 文档写的 `/p/{路径标识}.html` **已失效**：`.html` 会 308 跳到 `/p/{id}`，纯路径标识直接返回首页 SPA 空壳（25623 B）——看着 200、正文全无，最容易误判成"站点不给直链"。
- 分片里查不到该 id 时（新帖/结构变动）才走这里。

### 3.4 链接与验链

- 夸克 / 139 是公开分享，无提取码；百度提取码在 `dl.c` 或链接 `pwd=` 上。
- 详情页给的百度链接若是 `share/init?surl=XXX`，等价于 `pan.baidu.com/s/1{surl}`（`/s/{shareid}` 会自动去掉首位 `1` 得到 surl，实测 302 → 提取码页）。
- 拿到直链后走正常三态验链，好搜没有"不判"。
- **成本**：默认只抓 `--limit` 条对应分片，`--link-posts N` 可控，`--no-links` 关闭。

## 4. 待接入：第三个源

用户后续提供。接入时需要三项信息：

1. 有没有公开搜索接口（还是只能抠页面 HTML）
2. 返回里是否带提取码
3. 是否需要登录态

按 SKILL.md §七 加一条 `SOURCES` 记录 + 一个 `_search_xxx` 函数即可。

> 注：「好搜改版」已确认为新站 **宝库搜索**（`api.baoku.us.ci`），已作为第 1 源接入（见本文 §0），
> 不占用"第三个源"的名额。
