# When Mermaid is not enough — x-cmd/draw

Mermaid is one general DSL over one fixed governance structure. That is exactly what you want
most of the time, and exactly what runs out on the scenarios where depth is the point.

draw is a renderer whose data lives in the URL: the same source can be rendered by draw's engine,
and draw adds chart types Mermaid has no type for.

## The same source, two engines

```
https://x-cmd.com/draw/mermaid?m=<urlencoded mermaid source>
```

## Chart types Mermaid does not have

```
https://x-cmd.com/draw?type=calendar&layout=year&start=2026-01-01&ev=2026-01-08;work;Commit
https://x-cmd.com/draw?type=line&labels=Jan,Feb,Mar&values=120,340,780&title=Stars
https://x-cmd.com/draw/echarts?d=<urlencoded ECharts option>
```

## Twelve deep cases, side by side

Same requirement, drawn by both engines, with the difference written down.

### A home network: one router, a switch, and six devices that all hang off it.

一个家庭网络:一台路由器、一个交换机,底下挂着六台设备。

**Mermaid:** Mermaid draws the topology and nothing more. Six edges leave the same box, so they all land on the same point and read as one thick line. There is no way to say "these three are on the 192.168.1.0/24 subnet" — the subnet is the actual content of this diagram, and mermaid has nowhere to put it.

**draw:** Clusters for the two subnets, an edge label per link (PoE, 2.5G), and a routing engine that gives each of the six links its own port instead of stacking them on one point.

**Verdict:** ② mermaid draws the topology; draw draws the network. The subnet boundaries and the per-link details are the content here, and only draw can carry them.

### A CI/CD pipeline running on AWS: source, build, registry, deploy, monitoring.

跑在 AWS 上的 CI/CD 流水线:源码、构建、镜像仓库、发布、监控。

**Mermaid:** Mermaid has no icons, so six AWS services are six identical grey rectangles. The reader cannot tell CodeBuild from ECR without reading the labels — and on a slide the labels are the first thing that gets dropped.

**draw:** Real AWS icons on every node, clusters for the pipeline stages, and labels that say what each edge does (push triggers, pull image).

**Verdict:** ② Same graph, two levels of readability. The icon is not decoration — it is the fastest way to say "this is AWS".

### A multi-tenant database: every table hangs off a tenant, and the tenant boundary has to be visible.

一个多租户数据库:每张表都挂在租户下面,而租户边界必须看得见。

**Mermaid:** Mermaid puts the entities where it likes and draws straight lines between them. With six tables fanning out of one tenant, the lines cross the whole canvas and a relationship ends up pointing at a table two hops away.

**draw:** The ERD engine places tables by their foreign-key relationships, so related tables sit together and unrelated ones do not drift into the middle of the picture.

**Verdict:** ② Both draw the schema. Only draw keeps the fan-out readable, because it places the tables by relationship instead of by guess.

### A Kubernetes cluster on AWS: ingress, control plane, services, and the log store behind them.

AWS 上的 Kubernetes 集群:入口、控制面、若干服务,以及背后的日志存储。

**Mermaid:** Mermaid's architecture diagram is still beta, has no cluster support, and lets the layout engine put the services wherever. For an infrastructure picture whose job is to show the shape of the cluster, that shape is exactly what is missing.

**draw:** The same picture with real AWS icons and an explicit "Cluster" boundary around the parts that live inside it.

**Verdict:** ② Mermaid can express the nodes; only draw expresses the cluster — and on an infrastructure diagram, the cluster is the point.

### A state machine for a pull request: opened, in review, CI green, merged — and reopen.

一个 pull request 的状态机:opened、in review、CI green、merged —— 以及 reopen。

**Mermaid:** Mermaid draws the states and the transitions correctly. What it cannot do is make the main path visually obvious — every state is the same weight, so "the happy path" and "the exception path" look equally important.

**draw:** Decisions get a diamond, terminals get their own shape, and the layout engine keeps the main path straight so the exception branch visibly hangs off it.

**Verdict:** ② Same states, same transitions. draw tells you which path is the main one — that is the difference between a diagram and a picture of a diagram.

### Who can do what: customers, support agents, and the system boundary between them.

谁都能做什么:客户、客服,以及他们之间的系统边界。

**Mermaid:** Mermaid's use-case diagram is beta, and it has no way to say which boundary an actor belongs to. With two actors and three cases, the reader has to guess whether Support is inside or outside the system.

**draw:** A native use-case engine: system boundary, actor placement, and cases clustered inside the boundary they belong to.

**Verdict:** ② Mermaid draws actors and cases. draw draws the boundary — which is the thing a use-case diagram is actually for.

### A long API conversation with branching: retries, fallbacks and an optional step.

一段带分支的长 API 对话:重试、降级,还有一步是可选的。

**Mermaid:** Mermaid renders this well, and it is the strongest diagram type it has. But the result is a picture: to change one message you edit a code block and re-render, and to publish it you paste an image.

**draw:** The same conversation as a URL: branch boxes are first-class, the participants can be ordered by hand, and the whole thing is one link you can put in a ticket.

