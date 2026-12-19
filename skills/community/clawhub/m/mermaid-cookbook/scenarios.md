# Start from what you need to explain

People arrive with a thing to explain, not a diagram type in mind. Enter here.

## How one request travels · 一次请求怎么走完

**Show what happens between the client and the data, in order, with the actors named.**

讲清楚从客户端到数据之间按顺序发生了什么,参与的组件要标出来。

→ `sequenceDiagram` · `graph`

- **One HTTP request, end to end** · 一次 HTTP 请求的完整链路 — What actually happens between "GET /users/42" and the bytes on screen — including the parts outside your code.
- **OAuth 2.0 authorization code flow** · OAuth 2.0 授权码流程 — The flow everyone implements and nobody draws. Six parties, one redirect, two tokens.
- **A streaming RPC** · 流式 RPC — Why streaming looks different on the wire: one call, many messages.
- **How an API gateway routes a request** · API 网关怎么路由一个请求 — Auth, rate limit, routing — in the order the gateway actually does them.

## Authentication and sessions · 认证与会话

**The login flow, the token lifecycle, and what happens on a bad credential.**

登录流程、令牌的生命周期,以及凭据不对时会发生什么。

→ `sequenceDiagram` · `stateDiagram` · `graph`

- **Login and session handling** · 登录与会话处理 — What happens after the user hits "sign in" — including the paths most diagrams forget.
- **Session and token states** · 会话与令牌状态 — Access token, refresh token, and the window where a user is neither signed in nor signed out.
- **OAuth 2.0 authorization code flow** · OAuth 2.0 授权码流程 — The flow everyone implements and nobody draws. Six parties, one redirect, two tokens.
- **Refreshing an access token** · 刷新访问令牌 — The dance that keeps a session alive without the user noticing.
- **Password reset, without the footguns** · 密码重置,别踩坑 — The flow where a token leak becomes an account takeover if you skip a step.

## Order lifecycle · 订单的生命周期

**Every state an order can be in and what moves it — for support and for code.**

订单能处在哪些状态、什么让它迁移 —— 客服和代码都要看。

→ `stateDiagram` · `graph`

- **Order lifecycle** · 订单生命周期 — Every state an order can be in, and what moves it. The picture to paste into a ticket when someone asks "where is my order".
- **Order and payment, with a subgraph per service** · 订单与支付:每个服务一个子图 — How subgraphs read: each box is a service boundary, and the arrows cross between them.
- **A state machine laid out by ELK** · 用 ELK 排的状态机 — The same states and transitions, with the layout engine picking the placement.
- **Placing an order** · 下一个订单 — The commands and events of one order, in the order they happen.

## Database schema · 数据库表结构

**Tables, keys and the relationships between them, next to the migration.**

表、主键、表之间的关系,放在迁移文件旁边。

→ `erDiagram` · `classDiagram`

- **A commerce schema** · 一套电商的表结构 — Tables, keys, and the relationships between them. The picture that goes next to the schema.
- **Multi-tenant schema** · 多租户的表结构 — Tenants on the row, and every table that hangs off a tenant. The picture that keeps a shared-database design honest.
- **Orders, inventory and payment** · 订单、库存与支付 — Three concerns, one transaction. Where the foreign keys live tells you where the coupling is.
- **An event store schema** · 事件存储的表结构 — Append-only data and the projections read from it.
- **A publishing platform** · 一个内容平台 — The content model, with the many-to-many that every publishing site has.

## System architecture · 系统架构

**What the system is made of, at the level your reader can hold in their head.**

系统由什么组成 —— 在你的读者能装进脑子的那个粒度上。

→ `C4Context` · `architecture` · `graph`

- **System context: who uses this and what it talks to** · 系统上下文:谁在用、它跟谁说话 — The zoom level to start at: one box for your system, boxes for everything around it.
- **Container view: the deployable pieces** · 容器视图:可部署的那几块 — Zoom in one level: which processes and stores make up the system, and what talks to what.
- **Deployment view: what runs where** · 部署视图:什么跑在哪里 — Which nodes, which regions, which data stores — the picture for an on-call handover.
- **Services in groups, with icons** · 分组的服务架构,带图标 — The architecture diagram type mermaid added most recently: groups, service icons, and edges between them.
- **Component view: inside one container** · 组件视图:一个容器里面 — Zooming in one level further, into a single deployable unit.
- **Dynamic view: one scenario through the system** · 动态视图:一个场景穿过系统 — Numbered steps through a real interaction, not the static parts.
- **Cloud and on-premise side by side** · 云与本地并排 — A hybrid estate: what runs in the cloud, what stays in the data centre, and how they talk.
- **An event-driven estate** · 一套事件驱动的架构 — Who produces events, who consumes them, and where the contracts live.

