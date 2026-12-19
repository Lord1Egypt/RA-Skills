# 礼品运营工作流

## 下单总表流程

运营头像选择「管理项目」可准备锁量，不必查看个人资料。「协助运营」另含人员明细和部门权限待办。机器只准备，勿代点。返回 link_holder 时原样私发链接，持有人可免登录核对本笔。否则按页面要求登录。用实际编号和目标替换以下示例。仅在明确要求锁量时创建待办。

```sh
node scripts/gift-mcp.mjs preview_order_lock '{"total":1500}'
```

停止等待。管理员确认后回查待办及锁量快照，再执行最后一行。禁止用当前运营预留余额回填旧项目。下单总表仅供运营，分送改用部门锁量表，不加 --order-total。

```sh
node scripts/gift-mcp.mjs get_operation_status '{"id":"REQUEST_ID"}'
node scripts/gift-mcp.mjs get_team_progress '{"basis":"locked"}'
node scripts/gift-mcp.mjs report --project PROJECT_ID --basis locked --order-total 1500 --out order.pdf
```

- preview_reserve 传 reserve 目标预留份数，不锁量。锁量后改用调拨。
- preview_project_draft 传 projectId、name、year、occasion。只复制投票目录，生成未发布草稿。核对项目设置，新项目另接入，不沿用原授权。
- preview_stage 传 operations.nextStages 内的 stage，进入 intent 另传带时区的未来 intentDeadlineAt，提示员工默认入口可能变化。进入锁量用专用待办。
- 组织架构（部门上下级、部门负责人、人员归属）只能由运营在运营中心「部门与人员」调整：导入通讯录时有核对页，可改负责人、拖动部门和人员。AI 只读，不修改组织架构；发现负责人明显不对时提醒运营去核对。
- get_department_roles 查看负责人 leader、直接授权 assignments、生效名单 effective 和异常 inspection。区分缺管理员、缺领导、独立管理无人负责及直接与继承重复。重叠授权只提示，不能擅自删除。组织负责人不会自动获得本期授权。
- 用 find_role_members 传 query（姓名、拼音或首字母），可选 nodeCode、scope（direct 仅直属或 subtree 含下级）及 offset 分页。查找范围不决定授权范围。同名按部门和人员编号核实，有歧义先问。旧服务缺少这些工具时先检查 tools/list，不拆分需要原子确认的操作。
- 单人可用 preview_department_role。多部门、交接或独立管理调用 preview_department_roles，changes 一次 1–100 项。每项传 nodeCode，operation 为 set/remove 时同时传 memberId、role（team_admin 或 team_lead）和 scope（direct 或 subtree）。撤销须与原范围一致。operation 为 independent 或 inherit 时只传 nodeCode 和 operation。独立管理只阻断更上层二级管理员，需保留有效本级管理员。按负责人补齐团队领导时跳过已有生效领导的部门，只对有有效负责人的部门添加 direct。
- 确认前列出各部门生效人员前后变化、独立管理范围和原授权保留情况。未经明确指示不扩大授权或移除原权限。仅由用户人工确认，随后用 get_operation_status 和 get_department_roles 回查，过期或冲突须重新核对。

## 团队使用流程

在员工端点头像进入「AI 接入与授权」，或从「本组需求 → 接入我的 AI」创建团队密钥。本人核对待办，保留完整片段。若启用数量委托，持完整链接者可直接核对该批，助手不得代点或转发。遇到验证提示请让本人操作，验证后核对结果再决定是否提交。每个设备一把，私密设置保存 GIFT_MCP_URL 和 GIFT_MCP_KEY。安装后先确认项目、组织范围和当前阶段。团队端可直接执行以下命令。取数时间、当前总份数、提单人和待核实部门优先，数量阶段不堆叠地址统计。团队领导简报默认省略人员明细。

```sh
node scripts/gift-mcp.mjs get_context '{}'
node scripts/gift-mcp.mjs report --project PROJECT_ID --out 本组进度.html
node scripts/gift-mcp.mjs report --project PROJECT_ID --code DEPT_CODE --people --reference PRIOR_ID --out 本组核对.pdf
```

