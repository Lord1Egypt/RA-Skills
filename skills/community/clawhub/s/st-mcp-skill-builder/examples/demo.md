# Пример: mcp-skill-builder

## Вход

```bash
python3 scripts/skill_mcp_builder.py --demo
```

## Выход

```
Собран пакет: .skill-mcp-demo/lead-form-check
  INSTALL.md
  LICENSE
  README.en.md
  README.md
  examples/demo.md
  glama.json
  install.sh
  package.json
  server.json
  skills/lead-form-check/SKILL.en.md
  skills/lead-form-check/SKILL.md
  skills/lead-form-check/scripts/lead-form-check.py
  skills/lead-form-check/scripts/lead-form-check_server.py
```

## Что этот навык НЕ делает

- не выходит в сеть и не вызывает внешние API;
- не придумывает факты, которых нет во входных данных;
- не меняет файлы на диске (режим read-only).
