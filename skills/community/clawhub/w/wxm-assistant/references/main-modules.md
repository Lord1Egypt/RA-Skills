# 主要版块查询契约

2026-12-03 通过网站正常查询观察 method、path 和 body。网页观察域名不用于替换客户端域名：业务仍为 `wangkeapp.wangxiaobao.com`，授权仍为 `www.wangxiaobao.com`。网页可用不代表原业务域名已完成线上验收；遇到权限或不兼容时报告实际错误，不切换域名绕过。

## 客户

GET `/customer/customer-group/config` 与 `/customer/customer/group-count` 查询分组配置和数量；用返回的分组 ID 调用原有 `getCustomerCenterList({page,size,groupId,tempCondition})`。不可把「关注」「共享给我」等中文名猜成固定枚举。搜索用 `searchCustomerCenter(key)`，固定 type=ALL。

原有客户详情/轨迹/待办/白描/关注抗性点及录音方法继续使用。计划详情统一调用 `getBeautyPlanView(visitId)`，GET `/beautx-ai-voice/followupReport/result/view`；只使用 presentation 与 sections[].items[] 当前结构。客户最新记录只定位 visitId，随后读取 view；生成状态只用 GET `/beautx-ai-voice/followupReport/generation`，不触发生成。客户历史、点击和提醒保持当前有效端点，copyText 保留原文。客户中心 wangId 来自列表 id；App customerId、录音客户 cusId、visitId、audioId 都不能互换。长 ID 保持字符串。重名时先让用户选定。

## 盘客

| 方法 | 路径 | 参数 |
|---|---|---|
| GET | `/beautx-ai-voice/app/panke/counts` | 无 |
| POST | `/beautx-ai-voice/app/panke/page` | `{page:1,size:20,tempCondition:{conditions:[]}}` |
| GET | `/beautx-ai-voice/app/panke/tasks/{taskId}` | taskId 来自任务列表 |
| GET | `/beautx-ai-voice/app/panke/tasks/{taskId}/records` | 同上 |

筛选条件为 `tempCondition.conditions` 中的 `{fieldCode:'complete_status',values:['0']}`：`0` 待盘客，`1` 已盘客，`2` 已撤销；全部不加该条件。列表与数量口径保持一致。详情按后端字段名/类型/值展示，保留必填标记及 AI 来源，不硬编码某项目的阶段、预算或问题选项，不将读取详情称为完成盘客。

## 数据

先 GET `/quantum/card/template/list`，再 GET `/quantum/card/template/{templateId}?templateId=...` 获取当前可用模板与卡片配置。模板 ID 来自返回结果，不能固定生产 ID。配置是查询依据，不是统计结果。

`getBusinessDataCard(kind,params)` 仅允许以下 POST 查询：

| kind | 路径 | 用户问题 |
|---|---|---|
| visit | `/quantum/data/beautx/visit` | 到访总数、新老客 |
| deal | `/quantum/data/beautx/deal/card` | 成交人数/率 |
| focus | `/quantum/data/beautx/focus/card` | 关注点排行 |
| intent | `/quantum/data/intent/card` | ABCD意向 |
| untraded | `/quantum/data/beautx/untraded/card` | 未成交原因 |
| recording | `/quantum/data/beautx/recording/card` | 接诊单数、录音覆盖 |
| plan | `/quantum/data/beautx/plan/card` | 计划应生成/生成/发送/点击 |
| panke | `/quantum/data/beautx/panke/card` | 盘客数量与执行率 |
| special | `/quantum/data/beautx/special/card` | 特殊接诊 |
| risk | `/quantum/data/beautx/risk/card` | 风险次数/分类 |

body 包含 `dateType,timeType,tenantId,estateId,config,startTime,endTime,customerParam`。tenantId/estateId 来自已确认当前项目，config 是模板对应卡片配置的 JSON 字符串；不能统一强塞 `{}`。页面实测日口径 dateType=day、来访时间 timeType=last_event_time；其他周期、时间字段、AI维度枚举需从实际页面/配置确认，不根据中文猜测。

实测到访 config 为 `{"dimension":"visit","visitTypes":["new","old"]}`；复核意向为 `{"dimension":"review","intentLevels":["A","B","C","D"]}`。这只是观察样例，不替代当前模板配置。

### 参数组装闭环（日统计、全部客户、按来访时间）

模板列表使用 `templateId`，以 `hasUse` 确认启用模板；多个候选时先确认。详情展开 `cardGroupVOList.flatMap(group => group.cardInfoList)`，仅选 `hasUse === true` 的对应卡片。卡片 `type` 到 kind 的映射：`beautx_visit→visit`、`beautx_deal→deal`、`beautx_focus→focus`、`intent→intent`、`beautx_untraded→untraded`、`beautx_recording→recording`、`beautx_plan→plan`、`beautx_panke→panke`、`beautx_special→special`、`beautx_risk→risk`。直接取该卡片 `config` 字符串；同类型多个配置时按需求确认，不随便取第一个。

