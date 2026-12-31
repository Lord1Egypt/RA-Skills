# Черновик рассылки — newsletter-draft-writer

S.T. skill from the "Контент и текст" block (content).

Собирает черновик email-рассылки или дайджеста из структурированного JSON: тема, преамбула, блоки новостей, финальный призыв.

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

- сборка письма из JSON с блоками
- контроль длины темы и преамбулы
- автогенерация HTML-версии без внешних библиотек
- чек-лист готовности: тема, преамбула, CTA, ссылки, контакты

## Install

```bash
cp -r newsletter-draft-writer ~/.agents/skills/
python3 newsletter-draft-writer/scripts/newsletter_draft.py --self-test
```

## Examples

```bash
python3 scripts/newsletter_draft.py --input issue.json --out letter.md
python3 scripts/newsletter_draft.py --input issue.json --html letter.html --check
```


## Permissions

- **Read:** only the text passed by the caller (`--text`) and files named in explicit arguments;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## License

MIT
