# Local Federated Dev & Multi-Environment Namespaces

## 1. Local Single-Subgraph Substitution
Full-stack developers can test a local subgraph change against the rest of the federated graph without publishing to a shared dev environment:
1. Keep snapshots of sibling subgraph SDLs in `./subgraphs/`.
2. Run local composition with `--override`:
   ```sh
   wg-skills router compose --dir ./subgraphs --override accounts=./local-accounts.graphql --out-sdl ./local-supergraph.graphql --json
   ```
3. Verify client queries and query plans against the overridden graph before pushing a PR.

## 2. Namespace Strategy
- Create dedicated namespaces per lifecycle stage (`dev`, `staging`, `production`) instead of relying on `default`.
- Mirror namespace names cleanly across CI secrets, router tokens, and Helm values.
- Use label matchers (`team=checkout`, `env=staging`) so federated graphs compose subgraphs deterministically without manual registration drift.
