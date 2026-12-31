# cicd-aiops — setup guide

## 1. Install

```bash
uv tool install cicd-aiops        # or: pip install cicd-aiops
```

Requires Python >= 3.11.

## 2. Create a token on the server

**GitLab (self-managed)** — Preferences → Access Tokens → new personal (or
project) access token with the `api` scope. Runner administration
(`pause_runner`/`resume_runner`, `/runners/all`) additionally needs an
admin-capable account.

**Gitea (self-hosted)** — Settings → Applications → Generate new token. Grant
read scopes for repository/issue and write where you want
`update_branch_protection` to work.

Least privilege applies: a read-only token still powers every read and all
four RCAs; only the six write tools need write scopes.

## 3. Onboard

```bash
cicd-aiops init
```

The wizard asks for:

1. **Master password** — encrypts `~/.cicd-aiops/secrets.enc` (Fernet +
   scrypt). For unattended use, inject
   `CICD_AIOPS_MASTER_PASSWORD` at launch.
2. **Target name** (e.g. `gl1`), **platform** (`gitlab` / `gitea`), and
   **base URL** (e.g. `https://git.example.com` — scheme optional, added
   automatically).
3. **TLS verification** — defaults to **Yes**; trust the issuing CA for private certificates.
4. **Access token** — prompted hidden, stored encrypted, never in
   config.yaml.

Resulting `~/.cicd-aiops/config.yaml`:

```yaml
targets:
  - name: gl1
    platform: gitlab
    base_url: https://git.example.com
    verify_ssl: true
  - name: gt1
    platform: gitea
    base_url: https://gitea.example.com
    verify_ssl: true
```

## 4. Verify

```bash
cicd-aiops doctor
```

Checks per target: config present, encrypted store + token present, the
server's **version endpoint** answers, and a **token-scope probe**
(`current_user`) confirms the token authenticates. A reachable server with a
dud token is reported as unhealthy.

## 5. MCP client config

```json
{
  "mcpServers": {
    "cicd-aiops": {
      "command": "uvx",
      "args": [
        "--from",
        "cicd-aiops==0.14.5",
        "cicd-aiops-mcp"
      ]
    }
  }
}
```

If the server needs to unlock `secrets.enc`, inject `CICD_AIOPS_MASTER_PASSWORD`
at launch from a secret manager or a protected launcher. Check that the MCP
client passes it to the server. Keep the value out of client JSON, shell
history and logs. Restrict access to the process environment and its children.
Client settings, legacy files and backups can contain plaintext even when
the store is encrypted. Rotate exposed credentials and secure or remove old copies.


## Audit-annotation env vars (optional)

The skill does not decide whether a write is permitted — that is the agent's
judgement or the connecting token's scope. If you want the audit trail to record
*who* ran a destructive op and *why*, set these; they are recorded on the row,
never required, and gate nothing:

```bash
export CICD_AUDIT_APPROVED_BY='you@example.com'
export CICD_AUDIT_RATIONALE='why this destructive op is justified'
```

## Troubleshooting

| Symptom | Fix |
|---|---|
| `401/403` in doctor | token expired or missing `api` scope — reissue and `cicd-aiops secret set <target>` |
| `Could not reach ...` | check `base_url`, VPN/network path, and that the API is enabled |
| self-signed cert errors | Install the issuing CA and keep certificate checks enabled |
| `Resource ... not available on platform 'gitea'` | expected: runner admin / pipeline retry / artifact delete are GitLab surfaces in v0.1 |
| a write fails with `403` | the token lacks the write scope — reissue with write access (or keep it read-only by design) |


### Credential input without command-line values

Use `cicd-aiops secret set <target>` for a hidden terminal prompt, or add `--stdin`
for redirected credential input. Supply the store master password through the
existing runtime environment mechanism for noninteractive use. The stdin value
is limited to 65,536 characters; one final LF/CRLF is removed, while other
whitespace and embedded newlines are preserved. Protect any source file and
manage its cleanup separately; the encrypted store does not erase other copies.
Python text-stream decoding can normalize source line endings.
