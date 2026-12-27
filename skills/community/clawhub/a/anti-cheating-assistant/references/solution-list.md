# 检索接口

风控知识库对外检索服务。两个入口，同一套计费：

- **REST 端点** `POST /api/rag/search` —— 对外主接口，服务器、脚本、任何 HTTP 客户端都能调
- **MCP 端点** `POST /mcp` —— 供支持 MCP 2026-07-28 无状态协议的 Agent（Claude Desktop、Cursor、Hermes 等）发现并调用；客户端需要能处理支付宝 AI 付的 HTTP 402

## 一、服务地址

| 用途 | 地址 |
|---|---|
| REST 检索 | `POST https://mcp.hdconsultatio.com/api/rag/search` |
| MCP 端点 | `POST https://mcp.hdconsultatio.com/mcp` |
| 健康检查 | `GET https://mcp.hdconsultatio.com/health` |

健康检查返回：`{"status":"ok","backend":"local","tool":"rag_query"}`

## 二、计费方式

按次计费，**0.05 元／次**，走支付宝 AI 付（Alipay Machine Pay 协议，HTTP 402）。

- 每次检索计一次，`top_k` 取 1–10，默认 3
- 未付款的请求**不会执行检索**，也不会扣钱，只是返回账单

## 三、调用 REST 端点

### 3.1 请求

两种参数写法都可，效果相同：

```bash
# 写法一：body（推荐）
curl -X POST "https://mcp.hdconsultatio.com/api/rag/search" \
  -H "Content-Type: application/json" \
  -d '{"query":"营销反作弊的账务模型","top_k":3}'

# 写法二：URL 参数（老写法，兼容保留）
curl -G -X POST "https://mcp.hdconsultatio.com/api/rag/search" \
  --data-urlencode "business_mode=跨境电商" \
  --data-urlencode "risk_mode=反洗钱"
```

老写法的 `business_mode` 与 `risk_mode` 会用空格拼成一个检索词，至少传一个。

**中文必须 URL 编码。** 直接把中文写进 URL（如 `?business_mode=营销安全`）会让 HTTP 请求行出现非 ASCII 字节，网关在应用层之前就以 `400 Invalid HTTP request received` 拒绝。用 `curl --data-urlencode`、或把中文放进 JSON body 都可以。

### 3.2 第一次调用：返回 402

```http
HTTP/1.1 402 Payment Required
Payment-Needed: eyJwcm90b2NvbCI6IHsib3V0X3RyYWRlX25vIjogIlJBRzE3...
```

```json
{
  "code": "Payment-Needed",
  "message": "本次调用需要付费 0.05 CNY。HTTP 402 表示请求合法但需要先付款；账单完整内容在响应头 Payment-Needed 内（Alipay Machine Pay 协议，base64url 编码的 JSON，含 out_trade_no / amount / seller_signature）。付款后原样重发同一请求，并带上 Payment-Proof 请求头即可拿到结果。",
  "amount": "0.05",
  "currency": "CNY",
  "goods_name": "风控知识库检索",
  "out_trade_no": "RAG17968886590248e111c9e24d80",
  "pay_before": "2026-12-10T07:54:19.630289+00:00",
  "payment": {
    "protocol": "alipay-machine-pay/2.0",
    "bill_header": "Payment-Needed",
    "proof_header": "Payment-Proof",
    "service_id": "API_5DCAC838E7BD4550",
    "seller_id": "2088941759497234",
    "flow": [
      "1) 不带 Payment-Proof 调用，收到 HTTP 402 与 Payment-Needed 账单",
      "2) 按账单金额在支付宝完成支付（买家 Agent 已绑定 AI 付时可自动完成）",
      "3) 原样重发本次请求，附加 Payment-Proof 请求头",
      "4) 服务端 verify 通过后返回结果，并调用 fulfillment.confirm 结单"
    ]
  },
  "docs": "https://github.com/jshdcn/anti-cheating-assistant/blob/main/references/solution-list.md"
}
```

`out_trade_no` 与 `pay_before` 每次未付款调用都会新生成一单，用最新那单付款即可。

### 3.3 付款后重发

保留原来的请求体，加一个 `Payment-Proof` 头：

```bash
curl -X POST "https://mcp.hdconsultatio.com/api/rag/search" \
  -H "Content-Type: application/json" \
  -H "Payment-Proof: <支付宝 AI 付返回的凭证>" \
  -d '{"query":"营销反作弊的账务模型","top_k":3}'
```

