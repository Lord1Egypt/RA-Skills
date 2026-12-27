# Dialfar for OpenClaw

Ask your OpenClaw agent what a call abroad costs, which number of your bank works from where you are, or why your last call failed. The answers come from [Dialfar](https://dialfar.com), which lets you call mobiles and landlines abroad from your browser.

## Get started

```bash
openclaw skills install @markolo10/dialfar --global
echo 'DIALFAR_API_KEY=df_...' >> ~/.openclaw/.env
openclaw gateway restart
```

Create the key on [dialfar.com](https://dialfar.com) under **Settings → AI & MCP API keys**. The API is free; you pay for calls only. Setup details and troubleshooting are in the [OpenClaw guide](https://docs.dialfar.com/integrations/openclaw).

## Things to ask

- "What does it cost to call +44 20 7946 0958, and what time is it there?"
- "My Chase card is frozen and I'm abroad. Which number can I call?"
- "How do I dial a landline in Italy from the US?"
- "I need 20 minutes with an office in Germany and 5 with a hotel in Japan. Do I have enough credit?"
- "Why did my last call fail?"
- "Save +43 1 234567 as Hotel Vienna."

## You make the call

The agent can't place a call. It sends you a link that opens Dialfar's dial pad with the number and its price, and you press **Call**. Dialfar can't call emergency numbers.

## What's in the skill

`SKILL.md` has the setup, the rules and the request for each kind of question. `rules/` has a reference file for each part of the API, plus keys, errors and the CLI. The reference files are generated from Dialfar's OpenAPI document.

## Links

- [dialfar.com](https://dialfar.com)
- [docs.dialfar.com](https://docs.dialfar.com)
- [github.com/Dialfar/openclaw-skill](https://github.com/Dialfar/openclaw-skill)
- [support@dialfar.com](mailto:support@dialfar.com)
