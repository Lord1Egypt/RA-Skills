# Chinese Fortune Teller: Daily & Life Readings

An agent skill from ParallelU, using Qimen Dunjia (奇門遁甲): today's outlook, a decision you are weighing, your life chart, compatibility, dreams.

The chart is calculated on your machine by a small Python script. Your AI agent then writes the reading from the templates in [`references/`](references). No account, no server, no extra API key.

## What you can ask

| Reading | Try saying |
|---|---|
| Today or the next two hours | "What does my day look like?" 「今日運程如何？」 |
| A decision | "Should I accept the offer this week?" |
| Life chart | "Read my life chart: born 15 May 1990, 14:30, female." |
| Ideal partner | "What kind of partner suits me?" |
| Love timing by year | "Which years look good for love?" |
| Compatibility | "Are we a good match?" (needs both birth times) |
| Dream | "I dreamt about flooding last night. 解夢" |
| Self-reflection quiz | "Give me a quick self-reflection reading." |

Readings come in Chinese or English.

## Install

With the [skills](https://skills.sh) command line, which works with Claude Code, Codex, Cursor and other agents:

```bash
npx skills add ketherchau/chinese-fortune-teller
```

As a Claude Code plugin:

```text
/plugin marketplace add ketherchau/chinese-fortune-teller
/plugin install chinese-fortune-teller@parallelu
```

Or clone it into your agent's skills folder:

```bash
git clone https://github.com/ketherchau/chinese-fortune-teller ~/.claude/skills/chinese-fortune-teller
```

For Codex, use `~/.codex/skills/chinese-fortune-teller` instead.

### Requirements

Python 3.10 or newer and one library:

```bash
pip install sxtwl==2.0.7
```

`sxtwl` has no prebuilt package for some systems, including Apple Silicon Macs, so pip compiles it there. You then need a C++ compiler (on a Mac: `xcode-select --install`).

Check the install from the skill folder:

```bash
python3 scripts/test_reading.py
```

## Use the script on its own

```bash
python3 scripts/reading.py --at "1990-05-15 14:30" --gender female --lang en
```

It prints JSON with the four pillars (八字), the chart of the nine palaces, a score per direction, plum blossom hexagrams and, when `--gender` is given, the luck cycles. Leave out `--at` for the current moment.

## Privacy

The script makes no network requests. Your agent's model provider still sees what you type and the chart, as in any conversation.

## Limits

- Times are local clock time at the birthplace; there is no true solar time correction.
- Direction scores are a rough ranking. In this chart method the spirits 值符, 騰蛇 and 白虎 do not change them.
- Readings are for reflection and entertainment, not medical, legal or financial advice.

## Licence

[MIT-0](LICENSE): use it however you like, no credit required.

---

From [ParallelU](https://parallelu.novacolleague.com).