```json
{
  "result": "[1] book_15_附录四 如何做营销安全.md (score=0.83)\n控。如果反作弊是实时产出结果且覆盖率 100% 的话……\n\n[2] ……",
  "query": "营销反作弊的账务模型",
  "top_k": 3,
  "results": [
    {"source": "book_15_附录四 如何做营销安全.md", "score": 0.83, "text": "控。如果反作弊是……"}
  ],
  "elapsed_ms": 287,
  "resource_id": "/api/rag/search",
  "trade_no": "2026...",
  "out_trade_no": "RAG17968...",
  "already_fulfilled": false
}
```

- `result` 是拼好的整段文本，老调用方只读这一个字段即可
- `results` 是结构化片段，字段固定为 `source` / `score` / `text`
- 同一笔支付重复提交，返回 `already_fulfilled: true`，且不会再生成新订单

## 四、调用 MCP 端点

MCP 端点只支持 **MCP 2026-07-28 无状态协议**：没有 `initialize` 握手，也没有 `Mcp-Session-Id`；每个请求自带协议版本、客户端能力与身份，服务端不依赖之前的请求或连接。旧版 `initialize` 与不带 `_meta` 的请求会返回 `400`。

### 4.1 每个请求的固定要求

HTTP 头（缺失或不匹配按规范回 `400` + JSON-RPC `-32020`）：

| 头 | 值 |
|---|---|
| `Content-Type` | `application/json` |
| `Accept` | `application/json, text/event-stream` |
| `MCP-Protocol-Version` | `2026-07-28`，必须与 body 里 `params._meta` 的版本一致 |
| `Mcp-Method` | JSON-RPC 的 `method`，如 `server/discover`、`tools/list`、`tools/call` |
| `Mcp-Name` | 仅 `tools/call` 必填，值为工具名 `rag_query` |

JSON-RPC body 的 `params._meta`（必填，缺失回 `400` + `-32602`）：

```json
"_meta": {
  "io.modelcontextprotocol/protocolVersion": "2026-07-28",
  "io.modelcontextprotocol/clientInfo": {"name": "your-agent", "version": "1.0"},
  "io.modelcontextprotocol/clientCapabilities": {}
}
```

- `protocolVersion` 只支持 `2026-07-28`；传其它版本回 `400` + `-32022`，`data.supported` 里列出支持的版本
- `clientCapabilities` 必填，无特殊能力传 `{}` 即可
- `clientInfo` 建议带，用于统计与排障
- 每个请求独立处理，可以落在任意实例上；不需要保持同一连接

### 4.2 发现服务（server/discover）

```bash
curl -s -X POST https://mcp.hdconsultatio.com/mcp \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -H "MCP-Protocol-Version: 2026-07-28" \
  -H "Mcp-Method: server/discover" \
  -d '{"jsonrpc":"2.0","id":1,"method":"server/discover","params":{"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientInfo":{"name":"your-agent","version":"1.0"},"io.modelcontextprotocol/clientCapabilities":{}}}}'
```

返回里带 `instructions`，直接写明付费机制：

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "resultType": "complete",
    "supportedVersions": ["2026-07-28"],
    "capabilities": {"tools": {}},
    "instructions": "本服务提供 RAG 检索工具 rag_query，不认任何 API Key，每次调用按次计费。未带 Payment-Proof 时返回 HTTP 402 与 Payment-Needed 响应头（支付宝 AI 付 Machine Pay 账单）；按账单付款后，原样重发同一请求并附加 Payment-Proof 请求头即可取到结果。",
    "ttlMs": 3600000,
    "cacheScope": "public",
    "_meta": {"io.modelcontextprotocol/serverInfo": {"name": "rag-mcp", "version": "1.2.0"}}
  }
}
```

### 4.3 列出工具

```bash
curl -s -X POST https://mcp.hdconsultatio.com/mcp \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -H "MCP-Protocol-Version: 2026-07-28" \
  -H "Mcp-Method: tools/list" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientCapabilities":{}}}}'
```

只有 `rag_query` 一个工具：

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `query` | string | ✅ | 检索问题或关键词 |
| `top_k` | integer | — | 返回片段数，1–10，默认 3 |

（历史上的 `rag_search` 工具已下线，调用会得到 `-32601` 并提示改用 `rag_query`。）

### 4.4 调用

```bash
curl -s -X POST https://mcp.hdconsultatio.com/mcp \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -H "MCP-Protocol-Version: 2026-07-28" \
  -H "Mcp-Method: tools/call" \
  -H "Mcp-Name: rag_query" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"rag_query","arguments":{"query":"营销反作弊","top_k":3},"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientCapabilities":{}}}}'
