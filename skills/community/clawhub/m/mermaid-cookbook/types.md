# The 37 diagram types

Every diagram type Mermaid v12 registers — what it answers, the keyword you type, and a runnable example.

## Data & comparison / 数据与比较

Numbers: share, trend, score, priority.

数字:占比、趋势、评分、优先级。

### `pie` — Pie chart · 饼图

**One whole split into parts. Use it when there are few categories and the share is the point.**

一个整体分成几份。类别不多、而且重点在占比的时候用它。

```mermaid
pie title Where the traffic comes from
  "Search" : 4200
  "Direct" : 3100
  "Social" : 1500
  "Referral" : 900
  "Newsletter" : 400
```

**draw:** same source works — Same pie; draw folds anything past eight slices into "Other", and keeps the numbers in the URL so they can be edited later.

Docs: https://mermaid.js.org/syntax/pie.html

### `xychart` — XY chart · XY 图

**Numbers over time or over a category: bars, lines, and areas on a shared axis.**

随时间或随类目变化的数字:柱、线、面积共用一根轴。

```mermaid
xychart-beta
    title "p99 latency by hour (ms)"
    x-axis [00, 02, 04, 06, 08, 10, 12, 14, 16, 18, 20, 22]
    y-axis "Milliseconds" 0 --> 900
    line [120, 110, 105, 140, 320, 780, 840, 610, 480, 390, 260, 180]
    bar [40, 38, 36, 45, 120, 300, 340, 240, 190, 150, 90, 60]
```

**draw:** same source works — Same source (use the -beta spelling — draw matches the keyword). draw maps it to its bar/line family, which adds axis labels, units and value readouts.

Docs: https://mermaid.js.org/syntax/xyChart.html

### `radar-beta` — Radar chart · 雷达图

**One shape over several axes — a profile. Good for "where are the strengths and the gaps".**

一条轮廓铺在若干轴上 —— 一张画像。适合讲「强在哪、弱在哪」。

```mermaid
radar-beta
  title Team skills
  axis speed["Speed"], stability["Stability"], ecosystem["Ecosystem"], docs["Docs"], dx["DX"]
  curve platform{8, 9, 7, 6, 8}
  curve product{6, 5, 8, 9, 7}
  max 10
  min 0
```

**draw:** same source works — Same polygon; draw adds multi-series overlays and value labels. Its mermaid translator keeps only the first curve, so a two-team radar shows one team on both sides.

Docs: https://mermaid.js.org/syntax/radar.html

### `quadrantChart` — Quadrant chart · 四象限图

**Two axes, four quadrants, items placed in them. For prioritising: impact vs effort, price vs value.**

两根轴、四个象限,东西落在里面。做取舍用:影响力对成本、价格对价值。

```mermaid
quadrantChart
    title Roadmap candidates
    x-axis Low impact --> High impact
    y-axis High effort --> Low effort
    quadrant-1 Do now
    quadrant-2 Plan it
    quadrant-3 Skip
    quadrant-4 Cheap wins
    Vector search: [0.82, 0.22]
    Offline mode: [0.55, 0.35]
    Redesign settings: [0.24, 0.78]
    Export to PDF: [0.30, 0.62]
    Dark mode: [0.35, 0.88]
    Legacy API v1: [0.12, 0.15]
```

**draw:** same source works — Same quadrants; draw lets you colour points and label each one.

Docs: https://mermaid.js.org/syntax/quadrantChart.html

### `treemap` — Treemap · 矩形树图

**Nested rectangles sized by value. Hierarchy and magnitude in one picture.**

大小按数值排的嵌套矩形。一张图里同时看层级与量级。

```mermaid
treemap-beta
"src"
    "render": 420
    "parse": 260
    "client": 180
    "core": 90
"test"
    "unit": 140
    "e2e": 95
"docs": 40
```

**draw:** not in draw — draw has no treemap diagram and does not read mermaid treemap source. You can still get a treemap out of draw via the ECharts overlay — but that means writing an ECharts option, not mermaid.

Docs: https://mermaid.js.org/syntax/treemap.html

### `venn-beta` — Venn diagram · 韦恩图

