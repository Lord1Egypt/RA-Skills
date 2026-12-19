# Tag-Based Contracts & Safe Deprecation Pruning

## 1. Multi-Audience Contracts
Serve web, mobile, partner, and AI-agent views from a single subgraph set without duplicating graphs:
- Annotate restricted fields with `@tag(name: "internal")` or `@tag(name: "admin")`.
- Verify exclusions offline:
  ```sh
  wg-skills router compose --dir ./subgraphs --tag-exclude internal --tag-exclude admin --out-client-sdl ./agent-contract.graphql --json
  ```
- Inspect `data.excludedFields[]` and verify none of the excluded fields appear in `./agent-contract.graphql`.

## 2. Safe Unused-Field Pruning Loop
1. List all `@deprecated` fields across the graph.
2. Check live operation traffic over the full grace/retention window (watch for retention-window mismatches and rarely-run batch jobs or input-field usage gaps).
3. Remove only fields confirmed at zero traffic, run `wg-skills router compose --dir ./subgraphs --json`, and open a focused removal PR per subgraph.
