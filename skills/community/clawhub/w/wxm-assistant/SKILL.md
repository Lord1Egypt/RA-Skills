---
name: wxm-assistant
description: 查询旺小美客户、盘客、数据、组织四大版块。用户要查客户分组/详情/沟通轨迹、待盘客/已盘客/撤销任务及AI建议、到访成交/意向/未成交原因/录音与变美计划和盘客执行率/风险统计，或员工列表/接诊表现/员工总结/历史总结/接待旅程时使用。同时保留录音、接访/接诊、变美计划、未及时发送提醒和咨询总结查询。适用于顾问和经理查询旺小美业务数据；不用于通用客户话术、独立录音故障日志排查或未经授权的业务修改。
---

# 旺小美数据助手

面向顾问和经理，按「找客户 → 看盘客 → 查经营数据 → 看员工表现」组织查询。沿用扫码授权与现有录音、接访、计划和总结能力。

## 四大版块任务路由

执行盘客、经营统计或组织查询前，先读 [主要版块契约](references/main-modules.md)，再查看 `scripts/api-client.js` 的对应方法签名；不要凭页面名称猜接口。

| 版块 | 用户要解决的问题 | 查询与展示重点 |
|---|---|---|
| 客户 | 谁来过、意向如何、上次谈了什么、下一步跟进什么 | 客户分组及数量、搜索、详情、沟通轨迹、概览、关注点/抗性点、待办；关联录音、计划和咨询总结。网站分组包括全部、到访、AI意向待处理、我共享的、共享给我、提醒、关注，以配置返回的真实分组 ID 为准。 |
| 盘客 | 哪些客户还没盘、谁负责、AI建议是什么 | 全部/待盘客/已盘客/已撤销、数量、任务详情与记录；客户、新老客、成交状态、盘客人、提醒时间，动态字段实际值及 AI 建议。只读，不提交或撤销任务。 |
| 数据 | 到访和成交怎样、执行是否到位、有哪些风险 | 到访新老客、成交人数/率、关注点排行、ABCD意向（复核/AI区分）、未成交原因、录音覆盖、计划生成/发送/点击、盘客执行、特殊接诊、风险统计。按网站模板配置与时间口径查询，不从接访记录自行冒充网站统计。 |
| 组织 | 员工接诊表现如何、近期有什么问题 | 员工列表/角色/在线状态、接诊数量、新老客录音覆盖、风险和最新动态；员工详情、已有总结/历史总结、能力对比、成交能力、接待旅程。 |

**范围**：默认只查询既有数据，不编辑客户、共享客户、提交盘客、发评论、生成总结或启动语音盘销。页面中的员工对比入口、评论、盘销记录和榜单下钻尚不等于已封装能力；契约未确认时明确说明，不编造支持。

**调用方式**：新增方法通过 `const ApiClient = require('<技能目录>/scripts/api-client.js'); const client = new ApiClient()` 调用；不要把方法名当成 CLI 子命令。保留旧 CLI，不宣称新增方法都有 CLI 命令。

**结果口径**：先说明项目、日期范围、筛选条件、统计口径，再给结论和简表。列表保留分页信息；只有完整翻页后才称全量。`null`、`--`、未返回均不是 0；风险命中不等于已证实违规，AI建议不等于客户确认。

## 🔴 CHECKPOINT · 首次使用必读

在使用此技能查询数据之前，**必须先完成授权**：

1. **发起授权**：告诉我你想查询的数据（如"查看录音列表"）
2. **扫码授权**：我会生成一个二维码，你用旺小美 App 扫描它
3. **自动完成**：App 会自动获取当前登录的 token 并返回
4. **开始使用**：授权完成后，我才可以帮你查询数据

授权信息会保存在 `~/.wangke-auth-token` 文件中，下次使用时无需重新授权。

---

## 🛑 STOP · 反例与黑名单（不要做的事）

**违反以下任一条会导致查询失败或数据错误：**