```

未带 `Payment-Proof` 时返回 **HTTP 402**，同时按 JSON-RPC 错误体返回：

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "error": {
    "code": 402,
    "message": "Payment-Needed",
    "data": { "code": "Payment-Needed", "amount": "0.05", "currency": "CNY",
              "out_trade_no": "RAG17968...", "pay_before": "...",
              "payment": {"protocol": "alipay-machine-pay/2.0", "bill_header": "Payment-Needed",
                          "proof_header": "Payment-Proof", "service_id": "API_5DCAC838E7BD4550",
                          "seller_id": "2088941759497234", "flow": ["..."]},
              "docs": "..." }
  }
}
```

`error.code` 用正数 `402`（与 HTTP 状态码对应；MCP 只禁用了历史负数码 `-32002`，正数属于应用自定义区间）。`error.data` 与 REST 端点的 402 响应体完全一致，付款后带 `Payment-Proof` 重发同一份 JSON-RPC 请求体（`id` 与请求头保持不变）即可。

带了 `Payment-Proof` 但校验未通过时，同样是 HTTP 402，形态变成：

```json
{"jsonrpc":"2.0","id":1,"error":{"code":402,"message":"PROOF_INVALID","data":{"detail":"Payment-Proof 解码失败: ..."}}}
```

`message` 是 §六 里的错误码，`data.detail` 是具体原因。这类错误不要原样重试，先按 `detail` 修正凭证或参数。

付费成功时返回标准 `CallToolResult`，带 `resultType` 与 `serverInfo`：

```json
{"jsonrpc":"2.0","id":1,"result":{"resultType":"complete","content":[{"type":"text","text":"{\"query\":\"...\",\"top_k\":3,\"results\":[...]}"}],"_meta":{"io.modelcontextprotocol/serverInfo":{"name":"rag-mcp","version":"1.2.0"}}}}
```

`result.content[0].text` 是 JSON 字符串，需再解析一次。

### 4.5 MCP 错误与状态

| HTTP 状态 | JSON-RPC `error.code` | 含义 | 处理 |
|---|---|---|---|
| 400 | `-32020` | `MCP-Protocol-Version` / `Mcp-Method` / `Mcp-Name` 缺失或与 body 不一致 | 按 §4.1 补齐请求头 |
| 400 | `-32602` | 缺少 `_meta` 必填字段（`protocolVersion` / `clientCapabilities`）或参数不合法 | 按 §4.1 补 `_meta` / 参数 |
| 400 | `-32022` | 协议版本不支持，`data.supported` 列出支持版本 | 换用 `2026-07-28` 重试 |
| 400 | `-32601` | 调用了已移除的 `initialize` 握手 | 改用 §4.2 的 `server/discover` 与无状态请求 |
| 404 | `-32601` | 未知方法（如已移除的 `ping`） | 改用 `server/discover` / `tools/list` / `tools/call` |
| 405 | — | 对 `/mcp` 发了 GET 或 DELETE | 只用 POST |
| 202 | — | 通知（无 `id`）已受理，无响应体 | — |
| 402 | `402` | 需要付款（`Payment-Needed`）或凭证校验失败（`message` 为 §六 错误码） | 同 REST：付款后带 `Payment-Proof` 重发；校验类错误按 `message`/`detail` 处理 |

旧版 MCP 客户端（`initialize` 握手或请求不带 `_meta`）会被 `400` 拒绝，不会自动降级。

## 五、402 与 Payment-Needed 详解

### 5.1 402 是什么意思

`402 Payment Required` 在这里的语义是：**请求本身合法，服务愿意提供，但需要先为这一次调用付款**。它不是鉴权失败，也不是服务不可用。服务端此时没有执行检索、没有产生任何费用。

### 5.2 Payment-Needed 头里是什么

base64url 编码的 JSON 账单，解码后两段：

