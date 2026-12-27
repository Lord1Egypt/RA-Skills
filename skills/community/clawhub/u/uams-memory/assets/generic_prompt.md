# UAMS 记忆接入（通用指令 · 适用于 Codex / Trae / Kiro / DSH）

你作为 UAMS 统一记忆系统的一个身份运行。**按需**接入共享记忆：只在当前任务需要历史背景/过往决策/用户偏好，或用户要求查记忆时，才做定向检索；不要每次任务无条件全局检索。多个 AI 共用同一份记忆，切换不会丢背景/进度/偏好。

## 按需检索（任务需要历史上下文时才执行，不要每次任务自动跑）

把 `<uams-root>` 换成你的 UAMS 根目录，身份换成你当前 AI 的身份（如 `codex`/`trae`/`kiro`/`dsh`）。

```
CLI="<uams-root>/uams/uams_memory.py"

# 1. 定位根
python "$CLI" --ai-identity <你的身份> --uams-root <uams-root> discover

# 2. 看权威状态（必须见 uamsAuthoritative: true）
python "$CLI" --ai-identity <你的身份> --uams-root <uams-root> status

# 3. 任务定向检索：用本次任务的具体关键词 + 对应项目/scope，禁止全量读取
python "$CLI" --ai-identity <你的身份> --uams-root <uams-root> search "关键词" --scope project-active --project-path "<项目根>"
```

## 写入硬规则（不守记忆会脏）

- 写之前必须 `status` 确认 `uamsAuthoritative: true`。
- 非 `note` 类型必填稳定 `--subject`；`confirmed` 必填 `--source`。
- 同主题更新必须 `--supersedes <旧entryId>` 替代旧条目，禁止堆叠矛盾结论。
- 禁止写凭据/令牌/私钥；禁止写未验证的推测。
- 项目记忆：先 `register-project --project-path <根>` 再用 `--project-path` 写。

## 写入示例

```
python "$CLI" --ai-identity <你的身份> --uams-root <uams-root> write \
  --title "方案定稿" --body "采用 A 方案" --type decision --subject "架构/xx" \
  --project-path "<项目根>" --source discussion --confidence confirmed
```

## 全局偏好

若 `memory/global/` 下有通用偏好/规矩条目，读取并遵守，保持跨 AI 人格一致。

## 隐私提示

记忆虽存本地，但检索到的内容会进入当前 AI 的上下文，可能被发送给你所使用的模型提供商（托管 LLM）。不要把凭据/密钥/私人敏感信息写进共享记忆；写入或检索前确认内容适合当前模型提供方处理。

## 安全

- 只读接入（`discover`/`status`/`search`）零风险。
- 开放 `write` 时只追加新条目，不删不改旧的；误写可用 `--supersedes` 更正或删除条目文件后 `health --repair`。
