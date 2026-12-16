---
name: chinese-fortune-teller
license: MIT-0
metadata:
  openclaw:
    requires:
      bins: [python3]
description: Chinese fortune telling from ParallelU, using Qimen Dunjia (奇門遁甲) and BaZi - daily or two-hour outlook, lucky directions, a question about a decision, life chart (終身盤), relationship compatibility, ideal partner, love timing, dream interpretation. Use when the user asks for a fortune, horoscope-style or BaZi/Qimen reading, 運程, 奇門, 八字 or 解夢.
---

# Chinese Fortune Teller

The script calculates the chart on this machine. You write the reading from it.

## 1. Get what you need

| Reading | Ask for | Chart time (`--at`) | Template in `references/` |
|---|---|---|---|
| Today / next two hours | nothing | omit (now) | `daily` |
| A question or decision | the question | omit (now) | `question`, then `deep-follow-up` if they want depth |
| Life chart | birth date, time, gender | birth | `life` |
| Ideal partner | birth date, time, gender | birth | `ideal-partner` |
| Love timing, year by year | birth date, time, gender | birth | `destiny-timing` |
| Compatibility | both people's birth date, time, gender | run once per person | `compatibility` |
| Dream | the dream, any sign noticed on waking | omit (now), or when they woke | `dream` |
| Short self-reflection quiz | ask them a few either/or questions | omit (now) | `quiz` |

Birth times are local clock time at the birthplace. If the user does not know the time, say the reading will be much less reliable.

## 2. Run the script

```bash
python3 <this skill's folder>/scripts/reading.py --at "1990-05-15 14:30" --gender female --lang en
```

`--lang zh` for Chinese. If it reports a missing dependency, tell the user the `pip install` command and ask before installing.

## 3. Write the reading

- Read `references/<name>.zh.md` for Chinese, `references/<name>.en.md` otherwise, and follow it.
- Fill its `{placeholders}` from the script's JSON (`{language}` is the user's language).
- Where a template asks for JSON output, write the same sections as readable headings instead.
- Use only symbols that appear in the script output. Never invent stems, stars, doors or spirits.
- `palace_scores` (0-100) ranks directions; `hexagrams` is for dream readings.
- Say once that this is for reflection and entertainment, not medical, legal or financial advice.
