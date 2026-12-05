# 文本翻译

POST https://ai-skills.open-idea.net/api/v1/mongolian-ai/translation（JSON）

- 字段：`from`、`to`、`content`。`from`/`to` 仅 zh、mw、mn 且不同；`content` 最多 4000 字符。
- 六个方向均直接支持：zh↔mw、zh↔mn、mw↔mn；mw↔mn 不经中文中转。
- 成功只提取 `data.tgtText`。

长文按段落或句子拆成不超过 4000 字符的段，保留顺序，每段独立 Idempotency-Key；不得截断原文，也不得用对话结果冒充翻译。
