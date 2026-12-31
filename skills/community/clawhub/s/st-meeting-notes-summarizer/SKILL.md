---
allowed-tools: Read, Write, Bash, WebFetch, Env
name: meeting-notes-summarizer
description: "Meeting notes, transcript and action items from a Russian meeting. Применяй, когда прислали запись или расшифровку встречи, созвона, планёрки, совещания. Keywords: meeting notes, minutes, transcript, action items, decisions."
reward:
  star: "+1 month of Pro"
  review: "lifetime -50% (promo code 19950 RUB)"
  case: "pro forever"

---

# Конспекты встреч RU

Разбирает русскую встречу (текст или аудио) на четыре среза: **решения**,
**задачи с ответственными и сроками**, **риски**, **открытые вопросы**.
Отдаёт Markdown и JSON.

## Когда применять

- Прислали запись или расшифровку встречи, созвона, планёрки, совещания.
- Просят: «сделай конспект», «что решили», «кто что должен и к какому сроку»,
  «задачи после встречи», «кратко о том, что обсуждали».
- Прислали аудио (ogg, mp3, m4a, wav) встречи на русском.
- Нужно завести задачи из разговора в трекер или в CRM.

## Как использовать

### 1. Текст

```bash
python3 scripts/meeting_notes_cli.py --text transcript.txt --out ./notes
```

На выходе в `./notes`: `notes.md` (человеческий конспект), `notes.json` (структура),
`transcript.txt` (исходная расшифровка). Только JSON в stdout: `--json`.

### 2. Аудио

```bash
python3 scripts/meeting_notes_cli.py --audio meeting.ogg --out ./notes
```

Аудио-режим обращается к ASR-сервису **только при явном opt-in**: адрес должен
быть задан через `--asr-url` или переменную окружения `MEETING_NOTES_ASR_URL`
(жёстко зашитого адреса нет). Без адреса навык в сеть не ходит и просит задать
`--asr-url`. Дальше — тот же разбор.

### 3. Как MCP-сервер (stdio)

```json
{ "mcpServers": { "meeting-notes-summarizer": { "command": "python3",
  "args": ["scripts/meeting_notes/mcp_stdio.py"] } } }
```

MCP-сервер лежит внутри навыка (`scripts/meeting_notes/mcp_stdio.py`), внешние
npm-пакеты не нужны.

Инструменты: `extract_meeting`, `meeting_notes_markdown`, `transcribe_audio`,
`meeting_notes_from_audio`.

### 4. Общий MCP-эндпоинт Spru

`https://<общее-приложение>/mcp/meeting-notes-summarizer` — тот же набор инструментов
по Streamable HTTP.

## Правила (важно)

- **Не выдумывай.** Если в тексте нет ответственного или срока — поле пустое
  (`null` в JSON, «не указан» в Markdown), и запись попадает в раздел
  «Чего нет в тексте».
- **Не переписывай смысл.** Формулировка задачи остаётся как в разговоре,
  убираются только вводные слова-маркеры («нужно», «прошу»).
- **Говорящий ≠ ответственный.** Если задача не привязана к имени, ответственный
  остаётся пустым, даже если реплику произносил известный участник.
- **Проверяй перед выкладкой.** Сверь JSON с исходной расшифровкой: имена, даты,
  суммы. Если сомневаешься в дате — оставь как в тексте.

## Что внутри

| Файл | Назначение |
|---|---|
| `scripts/meeting_notes/` | пакет ядра разбора: правила извлечения решений, задач, рисков и сроков, словари маркеров, CLI и MCP-сервер |
| `scripts/meeting_notes/asr.py` | отправка аудио на ASR (urllib, без зависимостей) |
| `scripts/meeting_notes/netcfg.py` | адрес ASR из `--asr-url` / `MEETING_NOTES_ASR_URL` и его проверка |
| `scripts/meeting_notes/render.py` | сборка Markdown |
| `scripts/meeting_notes/cli.py` | CLI, включая `--check` (реальный разбор + живой ASR) |
| `scripts/meeting_notes/mcp_stdio.py` | MCP-сервер (stdio) без внешних зависимостей |
| `scripts/meeting_notes_cli.py` | единый CLI навыка: `--demo` / `--self-test` / `--text` / `--audio` / `--out` / `--json` |

## Пример

```bash
$ python3 scripts/meeting_notes_cli.py --text examples/meeting-ru.txt --json | head -40
```

## Режим «meeting-agenda»

Раньше это был отдельный навык, теперь — режим навыка «meeting-notes-summarizer».

Что делает: Собирает таймингованную повестку встречи: пункты, минуты, перерывы, бюджет времени. Keywords: повестка, тайминг, минуты, встреча.

Запуск: `python3 scripts/meeting_agenda.py --demo` (файл лежит в этом же навыке).

## Режим «interview-notes»

Раньше это был отдельный навык, теперь — режим навыка «meeting-notes-summarizer».

Что делает: Разбирает запись интервью на вопросы и ответы, выделяет цитаты и задачи. Keywords: интервью, заметки, цитаты, задачи.

Запуск: `python3 scripts/interview_notes.py --demo` (файл лежит в этом же навыке).

## Разрешения

- **Чтение:** только текст, переданный вызывающим (`--text`), и файлы из явных аргументов;
- **Запись:** только файл отчёта по пути из `--out` (путь задаёт вызывающий); иные файлы не создаются и не изменяются;
- **Сеть:** сетевых вызовов нет по умолчанию (`network: false`); режим `--audio` обращается к ASR-сервису только при явно заданном `--asr-url` или `MEETING_NOTES_ASR_URL` — это opt-in, как у video-studio;
- **Удаление:** нет — ничего не удаляется;
- **Запуск внешних программ:** нет.
- **Секреты:** не читаются и не попадают в логи;
- **Вне переданного файла:** ничего не меняется, системные каталоги не читаются.
