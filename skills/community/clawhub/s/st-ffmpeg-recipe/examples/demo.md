# Пример: ffmpeg-recipe

## Вход

```bash
python3 scripts/ffmpeg_recipe.py --demo
```

## Выход

```
Задача: web — Сжать под веб: H.264 + AAC, faststart
Команда:
ffmpeg -y -i clip.mp4 -vf 'scale=trunc(iw/2)*2:trunc(ih/2)*2' -c:v libx264 -preset medium -crf 23 -c:a aac -b:a 128k -movflags +faststart clip.web.mp4
Подсказка: запустите в папке с исходником; пути в команде — относительные.


Задача: reels — Вертикальный ролик 1080x1920 из горизонтального
Команда:
ffmpeg -y -i clip.mp4 -vf 'scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=black' -c:v libx264 -crf 20 -c:a aac -b:a 128k -r 30 clip.reels.mp4
Подсказка: запустите в папке с исходником; пути в команде — относительные.
```

## Что этот навык НЕ делает

- не выходит в сеть и не вызывает внешние API;
- не придумывает факты, которых нет во входных данных;
- не меняет файлы на диске (режим read-only).
