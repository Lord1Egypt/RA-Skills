---
name: srezai-workflow-seo-audit
description: "SEO-аудит сайта: карта, мета-теги, дубли, robots, sitemap — отчёт с URL-доказательствами. Триггеры: «проверь SEO», «аудит сайта», «не индексируется». English: technical SEO audit, site health check."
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

# srezai-workflow-seo-audit — аудит, а не чек-лист

Задача: собрать список **конкретных SEO-ошибок с адресами-доказательствами**.
Каждое утверждение опирается на прочитанный факт: заголовок страницы, ответ
robots.txt, отсутствие карты сайта.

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

- «Проверь, всё ли в порядке с SEO на <домен>».
- «Почему страница не индексируется / не попадает в выдачу».
- Сравнение SEO-здоровья своего и конкурентного сайта.

## Порядок

1. **Карта.** `map(url, limit=200)`. Смотрите `source` и `total`:
   - `source: sitemap` — карта есть;
   - `source: links` — sitemap нет, только ссылки со стартовой (находка);
   - `total: 0` — JS-SPA без карты: зафиксируйте как проблему и идите по известным
     адресам, не циклитесь.
2. **robots.txt.** `read_url(<origin>/robots.txt)`: `Disallow`, `Sitemap:`.
3. **Главная и разделы.** `read_urls` пачкой (до 10): главная, 3–5 разделов,
   3–5 карточек.
4. **Поля по схеме.** На 5–10 адресах `extract`:
   `{"title":"string","description":"string","h1":"string","canonical":"string?","og_title":"string?","og_image":"string?","h1_count":"number?","word_count":"number?"}`.
   Так видны дубли и пустые мета — по факту, а не на глаз.
5. **Дубли.** Совпадения `title`/`description` у 3+ страниц — критично.
6. **Доступность.** `source_blocked` (антибот) — это блокировка бота, а не
   SEO-ошибка: отметьте отдельно и не путайте с доступом Googlebot.
7. **Отчёт.** Таблица «проблема → приоритет → доказательство (URL) → что сделать».

## Формат отчёта

```
## Итог
Сайт: example.ru · страниц в карте: 148 · проверено: 12 · кредитов: ~24

## Критично
| Проблема | Где | Доказательство |
|---|---|---|
| Нет sitemap | весь сайт | map → source: links, /sitemap.xml 404 |

## Важно / Мелочи / Не проверено
```

## Подводные камни

- **`map` на SPA отдаёт 0.** Это отсутствие карты, а не поломка инструмента:
  переходите к `read_url` по известным адресам.
- **403/антибот ≠ SEO-проблема.** Наш бот ходит с датацентра.
- **`extract` дороже `read_url`.** Полей 10+ — дешевле прочитать и разобрать
  текстом.
- **Выборка 10–15 страниц** находит 80% системных ошибок; полный обход — согласуйте.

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

- **Берёт:** домен и цель проверки
- **Даёт:** таблицу проблем с приоритетами и URL-доказательствами
- **Не даёт:** советы из чек-листа без фактов
- **Не для:** гарантий позиций в выдаче; проверки доступности от имени Googlebot
- **Дальше:** [srezai-visibility](../srezai-visibility/SKILL.md) — проверить видимость в ответах ИИ; [srezai-report](../srezai-report/SKILL.md) — оформить как отчёт-артефакт

## Версия

Скиллы 0.12.0.
