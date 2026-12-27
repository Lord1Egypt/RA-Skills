---
name: free-stock-downloader
slug: free-stock-downloader
summary: 下素材，留证据：从 7 个来源搜/下免费可商用图片、视频、音乐，自动真实解码校验、md5 去重，并写 provenance.json 出处台账（来源页、直链、作者、许可、md5）。
version: 1.0.2
display_name: 免费素材下载器
displayName: 免费素材下载器
displayName_en: Free Stock Downloader
display_name_en: Free Stock Downloader
author: 天涯
description: Search and download free stock images, videos, and music from 7 sources (some need an API key; keyless sources may be rate-limited on restricted networks) — Pexels / Pixabay (official API), Wikimedia Commons (per-file license metadata), Freesound (CC0 sound effects), 360 图片 and Bing 图片 (Chinese queries, no key needed), Mixkit (music). Availability varies by network and key; the script reports per-source status honestly instead of assuming all work. Writes provenance.json with original page, direct URL, author, license, dimensions and md5, and de-duplicates by md5. Use when the user needs free, commercially usable stock assets for video editing, social media, or any project requiring stock media. Trigger phrases include "下载素材", "找素材", "free stock", "stock images", "stock videos", "stock music", "免费素材", "搜图片", "搜视频", "搜音乐", "做视频缺素材", "素材库", "找配乐", "找BGM", "音效", "素材台账", "出处清单", "版权核实".
description_zh: 一句话下回免费素材：中文地名直接搜、每张图带出处台账、md5 去重、真解码校验（无解码器时诚实降级留痕）——下完敢直接用。
description_en: One command downloads free stock assets with per-file provenance, md5 dedup, and real decoding (honest magic-only fallback when no decoder).
examples:
  - 帮我找几张池州平天湖的风景图
  - 找一首治愈的吉他音乐做视频配乐
  - 下载素材，每张图要带出处和许可台账
---

# 免费素材下载器（Free Stock Downloader）

Search, download, verify and record free stock assets in one command.

Every download is checked by real decoding (PIL for images, ffprobe for audio/video),
de-duplicated by md5, and written to `provenance.json` with the original page, direct
URL, author and license — so assets stay traceable after they enter a project.

## When to Use

Trigger this skill when the user:
- Needs stock images, videos, or music for a video/project
- Asks to "find/download free stock assets" or "搜素材/找素材"
- Wants to batch-download media from free stock sites
- Says "做视频缺素材" or "帮我找几张 XX 的图/视频/音乐"
- Needs BGM/配乐 for a video

## Source Catalog (7 sources; availability varies)

Sources below cover the three asset types, but availability depends on the network,
API keys and upstream rate limits — a source may be skipped or return 403/429 in
some environments. Run `--list-sources` and read `notes` in each run to see the
actual status; the script degrades honestly rather than assuming all 7 work.
Sources that were permanently dead (DNS gone / expired TLS) were removed.

| Source | Images | Videos | Music | License | Key needed |
|--------|:------:|:------:|:-----:|---------|:----------:|
| **Pexels** | ✅ | ✅ | ❌ | Pexels License（免费商用，无需署名） | `PEXELS_API_KEY` |
| **Pixabay** | ✅ | ✅ | ✅ | Pixabay Content License | 图片/视频需 `PIXABAY_API_KEY`；音乐用无头浏览器 |
| **Wikimedia Commons** | ✅ | ✅ | ✅ | 逐文件返回（CC0 / CC BY / CC BY-SA / 公有领域） | 无 |
| **360 图片** (image.so.com) | ✅ | ❌ | ❌ | 未知（聚合索引，须核实） | 无 |
| **Bing 图片** | ✅ | ❌ | ❌ | 未知（搜索索引，须核实） | 无 |
| **Mixkit** | ❌ | ❌ | ✅ | Mixkit License（免费商用） | 无 |
| **Freesound** | ❌ | ❌ | ✅ | 逐条 CC0 / CC BY / CC BY-NC（NC 禁止商用） | 无 |

Pexels 的网页搜索页对脚本返回 403，因此只走官方 API，不再有 HTML 抓取兜底。

### Pixabay 音乐：HTTP 优先 + 无头浏览器兜底

Pixabay 官方 API 只有图片和视频，音频没有公开接口，所以音乐走两级链：

