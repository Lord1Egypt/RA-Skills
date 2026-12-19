# Client Codegen, Scalars & Enum Safety

## 1. Codegen Without Live Introspection
When production or staging routers disable introspection (`introspection_enabled: false`):
1. Export the client schema deterministically:
   ```sh
   wg-skills router compose --dir ./subgraphs --out-client-sdl ./schema.client.graphql --json
   ```
2. Point `graphql-codegen` (`codegen.ts`), Relay Compiler, or Apollo Codegen at `./schema.client.graphql` instead of an HTTP URL.
3. For feature-flagged schemas, generate against the target variant override (`--override orders=./orders-beta.graphql`).

## 2. Enum Future-Proofing
- In TypeScript (`@graphql-codegen/typescript`): prefer `enumsAsTypes: true` or handle `default:` fallback cases cleanly.
- In Kotlin/Swift/Java clients: preserve `UNKNOWN__` enum catch-all branches so server-side enum additions never crash older mobile builds.

## 3. Custom Scalar Variable Precision
- Never type a `DateTime`, `Date`, `UUID`, or `JSON` input variable as `String` in a `.graphql` operation.
- Validate both operation syntax and sample variable JSON together with `wg-skills query validate --operation <op> --variables <vars.json> --json`.