**Overlapping sets and what falls in each overlap.**

集合交叠,以及每一块交集里是什么。

```mermaid
venn-beta
  title What makes a good feature
  set Desirable
  set Feasible
  set Viable
  union Desirable,Feasible["Buildable"]
  union Feasible,Viable["Sustainable"]
  union Desirable,Viable["Marketable"]
  union Desirable,Feasible,Viable["Ship it"]
```

**draw:** not in draw — draw has no Venn diagram yet — a real gap for anyone mapping overlapping scopes.

Docs: https://mermaid.js.org/syntax/venn.html

### `ishikawa` — Fishbone diagram · 鱼骨图

**Root cause analysis: branches of causes leading to one effect.**

根因分析:原因分叉指向一个结果。

```mermaid
ishikawa-beta
    Slow checkout
    Code
        N+1 queries in the order summary
        Bundle grew to 1.8 MB
    Data
        Cart table missing an index
        Product catalogue not cached
    Infra
        Database instance undersized
        Connection pool exhausted
    Third party
        Payment provider slow to respond
```

**draw:** not in draw — draw has no fishbone renderer yet.

Docs: https://mermaid.js.org/syntax/ishikawa.html

## Relation & dependency / 关系与依赖

Tables, classes, requirements, flows between things.

表、类、需求,以及事物之间的流向。

### `erDiagram` — ER diagram · ER 图

**Tables and how they relate: one-to-many, many-to-many, and which key holds the link. The truth of a database.**

表与表之间的关系:一对多、多对多、靠哪把键连着。数据库的真相。

```mermaid
erDiagram
  CUSTOMER ||--o{ ORDER : places
  ORDER ||--|{ LINE_ITEM : contains
  PRODUCT ||--o{ LINE_ITEM : "appears in"
  CUSTOMER ||--o{ PAYMENT : makes
  ORDER ||--o| SHIPMENT : "shipped as"

  CUSTOMER {
    uuid id PK
    string email
    string name
    timestamptz created_at
  }
  ORDER {
    uuid id PK
    uuid customer_id FK
    string status
    numeric total
    timestamptz placed_at
  }
  LINE_ITEM {
    uuid id PK
    uuid order_id FK
    uuid product_id FK
    int quantity
    numeric unit_price
  }
  PRODUCT {
    uuid id PK
    string sku
    string title
    numeric price
  }
  PAYMENT {
    uuid id PK
    uuid order_id FK
    string provider_ref
    numeric amount
  }
  SHIPMENT {
    uuid id PK
    uuid order_id FK
    string carrier
    string tracking_no
  }
```

**draw:** same source works — Same source. draw's ERD engine routes relationships by foreign key instead of guessing, and it no longer runs a line around the whole canvas to reach one table.

Docs: https://mermaid.js.org/syntax/entityRelationshipDiagram.html

### `classDiagram` — Class diagram · 类图

**Types, their members, and how they inherit, compose and depend on each other.**

类型、成员,以及它们之间的继承、组合与依赖。

```mermaid
classDiagram
  class Order {
    +UUID id
    +OrderStatus status
    +Money total
    +addLine(item) void
    +confirm() void
    +cancel() void
  }
  class OrderLine {
    +UUID productId
    +int quantity
    +Money unitPrice
  }
  class Customer {
    +UUID id
    +String email
    +String name
  }
  class Money {
    +int minorUnits
    +String currency
    +add(other) Money
  }
  class OrderStatus {
    <<enumeration>>
    DRAFT
    PLACED
    PAID
    SHIPPED
    CANCELLED
  }
  class Payment {
    +String providerRef
    +PaymentState state
  }

  Order "1" *-- "1..*" OrderLine
  Order "1" *-- "1" Money
  Order "1" --> "1" OrderStatus
  Order "0..1" o-- "0..1" Payment
  Customer "1" --> "0..*" Order
```

**draw:** same source works — Same relations; draw separates members into compartments and avoids the edge collisions a dense class graph produces.

Docs: https://mermaid.js.org/syntax/classDiagram.html

### `requirementDiagram` — Requirement diagram · 需求图

**Requirements, and which risk they mitigate, which goal they verify, which test covers them. Traceability in one picture.**

