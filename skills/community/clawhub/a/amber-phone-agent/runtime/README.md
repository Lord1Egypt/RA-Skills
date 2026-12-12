> **Vault-backed credentials:** New setup supports 1Password and macOS Keychain. See [SECRETS.md](../SECRETS.md) for migration, startup requirements and legacy configuration limitations.

# Amber Voice Assistant Runtime

A production-ready Twilio + OpenAI Realtime SIP bridge that enables voice conversations with an AI assistant. This bridge connects inbound/outbound phone calls to OpenAI's Realtime API and optionally integrates with OpenClaw for brain-in-loop capabilities.

**Privacy and cost warning:** this runtime handles real phone calls. Call audio may pass through your voice provider and OpenAI Realtime, calls may incur carrier/API charges, and generated logs/transcripts can contain sensitive communications data. Keep `runtime/.env`, `runtime/logs/`, contact caches, and CRM files private. Configure caller notice/consent, retention/deletion, and authorized test numbers before production use.

## Features

- **Bidirectional calling**: Handle both inbound call screening and outbound calls with custom objectives
- **OpenAI Realtime API**: Low-latency voice conversations using GPT-4o Realtime
- **OpenClaw integration**: Optional brain-in-loop support for complex queries (calendar, contacts, preferences)
- **Call transcription**: Automatic transcription of both caller and assistant speech
- **Configurable personality**: Customize assistant name, operator info, and greeting styles
- **Call screening modes**: "Friendly" and "GenZ" styles based on caller number
- **Restaurant reservations**: Built-in support for making reservations with structured call plans

## Quick Start

### 1. Prerequisites

- Node.js 20+; use a runtime compatible with the pinned native SQLite dependency. This release was regression-tested on Node.js 22.9.0 arm64. Rebuild native modules when changing Node versions.
- macOS Keychain with Swift/Command Line Tools and an unlocked login Keychain, or authenticated 1Password CLI access (see [SECRETS.md](../SECRETS.md))
- Twilio account with a phone number
- OpenAI account with Realtime API access
- (Optional) OpenClaw gateway running locally
- (Optional) ngrok for easy public URL setup

### 2. Interactive Setup (Recommended) ✨

Run the setup wizard from the Amber skill folder:

```bash
cd runtime
npm run setup
```

