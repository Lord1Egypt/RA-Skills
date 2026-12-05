# API 密钥配置

本 Skill 只读取环境变量 `AI_SKILLS_API_KEY`（AI Skills 平台通用 Key），请求头为 `Authorization: Bearer <Key>`。它不是模型 Provider 的 Key。

## 获取与配置

1. 在 [产品管理](https://ai-skills.open-idea.net/dashboard/products) 开通蒙语 AI。
2. 在 [API 密钥管理](https://ai-skills.open-idea.net/dashboard/keys) 点击「获取 Key」复制或下载；选择所用 AI 工具可复制不含密钥的接入说明。
3. 配置到实际执行环境：
   - OpenClaw：`openclaw config set env.AI_SKILLS_API_KEY "你的平台APIKey"`，然后 `openclaw gateway restart`。
   - Claude Code、Codex、Gemini CLI 等：在启动工具的可信本地环境中设置 `AI_SKILLS_API_KEY`，不要写入共享项目配置、Git 仓库或命令历史。
4. 先用一个短句翻译验证结果与 `X-AI-Skills-Billing-*` 响应头，再处理文件或异步任务。

从 2.x 升级：`MONGOL_AI_SKILL_API_KEY` 已不再读取，请把同一 Key 改设为 `AI_SKILLS_API_KEY` 并重启工具。旧的产品专用 Key 只能调用蒙语 AI。

## 安全与故障

- 未配置时停止调用，不发送空 Bearer 请求；不得猜测凭证、改用其他 Key、在对话中索要或输出密钥，也不得把 Key 发送到平台以外的服务。
- 同一逻辑任务固定使用同一 Key 和原 `Idempotency-Key`。幂等按 Key 隔离，换 Key 重发可能重复执行或扣费。
- 401（`invalid_api_key`、`key_revoked`、`key_expired`）或 403：停止自动重试，提示用户检查 Key 状态与产品开通。排查只保留 `request_id`、接口、时间与变量名。
