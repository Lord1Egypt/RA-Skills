# Preview a lower-cost switch

Run these from the application's root with an installed CLI. A skill-only installation uses `node "<skill-dir>/scripts/audit.mjs"` in place of `reduce-ai-costs` for the audit, estimate and save commands.

## Start with the information you have

- **Source only**. Run `reduce-ai-costs`. The comparison per $1,000 assumes the current provider's ordinary, uncached list prices. These are separate scenarios for each model. Never add them together.
- **A model and monthly list spend**. Run `reduce-ai-costs estimate --model gpt-5.4-mini --spend 1000`. This skips the source scan. The range covers all possible mixes of ordinary input and output spend. It uses the lower and higher ratios of Cheaper Inference price to reference price. Exclude cache charges, negotiated rates, media and special pricing. This estimate cannot authorize a switch.
- **A real bill or usage log**. Import [one export](imports.md) covering this application, or use [scoped reads](connect.md) or [local SQLite](sqlite.md). Prefer `current_usd` to list costs. For a project without exports, the [Node recorder](https://github.com/cheaper-inference/reduce-ai-costs/blob/main/docs/tracking-node.md) and [Python recorder](https://github.com/cheaper-inference/reduce-ai-costs/blob/main/docs/tracking-python.md) can collect token counts from normal traffic after explicit installation. A partial log gives sample costs only. Use `--days` for complete, representative days.

## Review the patch

```sh
reduce-ai-costs save --usage ai-usage.jsonl
```

The default preview ranks eligible files by estimated USD saved. No source files change. The tool recomputes pricing and compatibility on every invocation. It requires a matching direct client with lower cost on every associated usage group. It skips unsupported features, price increases, unpriced calls, custom routes and usage that spans files. If the same model appears in several files, supply disjoint route counts with a project-relative `path` in the [normalized usage JSON](usage.md). A single ineligible request can prevent changing a whole client even if its other requests were priced.

Review list prices against your contract, check regions and data requirements, and inspect the proposed changes. Follow [the benchmark guide](benchmark.md) for an optional approved test. No inference runs during the preview.

## Apply one file with permission

```sh
reduce-ai-costs save --usage ai-usage.jsonl --model gpt-5.4-mini --apply
```

Use the exact ID from the preview. Add `--file src/chat.ts` when multiple files qualify for that model. Keep the original root, catalog, data source and period options. Applying requires a named source even when the audit found one automatically. Save any unrelated edits first. A control flag keeps traffic on the original provider by default. The command never sets keys, posts changes or deploys.

Review the diff and test with mock requests. For an approved pilot, use a dedicated `CHEAPER_INFERENCE_API_KEY` and set `CHEAPER_INFERENCE_ENABLED=1` on one worker. This flag covers all patched clients in the process. Unset it and restart to restore the original route. Review [migration details](migrate.md), including how to open a draft PR with the separate migration command.
