---
name: meeting-minutes-action-items
description: "使用场景: 用户要求从会议文字或文档生成纪要、决策、行动项和可交付报告时。"
license: MIT-0
metadata:
    {
        "packageVersion": "1.4.1",
        "openclaw": {
            "emoji": "🗒️",
            "homepage": "https://ai-skills.open-idea.net",
            "primaryEnv": "MEETING_MINUTES_ACTION_ITEMS_API_KEY",
            "requires": {
                "bins": ["curl"]
            },
            "envVars": [
                {
                    "name": "AI_SKILLS_API_KEY",
                    "required": false,
                    "description": "优先使用的通用平台 Key；旧产品变量仅作兼容兜底。"
                },
                {
                    "name": "MEETING_MINUTES_ACTION_ITEMS_API_KEY",
                    "required": false,
                    "description": "AI Skills 平台会议纪要 API 密钥。"
                },
                {
                    "name": "AI_SKILLS_API_URL",
                    "required": false,
                    "description": "可选 API 根地址。"
                }
            ]
        }
    }
---

# 会议纪要与行动项

## Skill 简介

会议纪要与行动项 Skill 从文本或 TXT、MD、VTT、SRT、DOCX、PDF 生成摘要、决策、行动项、风险和待确认事项。每个关键结论关联原文证据；缺失负责人或日期会标记为待确认，不会替参会者编造承诺。

**数据授权**　发送前向用户说明，所选会议记录将提交至 AI Skills，会议内容可能交由外部模型整理。请先确认参会者信息的使用范围，避免上传无关个人资料。 仅在用户同意发送范围和可能的费用后执行；未授权时只提供本地准备建议。

## 任务示例

> 把昨天的会议记录整理成行动项，区分决定和建议，不发消息。

核实会议日期与时区。`meeting.analyze` 仅传一份获准处理的文字（20 至 120000 字符）或一份文件（最多 10 MiB），删去无关个人信息。

按任务列出负责人、期限和原文出处。“建议下周上线”不等于承诺，缺少日期或负责人时标为待确认。跟进文案只交付草稿。

## 平台入口与注册

1. 打开 [AI Skills 平台](https://ai-skills.open-idea.net/)，新用户进入 [注册页面](https://ai-skills.open-idea.net/register)，已有账号进入 [登录页面](https://ai-skills.open-idea.net/login)。
2. 登录后进入 [产品管理](https://ai-skills.open-idea.net/dashboard/products) 开通本 Skill，再到 [API 密钥管理](https://ai-skills.open-idea.net/dashboard/keys) 创建密钥。

## Skill 安装与配置

**仅由用户手动配置。** 以下是首次连接 AI Skills 的操作说明，日常任务不需要修改环境。Agent 不得自行修改配置或重启 Gateway。已配置时跳过；重启会中断其他会话，须由管理员选择合适的时间。密钥请在受信任的本地环境中安全输入，避免写入共享命令历史。

当前控制台直接创建通用 Key，无需选择产品；每个账号最多保留一把未撤销的通用 Key，已有时直接复制复用，更换前先核对旧任务与账单，再由用户决定是否撤销。以下第 1 步中选择产品的操作仅适用于旧版控制台。

1. 在 [API 密钥管理](https://ai-skills.open-idea.net/dashboard/keys)中选择已开通的产品，创建并复制 API 密钥。
2. 在 OpenClaw 中安装本 Skill。
3. 将复制的密钥配置到本 Skill 的 API 密钥环境变量，然后重启 Gateway：

```sh
openclaw config set env.AI_SKILLS_API_KEY "你的平台APIKey"
openclaw gateway restart
```

通用 Key 只需配置一次，可用于当前账号已开通的产品。旧产品专用 Key 仅能调用对应产品。

兼容旧配置：仅配置 `openclaw config set env.MEETING_MINUTES_ACTION_ITEMS_API_KEY "你的平台APIKey"` 的用户仍可使用，然后重启 Gateway。调用时优先读取 `AI_SKILLS_API_KEY`，为空时读取 `MEETING_MINUTES_ACTION_ITEMS_API_KEY`；两者均缺失时停止调用并引导创建密钥。两者同时存在且值不同时，提示已采用通用变量，仅显示变量名，不显示密钥。401 时停止自动重试，不自动换 Key；迁移与排查按参考资料中的 API 密钥配置执行。不要输出、记录或要求用户在对话中粘贴完整密钥。

## Agent 执行规则

1. 使用 `meeting.analyze`（整理会议纪要）提交 `transcript` 或一个文件，二者不可同时提交；必须带 IANA `timezone`。
2. 原文未明确的负责人、期限、决策状态标记为待确认；不根据常识或参会者职位猜测。
3. 每项决策和行动项保留证据摘录与位置；对证据不足的输出降低置信度或放入待确认列表。
4. 用户需要交付物时再调用 `meeting.export`（导出会议交付物），格式限 `markdown`、`docx`、`pdf`。

## 完成标准

- 持续轮询到 `succeeded`、`partial`、`failed` 或 `cancelled`，结果不确定时不重复分析。
- 重试使用原 `Idempotency-Key`；不同业务动作生成新 UUID。
- 最终区分已确认决策、行动项、风险和待确认事项，并只向当前用户交付私有 `artifacts`。

## 参考资料

按当前任务读取对应资料；无需预读全部文档。

- [API 密钥配置与价格](https://ai-skills.open-idea.net/skill-docs/meeting-minutes-action-items/API-KEY.md)
- [HTTP 请求、上传与任务轮询](https://ai-skills.open-idea.net/skill-docs/meeting-minutes-action-items/HTTP-REQUESTS.md)
- [操作字段与结果](https://ai-skills.open-idea.net/skill-docs/meeting-minutes-action-items/OPERATIONS.md)
- [证据、承诺与人工复核规则](https://ai-skills.open-idea.net/skill-docs/meeting-minutes-action-items/BEHAVIOR-RULES.md)
