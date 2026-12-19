# Query Plan Analysis & Monolith Decomposition

## 1. Reading `wg-skills plan --json`
- `fetchCount`: Total subgraph HTTP/gRPC round-trips planned for the operation.
- `entityHops`: Dependent `_entities` or `@requires` fetches that execute sequentially after an upstream fetch.
- `subgraphsTouched`: Distinct subgraphs involved in resolving the selection set.
- **Goal:** Eliminate unnecessary sequential `entityHops` (e.g., jumping to 5 subgraphs just to compute one field).

## 2. Comparing Variants Before Shipping (`plan diff`)
Run a deterministic diff across representative operations before committing a field move:

```sh
wg-skills plan diff --dir ./subgraphs --override orders=./orders-candidate.graphql --ops-dir ./operations --json
```

Look for `"verdict": "improved"` (negative `fetchDelta` or `hopDelta`) and zero `"regressed"` operations.

## 3. Safe Monolith Decomposition Sequence
1. **Virtual split first:** Keep routing traffic to the monolith while carving logical subgraph boundaries and verifying composition locally.
2. **Co-locate hot join fields:** Use `plan diff` to verify that moving a field does not introduce extra entity hops on high-traffic queries.
3. **Staged ownership transfer with `@override`:**
   - Implement the field in the new subgraph with `@override(from: "monolith")`.
   - Verify composition and response parity (`wg-skills diff responses --left ./monolith-resp.json --right ./cosmo-resp.json --json`).
   - Remove the field from the monolith only after traffic cutover is verified.
