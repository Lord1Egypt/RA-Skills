# DOCX Writer — document builder

Builds a DOCX from Markdown-like text: headings, paragraphs, lists, quotes and code blocks become document styles. Works through zipfile and XML, without external libraries. Prints the structure before building. Use to hand a client a document. Works offline.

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

- Распознаёт заголовки, абзацы, маркированные списки, цитаты и блоки кода
- Собирает валидный .docx через zipfile и XML без сторонних библиотек
- Печатает структуру документа и выходит, не создавая файл
- Задаёт заголовок документа отдельным параметром
- Проверяет, что результат открывается как zip-архив с нужными частями

## Install

Copy the skill folder and run the script:

```bash
python3 scripts/docx_writer.py --demo
```

See `INSTALL.md` for details.

## Usage

```bash
python3 scripts/docx_writer.py --input doc.txt --output doc.docx
```
```bash
python3 scripts/docx_writer.py --input doc.txt --print-structure
```
```bash
python3 scripts/docx_writer.py --demo
```

## Exit codes

0 — успех; 2 — документ собран, но есть замечания к структуре; 1 — ошибка ввода


## Permissions

- **Read:** only the text passed by the caller (`--text`) and files named in explicit arguments;
- **Write:** only the report file at the path given in `--output` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## License

MIT. See `LICENSE`.
