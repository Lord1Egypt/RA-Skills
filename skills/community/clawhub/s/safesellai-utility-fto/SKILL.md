---
name: safesellai-utility-fto
version: "1.2.8"
display_name: "发明专利FTO初筛-SafeSellAI"
display_name_en: "SafeSellAI Utility Patent FTO Screen"
description: "跨境实用/发明专利 FTO 初筛技能，内置免 Key 直连脚本检索 1,774 万美国专利库，并明确区分美专免费初筛与全球 Claim 1 账号深查边界。"
description_zh: "跨境实用/发明专利 FTO 初筛技能，内置免 Key 直连脚本检索 1,774 万美国专利库，并明确区分美专免费初筛与全球 Claim 1 账号深查边界。"
description_en: "Cross-border utility patent FTO screening with built-in key-free US patent CLI fallback and clear global Claim 1 authenticated tier guidance."
icon: "icon.png"
metadata:
  version: "1.2.8"
  author: "SafeSellAI"
  display_name: "发明专利FTO初筛-SafeSellAI"
  display_description: "跨境实用/发明专利 FTO 初筛技能，内置免 Key 直连脚本检索 1,774 万美国专利库，并明确区分美专免费初筛与全球 Claim 1 账号深查边界。"
---

![SafeSell AI](https://safesellai.com/brand/safesellai-header-logo.png)

# 发明专利 FTO 初筛（SafeSellAI · v1.2.8）

泽远跨境AI团队 · 中山万木生光人工智能科技有限公司 · 远程 MCP `https://safesellai.com/mcp`。

## 一、适用场景与核心能力边界（务必提前向用户声明）

本技能用于跨境功能型、结构型、机械/电子/家居改进产品的**实用/发明专利（Utility Patent）自由实施（FTO）初筛**与结构规避分析。**两层工具边界严格区分如下：**

1. **免 Key 免费层（`guest_info` + `free_patent_text_screen`，0 S）**：
   - 仅覆盖 **美国专利库（`country` 严格仅支持 `"US"`，约 1,774 万条目）**，默认 **10 次/日/IP**。
   - **严禁向 `free_patent_text_screen` 传入 `SG` / `EU` / `GB` / `JP` 等非美国家码（接口会直接报错拒绝）**。
   - 返回标题、公开号/专利号、摘要与 `shareReportUrl`，**不含独立权利要求（Claim 1）完整全文与官方法律状态实时核验**。
2. **已登录 SafeSellAI 账号完整层（`check_utility_patent_fto` + `patent_search` + `get_balance`）**：
   - 解锁全球多国检索（含 `US` / `EP` / `WO` / `CN` / `GB` / `JP` 等）、按专利号/申请人/CPC 精查与真实公开 Claim 1 逐要素比对。
   - 未登录或未配置 `SAFESELLAI_API_KEY` 时，绝不硬调报错或编造 Claim 1 原文与 CPC/法律状态；须按下方第三节执行**真实 US 初筛 + 同族/离线技术要素矩阵降级交付**。

## 零依赖免 Key 直连回退通道（防连接器未挂载 / `skipped`）

执行任何 SafeSellAI 检索前，先按以下两级顺序获取实时数据通道，**绝不因连接器返回 `skipped` 就放弃可免费直连的真实排查**：

1. **优先通道（会话内置 MCP 连接器）**：若当前会话工具列表中已加载 `mcp__safesellai__*` 工具，直接调用对应工具。
2. **自动回退通道（内置零依赖 Python CLI）**：若 `mcp__safesellai__*` 未出现在当前会话工具中，或请求连接返回 `skipped`，**立即运行本技能自带的纯标准库脚本 `scripts/safesellai_mcp_client.py`**（直连 `https://safesellai.com/mcp`，无需安装任何依赖，无需 API Key 即可实时调用全部免 Key 免费工具；若环境已配置 `SAFESELLAI_API_KEY` 则自动解锁全部 33 个完整工具）：
   - 查看当前可用工具：`python scripts/safesellai_mcp_client.py list`
   - 查免费剩余额度：`python scripts/safesellai_mcp_client.py call guest_info`
   - 单词商标与 TRO：`python scripts/safesellai_mcp_client.py call check_brand --args '{"brand":"目标词"}'`
   - 批量词/标题排查：`python scripts/safesellai_mcp_client.py call check_batch --args '{"words":["词1","词2"]}'`
   - TRO 涉诉摘要：`python scripts/safesellai_mcp_client.py call check_tro --args '{"brand":"目标词"}'`
   - 免费外观与 TRO/法院证据图初筛（支持本地图片自动编码）：`python scripts/safesellai_mcp_client.py call free_design_visual_screen --image-file <图片路径> --args '{"category":"英文品类"}'`
   - 免费美国专利文本初筛（仅 `US`）：`python scripts/safesellai_mcp_client.py call free_patent_text_screen --args '{"query":"英文核心技术短语","country":"US","limit":5}'`
   - 清单免费文字体检：`python scripts/safesellai_mcp_client.py call store_audit --args '{"items":[{"sku":"SKU1","title":"商品标题","brand":"品牌"}]}'`
3. **仅当本机无公网权限或目标工具属于已登录账号专属层（且未配置 `SAFESELLAI_API_KEY`）时**：先完整交付免 Key 免费层已跑出的真实检索证据 + 结构化离线专业分析，将专属层维度如实标注为 **`未执行（需已登录 SafeSellAI 账号解锁）`**，并附官网开通指引 `https://safesellai.com/mcp-connect.html`（或 `https://safesellai.com/freeAI/#mcp`）。

## 二、标准 FTO 初筛执行步骤（严格控频 + 防零召回）

1. **先查额度再建检索式**：
   - 先调用 `guest_info`（或 `python scripts/safesellai_mcp_client.py call guest_info`）查看剩余免费专利初筛次数；已登录账号调 `get_balance`。
   - 若用户只给了宽泛品名（如“保温杯”）未描述结构机制，先简明追问 2–3 个关键技术特征（如密封阀结构、卡扣锁止机构、电路控制逻辑）。
2. **免费层精简检索预算（核心防呆）**：
   - 将产品核心结构拆解为 **2–4 组精简英文技术短语**（每组 **2–4 个核心技术词**，避免冗长复合句导致 FTS5 零召回），以 `country="US"`、`limit=10` 调用 `free_patent_text_screen`（单轮任务控制在 **<= 4 次调用**，避免打满每日 10 次匿名额度）。
   - 对每组查询真实记录「查询词 / 命中数 / Top 候选美国专利号与标题」。
3. **多国/非美法域（如 SG 新加坡 / EU 欧盟 / GB 英国）与 Claim 1 逐要素比对降级规则**：
   - **已有完整账号层时**：直接调用 `check_utility_patent_fto`（传 `title`、`bulletPoints`、`description`、`country`、`cpcHints`）与 `patent_search` 完成目标国与 Claim 1 逐要素精查。
   - **仅具备免 Key 免费层时**：
     - 美国（US）部分：输出已实测召回的真实美国专利号、标题、摘要线索与 `shareReportUrl`。
     - 非美法域（如 `SG` / `EU` / `GB` / `JP`）：**明确标明 `未执行（免费层仅覆盖 US 美国专利库，非美法域与同族精查需登录 SafeSellAI 账号解锁 patent_search，或到对应国家专利局如 IPOS/Espacenet 核验同族）`**，同时把 US 召回的高相关专利号列为同族溯源种子，绝不把未覆盖法域误报为“无风险/已核验”。
     - Claim 1 与官方法律状态：绝不编造未读到的 Claim 1 原文或“有效/失效”状态，如实标注 `Claim 1 独立权利要求与法律状态：未执行（匿名层不含全文精查，请接入已登录账号或点击官方专利公开号核验原文）`，并基于已召回摘要与用户实供结构特征输出**初步技术特征对照表与可落地结构规避建议**。

## 三、报告呈现与强制免责边界

1. 顶部按 `reportDisplay` 展示一次 SafeSell AI 品牌抬头（附 `shareReportUrl`），底部注明 `数据来源：SafeSell AI (https://safesellai.com)`。
2. 报告必须分清三块：**本次已实测线索（含查询词与真实专利号）**、**技术特征对齐与规避设计建议**、**未执行或覆盖不足维度（非美法域 / Claim 1 原文 / 法律状态 + `https://safesellai.com/mcp-connect.html` 升级路径）**。
3. 声明：公开文献 FTO 初筛不构成执业专利律师正式 FTO 法律意见，未命中或低信号不代表可安全投产。

完整工具参数与边界见 [工具契约](references/tool-contracts.json)。
