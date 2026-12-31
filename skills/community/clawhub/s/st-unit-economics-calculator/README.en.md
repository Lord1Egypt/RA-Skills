# Unit Economics — unit economics

Computes unit economics of a deal from given inputs: price, cost, agent commission, marketing, tax, fixed monthly costs, term, CAC and LTV. Gives gross and net margin, profit after fixed costs, payback period and LTV/CAC. Use before a proposal and in negotiations. Works offline.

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

- Считает валовую прибыль, валовую и чистую маржу
- Учитывает комиссию агента, маркетинг и налог в процентах
- Считает постоянные расходы за горизонт и прибыль после них
- Считает срок окупаемости постоянных расходов и LTV/CAC
- Проверяет вводные и отказывается считать при отрицательных значениях

## Install

Copy the skill folder and run the script:

```bash
python3 scripts/unit_economics.py --demo
```

See `INSTALL.md` for details.

## Usage

```bash
python3 scripts/unit_economics.py --price 8900000 --cost 6500000 --commission 3 --months 12
```
```bash
python3 scripts/unit_economics.py --file model.json --out economics.md
```
```bash
python3 scripts/unit_economics.py --demo
```

## Exit codes

0 — успех; 2 — расчёт посчитан, но есть предупреждения по вводным; 1 — ошибка ввода


## Permissions

- **Read:** only the file passed by the caller (`--file`), read-only;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## License

MIT. See `LICENSE`.