1. `http_text` 直连搜索页 —— 便宜，但通常被 Cloudflare 403
2. Playwright headless Chromium 打开页面，截获 `bootstrap/*.json`，里面同时有曲目
   元数据（标题/时长/作者/详情页）和 `cdn.pixabay.com/audio/…mp3` 直链

前提：`pip install playwright && playwright install chromium`。不装或加了 `--no-browser`
时，该源会显示"跳过"并说明原因，其他源照常工作。每次页面加载约 8–10 秒，批量下载请控制并发。

> 注意：Playwright 抓取属于非官方通道，官方 API 才是合规路径；请控制频率，不要把本站当 CDN 刷。

### 手动模式：脚本管不到的源（浏览器下载 + 补台账）

部分站点脚本无法直连（JS 触发下载按钮，或直连已失效）。完整站点清单（含实测失效黑名单）
见 `references/manual-sites.md`。遇到这类站点时的流程：

1. 浏览器打开源站手动下载
2. 文件放进关键词输出目录
3. 手动补 `provenance.json` 条目（`license` 标 `unknown（商用前人工核实）`）
4. 跑一次 `--verify-existing`，文件即纳入巡检（md5 会重算并回写校正）

最小条目示例：

```json
{
  "file": "erlingwang_风声.wav",
  "source": "erlingwang",
  "page": "https://www.erlingwang.com/sound/12345",
  "url": "https://www.erlingwang.com/download/12345",
  "author": "（页面标注的作者）",
  "license": "unknown（商用前人工核实）",
  "md5": "（实际计算所得）",
  "downloaded_at": "2026-12-07T22:00:00+08:00"
}
```

## Quick Start

```bash
# 路径按实际安装位置调整
# Codex: ~/.codex/skills/ ；WorkBuddy: ~/.workbuddy/skills/ ；TRAE: ~/.trae-cn/skills/
S=~/.codex/skills/free-stock-downloader/scripts/download_stock.py

# 看有哪些源、当前可用状态
python "$S" --list-sources

# 图片（中文长尾关键词，自动优先 Commons + 360）
python "$S" -t image -k "池州平天湖 风景" -o ./素材 -l 5

# 英文关键词走 Pexels/Pixabay/Commons
python "$S" -t image -k "sunset lake" -o ./素材 -l 5

# 配乐
python "$S" -t music -k "治愈 吉他" -o ./素材 -l 3

# 视频（体积大，建议少量）
python "$S" -t video -k "ocean waves" -o ./素材 -l 2

# 只看候选、不下载
python "$S" -t image -k "城市夜景" -o ./素材 --dry-run

# 只用指定来源
python "$S" -t image -k "chizhou" -o ./素材 -s commons,so360
```

CLI 与旧版兼容：`-t/--type`、`-k/--keyword`、`-o/--output`、`-l/--limit` 语义与默认值不变
（`type=all`、`output=./素材`、`limit=5`）。新增参数均为追加：`--source/-s`、`--dry-run`、
`--no-verify`、`--provenance`、`--list-sources`、`--licensed-only`、
`--allow-unknown-license`、`--json`、`--min-width`、`--orientation`、`--min-duration`、
`--no-relevance-filter`、`--no-cross-dedupe`、`--verify-existing`、`--prune`、`--no-browser`。

### 退出码与机器可读输出

| 情况 | 退出码 |
|------|:------:|
| 本次有文件落盘，或该关键词目录已有素材（本次全部去重） | 0 |
| 关键词目录最终 0 个素材（无结果 / 全部失败 / 被过滤空） | 1 |
| 参数错误（未知来源、缺 keyword） | 2 |
| `--dry-run` / `--list-sources` | 0 |

`--json` 会把过程日志转到 stderr，stdout 只输出一份 JSON 摘要（含 `counts`、`files`、
`existing`、`unknown_license`、`source_stats`、`provenance`、`notes`），批量调用可直接解析；
`unknown_license` 统计的是该目录全部素材，重跑不会把风险数刷成 0。
`source_stats.licensed_available` 表示本轮是否有许可明确的源返回数据。非 JSON 运行也会在
stdout 打印一行 `[RESULT]` 终态（`status=OK/EMPTY/DRY-RUN`、总数、各源计数），便于日志核对。

```bash
python "$S" -t image -k "城市夜景" -o ./素材 --licensed-only   # 只保留许可明确的来源
python "$S" -t music -k "治愈 吉他" -o ./素材 --json
```

## Output Layout

