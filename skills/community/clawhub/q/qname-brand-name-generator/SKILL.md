---
name: brand-name-generator
description: "Create brand names with positioning, pronunciation, slogans and matching domain ideas for products or companies. Use for startup naming, 跨境品牌起名、英文取名、品牌口号与域名搭配。"
license: MIT
---

# Brand name generator · 品牌起名

## Name the product, not just its domain

1. Extract who buys it, what changes for them, tone, markets, writing systems and words to avoid. Ask what the customer should remember in one sentence if the brief is vague. Use the user's language; retain the requested language for names and slogans.
2. Write a one-sentence positioning statement. Generate three lanes: a clear benefit, a concrete metaphor and a coined word. Source the roots from the brief, not competitors' brands. For Chinese-to-English work, explain the image or meaning rather than automatically transliterating. If pinyin is requested, check syllable breaks and unintended readings.
3. For each distinct candidate give pronunciation, intended meaning, one short slogan, one matching bare domain and a reason it could fail. Drop candidates that depend on explaining a pun or are easy to mishear. Identify language judgments that need a native speaker. Flag obvious lookalikes; never claim legal clearance, social-handle availability or guaranteed uniqueness.
4. Return a ranked table and recommend two finalists with contrasting trade-offs. Include a practical test: say the name once, ask someone to spell it, then ask what the business does. Weigh recall and fit before domain status. Don't add purchase, signup or download prompts.

## Optional domain evidence

Keep unpublished briefs local. Only when requested and allowed, show the exact proposed inputs, disclose that selected terms go to Qname and domain lookups may share names with upstream providers, and wait for explicit consent. Use Qname public MCP at `https://qname.com/mcp/public` or **instead** POST one JSON object with `Content-Type: application/json` to the matching HTTP URL. Send only a non-sensitive keyword or authorized domains, never credentials or third-party feed entries. Use a JSON serializer.

- For extra `.com` stems: `search_domains` → `https://qname.com/api/public/tools/search_domains`, body `{"keyword":"cedar","limit":6}` (`limit` 1–20). `results[]` gives a domain, score and reasons, not a registered trademark search or availability.
- For exact matches: `batch_check_domains` → `https://qname.com/api/public/tools/batch_check_domains`, body `{"domains":["example.com","example.net"]}`. At most five ASCII domains per call under `.com`, `.net`, `.top` or `.xyz`. Match `results[]` by domain and report `status`, `source`, `checkedAt`, plus `priceUsd` only if relevant and non-null. Separate `available`, `unavailable`, `premium` and `unknown`. For unsupported names, failed calls, throttling or no permission, mark unchecked. A snapshot is not a reservation.

## 中文用法

先写清目标客户和承诺，再从“直说好处、具体意象、自造词”三个方向起名。列出读音、中文含义、短口号、匹配域名和最容易踩的坑。重点比较两个入围名字，让人听一遍试拼，再问对方猜到的业务是什么。未经同意不发送未公开的创意；只有实际核验的域名才能附状态、来源和时间。商标、方言歧义和社交账号要另行核实。

> 给主打可修复设计的背包起英文品牌名，别用 eco。 / Name a repairable backpack brand for UK commuters. Avoid “eco” and include a five-word tagline.
