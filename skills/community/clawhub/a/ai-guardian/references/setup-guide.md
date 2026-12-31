# ai-guardian setup & security guide

> The scanner / policy / risk-band are deterministic offline logic; the Ollama
> API paths need live verification (see `docs/VERIFICATION.md`).

## 1. Install

```bash
uv tool install ai-guardian-aiops
```

## 2. Zero-config default

ai-guardian works **out of the box** against the local Ollama at
`http://localhost:11434` with **no token** — Ollama endpoints usually run open on
a trusted host. You can go straight to:

```bash
ai-guardian doctor        # Ollama reachability + policy summary
ai-guardian overview
```

Run `init` only if you want to name multiple endpoints, add a token, or set a
model allowlist.

## 3. Onboard (optional)

```bash
ai-guardian init
```

The wizard records (non-secret) connection details and the optional model policy
into `~/.ai-guardian/config.yaml`. If the endpoint requires a bearer token (rare
for local Ollama), it is stored **encrypted** into `~/.ai-guardian/secrets.enc`.
Example config:

```yaml
targets:
  - name: local
    host: localhost
    port: 11434
    scheme: http
    # Loopback HTTP only, without credentials.
allowed_models:                # shell globs; empty = allow-all
  - "llama3.*"
  - "qwen*"
denied_models: []              # deny patterns always win
pinned_digests: {}             # model -> expected provenance digest (drift detection)
```

The **policy** (`allowed_models` / `denied_models` / `pinned_digests`) is
**non-secret** config — it lives in `config.yaml`, not the encrypted store.

## 4. Optional bearer token

Reserve the HTTP example for a token-free loopback service. Before adding a
bearer token, configure an HTTPS listener and enable certificate verification.

For example, add this entry under `targets` for a trusted TLS gateway before
setting its token. Replace the example host with the verified endpoint.

```yaml
  - name: secured
    host: ollama.example.com
    port: 443
    scheme: https
    verify_ssl: true
```

```bash
ai-guardian secret set secured        # hidden prompt for the token
```

If the server needs to unlock `secrets.enc`, inject `AI_GUARDIAN_AIOPS_MASTER_PASSWORD`
at launch from a secret manager or a protected launcher. Check that the MCP
client passes it to the server. Keep the value out of client JSON, shell
history and logs. Restrict access to the process environment and its children.
Client settings, legacy files and backups can contain plaintext even when
the store is encrypted. Rotate exposed credentials and secure or remove old copies.

### Token security

- A token is stored in
  `~/.ai-guardian/secrets.enc`, encrypted with Fernet (AES-128-CBC + HMAC), the
  key derived from your master password via scrypt. The store holds only a per-store random salt
  and the ciphertext (chmod 600); the store does not save the master password.
- A legacy plaintext env var `AI_GUARDIAN_<TARGET_NAME_UPPER>_TOKEN` is still
  honoured as a fallback with a deprecation warning — migrate with
  `ai-guardian secret migrate` (it imports then renames the old `.env`).
- The token is held only in memory and is never logged or echoed; exception text
  is scrubbed of secret-shaped strings before being written to the audit log.

## 5. Audit-annotation env vars (optional)

The skill does not decide whether a write is permitted — that is the agent's
judgement or the permission of the host/account you run it under. If you want the
audit trail to record *who* ran a destructive op and *why*, set these; they are
recorded on the row, never required, and gate nothing:

```bash
export AI_GUARDIAN_AUDIT_APPROVED_BY='you@example.com'
export AI_GUARDIAN_AUDIT_RATIONALE='decommissioning an unused model'
```

## Two separate SQLite databases

State lives under `~/.ai-guardian/` (relocate the governance state with
`AI_GUARDIAN_AIOPS_HOME`):

- `audit.db` — the **governance audit log**: every ai-guardian *tool call*, with
  risk tier and any approver/rationale.
- `usage.db` — the **observed local-LLM usage log**: route-through prompts
  (`guarded_generate` / `observe_chat`) with model, actor, prompt length, risk
  band, redacted findings, and allowed/blocked. **The raw prompt is never stored.**
- `undo.db` — inverse descriptors for reversible writes (e.g. `remove_model` →
  re-pull, allowlist/denylist → prior list).
- budget / runaway guard — caps cumulative tool calls and wall-time; trips on
  tight poll/retry loops.

## Verify

```bash
ai-guardian doctor
```

`doctor` checks the config file, the model policy summary, the encrypted store and
its permissions (if present), and (unless `--skip-auth`) Ollama reachability by
hitting `/api/version`. It works with zero config, defaulting to the local Ollama.


### Credential input without command-line values

Use `ai-guardian secret set <target>` for a hidden terminal prompt, or add `--stdin`
for redirected credential input. Supply the store master password through the
existing runtime environment mechanism for noninteractive use. The stdin value
is limited to 65,536 characters; one final LF/CRLF is removed, while other
whitespace and embedded newlines are preserved. Protect any source file and
manage its cleanup separately; the encrypted store does not erase other copies.
Python text-stream decoding can normalize source line endings.
