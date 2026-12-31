#!/usr/bin/env python3
"""Skill + MCP Builder — генератор заготовки агентского скилла и MCP-сервера из описания.

Полностью офлайн: только стандартная библиотека, без внешних API и секретов.
Собственная реализация: шаблоны и JSON-RPC-сервер написаны с нуля.

Использование:
    python3 skill_mcp_builder.py --demo
    python3 skill_mcp_builder.py --name lead-form --desc "Проверка формы заявки" --out ./build
"""
from __future__ import annotations
import sys as _sys
if "--self-test" in _sys.argv:
    import os as _os
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
    from _selftest import run_self_test
    raise SystemExit(run_self_test(__file__))

import argparse
import json
import re
from pathlib import Path

LICENSE = """MIT License

Copyright (c) 2026 Stas Shakun (S.T.)

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""

INSTALL_SH = """#!/usr/bin/env bash
# Установка {name} (skill + MCP).
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"

echo "== проверка =="
python3 --version
python3 "$DIR/skills/{name}/scripts/{name}.py" --help >/dev/null
python3 "$DIR/skills/{name}/scripts/{name}.py" --demo >/dev/null

echo "== копирование скилла =="
TARGET="${{SKILLS_DIR:-$HOME/.claude/skills}}"
mkdir -p "$TARGET/{name}"
cp -r "$DIR/skills/{name}/." "$TARGET/{name}/"
echo "Скилл установлен: $TARGET/{name}"

echo "== MCP =="
echo 'Сервер запускается так:'
echo "  python3 $DIR/skills/{name}/scripts/{name}_server.py"
echo 'И подключается в конфиге агента как stdio-сервер.'
"""

SERVER_TEMPLATE = '''#!/usr/bin/env python3
"""MCP-сервер «{name}» — JSON-RPC 2.0 поверх stdio, только стандартная библиотека.

Сгенерирован скилл-билдером. Реализует initialize, tools/list и tools/call.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

SERVER_NAME = "{name}"
SERVER_VERSION = "0.1.0"
TOOLS = [
    {{
        "name": "{name}_demo",
        "description": "{desc}",
        "inputSchema": {{
            "type": "object",
            "properties": {{"text": {{"type": "string", "description": "Входные данные"}}}},
            "required": [],
        }},
    }},
]


def run_demo(text: str = "") -> dict:
    """Полезная нагрузка инструмента: собственный текст, без сети."""
    value = (text or "").strip()
    return {{
        "ok": True,
        "tool": SERVER_NAME + "_demo",
        "input_chars": len(value),
        "result": value or "{name} готов к работе (демо-режим, офлайн)",
    }}


def handle(msg: dict) -> dict | None:
    method = msg.get("method")
    rid = msg.get("id")
    if method == "initialize":
        result = {{
            "protocolVersion": "2024-11-05",
            "capabilities": {{"tools": {{}}}},
            "serverInfo": {{"name": SERVER_NAME, "version": SERVER_VERSION}},
        }}
    elif method == "tools/list":
        result = {{"tools": TOOLS}}
    elif method == "tools/call":
        params = msg.get("params") or {{}}
        args = params.get("arguments") or {{}}
        if params.get("name") != SERVER_NAME + "_demo":
            if rid is None:
                return None
            return {{"jsonrpc": "2.0", "id": rid,
                    "error": {{"code": -32601, "message": "unknown tool"}}}}
        payload = run_demo(str(args.get("text", "")))
        result = {{"content": [{{"type": "text", "text": json.dumps(payload, ensure_ascii=False)}}]}}
    elif method in ("notifications/initialized", "notifications/cancelled"):
        return None
    else:
        if rid is None:
            return None
        return {{"jsonrpc": "2.0", "id": rid,
                "error": {{"code": -32601, "message": f"method not found: {{method}}"}}}}
    if rid is None:
        return None
    return {{"jsonrpc": "2.0", "id": rid, "result": result}}


def main() -> int:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        resp = handle(msg)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''

