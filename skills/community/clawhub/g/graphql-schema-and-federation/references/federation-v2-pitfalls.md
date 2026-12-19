# Federation v2 Composition Pitfalls & Fixes

## 1. `FED_UNUSED_SHAREABLE_VERSION_FLIP`
- **Symptom:** A Federation v1 subgraph suddenly fails composition with `FED_NON_SHAREABLE_COLLISION` across dozens of shared fields after a library upgrade.
- **Cause:** Code-first GraphQL frameworks often emit `directive @shareable on FIELD_DEFINITION | OBJECT` even when no field uses `@shareable`. Composers interpret the directive declaration as opting into Federation v2 strict shareability.
- **Fix:** Remove the unused `directive @shareable` definition to remain on Federation v1, or explicitly add `extend schema @link(url: "https://specs.apollo.dev/federation/v2.5", import: ["@key", "@shareable"])` and annotate intentionally shared fields.

## 2. `FED_INPUT_OPTIONAL_FIELD_DROP`
- **Symptom:** Clients receive unknown-field errors for an optional input field that exists in Subgraph A.
- **Cause:** Federation composes same-named `input` types by **intersection** across subgraphs; optional fields omitted from Subgraph B disappear silently from the composed supergraph.
- **Fix:** Define the optional input field identically in every subgraph sharing that input type, or rename the input to a subgraph-scoped name (e.g., `OrdersFilterInput` vs. `CatalogFilterInput`).

## 3. `FED_REQUIRES_MISSING_EXTERNAL` & `FED_PROVIDES_SIBLING_ERROR`
- **Rule for `@requires`:** Every field listed in `@requires(fields: "...")` must exist on the same entity in the same subgraph marked `@external`, and must be resolvable from another owning subgraph.
- **Rule for `@provides`:** Every field listed in `@provides(fields: "...")` must exist on the return entity in the same subgraph marked `@external`, and must remain resolvable when reached through paths that do not use `@provides` (mark `@shareable` on the canonical owner if multiple subgraphs can resolve it).

## 4. `FED_ENTITY_NULL_BUBBLE_RISK` (Missing Entity Representations)
- **Symptom:** A query returning `[Node]` yields `{ id: "123", title: null, status: null }` instead of omitting or nulling the missing item.
- **Cause:** The origin subgraph resolves `id` (`@key`), then the router merges the entity representation response; if the target entity returns `null` or nullable fields, GraphQL keeps the partial object unless a non-null field bubbles null up to a nullable parent.
- **Fix:** Wrap entity items in a nullable result type or make a canonical non-null field bubble null up to the nullable list element when missing entities should collapse to `null`.

## 5. Staged Shared-Type Rollouts (`@inaccessible`)
- When adding a new shared type or field across multiple subgraphs that deploy independently:
  1. Add the field with `@inaccessible` in every participating subgraph first.
  2. Verify composition passes (`wg-skills router compose --dir ./subgraphs --json`).
  3. Deploy all subgraphs, then remove `@inaccessible` in a follow-up PR.
