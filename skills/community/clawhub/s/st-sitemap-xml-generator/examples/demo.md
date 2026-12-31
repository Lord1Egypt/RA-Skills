# Пример: sitemap-xml-generator

## Вход

```bash
python3 scripts/sitemap_gen.py --demo
```

## Выход

```
<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url>
    <loc>https://example.ru/about</loc>
    
    <changefreq>daily</changefreq>
    <priority>1.0</priority>
  </url>
  <url>
    <loc>https://example.ru/</loc>
    
    <changefreq>daily</changefreq>
    <priority>1.0</priority>
  </url>
</urlset>
```

## Что этот навык НЕ делает

- не выходит в сеть и не вызывает внешние API;
- не придумывает факты, которых нет во входных данных;
- не меняет файлы на диске (режим read-only).
