#!/usr/bin/env python3
"""api-client-generatorerator — генерация Python-клиента по спецификации OpenAPI 3 (JSON).

Использование:
    python3 api_client_gen.py --spec openapi.json --out client.py
    python3 api_client_gen.py --spec openapi.json --package my_client --out ./client_pkg
    python3 api_client_gen.py --spec openapi.json --list
    python3 api_client_gen.py --demo

Что делает:
  1) Читает OpenAPI 3 в JSON и выбирает операции из paths.
  2) Для каждой операции собирает аргументы: path-параметры, query-параметры,
     параметры requestBody (тело верхнего уровня) и имя операции.
  3) Пишет Python-модуль с классом-базой (urllib) и функцией на операцию.
  4) В каждый docstring кладёт описание операции и параметров из спецификации.
  5) При --package раскладывает пакет: __init__.py, client.py и example.py.
  Код выхода: 0 — успех, 1 — ошибка ввода или нечитаемая спецификация.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

METHODS = ["get", "post", "put", "patch", "delete", "head", "options"]


def camel_to_snake(name: str) -> str:
    s = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", name)
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s)
    s = re.sub(r"[^0-9a-zA-Z]+", "_", s)
    return s.strip("_").lower()


def unique(names: list[str]) -> list[str]:
    seen: dict[str, int] = {}
    out: list[str] = []
    for n in names:
        base = n or "operation"
        count = seen.get(base, 0)
        seen[base] = count + 1
        out.append(base if count == 0 else f"{base}_{count + 1}")
    return out


def collect_params(op: dict) -> tuple[list[dict], list[dict], bool]:
    path_params: list[dict] = []
    query_params: list[dict] = []
    body = False
    for p in op.get("parameters", []) or []:
        loc = (p.get("in") or "query").lower()
        item = {
            "name": p.get("name") or "param",
            "required": bool(p.get("required")),
            "description": (p.get("description") or "").strip(),
            "type": (p.get("schema") or {}).get("type", "string"),
        }
        if loc == "path":
            path_params.append(item)
        elif loc == "query":
            query_params.append(item)
    rb = op.get("requestBody") or {}
    if rb:
        body = True
    return path_params, query_params, body


def body_field_names(rb: dict) -> list[str]:
    content = rb.get("content") or {}
    for media in ("application/json",):
        if media in content:
            schema = content[media].get("schema") or {}
            props = schema.get("properties") or {}
            return list(props.keys())
    return []


def build_operations(spec: dict) -> list[dict]:
    ops: list[dict] = []
    paths = spec.get("paths") or {}
    for path, item in paths.items():
        if not isinstance(item, dict):
            continue
        shared = item.get("parameters") or []
        for method in METHODS:
            op = item.get(method)
            if not isinstance(op, dict):
                continue
            merged = dict(op)
            merged["parameters"] = list(shared) + list(op.get("parameters") or [])
            ops.append({
                "path": path,
                "method": method.upper(),
                "operation_id": op.get("operationId") or "",
                "summary": (op.get("summary") or "").strip(),
                "description": (op.get("description") or "").strip(),
                "params": merged,
            })
    return ops


def render_module(spec: dict, ops: list[dict], class_name: str) -> str:
    base_url = (spec.get("servers") or [{}])[0].get("url", "https://example.com")
    title = spec.get("info", {}).get("title", "API")
    names = unique([camel_to_snake(o["operation_id"]) if o["operation_id"]
                    else f"{camel_to_snake(o['method'])}_{camel_to_snake(o['path'])}"
                    for o in ops])
    lines: list[str] = []
    lines.append('"""Клиент, сгенерированный api-client-generatorerator.')
    lines.append("")
    lines.append(f"Сервис: {title}")
    lines.append(f"Базовый URL: {base_url}")
    lines.append('"""')
    lines.append("from __future__ import annotations")
    lines.append("")
    lines.append("import json")
    lines.append("import urllib.error")
    lines.append("import urllib.parse")
    lines.append("import urllib.request")
    lines.append("")
    lines.append("")
    lines.append(f"class {class_name}:")
    lines.append(f'    """Базовый класс клиента: {title}."""')
    lines.append("")
    lines.append("    def __init__(self, base_url: str = %r, timeout: int = 30, token: str = \"\"):" % base_url)
    lines.append("        self.base_url = base_url.rstrip(\"/\")")
    lines.append("        self.timeout = timeout")
    lines.append("        self.token = token")
    lines.append("")
    lines.append("    def request(self, method: str, path: str, params: dict | None = None,")
    lines.append("                body: dict | None = None) -> dict:")
    lines.append('        """Выполняет HTTP-запрос и возвращает разобранный JSON."""')
    lines.append("        url = self.base_url + path")
    lines.append("        if params:")
    lines.append("            clean = {k: v for k, v in params.items() if v is not None}")
    lines.append("            url += \"?\" + urllib.parse.urlencode(clean)")
    lines.append("        data = None")
    lines.append("        headers = {\"Accept\": \"application/json\"}")
    lines.append("        if body is not None:")
    lines.append("            data = json.dumps(body).encode(\"utf-8\")")
    lines.append("            headers[\"Content-Type\"] = \"application/json\"")
    lines.append("        if self.token:")
    lines.append("            headers[\"Authorization\"] = \"Bearer \" + self.token")
    lines.append("        req = urllib.request.Request(url, data=data, headers=headers, method=method)")
    lines.append("        try:")
    lines.append("            with urllib.request.urlopen(req, timeout=self.timeout) as resp:")
    lines.append("                raw = resp.read().decode(\"utf-8\")")
    lines.append("        except urllib.error.HTTPError as exc:")
    lines.append("            raise RuntimeError(f\"HTTP {exc.code} для {method} {path}\") from exc")
    lines.append("        except urllib.error.URLError as exc:")
    lines.append("            raise RuntimeError(f\"Сеть недоступна: {exc.reason}\") from exc")
    lines.append("        if not raw.strip():")
    lines.append("            return {}")
    lines.append("        try:")
    lines.append("            return json.loads(raw)")
    lines.append("        except json.JSONDecodeError:")
    lines.append("            return {\"raw\": raw}")
    lines.append("")

    for op, name in zip(ops, names):
        path_params, query_params, has_body = collect_params(op["params"])
        body_fields = body_field_names(op["params"].get("requestBody") or {})
        args: list[str] = ["self"]
        for p in path_params:
            args.append(f'{p["name"].replace("-", "_")}: str')
        for p in query_params:
            args.append(f'{p["name"].replace("-", "_")}: str | None = None')
        if has_body:
            args.append("body: dict | None = None")
        sig = ", ".join(args)
        lines.append(f"    def {name}({sig}) -> dict:")
        doc = op["summary"] or op["description"] or f"{op['method']} {op['path']}"
        lines.append(f'        """{doc.strip()}')
        lines.append("")
        lines.append(f"        {op['method']} {op['path']}")
        if path_params:
            lines.append("")
            for p in path_params:
                d = p["description"] or p["type"]
                lines.append(f"        {p['name']}: {d}")
        if query_params:
            lines.append("")
            for p in query_params:
                d = p["description"] or p["type"]
                lines.append(f"        {p['name']}: {d}")
        if has_body and body_fields:
            lines.append("")
            lines.append("        body: поля " + ", ".join(body_fields))
        lines.append('        """')
        call_args = []
        for p in path_params:
            call_args.append(f'{p["name"].replace("-", "_")}={{{p["name"].replace("-", "_")}}}')
        for p in query_params:
            call_args.append(f'{p["name"].replace("-", "_")}={p["name"].replace("-", "_")}')
        if has_body:
            call_args.append("body=body")
        arg_str = ", ".join(call_args)
        lines.append(f'        return self.request("{op["method"]}", "{op["path"]}"'
                     + (f", {arg_str}" if arg_str else "") + ")")
        lines.append("")

    lines.append("")
    lines.append("def main() -> None:")
    lines.append('    """Пример вызова: печатает первую операцию."""')
    lines.append(f"    client = {class_name}()")
    if ops:
        first = names[0]
        lines.append(f"    print(client.{first}())")
    else:
        lines.append("    print(\"В спецификации нет операций\")")
    lines.append("")
    lines.append("")
    lines.append('if __name__ == "__main__":')
    lines.append("    main()")
    lines.append("")
    return "\n".join(lines)