需求,以及它缓解了哪个风险、验证了哪个目标、被哪个测试覆盖。一张图看清追溯关系。

```mermaid
requirementDiagram
  requirement req_login {
    id: 1
    text: The system shall authenticate a returning user.
    risk: medium
    verifymethod: test
  }
  requirement req_lockout {
    id: 2
    text: The system shall lock an account after repeated failures.
    risk: high
    verifymethod: test
  }
  requirement req_audit {
    id: 3
    text: The system shall record every authentication attempt.
    risk: low
    verifymethod: inspection
  }

  element test_login {
    type: simulation
  }
  element test_lockout {
    type: simulation
  }
  element design_audit {
    type: document
  }

  test_login - satisfies -> req_login
  test_lockout - satisfies -> req_lockout
  design_audit - satisfies -> req_audit
  req_lockout - verifies -> req_login
```

**draw:** same source works — Same relations; draw adds URL sharing.

Docs: https://mermaid.js.org/syntax/requirementDiagram.html

### `sankey` — Sankey diagram · 桑基图

**Volume flowing between things, and where it leaks. Where users drop out, where energy goes.**

事物之间流动的量,以及它在哪里漏掉。用户在哪一步流失、能量去哪了。

```mermaid
sankey-beta
  Ads,Visited site,1200
  Search,Visited site,900
  Newsletter,Visited site,300
  Visited site,Signup,620
  Visited site,Bounced,1780
  Signup,Activated,410
  Signup,Never returned,210
  Activated,Paid,120
  Activated,Free tier,290
```

**draw:** same source works — Same ribbons (use the -beta spelling — draw matches the keyword). draw can annotate a flow to explain what it is.

Docs: https://mermaid.js.org/syntax/sankey.html

### `gitGraph` — Git graph · Git 分支图

**Branches, merges and commits over time. The branch strategy of a repository, drawn.**

分支、合并与提交随时间的变化。把一个仓库的分支策略画出来。

```mermaid
gitGraph
  commit id: "initial commit"
  branch develop
  commit id: "add parser"
  checkout main
  commit id: "hotfix release notes"
  merge develop id: "merge develop into main"
  branch feature/login
  commit id: "login screen"
  commit id: "wire the API"
  checkout main
  merge feature/login id: "merge feature"
  checkout develop
  commit id: "docs"
```

**draw:** same source works — Same branches; draw renders it as a URL you can drop into a contributing guide.

Docs: https://mermaid.js.org/syntax/gitgraph.html

### `info` — Info diagram · 信息图

**A plain information panel — mermaid's simplest type, used for a legend or a note inside a diagram.**

一块纯信息面板 —— mermaid 最简单的类型,常用来做图例或图里的说明。

```mermaid
info
showInfo
```

**draw:** not in draw — draw has no info block; a legend is drawn with the annotation layer instead.

### `treeView-beta` — Tree view · 树视图

**A tree of nodes with expandable branches — file trees, org charts, taxonomies.**

一棵可展开的节点树 —— 文件树、组织架构、分类体系。

```mermaid
treeView-beta
├── src/
│   ├── client/
│   │   ├── editor.ts
│   │   └── gallery.ts
│   ├── data/
│   │   ├── diagrams.ts
│   │   └── examples/
│   └── routes/
│       ├── landing.ts
│       └── editor.ts
├── public/
│   └── mermaid/
├── docs/
├── package.json
└── README.md
```

**draw:** draw needs its own parameters — draw's mindmap engine draws a tree in several radial layouts, which covers most tree-view needs — but it takes its own syntax, not mermaid source.

Docs: https://mermaid.js.org/syntax/treeView.html

### `railroad-beta` — Railroad diagram · 铁路图

**Grammar as a picture: sequences, choices and optional parts. For documenting a syntax.**

把语法画出来:顺序、选择、可选部分。用来写语法说明。

