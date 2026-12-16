# map — Карта сайта: разделы, адреса, объём, документы

Цена: 1 кредит за каждые 10 адресов, минимум 1 · 1–200 адресов. Платный.

## CLI

```bash
srezai map https://docs.example.com --limit 50 --search api
```

## Параметры

url, limit, search, selectPaths, excludePaths, types (pdf|docx|xlsx|csv|pptx|txt|rtf|epub|odt|ods|odp|zip), includeSubdomains, intent

## Когда не он

нужен текст страниц — это crawl; одна страница — read_url

## Заметки

- `--select-paths` — по адресу, `--intent` — по смыслу раздела
- `--limit` до 200; платишь за каждые 10 возвращённых адресов
- `types` — карта документов, а не страниц: в ответе сводка `documents`; найденное читают `read_url`, а не `crawl` — crawl по документам не работает

## Вывод

url, total, returned, pages[], documents {total, byExt, kinds} (в режиме types), sections, source, sitemaps

## Другие каналы

MCP: `map` · REST: `POST /api/v1/map` (база https://srezai.ru) с Bearer-ключом.

Скилл: [../SKILL.md](../SKILL.md) · оглавление: [../../../docs/tools.md](../../../docs/tools.md).

<!-- сгенерировано из src/tools.json v0.12.0 (2026-12-11); руками не править -->