**Verdict:** ② Here mermaid is the better drawing, and draw is the better artefact. The difference is the carrier, not the picture.

### A product area broken into teams, and each team into the things it owns.

一个产品域拆成几个团队,每个团队再拆成它负责的东西。

**Mermaid:** Mermaid's tree view is a plain tree with no styling, no links between branches, and nowhere to record who owns what. For an org map, the ownership is the content.

**draw:** The same hierarchy as a styled mind map — radial, tree or bubble — with node styling that makes the top level read as top level.

**Verdict:** ② Mermaid has the hierarchy; draw has the emphasis. Same tree, different reading.

### A process where work crosses three teams, and the handoff is the thing worth seeing.

一条跨三个团队的流程,而交接正是值得被看见的那一段。

**Mermaid:** Mermaid gives you the lanes, and that is the whole feature. It cannot route a line so that it stays inside its lane, so a line from Employee to Finance crosses the Manager lane diagonally and the lanes stop reading as lanes.

**draw:** Clusters do the lane work, and the routing engine keeps a line inside its own cluster where it can — the handoff between two lanes is a visible edge, not a diagonal cut.

**Verdict:** ② Mermaid has lanes. draw has lanes that stay lanes.

### A study note: one topic branching into everything you know about it.

一份学习笔记:一个主题分叉出你关于它知道的一切。

**Mermaid:** Mermaid's mind map is one layout with no styling, so a note with eleven branches reads as eleven undifferentiated arms. There is no way to mark which branch you are looking at.

**draw:** Radial, tree and bubble layouts, node styling, and a URL — so the note can be linked, re-rendered and shared as a picture.

**Verdict:** ② Same tree. draw gives it a shape you can read and an address you can send.

### A custom binary message: magic, version, length, then a typed payload.

一条自定义二进制报文:魔数、版本、长度,然后是带类型的载荷。

**Mermaid:** Mermaid draws the bit layout correctly. The limit is downstream of it: a wire format is the one diagram that most needs to live next to the code and change with it.

**draw:** The same source, rendered as a URL you can put in the protocol doc next to the struct definition — and it stays in sync when the struct changes.

**Verdict:** ② The picture is the same. What differs is whether the diagram can live in the document and be regenerated, or whether it is a PNG someone has to remember to update.

### A dense dependency graph where the layout has to keep the lines from crossing.

一张稠密的依赖图,排版得让线不要互相交叉。

**Mermaid:** Mermaid hands the graph to a general-purpose layout engine and takes what it gets. With a dozen mutually dependent nodes the result is legible but the crossings carry no meaning — they are just where the engine ran out of room.

**draw:** A routing engine with a price for each crossing, each shared segment and each detour — so it will go around the canvas rather than cross a line, and it gives every edge its own port.

**Verdict:** ② Mermaid's layout is a black box you cannot tune. draw's is a set of costs you can reason about, and the result is measured: crossings, shared segments, detour ratio.

## The gap list

draw can render the same source for 20 of the 37 types, needs its own parameters for 6, and has no equivalent for 11:

- `flowchart-elk` — not in draw yet: draw has no ELK. It has its own cluster-aware placement, which solves a different problem: not dense graphs, but grouped ones.
- `architecture` — draw has its own endpoint: draw does not read mermaid architecture source. Describe the same system with n=/e=/b= and get clusters, real cloud icons, and edges that route around each other.
- `usecase` — draw has its own endpoint: draw has a native use-case engine: system boundary, actor placement, and case clustering — written with n=/e=, not mermaid source.
- `swimlane` — draw has its own endpoint: draw does not read mermaid swimlane source. Describe the same lanes as clusters with n=/e=/b=, and the routing engine keeps a line inside its lane instead of crossing the whole diagram.
- `agentflow` — draw has its own endpoint: draw has no agent-flow grammar. The same hand-offs become clusters, and cluster routing draws them cleanly.
- `eventmodeling` — draw has its own endpoint: draw has no event-modeling grammar. The same lanes become clusters — a manual translation, not a syntax the two share.
- `treemap` — not in draw yet: draw has no treemap diagram and does not read mermaid treemap source. You can still get a treemap out of draw via the ECharts overlay — but that means writing an ECharts option, not mermaid.
- `venn-beta` — not in draw yet: draw has no Venn diagram yet — a real gap for anyone mapping overlapping scopes.
- `ishikawa` — not in draw yet: draw has no fishbone renderer yet.
- `info` — not in draw yet: draw has no info block; a legend is drawn with the annotation layer instead.
- `treeView-beta` — draw has its own endpoint: draw's mindmap engine draws a tree in several radial layouts, which covers most tree-view needs — but it takes its own syntax, not mermaid source.
- `railroad-beta` — not in draw yet: draw has no railroad renderer. A grammar diagram is a real gap.
- `railroad-ebnf-beta` — not in draw yet: Not in draw yet.
- `railroad-abnf-beta` — not in draw yet: Not in draw yet.
- `railroad-peg-beta` — not in draw yet: Not in draw yet.
- `wardley` — not in draw yet: draw has no Wardley map renderer yet.
- `cynefin` — not in draw yet: draw has no Cynefin renderer yet.
