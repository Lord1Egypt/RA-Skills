# Summarize — text summary

Summarises a long text: splits it into sentences, scores them by meaningful-word frequency and position, picks the main theses, builds a heading outline. Returns a Markdown summary with compression ratio. Use to condense a document, letter or article. Works offline.

## Free, forever

The Free tier is open to everyone, forever — no key, no card. A star and a review are
not a paywall, they are a bonus on top:

| Action | What you get | How it is verified |
|---|---|---|
| ⭐ GitHub star | +1 month of Pro (all skills and recipes) | automatically, in 2 seconds |
| 📝 Catalogue review or a case post | Lifetime at 50 % off — a 9 950 ₽ promo code | manually: link or screenshot |
| 🐛 Case study or bug report | Pro forever | manually: an issue or a public case |

Claim a bonus: https://st-skills.ru/reward/
Repository: https://github.com/Stason1985/st-skills

## Features

- Делит текст на предложения и отсекает стоп-слова (в том числе английские)
- Считает частотность значимых слов и ранжирует предложения
- Учитывает позицию предложения: первые и последние строки весят больше
- Выбирает заданное число тезисов и сохраняет их порядок
- Собирает оглавление по заголовкам Markdown

## Install

Copy the skill folder and run the script:

```bash
python3 scripts/text-summarizer.py --demo
```

See `INSTALL.md` for details.

## Usage

```bash
python3 scripts/text-summarizer.py --text doc.txt --sentences 5
```
```bash
python3 scripts/text-summarizer.py --text doc.txt --outline --out summary.md
```
```bash
python3 scripts/text-summarizer.py --demo
```

## Exit codes

0 — успех; 2 — в тексте не нашлось подходящих предложений; 1 — ошибка ввода


## Permissions

- **Read:** only the text passed by the caller (`--text`) and files named in explicit arguments;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## License

MIT. See `LICENSE`.
