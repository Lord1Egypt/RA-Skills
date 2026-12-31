# SemVer Check — version checking

Validates SemVer: parses a version string, compares versions, checks ranges like '>=1.2.0 <2.0.0', finds duplicates and invalid versions in a list, and computes the next bump (major, minor, patch). Use in release checks. Works offline.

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

- Разбирает версию на major, minor, patch и пре-релизную часть
- Сравнивает версии с корректным порядком (pre-release ниже релизной)
- Проверяет диапазоны с операторами >, >=, <, <=, =
- Находит дубли и некорректные версии в списке
- Считает следующий bump: major, minor, patch

## Install

Copy the skill folder and run the script:

```bash
python3 scripts/semver_check.py --demo
```

See `INSTALL.md` for details.

## Usage

```bash
python3 scripts/semver_check.py --check 1.2.3 2.0.0
```
```bash
python3 scripts/semver_check.py --file versions.txt --range ">=1.2.0 <2.0.0"
```
```bash
python3 scripts/semver_check.py --version 1.2.3 --bump minor
```

## Exit codes

0 — успех; 2 — найдены некорректные версии; 1 — ошибка ввода


## Permissions

- **Read:** only the file passed by the caller (`--file`), read-only;
- **Write:** none — the skill writes nothing to disk;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## License

MIT. See `LICENSE`.
