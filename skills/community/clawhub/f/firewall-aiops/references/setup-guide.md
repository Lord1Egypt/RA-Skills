# firewall-aiops setup & security guide

> Both **OPNsense** (fully open-source) and **pfSense CE** (free) are self-hostable, so
> a home lab is the easiest place to run the live checklist in `docs/VERIFICATION.md`.
> The modelled REST paths are the largest verification debt.

## 1. Install

```bash
uv tool install firewall-aiops       # or: pipx install firewall-aiops
```

## 2. What you need per firewall

- **OPNsense** — an **API key + secret** pair (System → Access → Users → edit a user →
  API keys → create). firewall-aiops talks to the REST API on port **443** and presents
  the key+secret as HTTP Basic auth. Enable the OPNsense web GUI / API for the account.
- **pfSense** — the **REST API v2** package (pfSense-pkg-RESTAPI) installed and an **API
  key** issued by it. The API is under `/api/v2/...` on port **443**; the key is sent in
  an `X-API-Key` header.

## 3. Onboard with the wizard

```bash
firewall-aiops init
```

The wizard asks, per target, for the **platform** (`opnsense` / `pfsense`), the
**host**, the **port** (default 443), the **OPNsense API key** (OPNsense only, saved as
`username`), and the **secret** — the OPNsense API secret or the pfSense API key.
Non-secret connection details go to `~/.firewall-aiops/config.yaml`; the secret is
stored **encrypted** in `~/.firewall-aiops/secrets.enc`.

Example `config.yaml`:

```yaml
targets:
  - name: fw1
    platform: opnsense
    host: 192.0.2.1
    port: 443
    username: <opnsense-api-key>
    verify_ssl: true
  - name: edge
    platform: pfsense
    host: 192.0.2.2
    port: 443
    verify_ssl: true
    scheme: https
```

## 4. Master password (for non-interactive / MCP use)

If the server needs to unlock `secrets.enc`, inject `FIREWALL_AIOPS_MASTER_PASSWORD`
at launch from a secret manager or a protected launcher. Check that the MCP
client passes it to the server. Keep the value out of client JSON, shell
history and logs. Restrict access to the process environment and its children.
Client settings, legacy files and backups can contain plaintext even when
the store is encrypted. Rotate exposed credentials and secure or remove old copies.

On a TTY the CLI prompts interactively if the env var is unset.

## 5. Verify connectivity

```bash
firewall-aiops doctor
```

`doctor` checks the config file, the encrypted store and its permissions, that each
target has a secret, and (unless `--skip-auth`) live connectivity — a firmware/version
query on both platforms.

## Security notes

- The secret (OPNsense API secret / pfSense API key) is encrypted in the store.
  It contains the scrypt salt and Fernet ciphertext (chmod 600). The
  master password is never stored.
- A legacy plaintext env var `FIREWALL_<TARGET_NAME_UPPER>_SECRET` is honoured as a
  fallback with a deprecation warning (migrate with `firewall-aiops secret migrate`).
- The secret is presented as HTTP Basic auth (OPNsense) or an `X-API-Key` header
  (pfSense) at request time and held only in memory; secrets are never logged or echoed.
- `verify_ssl` defaults to true; trust the issuing CA for private certificates.
- `scheme` defaults to `https`; use the verified HTTPS endpoint of the appliance or TLS proxy.
- Every MCP tool is audited to `~/.firewall-aiops/audit.db` (relocatable via
  `FIREWALL_AIOPS_HOME`). High-risk writes (`apply_changes`, `reconfigure`, `reboot`)
  are labelled risk=high and audited; `FIREWALL_AUDIT_APPROVED_BY` +
  `FIREWALL_AUDIT_RATIONALE` are optional audit annotations, recorded when set but
  never required.
- No webhooks, no telemetry, no outbound calls beyond the configured OPNsense / pfSense
  REST API. No post-install scripts or background services.


### Credential input without command-line values

Use `firewall-aiops secret set <target>` for a hidden terminal prompt, or add `--stdin`
for redirected credential input. Supply the store master password through the
existing runtime environment mechanism for noninteractive use. The stdin value
is limited to 65,536 characters; one final LF/CRLF is removed, while other
whitespace and embedded newlines are preserved. Protect any source file and
manage its cleanup separately; the encrypted store does not erase other copies.
Python text-stream decoding can normalize source line endings.
