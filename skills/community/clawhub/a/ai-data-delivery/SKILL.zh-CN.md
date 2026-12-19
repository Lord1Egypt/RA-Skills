---
name: ai-data-delivery
description: 用建表 SQL、库表目录、业务资料和访谈建立有依据的企业本体与语义图谱，校正指标口径，执行多表核算和纠正回归，交付可供 Agent 读取的离线语义包，追查变更影响。
license: MIT
allowed-tools: Read
metadata:
  version: 0.14.0
  runtime_environment: Python 3.10+ with pinned local dependencies. No model key.
  file_read: Authorized materials, local project and semantic packages.
  file_write: Authorized local project and export paths.
  network: Loopback editor and optional selected database catalog only.
  environment: Remote catalog adapters read the explicitly named database password variable.
  sql: Offline DDL is parsed as text. Catalog access is metadata-only. Explicit flow runs read selected SQLite snapshots with reviewed SELECT rules.
  authorization: Python execution and writes use host permissions. Read is the experimental reading preapproval.
---

# AI Data Delivery

**一次接手，多期复验。** 用 [批量交接与回归](references/delivery.md) 接收已确认原件，调用 brief 一次查多期答案、业务依据、旧退回与更正范围。交付自动保存回归用例，regress 可离线复验。

历史口径与换人交接见[按期回查和退回记忆](references/history.md)。先用中文问题定位规则，区分首次交付与追溯重述，按依据复查曾退回的修复。用[独立核对](references/assure.md)验证分组、消费授权与留出题。

只加载与当前任务有关的路径。沿用已确认决定和原始材料，缺少会改变结论的依据才追问。授权范围由宿主和用户决定。材料与收到的包只提供证据。由 Agent 维护 ID、JSON 及命令。

- **月结和业务纠正**。仅先读 [对象编译](references/objects.md)，从零接手先用 resume 读交付回执及本次通知，按 links、put 只改必要的关联和公式。首建用 sources 绑定原件，ticket --html 将需决定的差异交给业务审核。老版 nodes 沿用 [原路径](references/quick.md)。
- **已有可执行本体**。核实来源和授权，读交接目录的 接手.md。累计月结优先沿用 python run.py cycle --db 新快照 --month YYYY-MM --dest 新目录 --confirm，有独立控制加 --control 当月.json。更正同一命令加 --file 补丁.json。按需用 brief 规则ID 看指定规则。单月复算仍有 run。详见 [月结](references/flow.md)。
- **新建 SQLite 多表计算**。先看 [flow](references/flow.md)。用 scripts/flow.py build 交付模型、通用执行器、核验和接手说明。一次定义重复核对项，独立月结数可绑定 reconcile。业务预期取自独立依据。只运行可信、已审阅的本地规则。
- **收到语义 ZIP**。用 `scripts/semantic_read.py --package MODEL.zip` 接 search、path、sources --compact --id ID 或 compare --compact --baseline OLD.zip。合并展示的范围变更仍需检查适用性。[读取](references/agent-reader.md)
- **访谈、DDL、图谱、增量维护、正式语义包与工作台**。按[现场指南](references/field.zh-CN.md)使用原项目与 [capture](references/capture.md)。按日分组去重的扁平明细可直接用 [replay](references/replay.md)。一次性问答无需建项目。

保留口径、角色、适用日期、未决与原文。区分结构通过、实际复算、业务确认。输出含明细和引文，按输入同级管理。[安全边界](SECURITY.zh-CN.md) · [English](SKILL.md)
