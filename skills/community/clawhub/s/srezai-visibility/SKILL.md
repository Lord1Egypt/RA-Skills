---
name: srezai-visibility
description: "Видимость в ответах AI (AEO/GEO): называют ли ChatGPT, Perplexity, Claude, Gemini ваш бренд; промпты Learning/Choosing/Doing/Branded; разрывы и цитируемые источники; llms.txt, robots. Триггеры: «почему нас не называют», «AEO», «GEO». English: AI visibility, AEO, GEO, llmstxt, answer engine."
license: Apache-2.0
metadata:
  openclaw:
    emoji: "📈"
    homepage: "https://srezai.ru/docs/skills"
    primaryEnv: SREZAI_API_KEY
    envVars:
      - name: SREZAI_API_KEY
        required: false
        description: "Ключ srezai. Без ключа работает пробный режим: search, read, transcript — 25 запросов в сутки на IP."
---

# srezai-visibility — называют ли ваш бренд в ответах AI

Звучит ли ваш бренд, когда спрашивают ChatGPT, Perplexity, Claude или Gemini, и
кто вместо вас. Срез на дату.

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

## Карта справок

Найди нужное слово задачи, открой один файл - остальные не читай.

| Спросили про | Файл |
|---|---|
| промпты: промпты, 10-20, Choosing, Learning | [prompts.md](references/prompts.md) |
| шаблон отчёта: отчёт, разрывы, действия | [report-template.md](references/report-template.md) |

Машинный индекс: `index.json` (слово → файл).

## Режимы

**audit** (умолч.): промпты → прогон → разрывы → действия. **prompts**: 10–20
промптов. **fix**: готовность сайта.

## audit

1. **Рамка:** бренд, сайт, категория, регион, язык, 2–5 конкурентов, тип бизнеса.
2. **Промпты 10–20**, группы: Learning («что такое»), **Choosing** («лучшие»,
   «vs», «что выбрать») — главная; Doing («как сделать»); Branded («{бренд} отзывы»). <10 — направление, не ставка.
3. **Прогон:** `answer_search` fast (3) — черновик, balanced (5) — основной;
   `deep_research` (20+) — 1–2 сложных промпта. ~15 balanced + 1 deep ≈ 100
   кредитов; `get_usage` бесплатен.
4. **Наблюдение:** дата · промпт · группа · язык · канал · назван ли бренд · кто
   назван вместо · цитируемые источники.
5. **Разрыв** = конкурент назван, вас нет.
6. **Куда попадать по цитатам:** сайт → первые 2 абзаца, llms.txt, JSON-LD;
   списки → 3–5; форумы → обсуждения; доки → факты; маркетплейсы → карточка.
7. **Ставки со знаменателем:** «назван в 3 из 12», не «часто»; один прогон —
   не база.
8. **Соседи в ответе.** Кого назвали ВМЕСТО по каждому промпту — готовый
   список «у кого отвоёвывать». Чужак вне рамки — расширь рамку, не игнорируй.
9. **Выход:** 1–3 действия с причиной + отклонённые —
   [report-template.md](references/report-template.md).

## prompts

Язык рынка, слова покупателя, без бренда в Choosing; по типам бизнеса —
[prompts.md](references/prompts.md).

## fix

1. `read_url` → `/llms.txt`, `/llms-full.txt`; нет — создать по llmstxt.org.
2. `robots.txt`: разрешить OAI-SearchBot, Claude-SearchBot, PerplexityBot (боты
   поиска); GPTBot, ClaudeBot, Google-Extended — обучающие: их запрет
   цитированию не мешает, поисковых запрещать нельзя. Имена сверяй в доках.
3. JSON-LD (Organization/Product/FAQPage) — правдивый, с текстом; выдуманный
   рейтинг хуже.
4. Первые 2 абзаца — прямой ответ; контент без обязательного JS.
   Проверка: `read_url`/`read_urls`, `site:домен`, `verify_claim`.

## Каналы и пределы данных

- Прокси-каналы (`answer_search`/`deep_research`) не покрывают Microsoft
  Copilot и Google AI Overviews — эти два канала НЕ проверяются, и это
  пишется в «Не проверено» отчёта, не замалчивается.
- Расширение на другие ассистентов — только свой канал в лоб: тот же набор
  промптов через клиента, которого у нас нет, — не выдумывать «прогон Copilot».

- Частот и долей, как в SEO, нет: проценты — только из прогона; один прогон —
  срез, динамика — от 2–3.
- Прокси ≠ ChatGPT; канал — часть наблюдения. В выдаче нет ≠ в ответах нет.
- Цитаты — с датой.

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

- **Берёт:** бренд и сайт, рынок, язык, термины, конкуренты
- **Даёт:** промпты, разрывы, типы цитат, 1–3 действия
- **Не даёт:** починки сайта, публикации, гарантий попадания
- **Не для:** SEO-аудита и позиций; аналитики и рекламы
- **Дальше:** [srezai-read](../srezai-read/SKILL.md) — страницы из цитат; [srezai-site](../srezai-site/SKILL.md) — llms.txt, robots, schema; [srezai-report](../srezai-report/SKILL.md) — отчёт по разрывам

## Версия

Скиллы 0.12.0.
