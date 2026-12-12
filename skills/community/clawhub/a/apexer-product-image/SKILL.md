---
name: apexer-product-image
description: 用 APEXER（apexerai.com）OpenAPI 为电商商品生成商品图：上传商品图，读取当前开放的创作类型，报价，经用户确认后创建生成任务，查询进度并取回图片。适用于「用 APEXER 给这张商品图出主图、场景图、详情图」「把商品图批量接入 APEXER 生成」。需要用户自己的 APEXER API 密钥（AK/SK），会消耗用户积分；不适用于不出图的文案、策划类需求（改用其他 apexer- 技能）。
license: MIT
---

# APEXER 商品图生成

APEXER（apexerai.com）是面向跨境电商卖家的一站式 AI 商品图与视频工具，主要服务亚马逊、TikTok Shop 等跨境平台的卖家。本技能通过官方 OpenAPI 出图，脚本只用 Python 标准库：`scripts/apexer_openapi.py`。

## 前置条件

- 环境变量 `APEXER_ACCESS_KEY`、`APEXER_SECRET_KEY` 已由用户自己在终端配置。缺少时运行脚本会提示，改用 `apexer-onboarding` 技能引导用户注册和创建密钥。
- **不要让用户把 SK 粘贴到对话里**，也不要打印、保存或回显 SK、签名和完整认证请求头。

## 流程

1. 读取可用类型：`python <skill-root>/scripts/apexer_openapi.py catalog`。只使用目录里 `available=true` 的 `mode`；`outputs` 的 `ref`、`maximum_count`，`settings` 的可选值，`prompt` 是否必填，都以目录为准，不自行猜测。
2. 上传商品图：`python <skill-root>/scripts/apexer_openapi.py upload 商品图.png`，记下返回的 `asset_id`。
3. 报价：`python <skill-root>/scripts/apexer_openapi.py quote --mode <mode> --asset <asset_id> --output <ref>=<数量> --prompt "<制作要求>" --setting <key>=<value>`。
4. **向用户展示报价中的 `reserved_credits`（预留积分）和有效期，得到明确同意后**再执行：`python <skill-root>/scripts/apexer_openapi.py create-job --quote-id <quote_id> --confirm`。一份报价只建一个任务。
5. 等待并取图：`python <skill-root>/scripts/apexer_openapi.py wait <job_id>`，结束后 `results <job_id>` 返回每张图的访问地址（地址有时效，及时下载）。

一步到位：`run 商品图.png --mode <mode> --output <ref>=<数量> --prompt "..."` 只做到报价并给出确认提示；用户同意后，再加 `--confirm` 执行建任务和取图。

## 规则

- 制作要求写清用途、展示重点、画面内容和必须保留的商品细节；规格、材质、配件数量只写用户确认的信息，不让 AI 推测。可先用 `apexer-product-image-prompts` 技能生成制作要求。
- 已提交任务不支持取消。任务失败或超时，只有用户明确要求时才调用接口的重试（会重新预留积分）。
- 创建任务超时或结果不明时，**用原来的 `--idempotency-key` 和 `--quote-id` 重试**（脚本会在 stderr 打印本次的幂等键），不要换键，否则可能重复扣积分。
- 未成功的结果不收费，部分成功只结算成功的结果，以接口返回的 `charged_credits` 为准。
- 交付前提醒用户：上架前核对商品外观、规格、文字是否与实物一致，检查平台图片规则，并确认商标、肖像、字体的使用范围。

## 常见错误

| 返回 | 处理 |
|---|---|
| 401 `OPENAPI_KEY_INVALID` / `OPENAPI_SIGNATURE_INVALID` | 检查密钥是否正确、是否已更换；不要循环重试 |
| 401 `OPENAPI_TIMESTAMP_EXPIRED` | 校准本机时间后重试 |
| 409 `OPENAPI_NONCE_REPLAYED` | 直接重试（脚本每次自动生成新的 nonce） |
| 403 `OPENAPI_SCOPE_DENIED` | 密钥权限不足，请用户在官网核对 |
| 422 `CREATION_REQUEST_INVALID` | 按 catalog 修正 mode、outputs、settings、prompt |
| 409 `CREATION_QUOTE_UNAVAILABLE` | 报价失效，确认原任务未受理后重新报价 |
| 503 | 稍后重试只读请求；写请求保留原幂等键 |

完整说明见 `references/api.md` 和官方文档 https://apexerai.com/help?kind=OPENAPI&source=github-skill 。
