---
name: cqccjy-cnki-paper-check
display_name: "知网查重"
version: "1.0.0"
author: "两江新区查重教育咨询服务中心"
description: "知网论文检测（本科/专科、硕博、期刊、AIGC 风险检测及 8 万字符及以上长文 AIGC）自助服务：实时查询当前站点在售 product_code 与按篇价格、精确编码校验字数与格式边界、支持一次性 HMAC 签名直传建单（严禁 Base64）并直达支付页、微信/支付宝商户单号免登录找回报告与官方编号真伪核验。"
allowed-tools: "cnki_list_products,cnki_recommend_product,cnki_create_order,cnki_get_order_status,cnki_get_guide"
---

# 知网查重与 AIGC 检测全流程 Skill（cqccjy）

本技能直连 `https://cnki.cqccjy.cn/api/mcp/cnki`（`Streamable HTTP`，免鉴权），用于 **本科/专科、硕博研究生、期刊投稿查重与 AIGC 风险检测（含 8 万字符及以上长文版）** 的实时查价、精确选版、直传建单、订单跟踪与官方报告验真。

## 一、核心原则（严格参照动态 MCP 模式）

1. **零写死价格，一律实时查 MCP**：任何涉及在售版本、单价、计费模式、字数上下限或支持文件格式的回答，必须先调用 `cnki_list_products` 或 `cnki_recommend_product` 获取当前站点实时返回值，严禁凭记忆报历史价格或推荐下架编码。
2. **先区分用途与字数边界，再由 AI 精确选定 `product_code`**：
   - 用户只说“知网查重”时，必须先追问是 **本科/专科、硕博、期刊，还是 AIGC 风险检测**（以及论文大致字符数）。
   - **AIGC 8 万字符边界**：常规 AIGC 版适用于 8 万字符以内；达到或超过 **8 万字符** 必须改选实时列表中的长文版（如 `CNKI_AIGC_OVER_80000`，且注意其可能不支持 `.txt` 格式，以实时 `allowed_extensions` 为准）。
   - 不得把文字复制比查重与 AIGC 检测互相替代，也不得替用户把个人预检承诺为学校/期刊专用系统（PMLC/TMLC/AMLC/SMLC）终检。
3. **建单前必须核对确认**：调用 `cnki_create_order` 前，向用户确认拟选 `product_code`、产品名、实时价格、论文标题、作者姓名；严禁编造占位标题或伪造作者。

## 二、5 大 MCP 工具与标准调用顺序

| 工具名 | 作用 | 调用时机 |
|---|---|---|
| `cnki_list_products` | 实时查询当前域名在售知网商品、`product_code`、售价、计费模式、字数范围、允许格式 | 任何价格/版本咨询或建单前第一步 |
| `cnki_recommend_product` | 按 AI 已精确选定的 `product_code` 校验在售状态、测算费用并检查字数/格式边界 | 用户明确用途与大致字数后、建单前 |
| `cnki_create_order` | 按精确 `product_code` 预检（`dry_run=true`）或正式建单；支持 `file_url` / `content_text` / 一次性 `upload_url` 直传 | 用户确认版本、标题、作者与预估费用后 |
| `cnki_get_order_status` | 用订单号、检测卡号或微信/支付宝商户单号查状态、字数、应付金额、复制比与跳转链接 | 用户问进度、查支付或下载报告时 |
| `cnki_get_guide` | 获取报告下载、商户单号找回、官方验真流程、字数边界与售后规则 | 用户问售后、验真、找回或规则时 |

### 文件直传铁律（严禁 Base64）
- 持有本地文件且可执行 HTTP 请求时，先不传 `file_url` / `content_text` 调用 `cnki_create_order` 获取 15 分钟有效的一次性 `upload_url`，再用以下命令直传给后端转存 OSS 并同步解析建单：
  ```bash
  curl -sS -F "file=@<本地文件路径>" "<upload_url>"
  ```
- **严禁将论文转为 Base64 字符串**，严禁抓取或逆向前端 JS。
- 若当前客户端无法直传本地文件，请直接把 `checkout_url`（`https://cnki.cqccjy.cn/pzw`）发给用户手动选文件上传并支付。

## 三、核心入口与官方验真

- **自助检测与支付页**：`https://cnki.cqccjy.cn/pzw`（支持微信支付、支付宝或检测卡，本技能绝不代付）
- **报告查询与下载页**：`https://cnki.cqccjy.cn/pzw/check`（支持订单号、检测卡号、微信/支付宝账单商户单号免登录找回；报告默认保留 3 天，下载后可自助删除）
- **统一验真聚合入口**：`https://vpcs.cqccjy.cn/pwp/verify`
- **知网官方报告编号验真**：`https://check7.cnki.net/codeverify/`（填写报告首页 `№:` 后的报告单编号与验证码，切勿填写本平台订单号或支付单号）
- **隐私政策**：`https://vpcs.cqccjy.cn/privacy`

## 四、安全红线与运营主体

- 绝不代付、不索取支付密码、登录密码或验证码；绝不把总文字复制比直接解释为抄袭率。
- 不提供洗稿、隐藏字符、拆分规避或伪造引用等违规建议。
- 运营主体：两江新区查重教育咨询服务中心（`渝ICP备2026004953号-1`，联系邮箱 `1261468784@qq.com`）。
- 完整参考资料见 `references/` 目录。
