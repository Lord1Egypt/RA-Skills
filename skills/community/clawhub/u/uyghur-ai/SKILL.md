---
name: uyghur-ai
description: "使用场景: 用户要求处理维吾尔语翻译、问答写作、文档翻译或图片 OCR 时。"
license: MIT-0
metadata:
    {
        "packageVersion": "1.11.0",
        "openclaw": {
            "emoji": "🌙",
            "homepage": "https://ai-skills.open-idea.net",
            "primaryEnv": "UYGHUR_AI_SKILL_API_KEY",
            "envVars": [
                {
                    "name": "AI_SKILLS_API_KEY",
                    "required": false,
                    "description": "优先使用的通用平台 Key；旧产品变量仅作兼容兜底。"
                },
                {
                    "name": "UYGHUR_AI_SKILL_API_KEY",
                    "required": false,
                    "description": "兼容旧产品 Key；仅通用变量为空时使用。"
                }
            ]
        }
    }
---

# 维吾尔语 AI

## Skill 简介

维吾尔语 AI Skill 由阿里云百炼 Qwen3.8-Max 提供模型能力，用于中文与维吾尔语双向翻译、维吾尔语问答和内容创作、Word/PDF 翻译，以及图片 OCR 原文识别与翻译。PDF 支持文字版、扫描件和混合型文档。

## 任务示例

> 识别这张维吾尔文公告，并附上中文译文。

仅上传用户授权的一张 JPEG、PNG 或 WebP（最多 10 MB、16000000 像素）。`image/translation` 用 `file`、`from=ug`、`to=zh`，不接受远程链接。

首次收到结果就安全保存。分开展示 `data.srcText` 和 `data.tgtText`，核对从右至左的原文、日期、数字与专名。识别为空时请求清晰图片，不猜写原文。

## 平台入口与注册

1. 打开 [AI Skills 平台](https://ai-skills.open-idea.net/)，新用户可直接进入 [注册页面](https://ai-skills.open-idea.net/register)，已有账号进入 [登录页面](https://ai-skills.open-idea.net/login)。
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

兼容旧配置：仅配置 `openclaw config set env.UYGHUR_AI_SKILL_API_KEY "你的平台APIKey"` 的用户仍可使用，然后重启 Gateway。调用时优先读取 `AI_SKILLS_API_KEY`，为空时读取 `UYGHUR_AI_SKILL_API_KEY`；两者均缺失时停止调用并引导创建密钥。两者同时存在且值不同时，提示已采用通用变量，仅显示变量名，不显示密钥。401 时停止自动重试，不自动换 Key；迁移与排查按参考资料中的 API 密钥配置执行。不要输出、记录或要求用户在对话中粘贴完整密钥。

## 完成标准

- 每个输入使用独立 `Idempotency-Key`，重试保持原凭证、原键与原输入。长任务先查原 ID；结果不确定时停止自动提交，不切换同步或异步接口重做。
- 在用户已授权范围内完成请求并检查实际响应；多文件任务逐项说明完成、失败和未处理部分，不把缺失或无法解析的结果视为成功。
- 错误按 HTTP-REQUESTS.md 与 BEHAVIOR-RULES.md 处理；超出重试预算或需要用户补充材料时，说明阻塞原因与下一步。

## 参考资料

按当前任务读取对应资料；无需预读全部文档。

- 首次配置或排查鉴权时：[API 密钥配置](https://ai-skills.open-idea.net/skill-docs/uyghur-ai/API-KEY.md)
- 选择语言处理接口时：[接口路由](https://ai-skills.open-idea.net/skill-docs/uyghur-ai/INTERFACE-ROUTING.md)
- 文本翻译时：[文本翻译](https://ai-skills.open-idea.net/skill-docs/uyghur-ai/TRANSLATION.md)
- 问答或写作时：[对话补全](https://ai-skills.open-idea.net/skill-docs/uyghur-ai/CHAT-COMPLETIONS.md)
- 翻译 Word/PDF 时：[文档翻译](https://ai-skills.open-idea.net/skill-docs/uyghur-ai/DOCUMENT-TRANSLATION.md)
- 识别或翻译图片时：[图片 OCR 翻译](https://ai-skills.open-idea.net/skill-docs/uyghur-ai/IMAGE-OCR.md)
- 调用 API 前，确认请求、响应与重试规则：[HTTP 请求示例](https://ai-skills.open-idea.net/skill-docs/uyghur-ai/HTTP-REQUESTS.md)
- 执行前，确认本次授权、安全与结果解释边界：[行为、错误与重试规则](https://ai-skills.open-idea.net/skill-docs/uyghur-ai/BEHAVIOR-RULES.md)
