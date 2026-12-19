# EDFS Brokers, Message Hooks & Transport Debugging

## 1. Matching `providerId` Across Environments
- Keep identical logical `providerId` values (e.g., `orders-kafka`, `events-nats`) across dev, staging, and prod router configs, varying only broker addresses and credentials via `${ENV_VAR}` placeholders.
- Render each environment's effective config (`wg-skills router config render --base ./base.yaml --overlay ./prod.yaml`) and run `wg-skills edfs validate --schema ./events.graphql --router-config <rendered>` in CI.

## 2. Proprietary Message Formats, Filtering & Auth
- When existing Kafka/NATS topics carry proprietary JSON envelopes, map them into GraphQL entity keys inside a router event hook rather than forcing producers to rewrite existing topics.
- Separate authentication/authorization checks (validating caller identity and claims on subscribe/message delivery) from payload filtering logic so each hook is independently testable.
- Use `websocket` (exact key in Cosmo Router `config.yaml`, not `websockets` or `web_socket`) and configure keep-alive heartbeats and token-expiry reconnection policies for long-lived streams.
