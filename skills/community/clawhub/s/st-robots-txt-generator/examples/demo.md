# Пример: robots-txt-generator

## Вход

```bash
python3 scripts/robots_gen.py --demo
```

## Выход

```
User-agent: *
Disallow: /admin/
Disallow: /private/
Disallow: /api/

Sitemap: https://example.ru/sitemap.xml
```

## Что этот навык НЕ делает

- не выходит в сеть и не вызывает внешние API;
- не придумывает факты, которых нет во входных данных;
- не меняет файлы на диске (режим read-only).
