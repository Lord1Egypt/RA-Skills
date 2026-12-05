---
name: safesellai-copyright-check
version: "1.2.8"
display_name: "跨境图片版权查询-SafeSellAI"
display_name_en: "SafeSellAI E-Commerce Image Copyright Check"
description: "面向跨境选品主图与 POD 图案的一站式图片版权查询技能：支持 SafeSellAI 连接器直连与无连接器自检降级双模式，覆盖单图/批量检测、全网溯源、USCO 联查与 jobId 恢复。"
description_zh: "面向跨境选品主图与 POD 图案的一站式图片版权查询技能：支持 SafeSellAI 连接器直连与无连接器自检降级双模式，覆盖单图/批量检测、全网溯源、USCO 联查与 jobId 恢复。"
description_en: "E-commerce product image & POD copyright screening via SafeSellAI MCP with connector auto-check, fallback guidance, batch scans, reverse sourcing, USCO lookup, and jobId resume."
icon: "icon.png"
metadata:
  version: "1.2.8"
  author: "SafeSellAI"
  display_name: "跨境图片版权查询-SafeSellAI"
  display_description: "面向跨境选品主图与 POD 图案的一站式图片版权查询技能：支持 SafeSellAI 连接器直连与无连接器自检降级双模式，覆盖单图/批量检测、全网溯源、USCO 联查与 jobId 恢复。"
---

![SafeSell AI](https://safesellai.com/brand/safesellai-header-logo.png)

# 跨境图片版权查询（SafeSellAI）

泽远跨境AI团队 · 中山万木生光人工智能科技有限公司 · 远程 MCP `https://safesellai.com/mcp`。

## 一、适用场景、环境自检与无连接器降级协议（必先执行）

适用于跨境电商选品主图、A+ 详情图、POD 印花、贴纸插画、动漫/节日周边在上架前或被投诉后的**一站式图片版权排查、权利人核验与批量防侵权把关**。

开始前**先执行且仅执行一次**工具目录自检，禁止在无连接器环境循环查找工具：
1. **在线实时模式（连接器已挂载）**：工具目录存在 `check_image_copyright_full` / `check_copyright` / `check_copyright_batch` / `copyright_job` / `search_usco_copyright` / `check_image` 时，直接按「二、在线最短工具链」执行。
2. **连接器缺失处理（提前失败提示 + 安装指引）**：若当前环境缺少 SafeSellAI MCP 工具，立刻停止重复检索并给出清晰接入步骤：在客户端连接器市场安装 **「跨境侵权排查(专利商标TRO)-SafeSellAI」** 或配置 Streamable HTTP 端点 `https://safesellai.com/mcp`（前往 `https://safesellai.com/mcp-connect.html` 完成账号授权）。
3. **离线降级替代路径**：当连接器暂不可用时，不伪造查图结果或宣称版权安全；改按以下降级路径交付可执行价值：
   - 若用户提供了图片、作品名、插画师/权利人名称、SKU 清单或原 `jobId`，先完整登记 `SKU/文件名映射`、`待核验字段`、`视觉元素风险初评（角色形象/IP 字体/水印署名/构图独创性提示）` 与 `接入连接器后的精确单条调用指令（含保留原 jobId 恢复指引）`；
   - 明确逐项标明「视觉库检索：未执行（连接器未接入）」「USCO 登记库联查：未执行（连接器未接入）」，绝不给绿灯放行。

## 二、在线最短工具链（连接器就绪时）

1. **单图版权精查与全网溯源**
   - 优先调用 `check_image_copyright_full`：支持公开 `image_url` 或本地图片完整 `image_b64`，自动联动美国 USCO 版权主体库。
   - 当需要排查插画师官网、图库原站、独立站或社交平台原出处时，显式开启 `enable_reverse_source: true`（仅溯源成功时计额外费用）；自有品牌可传入 `seller_brand`。
   - 也可调用 `check_copyright` 执行标准单图异步检测，建议预先生成 UUID 作为 `jobId` 并保存。
2. **多图批量版权检测**
   - 多张 SKU 主图或素材图调用 `check_copyright_batch`，按原文件名、序号与 SKU 建立一一映射，防止批量结果错行。
3. **超时/中断零重复扣费恢复**
   - 若请求超时或会话中断，**严禁重新提交收费检测**；必须持原 `jobId` 调用只读 `copyright_job({"jobId":"<原UUID>","wait":true})` 恢复最终结果。只有返回 `completed` 才交付结论，`running/failed` 不得写作通过。
4. **图片文字/图形标初筛与 USCO 登记联查**
   - 需要同时检查图片内嵌文字、图形商标、Logo 水印与 TRO 线索时，调用 `check_image`。
   - 拿到作品名、插画师/公司名或版权登记号时，调用 `search_usco_copyright({"query":"...","mode":"registration|title|claimant"})` 交叉检索 2,216 万+ 美国版权局公开登记库。
   - 查询当前账号余额与套餐调用 `get_balance`。

## 三、传图铁律、报告结构与合规边界

1. **严禁截断 Base64**：读取本地图片若体积过大，先等比缩放至 512–800px JPEG 后传完整 Base64（`data:image/jpeg;base64,...`）；严禁把本地路径 `C:/...` 或截断字符串传给接口。
2. **标准报告结构（用户指定字段优先）**：顶部先呈现「任务元信息与通道自检」（含 `SKU/文件名`、`jobId`、`连接器状态`、`逐维度执行状态表：图片版权库 / 全网溯源 / 图形标水印 / USCO 登记库`），随后逐张列出原图对应 SKU/文件名、水印/文字/图形标命中、版权参考图、权利方、USCO 登记号及关联案件；通道未接入时输出离线视觉风险初核与连接器补齐指令。
3. **严谨边界**：未收录参考图的私有作品不参加视觉检索，未命中仅说明本次已覆盖库内未检出，不等于绝对版权安全或授权证明；合法改图或去水印不能替代版权授权，不构成执业律师法律意见。顶部按 `reportDisplay` 展示 SafeSell AI 品牌抬头（无图环境降级纯文本），底部标注 `数据来源：SafeSell AI (https://safesellai.com)`。正文已包含完整执行规则，日常无需预先读取本地参考文件；仅需查底层参数 Schema 时按需查阅 [工具契约](references/tool-contracts.json)（不可读时直接按正文执行）。
