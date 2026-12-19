# Sidecar Plugins vs. Standalone gRPC Services & `proto.lock`

## 1. Architecture Choice
- **Sidecar Router Plugin:** Best for wrapping internal/external REST APIs when you want zero extra Kubernetes deployments and sub-millisecond loopback transport.
- **Standalone gRPC Service:** Best when teams deploy independently, need horizontal scaling separate from the router, or implement resolvers in Java, TypeScript, Python, or .NET.

## 2. Safe `proto.lock` Evolution
1. Generate initial `service.proto` and `proto.lock` with `wg-skills connect sdl-to-proto`.
2. Commit `proto.lock` to version control alongside the subgraph SDL.
3. Add new fields with fresh field numbers; never reuse a deleted field's Protobuf tag number.
4. Verify routing URL uses `dns:///host:port` (or `static:///host:port`) before publishing the subgraph.
