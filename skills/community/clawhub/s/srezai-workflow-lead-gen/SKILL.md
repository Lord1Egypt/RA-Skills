---
name: srezai-workflow-lead-gen
description: "B2B-лиды: компании и публичные деловые контакты по нише и гео, с источниками. Триггеры: «найди лиды», «поставщики в нише». English: B2B lead generation, prospect list."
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

# srezai-workflow-lead-gen — компании и публичные деловые контакты

Задача: таблица компаний с контактами, которые компания **сама опубликовала**, и
источником по каждой строке. Чего не нашли — пустая ячейка, а не догадка.

## Как позвать: MCP → CLI → REST

1. **MCP** — если хост дал инструменты srezai (`web_search`, `read_url`, `extract`), зови их напрямую.
2. **CLI** — есть shell и `srezai-cli`: `srezai …`.
3. **REST** — только HTTP: `POST https://srezai.ru/api/v1/…` с `Authorization: Bearer srz_live_…`.

Каналы и таблица — [references/how-to-call.md](references/how-to-call.md).

## Когда брать

- «Найди компании, которым можно продать X».
- «Собери поставщиков/дистрибьюторов в нише».
- «Нужен список контактов для холодного письма».

## Границы

- Только то, что компания опубликовала: сайт, «Контакты», футер, публичные каталоги.
- Не собираем личные данные частных лиц, не обходим капчи, не тянем базы.
- Сайт отдаёт антибот-заглушку — помечаем «закрыт для бота», почту не выдумываем.

## Порядок

1. **Поиск компаний.** 2–4 запроса `web_search`: ниша + гео, «купить оптом»,
   «дистрибьютор»; для товарных ниш — категория `marketplace`. Операторы: `site:`
   для каталогов, `filetype:pdf` для прайсов.
2. **Шортлист 10–15 доменов по сниппетам.** Отсеивайте агрегаторы, маркетплейсы,
   статьи «топ-10».
3. **Поля по схеме.** `extract` на «Контактах»/главной:
   `{"company":"string","site":"string","email":"string?","phone":"string?","city":"string?","segment":"string?","product":"string?"}`.
4. **Проверка живости.** 3–5 главных кандидатов — `read_url` главной: 200 и текст
   значит компания жива; парковка/404 — вычеркнуть или пометить.
5. **Таблица.** Компания · сайт · профиль · контакт · источник, сортировка по ICP.

## Формат отчёта

```
## ICP
Кого искали: <1–2 строки>

| Компания | Сайт | Профиль | Контакт | Источник |
|---|---|---|---|---|
| ООО «А» | a.ru | дистрибьютор, Москва | sales@a.ru | [a.ru/contacts](https://a.ru/contacts) |

## Кого вычеркнули и почему
## Не проверено
```

## Подводные камни

- **Сниппет не равен контакту.** Почту даёт страница «Контакты» или футер.
- **`extract` — 2 кредита за ссылку.** 30 компаний = 60 кредитов: сначала шортлист.
- **Форма вместо почты** — так и пишите: контакта нет, нужен другой канал.
- **Прайсы в PDF:** `read_url` читает PDF, берите найденный `filetype:pdf`.
- **Бюджет** на 10–15 компаний — 25–40 кредитов; больше 50 — согласуйте.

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

- **Берёт:** ICP: кто нужен, где, чем полезен
- **Даёт:** таблицу компаний с контактами и источниками
- **Не даёт:** личные данные и обход капч
- **Не для:** личных данных частных лиц; обхода капч и сбора закрытых баз
- **Дальше:** [srezai-china-sourcing](../srezai-china-sourcing/SKILL.md) — закупки и поставщики в Китае; [srezai-report](../srezai-report/SKILL.md) — оформить как карточки компаний

## Версия

Скиллы 0.11.2.
