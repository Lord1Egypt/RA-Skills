<img align="right" width="104" height="104" alt="AI Data Delivery" src="https://raw.githubusercontent.com/franklinxkk/ai-data-delivery/v0.21.2/docs/images/ai-data-delivery.png">

# AI Data Delivery · 0.21.2

[简体中文](README.zh-CN.md) · [Download](https://github.com/franklinxkk/ai-data-delivery/releases/tag/v0.21.2) · [Changelog](CHANGELOG.md) · [Security](SECURITY.md)

**Give the next Agent the calculation, the evidence and the conditions that make an answer unsafe to reuse.**

AI Data Delivery helps FDEs, project managers and data teams turn schemas, interviews and policies into an executable business ontology. When a rule changes, trace the affected periods and hand off a read-only query interface that works without the original chat.

## Try a handoff

Extract the installer and place the entire `ai-data-delivery` folder in your host’s skills directory. If the host expects `SKILL.md` at the root of a ZIP, choose the file ending in `_community.zip`. Both layouts have the same contents. From the folder containing `SKILL.md`, run this with Python 3.10 or later.

```bash
python -X utf8 examples/ontology/demo.py
```

A team logs 11 hours in each of three months. The regular cap is 8 hours. An exception raises it to 9 for February only. The demo builds, delivers and reopens a model in a temporary directory, then calls its query functions locally with synthetic data. It needs no third-party dependencies, running server or model key.

| Output | Expected result |
| --- | --- |
| `rows` | 11 recorded hours each month, with 8, 9 and 8 credited |
| `citations` | Only February cites both the regular terms and the exception |
| `receipt_after_withdrawal` | Withdrawing the exception blocks reuse of the three-month receipt |
| `still_available` | January and March can still be queried separately at 8 hours each |

Try this request with your Agent.

> Build an ontology from my approved schema, metric notes and two sample records. Identify relationships that still need business confirmation. Recalculate a case where the competing definitions disagree and show which results the next Agent can query.

## Choose a starting point

| What you have | Where to start |
| --- | --- |
| Missing data or conflicting accounts | [Survey the site](references/survey.md) for missing fields, ownership and dates. Check [independent sources](references/trust.md) and distinguish failed retrieval from contradictory evidence. |
| Catalog, business knowledge and approved rows | Define [business relations](references/relations.md), keys and effective dates. Check [grain and coverage](references/grain.md) before exposing a read-only query service. |
| Several teams reporting from one source | Locate the [original event](references/event-anchor.md). Check [finality and counterevidence](references/finality.md) and [commission the approved capabilities](references/commissioning.md). |
| A multi-part workbench question | Check [each goal and grant](references/portal.md). Retain [positive and negative examples](references/language.md) of wording changes. |
| An approved correction or a rejected proposal | Keep a [decision example](references/memory.md), [replay both definitions](references/delivery.md) and compare [historical results](references/history.md) with [independent controls](references/assure.md). |
| A monthly close to hand off | Compile [semantic objects](references/objects.md), inspect [review tickets](references/close.md) and run the [monthly cycle](references/flow.md). See the [earlier node workflow](references/quick.md) or run `python examples/relational/demo.py` for a weighing example. |
| Interviews and DDL | [Capture sources in bulk](references/capture.md), [replay offline](references/replay.md) or follow the import below. |

**Upgrading an existing deployment**　Keep the old runtime and snapshot. Installing this skill does not update standalone deployments. For relations/1 to relations/2, review receipt keys, monthly ID reuse, cutoffs and effective sources. Rebuild, verify, deliver and renew the host grant. [Migration and query examples](references/relations.md)

## Import a schema and read the result

The following tools use the full dependencies. Install the pinned versions once, using the same Python environment from the skill directory. On Windows you can use `py -3` or your virtual environment's Python.

```bash
python -m pip install -r requirements.txt
```

To check the installation, run `python scripts/smoke.py`. It imports synthetic tables, exports a model and compares it with a single-table delivery in a temporary directory. Use the commands below to keep a model you can edit.

Run the example in a fresh project directory. The import reads the supplied synthetic SQL as text and saves physical drafts. The export writes a new ZIP. The third command reads that ZIP in a separate process. These commands run locally without a server or model key.

```bash
python -X utf8 scripts/knowledge.py --project "./work/transport" import --file "examples/semantic-workbench/transport.sql" --seed-draft
python -X utf8 scripts/knowledge.py --project "./work/transport" export --out "./work/transport.zip" --draft
python -X utf8 scripts/semantic_read.py --package "./work/transport.zip" verify
```

In the first receipt, `result.result.seeded.counts` contains `{"dataset": 2, "field": 5, "relation": 1}`. The reader returns the following excerpt.

```json
{"status": "verified", "draft": true, "asset_count": 8, "complete": false}
```

The package passed integrity checks. All eight definitions are drafts. To inspect the vehicle table, search the package:

```bash
python -X utf8 scripts/semantic_read.py --package "./work/transport.zip" search --query vehicle --kind dataset
```

The example returns one match. Use `matches[0].asset.id` with `sources --id ID` to read the original `CREATE TABLE vehicle` passage. It establishes a reference from `vehicle.company_id` to `company.id`. Ownership and maintenance obligations need separate evidence. For a different schema, substitute your DDL path and use terms from its tables. [Reader commands and paging](references/agent-reader.md)

## Add a business definition

Try asking your Agent, “Which company is responsible for vehicle maintenance, and where does the source say so?” Register the bundled synthetic business notes in the **same project**:

```bash
python -X utf8 scripts/knowledge.py --project "./work/transport" import --file "examples/semantic-workbench/transport-v1.txt"
```

The receipt gives `result.result.batch_id`. The Agent can use `task --batch BATCH_ID` to read the passage “企业负责本企业车辆维护。” (“A company maintains its own vehicles.”). Attach the exact excerpt and its source revision to the business relationship, then inspect its dependencies. Keep that role in draft until authorized review. The previously exported ZIP still contains the earlier revision. Export to a new file to hand off the revised model. [Modeling and scoped export](references/modeling.md)

To review visually, run `python -X utf8 scripts/start.py --project "./work/transport"` and open the printed local URL. Click a table to inspect columns, or choose **New object** to create a business object. **Connect** takes the two endpoints in order and shows the direction before saving. **3D connections** opens the graph around a change. Stop the editor with **Ctrl+C**. To share that view offline, run `python scripts/knowledge.py --project "./work/transport" graph-view --out change.html` and review its included quotations before sharing.

## Can we still use the earlier conclusion?

Give the Agent two semantic packages from the same project and ask which metrics depend on a changed deadline. The reader needs neither the original project nor a database.

```bash
python -X utf8 scripts/semantic_read.py --package "current.zip" compare --baseline "previous.zip"
```

Suppose a deadline drops from ten days to five. An exception still says twelve days and cites a two-day extension. The reader flags the changed rule and its dependent exception. The Agent checks the original passages, derives seven days under the new rule, and checks whether it applies to work already in progress. An item missing from one delivery may simply be outside its scope. [Read the comparison](references/agent-reader.md#compare-deliveries)

## Common questions

| What happened? | What to do |
| --- | --- |
| Same filename in different jurisdictions or domains | Select by domain, scope and revision. For an update, omit `--domain` and `--scope` or match the registered values. For a separate origin, remove `--source-id` and `--source-key` and use `--distinct-source`. |
| Installation must work offline | On a connected machine with matching OS, architecture and Python version, run `python -m pip download --only-binary=:all: -r requirements.txt -d wheels`. Transfer the wheels, then run `python -m pip install --no-index --find-links ./wheels -r requirements.txt` at the destination. |
| The authoring CLI returned `argument_error` | Put global options such as `--project`, `--language zh`, `--revision` and `--progress` before the command. Put `--file`, `--seed-draft` or `--out` after their respective command. `--progress` writes stage events to stderr and keeps one JSON receipt on stdout. |
| The model already exists, or the SQL changed | Reopen the same project. Omit `--seed-draft` on subsequent imports and review the changes. For recurring DDL exports use a stable `--source-key` from first import, or use `--source-id` for a registered source. For GBK text use `import --encoding gb18030 --file FILE`. |
| The write result is uncertain, or another edit changed the project | For a retryable write, supply a unique global `--operation-id` up front. After interruption, run `receipt OPERATION_ID` on the same project. For `status: conflict`, use `state --summary` for the revision, read the affected assets in `state`, compare your input and reapply the reconciled edit with its reviewed revision. |
| Export failed | Use an existing destination directory and a new filename. For `details.code: NOT_PUBLISHABLE`, inspect the listed issues and review the relevant definitions and dependencies. Use `--draft` when the recipient requested a draft. |
| A reader search has no matches, or an ID is unknown | Inspect `fallback.candidates` for available terms on a no-match search. For `error.code: UNKNOWN_ID`, search the supplied snapshot and copy an ID from its matches. |

## Other tasks

| Goal | Entry point |
| --- | --- |
| Find possible joins in a schema with few foreign keys | `knowledge.py --project DIR relation-hints` lists field pairs with their metadata. Check business evidence before saving a relationship. |
| Connect selected SQLite, PostgreSQL or MySQL tables | [Read-only catalog setup](references/readonly-metadata.md) |
| Hand off a particular question or check the impact of a change | [Question handoff and impact](references/question-delivery.md) |
| Exchange definitions with Neo4j or ontology-graph-spec | [Offline interchange](references/neo4j-interop.md) |

The host Agent interprets the materials. This tool stores the model and its sources locally. Production queries, enterprise access control and multi-user administration are outside its scope. Keep a backup when upgrading an existing project. The distribution includes the MIT license in `LICENSE.md`. [Architecture](references/architecture.md) · [License in source](https://github.com/franklinxkk/ai-data-delivery/blob/main/LICENSE) · [Skill instructions](SKILL.md) · [Changelog](CHANGELOG.md)