## CI/CD and releases · CI/CD 与发布

**What the pipeline does, where it can fail, and when it ships.**

流水线做了什么、会在哪儿挂、什么时候发布。

→ `graph` · `stateDiagram` · `gantt`

- **CI/CD pipeline with a quality gate** · 带质量门的 CI/CD 流水线 — The pipeline everyone has: build, test, gate, deploy — and what happens when the gate fails.
- **CI pipeline states** · CI 流水线状态 — Where a build can be — including flaky, which is the state nobody models but everybody has.
- **Release plan with dependencies** · 带依赖的发布计划 — Work laid on a calendar, with the tasks that block other tasks written as dependencies.
- **Rolling a feature out** · 功能灰度发布 — Who gets the new code, and when do you stop it.

## Incidents and on-call · 事故与值班

**What happened, in order, and who did what — the shape of a postmortem.**

按顺序发生了什么、谁做了什么 —— 复盘的形状。

→ `timeline` · `swimlane` · `stateDiagram`

- **Incident timeline** · 事故时间线 — The format every postmortem uses: when it started, when you noticed, when it ended.
- **Incident response** · 事故响应 — A time-critical process split by role — the diagram that belongs in an on-call runbook.
- **Support ticket lifecycle** · 工单生命周期 — A ticket with escalation, reassignment and a "waiting on customer" state that is easy to forget.
- **A webhook that gets retried** · 会被重试的 webhook — The same event arriving three times, and how to not charge three times.
- **A security hardening plan** · 一轮安全加固 — Findings have to be closed, not just filed. The order matters.
- **Escalating a support ticket** · 工单升级 — A ticket walking up through support tiers, with the timeout that moves it.

## Root cause analysis · 根因分析

**One effect, many candidate causes, grouped by kind.**

一个结果,一堆候选原因,按类别分好。

→ `ishikawa` · `graph`

- **Why is checkout slow?** · 结账为什么慢 — Root cause analysis: categories of causes branching into one effect.
- **Why did the release fail?** · 发布为什么挂了 — One bad outcome, grouped candidate causes.
- **Why customers churn** · 客户为什么流失 — One outcome, grouped candidate causes — the shape of a churn review.

## Roadmap and planning · 路线图与计划

**What is planned, in what order, with the dependencies and the deadline.**

计划做什么、什么顺序、依赖与截止时间是什么。

→ `gantt` · `quadrantChart` · `timeline`

- **Release plan with dependencies** · 带依赖的发布计划 — Work laid on a calendar, with the tasks that block other tasks written as dependencies.
- **A phased migration** · 分阶段的迁移 — How a migration is cut over in slices, with the cutover itself as a milestone.
- **What to build next** · 下一步先做什么 — Impact against effort. The quadrant labels do the arguing for you.
- **Release history** · 发版历史 — One axis, dated events. The shape of a product's life at a glance.
- **A deprecation, end to end** · 一次废弃,从头到尾 — How a feature is announced, migrated and finally removed — the dates people argue about.

## Cross-team process · 跨团队流程

**One process, split by who owns each step, with the handoffs visible.**

一条流程,按负责人分段,交接处看得见。

→ `swimlane` · `graph` · `usecase`

- **Expense approval across three teams** · 跨三个团队的报销审批 — Who does what across a whole process. The handoffs between teams are the whole point.
- **Order and payment, with a subgraph per service** · 订单与支付:每个服务一个子图 — How subgraphs read: each box is a service boundary, and the arrows cross between them.
- **A release across four teams** · 跨四个团队的发布 — Who owns which step of shipping — and where the release actually waits.

## Funnel and conversion · 漏斗与转化

**How many people entered, and where they stopped.**

多少人进来,在哪一步停了。

→ `sankey` · `journey` · `xychart`

- **Signup funnel** · 注册漏斗 — Volume flowing between stages, and where it leaks. The shape of the funnel is the message.
- **Signup journey, with the dip** · 注册旅程,以及那个低谷 — Satisfaction per step. The dip is the point — it says exactly where to fix the product.
- **Signups per week** · 每周注册数 — A trend you would otherwise put in a spreadsheet and paste as an image.

## User experience · 用户体验

