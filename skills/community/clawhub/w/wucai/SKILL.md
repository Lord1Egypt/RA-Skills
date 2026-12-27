---
name: wucai
description: |
  五彩 (WuCai) 是 AI Agent 的个人知识库与第二大脑，用于检索、总结和管理用户在网页上记录的划线、批注、全文剪藏及个人日记。
  核心能力：跨区域语义搜索、时间区间知识追溯 (range lookup)、基于划线的精准内容问答、以及每日知识复盘与记录。
  当用户提到自己的五彩笔记、划线、剪藏文章、阅读记录、日记或网页批注时使用本 Skill。
---

# 五彩 (WuCai) Skill

## 🚀 执行机制 (Execution Mechanism)

**🚨 强制规则**: 所有五彩数据操作都必须通过本 Skill 自带的 helper 完成。**严禁直接使用 `curl`, `wget` 或内置网络请求库调用接口。**

- **标准调用方式**（在 Skill 根目录执行）：
  ```bash
  python3 wucai_cli/cli.py <subcommand> [options] -o json
  ```
- 若运行环境中已安装 `wucai` 命令，可直接使用 `wucai <subcommand> [options]`（两者等价）。
- **推荐输出**: 使用 `-o json` 获取稳定 JSON；`-o pretty` 为缩进 JSON；`-o text` 为人类可读文本。
- **失败判定**: 命令返回非 0 退出码，且 JSON 中 `code != 1`；此时读取 `message` 并反馈给用户。
- **超时保护**: 每个请求 15s 超时。

### 环境要求 (Environment)

- `WUCAI_API_TOKEN`: 以 `wct-` 开头的 Skill/Agent 专用 Token（必需）。
- `WUCAI_REGION`: `cn` | `eu` | `us`（默认 `cn`）。
- **数据隔离**: 各区域数据库物理隔离、互不互通；切换区域需使用该区域的 Token。
- **语言适配**: 根据 `$WUCAI_REGION` 决定回复语言：`cn` 使用中文，`eu/us` 使用 English。

### 区域对照表

