---
name: safesellai-platform-rules
version: "1.2.8"
display_name: "跨境平台违禁词与政策排查-SafeSellAI"
display_name_en: "SafeSellAI Platform Prohibited Policy Screener"
description: "面向亚马逊、沃尔玛、Temu、TikTok 等跨境平台的违禁词、禁售品与受限类目政策排查技能：支持 SafeSellAI 连接器直连与无连接器自检/离线过筛双模式。"
description_zh: "面向亚马逊、沃尔玛、Temu、TikTok 等跨境平台的违禁词、禁售品与受限类目政策排查技能：支持 SafeSellAI 连接器直连与无连接器自检/离线过筛双模式。"
description_en: "Screen cross-border listings against Amazon, Walmart, Temu, and TikTok prohibited words and restricted product policies via SafeSellAI MCP with offline fallback."
icon: "icon.png"
metadata:
  version: "1.2.8"
  author: "SafeSellAI"
  display_name: "跨境平台违禁词与政策排查-SafeSellAI"
  display_description: "面向亚马逊、沃尔玛、Temu、TikTok 等跨境平台的违禁词、禁售品与受限类目政策排查技能：支持 SafeSellAI 连接器直连与无连接器自检/离线过筛双模式。"
---

![SafeSell AI](https://safesellai.com/brand/safesellai-header-logo.png)

# 跨境平台违禁词与禁售政策排查（SafeSellAI）

泽远跨境AI团队 · 中山万木生光人工智能科技有限公司 · 远程 MCP `https://safesellai.com/mcp`。

## 一、前置环境自检与无连接器降级协议（必须最先执行）

收到亚马逊、沃尔玛、Temu、TikTok 等平台违禁词、禁售品或类目合规排查请求后，**先执行且仅执行一次**工具目录自检，**严禁缺失连接器时反复搜工具空转**：

1. **Level 1 · 在线模式（SafeSellAI 连接器已就绪）**
   - 存在 `website_request` / `website_tools` 时，直接进入「二、在线标准工具链」调用平台官方违禁词与政策规则引擎。
2. **Level 2 · 连接器缺失（前置提示 + 接入指引）**
   - 若无 SafeSellAI 工具，明确告知未连接线上规则库并给出三步接入：安装 **「跨境侵权排查(专利商标TRO)-SafeSellAI」** 或配置 `https://safesellai.com/mcp` → 前往 `https://safesellai.com/mcp-connect.html` 授权 → 重新跑全量规则库校验。
3. **Level 3 · 离线降级路径（无连接器直接基于实供文案做规则初筛）**
   - 当用户已粘贴标题、五点、描述或 CSV 商品表时，立即切换离线规则初筛模式：围绕 **医疗/疗效宣称（FDA）、杀虫抗菌宣称（EPA/FIFRA）、儿童与婴儿安全（CPSC/CPC）、锂电池与危险品（Hazmat）、武器/管制/成人物品、夸大绝对化宣称** 六大高频封杀雷区逐条标记高危词与改写方向，并明确标注“当前为离线规则初筛，未联机核验完整平台规则库”。
   - 若既无连接器又无文本/表格，按「四、强制交付骨架」输出前置阻塞清单（保留用户提及的 `平台`、`店铺名称`/`storeId` 与 `SKU`，逐维度标明 `未执行（连接器未接入）`）。

## 二、在线标准工具链（连接器就绪时）

1. **确认平台与规则类目（只读）**
   - 调用 `website_request({"method":"GET","path":"/api/platform-rules/categories","query":{"platform":"<amazon|walmart|temu|tiktok>"}})` 核实该平台支持的政策分类；如需列出细分规则调 `GET /api/platform-rules/list`。
2. **执行单条或批量政策排查**
   - **单条商品**：调用 `website_request({"method":"POST","path":"/api/platform-rules/check","body":{"platform":"...","title":"...","description":"...","brand":"..."}})`。
   - **批量商品（CSV/选品表）**：调用 `website_request({"method":"POST","path":"/api/platform-rules/check-batch","body":{"platform":"...","items":[...]}})`。
   - 如用户同时要求排除品牌商标词误伤，可联动 `check_brand` 或 `check_batch` 做商标与政策双维度区分。

## 三、定性纪律与事实边界

- **严禁混淆「政策禁售」与「知识产权侵权」**：触发 EPA/FDA/武器/禁售品政策属于平台产品合规问题，与商标/专利/版权侵权申诉路径完全不同，必须分栏列示。
- **区分「文案误写可改词」与「品类本身受限/禁售」**：例如普通清洁布误写 `kills 99.9% bacteria` 可改词解决，而受限医疗器械或禁售品必须提示核验资质文件或下架。
- **诚实边界**：规则库未命中不代表平台永不审核或免除目的国法规认证义务，不构成法律意见；常规任务直接执行，仅需核对参数时按需查阅 `references/tool-contracts.json`。

## 四、强制交付骨架

1. **排查元信息**：目标平台、`店铺名称` / `storeId`（如有）、运行模式（在线规则库 / 离线初筛 / 前置阻塞）、检查条数。
2. **逐条/逐类目命中总览表**：`SKU/商品` | `命中高危词/政策项` | `风险分级（红灯禁售/橙灯受限/黄灯改词）` | `触发原因` | `合规替代写法或资质补齐要求`。
3. **P0/P1 整改清单**：先清理红灯禁售与触发自动下架的敏感功效词，再补充认证/免责声明。

顶部展示 `![SafeSell AI](https://safesellai.com/brand/safesellai-header-logo.png)`（不支持图片时降级为纯文本 `SafeSell AI · safesellai.com`），底部标注 `数据来源：SafeSell AI (https://safesellai.com)`。工具参数备查见 [工具契约](references/tool-contracts.json)。