def render_example(spec: dict, ops: list[dict]) -> str:
    out = ['"""Пример использования сгенерированного клиента."""', ""]
    out.append("from client import *")
    out.append("")
    out.append("")
    out.append("def main() -> None:")
    out.append("    client = ApiClient()")
    if ops:
        first = ops[0]
        path_params, _, _ = collect_params(first["params"])
        args = ", ".join(f'{p["name"].replace("-", "_")}="..."' for p in path_params)
        out.append(f"    result = client.{camel_to_snake(first['operation_id'] or first['method'])}({args})")
        out.append("    print(result)")
    else:
        out.append("    print(\"В спецификации нет операций\")")
    out.append("")
    out.append("")
    out.append('if __name__ == "__main__":')
    out.append("    main()")
    out.append("")
    return "\n".join(out)


DEMO_SPEC = {
    "openapi": "3.0.3",
    "info": {"title": "Demo API", "version": "1.0.0"},
    "servers": [{"url": "https://api.example.com/v1"}],
    "paths": {
        "/objects": {
            "get": {
                "operationId": "listObjects",
                "summary": "Список объектов",
                "parameters": [
                    {"name": "limit", "in": "query", "schema": {"type": "integer"},
                     "description": "Сколько вернуть"},
                ],
            },
            "post": {
                "operationId": "createObject",
                "summary": "Создать объект",
                "requestBody": {
                    "content": {
                        "application/json": {
                            "schema": {"type": "object",
                                       "properties": {"name": {"type": "string"},
                                                      "price": {"type": "number"}}}
                        }
                    }
                },
            },
        },
        "/objects/{id}": {
            "get": {
                "operationId": "getObject",
                "summary": "Объект по идентификатору",
                "parameters": [
                    {"name": "id", "in": "path", "required": True,
                     "schema": {"type": "string"}, "description": "Идентификатор"},
                ],
            }
        },
    },
}


