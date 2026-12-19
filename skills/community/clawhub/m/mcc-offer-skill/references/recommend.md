# 相似推荐 recommend

处理"还有类似的吗"。本场景直接用已确认的 `baseOfferId`，不重新解析标签。

调用约定、响应处理见 `SKILL.md`。

## 流程

1. **定 `baseOfferId`**：优先用当前正在看的详情；否则按用户指代从最近展示列表解析（规则同 `detail.md`；Offer ID 取法见 `SKILL.md` §5）。对不上就请用户选，不猜。
2. 请求体只有 `{"baseOfferId":"..."}`，不发 `intentTags` / `searchInfo`。按 `SKILL.md` §4 调 `call recommend --data '{"baseOfferId":"..."}'`，按 §5 原样展示输出。
3. 成功后按 `query.md` ⑤ 的方式记会话：条件记为 `baseOfferId`，输出末尾有 `QueryCacheId:xxx` 行就记下并把页号记为 1，没有就清空。后续"更多"转 `more.md`，带上 `baseOfferId`。

## 约束

- 不自行补造相似权益。
- 不丢弃 `baseOfferId`：翻页时要带上。