**How the experience felt at each step, not just what happened.**

每一步的体验感受,不只是发生了什么。

→ `journey` · `sankey`

- **Signup journey, with the dip** · 注册旅程,以及那个低谷 — Satisfaction per step. The dip is the point — it says exactly where to fix the product.
- **Getting help from support** · 找客服求助 — The support experience as the customer sees it — the handover is usually where the score drops.
- **Signup funnel** · 注册漏斗 — Volume flowing between stages, and where it leaks. The shape of the funnel is the message.
- **Getting a refund** · 拿到退款 — Where trust is lost and regained — the score tells you which step to fix first.
- **The first week of a new job** · 新员工的第一周 — The slowest, most expensive week a company buys — and where it goes wrong.

## Metrics and trends · 指标与趋势

**A number over time, and how it compares to a plan or to another series.**

一个随时间变化的数字,以及它跟计划或另一条系列的关系。

→ `xychart` · `radar-beta`

- **Latency over a day** · 一天的延迟曲线 — A number that moves over time. Bars and lines on one axis so you can see both level and trend.
- **Budget vs actual** · 预算对实际 — Two series on one axis: the gap between them is the whole message.
- **A build, profiled** · 一次构建的画像 — One shape over several axes — where this build is strong and where it is thin.
- **Deployments per week** · 每周发布次数 — A number over time, where the trend is the whole point.
- **Error budget, quarter by quarter** · 错误预算,一个季度一个季度 — Two series on one axis: what you spent, and what you had.

## Breakdown and share · 构成与占比

**How one whole splits into parts — when there are only a few parts.**

一个整体分成几份 —— 类别不多的时候。

→ `pie` · `treemap`

- **Where the traffic comes from** · 流量来自哪里 — One whole, split into a handful of parts. The classic case where a pie is the right answer.
- **An error budget, spent** · 错误预算花掉了多少 — Budget, spent, and what is left — the shape of an SRE conversation.
- **Repository size by directory** · 按目录分的仓库体积 — Hierarchy and magnitude in one picture — where the bulk of the code actually lives.
- **Where the revenue comes from** · 收入从哪来 — One whole, split by who pays. The slide everyone asks for.

## Prioritisation and trade-offs · 取舍与优先级

**Things on two axes, and which quadrant to act on.**

两轴上的东西,以及该在哪个象限下手。

→ `quadrantChart` · `pie`

- **What to build next** · 下一步先做什么 — Impact against effort. The quadrant labels do the arguing for you.
- **Marketing channels: reach vs conversion** · 渠道:触达对转化 — A positioning problem: which channels deserve more budget.
- **Risks worth a week of work** · 值得花一周处理的风险 — Impact against likelihood — the quadrant labels are the decision.

## Profiles and scoring · 画像与评分

**One shape over several axes — strengths and gaps at a glance.**

一条轮廓铺在若干轴上 —— 强项与短板一眼看到。

→ `radar-beta` · `venn-beta`

- **Two teams, five axes** · 两个团队,五根轴 — A profile rather than a ranking. Overlap means "these two teams are alike".
- **What makes a feature worth shipping** · 一个功能凭什么该做 — Three overlapping criteria and the small region where all three meet.
- **How four product areas score** · 四个产品方向的评分 — Four shapes on one frame — the gaps between them are the conversation.

## Protocols and wire formats · 协议与线上格式

**The exact layout of a message, field by field.**

一条报文的精确布局,一个字段一个字段。

→ `packet`

- **TCP header, bit by bit** · TCP 头部,逐比特 — The classic use: a wire format, field by field, with the bit ranges.
- **A custom binary message** · 自定义二进制报文 — Your own protocol: magic bytes, version, length, then a typed payload.
- **UDP header** · UDP 头部 — The smallest transport header there is — eight bytes, four fields.
- **An event pipeline, stage by stage** · 一条事件流水线,一段一段 — The stages of a streaming job, in the order the data moves.
- **IPv4 header** · IPv4 头部 — The other header everyone has seen in a textbook — field by field.

## Language grammar · 语言的文法

**A grammar as a picture, so nobody has to read the spec.**

把文法画出来,谁都不用去读规范。

→ `railroad-ebnf-beta` · `railroad-abnf-beta` · `railroad-peg-beta` · `railroad-beta`

