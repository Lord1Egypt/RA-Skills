---
name: product-catalog
description: "使用场景: 仅在产品当前开放且账号已开通时，用户需要维护SKU产品库、显式绑定图片、确认中英文内容并生成和更新可核对PDF目录时。"
license: MIT-0
metadata:
    {
        "packageVersion": "1.3.1",
        "openclaw": {
            "emoji": "📊",
            "homepage": "https://ai-skills.open-idea.net",
            "primaryEnv": "PRODUCT_CATALOG_API_KEY",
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
                    "name": "PRODUCT_CATALOG_API_KEY",
                    "required": false,
                    "description": "AI Skills 平台产品目录 API 密钥。"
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

# 多语言产品目录

## Skill 简介

**使用条件**　请先在[产品管理](https://ai-skills.open-idea.net/dashboard/products)确认产品当前开放且账号已开通。此前停用期间失效的授权与密钥不会自动恢复。未开放或无法确认时，说明暂不可用，停止上传和调用，不用真实资料或付费请求试探。

维护长期私有产品库，按 SKU 明确绑定素材，人工确认译文及价格后冻结目录；用两套固定模板生成 PDF、逐页预览和可追溯清单。生成项目保留30天，库中在用素材保留至用户删除。验收须覆盖真实模型、私有 S3 和部署环境。

**数据授权**　发送前向用户说明，所选商品表、图片和价格将提交至 AI Skills，生成候选译文时会使用外部翻译服务。 仅在用户同意发送范围和可能的费用后执行；未授权时只提供本地准备建议。

## 任务示例

> 用已确认的英文品名做一份配件目录，保留 SKU 001，先不展示价格。

核对产品库版本和素材使用权。`catalog.inspect` 保留文本 SKU，逐项绑定真实 `asset_id`，设置 `show_prices=false`。每库最多 200 个 SKU。

人工核对英文和图片对应关系后再冻结。逐页对照 PDF、预览与清单，检查前导零、规格、缺图及意外价格。仅生成目录，不对外发布。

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

兼容旧配置：仅配置 `openclaw config set env.PRODUCT_CATALOG_API_KEY "你的平台APIKey"` 的用户仍可使用，然后重启 Gateway。调用时优先读取 `AI_SKILLS_API_KEY`，为空时读取 `PRODUCT_CATALOG_API_KEY`；两者均缺失时停止调用并引导创建密钥。两者同时存在且值不同时，提示已采用通用变量，仅显示变量名，不显示密钥。401 时停止自动重试，不自动换 Key；迁移与排查按参考资料中的 API 密钥配置执行。不要输出、记录或要求用户在对话中粘贴完整密钥。

## OpenClaw 使用流程

用户直接提供产品表、产品图片和目标语言，不要求先下载网页模板。Agent 在具备相应文件读取能力时整理产品编号、名称、规格、价格及图片对应关系；无法读取时使用已支持的表格上传接口或询问用户，不能捏造内容。缺少币种、计价单位、图片对应或译文确认时先补齐。

原表按图片文件名引用时，先上传每张图并记录“原文件名—asset_id”，按明确对应关系写入产品；不把网页模板导入路由当成 OpenClaw API。API 的表格映射使用素材 ID，而不是自动按图片顺序配图。

开始时读 OPERATIONS 与 HTTP-REQUESTS，费用读 API-KEY，确认与质量边界读 BEHAVIOR-RULES。Agent 负责整理和提出建议，用户负责逐产品核对图文、价格及译文；不能自行勾选批准。

## Agent 执行规则

1. `catalog.inspect` 检查并保存库修订；图片先上传，逐 SKU 显式选择 asset_id，不按文件顺序或模型猜测绑图。
2. `catalog.translate` 可选，调用平台模型后只得到待确认候选；禁止使用宿主模型伪装平台翻译结果。也可提交用户自备译文。
3. 用户核对名称、规格、价格、币种、单位、译文和主图后，执行 `catalog.review` 冻结单语言目录，再执行 `catalog.generate`。源文变化使旧译文待复核；未经确认不得生成。
4. 改价、换图或改规格先保存新库版本，再确认、生成；`catalog.compare` 仅比较同库同语言的确认目录；`catalog.export` 免费导出成功目录的源数据和交付包。
5. 任何质量不通过、SKU缺失、字体或图片加载失败都不能描述为完整交付。不得擅自删产品、截断描述、改事实、无限缩字或替用户确认。

## 完成标准

每次保存、翻译、冻结、生成或导出分别使用独立 `Idempotency-Key`。超时先按原 `task_id` 续查，重放保持原凭证、原键和原输入。版本冲突时重读产品库，展示差异后重新确认。只交付已验证的目录版本、产物清单和本人登录后的任务页。

## 参考资料

按任务读取，无需预读全部资料。

- [API密钥与计费](https://ai-skills.open-idea.net/skill-docs/product-catalog/API-KEY.md)
- [HTTP请求、上传与轮询](https://ai-skills.open-idea.net/skill-docs/product-catalog/HTTP-REQUESTS.md)
- [操作参数与产品样例](https://ai-skills.open-idea.net/skill-docs/product-catalog/OPERATIONS.md)
- [授权、私有存储与质量边界](https://ai-skills.open-idea.net/skill-docs/product-catalog/BEHAVIOR-RULES.md)
