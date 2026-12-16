---
name: mongolian-ai
description: "使用场景: 用户要求处理蒙语翻译、问答写作、OCR、语音或文档翻译时；支持传统蒙古文与西里尔蒙古文，可用于 OpenClaw、Claude Code、Codex 等 AI 工具。"
license: MIT-0
metadata:
    {
        "packageVersion": "3.1.0",
        "openclaw": {
            "emoji": "ᠮ",
            "homepage": "https://ai-skills.open-idea.net",
            "primaryEnv": "AI_SKILLS_API_KEY",
            "envVars": [
                {
                    "name": "AI_SKILLS_API_KEY",
                    "required": true,
                    "description": "AI Skills 平台通用 Key；配置一次即可用于账号已开通的全部产品。"
                }
            ]
        }
    }
---

# 蒙语 AI

## Skill 简介

中文 zh、传统蒙古文 mw、西里尔蒙古文 mn 六方向互译，以及蒙语问答写作、图片 OCR、语音识别、文字转语音和 Word/PDF 翻译。

- **多 AI 工具通用**：OpenClaw、Claude Code、Codex、Gemini CLI 等均可使用，一把通用 Key 全部共用。
- **按量计费**：按实际用量从平台人民币钱包扣费；单个文件最大 5 MB。

蒙语处理必须通过本 Skill 的平台 API 完成，不得使用模型自身语言能力代替。

## 任务示例

> 把这份中文通知译成传统蒙古文，保留日期、校名和段落。

确认目标为传统蒙古文 `mw`，文本翻译传 `from=zh`、`to=mw` 与 `content`。单段最多 4000 字符，长文按段编号、各用独立幂等键，只提交授权正文。

从 `data.tgtText` 逐段核对数字、专名、文字体系与顺序。缺段时标明编号，先查原任务，不能用生成的答案补译。西里尔蒙古文用 `mn`。

## 平台入口与注册

在 [AI Skills 平台](https://ai-skills.open-idea.net/)[注册](https://ai-skills.open-idea.net/register)或[登录](https://ai-skills.open-idea.net/login)，然后在[产品管理](https://ai-skills.open-idea.net/dashboard/products)开通蒙语 AI。

## Skill 安装与配置

当前控制台直接创建通用 Key，无需选择产品；已有 Key 时直接复制。下列产品选择说明适用于旧版控制台。

1. 在 [API 密钥管理](https://ai-skills.open-idea.net/dashboard/keys)中选择已开通的产品，创建并复制 API 密钥。
2. 在 OpenClaw 中安装本 Skill。
3. 将复制的密钥配置到本 Skill 的 API 密钥环境变量，然后重启 Gateway：

```sh
openclaw config set env.AI_SKILLS_API_KEY "你的平台APIKey"
openclaw gateway restart
```

**Claude Code、Codex、Gemini CLI 等其他 AI 工具**：把本 Skill 放入该工具的 Skill 目录，在启动工具的本地环境中设置 `AI_SKILLS_API_KEY`。在 API 密钥管理点击「获取 Key」并选择工具，即可复制对应的接入说明（不含密钥）。不支持 Skill 的工具可按 [OpenAPI](https://ai-skills.open-idea.net/openapi.json) 直接调用。

`AI_SKILLS_API_KEY` 未配置时停止调用并引导用户配置。不要在对话中索要、输出或记录密钥；401 时停止自动重试，不改用其他 Key。

## 完成标准

- 付费请求带唯一 `Idempotency-Key`；429/503 有限退避，重试沿用原键、原 Key 与相同输入。结果不确定或需要人工核对时停止自动重试。
- 异步任务轮询到终态或等待上限；超时保留任务 ID 与最后状态，不宣称成功或失败、不重复提交。
- 多文件任务逐项交付，分别说明失败、处理中或待核对的项目。

## 参考资料

按任务读取，无需预读全部。

- 配置或排查 Key：[API-KEY](https://ai-skills.open-idea.net/skill-docs/mongolian-ai/API-KEY.md)
- 选择接口：[INTERFACE-ROUTING](https://ai-skills.open-idea.net/skill-docs/mongolian-ai/INTERFACE-ROUTING.md)
- 文本翻译：[TRANSLATION](https://ai-skills.open-idea.net/skill-docs/mongolian-ai/TRANSLATION.md)
- 问答写作：[CHAT-COMPLETIONS](https://ai-skills.open-idea.net/skill-docs/mongolian-ai/CHAT-COMPLETIONS.md)
- 图片 OCR：[OCR](https://ai-skills.open-idea.net/skill-docs/mongolian-ai/OCR.md)
- 语音识别：[ASR](https://ai-skills.open-idea.net/skill-docs/mongolian-ai/ASR.md)
- 文字转语音：[TTS](https://ai-skills.open-idea.net/skill-docs/mongolian-ai/TTS.md)
- Word/PDF 翻译：[DOCUMENT-TRANSLATION](https://ai-skills.open-idea.net/skill-docs/mongolian-ai/DOCUMENT-TRANSLATION.md)
- 请求示例、异步任务：[HTTP-REQUESTS](https://ai-skills.open-idea.net/skill-docs/mongolian-ai/HTTP-REQUESTS.md)
- 授权、计费与错误处理：[BEHAVIOR-RULES](https://ai-skills.open-idea.net/skill-docs/mongolian-ai/BEHAVIOR-RULES.md)
