# 旺小宝六版块查询契约

2026-12-03 实际浏览客户、旺工牌、旺盘客、数据、知识库、组织及员工详情，按正常导航观察请求。业务域名固定 wangkeapp.wangxiaobao.com，原授权及凭证保持不变。下述为主要查询能力，不是全站接口清单。

## 客户

复用 `customer.getCustomerList({page,size,groupId,tempCondition})` 和 `customer.getCustomerDetail({wangId})`。新增 `customer.getGroupConfig()`、`getGroupCount()`、`searchCustomerCenter(key,params)`、`getCommunicationTrack(wangId)`、`getSketch(wangId)`；新增分组配置/数量查询；分组取真实返回ID，不猜关注/共享的枚举。客户中心搜索使用 POST `/customer/customer/list` 的 `{page,size,key,type:'ALL'}`，不将旧 GET search 当网站搜索。

当前沟通轨迹 GET `/customer/customer/detail/communication-track`、白描 GET `/customer/customer/sketch`，query均 `{wangId}`。wangId来自客户中心列表id，长ID字符串。旧轨迹/关注/抗性/画像接口保留兼容，参数以代码签名为准；不要把 can-view 授权检查当画像内容。客户详情按实际返回展示，不调用动态卡片代理来触发未知业务。

## 旺工牌

现有 visit.getVisitPage 对应 POST `/ai-voice/app/visit/page`。页面包含来访客户/客户档案，支持来访阶段、沟通类型、意向、成交、预警、录音、服务分、时长、挖需率、互动率、归属销售/主销等筛选；仅透传已确认参数。

复用 visit/customer档案、audio录音/文本/摘要/分析方法。摘要实际方法 `audio.getSummaryAndQa(id)`。无录音不等于无来访，无分析不等于需要自动重分析。设备WiFi查询可以只读，start/stop接待及录音不是查询，即使GET也禁止自动调用。

## 旺盘客

当前列表 POST `/panke/app/panke/v2/page`：`{size:15,page:1,userIds:[],tempCondition:{conditions:[]}}`。进度 POST `/panke/app/panke/page/score`：`{eventRecordIds:[列表实际事件ID]}`。保留原panke详情、V2详情、画像、收集表、关注/风险及已有回想查询；不可将 eventRecordId、pankeId、visitId互换。

页面有全部、未完善及已完善/无需完善状态；筛选条件需从真实配置或请求获得，不猜complete_status或套医美盘客0/1/2枚举，不以0%判状态。收集表读取GET与提交POST是不同能力，查询不提交、不认可、不发提醒。

## 数据

先 data 模板列表 GET `/quantum/card/template/list`，再详情 GET `/quantum/card/template/{templateId}` query `{templateId}`。列表templateId/hasUse选当前启用模板；多个候选先确认。详情按 `cardGroupVOList[].cardInfoList[]` 找对应已启用卡片，用其真实type/name/config，不固定生产模板ID。config以JSON字符串原样传，不统一填{}。卡片type到请求的关联须由当前模板和实际请求确认，不能从中文标题推导路径。

主要白名单POST：

| kind | 路径 |
|---|---|
| visit | /quantum/data/visit |
| intent | /quantum/data/intent/card |
| resistance | /quantum/data/resistance-point |
| portrait | /quantum/data/portrait-insight/card |
| deal | /quantum/data/deal/card |
| follow | /quantum/data/follow |
| jobPerformance | /quantum/data/job-performance |
| workQuality | /quantum/work/quality/stat |
| workQualityUser | /quantum/work/quality/user/stat |
| visitTimer | /quantum/visit/timer/stat |
| visitTimerAvg | /quantum/visit/timer/avg/stat |
| rhetoric | /quantum/rhetoric/card-stat |
| riskAll | /quantum/risk/all/stat |
| risk | /quantum/risk/stat |

body必需dateType/timeType/tenantId/estateId/config/startTime/endTime/customerParam。额外dimension/modelId/size/visitType按实际卡片契约传，不能为每张卡默认同一套。页面另有销讲/挖需模型和排行、录音覆盖/盘客完善卡片；对应契约未补齐时不要将低层通用入口当完整功能。

已实测「日、全部客户、来访时间」完整参数（标识与日期必须由已确认当前项目/业务时区取得）：

```javascript
const params = {
  dateType: 'day', timeType: 'last_event_time', tenantId, estateId,
  config: card.config, startTime, endTime,
  customerParam: {
    ptabIndex: '0', ptimeType: 'last_event_time',
    pdate: [startTime, endTime], groupId: '0', actionInfo: {},
    tabIndex: 'all', time: Date.now(),
    tempCondition: {groupIds: [], conditions: [{
      values: [startTime, endTime], fieldFormat: 5, isChange: true,
      field: '时间筛选', fieldCode: 'last_event_time', fieldName: '时间筛选',
      filed: '时间筛选', filedCode: 'last_event_time', filedName: '时间筛选'
    }]}
  }
}
```

保留实际filed拼写；不是所有分组通用结构。到访实测config维度visit_times、visitTypes first/second/third_more/special；只能作为样例，不覆盖当前模板。风险分类实测额外dimension='all'、size=3来自对应卡片limit=3；不是通用默认。其他周期及分组从页面配置确认，历史总周期可能保留旧日期范围，不能只看“总”就称截至今天。

项目必须用 getUserInfo/getTenantAndEstateList 核对，estate为空不能猜第一个项目。统计保留口径/分母/单位，录音列表聚合不能代替网站卡片。

## 知识库

程序入口：`api.knowledge.getFiles({page,size,keyword})`、`getRecentUpdated()`、`getRecentVisited()`。数据入口为 `api.data.getTemplates()`、`getTemplate(templateId)`、`getCard(kind,params)`；组织入口为 `api.staff.getOptions/getList/getCardData/search/getHeader/getLatestSummary`，精确参数以下表与代码为准。

| 方法 | 路径 | 参数 |
|---|---|---|
| GET | /wangke-resources/files/list | page=1,size=10,keyword可选；搜索页实测size=12 |
| POST | /wangke-resources/files/recent/updated-list | {} |
| POST | /wangke-resources/files/recent/records-list | {} |

文件列表保留真实分页与元数据。最近更新/最近访问不等于全量文件；标题命中不等于正文命中。文件详情/预览/下载契约尚未核实，不猜下载地址、不记录访问、不上传删除。返回链接若含签名只供当前授权用户使用，不落盘Skill或对外发布。

## 组织

基础 `/staff/app/sales-center`：GET `/staff/options/progressive`；POST `/staff/page/progressive` 默认 `{sortField:'latest_activity_time',sortOrder:'desc',pageNum:1,pageSize:20}`；POST `/staff/card-data/batch` body `{targetUserIds:[真实用户ID字符串]}`；POST `/staff/search/page` body `{pageNum:1,pageSize:12,keyword}`。

GET `/staff/{targetUserId}/detail/header` 与 `/staff/{targetUserId}/detail/summary/latest` 读取员工详情/已有总结。员工ID由列表确认，同名先选择。列表展示接访次数、客户数、录音时长、综合服务分、录音覆盖、风控与最新动态；缺失值不补0。当前页面还有数据/旅程/评论/历史总结/员工对比/盘销记录，契约未确认的不编造方法。总结不触发生成，保留窗口与更新时间。

## 边界

默认调用以上查询方法；不开放任意path请求给自然语言路由。旧写方法保留仅为兼容，不意味着客户端技术层面全局只读。授权仍走原脚本；缺失或失效先确认，不打印token、不借用其他产品凭证。业务原文不写入测试/Skill/公共报告。
