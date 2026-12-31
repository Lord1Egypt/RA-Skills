# Библиотека промтов для видео (видео с генерацией и видео-ролики)

Проблема: «сделай хорошее видео, аккуратное, красивое» — генератор не понимает. Он не знает,
что значит «красивое», сколько длины, какой формат, где текст, какая музыка.

Решение — два шага: (1) превратить размытую просьбу в конкретное ТЗ (структура ниже),
(2) подставить готовое описание кадра/сцены из библиотеки.

## 1. Структура ТЗ (её требует любой видео-агент)

| Поле | Пример | Зачем |
|---|---|---|
| Формат | 1080×1920 (вертикаль) / 1920×1080 | определяет композицию |
| Хронометраж | 17 сек, 6–8 планов | тайминг |
| Кадры (сцены) | 1. 0–3 с хук: ... 2. 3–7 с объект ... | сценарий по секундам |
| Текст на экране | «Цена от 5,9 млн ₽» + где стоит | читаемость |
| Озвучка | женский голос, 30–35 лет, спокойно, 150 слов/мин | тембр |
| Музыка | новогодняя, без вокала, -18 LUFS | громкость |
| Бейдж | жёлтый круг S.T., правый верхний угол | фирменный знак |
| CTA | «напиши КУПИТЬ», телефон/домен в конце | действие |
| QC | яркость 105–135, без пересветов, текст читается | проверка |

## 2. Готовые промты для видео с генерацией (Veo / Sora / Kling / Runway)

Формат: `сцена → камера → свет → стиль → техника → негатив`.

**1. Обзор новостройки с высоты (дрон)**
> Aerial drone shot of a modern residential complex on the southern coast, white facade with warm wood accents, early morning golden light, low sun flare over the sea, slow push-in and gentle orbit, photorealistic, shot on 35mm, high dynamic range, no people, no text

**2. Интерьер кухни-гостиной (открытый план)**
> Slow dolly-in through an open-plan apartment living room, morning light through large windows, warm oak flooring, white matte kitchen, linen sofa, plants, shallow depth of field, 24mm lens, natural light only, photorealistic, calm mood, no people

**3. Вид из окна на море**
> Static camera by a floor-to-ceiling window, view of the sea and coastline, sheer curtains moving slightly, warm interior reflected in glass, golden hour, vertical 9:16, realistic, no people, no text

**4. Территория ЖК (двор)**
> Tracking shot along a landscaped courtyard path of a new residential complex, young trees, benches, playground, modern low-rise buildings, overcast soft daylight, steady gimbal movement, realistic, no people

**5. Факт-кадр: цифра (без бренда)**
> Clean product-style shot of a bright modern residential building facade against a clear blue sky, sharp architectural lines, high contrast, crisp daylight, static camera, photorealistic, vertical 9:16, no text, no logos

**6. Вечерний двор со светом**
> Evening courtyard of a residential complex, warm light from windows and landscape lamps, deep blue hour sky, reflections on wet pavement, slow handheld sway, cinematic, realistic, no people

**7. Двор-парковка / въезд**
> Slow forward move through an entrance gate and underground parking ramp of a new building, clean concrete, LED strip lighting, daylight from the exit, realistic, vertical 9:16, no text, no logos

**8. План квартиры (top view)**
> Top-down isometric 3D floor plan of an apartment, roof removed, furniture blocks, clean white background, soft studio lighting, orthographic view, render, no people

**9. Слайд-кадр с цифрой**
> Minimal graphic card, bright saturated background, large bold sans-serif number in the center, clean composition, high contrast, studio render, vertical 9:16

**10. Заставка/CTA**
> Minimal dark background with a single yellow circular badge in the top right corner, large white headline, phone number below, high contrast, clean layout, vertical 9:16

## 3. Негативные промты (всегда добавлять)

> no people, no faces, no distorted hands, no extra fingers, no animals, no logos, no watermarks, no captions, no text artifacts, no blurry edges, no low resolution, no oversaturated colors, no warped architecture, no duplicate objects

## 4. Переходы и монтаж (для нарезки)

| Задача | Промт/параметр |
|---|---|
| Плавный переход | xfade, duration 0,5–0,7 с, кривая «smoothstep» |
| Прогрессия | scale 100 % → 108 % на каждом кадре |
| Смена плана | каждые 1,5–3 с, без повторов |
| Текст | появляется по словам, ключевое слово — цветной плашкой |
| Музыка | -18 LUFS, duck под озвучку на -6 дБ |

## 5. Шаблон ТЗ (копируется в задачу агента)

```
Сделай вертикальный ролик.
Формат: 1080×1920, 17 секунд, 6 планов.
Тема: <что показываем>.
Кадры: 1) 0–3 с хук «<цифра или факт>» — <сцена из библиотеки>; 2) 3–7 с <сцена>;
3) 7–11 с <сцена>; 4) 11–14 с <сцена с цифрой>; 5) 14–17 с CTA.
Текст на экране: <строка 1>, <строка 2>.
Озвучка: женский голос, 30–35 лет, спокойно. Текст: <...>
Музыка: новогодняя, без вокала, -18 LUFS.
Бейдж: жёлтый круг S.T. в правом верхнем углу, на каждом кадре.
CTA: «напиши КУПИТЬ» + телефон, в конце ролика.
Проверь перед выдачей: яркость 105–135, текст читается, бейдж на месте, чужих контактов нет.
```

## 6. Что делать с размытой просьбой

1. Пропусти запрос через Промпт-компрессор (MCP `spru_squeeze`, level medium) — он вытащит все факты и цифры.
2. Если в задаче нет формата, хронометража, числа или CTA — задай не больше 3 уточняющих вопросов (формат? сколько секунд? какая цифра?).
3. Если уточнения невозможны — собери ТЗ по умолчанию: 1080×1920, 17 с, 6 планов, хук = главная цифра, CTA в конце.
4. Никогда не начинай рендер с «красиво» — только с конкретной сценой из раздела 2.