| # | 禁止动作 | 后果 | 正确做法 |
|---|----------|------|----------|
| 1 | **不要在未授权时调用 API** | 返回 401 错误 | 先检查 `~/.wangke-auth-token` 是否存在 |
| 2 | **不要跨项目查询数据** | 数据错乱或返回空 | 查询前先确认当前项目，需要时先切换项目 |
| 3 | **不要将 token 打印到日志** | 安全风险 | token 仅用于 API 认证头，不输出给用户 |
| 4 | **不要返回原始 JSON 给用户** | 体验差、信息过载 | 将 API 响应转换为结构化中文描述 |
| 5 | **不要在 API 失败时无限重试** | 浪费用户时间 | 重试 1 次后明确告知用户检查网络或重新授权 |

---

## 工作流程（按顺序执行）

### Step 1：检查授权状态

```
if ~/.wangke-auth-token 不存在:
    → 启动授权流程（生成二维码）
    → 🛑 等待用户扫码完成前，不要调用任何 API
else:
    → 读取 token，进入 Step 2
```

### Step 2：确认项目上下文

```
if 用户明确指定了项目:
    → 调用切换项目 API
elif 当前 token 对应多个项目:
    → 🛑 CHECKPOINT: 询问用户要查询哪个项目
else:
    → 使用默认项目，进入 Step 3
```

### Step 3：执行查询

根据用户请求类型调用对应 API：

| 用户意图 | 调用 API | 参数示例 |
|----------|----------|----------|
| 录音列表 | `/beautx-ai-voice/app/audio/page` | `{"startDate": "2026-01-01", "endDate": "2026-01-31"}` |
| 录音详情 | `/beautx-ai-voice/audio/detail/{audioId}` | `audioId=12345` |
| 接访列表 | `/beautx-ai-voice/visit` | `?startDate=2026-01-01&endDate=2026-01-31` |
| 客户列表 | `/beautx-ai-voice/app/customer/pageV2` | `{"intent": "意向"}` |
| 按来访查询变美计划 | `getBeautyPlanView(visitId)` | `GET /beautx-ai-voice/followupReport/result/view?visitId=...` |
| 查询计划生成状态 | `getBeautyPlanGeneration(visitId)` | `GET /beautx-ai-voice/followupReport/generation?visitId=...`，不触发生成 |
| 查询客户变美计划记录 | `getBeautyPlanListByCustomer(customerId)` | `/beautx-ai-voice/followupReport/result/list-by-customer?customerId=...` |
| 查询客户最新变美计划 | `getLatestBeautyPlanByCustomer(customerId)` | `/beautx-ai-voice/followupReport/result/latest/{customerId}` |
| 查询变美计划点击记录 | `getBeautyPlanClickList(params)` | `/beautx-ai-voice/followupReport/click/list` |
| 查询未及时发送提醒 | `getBeautyPlanReminderBatches(params)` | `POST /beautx-ai-voice/followupReport/reminder/batches` |
| 查询提醒批次详情 | `getBeautyPlanReminderBatch(batchId)` | `/beautx-ai-voice/followupReport/reminder/batch/{batchId}` |
| 客户中心列表/搜索 | `getCustomerCenterList` / `searchCustomerCenter` | `POST /customer/customer/list`，搜索 `key/type=ALL` |
| 客户详情与轨迹 | `getCustomerCenterDetail` / `getCustomerCommunicationTrack` | `/customer/customer/detail/{wangId}`、`/customer/customer/detail/communication-track` |
| 客户概览/关注点/抗性点/待办 | 对应 `getCustomer*` 方法 | 使用 wangId/customerId 区分查询 |
| 综合咨询总结 | `getCustomerOverviewSummary(wangId)` | `GET /template-center/api/template/customer-overview/history` |
| 单次接访总结 | `getCustomerVisitSummary({ id, type })` | `GET /template-center/app/aide/v2/customer/page` |

### Step 4：处理失败模式

