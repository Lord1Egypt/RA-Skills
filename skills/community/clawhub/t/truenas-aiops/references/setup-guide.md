# truenas-aiops setup & security guide

> Validated against live TrueNAS SCALE 25.04 and 26 appliances; docs/VERIFICATION.md
> records exactly what was checked.

## 1. Install

```bash
uv tool install truenas-aiops
```

## 2. Create a TrueNAS API key

In the TrueNAS SCALE web UI: **Credentials → API Keys → Add**. Copy the key
(shown once). truenas-aiops sends it as `Authorization: Bearer <key>` against the
REST API base `https://<host>:<port>/api/v2.0`.

## 3. Onboard

```bash
truenas-aiops init
```

The wizard collects (non-secret) connection details into
`~/.truenas-aiops/config.yaml` and stores the API key **encrypted** into
`~/.truenas-aiops/secrets.enc`. Example config:

```yaml
targets:
  - name: nas1
    host: 10.0.0.30
    port: 443
    verify_ssl: true           # validate the server certificate
    api_path: /api/v2.0
```

## 4. Non-interactive use (MCP server / CI / cron)

If the server needs to unlock `secrets.enc`, inject `TRUENAS_AIOPS_MASTER_PASSWORD`
at launch from a secret manager or a protected launcher. Check that the MCP
client passes it to the server. Keep the value out of client JSON, shell
history and logs. Restrict access to the process environment and its children.
Client settings, legacy files and backups can contain plaintext even when
the store is encrypted. Rotate exposed credentials and secure or remove old copies.

## Credential security

- The API key is stored in
  `~/.truenas-aiops/secrets.enc`, encrypted with Fernet (AES-128-CBC + HMAC),
  the key derived from your master password via scrypt. The store holds only a per-store random
  salt and the ciphertext (chmod 600); the store does not save the master password.
- A legacy plaintext env var `TRUENAS_<TARGET_NAME_UPPER>_APIKEY` is still
  honoured as a fallback with a deprecation warning — migrate with
  `truenas-aiops secret migrate` (it imports then renames the old `.env`).
- The key is held only in memory during a session and is never logged or echoed;
  exception text and tracebacks are scrubbed of secret-shaped strings before
  being written to the audit log.

## Governance harness state

State lives under `~/.truenas-aiops/` (relocate with `TRUENAS_AIOPS_HOME`):

- `audit.db` — every tool call (SQLite), with its descriptive risk tier and any
  optional approver/rationale annotations
- `undo.db` — inverse descriptors for reversible writes (e.g. `snapshot_create`)
- budget / runaway guard — caps cumulative tool calls and wall-time; trips on
  tight scrub/poll loops

## Verify

```bash
truenas-aiops doctor
```

`doctor` checks the config file, the encrypted store and its permissions,
that an API key is present per target, and (unless `--skip-auth`) connectivity
by hitting `/system/info`.


### Credential input without command-line values

Use `truenas-aiops secret set <target>` for a hidden terminal prompt, or add `--stdin`
for redirected credential input. Supply the store master password through the
existing runtime environment mechanism for noninteractive use. The stdin value
is limited to 65,536 characters; one final LF/CRLF is removed, while other
whitespace and embedded newlines are preserved. Protect any source file and
manage its cleanup separately; the encrypted store does not erase other copies.
Python text-stream decoding can normalize source line endings.
