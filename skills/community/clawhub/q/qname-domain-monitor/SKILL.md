---
name: domain-monitor
description: "Compare registration or availability snapshots, review a connected watchlist and manage opt-in alerts. Use for 域名监控、到期提醒、关注列表、状态变化 or checking what changed between two records."
license: MIT
---

# Domain monitor · 域名关注与提醒

## Compare first

1. Identify the exact domain and whether the user wants a one-time comparison or an account change. Prefer supplied snapshots. Normalize times only when offsets are known. Compare the same domain and same type of observation in chronological order. With only one observation, call it a baseline, not a change.
2. If a current read is requested and permitted, show the selected bare ASCII `.com`, `.net`, `.top` or `.xyz` domain, explain that Qname and potentially upstream providers receive it and wait for explicit consent. Never forward third-party feed entries. Use public MCP at `https://qname.com/mcp/public` or POST `{"domain":"example.com"}` as `application/json` to one of these endpoints without credentials. Never build shell commands from user input.
   - `get_domain_info` → `https://qname.com/api/public/tools/get_domain_info` for `registered`, `not_found` or `unknown`, and any `expiresAt`, `registeredAt` or `registrar`.
   - `check_domain` → `https://qname.com/api/public/tools/check_domain` for `available`, `unavailable`, `premium` or `unknown`. A missing registration record alone is not availability.
3. Return `domain | earlier observation | latest observation | source and checkedAt | change or uncertainty`. Note a source change, missing dates, request failure or throttling rather than treating it as a transition. A later expiration date does not prove who renewed. Do not infer a drop date or guarantee a renewal window.

## Optional existing account connection

Only use a permitted, already connected **Qname account MCP** for a requested watchlist task. Account actions persist on Qname; enabling an alert may send email. Never ask for a token, email address, verification code or external sign-in in chat. Do not send credentials to public tools. If unavailable, deliver a dated baseline and a suggested manual review date, not a simulated watch.

1. Read `list_watchlist` with `{}` in the authorized account. Display only relevant entries. Compare current and desired state, and skip changes that are already in effect.
2. Show the exact domain and proposed write. With explicit approval, add a missing name via `watch_domain` with `{"domain":"example.com"}`. Watching is **not** consent for email. Never add anything when asked only to disable an alert.
3. Ask separately before enabling or disabling alerts. Enabling requires prior account email verification and working mail delivery; do not collect codes or route users off-platform. Call `set_domain_alert` with `{"domain":"example.com","enabled":true}` or `false` for that domain only. Disabling an alert is not domain removal. If blocked, report the unmet condition and leave the remaining state unchanged.
4. Check the returned state or re-read `list_watchlist`. After ambiguous failures, read back before retrying. Distinguish watched, alerts enabled and email actually received. Never guarantee frequency or delivery, claim background monitoring from a one-off check, or initiate a purchase or renewal.

## 中文用法

同一域名、同一类记录才能比较。只有一次查询就标为基线，不把超时、字段缺失当成状态变化。已连接账户时先读关注列表；新增关注和启停邮件提醒分别取得明确同意，启用还需账户邮箱已验证。不要索取验证码或引导站外授权。逐项报告实际成功与失败，不能把“已关注”写成“已送达提醒”。

> Compare these two expiry records without changing anything. / 比较这两条到期记录，不改关注或提醒设置。
