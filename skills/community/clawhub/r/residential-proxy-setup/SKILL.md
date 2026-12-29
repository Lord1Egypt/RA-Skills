---
name: residential-proxy-setup
description: Connects a script, crawler or browser to Ping Network residential proxies and sets the country, network operator and session. Use when the user asks for residential proxies for their own code, has Ping Network proxy credentials, or gets a 407, 403, 502 or 503 from proxy.pingnetwork.io. Covers curl, Python requests, Scrapy, Playwright, Puppeteer and Node.js.
compatibility: Needs a Ping Network account with proxy credentials and network access to proxy.pingnetwork.io
metadata:
  author: Ping Network
  version: "1.0.1"
  openclaw:
    homepage: https://docs.pingnetwork.io/proxy/residential/making-requests
    primaryEnv: PING_PROXY_PASSWORD
    envVars:
      - name: PING_PROXY_USERNAME
        required: true
        description: Proxy username from the Ping Network dashboard.
      - name: PING_PROXY_PASSWORD
        required: true
        description: Proxy password from the Ping Network dashboard.
---

# Residential proxy setup

If the user only needs the text of web pages, use the `scrape` tool of the `ping-scraper` MCP server instead: it needs no account for up to 25 pages a day. Proxies are for their own HTTP client or browser.

## Get credentials

The user creates them in the dashboard: [Residential Proxies → Credentials](https://dashboard.pingnetwork.io/residential-proxies/credentials). The dashboard login itself does not work on the proxy. A new account can get 100 MB once for a test.

Keep the credentials in environment variables and out of code, chat, shell history and version control. Let the user type them in their own terminal. The password is not shown and does not get into the shell history:

```bash
printf 'Proxy username: '; read -r PING_PROXY_USERNAME
printf 'Proxy password: '; read -rs PING_PROXY_PASSWORD; echo
export PING_PROXY_USERNAME PING_PROXY_PASSWORD
```

The variables last until the terminal is closed. For a deployed script use the secret store of that platform.

## Connect

| Setting | Value |
|---|---|
| Host | `proxy.pingnetwork.io` |
| Port 7777 | TLS connection to the proxy, `https://` in the proxy address. Use this one: the proxy login is encrypted |
| Port 7776 | Plain HTTP connection to the proxy. Anyone on the network path can read the proxy login. Use it only if the client cannot connect to a proxy over TLS, and tell the user about this first |
| SOCKS5 | Not supported |
| Target sites | `http://`, and `https://` on port 443 |

Options are added to the username, in this order. The password stays the same.

```text
USERNAME-cc-US-asn-7922-session-abc123-lifetime-60
```

| Option | Meaning | Values |
|---|---|---|
| `cc` | Country of the IP address | Two-letter code. The United Kingdom is `GB`. City and region cannot be selected |
| `asn` | Network operator of the IP address | Network number, digits only |
| `session` | Keep one IP address | 6 to 15 letters and digits, any value you make up |
| `lifetime` | End the session after this many minutes | 1 to 120. Without it there is no fixed end |

- Without `session` every new connection gets a random IP address. A client that reuses a connection keeps its address.
- The first request of a session fixes the country and the operator. Use a new session ID for another one.

## Check

The user runs this in the same terminal. curl reads the login from standard input, so it is not in the command or in the process list:

```bash
printf 'proxy-user = "%s-cc-DE:%s"\n' "$PING_PROXY_USERNAME" "$PING_PROXY_PASSWORD" |
  curl -K - -x https://proxy.pingnetwork.io:7777 https://ipinfo.io/json
```

This check opens `ipinfo.io`, a third-party site, through the proxy. The site sees the residential IP address, not the user's own. The answer shows the address and `"country": "DE"`. Then add the same settings to the user's code. Working examples for Python, Scrapy, Playwright, Puppeteer and Node.js are in [references/examples.md](references/examples.md).

## Errors

| Answer | Cause and fix |
|---|---|
| `407` | Wrong username or password, wrong order of options, or an empty balance. Fix it, then wait 10 minutes: a refused login is remembered. Do not retry in a loop |
| `403` | Unknown country code, letters in `asn`, an `https://` site on a port other than 443, or a private address. If the body is a page of the site, the site refused the request |
| `502`, `503` | No address was free. Retry on a new connection, with a new session ID or another country |
| Connection reset on 7777 | The client connects without TLS. Use `https://` in the proxy address |
| Timeout | Set 30 seconds. Home connections are slower than datacenters. SOCKS5 clients also time out |

## Cost and data

- The proxies are a separate paid service from the `scrape` tool, with their own balance by traffic. The free pages do not cover them.
- Ping Network logs each proxy connection for 90 days: the user's IP address, the proxy login, the destination host and port, country, session, the residential IP address, time and traffic volume. For unencrypted HTTP the log also has the page path without its parameters. Details: https://pingnetwork.io/customer-privacy
- Traffic is prepaid, from $1 per GB, and both directions count.
- A browser loads images, video and fonts too. Block the ones the task does not need.
- Test on a few pages, look at the traffic in the dashboard, and give the user an estimate before a big run.

Use the proxies for public data and for tests of the user's own sites, within the law and the terms of each site. The [Acceptable Use Policy](https://pingnetwork.io/acceptable-use) lists the sites that are not allowed and the ones that need approval first, such as marketplaces and social networks. Full documentation: https://docs.pingnetwork.io/proxy/residential/making-requests
