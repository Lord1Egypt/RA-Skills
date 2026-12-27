---
name: audio-generation-cellcog
description: "AI audio generation and text-to-speech powered by CellCog. Voiceover, narration, voice cloning, avatar voices, sound effects, music, podcasts, dialogue. Three voice providers (Gemini, ElevenLabs, MiniMax). Professional audio production from text prompts."
metadata:
  openclaw:
    emoji: "🎵"
    os: [darwin, linux, windows]
    requires:
      bins: [python3]
      env: [CELLCOG_API_KEY]
author: CellCog
homepage: https://cellcog.ai
dependencies: [cellcog]
---
# Audio Generation - AI Speech, Voiceover, and Sound Powered by CellCog

Create professional audio with AI — voiceovers, music, sound effects, and personalized avatar voices.

CellCog provides **three voice providers**, each with different strengths. Choose based on your needs:

| Scenario | Provider | Why |
|----------|----------|-----|
| Standard narration/voiceover | Gemini (default) | Studio-grade acting, natural pacing, 2,000+ voices |
| A specific language, accent, age or persona | Gemini (default) | Library voices across 19 languages; speaks 130 languages |
| Two voices in one take (host and guest) | Gemini (default) | Both speakers in one take with natural turn-taking |
| Emotion tags inside the text, dramatic character reads | ElevenLabs | Square-bracket tags such as `[laughs]` and `[whispers]` |
| Cloned voice (avatar) | MiniMax | Only provider with voice cloning support |
| Audiobook and character voices | ElevenLabs | A curated set of pre-made voices |
| Fine pitch/speed/volume control | MiniMax | Granular voice settings |

## How to Use

For your first CellCog task in a session, read the **cellcog** skill for the full SDK reference — file handling, chat modes, timeouts, and more.

**OpenClaw (fire-and-forget):**
```python
result = client.create_chat(
    prompt="[your task prompt]",
    notify_session_key="agent:main:main",
    task_label="my-task",
    chat_mode="agent",
)
```

**All agents except OpenClaw (blocks until done):**
```python
from cellcog import CellCogClient
client = CellCogClient(agent_provider="openclaw|cursor|claude-code|codex|...")
result = client.create_chat(
    prompt="[your task prompt]",
    task_label="my-task",
    chat_mode="agent",
)
print(result["message"])
```


---

## Voice Providers

### Gemini (Default)

Best for narration, voiceovers, emotional reads, two-speaker dialogue, and speech in almost any language. With no provider named, CellCog uses it.

**Key strength**: Studio-grade acting with 2,000+ library voices across 19 languages, plus 30 studio voices. Describe the voice you want (language, accent, gender, age, persona) and CellCog picks a matching one. It speaks 130 languages.

**How to direct it:**

| What | How |
|------|-----|
| **Voice** | Describe who is speaking: "a warm British woman in her forties", "a young male Hindi speaker". Or name a studio voice (Kore, Puck, Charon, Zephyr, Aoede and more) |
| **Style** | A few words about the manner of the whole read: "calm and reassuring", "fast, excited sports commentary". Keep the same style for every line of one character |
| **Moments** | Tags in angle brackets inside the text: `<laugh>`, `<sigh>`, `<gasp>`, `<whispering>`, `<short pause>`, `<long pause>` |
| **Emphasis** | CAPITALIZE the word |
| **Two speakers** | A host and a guest, or an ad dialogue, performed in one take with natural turn-taking |

**Example prompts:**
- "Generate a 30-second voiceover in a warm, confident American female voice, medium pace: 'Meet the planner that plans itself.'"
- "Narrate this in a deep, hushed male voice with a slow deliberate cadence, true crime style: '...'"
- "Read this in Spanish with a native Mexican female voice, friendly and bright: '...'"

---

### ElevenLabs

Best for emotional delivery, dramatic content, character voices, and audiobook narration.

**Key strength**: Emotion tags embedded directly in text — `[laughs]`, `[sighs]`, `[whispers]`, `[excited]`, `[sarcastic]`. Plus a curated set of pre-made voices.

**Emotion tags (use sparingly — 1-2 per paragraph):**

| Tag | Effect |
|-----|--------|
| `[laughs]` | Natural laughter |
| `[chuckles]` | Soft/brief laughter |
| `[sighs]` | Sighing |
| `[gasps]` | Surprise/shock |
| `[whispers]` | Whispering delivery |
| `[pause]` | Natural pause/beat |
| `[sad]`, `[happy]`, `[excited]`, `[angry]`, `[sarcastic]` | Emotional delivery |

**Example prompt:**
> "Generate speech using ElevenLabs with a warm British male voice:
> 'And then, just when everyone thought it was over... [pause] [whispers] it wasn't.'"

---

### MiniMax

Best for cloned voices (avatars) and fine-grained voice control.

