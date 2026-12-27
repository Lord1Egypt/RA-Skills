# 1-prompt setup for phone-cli

Paste the prompt below into Claude Code, Codex, Cursor, OpenClaw, Hermes, or Pi to install `phone-cli`, register its skill, and connect a real iPhone or Android phone.

## Universal setup prompt

```text
Install phone-cli (`npm install -g phone-cli`, or run each command below with `npx -y phone-cli`), register the skill for this client (`phone skill install --agent <claude|codex|cursor|openclaw|hermes|pi> --scope user`, or `phone skill install --target <client-skills-dir>` for another client skill path), run `phone doctor`, and walk me through connecting my iPhone or Android phone using https://github.com/lusor-ai/phone-cli/blob/main/skills/phone/onboarding.md and https://github.com/lusor-ai/phone-cli/blob/main/skills/phone/install.md.
```

Local control requires zero LLM API keys and zero Lusor account. To run device commands on hosted Lusor Cloud iPhones or Cloud Androids, export `LUSOR_API_KEY` from `https://app.lusor.ai` and pass `--cloud`. In `--cloud` mode, `phone --cloud cdp` supports only `ws` with `--device <id>` (returning the Cloud CDP WebSocket URL), not `tabs`, `eval`, or `url`.

## Quick setup by agent

### Claude Code

Register the skill and local stdio MCP server:

```bash
npm install -g phone-cli
phone skill install --agent claude --scope user
claude mcp add phone -- phone mcp
```

For Lusor Cloud Phones (`--cloud`), export `LUSOR_API_KEY` and register the cloud server:

```bash
export LUSOR_API_KEY="lusor_..."
claude mcp add phone-cloud -- phone mcp --cloud
```

Or add `.mcp.json` to your project:

```json
{
  "mcpServers": {
    "phone": {
      "command": "phone",
      "args": ["mcp"]
    }
  }
}
```

### Codex

Register the skill and local stdio MCP server:

```bash
npm install -g phone-cli
phone skill install --agent codex --scope user
codex mcp add phone -- phone mcp
```

For Lusor Cloud Phones (`--cloud`):

```bash
export LUSOR_API_KEY="lusor_..."
codex mcp add phone-cloud -- phone mcp --cloud
```

Or add the entry to `~/.codex/config.toml`:

```toml
[mcp_servers.phone]
command = "phone"
args = ["mcp"]
```

To target Lusor Cloud in `~/.codex/config.toml`, change `args` to `["mcp", "--cloud"]` with `LUSOR_API_KEY` set in your environment.

### Cursor

Register the skill:

```bash
npm install -g phone-cli
phone skill install --agent cursor --scope user
```

Add the local stdio MCP server to `~/.cursor/mcp.json` (all projects) or `.cursor/mcp.json` (one project):

```json
{
  "mcpServers": {
    "phone": {
      "command": "phone",
      "args": ["mcp"]
    }
  }
}
```

For Lusor Cloud Phones, change `"args"` to `["mcp", "--cloud"]` and ensure `LUSOR_API_KEY` is exported in the environment that launches Cursor.

### OpenClaw

Register the skill:

```bash
npm install -g phone-cli
phone skill install --agent openclaw --scope user
```

Add the local stdio MCP server under `mcp.servers` in `openclaw.json` (or load the bundled `integrations/openclaw/plugin.json` together with its sibling `integrations/openclaw/mcp.json`):

```json
{
  "mcp": {
    "servers": {
      "phone": {
        "command": "phone",
        "args": ["mcp"]
      }
    }
  }
}
```

For Lusor Cloud Phones, change `"args"` to `["mcp", "--cloud"]` and set `LUSOR_API_KEY` in the OpenClaw process environment.

### Hermes

Register the skill:

```bash
npm install -g phone-cli
phone skill install --agent hermes --scope user
```

Add the local stdio MCP server to `~/.hermes/config.yaml` with `trust: untrusted`. Setting `trust: untrusted` makes Hermes prompt for approval on read tools as well as mutating write actions, and approval-off modes can bypass it:

```yaml
mcp_servers:
  phone:
    command: "phone"
    args: ["mcp"]
    trust: untrusted
```

For Lusor Cloud Phones, change `args` to `["mcp", "--cloud"]` and set `LUSOR_API_KEY` in your shell environment. You can also install the bundled `integrations/hermes/plugin.json` and `integrations/hermes/mcp.json` files directly.

### Pi

Register the skill:

```bash
npm install -g phone-cli
phone skill install --agent pi --scope user
```

Add the local stdio MCP server to `~/.pi/agent/mcp.json`:

```json
{
  "mcpServers": {
    "phone": {
      "command": "phone",
      "args": ["mcp"]
    }
  }
}
```

For Lusor Cloud Phones, change `"args"` to `["mcp", "--cloud"]` and export `LUSOR_API_KEY`. You can also pair `phone-cli` with `@lusor/pi-phone-use` (`pi install npm:@lusor/pi-phone-use`) when you want hosted Lusor account tools alongside the flat `phone` CLI.
