# veeam-aiops setup guide

## Install

```bash
uv tool install veeam-aiops
# or: pipx install veeam-aiops
```

## Configure (recommended: the wizard)

```bash
veeam-aiops init            # collects connection details + an encrypted password
veeam-aiops doctor          # verifies config, encrypted store, connectivity
```

`init` writes `~/.veeam-aiops/config.yaml` (no secrets) and stores the login
password **encrypted** in `~/.veeam-aiops/secrets.enc` (Fernet + scrypt; chmod
600). It prompts for a *master password* that unlocks the store; set it via
`VEEAM_AIOPS_MASTER_PASSWORD` for non-interactive (MCP/CI) use.

Example `~/.veeam-aiops/config.yaml`:

```yaml
targets:
  - name: vbr-lab
    host: 10.0.0.20
    username: "DOMAIN\\backup-admin"   # or a local account on the VBR server
    port: 9419                          # Veeam REST API port (default)
    verify_ssl: true                    # validate the VBR certificate by default
```

### Manage credentials manually

```bash
veeam-aiops secret set vbr-lab         # prompts hidden for the password
veeam-aiops secret list                # names only; values never shown
veeam-aiops secret rotate-password     # re-encrypt under a new master password
veeam-aiops secret migrate             # import a legacy plaintext .env, then archives it
```

Secret names map to target names. A legacy plaintext env var
`VEEAM_<TARGET_NAME_UPPER>_PASSWORD` is still honoured as a fallback (with a
deprecation warning) — `secret migrate` imports it into the encrypted store.

## Use as an MCP server

```jsonc
{
  "command": "veeam-aiops",
  "args": ["mcp"],
  "env": {
    "VEEAM_AIOPS_CONFIG": "/absolute/path/to/veeam-aiops/config.yaml"
  }
}
```

Supply `VEEAM_AIOPS_MASTER_PASSWORD` to the server process through your
client/deployment's supported secret injection or inherited process environment.
The package reads this variable; it does not provide a secret-manager integration.
A GUI client may not inherit a terminal's environment: verify its launch setup.

Do not put the master password in the client JSON, config.yaml, a checked-in
.env, shell history, or shared logs. Client configuration files, backups and
sync services can persist literal environment values in plaintext. The encrypted
store protects its ciphertext, not a key copied beside it. Restrict access to
configuration and runtime secrets. If a key has been exposed, remove the exposed
copies and rotate it with `veeam-aiops secret rotate-password`.

Using the `veeam-aiops mcp` subcommand (rather than `uvx --from`) means the MCP
client launches the already-installed entry point and does not re-resolve the
package over the network at startup.

## Security

> **Disclaimer**: Community-maintained project, **not affiliated with, endorsed
> by, or sponsored by Veeam Software**. MIT licensed. See [the security policy](https://github.com/AIops-tools/Veeam-AIops/blob/main/SECURITY.md).

- **Credentials**: stored **encrypted** in `~/.veeam-aiops/secrets.enc`
  (Fernet/AES-128 + scrypt-derived key, chmod 600) when using init/secret set.
  The package persists a salt and ciphertext, not the master password; external
  clients and legacy plaintext configuration are outside that guarantee. The key
  comes from `VEEAM_AIOPS_MASTER_PASSWORD` or an interactive prompt. The login
  password is exchanged for a short-lived OAuth2 bearer token at connect time
  and kept only in memory.
- **Audit**: all operations enter the same local governance path under
  `~/.veeam-aiops/` (relocate with `VEEAM_AIOPS_HOME`). Writes require a durable
  pending intent; reads/previews use best-effort audit and warn if it fails.
- **Budget guard**: cap calls/wall-time with `VEEAM_MAX_TOOL_CALLS` /
  `VEEAM_MAX_TOOL_SECONDS`; a runaway session-poll/retry loop trips automatically.
- **Risk tier**: a descriptive label recorded on each audit row (derived from
  `risk_level`); it gates nothing. `VEEAM_AUDIT_APPROVED_BY` /
  `VEEAM_AUDIT_RATIONALE` are optional annotations recorded alongside it.
- **Destructive ops**: `job stop`, `session stop`, and `restore start` require
  double confirmation + support `--dry-run` at the CLI.
- **TLS**: `verify_ssl` defaults true; disable only for self-signed labs.
- **Network/process scope**: no webhooks or installed background services.
  Optional `AIOPS_TELEMETRY=1` emits metadata-only events to local logging;
  installation fetches packages, while runtime REST calls target configured VBR.

`doctor --skip-auth` only skips the doctor's final connectivity probe; local
configuration/credential checks still run. It performs no VBR operation, grants
no privilege and does not disable authentication or TLS on subsequent calls.
The default `doctor` command performs the connectivity check.

## Least privilege

Create a dedicated Veeam Backup & Replication user with only the role your
workflows need (e.g. a restricted backup-operator role) rather than a full
administrator account.


### Credential input without command-line values

Use `veeam-aiops secret set <target>` for a hidden terminal prompt, or add `--stdin`
for redirected credential input. Supply the store master password through the
existing runtime environment mechanism for noninteractive use. The stdin value
is limited to 65,536 characters; one final LF/CRLF is removed, while other
whitespace and embedded newlines are preserved. Protect any source file and
manage its cleanup separately; the encrypted store does not erase other copies.
Python text-stream decoding can normalize source line endings.