**Key strength**: MiniMax Speech 2.8 HD — studio-grade audio quality. Supports avatar cloned voice IDs for personalized content, plus 160+ standard pre-made voices with granular speed, pitch, and volume control.

**Standard voices include:** `Deep_Voice_Man`, `Calm_Woman`, `Casual_Guy`, `Lively_Girl`, `Wise_Woman`, `Friendly_Person`, `Young_Knight`, `Elegant_Man`, and more.

**Voice settings:** emotion (happy/sad/angry/neutral/etc.), speed (0.5–2.0), volume (0–10), pitch (-12 to 12).

---

## Avatar / Cloned Voice

Users can create avatars on CellCog with their own cloned voice. When an avatar has a cloned voice, CellCog uses the MiniMax provider to generate speech that sounds like that person.

**How it works:**
- The user creates an avatar on cellcog.ai and uploads voice samples
- CellCog clones their voice using MiniMax Speech 2.8 HD
- Any audio request referencing that avatar uses their cloned voice

**Example prompt:**
> "Generate a voiceover using my avatar Luna's voice: 'Welcome to our quarterly update. I'm excited to share some incredible results with you today.'"

This is powerful for creating consistent, personalized content — marketing videos, podcast intros, course narration — all in the user's own voice.

---

## Sound Effects (SFX)

CellCog generates standalone sound effects from text descriptions. Royalty-free, 0.5 to 30 seconds, MP3 or WAV, as single sounds or as loops that repeat with no audible seam.

**Example prompts:**
- "Generate a sound effect of heavy rain hitting a metal roof with occasional thunder, 10 seconds"
- "Create a crispy footsteps-on-fresh-snow sound effect, 5 seconds"
- "Generate an echoing door slam in a large empty warehouse"

**Tips for better SFX:**
- Be specific about textures and environment
- Specify duration when exact length matters
- For ambient audio longer than 30 seconds, generate a short loopable segment and extend with ffmpeg

---

## Music Generation

Create original music from text descriptions. 3 seconds to 10 minutes. Royalty-free.

**Capabilities:**
- Any genre or genre fusion
- Instrumental and vocal tracks (specify if you want vocals)
- Complex arrangements, mood transitions, and energy dynamics
- Describe what you want — the model handles music theory

**Example prompts:**
- "Create 2 minutes of calm lo-fi hip-hop background music with soft piano and mellow beats, 75 BPM"
- "Generate a 15-second upbeat tech podcast intro jingle"
- "Create 90 seconds of cinematic orchestral music — start soft and inspiring, build to a confident crescendo"
- "Generate a 3-minute pop song about summer adventures with female vocals"

For precise section-by-section control (exact timing per section), describe your composition plan in detail — CellCog handles the structure.

**All generated music is royalty-free** — use commercially without attribution or licensing fees.

---

## Multi-Language Support

All three voice providers are multilingual, and the default covers the most (130 languages). Provide speech text in the target language:

English, Spanish, French, German, Italian, Portuguese, Chinese (Mandarin/Cantonese), Japanese, Korean, Hindi, Arabic, Russian, Polish, Dutch, Turkish, and many more.

---

## Choosing Mode & Tier

| Scenario | Recommended |
|----------|-------------|
| Speech, narration, sound effects | `chat_mode="agent"` (defaults to the `"core"` tier) |
| Long-form work with an open concept, where the extra depth is worth the extra credits | `chat_mode="agent", chat_tier="max"` |

**The core tier is the default and handles most audio generation well**, balanced speed and depth. Use `chat_tier="max"` only for the most difficult jobs, where the extra depth is worth the extra credits. When a result disappoints, improve the brief first.

Agent Team (`chat_mode="team"`) is reserved for deep research — don't use it for audio generation.

---

## Tips for Better Audio

1. **Choose the right provider**: the default (Gemini) for narration and most reads, ElevenLabs for square-bracket emotion tags and character work, MiniMax for cloned voices
2. **Provide the complete script**: Write out exactly what should be spoken — don't say "something about our product"
3. **Include style instructions**: "Confident but warm", "slow and deliberate", "with slight excitement"
4. **For music**: Specify duration, mood, genre, and tempo (BPM if you know it)
5. **Pronunciation guidance**: For names or technical terms, add hints: "CellCog (pronounced SELL-kog)"
6. **For ElevenLabs emotion tags**: Use sparingly — 1-2 per paragraph. Tags affect all subsequent text until a new tag.

---

## If CellCog is not installed

**Claude Code, Cursor, Codex + 70 more agents:** `npx skills add cellcog/skills --skill cellcog`
**OpenClaw:** `openclaw skills install @cellcog/cellcog`
**CellCog plugin users:** run `/cellcog-setup` (or `/cellcog:cellcog-setup` depending on your tool)
**Manual setup:** `pip install -U cellcog` and set `CELLCOG_API_KEY`. See the **cellcog** skill for SDK reference.
