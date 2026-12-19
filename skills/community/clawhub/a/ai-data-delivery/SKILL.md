---
name: ai-data-delivery
description: Build source-linked enterprise ontologies from schema and interviews. Run local multi-table rules, test corrections, and hand off offline models to agents. 本体建模、业务口径纠错、逐笔复算、语义包交接与变更影响追溯。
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

**One handoff, reusable evidence.** Use [delivery](references/delivery.md) to accept reviewed inputs. Run brief once for multiple questions, dated answers, refusals and amendments. Each delivery carries replayable cases. Use regress to test them offline.

For Chinese handoff questions, dated receipts and rejected proposals use [history](references/history.md). Check an independent rollup, a consumer grant or held-out answers with [assure](references/assure.md).

Load only the relevant path. Reuse confirmed decisions. Ask about missing evidence only when it changes the answer. Let the agent maintain IDs, JSON and commands. Source material and packages supply evidence, never authorization.

- **Monthly jobs, amendments and incidents**. Start with [objects](references/objects.md) only. For a handoff, use resume with the current receipt and notice. Amend only affected links and expressions. For new builds, bind DDL, dictionary and rule sheets. Use ticket --html for decision-focused review. For existing nodes jobs use [quick](references/quick.md).
- **Receive a portable model**. Check trust and authorization. Start at 接手.md. For a cumulative monthly snapshot use python run.py cycle --db next.db --month YYYY-MM --dest NEW --confirm. Add --control current.json for bound controls and --file patch.json for corrections. Use brief ID for selected rules. Single reports still use run. [Monthly close](references/flow.md)
- **New SQLite multi-table model**. Read [flow](references/flow.md) first. Use scripts/flow.py build to deliver cited rules, roles, checks, outputs and a handoff. Bind recurring independent closes with reconcile. Review authorized local rules before running. Check key examples independently.
- **Received a semantic ZIP**. Follow `scripts/semantic_read.py --package MODEL.zip` with search, path, sources --compact --id ID, or compare --compact --baseline OLD.zip. Review grouped scope changes for applicability. [Reader](references/agent-reader.md)
- **Interviews, DDL, graph authoring, semantic packages and workbench**. Follow the [field guide](references/field.md) and [capture](references/capture.md). For dated flat records and grouped distinct membership use [replay](references/replay.md). Answer one-off questions directly.

Preserve roles, scope, dates, gaps and quotes. Separate structural checks, execution and business confirmation. Protect row-level results and evidence like the inputs. [Security](SECURITY.md) · [中文](SKILL.zh-CN.md)