```
if API 返回 401:
    → token 过期，引导用户重新授权
elif API 返回 403:
    → 权限不足，提示用户检查项目切换
elif API 返回 500 或超时:
    → 重试 1 次，仍失败则提示用户检查网络
else:
    → 按输出模板格式返回结构化中文
```

---

## 输出模板（必须遵守）

**禁止返回原始 JSON**，必须转换为：

**录音列表**：表格（日期 | 时长 | 客户 | 销售 | 状态），提示"告知 ID 查看详情"

**客户详情**：`## 客户详情：姓名` → 基本信息 → 跟进状态

**接访列表**：表格（日期 | 客户 | 接待人 | 类型 | 结论）

**变美计划详情**：仅用 `getBeautyPlanView(visitId)` 读取当前展示结构。按 `sections[].items[]` 服务端顺序展示 `reportTag/answer`，answer 保留纯文本；展示实际返回的标题、来访 ID、顾问、诊断医生、复诊日期、revision 和 generationStatus，不补不存在的客户字段或时分秒。有效 presentation 的 skin 为 rose/celadon/obsidian，colorPreset 为 mist-purple/celadon-green/warm-terracotta/mist-blue；缺少有效 presentation 或章节时不当作当前有效计划，不回退旧平铺 items。生成中/失败/空结果只说明状态，必要时 GET 查询生成状态，不自动生成、重做或换模板。

**最新计划链路**：已确认医美 customerId → `getLatestBeautyPlanByCustomer(customerId)` 定位 visitId → `getBeautyPlanView(visitId)` 展示。latest 响应不能直接当最终详情。详情 `id` 是计划 ID；章节 `reportId` 不是计划 ID。点击查询使用详情 id 或历史记录 followupReportId。

**变美计划记录**：历史以有效 presentation 识别当前结构，保持后端顺序；不合格记录不能伪装为当前可展示计划，也不能据此声称客户从未有计划。表格（来访时间 | 客户 | 顾问 | 成交状态 | 变美计划 ID | 分享/打开统计）。分享或打开统计只能作为后端返回数据展示，不能据此推导未及时发送。

**未及时发送提醒**：展示批次日期、状态、提醒数量、批次 ID、后端 `content` 和 `copyText`。用户说“未分享”时按后端提醒批次查询，不使用 `shareCount`、点击数或打开数自行计算；`copyText` 必须原样展示，不排序、拼接、trim 或格式化，缺失时提示后端未返回可复制文本。

**咨询总结**：综合总结使用 `wangId`，单次接访总结使用已确认的 `id` 与 `type`；按返回数组逐项展示 question/标题、status、reply，保留原文。无 reply 时说明暂无结果，不重新生成。

**错误消息**：`⚠️ 查询失败` → 原因 → 建议

---

## 可以查询的数据

### 录音相关
- **录音列表** - 支持按日期、状态、用户筛选
- **录音详情** - 指定录音的详细信息，含转写文本
- **录音分析** - AI 分析结果（NLP）
- **录音搜索** - 按关键词搜索

**示例**：
- "显示最近 10 条录音"
- "查看录音 ID 12345 详情"
- "查看今天录音"

### 接访/接诊相关
- **接访列表** - 按时间筛选
- **来访详情** - 指定来访详细信息

**示例**：
- "显示今天接访记录"
- "查看最近 10 条接访"

### 用户与项目
- **当前用户** - 查看登录用户信息
- **租户项目列表** - 查看所有有权限项目
- **切换项目** - 切换到指定项目

**🔴 CHECKPOINT**：查询前确认项目上下文！

**示例**：
- "查看当前用户信息"
- "列出我有权限的项目"

### 变美计划与咨询总结
- **变美计划详情** - 按来访查询计划内容
- **变美计划记录** - 按客户查询历史或最新计划
- **顾客点击记录** - 查询变美计划的打开/点击统计
- **未及时发送提醒** - 查询后端生成的变美计划提醒批次及详情
- **咨询总结** - 客户中心综合总结或单次接访总结，禁止退回旧卡片接口