```
{output}/
└── {keyword}/
    ├── commons_Pingtian_Lake,Chizhou,Anhui.jpg
    ├── so360_池州平天湖风景区_-_美篇.jpg
    ├── mixkit_Beautiful_Dream.mp3
    └── provenance.json
```

文件名沿用旧约定 `{source}_{title}{ext}`，重名自动加 `_2`。

### provenance.json

```json
{
  "keyword": "池州平天湖 风景",
  "query": {"type": "image", "limit": 3, "sources": "auto"},
  "generated_at": "2026-12-07T20:05:05+08:00",
  "counts": {"image": 3},
  "items": [
    {
      "file": "commons_Pingtian_Lake,Chizhou,Anhui.jpg",
      "path": "...\\素材\\池州平天湖_风景\\commons_Pingtian_Lake,Chizhou,Anhui.jpg",
      "type": "image",
      "source": "commons",
      "page": "https://commons.wikimedia.org/wiki/File%3APingtian_Lake%2CChizhou%2CAnhui.jpg",
      "url": "https://thumb.wikimedia.org/.../1920px-Pingtian_Lake...jpg",
      "author": "William Ng",
      "license": "CC BY-SA 4.0",
      "width": 1920, "height": 1440, "bytes": 342348,
      "md5": "004362a7d0ece94a4b78e0ddfe9f7968",
      "downloaded_at": "2026-12-07T20:05:03+08:00"
    }
  ],
  "duplicates": [],
  "notes": [{"source": "pexels", "status": "missing_api_key", "hint": "设置环境变量 ..."}]
}
```

音频/视频条目额外带 `duration`；重复下载（同 md5 或同 URL）会被跳过并记入 `duplicates`；
`notes` 记录来源报错与缺少 API Key 的提示。再次运行同一关键词会合并进同一个 provenance。

## Search / Fallback Strategy

| 关键词 | 来源顺序 |
|--------|----------|
| 含中文 | Commons → 360 → Bing → Pexels → Pixabay → Mixkit |
| 纯英文 | Pexels → Pixabay → Commons → 360 → Bing → Mixkit |
| 音乐 | Pixabay（无头浏览器）→ Commons → Freesound → Mixkit；`--no-browser` 时 Pixabay 跳过 |

- Commons 对中文长句命中率低，脚本会自动退到最长中文词组重试（如 `池州平天湖 风景` → `池州平天湖`）。
- Commons 原图有 IP 级 429 限流：图片改用 1920px 缩略图，音频/视频改用 `derivatives` 转码件
  （mp3 / 480p webm），既避开限流又显著减小体积；遇到 429/502/503 会按 `Retry-After` 退避重试，
  400/401/403/404 则快速失败（重试无意义）。
- 360 的部分 CDN（`pstatp.com`）会返回 502，失败后自动顺延到 Bing，不影响最终产出。
- 每个来源独立失败不影响其他来源；每类下载数量上限仍由 `--limit` 控制。

### 网络与 UA（受限网络 / 审核环境）

默认 UA 已是带标识的 `FreeStockDownloader/1.1 (...)`。若某网络环境 Wikimedia 仍拒绝脚本 UA
（403）或触发限流，可用可选环境变量调整，无需改代码：

```bash
export FSD_UA="FreeStockDownloader/1.1 (contact: 你的邮箱)"   # 完全覆盖 API UA
export FSD_CONTACT="你的邮箱"   # 只替换默认 UA 里的联系方式占位符
export FSD_RETRIES=3            # 429/502/503 退避重试次数（默认 1，上限 10）
export FSD_COMMONS_MIRROR="https://你的镜像/w/api.php"  # Commons 主域名被封时的备用 API
```

- 403 会在 `provenance.json` 的 `notes` 里写明哪个源被拒，并给出可操作 `hint`（设置
  `FSD_UA` / `FSD_COMMONS_MIRROR`），不再笼统失败、也不再让智能体自己写脚本绕过。
- 若许可明确的源（Commons/Pexels/Pixabay/Mixkit）全被网络封锁，只剩 360/Bing 的未知许可
  索引素材，脚本会在 `notes` 记 `only_unknown_license` 并说明"未自动作为合规交付"，把
  "零产出"变成"有台账的诚实交付"；此时可用 `--licensed-only` 明确只要合规源，或配置上面的
  UA/镜像让合规源恢复。
