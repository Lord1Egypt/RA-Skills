# `ccm-igaming-intel` — OpenClaw / ClawHub & Agent Skill

Verified, **read-only remote MCP skill** for CryptoCasinoMedia (`com.cryptocasinomedia/newsroom@1.3.0`).

## Install
```bash
# ClawHub / OpenClaw
npx clawhub@latest install ccm-igaming-intel

# Claude Code / MCP Clients (Streamable HTTP)
claude mcp add --transport http cryptocasinomedia https://cryptocasinomedia.com/api/mcp/
```

## Security Posture
- Remote Streamable HTTP only (`https://cryptocasinomedia.com/api/mcp/`)
- Zero local scripts, zero filesystem access, zero shell execution
- Free zero-auth read-only access for discovery & research
- Official MCP Registry: `com.cryptocasinomedia/newsroom@1.3.0`
