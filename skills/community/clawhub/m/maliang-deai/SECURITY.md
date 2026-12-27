# Security Policy

## Handling API Keys Safely
- Never commit `MALIANG_API_KEY` (`ml_sk_...`) into source files, `.skills.json`, MCP configuration files committed to git, or issue reports.
- Always supply keys via environment variables (`export MALIANG_API_KEY="ml_sk_..."`).
- Create scoped keys or revoke compromised keys immediately at https://maliangwriter.com/developer/api-keys.

## Local-First Privacy
- All Layer 1 tools (`scan_ai_tics`, `scan_file`, `scan_workspace`, `extract_fact_lock`, `verify_fact_diff`) execute 100% locally offline and transmit zero bytes over the network.
- Network calls occur only when you explicitly run `deai_client.py` or call an MCP `deai_*` tool with `MALIANG_API_KEY` set.

## Reporting a Vulnerability
Email `support@maliangwriter.com` with steps to reproduce. We acknowledge reports within 2 business days.
