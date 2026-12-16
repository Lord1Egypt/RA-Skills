---
name: srezai-research
description: "Проверка фактов с цитатами (fact check, verify claim): вердикт по утверждению, готовый ответ по источникам, глубокое исследование. Триггеры: «проверь факт», «собери ответ», «исследуй тему». English: fact check, verify claim, cited answer, deep research."
license: Apache-2.0
metadata:
  openclaw:
    emoji: "✅"
    homepage: "https://srezai.ru/docs/skills"
    primaryEnv: SREZAI_API_KEY
    envVars:
      - name: SREZAI_API_KEY
        required: false
        description: "Ключ srezai. Без ключа работает пробный режим: search, read, transcript — 25 запросов в сутки на IP."
---

# srezai-research — проверка, готовый ответ, глубокое исследование

Ступени `search` → `answer` → `verify` → `deep`.

## Как позвать: MCP → CLI → REST

1. **MCP** — если хост дал инструменты srezai (`verify_claim`, `answer_search`, `deep_research`), зови их напрямую.
2. **CLI** — есть shell и `srezai-cli`: `srezai …`.
3. **REST** — только HTTP: `POST https://srezai.ru/api/v1/…` с `Authorization: Bearer srz_live_…`.

Каналы и таблица — [references/how-to-call.md](references/how-to-call.md).

## Проверка установки (safe-режим)

Рассчитан на пакет `0.12.0`. Не уверен, что установлен:

- один дешёвый вызов (1 кредит) из таблицы ниже; сработал — работай дальше;
- нет — **safe-режим**: только `web_search` + `read_url`, шаги навыка пропусти,
  причину скажи пользователю. Не долби сломанный вызов и не выдумывай параметры.

## Карта справок

Найди нужное слово задачи, открой один файл - остальные не читай.

| Спросили про | Файл |
|---|---|
| широкая тема: оркестратор, треки, план, бюджет | [orchestrator.md](references/orchestrator.md) |
| контракт исследования: пять шагов, стоп-правило, цитаты | [research-workflow.md](references/research-workflow.md) |

Машинный индекс: `index.json` (слово → файл).

## Быстрый старт

```bash
srezai verify "Node.js 22 — LTS" --language ru --max-sources 3
```

## Инструменты

| Инструмент | Зачем | Цена |
|---|---|---|
| `verify_claim` | Проверить одно утверждение с дословными цитатами | 8 кредитов за вызов |
| `answer_search` | Готовый связный ответ по нескольким источникам | 3 (fast) / 5 (balanced) / 10 (deep) кредитов |
| `deep_research` | Многошаговое исследование темы с готовым ответом и источниками | 20 кредитов + 3 за каждую 1000 output-токенов |

### `verify_claim` — Проверить одно утверждение с дословными цитатами

```bash
srezai verify "Node.js 22 — LTS" --language ru --max-sources 3
```

8 кредитов за вызов · 2–5 источников. Параметры: claim, query, language, timeRange, maxSources.

Когда НЕ он: нужен обзор темы — это deep_research; нужен текст страницы — read_url.

- `unverified` и `mixed` — честный результат, а не сбой
- каждая цитата сверена с текстом страницы

Вывод: verdict, confidence, agreeing/disagreeing, evidence[] с цитатами, caveats. Подробнее — [references/verify_claim.md](references/verify_claim.md).

### `answer_search` — Готовый связный ответ по нескольким источникам

```bash
srezai answer "вопрос" --depth balanced
```

3 (fast) / 5 (balanced) / 10 (deep) кредитов · 2 (fast) – 10 (deep) страниц. Параметры: query, depth (fast|balanced|deep), language.

Когда НЕ он: нужен список ссылок — web_search в 20 раз дешевле; нужен один факт — тоже мимо.

- нужен список ссылок — `search` дешевле в 20 раз
- `fast`=3, `balanced`=5, `deep`=10 кредитов

Вывод: answer, sources[] с relevance, confidence, pagesRead. Подробнее — [references/answer_search.md](references/answer_search.md).

### `deep_research` — Многошаговое исследование темы с готовым ответом и источниками

```bash
srezai deep "тема" --async → srezai deep status <ticket>
```

20 кредитов + 3 за каждую 1000 output-токенов · обычно 3–10 минут, до 42. Параметры: query, ticket (дозабор готового ответа — бесплатно).

Когда НЕ он: нужен один факт или список ссылок — это web_search.

- синхронный режим обрывается ~на 150-й секунде — для долгих тем только `--async`
- пока висит талон — не опрашивай в цикле: делай другие треки, затем забери готовое (бесплатно)

Вывод: async: талон 202; status: stage, progress, result, error. Подробнее — [references/deep_research.md](references/deep_research.md).

## Процедуры

- **Проверка (verify-first).** Утверждение — одной фразой; `srezai verify "…"
  --language ru --max-sources 3` — **до** текста. `supported` — ссылайся; `refuted` —
  неверно; `mixed`/`unverified` — не факт.
- **Готовый ответ.** `answer --depth …` — **черновик**: сверяй ссылки.
- **Исследование (талон).** `deep "тема" --async` → талон; `status <ticket>` — опрос
  с паузами (дозабор бесплатный); синхронный рвётся ~на 150-й с; пока висит — другие
  треки.
- **Широкая тема.** 3–5 непересекающихся треков `search`/`read`, ≤20 кредитов —
  [оркестратор](references/orchestrator.md).

## Пределы данных

- **Сниппет ≠ источник:** факт — после `read`.
- **Нет в выдаче ≠ нет в мире:** «не нашлось» — про запрос.
- **`publishedDate` может не быть:** дата неизвестна, а не «свежо».
- **`unverified`/`mixed` — честный результат, не сбой:** противоречия показывай, не
  сглаживай.
- Шкала — [verification.md](../srezai-web/references/verification.md).

## Правила

- `deep`/`verify` — последняя ступень; перед ними — `get_usage`.
- Стоп: два независимых источника согласны; расхождения названы.
- `answer`/`deep` — не источник (сверяй со страницами); цифры, даты, релизы —
  официальный домен.
- Каждый тезис — inline-ссылка; пять шагов —
  [research-workflow.md](references/research-workflow.md); ошибки —
  [errors.md](../srezai-web/references/errors.md),
  [security.md](../srezai-web/references/security.md).

## Передача

- **Берёт:** утверждение или вопрос
- **Даёт:** вердикт с цитатами, ответ
- **Не даёт:** поиск и чтение
- **Не для:** списка ссылок; отчёта по формату
- **Дальше:** [srezai-search](../srezai-search/SKILL.md) — не хватает источников; [srezai-report](../srezai-report/SKILL.md) — нужен отчёт

## Версия

Скиллы 0.12.0.
