# 详情 detail

处理"某个 Offer 的详情"。本场景不做意图解析，直接按指代定位 Offer。

调用约定、响应处理见 `SKILL.md`。

## 流程

1. **定 `offerId`**：从会话最近展示的列表按用户指代解析（ID 取法见 `SKILL.md` §5）——"第 N 个"按序号，"星巴克那个"按商户或标题唯一匹配。对不上或多个候选时列出候选标题请用户选，不猜。
2. 按 `SKILL.md` §4 调 `call detail --offer-id <offerId>`，按 §5 原样展示输出。
3. 成功后把当前 `offerId` 记入会话；用户接着问"还有类似的吗"：把当前 `offerId` 作 `baseOfferId`，转 `recommend.md`。

## 约束

- 不重新做意图解析。
- 不改写、不补造输出里的任何内容，包括链接。
