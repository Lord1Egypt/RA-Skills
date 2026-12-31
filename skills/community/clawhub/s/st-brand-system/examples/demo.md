# Пример: brand-system

## Вход

```bash
python3 scripts/brand_system.py --demo
```

## Выход

```
ЦВЕТА
  primary  #F0B429
  surface  #FFFFFF
  ink      #0B1220
  muted    #6B7280
  accent   #F0B429
  danger   #E5484D
ТИПОГРАФИКА: база 16px, интерлиньяж 1.5, шкала 12px, 14px, 16px, 20px, 28px, 40px, 56px
РАДИУСЫ: 8px, 12px, 16px, 999px
ОТСТУПЫ: шаг 8px
```

## Что этот навык НЕ делает

- не выходит в сеть и не вызывает внешние API;
- не придумывает факты, которых нет во входных данных;
- не меняет файлы на диске (режим read-only).