**示例**：
- "查看来访 123 的变美计划"
- "查看客户 456 最新的变美计划"
- "查看最近未分享的变美计划提醒"
- "查看来访 123 的咨询总结"

> “未分享”按产品实际语义解释为“变美计划未及时发送提醒”，状态以后端提醒批次为准，不能根据分享次数或点击数自行推导。

### 客户中心

- `getCustomerCenterList({ page, size, groupId, tempCondition })` 保留后端 content/totalPages/total/page；筛选只透传已确认字段，不臆造 tempCondition 子字段。
- `searchCustomerCenter(key, { page, size })` 通过列表接口搜索，固定 `type=ALL`，不用参数未核对的 `/customer/customer/search`。
- `getCustomerCenterDetail(wangId)`、`getCustomerCommunicationTrack(wangId)` 查询详情和沟通轨迹。
- `getCustomerSketch(wangId)`：GET `/ai-voice/customer/sketch`，客户概览白描，不是综合咨询总结。
- `getCustomerTodos(wangId)`：GET `/customer/todo/{wangId}/list`。
- `getCustomerFocusPoints(customerId)`：GET `/panke/focus/wang/list`；`getCustomerResistancePoints(customerId)`：GET `/panke/focus/wang/point/list`。
- `getCustomerBoundAudios(cusId)`：GET `/beautx-ai-voice/app/visit/cus-bind-audio`，cusId 来自已确认的 AI 录音客户 ID。
- `getCustomerCenterVisitDetail(id)`：GET `/beautx-ai-voice/app/visit/{id}`，仅适用于已确认的医美接访 ID；其他轨迹不能套用。

综合总结的 wangId 从客户中心列表记录的 id 获取，不使用接访列表 customer.id 替代。有姓名先搜索确认身份，重名让用户选择。wangId、customerId、cusId、visitId、longAudioId 不能互换。所有长整数 ID 保持字符串，不传不安全数值 ID。

单次总结链路：优先从接访列表的 `audio.theAudio.id` 取得录音 `audioId`，按接待页面调用使用 `id=audioId,type=1`；只有业务明确返回其他 `longAudioId` 时才使用该值。客户中心沟通轨迹用于关联客户和接访，不提供可直接替代的总结 `id/type`。不能把 `visitId`、沟通轨迹 `medicalBeauty.id` 或 `medicalBeauty.type` 直接当作总结参数；缺少录音 ID 时先说明并跳过该条，不猜值。`type=0` 仍有效，但只在来源已确认时使用。仅在参数来源已确认后，才能将空数组解释为暂无总结；参数未确认时空数组不能证明没有总结。
综合总结固定 GET `/template-center/api/template/customer-overview/history`，query `{ wangId }`，不能也使用 page 接口。单次固定 GET `/template-center/app/aide/v2/customer/page`，query `{ id, type }`。
两种总结返回数组，按 question/标题、status、reply 原样展示；空数组或无 reply 说明暂无结果，不触发生成。仅展示实际返回字段，不输出原始 JSON。旧 `getConsultationSummary(visitId)` 只抛迁移错误，禁止回退旧卡片接口。

### 原有客户相关（保留）
- **客户列表** - 按类型、状态、级别等多维筛选
- **客户详情** - 指定客户详细信息
- **客户搜索** - 按姓名/手机号搜索

**示例**：
- "显示意向客户列表"
- "搜索手机号 138xxxx 客户"
- "查看客户张三详情"

---

## 技术实现

此技能使用以下技术实现：

1. **授权管理** (`scripts/auth-manager.js`)
   - 使用 `https://www.wangxiaobao.com` 远程扫码授权与状态轮询，不启动本地回调服务器
   - 生成授权二维码
   - 管理 token 的存储和验证

2. **API 客户端** (`scripts/api-client.js`)
   - 封装所有旺小美后端 API 调用
   - 自动处理认证头（`X-Auth-Token`, `X-Platform-Client`）
   - 统一的错误处理

