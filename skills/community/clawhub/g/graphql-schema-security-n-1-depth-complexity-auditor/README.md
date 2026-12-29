# GraphQL Schema Security, N+1 Depth & Complexity Auditor

A zero-dependency, 100% offline security and performance auditor for GraphQL APIs. Detect production introspection leaks, unbounded query nesting depth, unpaginated list fields (N+1/OOM risk), missing complexity or batching caps, unauthenticated sensitive mutations, and missing DataLoader guards (`GQL-001` to `GQL-006`).

## Quick Start

```bash
# 1. Run isolated 5-case self-test suite
python3 app.py self-test

# 2. Scaffold starter GraphQL SDL & server config
python3 app.py init-demo --out ./gql_audit

# 3. Audit schema & config and export Markdown report
python3 app.py audit \
  --schema ./gql_audit/schema.graphql \
  --config ./gql_audit/server_config.json \
  --query ./gql_audit/sample_query.graphql \
  --md ./gql_audit/report.md
```
