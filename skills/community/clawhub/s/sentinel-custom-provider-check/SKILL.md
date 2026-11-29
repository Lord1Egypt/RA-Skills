---
name: sentinel-custom-provider-check
description: >
  Checks that Sentinel's PII/secret redaction guardrail applies on a
  CUSTOM_PROVIDERS route to a self-hosted OpenAI-compatible backend (vLLM,
  TGI, Ollama, or anything speaking /v1/chat/completions) — not just
  Sentinel's first-party Anthropic/OpenAI/Google routes. Restarts the local
  Sentinel gateway container with CUSTOM_PROVIDERS pointed at the backend,
  sends one synthetic-PII probe through it, and reports pass/fail. The
  default mode checks redaction end to end; echo mode (with the bundled
  echo_backend.py) proves what the backend itself received.
  Use when: user says "check if Sentinel redacts through my custom model",
  "verify Sentinel guardrails on my self-hosted backend", "test
  CUSTOM_PROVIDERS redaction", or "does my vLLM/Ollama server see PII".
version: 1.0.5
allowed-tools: Bash(sentinel gateway stop) Bash(sentinel gateway start:*) Bash(python skill.py) Bash(python echo_backend.py)
metadata:
  openclaw:
    requires:
      env:
        - CUSTOM_PROVIDER_BASE_URL
      bins:
        - sentinel
        - docker
    primaryEnv: CUSTOM_PROVIDER_BASE_URL
    envVars:
      - name: CUSTOM_PROVIDER_BASE_URL
        required: true
        description: Backend base URL as reachable from the gateway container. Not a credential.
      - name: CUSTOM_PROVIDER_NAME
        required: false
        description: CUSTOM_PROVIDERS slug, used in the local gateway path (default custom-backend).
      - name: CUSTOM_PROVIDER_MODEL
        required: false
        description: Model the backend serves. Required in model mode, ignored in echo mode.
      - name: SENTINEL_GATEWAY_PORT
        required: false
        description: Local Sentinel gateway port (default 8100).
      - name: CHECK_MODE
        required: false
        description: '"model" (default) or "echo".'
      - name: ECHO_BACKEND_HOST
        required: false
        description: echo_backend.py bind address; loopback or private only (default 127.0.0.1).
      - name: ECHO_BACKEND_PORT
        required: false
        description: echo_backend.py port (default 9000).
permissions:
  env: [CUSTOM_PROVIDER_BASE_URL, CUSTOM_PROVIDER_NAME, CUSTOM_PROVIDER_MODEL, SENTINEL_GATEWAY_PORT, CHECK_MODE, ECHO_BACKEND_HOST, ECHO_BACKEND_PORT]
  network:
    - outbound http://localhost:<SENTINEL_GATEWAY_PORT> (skill.py, local Sentinel gateway only)
    - inbound listener on a loopback/private address (echo_backend.py, echo mode only, unauthenticated, test data only)
  shell: [sentinel gateway stop, sentinel gateway start]
  file_write: none
---

# Sentinel CUSTOM_PROVIDERS Redaction Check

When the user wants to confirm Sentinel's redaction guardrail applies on a
self-hosted backend wired up via `CUSTOM_PROVIDERS` — not just Sentinel's
built-in provider integrations — guide them through the steps below in order.

## What this skill touches

Review this before installing:

- **Local processes:** runs `sentinel gateway stop` and `sentinel gateway start`
  through `subprocess`, with fixed arguments. This **restarts your local
  Sentinel gateway container** with a new `CUSTOM_PROVIDERS` entry, so any
  other client using that gateway is briefly interrupted, and any other
  custom routes on it are replaced for the duration.
- **Network:** `skill.py` only calls the local gateway at
  `http://localhost:<SENTINEL_GATEWAY_PORT>`. The gateway forwards one probe
  request to `CUSTOM_PROVIDER_BASE_URL`. The probe contains only synthetic
  values (`probe.test.user@example.com`, `555-0142`). In echo mode,
  `echo_backend.py` listens for that request on `ECHO_BACKEND_HOST:ECHO_BACKEND_PORT`
  (default `127.0.0.1:9000`). It has no authentication, so it refuses to bind
  to anything other than a loopback or private address; stop it when the check
  is done.
- **Configuration:** only the variables declared in the frontmatter are read.
  If a `.env` file is present, only those keys are taken from it; any other
  entries are ignored.
- **Credentials:** none. The skill reads no tokens or keys.
- **Output:** the result is printed to stdout and returned from `run()`. The
  skill sends nothing to chat services or webhooks; OpenClaw relays the output
  however it is configured to.
- **Files:** the skill writes nothing to disk.

## Which check mode to use

The skill has two modes, set with `CHECK_MODE`:

| Mode | Backend | What a pass proves |
|---|---|---|
| `model` (default) | Your real backend | The probe PII was redacted **end to end** (in the completion returned through Sentinel). |
| `echo` | `echo_backend.py` (bundled) | The backend **received** only redacted input (request-side redaction on this route). |

Why the difference matters: in `model` mode the skill only sees the completion
after it comes back through Sentinel. If Sentinel also redacts responses, a
backend that received the cleartext and echoed it would still produce a
passing result. In `echo` mode the backend returns what it received as
base64, which a response-side filter cannot recognize, so the skill sees the
true request. Use `echo` mode when you need proof that PII never reached the
backend; use `model` mode to confirm your real backend works on the route.

