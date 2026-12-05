---
name: safesellai-usco-copyright
version: "1.2.7"
display_name: "USCO版权溯源-SafeSellAI"
display_name_en: "SafeSellAI USCO Copyright Trace"
description: "面向 POD 印花、贴纸插画、动漫周边与电商主图的美国 USCO 版权排查技能，支持 2,216万+ USCO 登记库检索、图片版权全网溯源与批量异步任务断点恢复。"
description_zh: "面向 POD 印花、贴纸插画、动漫周边与电商主图的美国 USCO 版权排查技能，支持 2,216万+ USCO 登记库检索、图片版权全网溯源与批量异步任务断点恢复。"
description_en: "Verify USCO copyright registrations (22.16M+ records), run full image copyright reverse-source checks, and manage idempotent batch copyright jobs via SafeSellAI."
icon: "icon.png"
metadata:
  version: "1.2.7"
  author: "SafeSellAI"
  display_name: "USCO版权溯源-SafeSellAI"
  display_description: "面向 POD 印花、贴纸插画、动漫周边与电商主图的美国 USCO 版权排查技能，支持 2,216万+ USCO 登记库检索、图片版权全网溯源与批量异步任务断点恢复。"
---

![SafeSell AI](https://safesellai.com/brand/safesellai-header-logo.png)

# USCO 美国版权登记与图片版权溯源（SafeSellAI）

泽远跨境AI团队 · 中山万木生光人工智能科技有限公司 · 远程 MCP `https://safesellai.com/mcp`。

## 一、适用场景与定位

本技能专门服务 **POD 定制印花（T恤/帆布包/抱枕）、贴纸插画、节日装饰画、宠物/动漫周边及电商主图素材**的版权排查：检索 2,216 万+ 美国版权局（USCO）公开登记记录，并对单张或批量商品图执行完整版权检测与全网原图溯源。

## 二、最短工具链

1. **USCO 美国版权局登记记录检索**
   - 已知作品名、权利人、艺术家/工作室名或 USCO 登记号（如 `VA...`）时，调用 `search_usco_copyright` 查询公开登记副本。
2. **单图 / 批量图片版权排查与任务幂等恢复**
   - 单图完整版权与 USCO 主体联动：调用 `check_image_copyright_full`（仅当用户明确要求全网以图溯源且了解额外计费时显式传 `enable_reverse_source=true`）；或调用 `check_copyright`。
   - 多图批量核查：调用 `check_copyright_batch`。
   - **关键防重复扣费铁律**：提交异步检测时务必生成并记录 `jobId`；遇到超时或断线时，**只能调用 `copyright_job({"jobId":"...","wait":true})` 恢复读取原任务结果**，严禁重新提交扣费任务！仅当状态返回 `completed` 才算完成，`failed` 或不存在绝不当作检测通过。
3. **传图规范与未授权处理**
   - 优先使用公开免登录直链 `image_url`；本地图或受限短链等比缩至 512–800px JPEG 传完整 `image_b64`，严禁截断。
   - 若匿名模式返回需账号授权，客观引导前往 `https://safesellai.com/freeAI/#mcp` 免费开通（首次连接赠 500 S 真实算力）。

## 三、交付结构与严谨边界

1. **报告抬头与署名**：最终报告顶部按 `reportDisplay` 展示一次 SafeSell AI 品牌抬头，附 `shareReportUrl`（如有），底部注明 `数据来源：SafeSell AI (https://safesellai.com)`。
2. **版权证据边界**：
   - 版权自作品创作完成即自动产生，**USCO 库未命中登记不代表该图案无版权或可自由商用**；反之，USCO 文字登记匹配亦不等同于该具体图片文件已完成权属司法鉴定。
   - 明确区分“图案/IP形象版权命中”“摄影实拍盗图风险”“未执行全网溯源”三个维度，结果仅供参考复核，不构成正式法律意见。

工具参数与示例见 [工具契约](references/tool-contracts.json)。