- **A JSON grammar in EBNF** · 用 EBNF 写的 JSON 文法 — The classic use: document a language's syntax so a reader can see it without reading the spec.
- **A URL grammar in ABNF** · 用 ABNF 写的 URL 文法 — The RFC notation variant. Same picture, different grammar on the left.
- **A config grammar in PEG** · 用 PEG 写的配置文法 — Parsing Expression Grammar: ordered choice, repetition, and lookahead — the notation parsers are actually written in.
- **An expression grammar** · 一套表达式文法 — Mermaid's own intermediate representation, where every construct is written out. Full control over the shape.
- **A .env file grammar** · 一份 .env 文件的文法 — Syntax you can hand to someone who will not read the spec.
- **An SMTP reply grammar** · SMTP 应答的文法 — The replies of a protocol, as a picture.
- **A CSS selector grammar** · CSS 选择器的文法 — Ordered choice and lookahead — the notation parsers are actually written in.
- **A log level expression** · 一个日志级别的表达式 — The intermediate representation mermaid uses internally, where every construct is written out.
- **A CSV row grammar** · CSV 一行的文法 — A tiny format, drawn — enough to settle an argument about quoting.
- **A semver grammar** · semver 的文法 — The version string everyone parses — as a picture.
- **An HTTP range header** · HTTP Range 头 — Ranges, offsets and suffixes — the header people get wrong once.

## Requirements and traceability · 需求与追溯

**Which requirement a test covers, and which risk a requirement addresses.**

哪个测试覆盖哪个需求,哪个需求缓解了哪个风险。

→ `requirementDiagram` · `usecase`

- **Requirement traceability** · 需求追溯 — Which requirement a test covers, and which risk it addresses. The picture for a compliance review.
- **Risks a requirement mitigates** · 需求缓解了哪些风险 — The other direction of the same graph: from a risk back to what addresses it.
- **Checkout use cases** · 下单用例 — Actors, the system boundary, and what each actor wants from it.
- **Compliance requirements and their controls** · 合规需求与它的控制措施 — What the auditor asked for, and what satisfies it.

## Product scope · 产品范围

**Who the users are and what they are trying to do.**

用户是谁,以及他们想做什么。

→ `usecase` · `mindmap`

- **Checkout use cases** · 下单用例 — Actors, the system boundary, and what each actor wants from it.
- **Admin console use cases** · 管理后台用例 — A second system boundary in the same picture — comparing what customers and staff can do.
- **A topic broken down** · 把一个主题拆开 — One idea branching into everything you know about it. Notes, brainstorms, syllabus maps.
- **Billing use cases** · 计费用的例 — The money side of the product, with the actor who does each part.
- **Publishing content** · 内容发布的用例 — The publishing flow, with the reader who only ever sees the published side.
- **What the platform team owns** · 平台团队负责什么 — Three responsibilities, and the parts of the job that belong to two of them.

## Code structure · 代码结构

**How the code or the types are organised.**

代码或者类型是怎么组织的。

→ `treeView-beta` · `classDiagram` · `pie`

- **A project tree** · 一棵项目目录树 — File trees, org charts, taxonomies — a nested structure with no edges to cross.
- **A plugin system** · 一套插件系统 — Inheritance and interfaces in one picture — the extension point and the contract it must honour.
- **Codebase by language** · 代码库的语言构成 — The picture that settles the "which language is this repo in" question.
- **Where the dependency weight sits** · 依赖的重量压在哪 — Hierarchy and magnitude together — which package is worth unpicking.
- **A pricing engine** · 一套定价引擎 — The strategy pattern in the wild: one interface, many rules.
- **A dense module graph** · 一张密的模块依赖图 — Where ELK earns its keep: a graph with many crossing edges that dagre lays out badly.
- **Where the slow tests are** · 慢测试在哪儿 — Runtime by directory — the picture that decides which suite to fix first.
- **What a service owns** · 一个服务拥有什么 — A directory-shaped view of ownership — the shape a catalogue page wants.

## Distributed systems · 分布式系统

**What happens across services, including the failure modes.**

跨服务发生了什么,包括那些失败模式。

→ `sequenceDiagram` · `graph`

- **Queue-based async processing** · 基于队列的异步处理 — What the producer does not wait for, and what happens when the consumer fails.
- **Saga: a distributed transaction with compensation** · Saga:带补偿的分布式事务 — Three services, one business operation, and the undo path when the last step fails.
- **A database transaction with row locking** · 带行锁的数据库事务 — Two writers, one row, and what the second one has to wait for. The clearest way to explain a deadlock.
- **Retry, backoff and circuit breaker** · 重试、退避与熔断 — The pattern behind every flaky integration — and the part where a naive retry makes things worse.
- **A webhook that gets retried** · 会被重试的 webhook — The same event arriving three times, and how to not charge three times.

