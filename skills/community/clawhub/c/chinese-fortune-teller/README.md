<p align="center"><img src="https://raw.githubusercontent.com/ketherchau/chinese-fortune-teller/main/docs/logo.png" alt="ParallelU compass" width="120"></p>

<h1 align="center">Chinese Fortune Teller</h1>

<p align="center"><sub>奇門算命師</sub></p>

<p align="center">
  <b>English</b> ·
  <a href="https://github.com/ketherchau/chinese-fortune-teller/blob/main/docs/README.zh-TW.md">繁體中文</a> ·
  <a href="https://github.com/ketherchau/chinese-fortune-teller/blob/main/docs/README.zh-CN.md">简体中文</a> ·
  <a href="https://github.com/ketherchau/chinese-fortune-teller/blob/main/docs/README.ja.md">日本語</a> ·
  <a href="https://github.com/ketherchau/chinese-fortune-teller/blob/main/docs/README.ko.md">한국어</a> ·
  <a href="https://github.com/ketherchau/chinese-fortune-teller/blob/main/docs/README.es.md">Español</a> ·
  <a href="https://github.com/ketherchau/chinese-fortune-teller/blob/main/docs/README.fr.md">Français</a> ·
  <a href="https://github.com/ketherchau/chinese-fortune-teller/blob/main/docs/README.de.md">Deutsch</a> ·
  <a href="https://github.com/ketherchau/chinese-fortune-teller/blob/main/docs/README.pt-BR.md">Português</a> ·
  <a href="https://github.com/ketherchau/chinese-fortune-teller/blob/main/docs/README.vi.md">Tiếng Việt</a>
</p>

<p align="center"><b>No horoscope app. Ask your agent, and get a reading from a real chart.</b></p>

<p align="center">An agent skill for Qimen Dunjia (奇門遁甲) and BaZi (八字): your day, a decision, your life chart, a match or a dream. The chart is calculated on your machine; your agent writes the reading, in your language.</p>

<p align="center">
  <a href="#quick-start">Quick start</a> ·
  <a href="https://github.com/ketherchau/chinese-fortune-teller/blob/main/SKILL.md">The skill</a> ·
  <a href="#just-talk">What you can ask</a> ·
  <a href="#privacy">Privacy</a> ·
  <a href="https://parallelu.vitapia.app">ParallelU</a>
</p>

<p align="center"><a href="https://github.com/ketherchau/chinese-fortune-teller/blob/main/docs/hero.mp4"><img src="https://raw.githubusercontent.com/ketherchau/chinese-fortune-teller/main/docs/hero.webp" width="720" alt="Asking what the day looks like: the nine-palace chart fills in and the strongest directions light up"></a></p>

<p align="center"><sub>The chart shown is the script's output for 16 Dec 2026, 09:00. The reply is a shortened example.</sub></p>

## Why Chinese Fortune Teller?

Ask a chatbot for a Qimen reading and it has no chart to read, so it fills the gap with guesses. This skill gives your agent the real chart first: a small Python script works it out, and your agent reads it with tested prompt templates.

- **No app, no account.** Works in Claude, Claude Code, Codex, Cursor and any agent that supports skills.
- **Calculated, not guessed.** Your agent may use only the stems, stars, doors and spirits the script returns, and a severe warning outranks a high score.
- **Stays on your machine.** The script makes no network requests. No server and no API key.

<a id="quick-start"></a>
## Quick start

