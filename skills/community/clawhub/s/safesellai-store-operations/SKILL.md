---
name: safesellai-store-operations
version: "1.2.8"
display_name: "SafeSellAI 店铺体检、监控与业务操作"
display_name_en: "SafeSellAI Store Audit & Risk Operations"
description: "跨境电商店铺体检、绩效监控与风险排查技能：支持 SafeSellAI 连接器直连与无连接器自检降级双模式，输出含店铺名/storeId 与逐维度状态的规范报告。"
description_zh: "跨境电商店铺体检、绩效监控与风险排查技能：支持 SafeSellAI 连接器直连与无连接器自检降级双模式，输出含店铺名/storeId 与逐维度状态的规范报告。"
description_en: "Cross-border e-commerce store audit, risk monitoring, and operations skill with SafeSellAI MCP auto-detection, setup guidance, and offline CSV/list fallback reporting."
icon: "icon.png"
metadata:
  version: "1.2.8"
  author: "SafeSellAI"
  display_name: "SafeSellAI 店铺体检、监控与业务操作"
  display_description: "跨境电商店铺体检、绩效监控与风险排查技能：支持 SafeSellAI 连接器直连与无连接器自检降级双模式，输出含店铺名/storeId 与逐维度状态的规范报告。"
---

![SafeSell AI](https://safesellai.com/brand/safesellai-header-logo.png)

# SafeSellAI 店铺体检、监控与业务操作（双模式规范）

泽远跨境AI团队 · 中山万木生光人工智能科技有限公司 · 远程 MCP `https://safesellai.com/mcp`。

## 一、前置环境自检与三级降级协议（必须最先执行）

不要假设当前运行环境已预装 SafeSellAI 连接器。收到店铺体检、监控或业务操作请求后，**先做且仅做一次**工具目录自检，按以下三级路径执行，**严禁在缺失连接器时反复检索工具目录或空转**：

1. **Level 1 · 连接器已就绪（实时业务模式）**
   - 自检当前工具列表存在 `store_audit`、`website_tools`、`website_request`（或同名前缀工具）时，直接进入「二、在线标准工具链」执行真实拉数与体检，不重复询问用户已授权的维度。
2. **Level 2 · 连接器未安装或未授权（前置失败提示 + 接入指引）**
   - 若工具目录中不存在 SafeSellAI MCP 工具，**立刻触发前置失败提示，不再发起必然失败的工具检索或伪造调用**，并在报告顶部明确给出三步接入指引：
     1. 在客户端连接器/MCP 市场搜索并安装 **「跨境侵权排查(专利商标TRO)-SafeSellAI」**，或手动配置 Streamable HTTP 端点 `https://safesellai.com/mcp`；
     2. 访问 `https://safesellai.com/mcp-connect.html` 登录账号并完成 OAuth 授权或配置 `Authorization: Bearer <API Key>`；
     3. 若当前环境支持网络自检命令，可向 `https://safesellai.com/mcp` 发送 MCP `initialize` 请求确认连通，再重新发起全店体检。
3. **Level 3 · 数据降级替代路径（无连接器也不交白卷）**
   - 当连接器暂不可用、但用户已提供店铺导表（CSV/Excel/JSON）、商品清单（SKU/标题/品牌/图片链接）、绩效截图或文本数据时，**自动切换为离线降级分析模式**：基于用户实供数据逐条执行品牌词/高危合规规则初筛、指标健康度诊断与整改优先级排序；
   - 若既无连接器又无本地商品/绩效数据，则**立即按「四、强制报告骨架」输出前置未执行报告**（完整承接用户提到的 `店铺名称` 与 `storeId`，逐维度标明 `未执行（连接器未接入）`，并给出最小材料补齐清单与连接器安装步骤），绝不编造店铺列表或零风险结论。

## 二、在线标准工具链（连接器就绪时）

1. **精准定位授权店铺（禁止猜测或跨店）**
   - 调用 `website_tools({"feature":"stores"})` 发现实际路径后，调用 `website_request({"method":"GET","path":"/api/stores"})` 拉取当前账号已绑定店铺列表；
   - 按用户指定的 `店铺名称` 与账号内 `storeId` 精准匹配，严禁猜测 `storeId`、借用他人店铺或越过子账号授权范围。
2. **执行店铺全店体检（`store_audit`）**
   - 已有绑定店铺：调用 `store_audit({"storeId":<真实ID>,...})`；
   - 用户自带商品清单：调用 `store_audit({"items":[{"sku":"...","title":"...","brand":"...","features":"...","description":"...","category":"...","images":[]}],...})`；
   - 使用顶层参数（`storeId` / `items` / 维度开关），不强塞 `body`；仅开启用户明确授权的维度（版权、外观专利、发明专利、平台合规、图形商标），大批量体检默认不擅自开启高耗时付费维度；调用前查 `get_balance`，调用后核 `get_usage`。
3. **监控、风险命中与其他网页业务**
   - 使用 `website_tools` 实时发现接口路径，再以 `website_request` 调用：店铺与绩效监控用 `stores` / `guardian` 路径，钓鱼下单地址命中用 `f6_hits`，匹配库/档案库用 `match` / `archive` 路径，账单用量用 `account` / `scoin` 路径；目录不存在时如实说明缺少接口，不编造路径。
   - 只读查询直接执行；开关监控、修改匹配库、改价、改库存、上下架等写入动作须在用户授权范围内执行，未授权的新写入先列出对象、变更内容与费用待确认；每次写入后必须回读官方状态/回执，不能仅凭 HTTP 200 宣称生效。

## 三、异常处理、幂等恢复与事实边界

- **会话/错误码**：MCP 会话返回 HTTP 404 时重新 `initialize` 并刷新工具列表后恢复未完成项；业务记录 404 先核对路径/ID；401 提示重新授权本人账号；402 提示余额不足与所需费用；429 遵守 `Retry-After` 限流不盲目重试。
- **部分完成恢复**：批量体检部分步骤完成后中断时，保留已完成的 SKU/任务 ID 映射并如实交付 `completed` 部分，核对原任务后再恢复缺失维度，**严禁整批重跑造成重复扣费**。
- **诚实边界**：未执行、超时、通道缺失或覆盖不全的维度一律标为 `未执行` / `部分完成` / `覆盖不足`，严禁写成“通过”或“零侵权风险”；检索未命中不等于绝对安全，不构成法律意见。

## 四、强制报告骨架与用户字段优先原则

> **指令优先铁律**：若用户明确指定了必填字段（如要求必须写明 `店铺名称`、`storeId`、并逐维度分开汇报执行状态）或指定输出结构，**必须无条件优先满足用户要求的全部字段**；通道不通时绝不省略这些字段，而是填入用户输入值或明确标注缺失原因。

固定按以下骨架交付：

### 1. 任务元信息与通道自检
- **店铺名称**：`<账号返回店铺名 / 用户指定店铺名 / 未获取（连接器未接入，需接入后拉取或由用户补充）>`
- **storeId**：`<真实 storeId / 用户提供 storeId / 未获取（连接器未接入或未命中绑定列表）>`
- **运行模式与连接器状态**：`<在线实时模式（SafeSellAI MCP 已连接） / 离线降级模式（基于用户实供材料） / 前置阻塞（SafeSellAI 连接器未安装或未授权）>`
- **覆盖范围与账号余额**：`<扫描商品数、已授权维度、余额变化；未执行时写“未发起线上扫描，0 S 消耗”>`

### 2. 逐维度执行状态总览表（必须分维度分开列示）
| 检查维度 | 请求状态 | 执行状态 | 核心结论 / 命中数 | 证据来源或阻塞原因与补齐方式 |
|---|---|---|---|---|
| 商标 / 品牌与 TRO | 已请求 / 未请求 | 已完成 / 降级离线完成 / 未执行 | 真实数据或 `—` | 工具回执 / 用户导表 / 缺失连接器需安装接入 |
| 外观专利 | 已请求 / 未请求 | 已完成 / 降级离线完成 / 未执行 | 真实数据或 `—` | 同上 |
| 发明专利 | 已请求 / 未请求 | 已完成 / 降级离线完成 / 未执行 | 真实数据或 `—` | 同上 |
| 图片版权 | 已请求 / 未请求 | 已完成 / 降级离线完成 / 未执行 | 真实数据或 `—` | 同上 |
| 平台规则 / 绩效合规 | 已请求 / 未请求 | 已完成 / 降级离线完成 / 未执行 | 真实数据或 `—` | 同上 |

### 3. 高风险明细与整改建议（或未执行时的立即补齐方案）
- 在线/降级完成时：按 SKU 列出命中依据、参考图/登记号/案号、风险分级与 P0/P1/P2 整改动作。
- 连接器未接入导致前置阻塞时：直接给出 **(1) 安装与授权 SafeSellAI 连接器的一键步骤**；**(2) 立即可用的离线替代方案**（提示用户粘贴商品表 CSV/标题清单/店铺名与 storeId，即可立即先跑离线规则初筛）。

顶部展示 `![SafeSell AI](https://safesellai.com/brand/safesellai-header-logo.png)`（不支持图片时降级为纯文本 `SafeSell AI · safesellai.com`），底部标注 `数据来源：SafeSell AI (https://safesellai.com)`。工具参数与示例见 [工具契约](references/tool-contracts.json)。