```mermaid
railroad-beta
title Expression Grammar

expression = sequence(
    nonterminal("term"),
    zeroOrMore(sequence(
        choice(terminal("+"), terminal("-")),
        nonterminal("term")
    ))
) ;
term = sequence(
    nonterminal("factor"),
    zeroOrMore(sequence(
        choice(terminal("*"), terminal("/")),
        nonterminal("factor")
    ))
) ;
factor = choice(
    nonterminal("number"),
    sequence(terminal("("), nonterminal("expression"), terminal(")"))
) ;
number = oneOrMore(nonterminal("digit")) ;
digit = choice(terminal("0"), terminal("1"), terminal("2"), terminal("3"), terminal("4"), terminal("5"), terminal("6"), terminal("7"), terminal("8"), terminal("9")) ;
```

**draw:** not in draw — draw has no railroad renderer. A grammar diagram is a real gap.

Docs: https://mermaid.js.org/syntax/railroad.html

### `railroad-ebnf-beta` — Railroad diagram (EBNF) · 铁路图(EBNF)

**Railroad diagram generated from an EBNF grammar.**

由 EBNF 文法生成的铁路图。

```mermaid
railroad-ebnf-beta
title "JSON value"

json = value ;
value = object | array | string | number | "true" | "false" | "null" ;
object = "{" member "}" ;
member = string ":" value ;
array = "[" value "]" ;
string = quoted ;
quoted = '"' { char } '"' ;
char = letter | digit | space ;
letter = "a" | "b" | "c" ;
digit = "0" | "1" | "2" ;
number = int ;
int = digit ;
```

**draw:** not in draw — Not in draw yet.

Docs: https://mermaid.js.org/syntax/railroad.html

### `railroad-abnf-beta` — Railroad diagram (ABNF) · 铁路图(ABNF)

**Railroad diagram generated from an ABNF grammar.**

由 ABNF 文法生成的铁路图。

```mermaid
railroad-abnf-beta
title "URL"

url = scheme "://" host path ;
scheme = ALPHA *( ALPHA / DIGIT / "+" / "-" / "." ) ;
host = label *( "." label ) ;
label = 1*( ALPHA / DIGIT / "-" ) ;
path = *( "/" segment ) ;
segment = 1*( pchar ) ;
pchar = ALPHA / DIGIT / "-" / "." / "_" / "~" ;
```

**draw:** not in draw — Not in draw yet.

Docs: https://mermaid.js.org/syntax/railroad.html

### `railroad-peg-beta` — Railroad diagram (PEG) · 铁路图(PEG)

**Railroad diagram generated from a PEG grammar.**

由 PEG 文法生成的铁路图。

```mermaid
railroad-peg-beta
title "Config file"

Config <- Entries ;
Entries <- Entry* ;
Entry <- Key "=" Value NEWLINE ;
Key <- Identifier ;
Value <- String / Number / Boolean ;
Identifier <- Letter ( Letter / Digit )* ;
Letter <- "a" / "b" / "c" / "z" / "_" ;
Digit <- "0" / "1" / "2" / "3" / "9" ;
String <- '"' char* '"' ;
Number <- "-"? Digits ("." Digits)? ;
Digits <- Digit+ ;
Boolean <- "true" / "false" ;
```

**draw:** not in draw — Not in draw yet.

Docs: https://mermaid.js.org/syntax/railroad.html

## Flow & structure / 流程与结构

How things move, who calls whom, and what states exist.

事情怎么流转、谁调用谁、有哪些状态。

### `graph` — Flowchart · 流程图

**Who does what, in what order, with what branch. The default answer when a process has decisions in it.**

谁做什么、什么顺序、哪里分叉。流程里有岔路时的默认选择。

```mermaid
flowchart LR
  commit["Push to main"] --> build["Build & unit test"]
  build --> lint{"Lint & type check"}
  lint -->|pass| integ["Integration tests"]
  lint -->|fail| fix["Open issue on author"]
  integ --> gate{"Coverage & security gate"}
  gate -->|pass| deploy["Deploy to staging"]
  gate -->|fail| fix
  deploy --> smoke["Smoke test in staging"]
  smoke --> prod{"Manual approval"}
  prod -->|yes| release["Release to production"]
  prod -->|no| rollback["Rollback"]
  rollback --> build
```

**draw:** same source works — Same source, different engine: draw places clusters by hand-tuned rules, gives each edge its own port so two lines don't merge into one, routes orthogonally around crossings, and keeps the source in the URL.

