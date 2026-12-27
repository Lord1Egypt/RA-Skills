# 分页 more

处理会话里已有查询或推荐结果时的"更多 / 下一页"。本场景只用会话里保存的首次条件，不重新解析需求；会话里没有上一轮查询或推荐时不进入本场景，按新查询走 `query.md`。

调用约定、响应处理见 `SKILL.md`。

## 流程

1. 从会话取 `QueryCacheId` 和当前页号，目标页 = 当前页号 + 1。上一轮已到末页（`QueryCacheId` 已清空）时仍可调用，`queryCacheId` 传空串，其余照常，由服务端给出说明。
2. 带上首次全部条件：查询场景带原来的 `searchInfo` 或 `intentTags`、`filters` 和 `fixed`（与首次 query 相同，见 `query.md` ①'），推荐场景带 `baseOfferId`；用不到的字段传空。不能只传 `queryCacheId` 和 `page`。
3. 按 `SKILL.md` §4 调 `call more --data '<含 queryCacheId/page/原始条件的 JSON>'`，按 §5 原样展示输出。
4. 更新会话状态，只看输出末尾有没有 `QueryCacheId:xxx` 行：

| 输出末尾 | 会话状态 |
|---|---|
| 有，且和刚发出的相同 | 页号 = 目标页，`QueryCacheId` 不变 |
| 有，但和刚发出的不同 | 以新值替换，页号 = 1（等于重新从第 1 页开始） |
| 没有 | `QueryCacheId` 清空；后面用户再要"更多"仍可调用，由服务端给出说明 |

请求 JSON 示例：

```json
{"queryCacheId":"cache_123","page":2,"intentTags":[{"tagName":"温泉度假","matchScore":85}],"filters":{"regionCodes":["HK"]},"fixed":{"bank":false,"cardBankName":""},"baseOfferId":""}
```

## 约束

- 不传 `pageSize`；发出的 `queryCacheId` 以会话里最新值为准，不用被替换掉的旧值。
- 不把用户后说的新条件混进分页：分页冻结首次条件，新条件走新的 query。
- 展示内容里的 Offer 追加进会话的指代列表（含 Offer ID，取法见 `SKILL.md` §5）。
