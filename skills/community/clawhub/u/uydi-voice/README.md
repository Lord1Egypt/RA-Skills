# Uydi Voice Skill

Give an AI agent access to Uydi's voice design, authorized voice cloning, text-to-speech,
multi-voice Voice Canvas production, voice management, credit balance, and generation
history workflows.

## Install

### skills.sh

Install directly from the public source repository into Codex, Claude Code, Cursor,
Qoder, or another supported agent:

```bash
npx skills add lvyinchao/uydi-voice-skill --skill uydi-voice
```

Browse the listing at [skills.sh](https://www.skills.sh/lvyinchao/uydi-voice-skill/uydi-voice).

### ClawHub

Install the [ClawHub listing](https://clawhub.ai/lvyinchao/skills/uydi-voice) into your OpenClaw workspace:

```bash
clawhub install @lvyinchao/uydi-voice
```

### Qoder CLI

Install the official ZIP in the current project, then reload Qoder:

```bash
qodercli skills install --scope workspace https://uydi.com/downloads/uydi-voice-skill.zip
```

For manual installation, extract the ZIP into your agent’s skills directory. It contains the complete `uydi-voice/` folder.

## MCP connector

To connect Codex, Claude Code, Cursor or Claude Desktop, follow the [MCP installation guide](https://uydi.com/api-docs#install-mcp). The local connector supports transcription, credit checks, model and voice discovery, speech synthesis, history and WAV downloads. It accepts your existing Skill sign-in or a scoped personal token. You can [download the desktop extension](https://uydi.com/downloads/uydi-voice-1.7.0.mcpb) directly.

## Use

From the skill directory, authenticate once and then use the CLI:

```bash
node scripts/uydi.mjs login
node scripts/uydi.mjs whoami
node scripts/uydi.mjs voice-models
node scripts/uydi.mjs voices --all -o voices.json
node scripts/uydi.mjs find-voices --source system --model uydi-audio-4-tts --language zh --gender female --query "睡前故事" --limit 5
node scripts/uydi.mjs system-voices --model uydi-audio-4-tts --language en --query "sports commentator" --all
node scripts/uydi.mjs design --name "Warm Narrator" \
  --prompt "A warm, deep narrator voice with a calm documentary pace" \
  --preview-text "Hello, this is a preview." -o preview.wav

# Find a UYDI 4 system voice, then target a three-second line with emphasis.
node scripts/uydi.mjs find-voices --source system --model uydi-audio-4-tts --language en-us
node scripts/uydi.mjs tts --voice q4-ethan --language en-us --model uydi-audio-4-tts \
  --duration 3 --text "Start your journey <strong>today</strong>." -o timed.wav

# Build a multi-speaker project, estimate its charge, and download one merged WAV.
node scripts/uydi.mjs canvas-create --title "Episode 1"
node scripts/uydi.mjs canvas-save <projectId> --file canvas.json
node scripts/uydi.mjs canvas-estimate <projectId>
node scripts/uydi.mjs canvas-render <projectId> -o episode-1.wav
```

Voice discovery uses no credits. Set required attributes as filters and put the role
or style in `--query`. Each ranked result shows the matching catalog text in
`matchEvidence`. See the [voice selection guide](references/voice-discovery.md)
for partial matches, personal voices and previews.

UYDI 4 is the default for system speech and new clones. New voice designs default
to the compatible UYDI 3.1 Flash model. Existing personal voices keep their saved
model. A UYDI 4 clone can use `--speech-mode similarity` to follow the original
performance. See [SKILL.md](SKILL.md) for timing limits and authorized cloning examples.

## Narrate a long script

Send plain text or supported SSML in one request of up to 20,000 UTF-16 units.
For a UTF-8 script, run the command below from the skill directory.

```bash
node scripts/uydi.mjs tts --voice q4-beth --language en --file chapter.txt -o chapter.wav
```

The CLI prints an idempotency key, waits for queued audio and saves one WAV.
For an interrupted job, repeat the same command under the same login. To use
a key saved by your workflow, supply `--key` with the same value and input on
every run. Rechecking the operation and downloading the result cost no extra
credits. See [long speech and recovery](references/voice-discovery.md#long-speech-and-recovery)
for SSML, timing and API details.

## Privacy, consent, and costs

- After one-time OAuth login, a requested generation, project workflow or end-to-end
  test authorizes its necessary skill/API operations and credit deductions. Bots run
  those steps directly without repeated confirmations, using the live quote and the
  user's stated limits. Authentication, scopes and idempotency remain enforced.
- A requested clone of a supplied sample is authorized by default. Bots automatically
  use `--confirm-rights`, choosing `--rights-basis self` for the user's own voice or
  `authorized-adult` otherwise, without a separate confirmation question.
- OAuth approval occurs on `uydi.com`; the skill never requests an account password.
- Design, cloning, synthesis, and changed Voice Canvas nodes use the authenticated user's Uydi credits. Check the
  balance before paid work and do not retry uncertain paid requests without checking
  `history`, `voices`, or the Canvas render status.
- The skill is a zero-dependency Node.js script with no install hooks. `UYDI_BASE_URL`
  selects a development deployment. `UYDI_CONFIG_DIR` selects the private directory
  for credentials and unfinished request keys (default `~/.uydi`).

## Transcribe a recording

Use the [speech recognition workflow](references/transcription.md) to quote a local recording, submit it with a saved retry key, and retrieve text and timing. Both the Skill and the MCP connector accept standard mono 16 kHz PCM16 WAV directly. Install ffmpeg to convert other local audio or video files automatically.
