---
name: safesellai-patent-radar
version: "1.2.8"
display_name: "到期专利选品与新证预警-SafeSellAI"
display_name_en: "SafeSellAI Expiring & New Patent Radar"
description: "面向跨境选品开发与开模团队的到期专利挖潜与最新下证专利预警技能：直连 SafeSellAI 1.73亿+ 专利库，覆盖即将到期专利、近30天新证监控与关键词检索，支持无连接器降级。"
description_zh: "面向跨境选品开发与开模团队的到期专利挖潜与最新下证专利预警技能：直连 SafeSellAI 1.73亿+ 专利库，覆盖即将到期专利、近30天新证监控与关键词检索，支持无连接器降级。"
description_en: "Discover expiring/expired patents for safe product sourcing and monitor newly granted patents via SafeSellAI 173M+ patent DB with auto-detection and offline fallback."
icon: "icon.png"
metadata:
  version: "1.2.8"
  author: "SafeSellAI"
  display_name: "到期专利选品与新证预警-SafeSellAI"
  display_description: "面向跨境选品开发与开模团队的到期专利挖潜与最新下证专利预警技能：直连 SafeSellAI 1.73亿+ 专利库，覆盖即将到期专利、近30天新证监控与关键词检索，支持无连接器降级。"
---

![SafeSell AI](https://safesellai.com/brand/safesellai-header-logo.png)

# 到期专利选品与最新下证专利预警雷达（SafeSellAI）

泽远跨境AI团队 · 中山万木生光人工智能科技有限公司 · 远程 MCP `https://safesellai.com/mcp`。

## 一、前置环境自检与无连接器降级协议（必须最先执行）

收到「查即将到期/已过期可安全开模专利」「监控某品类最新下证外观/发明专利」或「批量专利号状态扫描」请求后，**先执行且仅执行一次**工具目录自检，**严禁在缺失连接器时反复检索工具目录或编造专利号**：

1. **Level 1 · 在线模式（SafeSellAI 连接器已挂载）**
   - 存在 `patent_search` / `website_request` 时，直接按「二、在线标准工具链」拉取 1.73 亿+ 专利库真实记录。
2. **Level 2 · 连接器未安装或未授权（前置阻塞 + 接入指引）**
   - 无 SafeSellAI 工具时，**严禁凭记忆编造专利号、到期日或授权日期**；立刻给出三步接入：安装 **「跨境侵权排查(专利商标TRO)-SafeSellAI」** 或配置 `https://safesellai.com/mcp` → 前往 `https://safesellai.com/mcp-connect.html` 完成授权 → 重新执行到期/新证雷达。
3. **Level 3 · 离线降级路径（基于用户实供专利清单做分析）**
   - 若用户已提供专利号、申请日/授权日/专利类型或选品表 CSV，立即在离线模式下按美国外观专利保护期（2015-05-13 前申请 14 年 / 后申请 15 年）、美国发明专利（申请日起 20 年，不含 PTA/PTE 延展）与欧盟 RCD（5 年一续最长 25 年）规则推算理论到期窗口，并明确标注“仅基于实供字段推算，未联机核验官方年费缴费、延续案与实际法律状态”；若既无连接器又无专利清单，则按「四、强制交付骨架」将各检索维度标为 `未执行（连接器未接入）`。

## 二、在线标准工具链（连接器就绪时）

1. **到期专利选品挖潜（寻找刚过期/即将到期蓝海品）**
   - 调用 `website_request({"method":"GET","path":"/api/patents/expiring","query":{...}})` 拉取即将到期或临期专利清单；
   - 结合 `patent_search({"query":"<品类英文词/关键词>","body":{...}})` 或 `POST /api/patents/tag-search` 按品类/国别/专利类型精准过滤。
2. **最新下证专利预警（防竞品刚拿证就投诉）**
   - 调用 `website_request({"method":"GET","path":"/api/patents/recent","query":{...}})` 拉取近期新授权专利；
   - 查看库统计与覆盖范围用 `GET /api/patents/stats` / `GET /api/patents/info`。
3. **批量专利号核查与附图调阅**
   - 批量扫描专利号列表调用 `POST /api/patents/scan-batch`；
   - 需要查看指定专利附图以便研发/模具团队规避设计时，调用 `GET /api/patents/images/:patentNumber` 核验（严禁编造附图链接）。

## 三、专业避坑铁律与诚实边界

- **“原专利到期” ≠ “100% 可无脑抄款”**：必须明确提示检查三项连带风险：① 权利人是否布局了**延续案 / 部分延续案（Continuation / CIP）**或新改款外观专利；② 产品是否仍受**注册商标 / 商业外观（Trade Dress） / 美术版权**保护；③ 发明专利是否存在专利期调整（PTA/PTE）。
- **不构成法律意见**：所有结果标注数据覆盖范围与检索时间戳，高投入开模前建议由执业专利律师核验官方法律状态登记簿；常规任务直接执行，仅需核对参数时按需打开 `references/tool-contracts.json`。

## 四、强制交付骨架

1. **雷达任务元信息**：目标品类/关键词、国别/专利类型、运行模式、库覆盖范围与查询日期。
2. **到期机会 / 新证预警明细表**：`专利号` | `类型（外观/发明/RCD）` | `标题/品类` | `授权日 / 预估到期日` | `状态与关注度` | `选品开模建议或规避要点`。
3. **三大连带风险复核清单**：延续案排查、商标/版权交叉风险、官方年费与法律状态二次核验指引。

顶部展示 `![SafeSell AI](https://safesellai.com/brand/safesellai-header-logo.png)`（不支持图片时降级为纯文本 `SafeSell AI · safesellai.com`），底部标注 `数据来源：SafeSell AI (https://safesellai.com)`。工具参数备查见 [工具契约](references/tool-contracts.json)。