Docs: https://mermaid.js.org/syntax/flowchart.html

### `flowchart-elk` — Flowchart (ELK layout) · 流程图(ELK 布局)

**Same flowchart, laid out by the ELK engine — worth trying on dense graphs where dagre produces long detours.**

同一张流程图,换 ELK 引擎排版 —— 图很密、dagre 绕远路时值得一试。

```mermaid
flowchart-elk TD
  a[Ingest] --> b[Normalise]
  b --> c[Enrich]
  c --> d[Validate]
  d --> e[Store]
  e --> f[Serve]
  b -.->|bad row| q[Dead letter]
  c -.->|unknown key| q
  d -.->|schema drift| q
```

**draw:** not in draw — draw has no ELK. It has its own cluster-aware placement, which solves a different problem: not dense graphs, but grouped ones.

Docs: https://mermaid.js.org/syntax/flowchart.html

### `sequenceDiagram` — Sequence diagram · 时序图

**One conversation over time: who asks whom, and in which order. The clearest way to show a protocol or an API call sequence.**

一段时间里的一段对话:谁先问谁、顺序如何。讲协议或接口调用顺序最清楚的一张图。

```mermaid
sequenceDiagram
  autonumber
  participant U as User
  participant B as Browser
  participant A as App
  participant I as IdP
  participant R as Resource API

  U->>B: Open protected page
  B->>A: GET /dashboard
  A-->>B: 302 to IdP with challenge
  B->>I: GET /authorize?client_id&redirect_uri&state
  I-->>B: Login form
  U->>I: Username + password
  I-->>B: 302 to redirect_uri with code & state
  B->>A: GET /callback?code&state
  A->>I: POST /token (code + client_secret)
  I-->>A: access_token + refresh_token
  A-->>B: Set session cookie
  B->>A: GET /dashboard
  A->>R: GET /me (Bearer token)
  R-->>A: User profile
  A-->>B: Render dashboard
```

**draw:** same source works — Same source, but be honest about the trade: draw drops what it cannot draw faithfully (Note, activate, autonumber, link) rather than fake it. What you gain is branch boxes, a URL, and PNG.

Docs: https://mermaid.js.org/syntax/sequenceDiagram.html

### `stateDiagram` — State diagram · 状态图

**The life cycle of one thing: what states it can be in and what moves it between them. For anything with "pending / active / closed" — orders, tickets, accounts.**

一个东西的生命周期:它能处在哪些状态、什么让它在状态之间迁移。凡是有「待处理 / 进行中 / 已关闭」的东西 —— 订单、工单、账号。

```mermaid
stateDiagram-v2
  [*] --> Created
  Created --> Paid: payment captured
  Created --> Cancelled: timeout
  Paid --> Packed: warehouse picks
  Packed --> Shipped: carrier collected
  Shipped --> Delivered: proof of delivery
  Delivered --> Refunded: return approved
  Paid --> Refunded: cancellation
  Cancelled --> [*]
  Refunded --> [*]
  Delivered --> [*]
```

**draw:** same source works — Same source. draw keeps composite states and turns <<fork>>/<<join>> into plain decisions — a fair trade for a URL you can put in a ticket.

Docs: https://mermaid.js.org/syntax/stateDiagram.html

### `C4Context` — C4 diagram · C4 图

**Software architecture at four zoom levels: system context → containers → components → deployment. Built for documentation people actually read.**

四个缩放级别的软件架构:系统上下文 → 容器 → 组件 → 部署。为真的会被人读的文档而设计。

```mermaid
C4Context
  title System Context for E-commerce

  Person(customer, "Customer", "Browses the catalogue and places orders")
  Person(operator, "Support agent", "Handles refunds and complaints")
  System(shop, "E-commerce platform", "Takes orders and takes payment")
  System_Ext(payment, "Payment provider", "Authorises cards")
  System_Ext(email, "Email provider", "Delivers order confirmations")

  Rel(customer, shop, "Buys from", "HTTPS")
  Rel(operator, shop, "Manages orders in", "HTTPS")
  Rel(shop, payment, "Charges the card", "HTTPS")
  Rel(shop, email, "Sends confirmations", "HTTPS")
```

