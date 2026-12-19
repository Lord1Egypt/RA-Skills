---
name: cosmo-streams
description: >-
  Configure, validate, and debug Event-Driven Federated Subscriptions (EDFS /
  Cosmo Streams) backed by Kafka, NATS, or Redis: author @edfs__* directives,
  verify router events.providers, design resilient entity fields for stale IDs,
  and configure websocket settings. Use when building or debugging GraphQL
  subscriptions on Cosmo. Do not use for gRPC Connect subgraphs (use
  cosmo-connect) or general router tracing/caching (use cosmo-router-ops).
license: Apache-2.0
compatibility: >-
  Works 100% offline with wg-skills >= 1.0.0 for EDFS directive validation,
  provider cross-checks, and router config validation.
metadata:
  author: wundergraph
  version: "1.0.0"
  min-cli-version: "1.0.0"
---

# Cosmo Streams (EDFS): Event-Driven Federated Subscriptions

Connect Kafka, NATS, and Redis event streams directly to federated GraphQL subscriptions with verified provider configuration, resilient entity fields, and valid `websocket` transport settings.

## Step 0: Preflight Check

```sh
WG_SKILL=cosmo-streams wg-skills version --json
```

*(If `wg-skills` is not on `PATH`, run `<skill-dir>/scripts/wg.sh` from the installed skill folder while keeping project paths relative to `--cwd`.)*

## Workflow

1. **Design the EDFS schema per Cosmo EDFS composition rules:**
   - Use broker-specific directives and arguments:
     - **Kafka:** `@edfs__kafkaSubscribe(topics: ["..."], providerId: "...")` / `@edfs__kafkaPublish(topic: "...", providerId: "...")`
     - **NATS:** `@edfs__natsSubscribe(subjects: ["..."], providerId: "...")` / `@edfs__natsPublish(subject: "...", providerId: "...")` / `@edfs__natsRequest(subject: "...", providerId: "...")`
     - **Redis:** `@edfs__redisSubscribe(channels: ["..."], providerId: "...")` / `@edfs__redisPublish(channel: "...", providerId: "...")`
   - Cosmo EDFS requires a **non-null entity return type** on the `Subscription` root field (`Subscription.orderCreated: Order!`). Keep secondary resolved fields on the entity nullable so stale or deleted entity IDs degrade gracefully instead of crashing active streams.
2. **Validate EDFS directives against router `events.providers` across EVERY environment:**
   ```sh
   WG_SKILL=cosmo-streams wg-skills edfs validate --schema ./subgraphs/events.graphql --router-config ./config.yaml --json
   ```
   - Exit `3` (`EDFS_VALIDATION_FAILED`): fix every `EDFS_MISSING_PROVIDER`, `EDFS_UNSUPPORTED_DIRECTIVE`, or `EDFS_MISSING_CHANNEL_ARG` (a missing provider ID in staging or prod breaks router config builds!).
3. **Validate router `websocket` configuration against upstream schema:**
   ```sh
   WG_SKILL=cosmo-streams wg-skills router config validate --file ./config.yaml --json
   ```
   - Ensures the exact `websocket` top-level key is used (not `websockets` or `web_socket`).
4. **Closed-loop verification gate:**
   ```sh
   WG_SKILL=cosmo-streams wg-skills router compose --dir ./subgraphs --json
   ```
   Confirm `edfs validate`, `router config validate`, and `router compose` all exit `0`.

## High-Impact Pitfalls

- **Missing `providerId` in production router config:** Publishing an EDFS schema referencing `providerId: "orders-kafka"` when production's `events.providers.kafka` omits that ID breaks router startup/config reloads. Always validate against each environment's rendered overlay config (`router config render` -> `edfs validate`).
- **Wrong broker argument name or unsupported broker:** Kafka uses `topics`/`topic`, NATS uses `subjects`/`subject`, and Redis uses `channels`/`channel` (SQS is not a Cosmo EDFS router provider).
- **Wrong WebSocket YAML key:** Cosmo Router expects `websocket:` (not `websockets:` or `web_socket:`).
- **Long-lived subscription token expiry:** Plan token refresh or re-authentication hooks for long-lived WebSocket connections and document message-mapping hooks when consuming proprietary broker payloads.

## References (Load Conditionally, 1 Hop Only)

- Read [references/edfs-brokers-and-debugging.md](references/edfs-brokers-and-debugging.md) ONLY when configuring Kafka/NATS/Redis message-mapping hooks, auth/filtering hooks, or WebSocket/SSE transport migration.
- For version-matched guidance: `wg-skills skills get --name cosmo-streams --json`.
