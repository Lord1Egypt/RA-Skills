# Пример: svg-icon-gen

## Вход

```bash
python3 scripts/svg_icon_gen.py --demo
```

## Выход

```
Демо: иконка «стрелка» 64×64
<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64" role="img"><title>Стрелка</title><rect x="0" y="0" width="64" height="64" rx="4" fill="#ffffff"/><polygon points="2,20.48 44.8,20.48 44.8,12.8 62,32.0 44.8,51.2 44.8,43.519999999999996 2,43.519999999999996" fill="#f5c518" stroke="#111111" stroke-width="2" stroke-linejoin="round"/></svg>
```

## Что этот навык НЕ делает

- не выходит в сеть и не вызывает внешние API;
- не придумывает факты, которых нет во входных данных;
- не меняет файлы на диске (режим read-only).
