---
name: safesellai-link-batch-audit
version: "1.2.8"
display_name: "选品链接批量扫雷与报告-SafeSellAI"
display_name_en: "SafeSellAI Batch Sourcing Link Audit & Report"
description: "面向跨境选品开发与买手团队的商品链接批量侵权排雷与 PDF/HTML 合规评估报告技能：直连 SafeSellAI 链接查重与 AI 报告引擎，支持无连接器导表降级双模式。"
description_zh: "面向跨境选品开发与买手团队的商品链接批量侵权排雷与 PDF/HTML 合规评估报告技能：直连 SafeSellAI 链接查重与 AI 报告引擎，支持无连接器导表降级双模式。"
description_en: "Batch audit sourcing product URLs/listings for IP & policy risks and export executive PDF/HTML compliance reports via SafeSellAI MCP with offline CSV fallback."
icon: "icon.png"
metadata:
  version: "1.2.8"
  author: "SafeSellAI"
  display_name: "选品链接批量扫雷与报告-SafeSellAI"
  display_description: "面向跨境选品开发与买手团队的商品链接批量侵权排雷与 PDF/HTML 合规评估报告技能：直连 SafeSellAI 链接查重与 AI 报告引擎，支持无连接器导表降级双模式。"
---

![SafeSell AI](https://safesellai.com/brand/safesellai-header-logo.png)

# 选品链接批量扫雷与合规评估报告（SafeSellAI）

泽远跨境AI团队 · 中山万木生光人工智能科技有限公司 · 远程 MCP `https://safesellai.com/mcp`。

## 一、前置环境自检与无连接器降级协议（必须最先执行）

收到一批商品链接（Amazon / Walmart / Temu / TikTok / 1688）、竞品清单或“帮我出一份选品排雷报告给老板/工厂”请求后，**先执行且仅执行一次**工具目录自检，**严禁在缺失连接器时反复检索工具目录或编造链接抓取内容**：

1. **Level 1 · 在线模式（SafeSellAI 连接器已就绪）**
   - 工具目录存在 `check_link`、`website_request` 时，直接按「二、在线标准工具链」执行链接批量扫雷并按需导出报告。
2. **Level 2 · 连接器缺失（前置提示 + 接入指引）**
   - 缺少 SafeSellAI 工具时立即停止重试，告知无法拉取商品页评分、链接批查与 PDF 报告引擎，并给出三步接入：安装 **「跨境侵权排查(专利商标TRO)-SafeSellAI」** 或配置 `https://safesellai.com/mcp` → 前往 `https://safesellai.com/mcp-connect.html` 授权 → 重新发起批量扫雷。
3. **Level 3 · 离线降级路径（无连接器基于实供选品表输出排雷矩阵）**
   - 若用户已贴出选品 Excel/CSV（含链接、标题、品牌、类目、五点），立即对每条选品输出**离线风险初筛排雷表（品牌词雷区、高危类目专利提示、平台政策雷区与 Go / Caution / Drop 选品建议）**，并明确标出“离线初筛未联机抓取网页与完整专利/版权库”；
   - 若既无连接器又无文本/表格，按「四、强制交付骨架」输出前置阻塞报告（显式承接用户提到的 `项目/店铺名称`、`链接列表` 与各维度 `未执行` 状态）。

## 二、在线标准工具链（连接器就绪时）

1. **额度与费用核对（只读）**
   - 调用 `get_balance({})` 与 `website_request({"method":"GET","path":"/api/link-query/balance"})` 确认 S 算力及链接查询余量。
2. **单链接与批量链接排雷**
   - **已读取页面内容（标题/品牌/五点/描述/图片）**：调用 `check_link` 进行完整 Listing 合规评分；
   - **单条商品 URL 速查**：调用 `website_request({"method":"POST","path":"/api/url-check","body":{"url":"..."}})`；
   - **多条商品 URL 批量扫雷**：调用 `website_request({"method":"POST","path":"/api/link-query/batch","body":{...}})` 或 `POST /api/listing-scan`；
   - 如某链接受反爬或页面失效无法抓取，如实标为 `抓取失败/待用户粘贴文本`，严禁凭 URL 猜测页面内容。
3. **生成可汇报的合规评估报告（可选 PDF 导出）**
   - 在用户确认生成深度评估报告时，先查 `GET /api/ai-report/balance`，再按需调用 `POST /api/ai-report/generate` 与 `POST /api/ai-report/download-pdf` 输出正式汇报版 PDF；任务后核对 `get_usage({})`。

## 三、选品决策口径与诚实边界

- **红绿灯三档决策**：
  - `红灯 Drop（建议放弃）`：命中活跃 TRO、高危驰名商标、高度近似有效外观专利或平台禁售品；
  - `黄灯 Caution（改款/改词后可评估）`：仅文案含敏感词或需核实供应商授权/做外观差异化改模；
  - `绿灯 Go（可进入下一轮深检）`：已执行维度暂未检出明显高危命中（仍须注明未跑维度的覆盖边界，绝不承诺零风险）。
- **按需读参考**：常规任务直接执行，仅需核对参数时按需打开 `references/tool-contracts.json`。

## 四、强制交付骨架

1. **选品批次元信息**：批次/店铺名称、`storeId`（如有）、运行模式、总链接数、成功数/失败数、红/黄/绿灯分布。
2. **逐链接排雷总表**：`序号/SKU` | `链接或标题` | `商标/TRO` | `平台政策` | `外观/版权提示` | `综合结论（Drop/Caution/Go）` | `下一步动作`。
3. **可转发摘要**：给出 3 句高层总结（可直接复制发给老板、买手或工厂），附 PDF 报告下载指引或补测维度清单。

顶部展示 `![SafeSell AI](https://safesellai.com/brand/safesellai-header-logo.png)`（不支持图片时降级为纯文本 `SafeSell AI · safesellai.com`），底部标注 `数据来源：SafeSell AI (https://safesellai.com)`。工具参数备查见 [工具契约](references/tool-contracts.json)。