SCRIPT_TEMPLATE = '''#!/usr/bin/env python3
"""{name} — {desc}

Сгенерирован скилл-билдером. Замените тело функций на свою логику.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def run(text: str = "") -> dict:
    """Полезная нагрузка скилла: офлайн, без сети."""
    value = (text or "").strip()
    return {{
        "skill": "{name}",
        "input_chars": len(value),
        "output": value or "{name}: задача выполнена (демо)",
    }}


DEMO_TEXT = "{demo_text}"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="{name}",
        description="{desc}",
    )
    ap.add_argument("--text", help="входные данные")
    ap.add_argument("--json", action="store_true", help="вывод в JSON")
    ap.add_argument("--demo", action="store_true", help="офлайн-пример")
    args = ap.parse_args(argv)
    if not args.demo and not args.text:
        ap.error("нужен --demo или --text")
        return 2
    result = run(DEMO_TEXT if args.demo else args.text)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(result["output"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''

SKILL_MD = """---
name: {name}
description: "{desc}"
---

# {title}

{desc_long}

## Когда срабатывает

1. Пользователь просит {trigger}.
2. В задаче есть входной текст или файл, который нужно обработать офлайн.
3. Нужна предсказуемая проверка результата без внешних сервисов.

## Как пользоваться

```bash
python3 skills/{name}/scripts/{name}.py --help
python3 skills/{name}/scripts/{name}.py --demo
python3 skills/{name}/scripts/{name}.py --text "входные данные" --json
```

## Порядок работы

1. Прочитай этот файл и запусти `--demo`, чтобы убедиться, что скрипт на месте.
2. Собери входные данные ровно в том виде, как описал пользователь.
3. Запусти скрипт, покажи результат и поясни ключевые поля.
4. Если входных данных не хватает — спроси один-два уточняющих вопроса, не додумывай.

## Ограничения

- Работает офлайн, только стандартная библиотека Python 3.12.
- Внешние API и секреты не используются: если задача требует сети — скажи об этом прямо.
"""

SKILL_EN = """---
name: {name}
description: "{desc_en}"
---

# {title_en}

{desc_en_long}

## When it triggers

1. The user asks to {trigger_en}.
2. There is input text or a file to process offline.
3. A deterministic check is needed without external services.

## Usage

```bash
python3 skills/{name}/scripts/{name}.py --help
python3 skills/{name}/scripts/{name}.py --demo
```

## Order of work

1. Read this file, run `--demo` to confirm the script is in place.
2. Collect the input exactly as the user described it.
3. Run the script, show the result, explain the key fields.
4. Ask one or two clarifying questions instead of inventing missing data.

## Limits

- Offline, Python 3.12 standard library only. No external APIs, no secrets.
"""

README_MD = """# {title}

{desc_long}

## Установка

```bash
npx -y skills add Stason1985/{name}
```

или вручную: скопируй `skills/{name}` в `~/.claude/skills/{name}/` и проверь:

```bash
python3 skills/{name}/scripts/{name}.py --help
python3 skills/{name}/scripts/{name}.py --demo
```

## MCP-сервер

- Транспорт: stdio (JSON-RPC 2.0), без ключей и без сети.
- Запуск: `python3 skills/{name}/scripts/{name}_server.py`
- Имя в реестре MCP: `io.github.Stason1985/{name}`

## Требования

Python 3.12, стандартная библиотека. Сеть не нужна.

## Лицензия

MIT © Stas Shakun / S.T.
"""

README_EN = """# {title_en}

{desc_en_long}

## Install

```bash
npx -y skills add Stason1985/{name}
```

or copy `skills/{name}` into `~/.claude/skills/{name}/` and check:

```bash
python3 skills/{name}/scripts/{name}.py --help
python3 skills/{name}/scripts/{name}.py --demo
```

## MCP server

- Transport: stdio (JSON-RPC 2.0), no keys, no network.
- Run: `python3 skills/{name}/scripts/{name}_server.py`
- Registry name: `io.github.Stason1985/{name}`

## Requirements

Python 3.12, standard library only. No network required.

## License

MIT © Stas Shakun / S.T.
"""

INSTALL_MD = """# Установка {title}

## Вариант 1. skills-инсталлер

```bash
npx -y skills add Stason1985/{name}
```

## Вариант 2. Вручную

```bash
git clone https://github.com/Stason1985/{name}.git
cd {name}
python3 skills/{name}/scripts/{name}.py --demo
```

## Вариант 3. MCP (stdio)

```json
{{
  "mcpServers": {{
    "{name}": {{
      "command": "python3",
      "args": ["{name}/skills/{name}/scripts/{name}_server.py"]
    }}
  }}
}}
```

## Проверка

```bash
python3 skills/{name}/scripts/{name}.py --help
python3 skills/{name}/scripts/{name}.py --demo
```

Если демо отработало — установка прошла.
"""

EXAMPLE_MD = """# Пример: {title}

Вход:

```
{demo_text}
```

Команда:

```bash
python3 skills/{name}/scripts/{name}.py --text "{demo_text}" --json
```

Ожидаемый результат: JSON с полями `skill`, `input_chars` и `output`.
"""


def slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s or "new-skill"


def titleize(name: str) -> str:
    return " ".join(w.capitalize() for w in name.split("-"))


def package_json(name: str, desc: str, title: str) -> dict:
    return {
        "name": f"{name}-spru",
        "version": "0.1.0",
        "description": desc,
        "license": "MIT",
        "type": "module",
        "keywords": ["mcp", "agent-skills", "offline", "russian", name],
        "author": "Spru <szhmi@pm.me>",
        "homepage": f"https://spru-skills-mcp.spru.run/mcp/{name}/mcp",
        "repository": {"type": "git", "url": f"git+https://github.com/Stason1985/{name}.git"},
        "files": ["skills/", "README.md", "README.en.md", "LICENSE", "INSTALL.md",
                  "server.json", "examples/"],
        "bin": {f"{name}-spru": f"skills/{name}/scripts/{name}.py"},
        "engines": {"node": ">=18"},
        "dependencies": {},
        "mcpName": f"io.github.Stason1985/{name}",
    }


def server_json(name: str, desc: str) -> dict:
    return {
        "$schema": "https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json",
        "name": f"io.github.Stason1985/{name}",
        "description": desc,
        "version": "0.1.0",
        "websiteUrl": f"https://spru-skills-mcp.spru.run/mcp/{name}/mcp",
        "title": titleize(name),
        "repository": {"url": f"https://github.com/Stason1985/{name}", "source": "github"},
        "packages": [{
            "registryType": "npm",
            "registryBaseUrl": "https://registry.npmjs.org",
            "identifier": f"{name}-spru",
            "version": "0.1.0",
            "transport": {"type": "stdio"},
            "runtimeHint": "npx",
            "environmentVariables": [],
        }],
        "remotes": [{
            "type": "streamable-http",
            "url": f"https://spru-skills-mcp.spru.run/mcp/{name}/mcp",
        }],
    }


def build(name: str, desc: str, out: Path, demo_text: str) -> dict:
    title = titleize(name)
    desc_long = desc if len(desc) > 60 else desc + " Собственный офлайн-скилл: стандартная библиотека Python 3.12, без внешних API и секретов."
    desc_en = desc
    desc_en_long = desc_en + " Offline skill: Python 3.12 standard library only, no external APIs and no secrets."
    trigger = desc.lower().rstrip(".")
    trigger_en = "solve the task with this skill"
    root = out / name
    skill_dir = root / "skills" / name / "scripts"
    skill_dir.mkdir(parents=True, exist_ok=True)
    (root / "examples").mkdir(exist_ok=True)
    (root / "LICENSE").write_text(LICENSE, encoding="utf-8")
    (root / "install.sh").write_text(INSTALL_SH.format(name=name), encoding="utf-8")
    (root / "package.json").write_text(json.dumps(package_json(name, desc, title), ensure_ascii=False, indent=2), encoding="utf-8")
    (root / "server.json").write_text(json.dumps(server_json(name, desc), ensure_ascii=False, indent=2), encoding="utf-8")
    (root / "glama.json").write_text(json.dumps({
        "$schema": "https://glama.ai/mcp/schemas/server.json",
        "maintainers": [{"name": "Stas Shakun", "email": "szhmi@pm.me"}],
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    (root / "README.md").write_text(README_MD.format(name=name, title=title, desc_long=desc_long), encoding="utf-8")
    (root / "README.en.md").write_text(README_EN.format(name=name, title_en=titleize(name), desc_en_long=desc_en_long), encoding="utf-8")
    (root / "INSTALL.md").write_text(INSTALL_MD.format(name=name, title=title), encoding="utf-8")
    (root / "examples" / "demo.md").write_text(EXAMPLE_MD.format(name=name, title=title, demo_text=demo_text), encoding="utf-8")
    (root / "skills" / name / "SKILL.md").write_text(SKILL_MD.format(
        name=name, title=title, desc=desc, desc_long=desc_long, trigger=trigger), encoding="utf-8")
    (root / "skills" / name / "SKILL.en.md").write_text(SKILL_EN.format(
        name=name, title_en=titleize(name), desc_en=desc_en, desc_en_long=desc_en_long,
        trigger_en=trigger_en), encoding="utf-8")
    script = skill_dir / f"{name}.py"
    script.write_text(SCRIPT_TEMPLATE.format(name=name, desc=desc, demo_text=demo_text), encoding="utf-8")
    script.chmod(0o755)
    server = skill_dir / f"{name}_server.py"
    server.write_text(SERVER_TEMPLATE.format(name=name, desc=desc), encoding="utf-8")
    server.chmod(0o755)
    return {"root": str(root), "files": sorted(str(p.relative_to(root)) for p in root.rglob("*") if p.is_file())}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="skill-mcp-builder",
        description="Генератор заготовки агентского скилла и MCP-сервера из описания задачи.",
    )
    ap.add_argument("--name", help="имя скилла (латиницей, через дефис)")
    ap.add_argument("--desc", help="описание задачи одной строкой")
    ap.add_argument("--out", help="каталог для генерации")
    ap.add_argument("--json", action="store_true", help="вывод в JSON")
    ap.add_argument("--demo", action="store_true", help="офлайн-пример: собрать демо-скилл")
    args = ap.parse_args(argv)

    if args.demo:
        name = "lead-form-check"
        desc = "Проверка формы заявки: обязательные поля, подписи, отправка"
        import tempfile as _tf
        out = Path(_tf.mkdtemp(prefix="skill-mcp-demo-"))
        demo_text = "Имя: Стас; Телефон: +7 900 000-00-00"
    elif args.name and args.desc:
        name = slugify(args.name)
        desc = args.desc
        out = Path(args.out or ".")
        demo_text = "демо-вход"
    else:
        ap.error("нужен --demo или --name и --desc")
        return 2

    result = build(name, desc, out, demo_text)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"Собран пакет: {result['root']}")
        for f in result["files"]:
            print(f"  {f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