可选的 Mac/Linux 只读接入使用本机指纹。由本人在可信设备执行 `node scripts/gift-mcp.mjs team-device "$HOME/.gift-team-device"`，仅显示指纹，私密文件禁止放入同步目录和仓库。本人在员工端「登记本机只读申请」逐字核对指纹，确认后可读本项目团队汇总 7 天。绝不登记别人或聊天发来的指纹。客户端设置 GIFT_MCP_URL 和 GIFT_MCP_KEY_FILE（文件绝对路径），不要再设 GIFT_MCP_KEY。该模式适用于随包 CLI 和 stdio，要求客户端允许文件配置。不可读取或打印密钥内容。撤销后重新生成新文件。

## 截止核对和分发

优先使用系统配套报告程序。quantityReview 为真时，PDF、HTML 和 PNG 按部门分组，去掉地址进度，区分有记录零份、无记录和确认无需求。只有明确授权时才加 --people，按接收人权限单独出稿。--reference 只取已获授权的历史项目；只对部门编码和名称均一致的行显示往期完成量。没有明确可比项目就省略此参数。未见记录不等于漏报，按需、仅汇总和不参与的零需求部门不作强制催报。核对反馈 pending / changed / adjust / waiting 分别为未核对、数据变化、需调整、仍待补；verified / none 为数量无误、无需求。核对反馈和锁量相互独立。

## 三阶段取数和临时变更

进度与逐人查询的 `basis` 默认 current，查当前在册归属；locked 只用锁量快照，不含运营预留，不随调拨、增补、取消变化；shipping、pickup 分别按实时有效明细和费用部门列出状态份数。后面三种可能同人跨费用部门，按提单人次而非全公司去重人数，人员姓名和角色按当前资料。没有锁量快照就停止，不能换用实时数据。先确认是否需要个人明细，默认不带。内部总表不要群发。部门 PDF 不等于已发邮件，如需全项目锁量告知，查批次再准备 quantity 模板。

定向催补用 `preview_address_reminder`，可传范围，tone 为 gentle（默认）或 urgent。不确定催谁时先问，不填写范围意味着整个项目。仅给在职且有待补的提单人发本人份数，上海同日已安排收件类通知的跳过。准备后用 draft 原文说明模板，名单与 HTML 版式仅在本人运营中心可见。到期、数据变化或补齐后重查；实际已投递以批次状态为准。

### 临时变更规则

1. 只在告知模式、已锁量、账目平衡时准备。调用 `get_member_orders` 指定唯一 memberName 或 memberId。同名先按部门核对实时逐人清单，不将锁量、邮寄或自提报表的复合行号当员工 ID。核对项目、员工、费用归属、数量、状态、可办动作；多笔候选先问用户认准编号，不接受「随便一条」。
2. `preview_fulfillment_change` 必传 memberId 和 action。取消整单并退回运营预留用 cancel、仅改收件地址用 change_address、邮寄改自提用 switch_to_pickup、自提改邮寄用 switch_to_shipping，四者均只附 demandId 与 version。改址不换收件人或电话；邮寄↔自提在同一事务内原子替换并保留原费用部门，运营预留和锁定总量均不变，自提改邮寄的收寄资料由本人确认时填写。已导出、已发码、已交接或完成的记录转人工核实，绝不自动撤回或覆盖。部分取消或改联系方式仍交原后台办理。
3. 退回本人未用份数 release_pending、增补邮寄 add_shipping、增加自提 add_pickup，只附正整数 quantity（本次份数，不是目标总量）。先消耗待补，差额用运营预留，额度或预算不够就停。取消与退回直接退回运营预留，不按其他人的排队顺序自动发放。不改原采购总量，不自动发货或发码。改址与加寄在运营确认页输入必要资料。
4. 展示「本人待补、运营预留、锁定总量」变更前后和待办编号。提示本人逐笔确认，回查待办、最新上下文与 `get_quota_ledger` 台账。锁定总量 = 有效邮寄 + 自提 + 待补 + 运营预留，以全项目 quota 为准。未落单增补不纳入；余额不平、预览失效、投递不明时停止，不用重复点击解决。

## 统计与展示

