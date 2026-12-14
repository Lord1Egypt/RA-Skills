---
name: data-cleaning
description: "使用场景: 用户要求检查并按明确规则清洗 CSV/XLSX，先预览变更再确认执行时。"
license: MIT-0
metadata:
    {
        "packageVersion": "1.4.0",
        "openclaw": {
            "emoji": "🧹",
            "homepage": "https://ai-skills.open-idea.net",
            "primaryEnv": "DATA_CLEANING_API_KEY",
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
                    "name": "DATA_CLEANING_API_KEY",
                    "required": false,
                    "description": "AI Skills 平台数据清洗 API 密钥。"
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

# 数据清洗

## Skill 简介

数据清洗 Skill 对 CSV/XLSX 做无损结构检查，保留原始行号、字面值、空白行与公式状态；清洗规则先生成逐项样本和影响数量，只有用户确认冻结预览后才执行并交付私有文件。同一快照与规则可复现，不让模型暗中改数。

## 任务示例

> 去掉客户编号两端的空格，保留前导零，先让我看影响范围。

只上传获准处理的 CSV/XLSX（最多 10 MiB）。`clean.inspect` 后确认工作表与编号列，只预览 `trim_text`。发现公式且 `can_clean=false` 时停止，保留原件。

列出受影响行、变更样本和计费单位，不展示真实客户标识。用户确认前停在预览。规则或文件变化需重新预览，不能沿用旧令牌。

## 平台入口与注册

1. 打开 [AI Skills 平台](https://ai-skills.open-idea.net/)，新用户进入 [注册页面](https://ai-skills.open-idea.net/register)，已有账号进入 [登录页面](https://ai-skills.open-idea.net/login)。
2. 登录后进入 [产品管理](https://ai-skills.open-idea.net/dashboard/products) 开通本 Skill，再到 [API 密钥管理](https://ai-skills.open-idea.net/dashboard/keys) 创建密钥。

## Skill 安装与配置

当前控制台直接创建通用 Key，无需选择产品；每个账号最多保留一把未撤销的通用 Key，已有时直接复制复用，更换前先核对旧任务与账单，再由用户决定是否撤销。以下第 1 步中选择产品的操作仅适用于旧版控制台。

1. 在 [API 密钥管理](https://ai-skills.open-idea.net/dashboard/keys)中选择已开通的产品，创建并复制 API 密钥。
2. 在 OpenClaw 中安装本 Skill。
3. 将复制的密钥配置到本 Skill 的 API 密钥环境变量，然后重启 Gateway：

```sh
openclaw config set env.AI_SKILLS_API_KEY "你的平台APIKey"
openclaw gateway restart
```

通用 Key 只需配置一次，可用于当前账号已开通的产品。旧产品专用 Key 仅能调用对应产品。

兼容旧配置：仅配置 `openclaw config set env.DATA_CLEANING_API_KEY "你的平台APIKey"` 的用户仍可使用，然后重启 Gateway。调用时优先读取 `AI_SKILLS_API_KEY`，为空时读取 `DATA_CLEANING_API_KEY`；两者均缺失时停止调用并引导创建密钥。两者同时存在且值不同时，提示已采用通用变量，仅显示变量名，不显示密钥。401 时停止自动重试，不自动换 Key；迁移与排查按参考资料中的 API 密钥配置执行。不要输出、记录或要求用户在对话中粘贴完整密钥。

## Agent 执行规则

1. 只检查数据时停在 `clean.inspect`。需要试算时提交 `clean.preview`，用户确认该预览后才能调用 `clean.execute`。
2. 规则必须结构化且明确；遇到含糊日期、公式或类型转换风险时停止并向用户确认，不自行猜测。
3. 向用户展示预览的规则、影响量和变更样本；仅在用户明确确认后提交平台返回的 `confirmation_token`，不得自行构造或修改令牌。
4. 结果以平台确定性计算为准；不得重新计算后覆盖行数、单元格数、规则摘要或校验和。

## 完成标准

- 异步任务轮询至终态，按来源任务链继续；七日后来源失效时重新检查文件。
- 网络结果不确定时复用相同 `Idempotency-Key`、UUID 和完全相同输入，不创建重复执行。
- 交付 `artifacts`、审计摘要、实际影响量与未处理风险；只向当前用户提供登录后的任务页，不公开确认令牌。

## 参考资料

按当前任务读取对应资料；无需预读全部文档。

- [API 密钥配置与价格](https://ai-skills.open-idea.net/skill-docs/data-cleaning/API-KEY.md)
- [HTTP 请求、上传与任务轮询](https://ai-skills.open-idea.net/skill-docs/data-cleaning/HTTP-REQUESTS.md)
- [操作字段与清洗规则](https://ai-skills.open-idea.net/skill-docs/data-cleaning/OPERATIONS.md)
- [安全、确认与结果解释规则](https://ai-skills.open-idea.net/skill-docs/data-cleaning/BEHAVIOR-RULES.md)
