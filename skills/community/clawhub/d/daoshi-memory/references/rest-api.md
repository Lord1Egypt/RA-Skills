# DAOSHI REST 接口（技能脚本用到的那几条）

基地址缺省 `https://daoshi.me`；全部请求带 `Authorization: Bearer dsk_…`，请求体与响应都是 JSON（UTF-8）。
错误响应统一为 `{"error":{"code":"…","message":"…"}}`；401/403 鉴权失败，429 限流并带 `Retry-After` 头，400 参数错。
`scripts/daoshi.py` 就是对这几条的薄封装，自己写客户端时照此即可。

## POST /v1/recall —— 召回

```json
{
  "query": "用户的问题或线索",
  "mode": "associative | verify",
  "budgetTokens": 3000,
  "tsFrom": 1764518400000,
  "tsTo": 1765123199999,
  "sessionId": "可选，与 store 一致可做会话内去重",
  "maxItems": 20,
  "render": true
}
```

- `mode` 缺省 `associative`（联想，允许"想当然"）；问具体某事或某段时间用 `verify`（只认直接命中）。
- `tsFrom` / `tsTo` 是 unix **毫秒**；脚本把 `--from/--to` 的本地日期换算成这两个值。
- 响应：

```json
{
  "block": "渲染好的注入文本（开头是使用守则，后面是记忆条目）；空结果为空串",
  "empty": false,
  "items": [{ "id": 123, "uuid": "…", "content": "…", "createdAt": 1765000000000, "source": "mcp-paraphrase" }],
  "usedTokens": 333,
  "budgetTokens": 3000
}
```

`block` 可以原样并入模型上下文；`items[].id` 供 `/v1/forget` 用。

## POST /v1/memories —— 写入一轮对话

```json
{
  "items": [
    { "role": "user", "content": "用户原话" },
    { "role": "assistant", "content": "回复要点" }
  ],
  "source": "skill",
  "importance": 0.8,
  "sessionId": "可选"
}
```

`role` 取 `user | assistant | system | tool`；`importance` 0..1 抬高重要度下限（用户强调"记住"时给高值）。
响应 `{ "ids": [..], "uuids": [..], "sessionId": "…" }`。

## GET /v1/stats —— 记忆库规模

响应 `{ "messages": N, "tags": N, "edges": N, "pendingJobs": 0, "topTags": [{ "norm": "…", "kind": "word|time|…", "df": N }], "schemaVersion": "…" }`。
`pendingJobs` 是尚未完成的打标任务数，0 表示索引已追平。

## POST /v1/forget —— 删除 / 静音

```json
{ "memoryIds": [12, 34] }
```
或
```json
{ "tag": "某个词", "unmute": false }
```

- `memoryIds` 软删指定记忆（之后不再被召回）；`tag` 静音一个标签词（之后不再据它联想），`unmute: true` 解除。
- `tag` 给了多词短语会被拒绝并在响应 `ambiguous` 里给出候选，逐个传。
- 响应 `{ "deleted": N, "affectedTags": ["…"], "ambiguous": ["…"] }`。

## MCP 端点

同一服务在 `/mcp` 提供 Streamable HTTP 形态的 MCP（鉴权同上），七个工具：
`memory_recall` `memory_store` `memory_import_file` `memory_forget` `memory_stats` `memory_search_graph` `DAOSHI_AI`。
接法见 [mcp-setup.md](mcp-setup.md)。
