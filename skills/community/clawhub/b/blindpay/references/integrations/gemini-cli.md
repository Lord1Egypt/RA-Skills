# Gemini CLI + BlindPay

Connect Gemini CLI, Google's terminal coding agent, to BlindPay with the MCP server and Agent Skills: run payouts, quotes, and virtual accounts.

Source: https://blindpay.com/docs/integrations/gemini-cli

[Gemini CLI](https://geminicli.com) is Google's coding agent for the terminal. Connect it to BlindPay with the **MCP server** and **Agent Skills** for agentic stablecoin payments while you build.

## Add the MCP server

```bash [Terminal]
gemini mcp add blindpay \
  -e BLINDPAY_API_KEY=your-api-key \
  -e BLINDPAY_INSTANCE_ID=your-instance-id \
  npx -y @blindpay/mcp
```

Copy your API key and instance ID from the [BlindPay dashboard](https://app.blindpay.com/sign-up/). The command writes the server to `.gemini/settings.json` in the current project. Add `--scope user` to write it to `~/.gemini/settings.json` and use it in every project.

To edit the file by hand instead:

```json [.gemini/settings.json]
{
  "mcpServers": {
    "blindpay": {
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

Run `gemini mcp list` to verify that the `blindpay` server is configured.

## Add Agent Skills

```bash [Terminal]
npx skills add blindpaylabs/skills
```

Gemini CLI loads skills from `.gemini/skills` and `.agents/skills` in your project. Skills teach it BlindPay's rails, corridors, fees, KYC/KYB flows, and API patterns so it can build correct integrations in your codebase.

## Use it

Ask Gemini CLI:

```text [Gemini CLI prompt]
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
