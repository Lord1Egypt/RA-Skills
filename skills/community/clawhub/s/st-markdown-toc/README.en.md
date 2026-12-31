# Оглавление Markdown — markdown-toc

S.T. skill from the "Операционка" block (ops).

Строит оглавление для Markdown-файла или папки документов: заголовки, якоря, уровни вложенности, вставка между маркерами.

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

- сбор заголовков и генерация ссылок-якорей
- вставка оглавления между маркерами <!-- toc -->/<!-- /toc --> или в начало файла
- построение оглавления по папке с относительными ссылками
- проверка существующих якорей и битых ссылок внутри документа

## Install

```bash
cp -r markdown-toc ~/.agents/skills/
python3 markdown-toc/scripts/markdown_toc.py --self-test
```

## Examples

```bash
python3 scripts/markdown_toc.py --file doc.md --insert
python3 scripts/markdown_toc.py --dir docs/ --out toc.md
```


## Permissions

- **Read:** only the file passed by the caller (`--file`), read-only;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## License

MIT
