# 新能源汽车导购技能

面向中国大陆在售新能源汽车的独立导购技能。每次查询重新核对相关车企官网。见[跨品牌资料与覆盖顺序](references/market-coverage.md)。按家庭人数、指定座位和预算比较车型时，参考[跨品牌多座筛选](references/selection-rules.md#按人数和布局跨品牌筛选)。[查询脚本](scripts/family_seats.py)按厂家配置列和必要费用筛选，指定几种座位数时只保留对应布局，入围车系与座位组合分开统计，待核项另列。选装以同版配置为准，未列价格的项目须再核订单。华境 S、捷途山海 L7 PLUS 另用[分入口核价](scripts/market_seats.py)。七座前两排人数可查[同列座位布局](scripts/review_layout.py)，先确认所问版型在支持范围内。大通 G50 混动用[现行附件和在线配置](scripts/g50_config.py)核标配与可选布局，未列选装净价时只报标配余额。

[大通 G50 混动](scripts/g50_config.py)逐版列出标配及可选布局的总座位数，点名版型每款加一次 `--only 版型全称`。仅核实座位的条目不判断预算。[海狮 06 纯电原厂选装](scripts/review_byd_config.py)逐列比对参数表、图例与订购行。需本机可用的 Chrome、Edge 或 Chromium，无法渲染时保留待核。

[同名客车版型核对](scripts/wuling_passenger.py)按相同表头列读取乘员数、车价和制动配置。标配和可选分开核对。
[全款与分期对账](references/quote-comparison.md)分别列出提车当天和全期支出。两单定金分别计入，已收和待收返款分开，扣款日期冲突时保留明确的收付。报价未确认同配或还款计划冲突时只列已知小计，即使还款合计相同也要比较逐期金额、日期与尾款。

首付不足时先核可行方案。比亚迪分开核对整车列价和单项选装价。可比较多个交车日期，按系统建单日与上市日中较晚的一天试算等待补偿，日期不全时说明限制。宋 Ultra 两种动力分别核对。详见[按车型查证](references/model-routes.md)。

以下为保留的零跑专项资料。

全系指导价和购车入口见[官网购车目录](references/official-buying-catalog.md)。

[官方逐版参数与选配](references/official-trim-specs.md)覆盖 34 个版型列，[纯电补充参数](references/official-ev-specs.md)另覆盖 23 个。

[官方选配器 50 版价格](references/official-order-matrix.md) · [活动细则和金融核对](references/official-offer-terms.md)。

跨车系购车见[全系预算初筛示例](references/catalog-budget-examples.md)。

比较现金与分期见[新手报价对账](references/quote-comparison.md)。

[11 月配置器权益明细](references/november-configurator-offers.md)记录样本组合、截止和试算。

## 使用范围

车型与配置查询、年款与版本比较、差价构成解释、辅助驾驶可用性说明、按预算与补能条件整理候选、含购置税的落地成本估算、试驾与订车核验清单。

## 先查这几张表

| 想知道什么 | 查哪张 |
|---|---|
| 某版本的价格、续航、电池、功率、补能、尺寸、座位 | `references/trim-comparison.md` |
| 贵一万元买到什么、五座六座差在哪、增程比纯电贵多少 | `references/trim-deltas.md` |
| 激光雷达版能不能用某项功能、是否需 OTA | `references/adas-matrix.md` |
| 落地多少钱、购置税怎么算、补贴能不能叠 | `references/purchase-cost.md` |
| 能不能装桩、冬天高速能跑多远 | `references/charging-and-range.md` |
| 一家人怎么试、婴儿车放不放得下 | `references/family-test-drive.md` |
| 质保条款、首保与救援、服务网点、流量与软件、订车交付 | `references/ownership-and-order.md` |
| 新手选车、不知道看哪款 | `references/buyer-intake.md` |

## 其他资料

- 回答规则与工作流程：`SKILL.md`
- 车型叙事（边界、冲突、不能得出的结论）：`references/model-c10.md`、`model-c11.md`、`model-c16.md`、`model-index.md`
- 场景回答骨架与自检：`references/answer-patterns.md`
- 口径术语：`references/glossary.md`
- 来源索引、读取状态与级别：`references/sources.json`
- 引用、级别与冲突处理规则：`references/source-policy.md`
- 逐字段事实记录（261 条，17 个版本）：`references/fact-records.json`

## 资料状态

17 个版本的价格按来源级别标注：**L1** 15 个（官方车型页可复现，且配置库一致）、**L1\*** 2 个（C11 增程，官方页读到过但独立复核未重现；另有一条配置库同值登记，但属间接证据、只到通用入口，**不构成独立复核**——v0.5.1 撤回了“第二来源支持”的说法）。引用 L1\* 时须说明该限制，不得称“官方双向核对”；差异原因未确认，不要替它编技术解释。

46 条来源（去重 45 个 URL），`read_status` 区分本轮实际读取深度：`full-text` 5 条／`partial` 40 条／`blocked` 1 条。**来源条数不等于独立证据数**：只有 5 条读到了可逐字引用的正文，其余只读到部分字段或索引渲染；`evidence_max` 记的是“这份来源最好能到哪一档”，不是“支撑了多少条事实”。汽车之家配置页、官方参数配置页直接抓取都只返回页面框架，正文来自搜索索引渲染，已在对应来源注明。

事实记录同时区分 `status`（值有多确定：confirmed／media／unknown／L1／L1\*／conflict）与 `evidence`（材料是直读、部分读到还是间接：direct／partial／indirect）。**两者不是一回事**；`confirmed` 但有 43 条是 `indirect`（C11 全部参数、C16 轴距），已在逐字段表中如实标注，不计入“已核实”。

未确认字段与来源冲突逐项记录在各车型文档与矩阵中，回答时须如实披露，不得补值。三态严格区分：有／无／**未确认**（未确认不等于没有）。来源矛盾且无法裁决的列为**争议项**，不作加价理由。

`trim-comparison.md` 与 `purchase-cost.md` 的税表由 `fact-records.json`／`scripts/facts.py` 生成，请勿手改；改动资料后必须重新渲染，否则 `facts.py check` 会判失败。

## 发布状态

三种格式分别面向标准技能、WorkBuddy 技能和 WorkBuddy 单专家。最新客户端实测证据见开发仓库的 docs/evidence。

## 已知缺口

1. **C10、C16 的《车主基础服务权益告知书》尚未找到**（当时尝试的同名 PDF 路径返回 404），二者基础质保条款文本属未确认，不得用 C11 数值替代。
2. **C11 告知书无版本号与生效日期**，无法证明为当前最新版。
3. **服务网点列表读不到**（页面由前端脚本渲染，只拿到筛选控件），无法回答“最近的店在哪”。
4. **交付周期、辅助驾驶收费、常规保养价格、保险/上牌/贷款费率**均无公开依据。

这四类问题只能给核验清单与查询入口，不能给条款、地址、时长与费用。

MIT 许可证仅覆盖本项目原创技能指令、资料整理与配置文件；第三方网页、图片、商标和其他权利不在本许可范围内。第三方页面保留原文链接，仅整理必要摘要。对外发布者应复核所采用的第三方资料使用方式。
