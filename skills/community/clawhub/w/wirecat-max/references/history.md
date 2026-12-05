# История: загрузка, выгрузка, ссылки

Читайте перед `messages sync`, починкой разрывов, `store export` или `messages link`.

## Загрузка истории

**`max personal messages sync` скачивает историю сразу — только по слову владельца**: это сотни запросов с
его аккаунта. Посчитать заранее нельзя: `--dry-run` для MAX отказывает. Скажите владельцу, что
один запуск — до 40 страниц по 30 сообщений с паузой 5–10 с, то есть 3–7 минут.

Подготовка после явно разрешённой загрузки: `messages sync <чат> --catch-up` с
`--catch-up-chunks`, `--catch-up-messages`, `--catch-up-time`; `--no-catch-up` отменяет
настройку `search_catch_up`. Модели не скачиваются, удалённый провайдер не вызывается.

Разрывы: сначала локальный `store gaps show <чат>`, затем только по слову владельца
`store gaps repair <чат> --fingerprint <хеш>`; ограничивайте `--max-gaps`, `--limit`,
`--repair-time`, `--page-size`, `--pause`. `--background` использует обычные задания.
В MCP найдите `store gaps show` и `store gaps repair` и `store jobs show` и `store jobs list` через `max_tools_search`,
затем используйте `max_read` или `max_write` для соответствующей команды. Не трактуйте неизвестные края или
пропущенные номера сообщений как доказательство потерянной истории.

## Выгрузка

**`max personal store export` выгружает только скачанное и прочитанное** и в MAX не ходит. Какие куски
чата скачаны целиком, показывает `max personal store status <чат>`; прежде чем отдать файл как «всю
переписку», сверьтесь с ним.

## Ссылки на сообщения

`messages link <chat> <message>` или `messages link <msg:locator>` проверяет сообщение в
архиве текущей учётной записи и возвращает locator без текста. Личный MAX пока не выдаёт
нативный permalink: `url: null`, `access: unavailable`, `reason: unsupported_provider`.
С `--offline` причина `offline`, подключения нет. Locator другой учётной записи отклоняется.
Это отдельная команда от `messages links` (связи разговоров).
