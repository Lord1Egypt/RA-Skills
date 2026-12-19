# Muse Code + BlindPay

Connect Muse Code, Meta's coding agent, to BlindPay with the MCP server and Agent Skills: run payouts, quotes, and virtual accounts from the terminal.

Source: https://blindpay.com/docs/integrations/muse-code

[Muse Code](https://dev.meta.ai/docs/muse-code) is Meta's coding agent for the terminal. Connect it to BlindPay with the **MCP server** and **Agent Skills** for agentic stablecoin payments while you build.

## Add the MCP server

Declare the server in the `mcp_servers` block of your Muse Code settings file:

```json [~/.config/muse/settings.json]
{
  "schema_version": 1,
  "mcp_servers": {
    "blindpay": {
      "transport": "stdio",
      "command": "npx",
      "args": ["-y", "@blindpay/mcp"],
      "env": {
        "BLINDPAY_API_KEY": "your-api-key",
        "BLINDPAY_INSTANCE_ID": "your-instance-id"
      }
    }
  }
}
```

Copy your API key and instance ID from the [BlindPay dashboard](https://app.blindpay.com/sign-up/). If the file already exists, add the `blindpay` entry to its `mcp_servers` block and keep `schema_version` as it is.

Start a session and run `/mcp` to see the `blindpay` server and its tools.

## Add Agent Skills

```bash [Terminal]
npx skills add blindpaylabs/skills
```

Muse Code loads skills from `.agents/skills` in your project, and also reads `.claude/skills` and `.codex/skills`. Run `muse skills list` to confirm the BlindPay skills are there.

Skills teach Muse Code BlindPay's rails, corridors, fees, KYC/KYB flows, and API patterns so it can build correct integrations in your codebase.

## Use it

Ask Muse Code:

```text [Muse Code prompt]
Use the BlindPay MCP tools to create a payout quote for 1000 USDC to a USD bank
account, show the fees and FX rate, then execute the payout after I confirm.
```

**Note:**

The MCP server does not ask for confirmation on its own. Keep money movement gated on an explicit yes in your prompt, and use a development instance's API key while you test.

## Next steps

- [BlindPay MCP server](https://blindpay.com/docs/mcp)
- [BlindPay for AI agents](../getting-started/build-with-ai.md)
- [All AI builder integrations](https://blindpay.com/docs/integrations)
- [API reference](https://api.blindpay.com/reference)
