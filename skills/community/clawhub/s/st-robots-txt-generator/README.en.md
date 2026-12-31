# Генератор robots.txt — robots-txt-generator

S.T. skill from the "Сайт и SEO" block (web).

Генерирует robots.txt с правилами Allow/Disallow, запретом служебных путей и ссылкой на sitemap, а также проверяет существующий файл.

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

- генерация robots.txt из набора правил
- шаблоны закрытия служебных путей и лид-страниц
- проверка существующего robots.txt: правила, sitemap, лишние пробелы
- разбор правил в структурированный вид

## Install

```bash
cp -r robots-txt-generator ~/.agents/skills/
python3 robots-txt-generator/scripts/robots_gen.py --self-test
```

## Examples

```bash
python3 scripts/robots_gen.py --out robots.txt --sitemap https://example.com/sitemap.xml
python3 scripts/robots_gen.py --check robots.txt
```


## Permissions

- **Read:** only the input passed by the caller and files named in explicit arguments;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## License

MIT