**draw:** same source works — Same source. draw has its own C4 endpoint with n=/e=/b= — group the boxes, and the source lands in a URL.

Docs: https://mermaid.js.org/syntax/c4.html

### `architecture` — Architecture diagram (beta) · 架构图(beta)

**Service architecture with icons and edges between groups. Mermaid's newest diagram type, still marked beta.**

带图标、带分组连线的服务架构图。mermaid 最新加的图种,还标着 beta。

```mermaid
architecture-beta
  group api(cloud)[Edge & API]

  service web(server)[Web app] in api
  service gateway(server)[API gateway] in api
  service auth(server)[Auth service] in api
  service db(database)[Postgres] in api
  service cache(disk)[Redis] in api

  group workers(cloud)[Async workers]

  service mail(server)[Mailer] in workers
  service bill(server)[Billing] in workers

  web:R --> L:gateway
  gateway:R --> L:auth
  gateway:B --> T:db
  gateway:B --> L:cache
  gateway:R --> L:mail
  gateway:R --> L:bill
```

**draw:** draw needs its own parameters — draw does not read mermaid architecture source. Describe the same system with n=/e=/b= and get clusters, real cloud icons, and edges that route around each other.

Docs: https://mermaid.js.org/syntax/architecture.html

### `block` — Block diagram · 块图

**A grid of blocks with ports — like a system block diagram or a signal chain. Shows how parts stack and where signals enter and leave.**

带端口的方块阵列 —— 像系统框图或信号链。讲各部分怎么拼起来、信号从哪进从哪出。

```mermaid
block-beta
  columns 1
  mic(("Microphone")) --> preamp["Pre-amp"] --> filter["Low-pass filter"] --> adc["ADC 24-bit"] --> dsp["DSP"] --> usb[("USB out")]
```

**draw:** same source works — Same source (note the -beta spelling — draw matches the keyword, not the diagram id). One caveat found while writing the examples: draw's block translator does not read mermaid's nested block form (block:ID … end), and it expects every block to be declared exactly once, with the arrows inline.

Docs: https://mermaid.js.org/syntax/block.html

### `packet` — Packet diagram · 数据包图

**The bit layout of a protocol message: field names, widths, and order. For documenting wire formats.**

协议报文的位布局:字段名、位宽、顺序。用来写清楚线上格式。

```mermaid
packet-beta
  title "TCP Header"
  0-15: "Source Port"
  16-31: "Destination Port"
  32-63: "Sequence Number"
  64-95: "Acknowledgment Number"
  96-99: "Data Offset"
  100-105: "Reserved"
  106: "URG"
  107: "ACK"
  108: "PSH"
  109: "RST"
  110: "SYN"
  111: "FIN"
  112-127: "Window"
  128-143: "Checksum"
  144-159: "Urgent Pointer"
  160-191: "(Options and Padding)"
  192-255: "Data (variable length)"
```

**draw:** same source works — Same source, URL-carried.

Docs: https://mermaid.js.org/syntax/packet.html

### `usecase` — Use case diagram · 用例图

**Actors and the things they want to do. The classic requirements picture, still the fastest way to scope a product.**

参与者与他想做的事。经典的求视图,框定产品范围最快的办法。

```mermaid
usecase-beta
  direction LR
  actor Customer("Customer")
  actor Support("Support agent")

  systemBoundary "Storefront"
    Browse("Browse catalogue")
    Checkout("Checkout")
    Track("Track delivery")
    Cancel("Cancel order")
  end

  Customer --> Browse
  Customer --> Checkout
  Customer --> Track
  Customer --> Cancel
  Support --> Track
  Support --> Cancel
  Checkout ..> : include Browse
```

**draw:** draw needs its own parameters — draw has a native use-case engine: system boundary, actor placement, and case clustering — written with n=/e=, not mermaid source.

Docs: https://mermaid.js.org/syntax/usecase.html

### `swimlane` — Swimlane diagram · 泳道图

**A process split into lanes by owner — who does what, across the whole flow. Cross-functional handoffs made visible.**

