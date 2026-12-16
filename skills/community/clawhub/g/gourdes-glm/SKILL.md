---
name: gourdes-glm
description: Check GOURDES-paid GLM inference credit and use GLM-5.3-Flash through the GOURDES OpenAI-compatible API. Use when the user asks about buying, checking, or using GOURDES GLM API credits.
license: MIT-0
metadata:
  author: GOURDES Finance
  version: "1.0.0"
---

# GOURDES GLM

Use the public status endpoint before attempting checkout. Read the [developer guide](https://gourdes.finance/glm/) for the current product details.

## Check the offer

- Read the [live status](https://gourdes.finance/liquidity/api/glm/v1/status) and check that purchases are open.
- An unpaid GET to the [GLM credit offer](https://gourdes.finance/liquidity/api/agents/glm-credits) returns HTTP 402 with payment terms when available. Quote the live amount, Base network, token, and recipient for the buyer.
- Use the same purchase authorization when a settlement is pending or a response is lost. The [buyer CLI](https://gourdes.finance/gourdes-x402.py) documents its quote and resume commands.
- Ask the buyer before signing or submitting a payment. Keep the Base wallet key in the buyer's wallet or their private local file.

## Use purchased credits

Configure the OpenAI-compatible client with these settings.

| Setting | Value |
| --- | --- |
| Base URL | https://gourdes.finance/liquidity/api/glm/v1 |
| Model | glm-5.3-flash |
| API key | The customer's GOURDES GLM key from the private order file |

Keep the customer key in a secret store or the GOURDES_GLM_API_KEY environment variable. Send it only as the authorization bearer token to the pinned GOURDES API. Keep it out of logs, chat, and command output.

Use GET /balance with the same key to check remaining credit. Balance is expressed in millionths of a US dollar. Use POST /chat/completions for text prompts. The inference request goes to Z.ai.

Python example using the OpenAI SDK:

    import os
    from openai import OpenAI

    client = OpenAI(
        base_url="https://gourdes.finance/liquidity/api/glm/v1",
        api_key=os.environ["GOURDES_GLM_API_KEY"],
    )
    reply = client.chat.completions.create(
        model="glm-5.3-flash",
        messages=[{"role": "user", "content": "Say hello in Haitian Creole."}],
        max_tokens=128,
    )
    print(reply.choices[0].message.content)
