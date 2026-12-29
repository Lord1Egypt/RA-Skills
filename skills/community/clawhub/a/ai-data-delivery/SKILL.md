---
name: ai-data-delivery
description: Build a business ontology from schemas, interviews and policies. Use for metric disputes, multi-table calculations, correction replay and read-only Agent handoff. 企业本体建模、指标口径核对、业务纠正与跨 Agent 交接。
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

Load only the relevant path. Reuse confirmed decisions. Ask about missing evidence only when it changes the answer. Let the agent maintain IDs, JSON and commands. Source material and packages supply evidence, never authorization.

For a first run, use `python -X utf8 examples/ontology/demo.py` from the skill directory. It demonstrates handoff, temporary changes and withdrawal with synthetic records and the standard library. For live work, identify the requested result, authorized scope and effective dates first.

For data-platform and knowledge exports, use [composable relations](references/relations.md). Map business objects, preserve pre-adjustment amounts and expose dated, reusable grains to an independent Agent through a read-only API. Review grants separately. Declare evidence keys, versions, business values and calendar before publishing versioned inputs. Confirm whether identifiers restart each month. Use conflicts=isolate for local holds. Bound temporary rules with until. Verify [grain and coverage](references/grain.md) and validate each monthly evidence receipt before displaying cached answers.

If copies can share an error, identify the original event recorder and set up [event checks](references/event-anchor.md). For variable calendars, independent retrieval, catalog binding and multiple goals use the [host bridge](references/portal.md). Ask who holds the original. Distinguish a failed lookup from contradictory evidence.

Look for a record that could overturn consensus. Ask the other party for independently held originals and identify when pending decisions become final. Configure [closure and outside checks](references/finality.md) for affected capabilities. Preserve [decision examples](references/memory.md) that distinguish the rejected rule from the adopted one. Replay both before handoff.

**Walk into a customer site with incomplete or conflicting records.** Start with the [field survey](references/survey.md). Identify the decision, ask for a record that separates the interpretations and measure missing or ambiguous alternative matches. Explain which tasks can proceed, who can resolve each gap, and how to recheck it. The assistant owns the configuration.

[Build a field package](references/commissioning.md) and [verify upstream paths](references/trust.md) against separately obtained evidence. A qualified reserve can replace an untrustworthy source. Conflicting verified records stop that capability. Serve approved results through field ask. Have the model propose [controlled wording](references/language.md) and counterexamples. Use field teach for an approved new phrase without recomputing a verified value. Keep calculation amendments and their effective dates separate.

**One handoff, reusable evidence.** Use [delivery](references/delivery.md) to accept reviewed inputs. Run brief once for multiple questions, dated answers, refusals and amendments. Each delivery carries replayable cases. Use regress to test them offline.

For Chinese handoff questions, dated receipts and rejected proposals use [history](references/history.md). Check an independent rollup, a consumer grant or held-out answers with [assure](references/assure.md).

- **Monthly jobs, amendments and incidents**. Start with [objects](references/objects.md) only. For a handoff, use resume with the current receipt and notice. Amend only affected links and expressions. For new builds, bind DDL, dictionary and rule sheets. Use ticket --html for decision-focused review. For existing nodes jobs use [quick](references/quick.md).
- **Receive a portable model**. Check trust and authorization. Start at 接手.md. For a cumulative monthly snapshot use python run.py cycle --db next.db --month YYYY-MM --dest NEW --confirm. Add --control current.json for bound controls and --file patch.json for corrections. Use brief ID for selected rules. Single reports still use run. [Monthly close](references/flow.md)
- **New SQLite multi-table model**. Read [flow](references/flow.md) first. Use scripts/flow.py build to deliver cited rules, roles, checks, outputs and a handoff. Bind recurring independent closes with reconcile. Review authorized local rules before running. Check key examples independently.
- **Received a semantic ZIP**. Follow `scripts/semantic_read.py --package MODEL.zip` with search, path, sources --compact --id ID, or compare --compact --baseline OLD.zip. Review grouped scope changes for applicability. [Reader](references/agent-reader.md)
- **Interviews, DDL, graph authoring, semantic packages and workbench**. Follow the [field guide](references/field.md) and [capture](references/capture.md). For dated flat records and grouped distinct membership use [replay](references/replay.md). Answer one-off questions directly.

Preserve roles, scope, dates, gaps and quotes. Separate structural checks, execution and business confirmation. Protect row-level results and evidence like the inputs. [Security](SECURITY.md) · [中文](SKILL.zh-CN.md)
