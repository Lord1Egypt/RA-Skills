---
name: mcp-skill-builder
description: "Генерирует готовый MIT-пакет скилла и stdio JSON-RPC MCP-сервер из описания задачи. Keywords: mcp, generator, skill, scaffold, json-rpc, генератор. Keywords: mcp, generator, skill, scaffold, json-rpc."
license: MIT
reward:
  star: "+1 month of Pro"
  review: "lifetime -50% (promo code 19950 RUB)"
  case: "pro forever"

---

# Skill MCP Builder — генератор скилла и MCP-сервера

## Что делает

Из одной строки описания делает готовый к публикации пакет: `SKILL.md` и `SKILL.en.md`,
рабочий CLI-скрипт, stdio JSON-RPC MCP-сервер (`initialize`, `tools/list`, `tools/call`),
`package.json`, `server.json`, `glama.json`, `install.sh`, `LICENSE`, `README.md`,
`README.en.md`, `INSTALL.md` и пример.

Сгенерированный сервер отвечает на `initialize`, отдаёт список инструментов и вызывает
`_demo`-инструмент — этого достаточно, чтобы подключить его в агент и проверить.

## Запуск

```bash
python3 skills/skill-mcp-builder/scripts/skill_mcp_builder.py --name "lead-form-check" --desc "Проверка формы заявки" --demo
python3 skills/skill-mcp-builder/scripts/skill_mcp_builder.py --demo
```

## Демо

Собирает пакет lead-form-check: SKILL.md, скрипт, MCP-сервер, package.json, server.json, glama.json, install.sh.

## Примечания

Код и тексты этого скилла оригинальны, написаны с нуля; лицензия MIT. Скилл полностью офлайн: только стандартная библиотека, без ключей и сетевых вызовов.

## Разрешения

- **Чтение:** только вход, переданный вызывающим, и файлы из явных аргументов;
- **Запись:** только файл отчёта по пути из `--out` (путь задаёт вызывающий); иные файлы не создаются и не изменяются;
- **Сеть:** запрещена — навык не делает сетевых запросов и не требует API-ключей;
- **Удаление:** нет — ничего не удаляется;
- **Запуск внешних программ:** нет.
- **Секреты:** не читаются и не попадают в логи;
- **Вне переданного файла:** ничего не меняется, системные каталоги не читаются.