3. **域名与授权边界**
   - 业务请求固定 `https://wangkeapp.wangxiaobao.com`，认证固定 `https://www.wangxiaobao.com`。
   - 不复制浏览器 Cookie/Token 来绕过扫码授权；授权 CLI 部分命令会打印 token，不将其输出用于授权状态检查。
   - 请求层不自动识别全部 HTTP 错误或执行重试；上层按已确认失败原因处理，最多重试一次。

## API 端点

技能使用以下旺小美后端 API：

| 功能 | 方法 | 端点 |
|------|------|------|
| 用户信息 | GET | `/saas/v2/user/info` |
| 租户项目列表 | GET | `/saas/v2/estate/tenant-and-estate/by-user-id` |
| 切换项目 | POST | `/session/switch-project` |
| 录音列表 | POST | `/beautx-ai-voice/app/audio/page` |
| 录音详情 | GET | `/beautx-ai-voice/audio/detail/{audioId}` |
| 录音 NLP | GET | `/beautx-ai-voice/app/audio/nlp-result/{audioId}` |
| 接访/接诊列表 | GET | `/beautx-ai-voice/visit` |
| 来访详情 | GET | `/app/visit/{visitId}` |
| 客户列表 | POST | `/beautx-ai-voice/app/customer/pageV2` |
| 客户详情 | GET | `/beautx-ai-voice/app/customer/detailV2` |
| 变美计划详情 | GET | `/beautx-ai-voice/followupReport/result/view` |
| 变美计划生成状态 | GET | `/beautx-ai-voice/followupReport/generation` |
| 客户变美计划记录 | GET | `/beautx-ai-voice/followupReport/result/list-by-customer` |
| 最新变美计划 | GET | `/beautx-ai-voice/followupReport/result/latest/{customerId}` |
| 变美计划点击记录 | GET | `/beautx-ai-voice/followupReport/click/list` |
| 未及时发送提醒批次 | POST | `/beautx-ai-voice/followupReport/reminder/batches` |
| 提醒批次详情 | GET | `/beautx-ai-voice/followupReport/reminder/batch/{batchId}` |
| 客户中心列表 | POST | `/customer/customer/list` |
| 客户中心详情 | GET | `/customer/customer/detail/{wangId}` |
| 沟通轨迹 | GET | `/customer/customer/detail/communication-track` |
| 客户概览历史 | GET | `/template-center/api/template/customer-overview/history` |
| 单次接访总结 | GET | `/template-center/app/aide/v2/customer/page` |

---

## 注意事项

1. **授权有效期**：授权 token 会持久化保存，直到手动清除
2. **数据安全**：token 存储在本地文件中，权限设为仅用户可读写
3. **网络要求**：需要能够访问 `wangkeapp.wangxiaobao.com`
4. **App 版本**：需要旺小美 App 支持扫码授权功能
5. **🔴 项目上下文**：查询前必须确认当前项目，跨项目查询会返回错误数据
6. 三类新增能力均为只读；缺少 `visitId`、`customerId`、`followupReportId` 或 `batchId` 时先向用户确认，不发送空参数请求
7. 提醒批次由后端判定“未及时发送”，`copyText` 必须原样展示，不自行生成提醒内容

---

## 清除授权

如果需要重新授权或更换账号，可以删除授权文件：

```bash
rm ~/.wangke-auth-token
```

或告诉我"清除授权"，我会帮你处理。

---

## 常见问题

**Q: 授权失败怎么办？**  
A: 确保 App 已登录、网络正常，重新扫码即可。

**Q: Token 过期了怎么办？**  
A: 删除 `~/.wangke-auth-token` 后重新授权。

**Q: 可以多用账号吗？**  
A: 不支持，每次授权覆盖之前 token。

**Q: 查询返回空数据？**  
A: 检查项目是否正确，或确认时间范围有数据。
