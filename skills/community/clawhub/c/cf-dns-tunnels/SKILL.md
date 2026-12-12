---
name: cf-dns-tunnels
description: Manage Cloudflare DNS records and Tunnel hostnames with the official cf CLI: add, list, delete, verify, and fix SSL or Access problems.
homepage: https://github.com/macman321/cf-dns-tunnels-skill
metadata:
  {
    "openclaw":
      {
        "emoji": "🌐",
        "homepage": "https://github.com/macman321/cf-dns-tunnels-skill",
        "requires": { "bins": ["cf", "dig", "curl"] },
      },
  }
---

# Cloudflare DNS and Tunnel hostnames

Use this when the user asks to add, change, remove or check a DNS record on a Cloudflare zone, to put a local
service on a public hostname through a Cloudflare Tunnel, or to work out why a hostname does not resolve, shows
an SSL error, or shows a Cloudflare Access sign-in.

It uses Cloudflare's official `cf` CLI. The user signs in once with `cf auth login`; you never see or handle an
API token.

In every command below, replace `example.com` with the user's zone and the names with theirs.

## Before you start

```bash
cf auth whoami          # signed in? which account?
cf auth scopes dns      # must list: dns  read, write
```

If `cf` is not signed in, ask the user to run `cf auth login` themselves (it opens a browser). Do not ask for an
API token in chat.

## Safety rules

- **Look before you change.** List the existing records for a name before creating or deleting one.
- **Dry-run first.** Every `create` and `delete` accepts `--dry-run`, which prints the request without sending it.
- **Confirm deletions and anything on the zone apex, `www`, mail (`MX`, SPF, DKIM, DMARC) or a name you did not
  create in this conversation.** Say exactly what will change and wait for a yes. Deleting a DNS record takes a
  site or mailbox offline at once and there is no undo.
- Before a delete, save the record so it can be put back: `cf dns records list -z example.com --name app.example.com > record-backup.json`.
- Back up a tunnel config file before editing it.

## DNS records

### List

```bash
cf dns records list -z example.com --per-page 100
cf dns records list -z example.com --name app.example.com          # exact name, full hostname
cf dns records list -z example.com --name-contains staging
cf dns records list -z example.com --type CNAME
```

The first output line is `result_info: {...}` (paging); the JSON array follows it. If `total_pages` is more than
1, add `--page 2` and so on.

### Create

`create` takes the record as JSON in `--body`. There are no `--name` / `--type` / `--content` flags for create.

```bash
# See what would be sent
cf dns records create -z example.com --dry-run \
  --body '{"name":"app","type":"CNAME","content":"target.example.net","proxied":true}'

# Do it
cf dns records create -z example.com \
  --body '{"name":"app","type":"CNAME","content":"target.example.net","proxied":true}'
```

More shapes:

```bash
# A record, not proxied (DNS only)
--body '{"name":"vpn","type":"A","content":"203.0.113.10","proxied":false}'
# TXT (DMARC)
--body '{"name":"_dmarc","type":"TXT","content":"v=DMARC1; p=none; rua=mailto:dmarc@example.com"}'
# MX
--body '{"name":"@","type":"MX","content":"mx.example.net","priority":10}'
```

- `name` may be the short label (`app`) or the full hostname. `@` is the zone apex.
- `proxied: true` (orange cloud) only works for A, AAAA and CNAME. Mail and verification records must be
  `proxied: false` or leave it out.
- Records for email services (link tracking, DKIM CNAMEs) usually must be DNS only: check the provider's
  instructions.

### Delete

```bash
cf dns records list -z example.com --name app.example.com --type CNAME   # find the "id"
cf dns records delete <record-id> -z example.com --dry-run
cf dns records delete <record-id> -z example.com
```

It asks for confirmation; `--force` skips that, so only add `--force` after the user has said yes.

### Change

Delete and re-create, or discover the update command with `cf cli search "update a dns record"` and read its
`--help`. Do the same for anything else not covered here: `cf cli search "<what you want to do>"` returns the
matching commands. Keep those search phrases generic: no domains, names or IDs.

## Check that a change is live

Ask Cloudflare's resolver directly so a local cache does not fool you:

```bash
dig @1.1.1.1 +short CNAME app.example.com
dig @1.1.1.1 +short TXT _dmarc.example.com
dig @1.1.1.1 +short A app.example.com
```

- A proxied record answers with Cloudflare addresses, not the origin's. That is correct.
- New records on a Cloudflare zone are normally visible within a minute.
- No output means the record does not exist (or the name is misspelled).

Then check HTTPS:

