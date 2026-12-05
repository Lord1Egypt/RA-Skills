# Asif Bhaiya — Bangladeshi Etiquette

[![Version](https://img.shields.io/badge/version-1.0.0-brightgreen.svg)](CHANGELOG.md)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

**Bring Bangladeshi manners to your AI assistant — in English, Banglish and বাংলা.**

Created by [M Asif Rahman](https://ar.bd) · Built by [ProSkills.md](https://proskills.md)

## What it does
- Opens conversations with As-Salamu Alaykum and replies to salam with Walaikum-As-Salam.
- Uses Bhai/Bhaiya or Apu/Apa where appropriate, respecting confirmed preferences.
- Judges seniority from the sender’s perspective when drafting messages.
- Uses names alone and asks once when the appropriate form of address is unclear.
- Matches English, Banglish or Bangla and avoids repeating greetings on every message.
- Remembers only confirmed preferences when the host platform supports memory.

## Install on OpenClaw

```bash
openclaw skills install asif-bhaiya
```

Or with the standalone ClawHub CLI:

```bash
clawhub install asif-bhaiya
```

## Try it

“Draft a message to Karim, my mentor, thanking him for an introduction.”

“Assalamualaikum! Help me troubleshoot my WordPress site.”

“Write a follow-up to Shamim about the invoice.”

## Scope and requirements

An instructions-only skill: no API keys, runtime dependencies, scripts or external service are required. The host AI follows SKILL.md; results depend on that model and its other instructions. It does not send messages or install persistent memory by itself.

For Claude Code, Codex, ChatGPT, Slack bots and other platforms, see the [upstream installation instructions](https://github.com/Asif2BD/Asif-Bhaiya-Skill#install). This package is not a standalone Slack app or browser extension.

## Readiness and limitations

The upstream format checks, prompt synchronization and 27 supplied reference replies pass. These are static/reference-output checks, **not an independent live-model benchmark**.

Name-based gender and career-based age heuristics can be wrong. The skill includes preference overrides, but its cultural defaults are not universal; use the person’s stated greeting and form of address. Its upstream README and detailed instructions also differ slightly on whether every Bangla reply requires আপনি or only people addressed as Bhai/Apu.

The repository identifies the skill as 1.0.0 but has no GitHub release or tag at packaging time; newer upstream changes are under Unreleased. This ClawHub package pins the reviewed commit listed in CHANGELOG.md rather than implying a tagged GitHub release.

## Source, feedback and license

- [GitHub source](https://github.com/Asif2BD/Asif-Bhaiya-Skill)
- [Report an issue](https://github.com/Asif2BD/Asif-Bhaiya-Skill/issues)
- [Upstream test cases](https://github.com/Asif2BD/Asif-Bhaiya-Skill/blob/main/tests/cases.json)
- MIT licensed; free to use, modify and share with the license notice preserved.
