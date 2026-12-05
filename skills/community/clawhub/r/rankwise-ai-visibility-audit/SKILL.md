---
name: ai-visibility-audit
description: Check whether AI engines can read, quote and cite a website, then show what to fix first. Starts with free checks that need no account (AI crawler access, on-page readiness score, page citation readiness), then reads the measured scorecard and citations when the user has a Rankwise workspace. Use it when the user asks whether AI answers or AI search engines cite their site, why AI answers mention a competitor and not them, or for an AI visibility or GEO audit.
argument-hint: "[domain]"
---

# AI visibility audit

This skill audits how ready a site is to be cited by AI engines, and what the engines cite today. It uses the Rankwise MCP server from this plugin. Run the free checks first. Read the workspace only when the user is signed in.

If the Rankwise tools (such as `get_workspace` or `check_ai_crawler_access`) are not available, the Rankwise MCP server is not connected. Tell the user to add `https://tryrankwise.com/api/mcp` as a remote MCP server and sign in with Rankwise, then stop.

## Ground rules

- Use only what the tools return. Never invent a score, a citation, a search volume or a competitor claim.
- A score of `null` means Rankwise has not measured it yet. Say so. Never report it as 0.
- If a tool answers `isError`, tell the user the reason and the link it gives. Do not guess the data.
- Ask the user before you call any tool that changes the workspace or spends credits or a plan allowance. In this skill that means `run_citation_check`, `add_domain`, `add_question` and `recrawl_domain`. Say what the call does and what it uses, then wait for a yes.
- A tool that spends needs an `idempotency_key`. Make a new UUID for each new action (run `uuidgen` if you have a shell), and send the same key again if you retry that action.
- Write in short sentences, in the active voice. Do not use em dashes.

## 1. Free checks (no account)

Ask for the domain if the user did not give one. Then call these three tools. None of them needs a sign-in, and none of them changes anything.

1. `check_ai_crawler_access` with the site URL. List each AI crawler as allowed or blocked. A blocked crawler is the first fix, because that engine cannot read the site at all.
2. `score_ai_visibility` with the domain. Keep the score, the issues and the quick wins. This is an on-page readiness score. It is not a count of real AI citations, so do not describe it as one.
3. `check_citation_readiness` for the home page and for up to two pages the user cares about most (ask which: a pricing page, a key guide, a product page). Keep the failed checks and the fixes.

`score_ai_visibility` also returns a claim link when the user is not signed in. Give it to the person who runs the site: one sign-in opens a Rankwise workspace with that domain already added. The link works once and expires after 72 hours. Do not open it for them.

## 2. Measured results (signed in)

If the user has a Rankwise workspace, the first workspace tool call starts sign-in. Then:

1. Call `get_workspace`. It names the workspace, the user's role and the scopes of this connection.
2. Call `list_domains`. If there is more than one domain, ask which one.
3. Call `get_scorecard` with the `domain_id`. Keep the composite score and the two or three weakest dimensions with their recommendations.
4. Call `list_citations` with the `domain_id`. Group the rows by question. A question is a gap when no engine cites the brand. Keep the URLs the engines cite instead, because they show what kind of page wins. An engine that failed to answer is not a lost citation.
5. If a weak dimension is technical, call `list_fixes` with the `domain_id`. Rankwise does not change the site. The user or their developer applies each fix.

If the user wants a fresh answer for one question, call `get_plan_and_credits` first and tell them how much of the monthly check allowance is left. Then ask before you call `run_citation_check`.

## 3. Write the audit

1. **Can AI engines read the site?** The crawler results in one line per blocked crawler, or one line that all are allowed.
2. **Readiness.** The readiness score and the top three issues, each with its fix.
3. **Pages.** For each page checked, the failed checks and the fix.
4. **What the engines cite today.** Only when signed in: the composite score, the questions with no citation, and the pages the engines cite instead.
5. **Fix first.** At most five actions, most impact first. Mark each as a site fix or a content gap.

If the gaps are content gaps, offer the `content-plan` skill next. If the user has no workspace, point them to the claim link from step 1. A Rankwise workspace starts with a 3-day free trial that takes a card. Rankwise has no free plan, so never offer one. For plan details, send the pricing link a tool returns.
