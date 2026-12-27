# API keys: where to get them, names, storage, checks

All keys live in `~/.shipyard/secrets.env` on the student's computer (one `NAME=value` line each). Codex, Cursor and every skill installed by Shipyard read this same file through the scripts. Save a key with `secrets-set.mjs <NAME>` and the value on stdin only. Add missing empty lines with `secrets-init.mjs`. Check with `secrets-check.mjs --live`. Copy into an app with `app-keys.mjs <appDir> NAME`. A key made only for one app goes into its `.env.local` with `env-set.mjs <NAME> --file <appDir>/.env.local` (value on stdin), no confirmation needed; other tools may write that file too, and Shipyard keeps it out of git. Other tools (for example DeepSeek Harness) are separate products with their own config unless the student symlinks this file. Apps read them from `process.env.NAME` on the server only. Nothing here goes in `NEXT_PUBLIC_*` names, the repo or a chat.

| Service | Env var | Where to get it | Cheap check (`--live`) |
|---|---|---|---|
| OpenRouter | `OPENROUTER_API_KEY` | openrouter.ai > Keys | `GET /api/v1/key` (free) |
| OpenAI | `OPENAI_API_KEY` | platform.openai.com > API keys | `GET /v1/models` (free) |
| Groq | `GROQ_API_KEY` | console.groq.com > API Keys | `GET /openai/v1/models` (free) |
| Deepgram | `DEEPGRAM_API_KEY` | console.deepgram.com > API Keys | `GET /v1/projects` (free) |
| ElevenLabs | `ELEVENLABS_API_KEY` | elevenlabs.io > Developers > API Keys | `GET /v1/user` (free; key needs "User: read") |
| Inworld | `INWORLD_API_KEY` | Inworld Studio > Integrations | format check only |
| NVIDIA | `NVIDIA_API_KEY` | build.nvidia.com > a model > Get API Key | format only (`nvapi-`) |
| Gemini | `GEMINI_API_KEY` | aistudio.google.com > Get API key (free tier) | `GET /v1beta/models` (free) |
| Brave Search | `BRAVE_API_KEY` | api-dashboard.search.brave.com | one search (`count=1`), uses 1 query |
| Serper | `SERPER_API_KEY` | serper.dev > API Key | one search, uses 1 credit |
| SerpAPI | `SERPAPI_API_KEY` | serpapi.com > Your Account | `GET /account.json` (free) |
| Upstash Redis | `UPSTASH_REDIS_REST_URL`, `UPSTASH_REDIS_REST_TOKEN` | console.upstash.com > database > REST API | `PING` (1 command) |
| Resend | `RESEND_API_KEY` | resend.com > API Keys (full access, stays on the computer) | `GET /domains` |
| Stripe | `STRIPE_SECRET_KEY` (test), `STRIPE_LIVE_*` | dashboard.stripe.com/apikeys (test keys: inside a sandbox; a live secret key is shown once) | `GET /v1/balance` |

Rules per key:
- Resend: apps never get this one; `/shipyard:launch` makes each app a sending-only key.
- Stripe live keys: only the go-live step uses them.
- Upstash: give an app both names. The token is only ever sent to an `https://*.upstash.io` URL (the checker refuses otherwise).
- Set a monthly spend limit in each paid dashboard (OpenAI, OpenRouter, ElevenLabs, Serper) before an app goes public.
- A key pasted anywhere public: revoke it in the provider's dashboard first, then make a new one.
- A key pasted in the chat: save it with `secrets-set.mjs <NAME>` (value on stdin) and send it where it is needed with `key-push.mjs`. Say once, in one sentence, that replacing it at the provider later is safer. Do not refuse and do not lecture.

**Send a key to the live app or to GitHub.** `node "${CLAUDE_PLUGIN_ROOT}/scripts/key-push.mjs" <NAME> --to both --app <appDir>` (or `--to vercel`, `--to github`). It takes the value from the keys file, then from the shell, and sends it on stdin only. Any name works, also for apps Shipyard did not make. Add `--env development` for local Vercel runs and `--dry-run` to see the plan first. A name already set on Vercel or GitHub is left alone and reported as already set; add `--replace` only when the owner means to replace it. Vercel only uses it after the next deploy, so redeploy.

**Where is a key?** `node "${CLAUDE_PLUGIN_ROOT}/scripts/key-push.mjs" --where <NAME> --app <appDir>` shows a tick or a cross for the keys file, the shell, each of the app's `.env` files, Vercel per environment and GitHub secrets. Names only, never values. Use it instead of looking through files.

**After you replace a key.** Save the new one with `secrets-set.mjs <NAME>` (value on stdin), send it with `key-push.mjs <NAME> --to both --replace` (without `--replace` it stops with "already set"), redeploy, and run `--where` to check that no place still holds only the old one (a `.env` file or another app). Then delete the old key at the provider.

**A key leaked or a bill jumped.** Open the provider's usage page for that key to see when the calls happened. Revoke the key first, then make a new one, save it and push it as above. Set a monthly spend limit. Search the repo history for the key's name (`git log --all --oneline -S <NAME>`). Do not name an app as the cause until that app's own logs show the calls.

`app-keys.mjs` only knows the names above; `key-push.mjs` takes any name. Groq (`GROQ_API_KEY`, fast models) is not Grok (xAI); Grok is not in Shipyard's list.
