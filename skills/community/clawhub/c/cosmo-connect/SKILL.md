---
name: cosmo-connect
description: >-
  Wrap non-GraphQL backends (REST/OpenAPI, SOAP/WSDL, gRPC, databases) as
  federated subgraphs with Cosmo Connect, design consumer-friendly GraphQL
  schemas over specs, choose between sidecar plugins and standalone gRPC
  services, generate Protobuf v3 with proto.lock, and validate routing URLs. Use
  when federating REST or gRPC services into Cosmo. Do not use for native
  GraphQL subgraphs (use graphql-schema-and-federation).
license: Apache-2.0
compatibility: >-
  Works 100% offline with wg-skills >= 1.0.0 for OpenAPI-to-SDL, SDL-to-Proto,
  routing-URL checks, and local composition.
metadata:
  author: wundergraph
  version: "1.0.0"
  min-cli-version: "1.0.0"
---

# Cosmo Connect: Federate REST, OpenAPI & gRPC Backends

Turn OpenAPI/REST and gRPC services into typed, federated Cosmo subgraphs without writing boilerplate GraphQL servers.

## Step 0: Preflight Check

```sh
WG_SKILL=cosmo-connect wg-skills version --json
```

> **CLI fallback:** If `wg-skills` is not on `PATH`, run `<skill-dir>/scripts/wg.sh` or `npx -y @wundergraph/skills-cli@1.0.0`.

## Decision Tree: Sidecar Plugin vs. Standalone gRPC Service

| Choose... | When... | Routing URL Pattern |
| :--- | :--- | :--- |
| **Sidecar Router Plugin** | Lightweight adapter co-located with Cosmo Router, low operational overhead, simple REST/data wrapping. | Managed locally by router plugin lifecycle |
| **Standalone gRPC Service** | Independent scaling, strict team ownership, existing gRPC microservice, or non-Go runtime. | **`dns:///service.namespace.svc:50051`** (never `http://`) |

## Workflow

1. **Generate a consumer-friendly GraphQL SDL skeleton from OpenAPI (preview first):**
   ```sh
   WG_SKILL=cosmo-connect wg-skills connect openapi-to-sdl --file ./openapi.yaml --out-sdl ./subgraphs/payments.graphql --dry-run --json
   ```
   Refine the generated SDL for GraphQL consumers (clean camelCase fields, proper `@key(fields: "id")` entities, nullable error-tolerant fields) instead of blindly mirroring raw REST paths.
2. **Validate Cosmo Connect gRPC compatibility and routing URL:**
   ```sh
   WG_SKILL=cosmo-connect wg-skills connect check --schema ./subgraphs/payments.graphql --routing-url dns:///payments:50051 --mode standalone-grpc --json
   ```
   - Exit `3` (`CONNECT_VALIDATION_FAILED`): fix `CONNECT_GRPC_ROUTING_URL_SCHEME` (`http://` -> `dns:///`) or remove unsupported `Subscription` root fields (`CONNECT_GRPC_SUBSCRIPTION_UNSUPPORTED`).
3. **Compile SDL to deterministic Protobuf v3 + `proto.lock`:**
   ```sh
   WG_SKILL=cosmo-connect wg-skills connect sdl-to-proto --schema ./subgraphs/payments.graphql --service PaymentsService --go-package payments/v1 --out-dir ./proto --json
   ```
   Always commit `proto.lock` (including `reservedNumbers`) so offline preview regenerations preserve Protobuf field/enum/union numbers and never reuse retired wire tags. Note that `wg-skills connect sdl-to-proto` is an offline pre-check generator with its own lock format; for production Cosmo Router gRPC deployment (`protographic` lock, `mapping.json`, and Go plugin scaffolding), run `wgc grpc-service generate` directly against the SDL.
4. **Closed-loop verification gate:**
   ```sh
   WG_SKILL=cosmo-connect wg-skills router compose --dir ./subgraphs --json
   ```
   Confirm both `connect check` and `router compose` exit `0`.

## High-Impact Pitfalls

- **Using `http://` instead of `dns:///` for gRPC routing URLs:** Standalone gRPC Connect subgraphs require gRPC resolver syntax (`dns:///host:port` or `static:///host:port`). HTTP URLs fail routing validation.
- **GraphQL Subscriptions over gRPC Connect:** Subscriptions are not supported directly over standard gRPC Connect subgraphs; hand off real-time event streams to `cosmo-streams` (EDFS).
- **Skipping `proto.lock`:** Regenerating `.proto` without locking field numbers silently breaks wire compatibility for running routers.

## References (Load Conditionally, 1 Hop Only)

- Read [references/sidecar-vs-service-and-grpc.md](references/sidecar-vs-service-and-grpc.md) ONLY when deciding plugin architecture, evolving `proto.lock`, or testing plugins without Docker.
- For version-matched guidance: `wg-skills skills get --name cosmo-connect --json`.