以下为 current 口径。每份表格使用同一个取数时点。优先使用 MCP 的 structuredContent，命令行兼容工具直接输出 JSON。报表脚本只接收完整进度快照。分团队加总和逐人数字不平时停止，重新取数或核对口径。不得拼接多个时间的数字凑齐总量。

| 字段 | 解释 |
| --- | --- |
| project、asOf、scope | 项目、取数时间、当前筛选范围。跨期对照分别标注取数时点 |
| teams、members | 当前在册员工按直属团队归属。每人只计一次，含上级的合计不可再次累加。历史数据按当前组织筛选时明确披露 |
| people、submitted、positive | 范围内在册数、有提交记录人数、当前正数人数。个人行的 submitted 为布尔值。三项不等价，不用在册数推断必须提报人数 |
| total | 未取消邮寄 shipping ＋ 自提 pickup ＋ 待补 pending。单位为份，区别于人数或记录数 |
| additional | 尚未落单的待处理增补，单列且不计入 total。零份不能据此推断无需求 |

这份统计反映当前员工组织和有效需求。通知数量可能使用锁量快照，费用按归属部门结算，不能将三者互相替代。没有在册员工的组织节点不在团队清单，不能据此称每个部门已覆盖。

### 固定版式

1. **摘要**　项目 · 负责人或部门 · 阶段 · 上海时间。先给有效需求人数和总份数，再拆分邮寄、自提、待补。另列当前为零和待处理增补。
2. **待核对**　无记录团队建议核实是否有需求。有提交但零份的团队保留单独状态。待补提醒只面向存在待补的团队。即使为零也不臆断离职、无需参与或已明确放弃。
3. **明细**　团队按份数降序，同量按名称排列。个人按组内份数降序，只列有提交、当前正数或待处理增补者。用户明确要求内部核对无记录人员时，使用 `--people --include-unreported`，对有提交的团队也逐人核实；这份内部稿不得全员转发。若同名无法区分，回到授权后台核对。不要在转发稿写用户 ID、收件地址、手机、邮箱或操作链接。
4. **文件**　HTML 支持手机与打印，Markdown 适合复制为表格。CSV 为 UTF-8，按团队或按个人二选一，避免汇总行与个人重复加总。CSV 仅作统计核对。需要图片可直接用 .png 输出，打印用 .pdf。此两种格式需已安装 Playwright 和 Google Chrome，否则对本地 HTML 全页截图，较长名单按团队分页，复核有无截断。不要将内部资料上传到公共在线渲染平台。

### 统一示例

[模拟数据](../assets/example.json) 的结果为 5 人有需求、6 人有记录、共 35 份，含邮寄 21 份、自提 8 份、待补 6 份。另有 2 份增补待处理。三组有记录且当前零份，四组未见记录。

可转发的示例文案为“你好，目前共提报 35 份，其中 6 份待补收件信息。四组暂未见记录，麻烦帮忙核对是否有需求。一组、二组请再跟进待补信息，谢谢！”

实际使用时替换全部示例值。截止时间以 get_context 为准，阶段或时间不允许继续提交时改为联系运营核对。催报文案仅提供给当前操作者，不主动发送。

## 修改、通知和回执

方案一律先明确目标项目、变更前后和副作用。仅在用户要求准备对应实际变更时创建待办。缺少 prepare 时只提供草案。

| 待办 | 工具 | 要核对的内容 |
| --- | --- | --- |
| 调整总量 | `preview_quantity_change` | 需 people 和 prepare。用已确认的 memberId 与目标整数 total。总量 15 份和增加 15 份含义不同。展示原数、目标、差额、待补变化和相关提醒。阶段不允许时停止 |
| 收件截止 | `preview_project_change` | 只传含时区的 finalDeadlineAt。显示原、新上海时间和适用范围。单独变更日期不代表发送通知 |
| 数量及清单确认 | `preview_notice` | noticeKind 为 quantity，核对锁量快照和通知记录 |
| 收件信息截止 | `preview_notice` | noticeKind 为 address_deadline，核对实际截止和当前提报情况 |

通知创建前先用 get_notice_status 核实历史批次。两种模板在运营中心核对题目、各角色样例、去重后收件人、跳过对象和缺失联系人。固定通知可能包含提单人、对应二级管理员与团队领导，不能用来替代未提交人员定向催报。不要将模板的示例人数当作收件人总数。已有批次时只查原记录。

