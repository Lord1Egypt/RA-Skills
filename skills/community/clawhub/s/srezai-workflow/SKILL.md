---
name: srezai-workflow
description: "Навигатор по сценариям srezai: какой рецепт под задачу — SEO-аудит, конкуренты, лиды, мониторинг. Триггеры: «с чего начать», «какой навык», «сделай аудит». English: workflow navigator, recipes."
license: Apache-2.0
metadata:
  openclaw:
    homepage: "https://srezai.ru/docs/skills"
    primaryEnv: SREZAI_API_KEY
    envVars:
      - name: SREZAI_API_KEY
        required: false
        description: "Ключ srezai. Без ключа работает пробный режим: search, read, transcript — 25 запросов в сутки на IP."
---

# srezai-workflow — навигатор по сценариям

Задача: по формулировке понять, какой **рецепт** нужен, и назвать порядок шагов,
инструменты и бюджет. Сам рецепт — отдельный навык; читайте только нужный, а не
все подряд.

## Как позвать: MCP → CLI → REST

1. **MCP** — если хост дал инструменты srezai (`web_search`, `read_url`, `extract`), зови их напрямую.
2. **CLI** — есть shell и `srezai-cli`: `srezai …`.
3. **REST** — только HTTP: `POST https://srezai.ru/api/v1/…` с `Authorization: Bearer srz_live_…`.

Каналы и таблица — [references/how-to-call.md](references/how-to-call.md).

## Проверка установки (safe-режим)

Рассчитан на пакет `0.12.0`. Не уверен, что установлен:

- один дешёвый вызов (1 кредит) из таблицы ниже; сработал — работай дальше;
- нет — **safe-режим**: только `web_search` + `read_url`, шаги навыка пропусти,
  причину скажи пользователю. Не долби сломанный вызов и не выдумывай параметры.

## Когда брать

- Задача звучит как «сделай» (аудит, сравнение, список, мониторинг), а не «найди
  одну ссылку».
- Непонятно, с чего начать и сколько это будет стоить.
- `web_search` уже дал список ссылок, но результата нет.

## Какой рецепт под какую задачу

| Задача | Навык |
|---|---|
| Технический SEO-аудит сайта | `srezai-workflow-seo-audit` |
| Сравнить конкурентов / рынок | `srezai-workflow-competitors` |
| Найти компании и контакты (B2B) | `srezai-workflow-lead-gen` |
| Как бренд выглядит в ответах ИИ | `srezai-visibility` |
| Разобрать видео | `srezai-transcript` |
| Проверить факт или цифру | `srezai-research` |
| Собрать отчёт-артефакт | `srezai-report` |
| Просто прочитать страницу | `srezai-read` |

## Правила, общие для всех рецептов

1. **Сначала дешёвое.** Сниппет `web_search` часто содержит ответ: не открывайте
   страницу, если факт уже виден.
2. **Не выдумывать адреса.** Любой URL — из выдачи, из `map`/`crawl` или со
   страницы. Придуманный slug — гарантированный 404.
3. **Цитировать.** Нетривиальное утверждение — со ссылкой на источник.
4. **Бюджет объявлять до старта.** Обычный рецепт — 15–30 кредитов; больше 50 —
   согласуйте объём.
5. **Стоп-условие.** Решающий факт подтверждён одним независимым источником —
   заканчивайте.
6. **Ошибки — не повод долбить.** `401` — нет ключа, `402` — кончились деньги,
   `429` — квота. Антибот-заглушка (`source_blocked`) кредит не списывает: меняйте
   источник, а не повторяйте запрос.
7. **Видео — не страница.** `youtube.com`, `youtu.be`, `/shorts/` читать как
   страницу бессмысленно: текст ролика — `yt_srt`, метаданные — `web_search`.

## Смежные скиллы

| Скилл | Когда брать |
|---|---|
| [`srezai-web`](../srezai-web/SKILL.md) | веб-доступ для агентов: точка входа |
| [`srezai-search`](../srezai-search/SKILL.md) | найти ссылки, факты, документы и картинки |
| [`srezai-read`](../srezai-read/SKILL.md) | прочитать страницу, вытащить поля, увидеть вёрстку |
| [`srezai-site`](../srezai-site/SKILL.md) | карта сайта, документы и обход раздела |
| [`srezai-research`](../srezai-research/SKILL.md) | проверить факт, собрать ответ, исследовать тему |
| [`srezai-report`](../srezai-report/SKILL.md) | прикладные отчёты: матрица, компания, рынок, поставщики |
| [`srezai-transcript`](../srezai-transcript/SKILL.md) | субтитры и текст видео YouTube |
| [`srezai-build`](../srezai-build/SKILL.md) | встроить srezai в код продукта |
| [`srezai-migrate`](../srezai-migrate/SKILL.md) | переезд с другого провайдера на srezai |
| [`srezai-eval`](../srezai-eval/SKILL.md) | воспроизводимая оценка качества поиска |
| [`srezai-china-sourcing`](../srezai-china-sourcing/SKILL.md) | поставщики и закупки в Китае |
| [`srezai-visibility`](../srezai-visibility/SKILL.md) | видимость в ответах AI: AEO/GEO-аудит |
| [`srezai-workflow`](../srezai-workflow/SKILL.md) | навигатор: какой сценарий под какую задачу |
| [`srezai-workflow-seo-audit`](../srezai-workflow-seo-audit/SKILL.md) | технический SEO-аудит с доказательствами |
| [`srezai-workflow-competitors`](../srezai-workflow-competitors/SKILL.md) | матрица конкурентов с источниками |
| [`srezai-workflow-lead-gen`](../srezai-workflow-lead-gen/SKILL.md) | компании и публичные контакты |
| [`srezai-job-search`](../srezai-job-search/SKILL.md) | поиск работы: вакансии, отбор, сопроводительное |
| [`srezai-job-market`](../srezai-job-market/SKILL.md) | рынок труда: спрос и зарплаты по срезу |

## Передача

- **Берёт:** формулировку задачи
- **Даёт:** выбранный рецепт, порядок шагов, бюджет
- **Не даёт:** саму работу вместо рецепта
- **Не для:** одного поискового запроса; готового ответа за один вызов
- **Дальше:** [srezai-workflow-seo-audit](../srezai-workflow-seo-audit/SKILL.md) — сайт: технический аудит; [srezai-workflow-competitors](../srezai-workflow-competitors/SKILL.md) — сравнить игроков ниши; [srezai-workflow-lead-gen](../srezai-workflow-lead-gen/SKILL.md) — нужны компании и контакты

## Версия

Скиллы 0.12.0.