| 段 | 字段 | 说明 |
|---|---|---|
| `protocol` | `out_trade_no` | 本次订单号，付款与对账都用它 |
| | `amount` / `currency` | 金额与币种（CNY） |
| | `resource_id` | 本次计费的资源标识，如 `/api/rag/search` |
| | `pay_before` | 支付截止时间（UTC），过期后该单作废 |
| | `seller_signature` / `seller_sign_type` | 卖方对账单的 RSA2 签名，买家侧用于验真 |
| | `seller_unique_id` | 卖方商户号 |
| `method` | `seller_name` / `seller_id` / `seller_app_id` | 收款方信息 |
| | `goods_name` | 商品名 |
| | `service_id` | 计费服务 ID（`API_5DCAC838E7BD4550`） |

### 5.3 完整支付流程

1. 不带 `Payment-Proof` 调用端点 → 收到 `402` + `Payment-Needed` 账单
2. 按账单金额在支付宝完成支付。买家侧 Agent 已接入 AI 付时可自动完成；人工支付则在支付宝内确认
3. 原样重发**同一份请求**，附加 `Payment-Proof` 头
4. 服务端 `verify` 通过后返回结果，并调用 `fulfillment.confirm` 结单

### 5.4 Payment-Proof 从哪来

由支付宝 AI 付在买家侧支付完成后签发，内含 `payment_proof` 与 `trade_no`。服务端只做校验，不生成该凭证。

## 六、错误码

REST 端点的 HTTP 层（MCP 端点的 400/404/405/202 等状态见 §4.5）：

| 状态 | 含义 | 处理 |
|---|---|---|
| 400 | 缺少检索条件（`query` 与 `business_mode/risk_mode` 都没传） | 补参数 |
| 402 | 需要付款（`Payment-Needed`），或凭证校验未通过（`code` 为下表之一） | 按账单付款后带 `Payment-Proof` 重发；校验类错误不要重试，先看 `message` |
| 502 | 检索后端不可用，或付费订单交付失败 | 稍后重试；持续出现请联系我们 |
| 503 | 服务端按量付费未启用 | 联系服务方 |
| 200 | 正常，`result` 内为检索结果 | — |

付费校验失败时返回的 `code`：

| code | 含义 |
|---|---|
| `PROOF_INVALID` | `Payment-Proof` 解码失败，或缺 `payment_proof` / `trade_no` |
| `VERIFY_ERROR` | 调支付宝验付接口失败 |
| `NOT_ACTIVE` | 凭证未激活 |
| `ORDER_NOT_FOUND` | 本地无此订单（订单号对不上，或单据已清理） |
| `OUT_TRADE_NO_MISSING` | 验付响应未返回 `out_trade_no` |
| `TRADE_NO_MISMATCH` | `trade_no` 与订单记录不一致 |
| `TRADE_NO_REUSED` | 该 `trade_no` 已用于其它订单，不可重复使用 |
| `AMOUNT_MISMATCH` / `AMOUNT_MISSING` | 支付金额与订单不一致，或验付未返回金额（生产环境拒绝交付） |
| `CURRENCY_MISMATCH` | 币种非 CNY |
| `RESOURCE_ID_MISMATCH` | 订单资源与本次请求不一致（比如用 A 接口的单据调 B 接口） |
| `PAY_EXPIRED` | 已过 `pay_before` |
| `FULFILLMENT_FAILED` | 付款成功但检索未能生成结果（此时可凭同一 `Payment-Proof` 重试） |
| `FULFILLMENT_CONFIRM_FAILED` | 结果已返回但结单确认失败，服务端会自动重试，无需你处理 |

## 七、给调用方 Agent 的建议

- 调 MCP 端点前先确认自己按 MCP 2026-07-28 发请求：`params._meta` 带 `protocolVersion` 与 `clientCapabilities`，HTTP 头带齐 `MCP-Protocol-Version`、`Mcp-Method`（`tools/call` 另带 `Mcp-Name`）；不要再用 `initialize`
- 先调 `server/discover` 读 `instructions` 与 `supportedVersions`，再决定是否调用；不要假设免费
- 收到 402 时，把 `amount` 与 `goods_name` 告知用户，或按 `payment.flow` 走自动支付
- 不要把 402 当作"服务不可用"上报给用户，它是正常的计费握手
- 没接入支付宝 AI 付的客户端无法自动处理 402，会把这次调用当失败：需要由用户按账单人工付款，再用同一请求体加 `Payment-Proof` 重发，或换用能处理 AI 付的调用方
- 不要拿同一笔订单的 `Payment-Proof` 去请求不同 `resource_id`，会得到 `RESOURCE_ID_MISMATCH`
