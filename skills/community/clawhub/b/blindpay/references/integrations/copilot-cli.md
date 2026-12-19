# GitHub Copilot CLI + BlindPay

Connect GitHub Copilot CLI to BlindPay with the MCP server and Agent Skills: run payouts, quotes, and virtual accounts in natural language from the terminal.

Source: https://blindpay.com/docs/integrations/copilot-cli

[GitHub Copilot CLI](https://docs.github.com/en/copilot/how-tos/copilot-cli) is GitHub's coding agent for the terminal. Connect it to BlindPay with the **MCP server** and **Agent Skills** for agentic stablecoin payments while you build.

Using Copilot in the editor instead? See [BlindPay MCP for VS Code](https://blindpay.com/docs/mcp/vscode).

## Add the MCP server

Add the server to the Copilot CLI configuration file:

```json [~/.copilot/mcp-config.json]
{
  "mcpServers": {
    "blindpay": {
      "type": "local",
      "command": "npx",
      "args": ["-y", "@blindpay/mcp"],
      "env": {
        "BLINDPAY_API_KEY": "your-api-key",
        "BLINDPAY_INSTANCE_ID": "your-instance-id"
      },
      "tools": ["*"]
    }
  }
}
```

Copy your API key and instance ID from the [BlindPay dashboard](https://app.blindpay.com/sign-up/). You can also run `/mcp add` inside Copilot CLI and fill in the same values.

## Add Agent Skills

```bash [Terminal]
npx skills add blindpaylabs/skills
```

Copilot CLI loads skills from `.github/skills`, `.claude/skills`, and `.agents/skills` in your project. Skills teach it BlindPay's rails, corridors, fees, KYC/KYB flows, and API patterns so it can build correct integrations in your codebase.

## Use it

Ask Copilot CLI:

```text [Copilot CLI prompt]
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