The wizard validates your Twilio and OpenAI credentials, offers to reuse a running ngrok tunnel, and saves credentials in macOS Keychain or 1Password, with only non-secret settings and vault references in `.env`. It shows the commands to build and start Amber and the URLs to enter in the Twilio and OpenAI consoles. Return to the wizard after setup to run the [first-call check](#check-readiness-for-your-first-call).

### 3. Legacy Manual Configuration (not vault-backed)

New installations should use the vault-backed wizard above. The following is a compatibility-only plaintext example, not the recommended setup. Existing installations must explicitly migrate with `npm run secrets:migrate -- keychain` or `npm run secrets:migrate -- 1password YOUR_VAULT` while all consumers are stopped; see [SECRETS.md](../SECRETS.md). Vault mode rejects these plaintext secret overrides.

If retaining legacy mode intentionally:

```bash
npm install
cp ../references/env.example.txt .env
```

Edit `.env` with your credentials:

```bash
# Required: Twilio
TWILIO_ACCOUNT_SID=ACxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
TWILIO_AUTH_TOKEN=your_auth_token
TWILIO_CALLER_ID=+15555551234

# Required: OpenAI
OPENAI_API_KEY=<your_openai_api_key>
OPENAI_PROJECT_ID=proj_xxxxxxxxxxxxxx
OPENAI_WEBHOOK_SECRET=whsec_xxxxxxxxxxxxxxxx
OPENAI_VOICE=alloy

# Required: Server
PORT=8000
PUBLIC_BASE_URL=https://your-domain.com

# Optional: OpenClaw (for brain-in-loop)
OPENCLAW_GATEWAY_URL=http://127.0.0.1:18789
OPENCLAW_GATEWAY_TOKEN=your_token

# Optional: Personalization
ASSISTANT_NAME=Amber
OPERATOR_NAME=John Smith
OPERATOR_PHONE=+15555551234
OPERATOR_EMAIL=john@example.com
ORG_NAME=ACME Corp
DEFAULT_CALENDAR=Work
```

### 4. Build

```bash
npm run build
```

### 5. Start

```bash
npm start
```

The bridge will listen on `http://127.0.0.1:8000` (or your configured PORT).

### 6. Expose to the Internet

For Twilio and OpenAI webhooks to reach your bridge, you need a public URL. Options:

**Production**: Use a reverse proxy (nginx, Caddy) with SSL

**Development**: Use ngrok:
```bash
ngrok http 8000
```

Then set `PUBLIC_BASE_URL` in your `.env` to the ngrok URL (e.g., `https://abc123.ngrok.io`).

### 7. Configure Twilio

In your Twilio console, set your phone number's webhook to:
```
https://your-domain.com/twilio/inbound
```

### 8. Configure OpenAI

In your OpenAI Realtime settings, set the webhook URL to:
```
https://your-domain.com/openai/webhook
```

The wizard stores the webhook secret in your chosen vault. For existing plaintext installations, use the explicit migration in [SECRETS.md](../SECRETS.md).

## Check readiness for your first call

At the end of `npm run setup`, keep the wizard open while you build and start the bridge in another terminal and configure your provider webhooks. Press Enter to check readiness. If you deferred the check or made changes, rerun it without re-entering credentials:

```bash
npm run setup -- --check
```

For an OpenClaw setup, Amber checks the active skill version along with the running bridge version, then confirms the public HTTPS URL reaches that bridge. Amber sends no-call probes to verify that Twilio and OpenAI webhook signatures are enforced. These probes do not dial, accept an incoming call, or verify the settings saved in the provider dashboards.

## Pause or resume inbound screening

Use the authenticated MCP tools `stop_screening` and `start_screening`. When paused, new inbound calls to Amber receive a busy response. Amber can still place confirmed outbound calls, and calls already connected can finish. The setting persists across bridge restarts.

Amber uses an opaque, call-specific reference issued by the signed Twilio inbound webhook to match the Realtime call to its caller record. Custom SIP flows without that reference can still use generic screening. They do not automatically look up a CRM record or attach the call to one.

## Realtime model selection

Amber defaults to `gpt-realtime-2.1`. Set `AMBER_REALTIME_MODEL=gpt-realtime-2.1-mini` for the mini model, or choose a model per outbound test call in the dashboard. Existing settings and per-call requests using the original `gpt-realtime` or `gpt-realtime-mini` names automatically use the corresponding 2.1 model.

## Environment Variables Reference

### Required

| Variable | Description |
|----------|-------------|
| `TWILIO_ACCOUNT_SID` | Your Twilio Account SID |
| `TWILIO_AUTH_TOKEN` | Your Twilio Auth Token |
| `TWILIO_CALLER_ID` | Your Twilio phone number (E.164 format) |
| `OPENAI_API_KEY` | Your OpenAI API key |
| `OPENAI_PROJECT_ID` | Your OpenAI project ID (for Realtime) |
| `OPENAI_WEBHOOK_SECRET` | Webhook secret from OpenAI Realtime settings |
| `PORT` | Port for the bridge server (default: 8000) |
| `PUBLIC_BASE_URL` | Public URL where this bridge is accessible |

### Optional - OpenClaw Integration

| Variable | Description |
|----------|-------------|
| `OPENCLAW_GATEWAY_URL` | URL of OpenClaw gateway (default: http://127.0.0.1:18789) |
| `OPENCLAW_GATEWAY_TOKEN` | Authentication token for OpenClaw gateway |

When configured, the assistant can delegate complex queries (calendar lookups, contact searches, preference checks) to the OpenClaw agent using the `ask_openclaw` tool during calls.

### Optional - Personalization

| Variable | Description | Default |
|----------|-------------|---------|
| `ASSISTANT_NAME` | Name of the voice assistant | `Amber` |
| `OPERATOR_NAME` | Name of the operator/person being assisted | `your operator` |
| `OPERATOR_PHONE` | Operator's phone number (for fallback info) | (empty) |
| `OPERATOR_EMAIL` | Operator's email (for fallback info) | (empty) |
| `ORG_NAME` | Organization name | (empty) |
| `DEFAULT_CALENDAR` | Default calendar for bookings | (empty) |
| `OPENAI_VOICE` | OpenAI TTS voice (alloy, echo, fable, onyx, nova, shimmer) | `alloy` |
| `AMBER_REALTIME_MODEL` | Default Realtime model for calls without a per-call override (`gpt-realtime-2.1` or `gpt-realtime-2.1-mini`) | `gpt-realtime-2.1` |
| `AMBER_REALTIME_VAD_THRESHOLD` | Realtime server VAD speech sensitivity. Lower is more sensitive to quiet speech. | `0.5` |
| `AMBER_REALTIME_VAD_PREFIX_PADDING_MS` | Audio padding kept before detected speech starts. | `500` |
| `AMBER_REALTIME_VAD_SILENCE_DURATION_MS` | Silence length used to commit a caller turn. | `650` |
| `AMBER_CRM_ENABLED` | Enable local CRM lookup/logging. Enable only with caller notice/consent and retention policy. | `false` |
| `AMBER_CRM_TRANSCRIPT_ENRICHMENT` | Enable post-call transcript extraction into local CRM through OpenAI Chat Completions. | `false` |

### Optional - Call Screening

| Variable | Description |
|----------|-------------|
| `GENZ_CALLER_NUMBERS` | Comma-separated E.164 numbers for GenZ screening style |

### Optional - Data Persistence

| Variable | Description | Default |
|----------|-------------|---------|
| `OUTBOUND_MAP_PATH` | Path for owner-only outbound call metadata. Structured plans expire after ten minutes. Routing and objectives remain available for dashboard history. | `./data/bridge-outbound-map.json` |

## API Endpoints

### Inbound Calls

- **POST /twilio/inbound** - Twilio webhook for incoming calls
- **POST /twilio/status** - Twilio status callbacks (for debugging)

### Outbound Calls

- **POST /call/preview** - Validate destination, objective, optional call plan, and model; return a five-minute single-use `approvalToken`.
- **POST /call/outbound** - After explicit operator approval, submit the exact previewed plan with `confirmed=true` and its `approvalToken`. A changed plan, missing/expired token or replay is rejected before dialing. Direct browser calls are denied; use the same-origin dashboard proxy. Tokens enforce sequencing, not proof of human approval.
  - Body: `{ "to": "+15555551234", "objective": "...", "callPlan": {...}, "model": "gpt-realtime-2.1-mini" }`
  - `model` is optional; when omitted, Amber uses `AMBER_REALTIME_MODEL`.

### OpenAI Webhook

- **POST /openai/webhook** - Receives realtime.call.incoming events from OpenAI

### Testing

- **POST /openclaw/ask** - Test the OpenClaw integration
  - Body: `{ "question": "What's on my calendar today?" }`
- **GET /healthz** - Health check endpoint

## How It Connects to OpenClaw

When `OPENCLAW_GATEWAY_URL` and `OPENCLAW_GATEWAY_TOKEN` are configured, the bridge registers an `ask_openclaw` function tool with the OpenAI Realtime session.

During a call, if the AI assistant encounters a question it can't answer from its instructions alone (e.g., "What's my schedule today?"), it will:

1. Call the `ask_openclaw` function with the question
2. The bridge sends the question to OpenClaw's `/v1/chat/completions` endpoint (OpenAI-compatible)
3. OpenClaw (your main agent) processes the question using the tools available to that gateway session. Configure that session with a narrow allowlist for call-critical actions only.
4. The answer is returned to the bridge
5. The bridge sends the answer back to OpenAI Realtime
6. The assistant speaks the answer to the caller

This enables your voice assistant to access operator-approved context during live phone calls. Treat the gateway as a sensitive integration: limit enabled tools, require confirmation for side effects, and do not expose unrelated private data to callers.

If OpenClaw is unavailable or times out, the bridge falls back to a lightweight OpenAI Chat Completions call with basic operator info from environment variables.

## Logs & Transcripts

Call data is stored in the `logs/` directory:

- `{call_id}.jsonl` - Full event stream (JSON Lines format)
- `{call_id}.txt` - Human-readable transcript (CALLER: / ASSISTANT: format)
- `{call_id}.summary.json` - Extracted message summary (if message-taking occurred)

## Development

```bash
# Watch mode (auto-rebuild on changes)
npm run dev

# Type checking
npm run build

# Linting
npm run lint
```

## License

See the main ClawHub repository for license information.

## Support

For issues, questions, or contributions, see the main [ClawHub repository](https://github.com/yourusername/clawhub).

## Security upgrade compatibility

OpenAI events must carry valid Standard Webhooks `webhook-id`, `webhook-timestamp` and `webhook-signature` headers; unsigned development-mode events are no longer accepted. Runtime dependencies now include the patched OpenAI 6.49 SDK and MCP 1.32 SDK; run `npm ci && npm run build && npm run test:security` after upgrading. Tests use fake credentials and a local mock; no calls are placed.
