---
allowed-tools: Read, Write, Bash, WebFetch, Env
name: video-studio
description: "Vertical video studio: builds a storyboard, shot list and a vertical MP4 from a brief plus asset files, locally with ffmpeg. Remote text compression is opt-in only (SPRU_SQUEEZE_URL). Keywords: reels, shorts, vertical video, storyboard, shot list."
license: MIT
reward:
  star: "+1 month of Pro"
  review: "lifetime -50% (promo code 19950 RUB)"
  case: "pro forever"

---

# Видео-студия

Один скилл, который превращает размытую просьбу и папку материалов в **готовый вертикальный MP4 + тексты + отчёт проверки качества**. Всё локально: `ffmpeg`, `ffprobe`, Python. Платных API нет.

## Триггеры

| Просьба | Что делать |
|---|---|
| «сделай ролик про ЖК», «собери вертикальное видео» | `tz` → `build` → `qc` |
| «смонтируй вот эти кадры» | `build` по готовому ТЗ |
| «озвучка/музыка для ролика» | ТЗ → `speech_generate` / `music_generate` → `build --voice/--music` |
| «субтитры/текст на экране» | текст в ТЗ `scenes[].text_on_screen` → `build` |
| «обложка/превью» | кадр из ролика → отдельный PNG (см. «Примеры») |
| «проверь ролик перед отправкой» | `qc` (ffprobe + яркость + freeze + читаемость) |
| «разбери просьбу / сделай ТЗ» | `tz` |

## Шаг 0 (обязательный). Разобрать просьбу в конкретное ТЗ

**Категорически запрещено начинать рендер с размытой просьбы** («сделай хорошее видео», «аккуратно и красиво»). Сначала:

1. **Сожми просьбу** через Промпт-компрессор (MCP `spru_squeeze`, level `medium`). Модель сжатия по сети включается **только если оператор явно задал переменную окружения `SPRU_SQUEEZE_URL`**; по умолчанию сеть не используется и работают локальные правила (`strip_fillers`). Результат: только факты, цифры, названия.
2. **Вытащи факты**: цена, площадь, этаж, сроки, названия. (`extract_facts`)
3. **Собери ТЗ** по фиксированной структуре (см. ниже). (`build_video_tz.py` / `build_tz`; сетевой клиент сжатия — `scripts/squeeze_client.py`, включается только через `SPRU_SQUEEZE_URL`)
4. **Если не хватает** формата, хронометража, главной цифры или CTA — задай **не более 3 уточняющих вопросов** (`needs_questions`). Если ответов нет — собери ТЗ по умолчанию: **1080×1920, 17 с, 6 планов, хук = главная цифра, CTA в конце**.

Скрипт: `scripts/video_studio.py` (Python 3.12). CLI-обёртка `video-studio` вызывает его же.

```bash
python3 scripts/video_studio.py tz --request "сделай хорошее видео про наш ЖК" --out tz.json --markdown
```

## Структура ТЗ (JSON)

```jsonc
{
  "format": "1080x1920", "duration_sec": 17, "fps": 30,
  "scenes": [ { "n": 1, "t_start": 0, "t_end": 3, "shot": "drone",
               "shot_title": "Обзор новостройки с высоты (дрон)",
               "prompt": "...", "negative": "...",
               "text_on_screen": "5,9 млн ₽" } ],
  "voice": { "gender": "female", "age": "30–35", "tone": "спокойно, уверенно",
             "pace_wpm": 150, "text": "..." },
  "music": { "style": "инструментальное, без вокала", "lufs": -18, "duck_under_voice_db": -6 },
  "badge": { "style": "жёлтый круг S.T.", "position": "правый верхний угол", "on_every_scene": true },
  "cta": "Напиши КУПИТЬ",
  "qc": { "yavg_min": 105, "yavg_max": 135, "text_readable": true,
          "badge_present": true, "no_foreign_contacts": true },
  "facts": { "prices": ["5,9 млн ₽"], "areas": ["54 м²"], "floors": ["7"] },
  "needs_questions": []
}
```

## Вход / выход

**Вход**: папка с кадрами/исходниками (`--frames`) + текст задачи (что за ролик, хронометраж, формат, текст на экране, озвучка, музыка, CTA).

**Выход**:
- готовый MP4 (`1080x1920` или `720x1280`, 30 fps, H.264 + AAC);
- плейлист кадров / раскадровка (`tz.json` + `--markdown`);
- тексты: хук, подписи, CTA (`voice.text`, `scenes[].text_on_screen`);
- отчёт проверки качества: яркость (YAVG), резкость/размер, freeze-участки, разрешение, fps, звук, наличие бейджа S.T.

## Команды

