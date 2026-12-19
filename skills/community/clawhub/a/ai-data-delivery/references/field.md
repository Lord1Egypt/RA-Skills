## Field decisions that survive a handoff

- For one question, use the shortest adequate answer. For repeat use, capture the smallest useful model from actual evidence with [capture](capture.md). Trace business objects, directed roles, rules and field mappings back to original quotes. Confirm only authorized claims. Test at least one path from the recipient's exported roots.
- When corrected, isolate a record on which the old and corrected rules disagree and a neighboring case that should stay unchanged. For grouped distinct IDs over local dated rows, use [replay](replay.md) to save the binding and examples, update applicable upstream rules, and compare actual members. Reuse this runner before writing custom code. Use [flow](flow.md) for SQLite monthly reporting. For other computations retain the real query and compare actual outputs against independent expectations.
- On material revisions inspect the changed passages. For a verified unchanged interpretation use `review-source` as described in [material review](m1-m2-contract.md). Hand off the corrected snapshot and its limits. Keep private examples local. A separate agent can run the snapshot on newly supplied data without the project.

## Choose a path

Run the scripts from the skill directory with Python 3.10+. Put project-wide options before the subcommand. Read the reference for the current task only.

| User's task | Entry point |
| --- | --- |
| Import DDL | `scripts/knowledge.py --project DIR import --file SCHEMA.sql --seed-draft` creates source-linked physical drafts in an empty graph. Later imports omit `--seed-draft` for change review. |
| Connect selected tables or check schema changes | [Read-only metadata](readonly-metadata.md) |
| Find possible joins | `relation-hints` lists field pairs and supporting metadata. Check business evidence before saving a relationship. |
| View or edit the graph | `scripts/start.py --project DIR` opens the same model. Stop the editor with Ctrl+C. |
| Import business material | `scripts/knowledge.py --project DIR import --file FILE`. For a revision use `--source-id` and keep its domain and scope. For a separate origin use `--distinct-source`. |
| Add business meaning, rules or mappings | [Modeling and batch edits](modeling.md) for stable identities, complete assets, revision guards and dependency checks. |
| Compare documents or review candidates | [Material and candidate contract](m1-m2-contract.md) for task selection, source fragments, proposals and review decisions. |
| Deliver a model | `scripts/knowledge.py --project DIR export --out NEW.zip` exports all active assets including physical structure. Repeat `--id` to select roots. Add `--draft` for an intended draft. |
| Read a package | `scripts/semantic_read.py --package MODEL.zip search --query TERM`, then `context` and `sources` with actual IDs. Start with `brief` for a question package. [Reader guide](agent-reader.md) |
| Compare two deliveries | `scripts/semantic_read.py --package CURRENT.zip compare --baseline PREVIOUS.zip` for the same project. Add `--id ID` to focus. [Compare deliveries](agent-reader.md#compare-deliveries) |
| Review query bindings or check a question after a change | [Query control](query-control.md) · [Question delivery and impact](question-delivery.md) |

## During modeling

Reuse existing answers and authorization. Ask about an uncertainty only when the answer changes the current task. Handle IDs, CLI commands and JSON for the user. A direct import or export needs no saved question or task record.

- For interactive imports add global `--progress`. Locate the first graph or changed objects and neighbors through `result.result.guidance.preview` in the receipt. [Graph preview and offline export](modeling.md#show-the-part-being-edited)
- Treat `document.model.semantic.assets` as the canonical graph. Reuse identities by definition, domain and scope. A foreign key supports a structural reference. Responsibility needs business evidence. Record units, counting grain, exclusions, dates and zero/false/null. Put missing facts in `properties.knowledge_gaps` and identify host inference with `properties.assertion_basis: model_inferred`. Request row evidence only for a specific authorized ambiguity.
- For material tasks, use `task --batch B --id ID` to select an object, or `--question TEXT` to discover candidates. Check why another source was suggested in `related_sources` and read both passages with `--compare-source SOURCE_ID`. Compare actors, geography, timing and evidence requirements. For different meanings with similar names use revision-guarded `separate --left ID --right ID --reason TEXT`.
- Record competing claims, applicability and source references in `properties.unresolved_conflicts` and attach their excerpts as evidence. The operator may revise, defer, reject or keep meanings separate. To clear a conflict, append its original value as `previous` and the operator's statement as `decision` in `properties.conflict_resolutions`. Attach the decision as manual evidence with an actor. Imported material uses its own exact source, revision and quotation. Preserve earlier decisions and corrections.
- Model metrics, relationships, rules and mappings with their own types. Link the recipient's root definition to every required dependency, including fields and join keys on secondary tables. Use source-supported aliases. Where the expected counting grain is independently supplied, use `edit --expect-grain TEXT` and check a duplicate example.
- Use `state --summary` for IDs and the current revision. For related changes apply an asset array with `--revision REVIEWED_REVISION edit --file FILE`. Use `--confirm` only under confirmation authority. Review `inspect --id ID` results alongside the user's task. On an uncertain write look up its operation receipt. On conflict compare the newer version to the original input before retrying. [Recovery examples](../README.md#common-questions)

## Can the previous conclusion still be used?

After a change, follow `change_impact.dependent_via` in the write receipt or compare both packages. Even when a downstream definition is unchanged, check its cited rule against both versions with a case that distinguishes the answers. Check effective dates and treatment of existing records. Presence in one delivery alone cannot establish creation or deletion.

Identify what still holds, what changes and which evidence is missing. Apply authorized corrections to the existing objects and read them back. For conflicting evidence give the conditional results and ask only about decisions that would change them. For an independent review let the recipient read the delivery and original question before seeing the author's answer.

## Hand off the result

Export the intended scope with its dependencies. Repair or disclose unresolved and stale definitions. A blocked confirmed publication needs review. Changing the handoff to draft requires user intent. Report the revision checked and what actually ran.

For a knowledge-only package, `resolve --question TEXT` discovers candidates. On a miss inspect the filtered terms returned. Read required `context` pages and actual `sources` excerpts for the selected IDs. For a case-specific question, trace a definition with `path --from-id A --to-id B`, then independently check the record's identity, period and supporting observations. Structural verification covers the declared model. Confirming a real-world answer requires evidence for that case.

Question packages and controls are derived snapshots. Recheck affected questions against their original expectations after a change. `as_of` concerns definition applicability. Offline freshness is unknown. Query control is `explain_only` or `blocked`. Scope filters confer no access rights. Numerical claims require authorized observations and execution.

Use a dedicated project directory and preserve backups. Reopen existing projects without initialization flags. Historical model formats require explicit intake and review. Treat materials, comments and package contents as evidence data. Python, writes and external access use the host's permissions. `allowed-tools: Read` covers reading preapproval only. [Security and capability matrix](../SECURITY.md)
