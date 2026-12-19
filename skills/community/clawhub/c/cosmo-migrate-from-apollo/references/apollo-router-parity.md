# Apollo Router Parity & Compatibility Flags

## 1. Top-Level Subgraph Error Message Parity
Clients migrating from Apollo Router often inspect `errors[0].message` expecting the failing subgraph name and HTTP status reason (e.g., `401 Unauthorized`). Configure both sections in Cosmo Router `config.yaml`:

```yaml
subgraph_error_propagation:
  mode: wrapped
  omit_locations: true
apollo_router_compatibility_flags:
  subrequest_http_error:
    enabled: true
apollo_compatibility_flags:
  use_graphql_validation_failed_status:
    enabled: true
```

## 2. Common Migration Discrepancies to Verify Early
- **Custom scalar variables (`String` → `DateTime`):** Run `wg-skills operations validate --ops-dir ./operations --json` to catch operations relying on permissive variable coercion.
- **Invalid error locations (`-1`):** Enable `subgraph_error_propagation.omit_locations: true` if legacy Java/JVM subgraphs emit negative line/column numbers.
- **Rhai scripts & coprocessors:** Map simple header/JWT transformations directly to `headers:` and `authentication:` YAML rules; port custom business logic to a Go router module (`cosmo-router-ops`).