- `source_stats.licensed_available` 会统计本轮是否有许可明确的源返回数据，便于机器判断。

## 质量过滤、相关性与复用

| 参数 | 作用 |
|------|------|
| `--min-width N` | 元数据已知时先过滤，下载后再用真实像素复核 |
| `--orientation portrait/landscape/square` | 竖屏项目用 `portrait`；4:3 与 16:9 混排用 `landscape` |
| `--min-duration N` | 音视频时长下限（秒），按 ffprobe 实测过滤 |
| `--no-relevance-filter` | 关闭 Bing/360 的标题命中过滤 |
| `--no-cross-dedupe` | 关闭跨关键词 URL 复用 |

- 相关性过滤只看"标题是否含关键词词（英文）或二字组（中文）"，命中 0 才丢弃；若某源全被丢弃则回退原列表，绝不把源清空。
- 搜索阶段各源并发（互不依赖的 HTTP 调用），下载仍按来源串行并保留 Commons 的 1.2s 间隔——实测并发下载会立刻触发 Wikimedia 429。
- 复用索引写在 `<output>/.md5index.json`：同一 URL 在别的关键词下已下载过时直接硬链接（跨盘则复制），provenance 条目带 `reused_from`，不再消耗带宽。

## 适配器扩展：resolve() 钩子

每个源只需实现 `search(keyword, limit, asset_type)`。若某源只能返回**页面链接**（点按钮才出直链），
可额外实现：

```python
def resolve(item: dict) -> dict | None:
    """把 item['page'] 解析成直链，返回要合并进候选的字段；失败返回 None。"""
    return {"url": "https://cdn.../file.mp3", "needs_resolve": False,
            "author": "...", "license": "...", "width": 1920, "height": 1080}
```

- `search()` 返回 `needs_resolve: True` 的候选后，主流程在下载前调用 `sources.resolve_item(item)`；
  解析失败只跳过该条并提示，不影响其他候选。
- 没有 `resolve()` 的源原地透传，行为不变；Commons 已实现该钩子（File 页面 → 1920px 缩略图 / 转码件）。
- 若以后接入 Playwright 兜底，只需在 `resolve()` 内部实现点击/拦截逻辑，主流程不用改。

## 一致性巡检

```bash
python "$S" -k "池州平天湖" -o ./素材 --verify-existing        # 只报告，不改文件
python "$S" -k "池州平天湖" -o ./素材 --verify-existing --prune # 顺带剔除缺失/损坏条目
```

- 逐条核对 `provenance.json` 与磁盘：文件是否存在、md5 是否变化、能否解码、宽高/时长是否漂移。
- 漂移的字段会写回 provenance；`--prune` 移除缺失或无法解码的条目。
- 退出码：0 = 一致（或已被 `--prune` 修好）；1 = 有缺失/损坏/md5 变化，或 provenance 不存在；支持 `--json`。

## 离线测试

```bash
cd <skill_dir>
python -m unittest discover -s tests -t . -v
```

`tests/fixtures/` 存的是真实响应片段（360 JSON、Commons API、Bing HTML、Mixkit 页面），
解析器与质量过滤、provenance 巡检都在离线环境验证，不需要网络和 API Key。

## Licensing Rules

- 每次运行结束会汇总该目录的 unknown 许可数量并给出警告；`--licensed-only` 可在下载前直接过滤（只留 Commons / Pexels / Pixabay / Mixkit）。
- `license` 为 `unknown` 的条目（360 / Bing）**必须**人工核实版权后才能商用。
- 标记 `CC BY` / `CC BY-SA` 的条目必须署名，`provenance.json` 里的 `author` 就是署名对象。
- Freesound 优先只取 CC0；没有 CC0 结果时回退全量，并逐条读页面标出 `CC BY-NC`（禁止商用）等限制。
- Freesound 下载的是 128 kbps 预览 mp3（`-lq.mp3`），原创 WAV 需要登录；需要无损请改用 Commons 或付费源。
- Pexels / Pixabay / Mixkit 可免费商用、无需署名，但仍建议保留 provenance 备查。

## Verification

- 图片：文件头魔数 + PIL 解码 + 宽高，失败即删除。
- 音频/视频三级判定：
  1. 有 `ffprobe` 且解码成功 → 要求时长 > 0（正常路径）；
  2. 有 `ffprobe` 但解码失败 → 判为损坏并删除（**降级不适用于解码失败**）；
  3. 无 `ffprobe`（解码器未安装）→ 降级为"魔数 + 最小体积"检查，`provenance.json`
     条目标 `verification: "magic-only"` 如实留痕。
