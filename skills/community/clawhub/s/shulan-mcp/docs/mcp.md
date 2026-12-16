# 数懒对外开放接入（MCP / OpenAPI / Skill）

数懒数据中台对外提供三种接入方式，全部走 `https://shulan.io` 生产域名，按点数计费（多退少不补）：

| 方式 | 入口 | 适用 |
|---|---|---|
| MCP 本地 stdio | `npx -y shulan-mcp@latest` | Claude Code / Cursor / 豆包 / Kimi 等支持 npx 的客户端 |
| MCP 托管端点 | `https://shulan.io/mcp`（Streamable HTTP，Bearer `sl_` 鉴权） | Coze / 元器 / 百炼 / Dify / Cursor 直连 |
| REST / OpenAPI | `https://shulan.io/v1/*` + `https://shulan.io/v1/openapi.json` | 飞书智能伙伴 / 文心一言 / ChatGPT Actions / 任意后端 |

## API Key

1. 登录 https://shulan.io → 「开放接入」页（/open）→「我的 API Key」生成 `sl_` 前缀密钥（仅展示一次）。
2. REST/MCP 请求携带 `Authorization: Bearer sl_…`。
3. 计费按点数：创建任务预扣，完成按实际用量结算，多退少不补。剩余点数与用量可在 `/open` 页面或 `GET /v1/credits` 查看。

## MCP 工具

- `shulan_health` — 服务状态检查
- `shulan_create_task` — 创建数据调研任务（自动扣费，多退少不补），参数：question / taskType / dataSources / cost / frequency
- `shulan_get_task` — 查询任务状态与报告（status: queued/running/done/failed）
- `shulan_market` — 查询报告市集（已上架交付物）
- `shulan_get_report` — 获取报告详情（含 HTML/MD 链接与结构化数据）

## Claude Code / 常见 MCP 客户端

`~/.claude/mcp.json`：

```json
{
  "mcpServers": {
    "shulan-data": {
      "command": "npx",
      "args": ["-y", "shulan-mcp@latest"],
      "env": {
        "SHULAN_API_KEY": "sl_你的密钥",
        "SHULAN_BASE_URL": "https://shulan.io"
      }
    }
  }
}
```

Cursor（直连托管端点）：

```json
{
  "name": "shulan-data",
  "url": "https://shulan.io/mcp",
  "headers": { "Authorization": "Bearer sl_你的密钥" }
}
```

## Agent 平台（Coze / 元器 / 百炼 / Dify / FastGPT）

- MCP 地址：`https://shulan.io/mcp`
- 传输方式：Streamable HTTP（SSE 兼容）
- 鉴权头：`Authorization: Bearer sl_你的密钥`

## OpenAPI（飞书 / 文心 / ChatGPT Actions）

导入 `https://shulan.io/v1/openapi.json`（OpenAPI 3.1，server: https://shulan.io/v1），鉴权 Bearer `sl_`。

## REST 示例

```bash
curl -X POST https://shulan.io/v1/tasks \
  -H "Authorization: Bearer sl_你的密钥" \
  -H "Content-Type: application/json" \
  -d '{"question":"广州最近比较火的探店博主有哪些？给出报价与ROI方案","dataSources":["蝉小妹机构版","千梨数据机构版"],"cost":12}'
```

返回 `{ task_id, status, charged_points, ... }`，随后 `GET /v1/tasks/{task_id}` 轮询至 `status=done`。

## 本地开发（npm 包 shulan-mcp）

```bash
npm install -g shulan-mcp
SHULAN_API_KEY=sl_你的密钥 SHULAN_BASE_URL=https://shulan.io shulan-mcp
```

仓库内调试：`cd infra/mcp/mcp-server && pnpm install && SHULAN_API_KEY=... node server.js`
