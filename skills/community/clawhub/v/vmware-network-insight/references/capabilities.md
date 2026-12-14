# Network Insight capabilities

0.1.0 beta: **9 read, 0 write** MCP tools. Token sizes are unmeasured; no token savings claim.

| Tool | Read/Write | Purpose | Typical response tokens |
|---|---|---|---|
| `get_network_insight_api_version` | Read | API version; not appliance version | Unmeasured; depends on page and source text |
| `search_network_entities` | Read | Entity references from QL (entity lists only) | Unmeasured; depends on page and source text |
| `list_network_flows` | Read | Flow references in a bounded window | Unmeasured; depends on page and source text |
| `get_network_flow` | Read | Available endpoint/protocol/firewall evidence | Unmeasured; depends on page and source text |
| `list_network_applications` | Read | Saved application references | Unmeasured; depends on page and source text |
| `get_network_application` | Read | Application identity and available counts | Unmeasured; depends on page and source text |
| `get_network_application_flow_summary` | Read | Application group ingress/egress evidence | Unmeasured; depends on page and source text |
| `list_network_problems` | Read | Reported problem references, not inferred health | Unmeasured; depends on page and source text |
| `get_network_problem` | Read | Problem detail; no execution of recommendations | Unmeasured; depends on page and source text |

Authentication and protocol handling: [API contract](api-contract.md). No automatic enrichment/fan-out or full-inventory collection.

Every source text field may be sanitized/truncated to 2000 characters. Use source IDs to retain provenance; this is not lossless compression.
