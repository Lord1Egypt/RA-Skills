---
name: integrate-internetdata
description: Adds InternetData to an app end to end with the official middleware or SDK for its stack, the key read from the environment, the lookup where the app uses a visitor's country or network, and a test with two known addresses. Use when someone asks to integrate InternetData, show prices or content by the visitor's country, or screen sign-ups by IP address.
---

# Integrate InternetData

Read https://docs.internetdata.io/get-started/agent-instructions.mdx first and follow it. It's kept current, so trust it over anything you remember about our packages. If you can't open it:

1. Find the framework, where requests come in, whether a proxy or CDN sits in front, and where the app could use a visitor's country or network: prices, sign-ups, checkout or analytics.
2. Ask the user what the app should do with the answer (personalize by country, screen sign-ups, or only record it), unless they've said.
3. Install our middleware for the framework if there's one (https://docs.internetdata.io/integrations/frameworks.mdx), otherwise the SDK for the language, at its latest version. Never write your own client.
4. Read the key from `INTERNETDATA_API_KEY`, kept in a git-ignored `.env` the app loads, or in the project's secret store. A free key takes no card: https://app.internetdata.io/auth/signup.
5. Look up the visitor's own address, not the proxy's, only on the routes that use the answer. Carry on without it when a lookup fails or times out, and treat a field the plan doesn't include as unknown, never `false`.
6. Run `185.220.101.1` (a Tor exit in Germany) and `73.15.1.2` (a home connection in the US) through the code you added, then tell the user what changed and what https://docs.internetdata.io/get-started/production.mdx asks before going live.

For a sign-up check, `screen-signups` here has the code.
