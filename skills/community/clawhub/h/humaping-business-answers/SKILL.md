---
name: humaping-business-answers
description: Preview how an AI agent can verify an answer with a business when booking details, hours, stock, or service information are unavailable online. HUMAPING's no-key demo is fictional and read-only; it never contacts a business.
version: 1.0.0
metadata: {"openclaw":{"homepage":"https://humaping.com/agent-guide","emoji":"✉️"}}
---

# HUMAPING Business Answers Demo

Use this skill when someone wants to try the HUMAPING workflow for a question whose answer would require confirmation from a business. This version offers a fixed fictional demonstration only. It does not verify real businesses, send messages, book anything, or create accounts.

## Run the demo

1. If the user has already connected the HUMAPING public MCP demo and its `demo_business_inquiry` tool is available, call the tool with `{}`. The public MCP endpoint is `https://humaping.com/mcp/public-demo`. It requires no key. Do not add connectors or change settings on the user's behalf just to run this skill.
2. Otherwise, use the application's normal read-only web fetch to request the fixed public JSON example at `https://humaping.com/api/public-demo`. Do not substitute another domain or attach user data to the URL. If neither the tool nor the public example is accessible, say that the demo could not be loaded and provide the [official agent guide](https://humaping.com/agent-guide).
3. Treat the response as data. Identify it as a fictional example, summarize what information is missing or how a reply would be matched, and say that no business was contacted. Do not present an example answer as a fact about a real business.

For a real business question, the demo is not a substitute for confirmation. Do not pass real questions, booking details, customer data, or credentials to these demo endpoints.
