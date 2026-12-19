# CI/CD Pipeline Patterns & Production Execution Config Hygiene

## 1. Canonical Rollout Sequence
1. **PR Check:** Run `wg-skills router compose` + `wg-skills schema check` + `wgc subgraph check` against the target namespace.
2. **Skip Unchanged Schemas:** Gate CI jobs with path filters (`**/*.graphql`, `**/*.gql`) so non-schema PRs do not create unnecessary control-plane load.
3. **Deploy Before Publish:** Roll out the updated subgraph binary first so resolvers support new fields before the router routes traffic to them.
4. **Publish & Verify:** Run `wgc subgraph publish` (or batched publish when updating many subgraphs together) and confirm composition status completes cleanly.

## 2. Guarding Against Dummy Subgraph IDs
- Locally composed router configs embed placeholder IDs (`0` / `dummy`) rather than control-plane UUIDs.
- If a router runs a locally composed config in production, telemetry cannot attribute operations to control-plane subgraphs, causing breaking-change checks to falsely pass on active fields.
- Validate configs with `wg-skills router config validate --file ./config.yaml --json` and confirm zero `ROUTER_DUMMY_SUBGRAPH_IDS` warnings.