按负责人分成泳道的流程:整条流程里谁做哪一段。跨部门交接一眼看得见。

```mermaid
swimlane-beta LR
  subgraph Employee
    Submit[Submit expense]
  end
  subgraph Manager
    Review[Review report]
    Approve[Approve]
    Reject[Reject with reason]
  end
  subgraph Finance
    Verify[Verify receipt & policy]
    Pay[Schedule payment]
  end
  Submit --> Review
  Review -->|missing receipt| Reject
  Review -->|ok| Approve
  Approve --> Verify
  Verify -->|over limit| Approve
  Verify -->|ok| Pay
```

**draw:** draw needs its own parameters — draw does not read mermaid swimlane source. Describe the same lanes as clusters with n=/e=/b=, and the routing engine keeps a line inside its lane instead of crossing the whole diagram.

Docs: https://mermaid.js.org/syntax/swimlanes.html

### `agentflow` — Agent flow · Agent 流程

**A multi-agent workflow: which agent hands work to which, with tools attached.**

多 agent 的协作流程:哪个 agent 把活交给哪个,各自挂了哪些工具。

```mermaid
agentflow TB
  flow reviewer["Review Agent"]
    changes["Gather changed files"]@{ shape: input }
    analyse["Analyse the diff"]@{ shape: task }
    lint["run_linter"]@{ shape: tool }
    tests["run_tests"]@{ shape: tool }
    ok["Looks good?"]@{ shape: decision }
    comment["Post review comment"]@{ shape: action }

    changes --> analyse
    analyse --> lint
    analyse --> tests
    lint --> ok
    tests --> ok
    ok -->|yes| comment
    ok -->|no| comment
  end
```

**draw:** draw needs its own parameters — draw has no agent-flow grammar. The same hand-offs become clusters, and cluster routing draws them cleanly.

Docs: https://mermaid.js.org/syntax/agentflow.html

### `eventmodeling` — Event modeling · 事件建模

**Domain events flowing through a system: swimlanes of commands, events and read models.**

领域事件在系统里的流动:命令、事件、读模型各自成道。

```mermaid
eventmodeling
  tf 01 ui CartUI
  tf 02 cmd AddItem { description: string }
  tf 03 evt ItemAdded { description: string }
  tf 04 cmd PlaceOrder { shippingAddress: string }
  tf 05 evt OrderPlaced { orderId: string }
  tf 06 rmo CartView { items: Item }
  tf 07 rmo OrderList { orders: Order }
```

**draw:** draw needs its own parameters — draw has no event-modeling grammar. The same lanes become clusters — a manual translation, not a syntax the two share.

Docs: https://mermaid.js.org/syntax/eventmodeling.html

### `kanban` — Kanban diagram · 看板图

**Work items moving across columns on a board. A picture of a backlog that is actually alive.**

工作项在看板上跨列移动。一张还活着的待办清单。

```mermaid
kanban
  Todo[To do]
    task1[Split the parser]
    task2[Write the migration]
  Doing[In progress]
    task3[Wire the CLI]
  Review[In review]
    task4[Document the flags]
  Done[Done]
    task5[Ship v0.1]
```

**draw:** same source works — Same board; draw adds the URL-carried, embeddable form.

Docs: https://mermaid.js.org/syntax/kanban.html

## Time & rhythm / 时间与节奏

Schedules, roadmaps, and how a person feels along the way.

排期、路线图,以及人在过程中感受。

### `gantt` — Gantt chart · 甘特图

**Work on a timeline: what starts when, what depends on what, where the deadline is. The plan everyone asks for.**

把工作摊在时间轴上:什么时候开始、谁依赖谁、什么时候到期。大家最想要的那张计划图。

```mermaid
gantt
  title Release 2.4
  dateFormat YYYY-MM-DD
  section Design
  Spec approved        :done,    spec,    2026-01-06, 2026-01-17
  Visual design        :active,  design,  2026-01-20, 2026-02-14
  section Build
  API implementation   :          api,     after design, 20d
  UI implementation   :          ui,      after design, 15d
  section Release
  Beta                 :          beta,    after api, 10d
  Public launch       :milestone, launch, after beta, 0d
```

