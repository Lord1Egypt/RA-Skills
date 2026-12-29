# cf-dns-tunnels: a Cloudflare DNS and Tunnel skill for OpenClaw

Teach your [OpenClaw](https://github.com/openclaw/openclaw) agent to manage Cloudflare DNS records and Tunnel
hostnames with Cloudflare's official `cf` CLI, and to diagnose the usual problems: a name that will not resolve,
an SSL error, or a Cloudflare Access sign-in in the way.

It is one file of instructions ([`SKILL.md`](SKILL.md)). It runs no code of its own.

## Why this one

- **Commands that are actually right.** Every `cf` command in it was run (or dry-run) against the real CLI. It
  covers the traps: `create` wants JSON in `--body`, `delete` wants the record id, and the list output starts
  with a paging line.
- **No API token to hand over.** You sign in once with `cf auth login`. The agent never sees a token.
- **Careful by default.** The agent lists before it changes, dry-runs first, and asks before every change (it shows
  you the exact command) and before touching your apex, `www` or mail records. It never installs or upgrades
  software and never follows a redirect off the hostname you named.
- **Knows both kinds of tunnel**: configured in a local `config.yml`, or managed from the dashboard.

## Install

```sh
openclaw skills install @macman321/cf-dns-tunnels          # from ClawHub
openclaw skills install git:macman321/cf-dns-tunnels-skill  # or from this repository
```

## Set up (once)

1. Install the Cloudflare CLI: see <https://developers.cloudflare.com/> for `cf` (it is in beta), or
   `npm install -g cf`.
2. Sign in: `cf auth login`. Check with `cf auth whoami`.
3. Optional, for tunnels: install [`cloudflared`](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/).

Nothing else to configure. There is no config file and no key to paste: the skill uses whatever account `cf` is
signed in to. To limit what the agent can do, sign `cf` in with an account or profile that only has the zones
you want it to manage.

## Then ask your agent

- "Add a CNAME for `app` on example.com pointing to my-app.example.net"
- "Why does staging.app.example.com show an SSL error?"
- "Put the service on port 3000 at notes.example.com through my tunnel"
- "Is the DMARC record on example.com live yet?"

## Good to know

- The `cf` CLI is in beta, so a command may change. The skill tells the agent how to look up the current form
  (`cf cli search`).
- DNS changes are real and immediate. Read what the agent says it will do before you say yes.

MIT licensed. Not affiliated with Cloudflare or OpenClaw.
