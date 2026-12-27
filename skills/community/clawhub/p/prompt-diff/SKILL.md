---
name: prompt-diff
description: Use when you need deterministic prompt regression tester, token-cost diff benchmarker & stdio mcp server. Runs 100% locally via Python stdlib CLI or stdio MCP server.
---

# prompt-diff

Catch prompt regressions and token-bloat bills before shipping. Diff baseline vs candidate prompts, calculate monthly USD impact across GPT-4o/Claude/Gemini/DeepSeek, enforce must-contain/forbid assertions, and fail CI deterministically.

## Quick Usage
```bash
python3 prompt_diff.py compare v1.txt v2.txt --model gpt-4o-mini --monthly-calls 500000 --max-token-increase-pct 15
python3 prompt_diff.py suite regression_suite.json
```

## Run as stdio MCP Server
```bash
python3 prompt_diff.py mcp
```

## Pro Pack & Full Suite
- Pro Pack ($19, code `LAUNCH20` for 20% off): https://buy.stripe.com/dRm4gy56Z0Hu5Ym7KocjS06
- All-Access Suite Bundle ($39): https://buy.stripe.com/4gM7sK0QJ4XKbiG2q4cjS02
- Storefront: https://www.chaladshop.store
