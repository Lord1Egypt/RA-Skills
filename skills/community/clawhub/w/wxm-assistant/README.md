# 旺小美数据助手（wxm-assistant）

面向顾问与经理查询旺小美「客户、盘客、数据、组织」四大版块，保留录音、接访、变美计划与咨询总结能力。默认只读，不提交盘客、编辑客户或触发总结生成。

## 主要功能

| 版块 | 查询能力 | 示例 |
|---|---|---|
| 客户 | 分组与数量、搜索、详情、沟通轨迹、概览、关注点/抗性点、待办及关联录音/计划/总结 | 查看关注的客户；查客户最近接诊总结 |
| 盘客 | 全部/待盘客/已盘客/已撤销任务、数量、详情、记录、动态字段与AI建议 | 哪些客户待盘客；查看任务详情 |
| 数据 | 到访与新老客、成交、关注点、意向、未成交原因、录音/计划/盘客执行率、特殊接诊、风险 | 查看今天成交与录音覆盖；看风险分类 |
| 组织 | 员工列表、角色/在线状态、指标卡、详情、已有/历史总结、能力数据、接待旅程 | 查看员工接诊表现；查员工已有总结 |

精确接口、参数来源及尚未支持的边界见 [references/main-modules.md](references/main-modules.md)。页面里的评论、语音盘销、员工对比入口、盘销记录和完整榜单下钻未全部封装，不应宣称全量支持。

## 授权与项目

由 `scripts/auth-manager.js` 使用远程扫码授权，凭证仅存本机 `~/.wangke-auth-token`。不需要本地回调服务器，没有 `manual-auth.js` 或本地 `references/auth.html`。

- 业务域名固定 **`wangkeapp.wangxiaobao.com`**。
- 授权域名固定 **`www.wangxiaobao.com`**。
- 查询前确认用户授权及当前项目，不读取浏览器凭证绕过授权，不输出 token。
- 本地存在凭证文件不代表凭证仍有效；401/403 按实际错误处理。清除或更换授权需用户明确要求。

## 调用方式

新增能力通过 JavaScript 方法调用，旧 CLI 保持不变；方法名称不是 CLI 子命令。

```javascript
const ApiClient = require('./scripts/api-client')
const client = new ApiClient()
const groups = await client.getCustomerGroupConfig()
const pending = await client.getPankeList({ status: 'pending', page: 1, size: 20 })
const staff = await client.getStaffList({ pageNum: 1, pageSize: 20 })
const templates = await client.getCardTemplateList()
```

盘客 `status` 支持 `pending/completed/revoked/all`。员工指标批量查询用 `getStaffCardData(targetUserIds)`。经营卡片用 `getBusinessDataCard(kind,params)`，必须提供已确认的模板配置、项目及完整时间筛选上下文，不能硬编码生产 ID 或把配置当成统计结果。

保留 `getAudioList/getAudioDetail/getAudioNLP/getVisitList/getVisitDetail` 与客户中心查询。变美计划详情统一用 `getBeautyPlanView(visitId)`，GET `/beautx-ai-voice/followupReport/result/view`；旧详情方法及调用已删除，不提供兼容回退。`getBeautyPlanGeneration(visitId)` 只读生成状态，不自动生成。

当前正文为 `presentation + sections[].items[]`，保留 revision/generationStatus；正文 answer 按纯文本原样展示，不兼容旧平铺结构。最新计划用 `getLatestBeautyPlanByCustomer(customerId)` 定位 visitId 后再读 view；历史、点击、提醒仍使用当前项目正在调用的端点。点击用详情 id/历史 followupReportId，不用章节 reportId；customerId 与 wangId 不混用。

综合咨询总结用 `getCustomerOverviewSummary(wangId)`；单次接访总结用 `getCustomerVisitSummary({id,type})`。id 优先来自接访 `audio.theAudio.id`，按已确认接待页面使用 `type=1`；其他来源必须核实。不能用 `longAudioId || wangId` 或直接取 `visit.type` 猜参数。长 ID 用字符串；`type=0` 在来源已确认时仍有效。空结果不重新生成。

「未分享」对应后端未及时发送提醒，不能用点击数/分享数自行推导；提醒 `copyText` 原样展示。

## 输出和限制

使用结构化中文，不直接倾倒原始 JSON。标明项目、日期、筛选及分页；缺失值不是零，AI建议不是客户确认，风险命中不是已证实违规。员工旅程/历史总结后续页游标未核实，不能声称首屏是全量。网站正常查询已观察到接口契约，但原业务域名的线上验收需有有效本机授权；离线单测不等于线上验收。

## 安装与验证

唯一源为 `~/.agents/skills/wxm-assistant/`，Claude、Codex、OpenClaw、Hermes 通过软链接使用同一份文件。迁移前的独立版本保留备份，不改 settings。

```bash
node --test ~/.agents/skills/wxm-assistant/scripts/api-client.test.js
node --check ~/.agents/skills/wxm-assistant/scripts/api-client.js
```

测试模拟授权与请求，不读取真实凭证，不访问生产客户数据。`evals/evals.json` 和 `test-prompts.json` 保存使用场景；不将客户原文、Token 或 Cookie 写入 Skill。