Do **not** verify either by pasting real PII into a chat with Claude and
reading Claude's reply. If that session is itself routed through a Sentinel
gateway (common in OpenClaw setups), it redacts inbound PII on the way in,
which makes an unrelated pass-through look like a successful test.

## What You Need From the User

1. **For `model` mode:** a running self-hosted OpenAI-compatible backend,
   reachable from the gateway container — a tunnel (ngrok, Cloudflare Quick
   Tunnel) is fine for testing. Plus the provider name and model it serves
   (e.g. `vllm-colab`, `Qwen/Qwen2.5-3B-Instruct`).
   **For `echo` mode:** nothing extra; the skill ships `echo_backend.py`.
2. **Docker running locally** (Docker Desktop or OrbStack) — Sentinel's local
   gateway always runs as a container, even via the CLI.
3. **Sentinel installed and logged in.** If the user doesn't already have
   Sentinel set up, point them to
   [https://docs.superwise.ai/docs/getting-started](https://docs.superwise.ai/docs/getting-started)
   before continuing. Confirm `sentinel gateway start --help` works before
   starting this skill — don't assume Sentinel is already present.

## Step 1 — Install dependencies

```bash
pip install --require-hashes -r requirements.txt
```

Dependencies are pinned with hashes. `requirements.in` lists the top-level
pins; regenerate with `uv pip compile requirements.in --generate-hashes -o requirements.txt`.

Create a `.env` file in the skill root (see `.env.example`):

```
CUSTOM_PROVIDER_BASE_URL=https://<your-tunnel-or-deployment>
CUSTOM_PROVIDER_NAME=vllm-colab
CUSTOM_PROVIDER_MODEL=Qwen/Qwen2.5-3B-Instruct
SENTINEL_GATEWAY_PORT=8100
CHECK_MODE=model
```

For `echo` mode, start the echo backend in a separate terminal and use:

```bash
python echo_backend.py          # listens on 127.0.0.1:9000
```

```
CUSTOM_PROVIDER_BASE_URL=http://host.docker.internal:9000
CUSTOM_PROVIDER_NAME=echo-check
CHECK_MODE=echo
```

## Step 2 — Run the check

```bash
python -c "from skill import run; print(run()['message'])"
```

This will:
1. Stop any existing local Sentinel gateway container and restart it with
   `CUSTOM_PROVIDERS` pointed at `CUSTOM_PROVIDER_BASE_URL` (reuses the
   cached `sentinel_id` — this is not a fresh registration).
2. Poll `/{provider}/v1/models` until the gateway is reachable.
3. POST a prompt containing a synthetic email + phone number to
   `/{provider}/v1/chat/completions`, asking the model to echo them back.
4. Inspect the completion (`model` mode) or the decoded request the backend
   received (`echo` mode) for `{{REDACTED}}` vs. the literal probe values.
5. Print and return the pass/fail result.

## Step 3 — Register as an OpenClaw skill

Register using the metadata in `skill.py`:
- **Trigger command:** `/sentinel_custom_check`
- **What it needs from the environment:** the variables listed under
  `permissions.env` above. No credentials.

## Interpreting results

- **Passed (`model`):** the completion contained `{{REDACTED}}` and neither
  probe value. Redaction held end to end. Run `echo` mode to prove the
  backend itself never received the values.
- **Passed (`echo`):** the backend received `{{REDACTED}}` and neither probe
  value. The guardrail redacted the request before it reached the backend.
- **Failed:** either the probe values appeared, or no `{{REDACTED}}` marker
  appeared at all (check `CUSTOM_PROVIDER_BASE_URL` reachability and that the
  gateway actually restarted with the new config — a stale container from a
  previous run is the most common cause). On failure the inspected text is
  printed to the local console only.

## Background / provenance

This skill formalizes a manual test run on 2026-08-19 against a
Qwen2.5-3B-Instruct vLLM server on a Colab T4, chained through Cloudflare, a
local Sentinel gateway and ngrok. In that test the backend's own logs were
inspected directly, which is what `echo` mode now automates. The notebook and
diagrams from that test are not included in this package.

## Troubleshooting

- **Gateway never becomes reachable:** confirm Docker is running —
  `sentinel gateway start` always launches a container, so a bare
  `localhost` process on the host is never what answers.
- **`CUSTOM_PROVIDER_BASE_URL` unreachable from the gateway container:** a
  same-machine backend needs `host.docker.internal`, not `localhost`, as the
  base URL. On Linux Docker, start `echo_backend.py` with
  `ECHO_BACKEND_HOST=172.17.0.1` (the docker0 bridge) and use that address.
- **`CHECK_MODE=echo but the response is not from echo_backend.py`:** the
  route points at some other backend. Check `CUSTOM_PROVIDER_BASE_URL`.
- **Backend's `/health` check hangs:** some OpenAI-compatible servers (vLLM
  included) return HTTP 200 with an **empty body** on `/health` — this skill
  doesn't call `/health` directly, but if you extend it to poll one, don't
  call `.json()` on it.
- **Probe passes once, then silently starts failing:** the gateway container
  may not have picked up an updated `CUSTOM_PROVIDER_BASE_URL` — this skill
  always stops and restarts the container rather than assuming a running one
  has current config; confirm your `.env` change was saved before the run.
