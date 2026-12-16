# web_search — Ссылки, факты, сниппеты

Цена: 1 кредит за вызов · ≤30 результатов. Платный.

## CLI

```bash
srezai search "site:habr.com filetype:pdf Kubernetes"
```

## Параметры

query (операторы: site:, -site:, filetype (pdf|docx|xlsx|csv|pptx|txt|rtf|epub|odt|ods|odp), intitle:, inurl:, "фраза", OR), num, depth (flash|auto), language (auto|ru|en), country (auto|ru|by|kz|us|gb|de), includeDomains/excludeDomains (≤10), timeRange, publishedAfter/publishedBefore, excerpts, chunksPerSource, category

## Когда не он

нужен полный текст известной страницы — это read_url

## Заметки

- `--depth flash` — один факт, `auto` — обычный поиск
- `--excerpts` тянет текст топ-страниц без отдельного read
- `site:`/`-site:`/`filetype:`/`intitle:`/`inurl:`/`"фраза"` проверяются постфильтром: неподходящее выбрасывается
- лимиты: ≤8 операторов и ≤300 символов; невалидное остаётся в тексте, причина — в `operators.problems`

## Вывод

results[]: title, url, content, engine, source, score, publishedDate, relevance; operators: applied, problems[]

## Другие каналы

MCP: `web_search` · REST: `POST /api/v1/search` (база https://srezai.ru) с Bearer-ключом.

Скилл: [../SKILL.md](../SKILL.md) · оглавление: [../../../docs/tools.md](../../../docs/tools.md).

<!-- сгенерировано из src/tools.json v0.12.0 (2026-12-11); руками не править -->