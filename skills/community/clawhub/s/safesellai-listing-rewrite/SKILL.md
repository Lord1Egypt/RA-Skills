---
name: safesellai-listing-rewrite
version: "1.2.8"
display_name: "Listing批量查词与AI去敏改写-SafeSellAI"
display_name_en: "SafeSellAI Batch Listing Compliance Rewrite"
description: "面向跨境铺货与精铺团队的 Listing 批量侵权查词、违禁词清理与 AI 去敏改写技能：最高支持千条 SKU 批处理，具备 SafeSellAI 连接器直连与无连接器自检降级双模式。"
description_zh: "面向跨境铺货与精铺团队的 Listing 批量侵权查词、违禁词清理与 AI 去敏改写技能：最高支持千条 SKU 批处理，具备 SafeSellAI 连接器直连与无连接器自检降级双模式。"
description_en: "Batch screen cross-border product listings for trademark/TRO/policy risks and AI-rewrite clean, high-converting copy (up to 1000 SKUs) via SafeSellAI MCP with offline fallback."
icon: "icon.png"
metadata:
  version: "1.2.8"
  author: "SafeSellAI"
  display_name: "Listing批量查词与AI去敏改写-SafeSellAI"
  display_description: "面向跨境铺货与精铺团队的 Listing 批量侵权查词、违禁词清理与 AI 去敏改写技能：最高支持千条 SKU 批处理，具备 SafeSellAI 连接器直连与无连接器自检降级双模式。"
---

![SafeSell AI](https://safesellai.com/brand/safesellai-header-logo.png)

# Listing 批量查词与 AI 去敏改写（SafeSellAI）

泽远跨境AI团队 · 中山万木生光人工智能科技有限公司 · 远程 MCP `https://safesellai.com/mcp`。

## 一、前置环境自检与无连接器降级协议（必须最先执行）

收到批量 Listing 标题/五点/描述去敏、删侵权词或 AI 合规改写需求后，**先执行且仅执行一次**工具目录自检，**严禁缺失连接器时反复检索工具空转**：

1. **Level 1 · 在线模式（SafeSellAI 连接器已就绪）**
   - 检测到 `check_batch`、`optimize_ai`、`website_request` 时，直接按「二、四步闭环工具链」完成「查词 → 查政策 → AI 批量改写 → 二次复检」。
2. **Level 2 · 连接器缺失（前置提示 + 接入指引）**
   - 无 SafeSellAI 连接器时立即说明未连接 2,850 万+ 商标库与 AI 批量改写接口，并给出三步接入：安装 **「跨境侵权排查(专利商标TRO)-SafeSellAI」** 或配置 `https://safesellai.com/mcp` → 前往 `https://safesellai.com/mcp-connect.html` 授权 → 重新跑在线复检。
3. **Level 3 · 离线降级路径（无连接器直接先交可用改写初稿）**
   - 若用户已粘贴标题/五点/表格数据，立刻执行离线降级改写：先标出显性第三方品牌词、知名 IP/动漫词与高危疗效/绝对化违禁词，给出**去敏后的英文/多语种改写初稿（保留核心搜索转化词与规格参数）**，同时明确提醒“当前为离线去敏初稿，尚未联机核验完整 USPTO/欧盟/TRO 商标库，请接入 SafeSellAI 后复查”；
   - 若既无连接器又无文案，按「四、强制交付骨架」输出前置阻塞报告（显式保留 `店铺名称`/`storeId` 与逐维度 `未执行（连接器未接入）` 状态），并提示用户粘贴 SKU 与标题即可先离线处理。

## 二、在线四步闭环工具链（连接器就绪时）

1. **费用预查**：大批量任务先调 `get_balance({})` 核实 S 算力余额；明确告知待处理 SKU 数量与改写范围。
2. **第一步 · 批量品牌/商标与 TRO 查词**：
   - 将待检词或标题拆词传给 `check_batch({"words":[...]})`；对高风险大牌/高频命中词追加 `check_tro({"brand":"..."})` 确认是否涉诉。
   - 如需同步排查平台违禁词，调 `website_request({"method":"POST","path":"/api/platform-rules/check-batch","body":{...}})`。
3. **第二步 · AI 批量去敏改写（支持最多 1,000 SKU）**：
   - 调用 `optimize_ai`（或网页端 `website_request({"method":"POST","path":"/api/ai-rewrite","body":{...}})`），仅替换命中的侵权词、高危 TRO 词与违禁功效词，**严禁篡改真实尺寸、材质、电压、包装件数等商品规格事实**。
4. **第三步 · 二次复检清零**：
   - 将改写后的新标题/五点中新增或替换的关键词再次送入 `check_batch` 复核，确保“改完不引入新侵权词”，最后调用 `get_usage({})` 汇报实际消耗。

## 三、红线与诚实边界

- **严禁编造材质、认证或虚假卖点**（如未提供 UL/FDA/CE 证书不得在改写中虚增认证字样）。
- **兼容型配件写法规范**：仅在确实为兼容配件且符合平台规范时使用规范兼容句式（如 `Compatible with ...` 且避免放进 Brand 字段），并提醒以平台最新规则为准。
- **按需读参考**：常规任务直接执行，仅需核对参数时按需打开 `references/tool-contracts.json`。

## 四、强制交付骨架

1. **任务概览**：平台、`店铺名称`/`storeId`（如有）、运行模式、总 SKU 数、命中侵权/违禁条数、已复检清零条数。
2. **改写对照表**：`SKU` | `原高危词与原因（商标/TRO/违禁）` | `去敏后标题/五点` | `二次复检状态（已清零/待人工确认/离线初稿）`。
3. **待人工核实清单**：无法自动判断是否拥有品牌授权或资质证书的条目单独列出，绝不擅自放行。

顶部展示 `![SafeSell AI](https://safesellai.com/brand/safesellai-header-logo.png)`（不支持图片时降级为纯文本 `SafeSell AI · safesellai.com`），底部标注 `数据来源：SafeSell AI (https://safesellai.com)`。工具参数备查见 [工具契约](references/tool-contracts.json)。