- 无 PIL 时图片同样降级为魔数 + 最小体积；`--no-verify` 可完全关闭解码校验。
- 每次运行 stdout/stderr 都输出一行 `[RESULT]` 结构化终态，绝不会留下 0 字节日志。

## API Keys (optional)

```bash
export PEXELS_API_KEY="..."    # https://www.pexels.com/api/
export PIXABAY_API_KEY="..."   # https://pixabay.com/api/
```

不配 Key 时仍有 Commons / 360 / Bing / Mixkit 可用，脚本会在 `notes` 里提示缺少哪个 Key。

## Playwright (optional, Pixabay 音乐)

```bash
pip install playwright
playwright install chromium
```

未安装时 Pixabay 音乐自动跳过（`--list-sources` 仍显示该源），其余功能不受影响。
`--no-browser` 或环境变量 `FSD_DISABLE_BROWSER=1` 可强制关闭浏览器路径。

## Genre Mapping (Mixkit 配乐)

Mixkit 只有按 genre 浏览的页面、没有关键词搜索，所以脚本先把关键词映射到分类。
中文/英文关键词 → Mixkit 分类的映射表见 `references/genre-mapping.md`。
未匹配到分类时回落到 `acoustic`（不会直接返回空）；若关键词带英文 token，会在标题里
做一次匹配过滤，匹配不到则保留该分类结果。

## Tips

- 视频文件大（数十 MB），用 `--limit 3` 以内。
- 中文地名/景点优先 Commons（有许可信息）再 360；纯英文关键词优先 Pexels/Pixabay。
- 批量任务分批跑（每批 5 条）避免触发站点限流。
- 交付前检查 `provenance.json`：`license` 为 unknown 的素材不要直接商用。

## 端到端示例（智能体照做）

> **交付说明（每次都要产出）**：下载完成后，除口头回报外，把结果写成一份 Markdown
> 交付说明文件，保存到输出目录（如 `./素材/交付说明.md`）。用中文、**结论先行**、数值带单位，
> 至少含四项：①本次实际下载数量（按类型/来源分列，不编造）；②许可与署名要求（unknown 的
> 标"商用前须核实"）；③来源覆盖（哪些源命中、哪些被限流/跳过，照抄 `notes`）；④可复制的
> 落地结论（素材在哪个目录、台账在哪、下一步怎么用）。文件写好后，回报里给出它的路径。

**例 1：中文景点图** —— "帮我找几张池州平天湖的风景图"
1. `python download_stock.py -t image -k "池州平天湖 风景" -o ./素材 -l 5`
2. 脚本自动：Commons 检索 → 命中不足退到最长中文词组重试 → 顺延 360/Bing
3. 每条下载后真解码校验，md5 去重，写 provenance.json
4. 回报："5 张图片（Commons 1 + 360 2 + Bing 2），许可逐条可查"

**例 2：治愈系配乐** —— "找一首治愈的吉他音乐"
1. `python download_stock.py -t music -k "治愈 吉他" -o ./素材 -l 3`
2. Pixabay（无头浏览器，未装则跳过）→ Commons → Freesound（CC0 优先）→ Mixkit 自动回退
3. 有 ffprobe 时验证时长 > 0 后落盘；无 ffprobe 环境自动降级为魔数＋最小体积校验，
   台账标 `verification: "magic-only"`，也能正常出成品
4. 回报："1 首配乐，作者/时长/详情页见 provenance.json"

**例 3：批量下 10 首** —— "下 10 首治愈音乐"
1. 分两批跑（每批 5 条），批间核对文件
2. 第二次运行同关键词：md5 去重直接复用已有文件（硬链接），不重复下载
3. 回报："10 首（本次新下 5 + 复用 5）"

**例 4：政府文旅视频（手动模式）**
1. 台州/湖北文旅平台脚本无法直连 → 浏览器打开页面手动下载
2. 文件放进输出目录，手动补 provenance.json 条目（license 标 unknown，商用前核实）

**例 5：交付前对账**
1. `python download_stock.py -k "池州平天湖" -o ./素材 --verify-existing`
2. 退出码 0 = 账实相符；1 = 有缺失/损坏，按提示 `--prune` 剔除后重跑归零
