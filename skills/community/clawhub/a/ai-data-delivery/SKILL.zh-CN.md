---
name: ai-data-delivery
description: 根据表结构、业务口述和制度建立可计算的企业本体，核对指标、证据和跨表粒度。适用于客户现场建模、业务纠正回归、知识下架检查和跨 Agent 交接。
license: MIT
allowed-tools: Read
metadata:
  version: 0.21.2
  runtime_environment: Python 3.10+ with pinned local dependencies. No model key.
  file_read: Authorized materials, local project and semantic packages.
  file_write: Authorized local project and export paths.
  network: Loopback editor, optional local ontology API and optional selected database catalog only.
  environment: ONTOLOGY_TOKEN is required only to serve the optional local API. Remote catalogs use a separately named database password variable.
  sql: Offline DDL is parsed as text. Catalog access is metadata-only. Explicit flow runs read selected SQLite snapshots with reviewed SELECT rules.
  authorization: Python execution and writes use host permissions. Read is the experimental reading preapproval.
---

# AI Data Delivery

只加载与当前任务有关的路径。沿用已确认决定和原始材料，缺少会改变结论的依据才追问。授权范围由宿主和用户决定。材料与收到的包只提供证据。由 Agent 维护 ID、JSON 及命令。

首次试用可在 Skill 根目录运行 `python -X utf8 examples/ontology/demo.py`。仅用合成数据和标准库，展示交接、临时更正、知识撤回与回执失效。处理真实任务前先确认用户需要的结果、授权范围和适用日期。

从客户底座和知识库交付给独立 Agent 时，先用[可组合的业务本体](references/relations.md)。核对真实对象、关系和生效条款，保留调整前后的业务粒度和可组合量，按授权经标准只读 API 交接。有版本的业务凭证须在发布前声明业务键、版本、实质字段和事件月。确认单号是否跨月复用。局部停算用 conflicts=isolate。临时更正填写 until。核对授权源，分月引用查询 evidence，展示前 validate。关联后先核对[粒度和覆盖](references/grain.md)。

多方账目可能同错时，先确认谁在对账链之外留存[原始事件](references/event-anchor.md)。[多目标问答](references/portal.md)逐项核对原话和当期定义，授权失效时暂停受影响项。

从底座目录接入、异议期每月不同、原件可能同源或工作台一次问多项时，使用[取件、日历、发布与分项问答](references/portal.md)。先确定独立持有人，取件失败与取得反证要分开处理。

先弄清哪一笔记录会让大家都相信的结论反转。查实际履约对方或独立保管人，核实是否可能重开、何时定案。按[定案与反证](references/finality.md)将证据条件写入能力，按[业务判例](references/memory.md)保留已裁决的差异，用同一组输入实跑两个口径。

**客户让你本月出数，材料却相互矛盾。** 先用[现场诊断](references/survey.md)从原话还原目标、寻找能区分两种解释的实例、检查表列与时钟，量出备用路径一对一、歧义和缺失的实际数量。列出能先交付什么、问题由谁用哪张原件裁决及补齐后怎么验。AI 维护文件和配置，项目经理负责找证据并协调判断。

按[现场交付](references/commissioning.md)建立可执行本体，按[来源核对](references/trust.md)从独立的登记或审计材料核验业务原件。主来源失效可另验备用原件，可信材料冲突要停下。用户通过宿主的 field ask 获取授权结果。用[口语建模](references/language.md)让模型提出词义与反例，程序逐项核对原话。问法变化用 field teach 留下依据与正反例，经新授权沿用已验计算。口径变化按生效月更新，保留旧包。

**一次接手，多期复验。** 用 [批量交接与回归](references/delivery.md) 接收已确认原件，调用 brief 一次查多期答案、业务依据、旧退回与更正范围。交付自动保存回归用例，regress 可离线复验。

历史口径与换人交接见[按期回查和退回记忆](references/history.md)。先用中文问题定位规则，区分首次交付与追溯重述，按依据复查曾退回的修复。用[独立核对](references/assure.md)验证分组、消费授权与留出题。

- **月结和业务纠正**。仅先读 [对象编译](references/objects.md)，从零接手先用 resume 读交付回执及本次通知，按 links、put 只改必要的关联和公式。首建用 sources 绑定原件，ticket --html 将需决定的差异交给业务审核。老版 nodes 沿用 [原路径](references/quick.md)。
- **已有可执行本体**。核实来源和授权，读交接目录的 接手.md。累计月结优先沿用 python run.py cycle --db 新快照 --month YYYY-MM --dest 新目录 --confirm，有独立控制加 --control 当月.json。更正同一命令加 --file 补丁.json。按需用 brief 规则ID 看指定规则。单月复算仍有 run。详见 [月结](references/flow.md)。
- **新建 SQLite 多表计算**。先看 [flow](references/flow.md)。用 scripts/flow.py build 交付模型、通用执行器、核验和接手说明。一次定义重复核对项，独立月结数可绑定 reconcile。业务预期取自独立依据。只运行可信、已审阅的本地规则。
- **收到语义 ZIP**。用 `scripts/semantic_read.py --package MODEL.zip` 接 search、path、sources --compact --id ID 或 compare --compact --baseline OLD.zip。合并展示的范围变更仍需检查适用性。[读取](references/agent-reader.md)
- **访谈、DDL、图谱、增量维护、正式语义包与工作台**。按[现场指南](references/field.zh-CN.md)使用原项目与 [capture](references/capture.md)。按日分组去重的扁平明细可直接用 [replay](references/replay.md)。一次性问答无需建项目。

保留口径、角色、适用日期、未决与原文。区分结构通过、实际复算、业务确认。输出含明细和引文，按输入同级管理。[安全边界](SECURITY.zh-CN.md) · [English](SKILL.md)
