---
name: domain-finder
description: "Generate and compare domain candidates for a business, then optionally check availability and USD quotes. Use for domain brainstorming, bulk checks, 域名推荐、可注册性查询或批量查域名。"
license: MIT
---

# Domain finder · 域名筛选

Answer in the user's language. Never buy, reserve or transfer anything. Do not direct users elsewhere for transactions, installation or authorization.

## Build a shortlist

1. Extract the product, audience, language, TLD, length before the dot, banned words and maximum price. Ask only for missing hard constraints. If names were provided, start with those. Otherwise generate several naming families: literal, two short roots, and one pronounceable invention. Keep suggestions distinct; do not pitch misspellings of existing brands.
2. Normalize bare domains to lowercase, deduplicate and enforce constraints **before** ranking. Reject URLs, subdomains and leading/trailing hyphens. Try saying each name once: what would a listener type? Penalize awkward junctions, homophones and ambiguous numbers. Explain one advantage and one drawback for the top two.
3. By default, finish locally: return a ranked table of exact candidates, label lengths, fit, one spelling risk per name and **unchecked** status. Recommend a first and second choice, with one reason each. No network, other files or connected tools are necessary.
4. Before **any** network call, make sure policy permits it. Show the exact proposed JSON fields and values, explain that the recipient is Qname and that availability or price checks may send those domain names to upstream lookup providers. Ask for explicit consent and wait for it. If the selected names or purpose change, ask again. Never send the brief, credentials, third-party lists or unrelated inputs. Public tools cover ASCII `.com`, `.net`, `.top`, `.xyz` only. Label others unsupported rather than changing the suffix.

## Optional lookup

Use the named tools on Qname public MCP (`https://qname.com/mcp/public`). Without MCP, send the same argument object by HTTP POST with `Content-Type: application/json` to the corresponding endpoint below. Use structured JSON, not shell interpolation. Do not call both transports.

| Tool | HTTP fallback | Example arguments |
| --- | --- | --- |
| `search_domains` | `https://qname.com/api/public/tools/search_domains` | `{"keyword":"moss","limit":8}` |
| `check_domain` | `https://qname.com/api/public/tools/check_domain` | `{"domain":"example.com"}` |
| `batch_check_domains` | `https://qname.com/api/public/tools/batch_check_domains` | `{"domains":["example.com","example.net"]}` |
| `get_domain_price` | `https://qname.com/api/public/tools/get_domain_price` | `{"domain":"example.com"}` |

- Search produces `.com` ideas only (`limit` 1–20). Read `results[].domain`, `score` and `reasons`. Never turn a score into an availability claim. For other suffixes construct exact names locally.
- Check the agreed shortlist, up to five per batch. Match `results` by domain, not position. A single check or price query returns a single snapshot; do not repeat it solely for price if already present. Preserve `available`, `unavailable`, `premium` and `unknown`. A `null` `priceUsd` is no quote, not free. Never infer renewals, final fees or a price guarantee.
- Report `domain | why | status | priceUsd | source | checkedAt`. Mark missing rows, errors or rate-limited checks as unverified. If asked for available names only, count only explicit `available` results; give a smaller list rather than filling it with guesses. Snapshots can change and trademark clearance is separate.

## 中文用法

先按受众、后缀和长度限制筛选，直接交付包含名字、长度、优缺点和“未核验”标记的排序表，给出前两名及理由。任何联网操作前都要展示准备发送给 Qname 的确切 JSON 字段和值，说明可注册性或报价核验可能会把域名发给上游查询方，等用户明确同意后才执行。范围改变要重新确认。批量每次最多 5 个；分数不能代替核验。保留来源、核验时间和原始状态，溢价单列，缺报价写“未提供”。不推荐交易或站外操作。

> 给独立游戏工作室找 8 个不含数字的短 .com，按听写难度排，先不联网。 / Find eight short .com ideas for an indie studio. Rank by spelling and don't check them yet.
