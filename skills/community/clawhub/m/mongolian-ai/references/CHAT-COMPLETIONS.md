# 对话补全

POST https://ai-skills.open-idea.net/api/v1/mongolian-ai/chat/completions（JSON）

- `messages` 1–100 条；`role` 为 system、user 或 assistant，`content` 最多 4000 字符。
- 可用 system 消息指定只用中文、传统蒙古文或西里尔蒙古文回复。
- 不发送 from/to、model、temperature、max_tokens；模型参数由平台控制。
- 成功只提取 `choices[0].message.content`，不展示原始 JSON。
