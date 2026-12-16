---
name: expense-compliance
description: "使用场景: 仅在产品当前开放且账号已开通时，用户要求按其报销制度审核票据、检查重复并导出带证据的合规建议时。"
license: MIT-0
metadata:
    {
        "packageVersion": "1.4.1",
        "openclaw": {
            "emoji": "🧾",
            "homepage": "https://ai-skills.open-idea.net",
            "primaryEnv": "EXPENSE_COMPLIANCE_API_KEY",
            "envVars": [
                {
                    "name": "AI_SKILLS_API_KEY",
                    "required": false,
                    "description": "优先使用的通用平台 Key；旧产品变量仅作兼容兜底。"
                },
                {
                    "name": "EXPENSE_COMPLIANCE_API_KEY",
                    "required": false,
                    "description": "兼容旧产品 Key；仅通用变量为空时使用。"
                }
            ],
            "requires": {
                "bins": ["curl"]
            }
        }
    }
---

# 报销合规审核

## Skill 简介

**使用条件**　请先在[产品管理](https://ai-skills.open-idea.net/dashboard/products)确认产品当前开放且账号已开通。此前停用期间失效的授权与密钥不会自动恢复。未开放或无法确认时，说明暂不可用，停止上传和调用，不用真实资料或付费请求试探。

报销合规审核 Skill 先识别发票、收据、行程单或客票，再依据用户创建的版本化制度执行金额、附件、币种、票据日期、禁用商户和历史重复检查。结果保留制度版本、票据来源任务、规则 ID 与证据，只提供审核建议，不代表付款批准、官方发票验真或舞弊认定。

**数据授权**　发送前向用户说明，所选票据和报销资料将提交至 AI Skills，票据识别可能使用外部 OCR 服务。 仅在用户同意发送范围和可能的费用后执行；未授权时只提供本地准备建议。

## 任务示例

> 按现行差旅制度核对这三张住宿票据，列出超标项。

先核对制度 ID 和版本。仅上传经授权的票据图片，每张解码后最多 5 MB。`receipt.extract` 逐张识别，保留成功任务 ID，低置信度字段需用户对照原图核实。

每次审核引用 1 至 10 个票据任务。逐项说明适用规则、证据与待复核原因，隐藏完整税号，不能把审核结果当付款指令。

## 平台入口与注册

1. 打开 [AI Skills 平台](https://ai-skills.open-idea.net/)，新用户可进入 [注册页面](https://ai-skills.open-idea.net/register)，已有账号进入 [登录页面](https://ai-skills.open-idea.net/login)。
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

兼容旧配置：仅配置 `openclaw config set env.EXPENSE_COMPLIANCE_API_KEY "你的平台APIKey"` 的用户仍可使用，然后重启 Gateway。调用时优先读取 `AI_SKILLS_API_KEY`，为空时读取 `EXPENSE_COMPLIANCE_API_KEY`；两者均缺失时停止调用并引导创建密钥。两者同时存在且值不同时，提示已采用通用变量，仅显示变量名，不显示密钥。401 时停止自动重试，不自动换 Key；迁移与排查按参考资料中的 API 密钥配置执行。不要输出、记录或要求用户在对话中粘贴完整密钥。

## Agent 执行规则

1. 仅在用户明确要求新建制度时用 `policy.create` 创建，已有制度先用 `policy.read` 核对版本；制度更新必须提供当前 `expected_version`（预期版本），历史审核继续保留原规则快照。
2. 每张票据先调用 `receipt.extract`（识别票据），持续轮询到成功终态；向用户展示低置信度字段并要求核对，不得自行补造票号、日期、销售方或金额。只有用户明确表示已对照原图核验后，才能把对应任务 ID 放入 `confirmed_receipt_task_ids`（已人工核对确认的票据任务 ID）。
3. 收集成功 OCR（文字识别）任务 ID 后调用 `claim.audit`（审核报销申请）。`confirmed_receipt_task_ids`（已人工核对确认的票据任务 ID）必须是本次 `receipt_task_ids`（本次审核引用的票据任务 ID 列表）的子集；金额、规则命中与重复检测结果以平台返回为准，不得使用模型重新计算、覆盖置信度或冒充用户确认。
4. `non_compliant`（不合规）表示命中拒绝级规则，`manual_review`（需人工复核）表示仍需人工核对，`compliant`（符合已配置规则）仅表示未命中已配置规则；三者都不是付款批准。
5. 不宣称完成税务机关验真，不把“疑似重复”表述为舞弊，不执行付款、退款、报销审批或财务系统写入。

## 完成标准

- 在用户已授权范围内完成请求；收到异步任务时持续轮询任务状态，按 HTTP-REQUESTS.md 的终态与等待上限停止。未规定上限时，开始轮询前设定有限等待预算；超时保留任务 ID、最后状态与查询方式，不宣称成功或失败、不重复提交。
- 429/503 等可恢复错误按参考规则有限退避；同一逻辑请求复用原 `Idempotency-Key` 和相同输入。结果不确定或规则要求人工核对时停止自动重试；已授权范围内的安全续查无需重复确认。
- 多文件或多步骤任务完成后逐项交付结果；部分失败、仍在处理或等待人工核对的项目分别说明，并给出下一步。
- 多票据审核须先完成全部识别并核对低置信度字段，再提交审核；未完成的识别或人工核对不能被跳过。
- 最终说明制度版本、审核结果、各项发现、证据和限制，不把审核建议描述为已批准付款。

## 参考资料

按当前任务读取对应资料；无需预读全部文档。

- 首次配置或排查鉴权时：[API 密钥配置](https://ai-skills.open-idea.net/skill-docs/expense-compliance/API-KEY.md)
- 调用 API 前，确认请求、响应与重试规则：[HTTP 请求、幂等与轮询](https://ai-skills.open-idea.net/skill-docs/expense-compliance/HTTP-REQUESTS.md)
- 选择当前操作后，查其字段与结果：[操作、规则与结果结构](https://ai-skills.open-idea.net/skill-docs/expense-compliance/OPERATIONS.md)
- 执行前，确认本次授权、安全与结果解释边界：[证据、安全与人工复核规则](https://ai-skills.open-idea.net/skill-docs/expense-compliance/BEHAVIOR-RULES.md)