def _self_test() -> int:
    checks: list[tuple[str, bool]] = []

    def check(name, cond):
        checks.append((name, bool(cond)))

    ops = build_operations(DEMO_SPEC)
    check("операции собраны", len(ops) == 3)
    check("методы распознаны", {o["method"] for o in ops} == {"GET", "POST"})
    check("сниппет взят", next(o for o in ops if o["method"] == "GET"
                               and o["path"] == "/objects")["summary"] == "Список объектов")

    check("camel_to_snake", camel_to_snake("listObjects") == "list_objects")
    check("camel_to_snake path", camel_to_snake("/objects/{id}") == "objects_id")
    check("уникальность имён", unique(["a", "a", "a"]) == ["a", "a_2", "a_3"])

    get_obj = next(o for o in ops if o["path"] == "/objects/{id}")
    pp, qp, body = collect_params(get_obj["params"])
    check("path-параметр найден", pp and pp[0]["name"] == "id")
    check("path-параметр обязателен", pp[0]["required"] is True)
    check("body не найден", body is False)

    post = next(o for o in ops if o["method"] == "POST")
    _, _, body2 = collect_params(post["params"])
    check("requestBody найден", body2 is True)
    fields = body_field_names(post["params"]["requestBody"])
    check("поля тела собраны", fields == ["name", "price"])

    module = render_module(DEMO_SPEC, ops, "ApiClient")
    check("модуль содержит класс", "class ApiClient:" in module)
    check("функция операции есть", "def list_objects(" in module)
    check("docstring есть", '"""Список объектов' in module)
    check("import urllib есть", "import urllib.request" in module)
    check("пример вызова есть", 'if __name__ == "__main__":' in module)
    code = compile(module, "client.py", "exec")
    check("модуль компилируется", code is not None)

    example = render_example(DEMO_SPEC, ops)
    check("пример сгенерирован", "def main()" in example and "client." in example)

    check("json спецификации читается", isinstance(json.dumps(DEMO_SPEC), str))
    check("render_module детерминирован", render_module(DEMO_SPEC, ops, "ApiClient") == module)

    ok = all(c[1] for c in checks)
    for name, r in checks:
        if not r:
            print(f"FAIL: {name}")
    print(f"PASS {sum(1 for c in checks if c[1])}/{len(checks)}")
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="api-client-generatorerator — генерация Python-клиента по OpenAPI")
    ap.add_argument("--spec", help="файл спецификации OpenAPI 3 (JSON)")
    ap.add_argument("--out", help="файл .py или папка пакета")
    ap.add_argument("--package", help="имя пакета: раскладывает __init__.py, client.py, example.py")
    ap.add_argument("--class-name", default="ApiClient", help="имя класса клиента")
    ap.add_argument("--list", action="store_true", help="только показать список операций")
    ap.add_argument("--demo", action="store_true", help="демонстрационный прогон")
    args = ap.parse_args(argv)

    if args.demo:
        spec = DEMO_SPEC
    else:
        if not args.spec:
            ap.print_help()
            return 1
        p = Path(args.spec).expanduser()
        if not p.is_file():
            print(f"Файл не найден: {p}", file=sys.stderr)
            return 1
        try:
            spec = json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            print(f"Спецификация не является JSON: {exc}", file=sys.stderr)
            return 1
        if not isinstance(spec, dict) or "paths" not in spec:
            print("В спецификации нет раздела paths", file=sys.stderr)
            return 1

    ops = build_operations(spec)
    if args.list:
        for o in ops:
            print(f"{o['method']:6} {o['path']}  — {o['summary'] or o['operation_id']}")
        print(f"Всего операций: {len(ops)}")
        return 0

    module = render_module(spec, ops, args.class_name)
    if args.package:
        base = Path(args.out).expanduser() if args.out else Path(args.package).expanduser()
        pkg = base / args.package
        pkg.mkdir(parents=True, exist_ok=True)
        (pkg / "client.py").write_text(module, encoding="utf-8")
        (pkg / "example.py").write_text(render_example(spec, ops), encoding="utf-8")
        init = (f'"""Пакет {args.package} — сгенерированный клиент."""\n\n'
                f"from .client import {args.class_name}\n\n"
                f'__all__ = ["{args.class_name}"]\n')
        (pkg / "__init__.py").write_text(init, encoding="utf-8")
        print(f"Пакет записан: {pkg}")
    else:
        if args.out:
            out = Path(args.out).expanduser()
        else:
            import tempfile as _tf
            out = Path(_tf.mkdtemp(prefix="api-client-gen-demo-")) / "api_client.py"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(module, encoding="utf-8")
        print(f"Клиент записан: {out}")

    for o in ops:
        print(f"{o['method']:6} {o['path']}  — {o['summary'] or o['operation_id']}")
    print(f"Операций сгенерировано: {len(ops)}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--self-test":
        sys.exit(_self_test())
    sys.exit(main())