若 confirmation 为 link_holder，按 SKILL.md 提供完整可转交链接，不提示登录。其他待办生成后，告知用户“已准备，待本人确认”，附上摘要、操作编号、有效期和可信运营中心的入口。仅向当前操作者展示入口。管理员自行登录并核对最终数据。参数变动或过期后，重新核对并征得新的操作意图。失败、撤销、拒绝及结果不明均不得当作已完成。

获得批准后，用同一连接的 get_operation_status 和对应查询核验保存结果。邮件按批次号与通知类型回读 recipients、accepted、pending、failed。以“系统记录已发、仍待发送、失败”展示，不能声称已读。未能判定是否已经发出时先对账。已入队或暂未回执都不重复创建待办。

## 组织变动后的历史比较

默认只对编码与名称均一致的部门显示历史。用户确认拆分或合并后，在数量 PDF、HTML、PNG 命令追加 `--reference prior --mapping ./verified.json`。仅从受控本地路径读取 JSON。示例为原甲组已完成的 8 份拆到两个组。

```json
{"from":"prior","to":"home","rows":[
  {"oldCode":"A","oldName":"甲组","code":"B","name":"乙组","completed":5},
  {"oldCode":"A","oldName":"甲组","code":"C","name":"丙组","completed":3}
]}
```

from 和 to 必须对应两期项目 ID。每个涉及的旧部门须分完全部已签收和已领取份数，禁止重复来源目标对和超出本次报告范围的目标。不能按人数猜测比例。资料不齐时去掉映射，保留无法匹配的空缺。不得将内部映射表发给收件人。

## 锁量调拨

preview_quota_transfer 仅给一级管理员的人员加待办权限。每批 1 至 100 笔，一次确认。expectedPool 填本次查询的运营预留。moves 中 from 和 to 填 memberId 或 pool，quantity 是移动份数，expectedFrom 和 expectedTo 均为整批开始前相应人员的 pending 或 pool 的余额。将目标总量换算为与 allocated 的差额。原因不含地址等敏感信息。

例如预留 12，某人原有待补 3，增加 2 时提交以下参数。员工编号按实际结果替换。

```json
{"expectedPool":12,"reason":"按核对结果补充分配","moves":[{"from":"pool","to":"member-id","quantity":2,"expectedFrom":12,"expectedTo":3}]}
```

同一人不能在一批同时转入和转出。相同方向合并，同批不能既回收又分配预留。跨部门转移后续费用归接手人所在部门。余额、人员或阶段变化时重新核对，不自动重提。

## 双仓作业与实物核对

见 [stock.md](stock.md)。

## 费用结算与报销

- 取数：`get_settlement`。部门金额 = 礼盒费用 + 逐单物流（快递、拦截、补寄）+ 其他费用 + 纸箱发票分摊（按寄出＋自提份数）+ 快递发票分摊（按寄出份数）+ 公共费用分摊（按份数）。分摊用最大余数法，各部门合计严格等于总额；与运营中心「费用结算」、财务底稿 CSV、部门结算单和结算邮件是同一份计算。
- 范围：不传筛选为全项目；`departmentName` / `departmentCode` 含下级；`managerName` 取该负责人在本期的授权范围（需 people）。「某管理员全部数据」用 managerName，「某部门全部数据」用 departmentName。
- 就绪：`readiness.ready` 为 false（有需求未补费用部门，或供应商发票费用还不能分摊）时，脚本拒绝输出结算单。先告诉运营缺什么，到运营中心补全。
- 结算单：`report --basis settlement --split 目录 --out 汇总.pdf` 输出一份部门汇总和每个部门一份结算单；加 `--people` 带发放明细（申请人、寄出或自提、收件人、公司、城市、份数、金额）。不含电话和详细地址。
- 分发：每个部门的文件只发给该部门。批量邮件由运营在运营中心「费用结算 → 发送结算邮件」预览并确认：默认发给各费用部门的负责人（本期团队领导 → 组织负责人 → 审批人），一级部门负责人默认不勾选，可选抄送礼品对接人。AI 不代发、不代点确认。
