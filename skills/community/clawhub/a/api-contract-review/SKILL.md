---
name: api-contract-review
description: >-
  Review an API's contract as a promise to consumers — detects breaking changes by diffing the before/after surface (removed/renamed fields, type changes, tightened requiredness, status-code changes), and judges design by the repo's OWN precedent (error envelope, naming, pagination, auth placement) with every consistency finding citing the in-repo convention being violated. Covers versioning, idempotency on retryable writes, pagination on collections, and status-code semantics. Use this skill whenever the user says "review this API", "review the endpoint", "API design review", "is this a breaking change", "check backward compatibility", "review the contract", "review this OpenAPI/swagger spec", or "/api-contract-review" — even if they don't name the skill. Distinct from code-review (implementation quality); this reviews the SURFACE consumers depend on.
---

# API Contract Review

Review what a consumer can observe (paths, methods, fields, types, requiredness, status codes, error shapes, headers, ordering, pagination) on any surface whose consumers deploy independently: HTTP, GraphQL, gRPC, webhooks, published events and SDK-facing types. Internal function signatures and the handler's code quality are out of scope.

Two rules license the verdicts. **Breaking** needs a before/after diff of something a consumer can see. **Inconsistent** needs a citation of the in-repo precedent it violates.

## Workflow

1. **Get the before and the after.** The before is `git show HEAD:<path>` for uncommitted work, or `git show $(git merge-base HEAD <base-branch>):<path>` for a branch. If neither has the file (it was renamed, or the spec lives in another repo), ask the user for it and don't reconstruct it; until it arrives, the Breaking section reads "not run: before-state unavailable". A new endpoint has no before, so skip to steps 3 and 4.

   Then identify the consumers: search sibling repos for the route and type names, and ask once if nothing turns up. If they are still unknown, write "unknown external" in the report and say that this raises the cost of any break.

   In a spec-first repo (OpenAPI, proto, SDL), the spec diff is the contract; compare one handler against its spec entry, since drift between them is a finding. In a code-first repo, the routes and serialized types are the contract.

2. **Diff for breaking changes**: an existing valid interaction stops working or changes meaning.
   - Removed or renamed path, method, field, enum value or header; changed type.
   - Requests: a new required field, or stricter validation of input that used to pass.
   - Responses: a field that is removed, newly nullable or sometimes absent. A new enum value also breaks consumers with exhaustive handling, unless the contract documents the enum as open.
   - The same name with new semantics: status code, default, sort order, pagination, error `code`, id format.

   An added response field is safe for tolerant readers only. Look for strict ones in the spec, serializer config and known consumers (`additionalProperties: false`, `FAIL_ON_UNKNOWN_PROPERTIES`, `MissingMemberHandling.Error`, `JsonUnmappedMemberHandling.Disallow`). If consumers are unknown, state the assumption.

3. **Compare with local precedent.** Read at least two sibling endpoints before calling anything inconsistent, then compare the error envelope, naming, route casing, auth placement, pagination style and timestamp format. With fewer than two comparable endpoints there is no precedent; say so and skip these findings. Local consistency outranks general REST doctrine, so a mismatch with doctrine that the siblings share is at most one question. If auth is missing entirely, name [`security-review`](../security-review/SKILL.md) (if installed) as the follow-up.

4. **Check what can't be added later.** These apply even with no consumers yet.
   - Collections paginate from the first release, whatever the expected volume.
   - A retryable write that creates money-adjacent or non-deduplicable resources has an idempotency key or a natural dedup constraint; name which.
   - Status codes carry their standard meaning. A 404 for an authorization denial is fine when it deliberately hides the resource.
   - Errors carry a stable, machine-usable `code`.
   - Responses are explicit types, not serialized ORM entities, and expose no internal ids or fields without an evident consumer.
   - Timestamps state their zone, and money its currency and unit.

5. **Report**, leading with whatever must not merge as it stands. Recommend the repo's existing versioning or deprecation mechanism for a wanted break, and prefer deprecation to deletion. If the repo has none, choosing one is a design decision for the user, not a finding. Zero findings is a valid result. Don't edit code or specs unprompted.

## Output format

```
## Breaking
- <element>: before `<quote>` (<git ref>) → after `<quote>` (<file:line>) — migration: <version bump / additive alternative / deprecation window>

## Design
- <finding> — precedent: <file:line> (or the step 4 invariant it breaks)

## Questions
- <semantics you could not determine from code>

Consumers: <identified, or "unknown external">
Coverage: diffed <surface> against <ref>; not diffed: <what>
```

Tag each verdict `verified` (observed this session), `inferred` (follows from something observed) or `assumed`. Anything not diffed is listed as not diffed, never called safe.
