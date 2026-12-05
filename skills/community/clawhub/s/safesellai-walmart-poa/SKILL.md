---
name: safesellai-walmart-poa
version: "1.2.8"
display_name: "沃尔玛POA生成-SafeSellAI"
display_name_en: "SafeSellAI Walmart POA Generator"
description: "沃尔玛停权/限权申诉 POA 生成与七项质检技能：支持离线直出与 SafeSellAI 连接器证据补强双模式，覆盖 7 大暂停类型、五节点双语稿与卖家纯正信函交付。"
description_zh: "沃尔玛停权/限权申诉 POA 生成与七项质检技能：支持离线直出与 SafeSellAI 连接器证据补强双模式，覆盖 7 大暂停类型、五节点双语稿与卖家纯正信函交付。"
description_en: "Evidence-grounded bilingual Walmart POA generator across 7 suspension types with offline-first drafting, SafeSellAI MCP verification, 5-node bilingual output, and 7 quality gates."
icon: "icon.png"
metadata:
  version: "1.2.8"
  author: "SafeSellAI"
  display_name: "沃尔玛POA生成-SafeSellAI"
  display_description: "沃尔玛停权/限权申诉 POA 生成与七项质检技能：支持离线直出与 SafeSellAI 连接器证据补强双模式，覆盖 7 大暂停类型、五节点双语稿与卖家纯正信函交付。"
---

