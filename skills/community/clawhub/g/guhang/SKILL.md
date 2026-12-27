---
name: guhang
description: "A股行情数据平台（guhang）Agent Skill：只读查询 A 股实时行情、L1 分钟 bar、涨停/跌停与连板梯队、集合竞价、题材板块、龙虎榜、新闻公告、研报/F10 内容混合检索、历史分钟线、复权/回测数据与数据质量。面向 Agent 提供场景包优先的 REST/MCP/SSE 入口、任务路由、元数据搜索、配额自查与连接自检；仅作只读数据查询，不构成投资建议、不提供荐股或交易服务。"
metadata:
  version: "0.9.0"
  homepage: "https://guhang123.com"
---

# A股行情数据平台（guhang）

只读 A 股行情/资讯/数据服务：REST `/v1/*` + MCP `/mcp`（Streamable HTTP）+ SSE `/v1/stream/*`。
本技能只做调用引导与安全自查，不内置 API Key；请先在官网首页用手机号验证后自动获取密钥（免费），并仅保存在本技能用户目录的 `config/guhang.json`（已 gitignore）。

## 首次使用

1. 配置服务地址与 API Key（二选一）：
   - 编辑 `config/guhang.json`（参考 `config/config.example.json`，字段 `base_url` / `auth_token`）；
   - 或设置环境变量 `GUHANG_SERVER` / `GUHANG_TOKEN`。
   不要把真实 Key 写入仓库或提交到 git。
2. 运行连接自检（优先 Node/Python 均可；本技能脚本为 Python 标准库、零依赖）：
   ```bash
   python scripts/guhang_skill.py check
   ```
   输出 `SELFCHECK_RESULT:` 且 `selfcheck_ok` 为 true 即可用；失败按 `hint` 处理。
3. 先看任务路由再取数：
   - 阅读 `references/task-routes.md`，或调用 `GET https://guhang123.com/v1/task-routes?goal=...` / MCP `get_task_routes`。
   - 不确定表/字段名：先 `GET https://guhang123.com/v1/meta/search?q=...` / MCP `search_meta` → `describe_table` → `query_market`，**禁止猜字段/单位**。

## 使用原则

- **场景包优先**：每日复盘、连板梯队、个股一页纸、盘前简报、题材雷达、行业强度、事件流、席位画像先走 `/v1/packs/*`（MCP 同名工具）；需要明细再下钻 `describe_table`/`query_market`。
- **先搜后查**：`search_meta(q)` 找候选 → `describe_table` 看中文口径/单位/坑/样例 → `query_market`；口径定义看 `references/definitions.md`。
- **数据不足如实说明**：场景包/列表响应带 `quality_ok`、`warnings`、`date_note`、`has_more`、`snapshot_id`；缺失数据为 null 并写入 warnings，不要编造。
- **默认参数**：日期 `YYYYMMDD`（Asia/Shanghai）；代码支持 `600519` / `600519.SH` / `sh600519`；默认返回已截断，按 `has_more`/`offset`/`next_before_id`/`limit` 翻页。
- **配额与限流**：普通请求与重查询（场景包/分钟线归档/数据集/SSE/大 limit 或大时间窗）分别消耗 `X-RateLimit-*` 与 `X-Heavy-RateLimit-*`；超限 429 按 `Retry-After` 退避。查自己的额度/有效工具用 `GET https://guhang123.com/v1/me/usage` 或 MCP `get_my_usage`。
- **实时数据**：少量代码用 `GET /v1/quote` 或 `get_quote`；全市场用 SSE `/v1/stream/full` 或 `/v1/stream/events` + `/v1/stream/market`，不要逐只轮询全市场。
- **认证**：`Authorization: Bearer ghk_...`；MCP 客户端配置示例见 `references/rest-api.md`。
- **反馈问题**：遇到工具报错、数据缺失/错误、文档不清或缺少能力，带上响应中的 `request_id`、`tool` 调用 MCP `submit_feedback` 或 `POST https://guhang123.com/v1/feedback`（`category=bug|data|docs|feature|other`，`message` 5~2000 字；勿提交 key/token/密码）；反馈会提交给管理员人工跟进。

## 文档导航（按需加载）

| 需求 | 参考文档 |
|---|---|
| 不知道用哪个工具/端点 | `references/task-routes.md`（任务→首选入口、备用工具、scope、边界） |
| 场景包与统一信封 | `references/packs.md` |
| 新闻/公告/研报/F10/archive 内容检索（关键词+向量混合） | `references/content-search.md` |
| REST/MCP 认证、端点、工具清单 | `references/rest-api.md` |
| 实时行情/SSE/重连 | `references/realtime.md` |
| 标准配方与示例 | `references/recipes.md` |
| 单位/复权/涨跌停/采样口径 | `references/definitions.md` |
| 配额、重查询限流、结果截断、自检 | `references/limits-and-quota.md` |
| 错误码与自愈 hint | `references/errors.md` |

## 快速调用示例

```bash
export GUHANG_SERVER="https://guhang123.com"
export GUHANG_TOKEN="ghk_... "
python scripts/guhang_skill.py check

# 每日复盘场景包（REST）
curl -H "Authorization: Bearer $GUHANG_TOKEN" "$GUHANG_SERVER/v1/packs/review"

# 先搜表/字段，再 describe_table / query_market
curl -H "Authorization: Bearer $GUHANG_TOKEN" "$GUHANG_SERVER/v1/meta/search?q=%E6%88%90%E4%BA%A4%E9%A2%9D"

# 内容混合检索（新闻/公告/研报/F10/archive；向量不可用自动降级关键词）
curl -H "Authorization: Bearer $GUHANG_TOKEN" "$GUHANG_SERVER/v1/search?q=%E8%B4%B5%E5%B7%9E%E8%8C%85%E5%8F%B0%E5%88%86%E7%BA%A2"
```

MCP 客户端（Streamable HTTP）配置：

```json
{"mcpServers":{"guhang":{"type":"streamable-http","url":"https://guhang123.com/mcp","headers":{"Authorization":"Bearer ghk_..."}}}}
```

## 脚本说明

- `scripts/guhang_skill.py check`：调用 `/v1/status`（公开）与 `/v1/meta/selfcheck`（Bearer）验证连通性、密钥权限、语义层与版本；不打印密钥。
- 没有配置 Key 时可用 `--public` 仅检查公开连通性（不会验证认证）。
- 调用完成后请删除临时生成的取数脚本/中间文件。
