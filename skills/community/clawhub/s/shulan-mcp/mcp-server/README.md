# shulan-mcp — 数懒数据中台 MCP Server

ShuLan MCP Server wraps the ShuLan AI data platform REST API as MCP tools for Claude Code, Cursor, ChatGPT Actions and other AI clients.

## 能力 / Tools

- `shulan_health` — 服务状态检查 / service health check
- `shulan_create_task` — 创建数据调研任务（自动扣费，多退少不补）/ create data research tasks
- `shulan_get_task` — 查询任务状态与报告 / query task status & report
- `shulan_market` — 查询报告市集 / browse the report marketplace
- `shulan_get_report` — 获取报告详情 / fetch report details

## 安装 / Install

Claude Code（`~/.claude/mcp.json`）：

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

Cursor 直连托管端点：

```json
{
  "name": "shulan-data",
  "url": "https://shulan.io/mcp",
  "headers": { "Authorization": "Bearer sl_你的密钥" }
}
```

本地运行：

```bash
npm install
SHULAN_API_KEY=sl_你的密钥 SHULAN_BASE_URL=https://shulan.io npm start
```

## 官网 / Website

https://shulan.io — 在「开放接入」页面生成 `sl_` 前缀 API Key（按实际用量结算，多退少不补）。
托管 MCP 端点：`https://shulan.io/mcp`；OpenAPI 规范：`https://shulan.io/v1/openapi.json`。

## License

MIT