## Data pipelines and ETL · 数据流水线与 ETL

**Where the data comes from, what happens to it, and what to do when it is bad.**

数据从哪来、被怎么处理、坏了该怎么办。

→ `graph` · `sankey` · `C4Context`

- **Nightly ETL with a data quality gate** · 带数据质量门的每夜 ETL — A data pipeline, drawn so that the "what if the data is bad" branch is as visible as the happy path.
- **Where the energy goes** · 能量去哪了 — The same shape for physical quantities — throughput, budget, heat. Always ask: what is the unit?
- **Deployment view: what runs where** · 部署视图:什么跑在哪里 — Which nodes, which regions, which data stores — the picture for an on-call handover.
- **Cache invalidation** · 缓存失效 — The part of every deployment where the old copy is still being served.

## Git and branching · Git 与分支策略

**How the branches move, and when they merge.**

分支怎么走,什么时候合。

→ `gitGraph`

- **Trunk-based with a short-lived feature branch** · 主干开发 + 短生命周期特性分支 — The branch strategy of a repository, drawn. The picture to put in the contributing guide.
- **Release branches cut from main** · 从主干切出的发布分支 — How a release line is maintained alongside trunk. Useful when you support several versions.
- **A hotfix on a release branch** · 在发布分支上打热修 — The branch dance when a fix cannot wait for the next release.

## Boards and workflow · 看板与工作流

**Work items and where they sit.**

工作项,以及它们在哪儿。

→ `kanban` · `gantt`

- **A sprint board** · 一块迭代看板 — Work items across columns. Useful in a README when you want to show the shape of the work, not the numbers.
- **A support triage board** · 一块支持分诊看板 — Incoming issues sorted by urgency rather than by type — the board most support teams actually run.
- **New hire onboarding** · 新人入职计划 — A plan whose audience is a person, not a team — the shape is the message.

## Strategy and decisions · 战略与决策

**Where things sit in a landscape, and which context you are in.**

东西在格局里的位置,以及你处在哪种情境里。

→ `wardley` · `cynefin` · `mindmap`

- **Build or buy, mapped** · 自建还是采购,画在图上 — Evolution on one axis, control on the other. Where you sit says what you should do.
- **Which kind of problem is this?** · 这是哪一类问题 — A decision framework, not a process: known causes get a fix, unclear causes get an experiment.
- **An on-call checklist** · 一份值班清单 — A checklist as a tree — the shape you actually want when you are panicking at 3am.
- **Where our team sits on the map** · 我们团队在图上的位置 — Evolution against control, with you marked. The argument starts here.
- **Which kind of problem is this?** · 这是哪一类问题 — Before you pick a process, work out which context you are in.
- **Build or buy, from the buying side** · 自建还是采购,站在采购这一侧 — The same question as the main example, but from the buying side.
- **Incident or strategy?** · 这是事故还是战略问题 — The same framework applied to a different question.

## AI and agents · AI 与 agent

**How an agent works, which tools it calls, and what it decides.**

agent 怎么工作、调了哪些工具、做了什么判断。

→ `agentflow` · `eventmodeling` · `graph`

- **A review agent and the tools it uses** · 一个代码评审 agent 与它用的工具 — Mermaid's newest diagram type: agents, the tools they call, and the decisions they make.
- **Event modeling: cart to order** · 事件建模:从购物车到订单 — Commands, events and read models as separate lanes — the vocabulary of event-driven design.
- **A research agent** · 一个做调研的 agent — An agent that searches, reads and writes up — the shape most agent tools have.

## Systems and hardware · 系统与硬件

**The parts, in the order a signal or a request moves through them.**

各个部件,以及信号或请求按什么顺序经过它们。

→ `block` · `C4Context`

- **Audio signal chain** · 音频信号链 — Blocks in a row with the signal flowing left to right — a system block diagram.
- **Layered system, one column per layer** · 分层系统,一层一列 — When the layers are the point: columns give each layer its own column, so the vertical flow is obvious.
- **Container view: the deployable pieces** · 容器视图:可部署的那几块 — Zoom in one level: which processes and stores make up the system, and what talks to what.
- **A sensor pipeline** · 一条传感器流水线 — Blocks in a row with the signal moving left to right — the shape of an embedded pipeline.
