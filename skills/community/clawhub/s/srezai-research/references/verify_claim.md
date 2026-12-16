# verify_claim — Проверить одно утверждение с дословными цитатами

Цена: 8 кредитов за вызов · 2–5 источников. Платный.

## CLI

```bash
srezai verify "Node.js 22 — LTS" --language ru --max-sources 3
```

## Параметры

claim, query, language, timeRange, maxSources

## Когда не он

нужен обзор темы — это deep_research; нужен текст страницы — read_url

## Заметки

- `unverified` и `mixed` — честный результат, а не сбой
- каждая цитата сверена с текстом страницы

## Вывод

verdict, confidence, agreeing/disagreeing, evidence[] с цитатами, caveats

## Другие каналы

MCP: `verify_claim` · REST: `POST /api/v1/verify` (база https://srezai.ru) с Bearer-ключом.

Скилл: [../SKILL.md](../SKILL.md) · оглавление: [../../../docs/tools.md](../../../docs/tools.md).

<!-- сгенерировано из src/tools.json v0.12.0 (2026-12-11); руками не править -->