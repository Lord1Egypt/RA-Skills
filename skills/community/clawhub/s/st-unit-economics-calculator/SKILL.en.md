---
name: unit-economics-calculator
description: Computes unit economics of a deal from given inputs: price, cost, agent commission, marketing, tax, fixed monthly costs, term, CAC and LTV. Gives gross and net margin, profit after fixed costs, payback period and LTV/CAC. Use before a proposal and in negotiations. Works offline.
license: MIT
---

# Unit Economics — unit economics

## When to use

- посчитать маржу и окупаемость по объекту;
- подготовить расчёт для переговоров;
- сравнить два сценария сделки;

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

## What it does

- Считает валовую прибыль, валовую и чистую маржу
- Учитывает комиссию агента, маркетинг и налог в процентах
- Считает постоянные расходы за горизонт и прибыль после них
- Считает срок окупаемости постоянных расходов и LTV/CAC
- Проверяет вводные и отказывается считать при отрицательных значениях


## Permissions

- **Read:** only the file passed by the caller (`--file`), read-only;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## Exit codes

0 — успех; 2 — расчёт посчитан, но есть предупреждения по вводным; 1 — ошибка ввода

## Limitations

- Только стандартная библиотека Python 3.12
- Работает офлайн, без сети и API-ключей
- Все цифры задаёт пользователь: рыночных значений по умолчанию нет