项目上下文：`getUserInfo()` 的 tenant.id 与 estate（若非空）用于确认当前上下文；`getTenantAndEstateList()` 返回数组，每项含 tenantId、isCurrentTenant、estateList，项目项含 estateId、estateName。**estate=null 时不能默认猜项目**，根据用户指定项目或先前已确认上下文在有权限列表中匹配，再按原流程确认/切换；不取第一个项目。

以下是页面已观察到的「日、全部客户、来访时间」完整筛选结构，不是任意周期通用模板。startTime/endTime 为已确认业务时区的日期边界字符串；tenantId/estateId 是已确认项目的字符串 ID；card 是上述对应卡片：

```javascript
const params = {
  dateType: 'day', timeType: 'last_event_time', tenantId, estateId,
  config: card.config, startTime, endTime,
  customerParam: {
    ptabIndex: '0', ptimeType: 'last_event_time',
    pdate: [startTime, endTime], groupId: '0', actionInfo: {},
    tabIndex: '', time: Date.now(),
    tempCondition: { groupIds: [], conditions: [{
      values: [startTime, endTime], fieldFormat: 5, isChange: true,
      field: '时间筛选', fieldCode: 'last_event_time', fieldName: '时间筛选',
      filed: '时间筛选', filedCode: 'last_event_time', filedName: '时间筛选'
    }] }
  }
}
const result = await client.getBusinessDataCard(kind, params)
```

其中 `filed*` 为实际请求字段拼写，保留不纠正。groupId='0' 仅代表此已观察的全部客户统计场景，不能用于猜测关注/共享分组。其他分组、周月年总周期或 AI 维度需要获取实际筛选上下文后再查询；不默默删减字段，不从 App 接访记录替代网站统计。

结果说明周期、日期、时区/来访口径、AI或复核、数量单位和分母。百分比优先展示后端值，未返回不补零。空卡片不代表所有客户都没有风险；风险命中不是医学判断或已证实违规。完整榜单下钻尚未封装，卡片排行不得称为完整榜单。

## 组织

基础前缀 `/staff/app/sales-center`：

| 方法 | 路径 | body |
|---|---|---|
| GET | `/staff/options/progressive` | 无 |
| POST | `/staff/page/progressive` | `{sortField:'latest_activity_time',sortOrder:'desc',pageNum:1,pageSize:20}` |
| POST | `/staff/card-data/batch` | `{targetUserIds:[字符串ID]}` |

员工 ID 取列表真实用户标识，不以姓名、角色或客户 ID 替代。筛选选项先读 options；新增搜索/角色参数未核实时不猜，可完整翻页后在结果中按姓名筛选，并明确方式。

详情前缀 `/staff/app/sales-center/staff/{targetUserId}/detail`：

| 方法 | 子路径 | body |
|---|---|---|
| GET | `/header` | 无 |
| GET | `/summary/latest` | 无，读取已有总结，不生成 |
| POST | `/summary/history/page` | `{pageSize:20}` |
| POST | `/abilities/compare` | `{period:'LAST_30_DAYS'}` |
| POST | `/deal-capability` | `{period:'LAST_30_DAYS'}` |
| GET | `/journey/options` | 无 |
| POST | `/journey/page` | `{period:'ALL',eventTypes:[],intentLevels:[],visitStageIds:[],pageSize:20}` |

历史与旅程后续页游标未核实，默认只展示返回的一页及是否有更多，不盲目用 pageNum 翻页。period 和筛选枚举以 options/页面实际值为准。能力对比是员工详情数据，不等于底部「员工对比」入口的全部功能。已有总结保留生成窗口、更新时间及原文；缺失时说明暂无，不触发生成。员工在线/离线不等于出勤，风险计数不直接评价员工合规结论。

## 通用输出与边界

- 列表：简表 + 总数/当前页/是否还有更多；避免返回原始 JSON 或客户完整手机号。
- 盘客：任务状态、客户、盘客人、提醒时间、详情动态字段和 AI 建议。
- 数据：项目与统计口径 + 核心数值 + 排行；只提供有数据支持的结论。
- 组织：员工身份 + 指标/总结/旅程；标注数据时间窗，不把历史总结当作当天表现。
- HTTP POST 可以是查询，按业务语义判断。这里未列出的写接口不得因页面可点击就调用。
- 本文件不包含凭证或客户原文；业务数据不写进 Skill/测试/公开报告。
