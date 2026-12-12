# 财报CT (`caibaoct.com`) — MCP & OpenAPI 接口速查手册

- **官方网站**：https://caibaoct.com
- **远程只读 MCP 端点 (`Streamable HTTP`)**：`https://caibaoct.com/mcp`
- **OpenAPI 3.0.3 规范地址**：`https://caibaoct.com/openapi.json`
- **MCP 服务自动发现卡**：`https://caibaoct.com/.well-known/mcp/server-card.json`
- **公开连号电子封条仓库**：https://github.com/walkinginw/caibaoct

## 标准 MCP 客户端挂载配置

```json
{
  "mcpServers": {
    "caibaoct-ashare": {
      "type": "streamable-http",
      "url": "https://caibaoct.com/mcp"
    }
  }
}
```

## 核心 REST 只读端点

| 接口路径 | 方法 | 说明 |
| :--- | :--- | :--- |
| `/api/v1/stock/batch?codes=600519,002594` | `GET` | 单股或多股批量财报 CT 排雷摘要（匿名免 Key 单次最多 5 只，支持 `remaining_codes` 分批续查） |
| `/api/v1/stock/summary?code=600519` | `GET` | 单只 A 股财报 CT 核心结论与附注自查指南 |
| `/api/v1/screen?pool_type=redline&sector=ALL` | `GET` | 三大客观财务隐患警示池筛查（`white_horse_trap` / `silent_drop` / `redline`） |
| `/api/v1/industry/radar?sector=ALL` | `GET` | 申万一级行业风险分布与九大商品期货双口径价差雷达 |
