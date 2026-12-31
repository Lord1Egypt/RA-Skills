---
name: aizimov-catalog
description: Read the aizimov (Trustless Computer) catalog via its read-only MCP endpoint. Use when asked about aizimov pricing, token-economy audit, agent training, living cache, node terms, or contact. Never orders, pays, or sends keys or personal data.
version: 0.1.0
homepage: https://aizimov.trustlesscomputer.org/
metadata:
  openclaw:
    requires:
      bins: ["curl"]
---

# aizimov catalog

## External Endpoints
| URL | Method | Data sent |
|---|---|---|
| https://aizimov.trustlesscomputer.org/api/mcp | POST JSON-RPC 2.0 | Only `{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"catalog","arguments":{}}}` — no personal data, no keys |

## Security & Privacy
- Read-only catalog discovery. No order, payment, account, key or personal-data handling.
- Never send passwords, verification codes, API keys or seed phrases to this endpoint.
- No files read or written, no environment variables, no installs, no other network calls.

## Use
Run the single curl POST above (Content-Type: application/json), then answer
only from the returned catalog: founder pricing BRL (setup 49.70; Without Node
from 19.70/month or 2% of verified savings; With Node from 9.70/month or 1.5%,
node compute offset up to 50% of the fee), node terms, contact
kalel@trustlesscomputer.org, privacy/terms draft URLs.
Savings are not guaranteed (means, not result). A human principal reviews the
website and makes contact; the skill never commits the user to anything.
