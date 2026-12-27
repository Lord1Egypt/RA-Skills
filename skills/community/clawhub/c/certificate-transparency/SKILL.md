---
name: certificate-transparency
description: Look up live TLS certificates with the CTapi.io MCP server. Use when someone asks which valid certificates a hostname has, who issued them, when they expire, which names a certificate covers, or what sits behind a SHA-256 fingerprint.
version: 0.0.3
homepage: https://ctapi.io/mcp
metadata:
  openclaw:
    homepage: https://ctapi.io/mcp
---

# CTapi.io MCP server

Live TLS certificates, inside the conversation you are already having.

[CTapi.io](https://ctapi.io) runs a hosted MCP server over more than 6 billion certificate records from public Certificate Transparency logs. The connector is free.

```
https://mcp.ctapi.io/mcp
```

## Connect

Add the address above as a remote (Streamable HTTP) MCP server. The client opens CTapi.io in the browser; the user signs in and approves the connection once. There is no key to copy.

```json
{
  "mcpServers": {
    "ctapi": {
      "url": "https://mcp.ctapi.io/mcp"
    }
  }
}
```

## Tools

All three tools are read-only.

| Tool | Use it for |
|---|---|
| `lookup_certificates` | The valid certificates of one exact hostname, or the certificate behind a SHA-256 fingerprint |
| `index_status` | How large the index is and when it was last updated |
| `account_quota` | How much of the allowance is left |

## How to use it well

- Pass an exact hostname such as `www.example.com`, or a fingerprint of 64 hex characters.
- To see who issues for a hostname, read the issuer of each row. An issuer the owner does not recognise is worth a closer look.
- To see what else shares a certificate, take the fingerprint from one row and look it up: the answer lists the names on that certificate.
- When a result carries `next_cursor`, call the tool again with that cursor for the next page.
- For the subdomains of a domain, or a keyword across hostnames, use [DomainKits](https://domainkits.com/tools/subdomains), from the same team.

## Example questions

- "Which valid certificates does api.example.com have, and when does the newest one expire?"
- "Which certificate authorities have issued for www.example.com?"
- "What is this fingerprint, and which hostnames share the certificate?"

Everything in the index is public certificate data, for security, brand protection and infrastructure work.

Documentation: [ctapi.io/mcp](https://ctapi.io/mcp) · [Terms](https://ctapi.io/terms) · [Privacy](https://ctapi.io/privacy)