| Setup | Best for | How to start |
|---|---|---|
| **Skills command** | Claude Code, Codex, Cursor and other agents that support skills | `npx skills add ketherchau/chinese-fortune-teller` |
| **Claude Code plugin** | Managing it with `/plugin` | `/plugin marketplace add ketherchau/chinese-fortune-teller`, then `/plugin install chinese-fortune-teller@parallelu` |
| **Skills folder** | Any agent that reads a skills folder | `git clone https://github.com/ketherchau/chinese-fortune-teller ~/.claude/skills/chinese-fortune-teller` (Codex: `~/.codex/skills/`) |
| **No agent** | Nothing to install (sign-in needed) | [parallelu.vitapia.app](https://parallelu.vitapia.app) |

> **One library:** Python 3.10 or newer, plus `pip install sxtwl==2.0.7`. Some systems, including Apple Silicon Macs, compile it and need a C++ compiler (on a Mac: `xcode-select --install`). Your agent asks before installing anything.

<a id="get-started"></a>
## Get started, step by step

Each step can be said to your agent as it is.

1. **Install the skill:** `npx skills add ketherchau/chinese-fortune-teller`
2. **Add the library:** "Install what the fortune teller skill needs."
3. **Test it:** "Run the fortune teller's self-test." (`python3 scripts/test_reading.py` in the skill folder)
4. **Create a space:** "Create the interactive 奇門算命師 space." Only if your agent can build apps or spaces.
5. **Ask about today:** "What does my day look like?"
6. **Go deeper:** "Read my life chart: born 15 May 1990, 14:30, female."

Or paste this once:

```text
Install the chinese-fortune-teller skill (https://github.com/ketherchau/chinese-fortune-teller), check that it works, create its interactive space if you can, then give me today's reading. Ask before installing anything.
```

- Give your exact birth time if you know it. If you don't, say so: the reading is much less reliable, and your agent should never guess one.
- Birth times are local clock time where you were born.

<a id="just-talk"></a>
## Just talk to your agent

<table>
  <tr>
    <td width="25%" align="center" valign="top"><img src="https://raw.githubusercontent.com/ketherchau/chinese-fortune-teller/main/docs/card-today.jpg" alt="Sunrise over mountains with a compass" width="100%"><br><b>Today</b><br><sub>"What does my day look like?"<br>「今日運程如何？」</sub></td>
    <td width="25%" align="center" valign="top"><img src="https://raw.githubusercontent.com/ketherchau/chinese-fortune-teller/main/docs/card-decision.jpg" alt="A forked path lit by two lanterns" width="100%"><br><b>A decision</b><br><sub>"Should I accept the offer this week?"</sub></td>
    <td width="25%" align="center" valign="top"><img src="https://raw.githubusercontent.com/ketherchau/chinese-fortune-teller/main/docs/card-match.jpg" alt="Two koi circling each other" width="100%"><br><b>Compatibility</b><br><sub>"Are we a good match?"</sub></td>
    <td width="25%" align="center" valign="top"><img src="https://raw.githubusercontent.com/ketherchau/chinese-fortune-teller/main/docs/card-dream.jpg" alt="A crescent moon above a wave" width="100%"><br><b>Dreams</b><br><sub>"I dreamt about flooding. 解夢"</sub></td>
  </tr>
</table>

| You say | Your agent does |
|---|---|
| "What does my day look like?" | Charts the current two-hour slot, ranks the directions and writes your outlook |
| "Should I accept the offer this week?" | Charts the moment you ask and reads it for your question |
| "Read my life chart: born 15 May 1990, 14:30, female." | Reads your four pillars, life chart (終身盤) and luck cycles |
| "What kind of partner suits me?" | Describes your ideal partner from your birth chart |
| "Which years look good for love?" | Goes through your love timing year by year |
| "Are we a good match?" | Charts both people and compares them; needs both birth times |
| "I dreamt about flooding last night. 解夢" | Reads the dream with plum blossom hexagrams |
| "Give me a quick self-reflection reading." | Asks a few either/or questions, then reads your answers |
| "Show it as a page." | Draws the nine-palace board, reading cards and a directions table |

- **Cards, tables or plain text.** Where your agent can show a page (artifact, canvas, browser), `scripts/render.py` draws the board, the reading as cards and a ranked directions table. In chat it uses Markdown tables; elsewhere, short lists.
- **Any language.** The templates are in Chinese and English; your agent writes in yours and keeps Qimen and BaZi terms in Chinese characters with a short explanation.

### The interactive space

If your agent can build apps or spaces, it offers to create one at install, and only on your yes.

- **Four tabs:** 命盤 (chart), 方位 (directions), 解讀 (readings) and 問事 (ask), labelled in your language.
- **Ask inside it:** your question waits as 等候解讀中. Your agent checks about every 15 minutes and puts the answer in the same place, so answers are not instant.
- **One space, real readings:** reinstalling updates the space you have, and it starts with a real reading, never demo data.

Without app support, your agent shows the visual page instead.

### How a reading is made

```mermaid
flowchart LR
  A[You ask] --> B["reading.py<br>calculates the chart"]
  B --> C["Agent picks a<br>template in references/"]
  C --> D[Reading in your language]
```

Run the script yourself to see what your agent sees:

```bash
python3 scripts/reading.py --at "1990-05-15 14:30" --gender female --lang en
```

It prints JSON with the four pillars (八字), the nine palaces, a score and pattern notes (格局) per direction, plum blossom hexagrams and, with `--gender`, the luck cycles. Leave out `--at` for the current moment.

<a id="privacy"></a>
## Privacy and honest limits

### What stays on your machine
- **The chart:** the script works offline, with no account and no server.
- **The visual page:** one self-contained file that runs no scripts and is blocked from loading anything from the web.

### Honest limits
- **Your model provider sees your chat** with your agent, including the chart and any birth details.
- **The space keeps your questions,** and any birth details you give with them, in your agent's app. Don't enter passwords or other secrets.
- **No true solar time correction.** Times are taken as local clock time.
- **Scores are a rough ranking.** A severely inauspicious pattern such as 六儀擊刑 goes under cautions whatever the score.
- **For reflection and entertainment,** not medical, legal or financial advice.

## Licence

[MIT-0](https://github.com/ketherchau/chinese-fortune-teller/blob/main/LICENSE): use it however you like, no credit required.

---

<p align="center">From <a href="https://parallelu.vitapia.app">ParallelU</a>.<br><sub>Card art and header background made with <a href="https://gemini.google.com/">Gemini</a>; header animated with <a href="https://github.com/heygen-com/hyperframes">HyperFrames</a>.</sub></p>
