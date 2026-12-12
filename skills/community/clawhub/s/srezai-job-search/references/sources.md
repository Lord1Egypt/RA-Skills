# Источники вакансий: что читается, а что нет

Проверено 2026-12-10/11 из периметра srezai (два полевых прогона). «Читается» =
`read_url` отдаёт содержимое; «API» = структурированный ответ.

## Основные

| Источник | Что даёт | Как звать | Примечание |
|---|---|---|---|
| **hh.ru** | крупнейшая база RU | `https://hh.ru/search/vacancy?text=<q>&area=<id>` | **HTML-выдача через `read_url` идёт текстом без ссылок** — для ссылок и перехода к карточке бери RSS (ниже); HTML — для числа вакансий и фильтров |
| **hh.ru RSS** | свежие вакансии без JS | `https://hh.ru/search/vacancy/rss?text=<q>&area=<id>` | ~20 позиций на запрос, отдаёт `<link>`, компанию, регион, вилку, дату; фильтры `text`, `area`, `professional_role`, `order_by`; пагинация недокументирована — сужай запрос |
| **hh.kz** | Казахстан/Узбекистан | `https://hh.kz/search/vacancy?text=<q>` | тот же движок; удалённых KZ-вакансий мало, много зеркал РФ |
| **Habr Career** | IT/продукт/дизайн, лучше сигнал | `https://career.habr.com/vacancies?q=<q>&type=all` | JSON: `https://career.habr.com/api/frontend/vacancies?q=<q>&page=1` → `id`, `href`, `title`, `remoteWork`, `salary`, `skills`, `qualification` |
| **Telegram** | свежаки из каналов | `https://t.me/s/<channel>` | только живые каналы (см. ниже); полный текст поста, много дублей hh |
| **LinkedIn** | KZ, международные | `https://www.linkedin.com/jobs/search?keywords=<q>&location=<loc>` | с периметра srezai **не отвечает** (http 000) — не тратить вызов |

## Дырявые фильтры — проверять после выдачи

- **hh `schedule=remote`** не гарантирует удалёнку: в выдаче встречаются «офис/
  гибрид» (полевой прогон: вакансия с офисом в Омске пришла по фильтру remote).
  После выдачи — пост-проверка по тексту карточки: «удалённо» vs «офис/гибрид/
  на месте».
- **Habr `remoteWork:true`** тоже не гарантия: карточка с флагом «удалёнка» в
  тексте требует офис 5/2. Формат — только из текста.
- **getmatch.ru** — SPA: серверный HTML без данных, фильтры (`?workFormat=remote`)
  не применяются, лента общая (офис/гибрид Москвы). Брать только через рендер и
  ручной фильтр, не как основной источник.

## Telegram: что живо (проверено 11.12.2026)

- Живой и по делу: **`llm_jobs`** (AI/LLM/автоматизация, посты свежие).
- Мертвы или реклама: `vacancy_python` (последние вакансии 2023), `remotejob` (2019),
  `gptjobs` (пустышка), `vacancies_it` (2022–2023), `vacancies_ru` (2 поста).
- Закрытое превью (302, `t.me/s/` не отдаёт): `forpython_jobs`, `jobpython`,
  `ai_jobs`, `vakansii_ai`, `devops_jobs`, `infosec_jobs`, `devops_ru`, `aijobs`,
  `remote_jobs`, `ml_jobs_ru`, `ai_jobs_ru`, `neural_jobs_ru`, `true_remote_jobs`.
- Правило: ориентир свежести — **дата последнего поста**, а не `updatedAt`
  страницы (у живых каналов метаданные бывают старее постов). Нет постов за
  2 недели → канал не использовать. Поиск `t.me/s/<channel>?q=` не проверен — не обещать.

## Резюме hh

`https://hh.ru/resume/<hash>` без логина отдаёт заглушку «войдите как работодатель».
`?print=true` отдаёт публичный вид (своё резюме/резюме с доступом по ссылке).
Чужое закрытое резюме не вскрывать.

## Удалёнка и международные

| Источник | Формат | Как звать | Примечание |
|---|---|---|---|
| weworkremotely | RSS | `https://weworkremotely.com/categories/remote-programming-jobs.rss` | почти всё US/UK/Europe-only |
| RemoteOK | JSON | `https://remoteok.com/api` | 100 позиций, гео «US only» в основном |
| Wellfound | HTML | `https://wellfound.com/role/r/<role>` | читается |
| trudvsem (RU, гос) | JSON API | `https://opendata.trudvsem.ru/api/v1/vacancies?text=<q>&limit=20` | читается, гос-вакансии |

## Дополнительно по РФ

zarplata.ru (`/vacancy?text=`), superjob.ru (`/vacancy/search/?keywords=`),
getmatch.ru (`/vacancies?sp=`) — читаются; у superjob API по ключу, у getmatch
API требует логин.

## Не читается — не тратить кредиты

avito.ru — антибот 403→429; enbek.kz — JS-стена; olx.kz — CloudFront 403;
rabotanur.kz и market.kz — сеть/TLS; rabota.ru — отдаёт только адреса;
Indeed, Glassdoor, Upwork — гео-блок; LinkedIn — блок по IP.

## Параметры hh в URL

`text`, `area` (1 — Москва, 2 — СПб, 40 — Казахстан, 113 — Россия),
`professional_role`, `salary` + `currency` + `only_with_salary=true`,
`experience` (`noExperience`, `between1And3`, `between3And6`, `moreThan6`),
`schedule=remote` (черновой), `employment`, `order_by=publication_time`,
`items_on_page=20..100`, `page=0..19`.

## Экономика

Страница выдачи — 1 кредит; `read_urls` — пачкой до 10 (5 на free); `extract` —
2 кредита за ссылку. Порядок: выдача → отсев по заголовку → `extract` по
шортлисту. Полевой прогон: 19 страниц выдачи + 17 карточек ≈ 20 кредитов.
`get_usage` бесплатен.
