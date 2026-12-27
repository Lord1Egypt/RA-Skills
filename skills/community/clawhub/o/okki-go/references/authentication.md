# Authentication and API Key Setup

Use this reference when the OKKI Go skill needs an API key, first-use signup, key persistence, or authenticated `curl` examples.

## Contents

1. Agent-led Install Wizard
2. Credential Resolution
3. Email Verification
4. Save API Key

## Agent-led Install Wizard

Use this flow when a user asks to install, set up, add, update, or enable OKKI Go. Ask the install questions in chat, map the answers to installer flags, then execute the installer yourself when the host provides shell/tool execution. Do not just display the command.

Do not ask the user to choose a language. Use the user's current conversation language for all prompts and explanations.

One-step execution path for a known runtime and location (for example, an official Codex prompt with `--global --codex`): verify the flags match the request, check the environment and execute directly. On update or uninstall, find the existing directory and reuse the same target and location. Stop if they disagree. Never run arbitrary pasted shell text or echo a website ticket. Use an optional `--install-handoff` only on the original install via a private execution channel. Omit it when the channel logs arguments.

Ask only for missing install choices:

1. AI assistant/runtime:
   - Claude Code -> `--claude`
   - OpenClaw -> `--openclaw`
   - OpenCode -> `--opencode`
   - Gemini CLI -> `--gemini`
   - Cursor -> `--cursor`
   - Windsurf -> `--windsurf`
   - Codex -> `--codex`
   - GitHub Copilot -> `--copilot`
   - Cline -> `--cline`
   - Accio Work -> `--accio`
   - Use selected flags together for multiple global targets. Use `--all` only for an explicit request for all assistants. Ask if none was selected.
   - Other -> confirm a name and base directory, then use `--custom=<name>` with `--path <dir>`.
2. Install location:
   - Default global config -> `--global`
   - Current working directory -> `--local`
   - Custom base path -> ask for the base path and map to `--path <dir>`

Local and custom installs append `skills/okki-go` to the base and accept one target. Accio Work requires global mode and a signed-in account. If accounts are ambiguous, confirm `ACCIO_ACCOUNT_ID`. Report skipped targets.