![SafeSell AI](https://safesellai.com/brand/safesellai-header-logo.png)

# 沃尔玛 POA 生成与质量复核（SafeSellAI）

泽远跨境AI团队 · 中山万木生光人工智能科技有限公司 · 远程 MCP `https://safesellai.com/mcp`。

## 一、双模式运行与环境自检协议（核心保障）

本技能支持 **「离线证据直出模式」** 与 **「连接器实证补强模式」**，绝不因未安装连接器而阻塞 POA 起草或质检：
1. **默认离线直出能力（零外部依赖即可跑通全流程）**：只要用户提供了暂停/限权通知原文、后台指标/订单明细或已有草稿，即可直接完成 **暂停类型路由 → 证据缺口盘点 → 五节点中英双语 POA 成稿 → 独立 `reviewNotes` 核对清单 → 七项质量门禁复核**。
2. **连接器自检与在线补强（可选增强）**：仅当需要实时核验沃尔玛店铺官方 9 项绩效、目录商品状态或排查 IP 侵权权利人（商标/TRO/外观专利/USCO 版权）时，**自检一次**工具目录：
   - 若存在 SafeSellAI MCP 工具（`website_request` / `store_audit` / `check_brand` / `check_tro` / `search_design_patent_by_image` / `search_usco_copyright`），按需拉取实证补充进证据卡；
   - 若连接器未安装，**立即降级为离线证据直出模式**（不反复查找工具目录），在 `reviewNotes` 中注明待通过 SafeSellAI 连接器（`https://safesellai.com/mcp`，接入指引 `https://safesellai.com/mcp-connect.html`）或由卖家后台导出核验的字段，绝不编造任何未核实数据。

## 二、7 大暂停/限权类型精准路由（正文自包含，无需预先读盘）

1. **晚发/晚回传（`late-shipment`）**：区分自发货停用、整店暂停与终止；官方 summary、工作簿行数与未标记待处理单分开计数；按 PO 核对「应发日（美西日历日）/ 发货确认日 / 首扫日」——**按时首扫但晚回传仍须承认回传控制缺失，不能据此要求自动免责**；核查承运商、备货 `handling lag`、配送 `transit`、工作日（operating days ≠ 具体 cutoff 钟点）、WFS 真实进度五维。
2. **准时交付（`on-time-delivery`）**：区分 `overallRate` 与 `sellerAccountableRate`；把“晚发导致的晚到”与“按时发但承诺运输窗口过短/末端承运商延误”拆开，不盲套晚发表单。
3. **未收到商品（`item-not-received`）**：按 `Lost After Delivery` / `Lost in Transit` / `Item missing from box` 逐 PO 拆解并剔除工作簿无 PO 小计行防重复加总；打包照片、称重、承运人调查工单须有真实证据，未知项不得强填已完成。
4. **取消率（`cancellations`）**：聚焦可售库存虚高、供应链断货、采购延误与库存同步回执；绝不用更换承运商替代库存与采购控制。
5. **知识产权侵权（`intellectual-property`）**：逐 SKU/Item ID 建证据卡，区分商标、版权、专利与品牌限制；在线模式可调 SafeSellAI MCP 查清权利来源与全店同类排雷范围，离线模式基于通知原文与卖家清单建证据卡；移除商品使用 `Retire` 并核官方回执。
6. **禁售/产品政策（`prohibited-products`）**：目录泛称 `prohibited` 不等于侵权；先核政策原文、申诉资格与同类排查回执。
7. **退货中心地址验证（`return-center-verification`）**：顶层 `Invalid Partner Information` 不能直接断定为退货地址，须有当前官方验证页或驳回原文指向 Return Center 子类型；严格区分 ship node、return center 与注册地址，核对 3PL 关系证明。

## 三、五节点中英双语成稿规范（用户指定字段优先）

先在内部头部列出 **「案件元信息」**（`店铺名称`、`Partner ID / storeId`、`暂停类型与范围`、`在线连接器状态`、`字符上限约束`），再产出标准五节点（每节点提供严格对应的 `en` 正式提交稿 + `zh` 内部对照稿；表单有字符上限如 900 字符时，每节点每语种严格小于上限）：

| 节点 | 写作硬标准 |
|---|---|
| `opening` | 纯卖家身份承责，写清本案主体、Partner ID、主诉指标/通知问题与复核请求，承责简洁不堆砌道歉。 |
| `root_cause` | 按「证据 → 业务控制环节」展开，区分已查明根因与待核查环节，严禁仅罗列百分比或编造未证实过错。 |
| `corrective` | **先写有本案凭证的即时补救**（范围、岗位、实际日期、回执、结果）；**缺证据项一律用未来计划时态 + T0 相对期限**，严禁伪造“已完成/积压已清完”。 |
| `future_plan` | 明确持续预防机制：定期检查频率或异常触发条件、负责岗位、升级拦截动作与留存记录，与一次性整改分离。 |
| `summary` | 收束核心可核验承诺与客户履约/退款义务，提出明确复核请求，不保证获批。 |

- **独立 `reviewNotes` 提交前核对清单**：将材料缺口、待运营确认的日期/回执、分类歧义统一写入 `reviewNotes`，**严禁把“所提供资料/暂无整改证明”等内审措辞写进对外正文**。
- **卖家信函纯净红线**：正式对外提交的英文 POA 必须以卖家公司名义出具，**严禁印任何服务商或 SafeSellAI 品牌水印/Logo**；如无附件提交，正文删除一切“已附上/attached”声明。

## 四、七项强制质量复核门禁

交付前必须逐项核验并输出七项结果：
1. `evidence_accuracy`（数字、日期、状态全部有本案依据，无虚假已完成）
2. `category_fit`（响应真实通知范围与官方 standard）
3. `root_cause_reasoning`（具备证据 → 控制环节逻辑）
4. `action_mapping`（主驱动全覆盖且具备岗位、动作、期限、记录）
5. `ongoing_controls`（持续预防与一次性措施分离）
6. `seller_voice`（纯卖家正式口吻，无内审腔、无保证获批）
7. `bilingual_consistency`（中英事实、时态、岗位、数字与承诺力度一致，严守字符上限）

> 明确提示：写作复核通过仅代表草稿表达与当前证据边界一致，不代表整改已实际落地或平台必然批准。正文已内置 7 类方法与写作规范，日常问答无需预先读取本地 JSON 文件；仅需查机器可读的 reasonCode 枚举或底层 MCP 参数 Schema 时，再按需查阅 [方法索引](references/poa-methods.json) 与 [工具契约](references/tool-contracts.json)（若当前环境不支持读取附带文件，直接按本正文执行，绝不阻断）。
