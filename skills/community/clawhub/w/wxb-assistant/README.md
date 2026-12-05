# 旺小宝数据助手

按实际使用任务提供客户、旺工牌、旺盘客、数据、知识库、组织六版块主要查询。详见 [SKILL.md](SKILL.md) 与 [接口契约](references/main-modules.md)。

- 客户：分组、搜索、详情、沟通轨迹、白描与既有关注/抗性查询。
- 旺工牌：接访及客户档案、录音文本/摘要/分析、接待筛选及既有看板。
- 旺盘客：V2列表、完善进度、详情、画像/收集表和已有回想。
- 数据：模板驱动的到访、意向、成交、抗性/画像、团队接待质量/时长、话术、风险统计。
- 知识库：项目文件列表/关键词搜索、最近更新、最近访问；未读取正文时不推测内容。
- 组织：员工列表/搜索/批量指标、详情与已有最新总结。

## 授权保持原样

`auth-manager.js` 不修改。业务主机 `wangkeapp.wangxiaobao.com`、授权主机 `www.wangxiaobao.com`、原凭证 `~/.wxb-auth-token` 保持不变。首次授权仍先确认、再用旺小宝App扫码；不打印token、不借用旺小美凭证、不复制浏览器Cookie。

## 程序调用

```javascript
const ApiClient = require('./scripts/api-client')
const api = new ApiClient()
const visits = await api.visit.getVisitPage({ page: 1, size: 10 })
const customer = await api.customer.getCustomerDetail({ wangId: '123' })
const summary = await api.audio.getSummaryAndQa('456')
```

`ApiClient` 为类，必须new；旧模块和兼容转发保留。新增data/knowledge/staff模块的方法见代码与契约。方法名不是CLI子命令，不能按帮助中未经实现的点号命令猜调用。

数据卡片需要当前模板config、项目及完整筛选上下文；不固定生产ID或把空结果当0。分页未全取不称全量。组织旅程/历史/对比和知识库正文预览等未核实接口不宣称已支持。

默认仅查询，但旧客户端仍含写方法；必须按技能路由并对写操作确认，不能将GET当只读保证。

## 离线验证

```bash
node --test scripts/api-client.test.js
node --check scripts/api-client.js
```

测试mock授权与网络，不读取真实凭证。原授权脚本校验与业务主机断言用于回归。线上查询验证需单独使用用户原有授权，不将离线测试当线上验收。

唯一源位于 `~/.agents/skills/wxb-assistant/`；各端通过软链挂载，不复制分叉，不修改settings。旧版快照保留在本机workspace，不纳入技能发布包。
