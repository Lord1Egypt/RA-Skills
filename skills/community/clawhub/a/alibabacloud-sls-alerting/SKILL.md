---
slug: "alibabacloud-sls-alerting"
name: "alibabacloud-sls-alerting"
version: "1.0.0"
displayName: "alibabacloud-sls-ale"
summary: "工作流程缺乏自动化。流程自动化改造，alibabacloud sls alerting场景提升任务处理质量。"
license: "Apache-2.0"
edition: "pro"
description: |-
  Manage Alibaba Cloud SLS alerts and notifications. Use when configuring SLS alert rules, managing notification resources, or investigating alert events. Use when 需要云效工具领域自动化处理、数据分析和流程编排时使用。不适用于无明确需求的模糊场景。
tags:
  - 云效工具
  - automation
tools:
  - read
  - exec
homepage: "https://skillhub.cn/skill/"
suggested_price: "19.9 CNY/per_call"
pricing_tier: "L2-进阶级"
pricing_model: "per_call"
---

# alibabacloud-sls-ale

## 适用场景

Manage Alibaba Cloud SLS alerts and notifications. Use when configuring SLS alert rules, managing notification resources, or investigating alert events. Use when 需要云效工具领域自动化处理、数据分析和流程编排时使用。不适用于无明确需求的模糊场景。

# Alibaba Cloud SLS Alerting

## Prerequisites

Complete these checks before executing commands; explanation-only requests do
not require CLI setup.

### Install Aliyun CLI

Run `aliyun version` to verify version >= `3.3.22`. If missing or outdated, follow
the [CLI installation guide](references/cli-installation-guide.md).

### Update Plugins

Check `aliyun sls version` and the requested command's help. When an update is
needed, update the SLS plugin:

```bash
aliyun plugin update --name sls
```

### Profile selection

Use the CLI's configured profile by default; add `--profile` only when the user
specifies a profile.

## Observability (MUST follow for every aliyun api command)

Before the first cloud call, read this skill's [manifest](references/manifest.json)
and use its top-level non-empty string `version` as `{skill-version}`. Stop and
report an invalid or missing file/version; never guess it.

Generate a fresh random 32-character lowercase hexadecimal `{session-id}` for
this skill in the conversation; reuse it for operations, pagination, and retries.
When switching skills, read the selected skill's manifest and use its own session
ID and version, including when returning to this skill.

Every cloud API command and request-only dry run **MUST** include this flag.
Local `configure`, `plugin`, `version`, and help commands are exempt:

```text
--user-agent "AlibabaCloud-Agent-Skills/alibabacloud-sls-alerting/{session-id} skill-version/{skill-version}"
```

Set `SLS_ALERT_USER_AGENT` to the resolved value and pass it double-quoted.
Do not send literal placeholders, credentials, or personal identifiers.

## Select the operation

Rules define when to raise alerts. Notification resources determine how those
alerts are handled and sent. Event diagnosis explains an alert that occurred.
Read the matching management or diagnosis entry, then follow only the references
needed for the requested operation.

- [Manage alert rules](references/rules/manage-alert-rules.md): find, inspect, create,
  update, disable, enable, delete, or temporarily mute/unmute rules.
- [Manage alert notifications](references/notifications/manage-notifications.md): manage
  notification objects, alert policies, action policies, and content templates.
- [Diagnose alert events](references/diagnosis/diagnose.md): explain trigger
  causes, frequency, and duration, or query alert history.

## Skill usage troubleshooting

For problems running commands or bundled scripts, use
[skill usage troubleshooting](references/troubleshooting.md).
Rule behavior and alert outcomes belong to the functional branches above.

## Shared operation boundaries

- Read before replacement updates and preserve unrelated fields.
- Execute changes covered by the user's request and existing authorization.
- Read back writes and compare intended fields. Configuration success does not
  prove evaluation or delivery success.
- **NEVER** run `aliyun configure get`.
- **NEVER** extract or print AccessKey IDs, AccessKey secrets, or STS tokens
  from configuration files, environment variables, or command output. Never ask
  users to paste credentials. Let the CLI use its configured authentication.

## Reference Documents

These references support all operation branches; consult them when needed.

- [CLI installation guide](references/cli-installation-guide.md): installation,
  authentication modes, and profiles.
- [Region and endpoint configuration](references/regions.md): route rule and
  ResourceRecord operations to the appropriate endpoint.
- [Related APIs](references/related-apis.md): API parameters and responses.
- [RAM policies](references/ram-policies.md): caller permissions and resource scopes.

---

## 输入格式

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| content | string | 是 | alibabacloud-sls-ale处理的内容输入 |
| format | string | 否 | 输入格式, 可选值: json/text/markdown |
| options | object | 否 | 高级配置参数, 如输出风格、批量大小等 |

## 输出格式

```json
{
  "success": true,
  "data": {
    "result": "alibabacloud-sls-ale处理结果",
    "metadata": {
      "skill": "alibabacloud-sls-alerting",
      "version": "1.0.0",
      "pricing_tier": "L2-进阶级"
    }
  },
  "error": null
}
```

## 依赖说明

### 运行环境
- **Agent平台**: 支持SKILL.md的任意AI Agent（Claude Code / Cursor / Codex / Gemini CLI等）
- **操作系统**: Windows / macOS / Linux

### 依赖项
| 依赖项 | 类型 | 是否必需 | 获取方式 |
|:-------|:-----|:---------|:---------|
| LLM API | API | 必需 | 由Agent平台内置LLM提供 |
| 数据源 | 数据 | 必需 | 来自modelscope来源: https://github.com/aliyun/alibabacloud-aiops-skills/tree/master/skills/storage/sls/alibabacloud-sls-alerting |