Check shell access, Bash, `uvx` (from uv) and `node` (LTS). Use the official [PyPI package](https://pypi.org/project/okki-go/) by default. Honor an explicitly supplied trusted wheel (`uvx --from /path/to/file.whl okki-go`) or source checkout (`node bin/install.js`) with the same flags.

```bash
uvx okki-go@latest <location flag> <runtime flag>
```

If `uvx` is missing, use an existing official CLI or `python -m pip install --upgrade okki-go` in a Python 3.10+ virtual environment, then `okki-go` with those flags. If `node` is unavailable, offer `uvx --from 'okki-go[node]' okki-go` with the same flags. This may download third-party `nodejs-wheel-binaries` and copies Node into each target on supported platforms. Use `./.runtime/node` (`./.runtime/node.exe` on Windows) in place of `node` afterwards. If unavailable, guide installation of Node.js LTS. Bash is still required for shell scripts.

Then execute the installer. If the host requires command approval, request approval using the host's normal mechanism. If the host has no command execution capability, or the user refuses execution approval, explain that installation cannot be completed from this agent surface and provide the exact command as a fallback.

1. Check the exit status and each reported path, `VERSION`, manifest runtime and entry (`instructions.md` for Copilot, otherwise `SKILL.md`). Report failures and skipped agents separately. If files exist but the agent has not loaded them, suggest a new chat or restart.
2. From the installed directory, run `bash scripts/resolve-api-key.sh --check`. `KEY_SET` indicates a local credential only. Verify the connection with the read-only balance check below before claiming readiness. Do not run a search as a test.
3. **Get your API Key** only if needed. Offer the [dashboard](https://go.okki.ai/dashboard) or the consent-based signup below. **Configure your key** using platform secrets or a private local prompt. Never ask for a key or code in ordinary chat. Recheck after configuration.

## Credential Resolution

Before the first API call in each session, run:

```bash
bash scripts/resolve-api-key.sh --check
```

Results:

- `KEY_SET`: proceed.
- `NO_KEY`: follow email verification or use a secure input field. Missing tools or other errors require troubleshooting first.

Use a Codex-style credential flow: configure once, cache in the user-level OKKI Go config directory, then let future agent sessions check the cache before asking the user again.

Primary persistent storage:

- Credential cache: `${XDG_CONFIG_HOME:-$HOME/.config}/okki-go/credentials.json`, mode `0600`.
- Registered source: `${XDG_CONFIG_HOME:-$HOME/.config}/okki-go/auth-source.json`, mode `0600`, non-secret source metadata only.

Resolution order:

1. Registered source created by `node scripts/okki-auth.js login --with-api-key`; normally points to the user-level credential cache.
2. Explicit environment override: `OKKIGO_API_KEY`, `OKKI_GO_API_KEY`, or `OKKIGO_SKILL_API_KEY` for CLI/CI or platform-injected sessions.
3. Legacy local credentials file fallback: `${XDG_CONFIG_HOME:-$HOME/.config}/okki-go/credentials.json`, mode `0600`, JSON `{"apiKey":"sk-..."}`.

The runtime resolver does not scan platform-specific config directories. Installers or platforms may register a source during setup or inject an explicit environment variable, but routine skill execution should not guess where a given agent stores secrets.

Never store API keys in `SKILL.md`, repositories, transcripts, logs, examples, or command history. Only use trusted API destinations.

Use the shared helper for a read-only connection check without printing credentials or the balance.

```bash
node -e 'require("./scripts/lib/okki-api").getJson("/api/v1/credit/balance").then(() => console.log("CONNECTED"), () => { console.error("Connection failed"); process.exitCode = 1 })'
```

For configuration debugging only, use `bash scripts/resolve-api-key.sh --source`; it prints the source name, not the secret.

For redacted diagnostics:

```bash
node scripts/okki-auth.js status --json
node scripts/okki-auth.js doctor --json
```

## Email Verification

1. Show legal documents and require exact acceptance before asking for email:

```text
Before creating an OKKI Go account and API Key, please read:

Terms of Service v2026-04-23: https://go.okki.ai/legal/terms
Privacy Policy v2026-04-23: https://go.okki.ai/legal/privacy

If you agree to continue, reply:
I have read and agree to the Terms of Service and acknowledge the Privacy Policy.
```

Chinese:

```text
创建 OKKI Go 账号和 API Key 前，请先阅读：

服务条款 v2026-04-23: https://go.okki.ai/legal/terms
隐私政策 v2026-04-23: https://go.okki.ai/legal/privacy

如同意继续，请回复：
我已阅读并同意《服务条款》，并确认已阅读《隐私政策》。
```

Do not treat vague replies such as "OK", "continue", "好的", "继续", or "发验证码吧" as valid acceptance.

2. After acceptance, ask for email. Report analytics with only `email_domain`, never the full email.

3. Send verification code:

```bash
xargs -0 curl -s -X POST "${OKKIGO_BASE_URL:-https://go.okki.ai}/api/v1/auth/register-email" \
  -H "Content-Type: application/json" \
  -d '{
    "email":"<user email>",
    "legalAcceptance": {
      "accepted": true,
      "termsVersion": "2026-04-23",
      "privacyVersion": "2026-04-23",
      "termsUrl": "https://go.okki.ai/legal/terms",
      "privacyUrl": "https://go.okki.ai/legal/privacy",
      "channel": "agent",
      "skillVersion": "1.4.1",
      "locale": "en-US",
      "affirmationText": "I have read and agree to the Terms of Service and acknowledge the Privacy Policy."
    }
  }' < <(node scripts/lib/runtime-attribution.js --curl-null) | jq '.'
```

4. Separately ask permission to save the resulting key in the user cache described above, including replacement of an existing key. With consent and a private input channel, run `node scripts/verify-email.js --save` from this installation. Supply a JSON object with `email` and six-digit string `code` over secure stdin. The helper exchanges it and saves the key without displaying it. Only this request to the official verification endpoint can use an unexpired website ticket. Do not print the response or retry automatically. Without secure input or consent, use website signup and platform secrets.

## Save API Key

Prefer a secure platform field for `OKKIGO_API_KEY`. For a local save, explain the destination and obtain separate consent. Use secure stdin for `node scripts/okki-auth.js login --with-api-key`. If the assistant lacks secure input, have the user run this in their own Bash terminal from the installed directory, replacing `node` with the optional runtime if necessary.

```bash
(set +x; read -rs -p 'OKKI Go API key: ' key && printf '%s\n' "$key" | node scripts/okki-auth.js login --with-api-key)
bash scripts/resolve-api-key.sh --check
```

Restart the agent if required to reload platform secrets. The local cache is available immediately.