**draw:** same source works — Same source; draw renders a gantt as a URL, so a plan can be embedded in a README and kept current by changing the URL.

Docs: https://mermaid.js.org/syntax/gantt.html

### `timeline` — Timeline · 时间线

**A sequence of dated events, on one axis. History, release notes, incident write-ups.**

一条轴上按时间排开的事件。历史、发版记录、事故复盘。

```mermaid
timeline
  title The road to 1.0
  2023-03 : First commit : CLI only
  2023-09 : Public beta : 40 users
  2024-02 : Plugin system
  2024-08 : Team workspace
  2025-01 : 1.0 released
  2025-09 : Self-hosted edition
  2026-04 : Mermaid edition
```

**draw:** same source works — Same axis; draw adds URL sharing and PNG for slides.

Docs: https://mermaid.js.org/syntax/timeline.html

### `journey` — User journey · 用户旅程

**A path through a product with a satisfaction score at each step. Shows where the experience dips.**

用户走完一条路径,每一步打个满意度分。看得出体验在哪儿塌下去。

```mermaid
journey
  title Signing up for the product
  section Land
    See an ad: 5: Visitor
    Click the link: 4: Visitor
  section Sign up
    Open the form: 3: Visitor
    Type email and password: 2: Visitor
    Verify email: 1: Visitor
    Confirm the code: 2: Visitor
  section First run
    Create the first project: 4: User
    Invite a teammate: 5: User
```

**draw:** same source works — Same chart; draw adds URL sharing.

Docs: https://mermaid.js.org/syntax/userJourney.html

## Thinking & framing / 思考与表达

Maps, strategic landscape, decision frameworks.

知识结构、战略格局、决策框架。

### `mindmap` — Mindmap · 思维导图

**One idea branching into everything related to it. Brainstorms, study notes, structure discovery.**

一个想法分叉出所有相关的东西。头脑风暴、学习笔记、梳理结构。

```mermaid
mindmap
  root((Distributed systems))
    Consistency
      Strong
      Eventual
      Read-your-writes
    Consensus
      Paxos
      Raft
      Byzantine
    Partition tolerance
      CAP
      Quorum
    Failure modes
      Crash
      Byzantine
      Slow
```

**draw:** same source works — Same source; draw's mindmap has radial, tree and capsule layouts, and node styling a plain mermaid mindmap cannot do.

Docs: https://mermaid.js.org/syntax/mindmap.html

### `wardley` — Wardley map · 沃德利地图

**Strategic landscape: evolution on one axis, control on the other, you marked on the map. Where to build vs where to buy.**

战略格局:一根轴是演进,一根轴是控制,你在图上标出自己。自建还是采购,一看便知。

```mermaid
wardley-beta
title Where we should build

anchor Our product [0.86, 0.55]
component Search [0.72, 0.42]
component Recommender [0.62, 0.38]
component Billing [0.80, 0.72]
component Vector store [0.45, 0.80]
component Auth [0.38, 0.62]

Our product -> Search
Our product -> Recommender
Our product -> Billing
Recommender -> Vector store
Our product -> Auth

evolve Vector store 0.91
evolve Auth 0.74
evolve Billing 0.31

note "Billing is a commodity — buy it" [0.62, 0.85]
```

**draw:** not in draw — draw has no Wardley map renderer yet.

Docs: https://mermaid.js.org/syntax/wardley.html

### `cynefin` — Cynefin framework · Cynefin 框架

**Decide by context: complicated, complex, chaotic, obvious. A decision framework, not a process.**

按情境决策:繁杂、复杂、混乱、清晰。是一个决策框架,不是流程。

```mermaid
cynefin-beta
  title Incident response

  complex
    "Investigate root cause"
    "Run a chaos experiment"

  complicated
    "Analyse performance data"
    "Ask the domain expert"

  clear
    "Restart the service"
    "Apply the known fix"

  chaotic
    "Page the on-call immediately"

  confusion
    "Unknown failure mode — stop and think"
```

**draw:** not in draw — draw has no Cynefin renderer yet.

Docs: https://mermaid.js.org/syntax/cynefin.html
