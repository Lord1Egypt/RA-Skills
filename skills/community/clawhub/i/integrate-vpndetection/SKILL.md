---
name: integrate-vpndetection
description: Adds VPNDetection to an app end to end with the official middleware or library for its stack, the key read from the environment, the check on the routes where people sign up, sign in or pay, and a test with a Tor node, a privacy relay and an ordinary address. Use when someone asks to integrate VPNDetection, add VPN or proxy detection to their app, or check their visitors' IP addresses.
---

# Integrate VPNDetection

VPNDetection says what a visitor's IP address hides behind: a VPN, Tor, a proxy, a privacy relay or a server. What to do about each one is the user's decision, so ask before you write a rule that refuses anybody.

Read https://docs.vpndetection.io/get-started/agent-instructions.mdx first and follow it. It is kept current, so trust it over what you remember about VPNDetection. If you can't open it, this is the short version:

1. Find the routes where an account is created, someone signs in or something is paid for, and find out what is in front of the app: nginx, a load balancer, a CDN. The check belongs on those routes, never on every page.
2. Ask the user what a VPN, a proxy and Tor should mean on each route: refuse, ask for more, or only record. If they don't answer, record only. Let privacy relays (`is_relay`) through before any other rule: they are iPhone users and people at work.
3. Install the official package at its latest version: the middleware for the framework if there is one (https://docs.vpndetection.io/sdks/frameworks.mdx), otherwise the library for the language (https://docs.vpndetection.io/sdks/languages.mdx). Don't write your own HTTP client.
4. Read the key from `VPNDETECTION_API_KEY`, kept in `.env` or the project's secret store, in a file git ignores, and never in source code or in anything a browser downloads. If the user has no key, leave the value empty and tell them to create a free one at https://app.vpndetection.io/auth/signup.
5. Look up the visitor's own address. Behind a proxy, set the framework to trust that proxy, and never read the left-most `X-Forwarded-For` entry, which the visitor writes.
6. Code for two kinds of nothing. A lookup can fail: let the request through and log why. A field the plan doesn't include is missing from the answer, not false.
7. Prove it: send three addresses through the code you added and show the user each result. `185.220.101.1` is a Tor node, so the rule applies. `172.224.236.25` is iCloud Private Relay and gets through. `130.237.28.40` is a university with nothing to hide and gets through.
8. Finish with the files you changed, what happens on each route, and what the user should do before it goes live: https://docs.vpndetection.io/get-started/production.mdx.

To refuse VPN and Tor sign-ups in Next.js, Express, Better Auth, Django, Laravel or Rails, `block-vpn-signups` here has the code.
