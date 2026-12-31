---
name: motion-rules
description: "Выдаёт CSS-переменные длительностей и easing-кривых плюс правила движения для hover, карточек, списков, модалок и счётчиков, с учётом prefers-reduced-motion. Интерфейс выглядит «статичным» или «дёрганым». Keywords: animation tokens, motion design, css variables, easing, анимация, микровзаимодействия."
license: MIT
---

# Motion Rules — токены и правила анимации

Выдаёт CSS-переменные длительностей и easing-кривых плюс правила движения для hover, карточек, списков, модалок и счётчиков, с учётом prefers-reduced-motion.

## When to apply

Интерфейс выглядит «статичным» или «дёрганым».

## How to use

```bash
python3 skills/motion-rules/scripts/motion_rules.py --help
python3 skills/motion-rules/scripts/motion_rules.py --demo
```

Алгоритм:

1. Сгенерировать токены (--format css).
2. Подставить переменные в проект.
3. Пройтись по правилам для своих компонентов.
4. Проверить reduced-motion.

## Options and output

- Скрипт работает офлайн: только стандартная библиотека Python 3.12, без сети, ключей и внешних пакетов.
- `--demo` даёт детерминированный пример — его можно показать клиенту и проверить установку.
- Коды возврата: `0` — успех, `2` — неверные аргументы или нет файла, `3` — превышен бюджет (где применимо).

| Токен | Значение |
|---|---|
| --dur-fast | 120ms |
| --dur-base | 200ms |
| --dur-slow | 320ms |
| --ease-out | cubic-bezier(0.16,1,0.3,1) |

Ограничения: значения — отправная точка; анимация не должна задерживать дольше 400ms.

## Common mistakes

- Запустили без `--demo` на несуществующем файле — будет код `2`, так и задумано.
- Windows: команда `python3` может называться `python`.
- JSON печатается в stdout, его удобно перенаправлять в файл.

## Permissions

- **Read:** only the input passed by the caller and files named in explicit arguments;
- **Write:** none — the skill writes nothing to disk;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.
