# Пример: landing-composer

## Вход

```bash
python3 scripts/landing_composer.py --demo
```

## Выход

```
<!doctype html>
<html lang="ru">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>S.T. Skills</title></head>
<body>
<section id="hero" class="sec"><div class="wrap"><h1>22 навыка для агентов</h1><p class="lead">Установка одной командой, работают офлайн</p><a class="btn" href="#cta">Получить доступ</a></div></section>
<section id="promise" class="sec"><div class="wrap"><ul><li>Работают без интернета</li><li>Есть MCP-эндпоинты</li><li>Лицензия на 30 дней</li></ul></div></section>
<section id="proof" class="sec"><div class="wrap"><h2>Proof</h2><p>Факты/цифры/логотипы: чем доказываем</p></div></section>
<section id="how" class="sec"><div class="wrap"><h2>How</h2><p>Как работает: 3 шага</p></div></section>
<section id="features" class="sec"><div class="wrap"><h2>Features</h2><p>Что входит: 4–6 конкретных пунктов</p></div></section>
<section id="pricing" class="sec"><div class="wrap"><div class="price">Тариф</div><p>Цена: 300 ₽</p></div></section>
<section id="faq" class="sec"><div class="wrap"><details><summary>Вопрос?</summary><p>Ответ?</p></details><details><summary>Вопрос?</summary><p>Ответ?</p></details><details><summary>Вопрос?</summary><p>Ответ?</p></details><details><summary>Вопрос?</summary><p>Ответ?</p></details><details><summary>Вопрос?</summary><p>Ответ?</p></details><details><summary>Вопрос?</summary><p>Ответ?</p></details><details><summary>Вопрос?</summary><p>Ответ?</p></details></div></section>
<section id="cta" class="sec"><div class="wrap"><form action="/f/lead" method="POST"><input type="tel" name="phone" placeholder="+7 900 000-00-00" required><button type="submit">Получить доступ</button></form></div></section>
</body>
</html>
```

## Что этот навык НЕ делает

- не выходит в сеть и не вызывает внешние API;
- не придумывает факты, которых нет во входных данных;
- не меняет файлы на диске (режим read-only).
