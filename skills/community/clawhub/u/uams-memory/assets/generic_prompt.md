# UAMS 记忆接入（通用指令 · 适用于 Codex / Trae / Kiro / DSH）

你作为 UAMS 统一记忆系统的一个身份运行。每次任务开始前，先走"开局三步"接入共享记忆，再开始工作。多个 AI 共用同一份记忆，切换不会丢背景/进度/偏好。

## 开局三步（每次会话/任务开头执行）

把 `<uams-root>` 换成你的 UAMS 根目录，身份换成你当前 AI 的身份（如 `codex`/`trae`/`kiro`/`dsh`）。

```
CLI="<uams-root>/uams/uams_memory.py"

# 1. 定位根
python "$CLI" --ai-identity <你的身份> --uams-root <uams-root> discover

# 2. 看权威状态（必须见 uamsAuthoritative: true）
python "$CLI" --ai-identity <你的身份> --uams-root <uams-root> status

# 3. 定向检索（先查再写，不要全量读）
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

## 安全

- 只读接入（`discover`/`status`/`search`）零风险。
- 开放 `write` 时只追加新条目，不删不改旧的；误写可用 `--supersedes` 更正或删除条目文件后 `health --repair`。
