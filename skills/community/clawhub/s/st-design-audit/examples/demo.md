# Пример: design-audit

## Вход

```bash
python3 scripts/design_audit.py --demo
```

## Выход

```
Файлов проверено: 1, замечаний: 11

-- HIGH --
[gradient-text] <demo>:8
    h1{background:linear-gradient(90deg,#f00,#00f);-webkit-background-clip:text;background-clip:text}
    почему: Градиентный текст теряет читаемость при печати

[lorem] <demo>:11
    <section><h2>Возможности</h2><p>lorem ipsum dolor</p></section>
    почему: Заглушка вместо продающего текста

-- MEDIUM --
[card-wall] <demo>
    3 карточек
    почему: Монотонная стена одинаковых блоков

[duplicate-cta] <demo>
    подробнее
    почему: Один и тот же призыв 3 раз — шаги не различаются

[glass-card] <demo>:9
    .card{backdrop-filter:blur(12px);border-radius:32px;box-shadow:0 4px 20px #0001}
    почему: Размытие фона ухудшает читаемость

[tiny-font] <demo>:10
    font-size:10px
    почему: Минимум 12–14px

-- LOW --
[huge-radius] <demo>
    radius 32px
    почему: Скругление > 24px съедает площадь

[no-width] <demo>
    
    почему: Нет ограничения ширины

[weak-anchor] <demo>:12
    Подробнее
    почему: Ссылка не говорит, куда ведёт

[weak-anchor] <demo>:12
    Подробнее
    почему: Ссылка не говорит, куда ведёт

[weak-anchor] <demo>:12
    Подробнее
    почему: Ссылка не говорит, куда ведёт
```

## Что этот навык НЕ делает

- не выходит в сеть и не вызывает внешние API;
- не придумывает факты, которых нет во входных данных;
- не меняет файлы на диске (режим read-only).