| 区域 (Region) | 域名 (Domain) | 获取 Token 页面 |
| :--- | :--- | :--- |
| **cn** | `marker.dotalk.cn` | [点击获取](https://marker.dotalk.cn/#/personSetting/openapi) |
| **eu** | `eu.wucainote.com` | [点击获取](https://eu.wucainote.com/#/personSetting/openapi) |
| **us** | `us.wucainote.com` | [点击获取](https://us.wucainote.com/#/personSetting/openapi) |

## 🛠️ 命令定义 (Commands)

### 1. 列表与检索 (Discovery)

- `list-highlights`: 聚合查看最新划线。
  - `--range` (默认 `today`)、`--type 0|1|3`（0=全部, 1=文章, 3=日记）、`--page-size` (默认 12)、`--cursor`
- `list-articles`: 获取文章列表。
  - `--range`、`--status inbox|later|archive` (默认 `inbox`)、`--with-highlights`、`--page-size`、`--cursor`
- `list-diary`: 获取日记流。
  - `--range`、`--status` (默认 `all`)、`--with-highlights`、`--page-size`、`--cursor`
- `search-highlights --query <text>`: 跨文章精确搜索划线内容/批注。
- `search-articles --query <text>`: 搜索文章标题或页面笔记。

**💡 Range 参数逻辑 (Global Range Logic):**
所有支持 `range` 的命令均遵循以下时间筛选逻辑：
- **快捷键**: `today`, `yesterday`, `week`, `24h`, `48h`, `7d`。
- **单日查询**: `YYYY-MM-DD` (如 `2026-03-25`)。
- **区间查询**: `start:end` (如 `2026-03-01:2026-03-14`)。
- **🚨 硬性限制**: **所有查询（含快捷键及自定义区间）的跨度均不可超过 14 天。** 若用户请求超出此范围，AI 应告知用户限制，或由后端自动截取最近 14 天的数据。

### 2. 详情与内容 (Content Intelligence)

- `get-article`: 获取单篇文章所有划线及元数据。
  - 参数二选一：`--url <url>` 或 `--note-idx <id>`；用户粘贴链接时优先使用 `--url`。
  - 回答用户关于特定网页的问题前，建议先调用此命令获取已有划线和笔记。
- `get-article-content`: 获取全文剪藏文章的 Markdown 内容。
  - 参数二选一：`--url <url>` 或 `--note-idx <id>`。
  - **⚠️ 调用前提**: 仅当文章为全文剪藏状态 (`is_clipped=true`) 时才需要调用；未剪藏文章请勿调用。
  - **返回**: `content_url`（解析完成时为带签名的 Markdown 访问链接）、`parser_status` (`done`: 完成, `queue`: 排队中, `error`: 处理出错, `un_clipped`: 未剪藏, `article_not_found`: 文章不存在)。
  - **状态处理**: `parser_status=queue` 时可提示用户稍后再试；`done` 时可加 `--fetch` 直接获取 Markdown 正文。
    - `--fetch -o text` 直接输出 Markdown 正文；
    - `--fetch -o json` 将正文放入 `data.content`；
    - 仅允许 `https://*.aliyuncs.com` 链接，禁止跨域重定向，最大 5MB。

### 3. 操作与状态 (Action)

> 以下均为写入操作，仅在用户明确要求时执行。

- `append-diary --content <text>`: 向今日日记追加内容。
- `set-status --note-idx <id> --status inbox|later|archive`: 修改文章状态。
- `trash --note-idx <id>`: 将文章移入回收站。
- `update-note --note-idx <id> --note <text>`: 更新页面笔记/感悟。

## 📦 数据模型 (Data Models)

### ArticleDTO (文章/日记对象)

| 字段 | 类型 | 说明 |
| :--- | :--- | :--- |
| `note_idx` | string | 唯一标识 ID |
| `note_type` | int | **0/1**: 文章 (Article); **3**: 日记 (Diary) |
| `page_title` | string | 页面标题 |
| `page_url` | string | 原始网页链接 |
| `page_note` | string | 用户对该页面的整体评价/笔记 |
| `highlight_count` | int | 划线总数 |
| `is_clipped` | bool | 是否为全文剪藏 |
| `highlights` | HighlightDTO[] | 当 `with_highlights=true` 时包含划线内容 |
| `tags` | string | 标签（逗号分隔） |

### HighlightDTO (划线对象)

| 字段 | 类型 | 说明 |
| :--- | :--- | :--- |
| `h_id` | int64 | 划线唯一 ID |
| `content` | string | 网页高亮的原始文本 |
| `annotation` | string | 用户对该划线的批注/想法 |
| `image_url` | string | 关联的图片链接 |
| `tags` | string | 标签（逗号分隔） |

## 📋 响应解析规则

- **成功判定**: 返回 JSON 且 `code == 1`，从 `data` 字段提取内容。
- **失败判定**: `code != 1`（同时退出码非 0）时，必须读取并直接向用户反馈 `message` 内容。
- **分页**: 列表命令返回的 `data` 中可能包含 `next_cursor`；若非空，将其填入下一次的 `--cursor` 继续翻页。

## ⚠️ 错误处理与双语话术 (Error Handling)

| 错误码 (Code) | 场景 (Scenario) | AI 引导话术 (CN / EN) |
| :--- | :--- | :--- |
| **-1** | 网络错误/服务端异常 | "网络连接失败或服务器异常，请稍后重试。" / "Network or server error. Please retry." |
| **10000** | 业务通用异常 | 直接展示返回的 `message` 内容。 |
| **10010 / 10016** | Token 缺失/失效 | "Token 已失效或无效，请重新获取并配置。" / "Token expired or invalid. Please refresh your API Token." |
| **10035** | 范围/日期错误 | "查询跨度不能超过 14 天或日期格式有误。" / "Search range cannot exceed 14 days or invalid format." |
| **10104** | 系统维护 / 降级 | "五彩系统当前正在维护或处于降级模式，请稍后再试。" / "WuCai system is under maintenance." |
| **10401** | 会员受限 | "此功能仅限五彩会员使用，请前往[会员中心]。" / "This feature requires VIP membership." |
| **10404** | 内容不存在 | "未找到相关记录。请检查链接或区域 (`WUCAI_REGION`) 是否正确。" / "No records found. Please check URL or Region." |

## 💡 使用示例 (Examples)

```bash
# 查看今日划线
python3 wucai_cli/cli.py list-highlights --range today -o json

# 查看最近 48 小时文章划线
python3 wucai_cli/cli.py list-highlights --range 48h --type 1 -o json

# 查看本周日记（含正文）
python3 wucai_cli/cli.py list-diary --range week --with-highlights -o json

# 搜索划线内容
python3 wucai_cli/cli.py search-highlights --query "machine learning" -o json

# 获取文章详情（通过 URL）
python3 wucai_cli/cli.py get-article --url "https://example.com/article" -o json

# 获取剪藏文章的 Markdown 内容
python3 wucai_cli/cli.py get-article-content --note-idx abc123 -o json

# 解析完成后直接输出 Markdown 正文
python3 wucai_cli/cli.py get-article-content --note-idx abc123 --fetch -o text

# 追加日记
python3 wucai_cli/cli.py append-diary --content "今天学到了 AI Agent 的新模式" -o json
```

### 响应结构示例 (成功)

```json
{
  "code": 1,
  "data": {
    "highlights": [
      {
        "h_id": 123456,
        "content": "高亮文本内容",
        "annotation": "用户批注",
        "image_url": "",
        "tags": "",
        "created_at": 1700000000
      }
    ],
    "next_cursor": "eyJwIjoyfQ=="
  },
  "message": "",
  "timestamp": 1700000000
}
```

## 🔒 异常处理策略

- **Token 缺失**: 引导用户前往对应区域的 OpenAPI 页面获取 `wct-` Token。
- **链接一致性**: 严禁在海外模式 (`eu/us`) 下给出中文站链接，必须匹配当前 `$WUCAI_REGION`。
