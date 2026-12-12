# Источники среза: где брать числа

Проверено 2026-12-10 из периметра srezai. Срез собирается с 2–3 источников:
один даёт объём, второй — структуру (вилки отдельным полем).

| Источник | Что даёт | Как звать | Для чего |
|---|---|---|---|
| **hh.ru, выдача** | число вакансий, вилки, города | `https://hh.ru/search/vacancy?text=<q>&area=<id>&only_with_salary=true&page=0` | база среза |
| **hh.ru RSS** | свежесть за неделю | `https://hh.ru/search/vacancy/rss?text=<q>&area=<id>` | динамика, «новые за N дней» |
| **Habr Career JSON** | структура: `salary`, `remoteWork`, `qid` | `https://career.habr.com/api/frontend/vacancies?q=<q>&page=1` | IT-срез с готовыми полями |
| **trudvsem API** | гос-вакансии по регионам | `https://opendata.trudvsem.ru/api/v1/vacancies?text=<q>&limit=20` | регионы, госсектор |
| **LinkedIn guest** | KZ, международные | `https://www.linkedin.com/jobs/search?keywords=<q>&location=<loc>` | KZ и удалёнка |
| zarplata, superjob, getmatch | расширение выборки | см. `../srezai-job-search/references/sources.md` | n, если hh мало |

## Параметры выборки (hh)

`area` (1 Москва, 2 СПб, 40 Казахстан, 113 Россия), `professional_role`,
`experience` (`noExperience`, `between1And3`, `between3And6`, `moreThan6`),
`schedule=remote`, `only_with_salary=true`, `order_by=publication_time`,
`items_on_page=100`, `page`. Справочник ролей — `api.hh.ru/professional_roles`
(из периметра может быть 403 — тогда роль берётся из выдачи).

## Что не читается

avito, enbek.kz, olx.kz, rabotanur.kz, market.kz — антибот/сеть; Indeed,
Glassdoor, Upwork — гео-блок. Не тратить кредиты.

## Экономика

Выдача — 1 кредит за страницу; 5 страниц по 100 вакансий ≈ 500 наблюдений за 5
кредитов. `extract` (2 кредита за ссылку) — только для полей, которых нет в
выдаче. `read_urls` — пачкой до 10.
