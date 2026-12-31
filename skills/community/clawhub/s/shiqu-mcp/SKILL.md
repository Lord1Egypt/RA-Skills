---
name: shiqu-mcp
slug: reenva-shiqu-mcp
displayName: 识趣 MCP
version: 1.0.0
summary: 识趣网产品发现与社区 MCP，远程地址 https://www.shiqu.net/api/mcp
description: 通过识趣网远程 MCP 发现、搜索和查看精选科技产品，支持查看榜单与产品详情；授权后可由 AI 客户端起草并提交产品。
license: MIT
---

# 识趣 MCP

## 何时使用

当用户需要发现、搜索或查看识趣网上的科技产品、产品榜单，或需要通过 AI 客户端向识趣网起草、提交产品时使用。

## 远程 MCP

- Endpoint: `https://www.shiqu.net/api/mcp`
- Transport: `streamableHttp`
- Protocol: `2025-06-18`
- 只读工具无需登录
- 写入工具需要 OAuth 2.1 授权或 `shq_` Bearer 令牌
- 接入说明: `https://www.shiqu.net/mcp`

## 工具

| 工具 | 用途 | 是否需要授权 |
| --- | --- | --- |
| `list_top` | 查看识趣网榜单 | 否 |
| `get_product` | 查看产品详情 | 否 |
| `search` | 搜索产品 | 否 |
| `draft_product` | 起草产品草稿 | 是 |
| `submit_product` | 提交产品 | 是 |

## 客户端配置

```json
{
  "mcpServers": {
    "shiqu-mcp": {
      "type": "streamableHttp",
      "url": "https://www.shiqu.net/api/mcp"
    }
  }
}
```

## 使用说明

1. 先调用 `list_top` 或 `search` 获取产品线索。
2. 需要完整信息时调用 `get_product` 查看产品详情。
3. 需要向识趣网提交产品时，先完成 OAuth 2.1 授权或配置有 `submit` 权限的 `shq_` Bearer 令牌。
4. 写入前先调用 `draft_product` 整理字段，确认后再调用 `submit_product`。

## 相关链接

- 接入页: `https://www.shiqu.net/mcp`
- 公开仓库: `https://github.com/reenva/shiqu-MCP`
- 隐私政策: `https://www.shiqu.net/privacy`
- 使用条款: `https://www.shiqu.net/terms`