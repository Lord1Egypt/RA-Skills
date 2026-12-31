---
name: domain-appraisal
description: "Compare domain naming quality, spelling risk and fit using transparent reasoning. Use for brandability, domain appraisal, 域名评估、品牌潜力分析或域名对比，不提供货币估价。"
license: MIT
---

# Domain quality review · 域名质量评估

## Make the trade-off explicit

Ask what the domain will represent, the audience's language and the alternatives. Compare exact domain names, not an assumed business, historical reputation or traffic. If asked for a dollar valuation, explain that this workflow has no verified sales comparables or financial evidence. **Do not invent a value, price range or investment return.**

For each candidate, mark each dimension strong, mixed or weak and cite an observable reason:

- **Dictation:** count the label before the dot. Note doubled letters, hard-to-hear joins, hyphens, digits or words with several spellings.
- **Recall:** identify the first image or concept the name evokes. Distinguish an evocative phrase from a generic description.
- **Audience fit:** test the spoken name and suffix against the intended users and market. State language assumptions. A short name is not automatically more useful.
- **Confusion:** flag obvious lookalikes or unsupported implications. This is not a trademark or history search.

Return the best choice **for this use**, its most important weakness, and one condition that would change the ranking. If requested, suggest a blind recall or spelling test. No sales links or purchase steps.

## Optional machine score

Show the exact candidate names, explain that Qname receives each submitted domain and wait for explicit consent. Never forward third-party feed entries. Use `score_domain` on Qname public MCP (`https://qname.com/mcp/public`), or POST `{"domain":"example.com"}` to `https://qname.com/api/public/tools/score_domain` as `application/json`. Use structured JSON, no credentials. Only submit supported bare ASCII `.com`, `.net`, `.top`, `.xyz` names when allowed. Read `domain`, `score` and `reasons` directly from the response. Show the tool's score separately from the contextual review. Do not assign units or turn it into a probability. On errors, throttling or offline requests, give qualitative findings only. Neither a score nor a registration quote estimates resale value or establishes availability.

## 中文用法

明确产品、市场和使用场景。逐个从听写、记忆、受众匹配和混淆风险四方面给出“强、中、弱”和依据。可选工具分数与人工判断分开展示；不给分数换算美元，不编造成交案例。最后写出首选、最大缺点和什么条件会让另一个名字胜出。

> Compare two names for a radio ad: which survives being heard once? / 用在播客广告里，两个名字哪个更容易听一遍就拼对？
