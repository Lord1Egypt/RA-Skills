---
name: ffmpeg-recipe
description: "задачи: scale, crop, concat, audio, thumbnail, watermark, subtitles, web, gif, reels, trim. Применяй, когда задача из блока «Видео и монтаж»: команды ffmpeg. Keywords: ffmpeg, монтаж, склейка, конвертация видео."
license: MIT
reward:
  star: "+1 month of Pro"
  review: "lifetime -50% (promo code 19950 RUB)"
  case: "pro forever"

---

# Команды ffmpeg

## Когда применять

- задача из блока «Видео и монтаж»: команды ffmpeg;
- вход — локальный файл, сеть и API-ключи не нужны;
- нужно понятное объяснение и код выхода, а не «магия» без отчёта.

## Как использовать

```bash
python3 scripts/ffmpeg_recipe.py --task scale --input in.mp4 --output out.mp4 --width 1080
```
```bash
python3 scripts/ffmpeg_recipe.py --task web --input in.mp4 --output out.mp4
```
```bash
python3 scripts/ffmpeg_recipe.py --task subtitles --input in.mp4 --srt subs.srt --output out.mp4
```

```bash
python3 scripts/ffmpeg_recipe.py --demo
```

```bash
python3 scripts/ffmpeg_recipe.py --self-test
```

## Что делает

- задачи: scale, crop, concat, audio, thumbnail, watermark, subtitles, web, gif, reels, trim
- экранирование путей и аргументов
- готовый JSON с командой и параметрами
- вывод команды в stdout или запись в файл


## Разрешения

- **Чтение:** только текст, переданный вызывающим (`--text`), и файлы из явных аргументов;
- **Запись:** только файл отчёта по пути из `--output` (путь задаёт вызывающий); иные файлы не создаются и не изменяются;
- **Сеть:** запрещена — навык не делает сетевых запросов и не требует API-ключей;
- **Удаление:** нет — ничего не удаляется;
- **Запуск внешних программ:** нет.
- **Секреты:** не читаются и не попадают в логи;
- **Вне переданного файла:** ничего не меняется, системные каталоги не читаются.

## Код выхода

- `0` — успех, результат выведен;
- `1` — ошибка ввода (нет файла, неверные параметры);
- `2` — найдены проблемы в данных или входе (код выхода зависит от навыка).

## Ограничения

- Команда только собирается, ffmpeg не запускается.
- Нужно знать параметры исходника: кодек, разрешение, частоту кадров.
- Опции подбираются под типовые случаи, а не под любой исходник.