```bash
curl -sI https://app.example.com | head -1
curl -sL -o /dev/null -w "%{http_code} %{url_effective}\n" https://app.example.com
```

## SSL problems

**Two levels deep fails on the free certificate.** Cloudflare's free Universal SSL covers `example.com` and
`*.example.com`, not `*.*.example.com`. A name like `staging.app.example.com` resolves but fails the TLS
handshake. Fix: use one level, for example `staging-app.example.com` (or buy Advanced Certificate Manager).

**Certificate still being issued.** A brand-new proxied hostname can take a few minutes to get its certificate.

**Redirect loop or 52x errors.** The record points at an origin that is down or refuses the connection. Check the
origin, and the zone's SSL mode, before touching DNS again.

## Cloudflare Access (Zero Trust) in the way

```bash
curl -s -o /dev/null -w "%{http_code} %{redirect_url}\n" https://app.example.com
```

A `302` to `<team>.cloudflareaccess.com` means Access protects the hostname: DNS and the tunnel are fine, a
sign-in is required. To test through it with `cloudflared`:

```bash
cloudflared access login https://app.example.com    # opens a browser for the user
cloudflared access curl https://app.example.com/
```

If the user lands on a blank page after signing in, the hostname they started on is not routed anywhere: add it
to the tunnel, or remove the stray DNS record.

## Put a local service on a hostname with a Tunnel

First find out how the tunnel is managed, because the steps differ:

```bash
cloudflared tunnel list
ls ~/.cloudflared/           # a config.yml here means the tunnel is configured locally
```

### Locally managed (a `config.yml` on this machine)

1. Back it up: `cp ~/.cloudflared/config.yml ~/.cloudflared/config.yml.bak`
2. Add the hostname **above** the final catch-all rule (`- service: http_status:404`), which must stay last:

   ```yaml
   ingress:
     - hostname: app.example.com
       service: http://localhost:3000
     - service: http_status:404
   ```

   Edit the file with a proper file-editing tool. In-place `sed` or shell heredocs have a habit of mangling YAML.
3. Validate: `cloudflared tunnel ingress validate` then `cloudflared tunnel ingress rule https://app.example.com`
4. Create the DNS record for it: `cloudflared tunnel route dns <tunnel-name-or-id> app.example.com`
5. Restart the tunnel, by whichever way it is run on this machine:
   - macOS service: `sudo launchctl kickstart -k system/com.cloudflare.cloudflared`
     (or `launchctl kickstart -k gui/$(id -u)/<label>` for a per-user service)
   - Linux: `sudo systemctl restart cloudflared`
   - pm2: `pm2 restart <process-name>`
6. Check: `curl -sI https://app.example.com | head -1`

### Remotely managed (configured in the Cloudflare dashboard, run with a token)

There is no local `config.yml` to edit. Hostnames are added under Zero Trust > Networks > Tunnels > the tunnel >
Public Hostname, or through the API (`cf cli search "update tunnel configuration"`). Editing a local file does
nothing for these tunnels. Tell the user which kind they have before changing anything.

### Keeping cloudflared healthy

```bash
cloudflared --version
pgrep -fl cloudflared
```

Keep `cloudflared` reasonably current (`brew upgrade cloudflared`, or the package manager on Linux). After an
upgrade, restart each running tunnel so it uses the new version; long-lived connections drop and reconnect.

## After every change

- The command returned the record (JSON with an `id`), or the delete confirmed.
- `dig @1.1.1.1` shows the new answer.
- `https://` answers without a certificate error.
- If a tunnel is involved, the origin app responds through it.

Tell the user plainly what changed, and what you could not check.

## Common errors

| What you see | Why | Fix |
| --- | --- | --- |
| `Unknown arguments: name, type, content` | `create` was given flags instead of JSON | Use `--body '{"name":"...","type":"...","content":"..."}'` |
| Authentication or authorization error | Not signed in, or the sign-in lacks DNS write | User runs `cf auth login`; check `cf auth scopes dns` |
| Record already exists | Same name, type and content is there | List it; nothing to do, or delete the old one first (with a yes) |
| CNAME refused on a name that has other records | A CNAME cannot share a name with other records | Remove the conflicting record (with a yes), or use an A record |
| TLS handshake failure on `a.b.example.com` | Two levels deep on the free certificate | Use `a-b.example.com` |
| `curl` shows `000` | Nothing answered: no record, tunnel down or origin down | `dig` first, then the tunnel, then the app |
| `302` to `cloudflareaccess.com` | Access protects the hostname | Sign in, or `cloudflared access curl` |
| `502` / `1033` through a tunnel | Tunnel is not running or the service port is wrong | `pgrep -fl cloudflared`, check the ingress `service:` line |
