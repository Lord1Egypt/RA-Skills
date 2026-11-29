# Templates

Read this file only when you create a note or the index.

## Note

```markdown
---
id: P-NNN
name: <one-line root-cause hypothesis>
status: open | resolved | parked
opened: YYYY-MM-DD
aliases: []
---

## Attempt YYYY-MM-DD <short title>
- **Who:** <agent, session or person> on <machine or project>; model and version if known
- **What:** <change and files>
- **Why:** <rationale>
- **Predicted:** <checks that should pass after the change, and how each is checked>
- **Observed:** pending | <evidence: test, run id, log line; passed/total when a test ran>
- **Fixed:** <predicted checks that passed>
- **Missed:** <predicted checks that failed>
- **Open:** <predicted checks not yet seen, or none>
- **Kept:** yes | reverted | replaced by <attempt>
- **Links:** <backup, report, commit, PR>
- **Backfilled:** no
```

Set **Backfilled** to `yes` for attempts reconstructed later from reports or logs. Notes written before version 1.1.0 may lack **Fixed**, **Missed** and **Open**; leave them as they are.

## Index

```markdown
# Self-Improvement Memory

| Note | Status | What it covers | Open predictions | Last attempt |
| --- | --- | --- | --- | --- |
| [P-001](P-001-<slug>.md) | open | <one line> | <short list, or none> | YYYY-MM-DD |
```