```bash
video-studio tz    --request "текст" [--out tz.json] [--markdown]
video-studio build --tz tz.json --frames ./frames --out reel.mp4 [--music m.mp3] [--voice v.wav]
video-studio qc    --file reel.mp4 [--tz tz.json]
video-studio cover --file reel.mp4 --out cover.png [--at 1.0]   # превью-картинка
video-studio check          # реальная сборка тестового ролика + ffprobe-метрики
video-studio demo           # пример: размытая просьба → ТЗ
```

## Правила сборки (уже вшиты в `make_reel.py`)

- Формат 1080×1920, 30 fps; смена плана каждые 1.5–3 с (6 планов на 17 с).
- Переходы `xfade` 0.5 с между планами, прогрессия масштаба (зум + пан).
- Текст на экране: `drawtext` с `enable='between(t,start,end)'`, белый на чёрной плашке, низ кадра. Флаг `"text_scroll": true` у плана включает бегущую строку (~300 px/с, циклично).
- Движение в кадре осциллирующее (зум + пан по синусу): насыщения нет, «замерших» участков, которые ловит `freezedetect`, не возникает.
- Бейдж S.T. — жёлтый круг, правый верхний угол, на каждом плане.
- Звук: музыка −18 LUFS, duck под голос −6 dB, `loudnorm`; без голоса/музыки — тихая дорожка, чтобы ролик был готов к монтажу.

## Проверка перед отправкой (обязательно)

`video-studio qc --file reel.mp4`:
- ffprobe: разрешение, fps, кодек, длительность, размер файла, наличие звука;
- `signalstats`: YAVG — норма **105–135** для тёмного видео;
- `freezedetect` (n=0.001, d=0.8): статичных участков быть не должно;
- размер файла > 30 КБ/сек;
- вердикт: «готово к выдаче» / «нужен перерендер».

Если вердикт «нужен перерендер» — **перерендери, а не «и так сойдёт»**. Дополнительно (вручную, через `look`) проверь читаемость заголовков, наличие бейджа S.T. и отсутствие чужих контактов.

## Справочники (читать по необходимости)

| Файл | Когда читать |
|---|---|
| `references/prompts-video.md` | библиотека промтов: 10 сцен видео, негативный промт, параметры переходов, шаблон ТЗ, правило работы с размытой просьбой |
| `references/glossary-3d-video.md` | сленг и аббревиатуры 3D-видео (Cycles/Eevee, HDRI, PBR, dolly, xfade, LUFS, YAVG, dollhouse…) и типовые ошибки новичка |
| `references/cli-recipes.md` | готовые команды: `blender -b` рендер (preview 32 / final 128–256 samples + denoise), цепочка ffmpeg xfade 0.5 с на 6 кадров, музыка + голос с `sidechaincompress`, наложение бейджа и текста с `enable='between(t,3,7)'`, обязательный QC с YAVG/SATAVG |

## Связанные скиллы (использовать, не изобретать)

`blender-dollhouse-reel` (3D-рендер), `montage-smooth-transitions` (плавный монтаж), `video-qc-pipeline` и `render-quality-check` (проверка), `speech-generation` (озвучка), `music-generation` (музыка), `hyperframes` (HTML→MP4), навыки `bentobox-*` (бейдж S.T., карточки, CTA-кард, типографика, iso-room, side-panel, storyboard).

## Примеры

`examples/` — 5 разобранных сценариев:
1. `example-1-vague-to-reel.md` — размытая просьба → ТЗ → готовый MP4 (главный сценарий);
2. `example-2-ten-shots-with-music.md` — ролик из 10 кадров с музыкой;
3. `example-3-voiceover.md` — ролик с озвучкой;
4. `example-4-scrolling-text.md` — бегущая строка/субтитры;
5. `example-5-preview-and-qc.md` — превью-картинка и проверка готового ролика.

## Проверка установки

```bash
npx -y skills add Stason1985/st-skills --skill video-studio -a claude-code
python3 scripts/video_studio.py --help
python3 scripts/video_studio.py check   # собирает настоящий короткий ролик и печатает ffprobe-метрики
```

## Разрешения

- **Чтение:** только вход, переданный вызывающим, и файлы по путям из `--tz`/`--file`;
- **Запись:** только рабочие файлы ролика и отчёты QC по путям из `--out`/`--file` (путь задаёт вызывающий); чужие файлы не создаются и не изменяются;
- **Сеть:** по умолчанию сетевых вызовов нет; удалённое сжатие включается только при явно заданной переменной окружения `SPRU_SQUEEZE_URL`, API-ключи не требуются;
- **Удаление:** удаляются только собственные временные рабочие файлы навыка;
- **Запуск внешних программ:** `ffmpeg`, `ffprobe` (и `blender`, если он есть в системе) — без сети и без установки пакетов.
- **Секреты:** не читаются и не попадают в логи;
- **Вне переданного файла:** ничего не меняется, системные каталоги не читаются.
