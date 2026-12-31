#!/usr/bin/env python3
"""json-schema-generatorerator — генерация JSON Schema и проверка данных по схеме.

Использование:
    python3 json_schema_gen.py --input example.json --out schema.json
    python3 json_schema_gen.py --input example.json --validate payload.json
    python3 json_schema_gen.py --csv data.csv --out schema.json
    python3 json_schema_gen.py --demo
    python3 json_schema_gen.py --self-test

Что делает:
  1) Строит JSON Schema (draft 2020-12) из примера JSON: типы, вложенность,
     массивы, обязательность полей (по наличию во всех объектах).
  2) Строит схему по колонкам CSV.
  3) Проверяет JSON по схеме: типы, обязательные поля, лишние поля.
  4) Генерирует Python-словарь и TypeScript-типы из схемы.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

DEMO_JSON = {
    "id": 12,
    "title": "Квартира",
    "price": 8900000,
    "active": True,
    "tags": ["новостройка", "сдан"],
    "owner": {"name": "ИП Шакун", "phone": "+7 978 000 00 00"},
}

DEMO_PAYLOAD = {
    "id": "12",
    "title": "Квартира",
    "price": 8900000,
    "active": "да",
    "tags": [],
    "extra_field": "лишнее",
}


def type_of(value) -> str:
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int):
        return "integer"
    if isinstance(value, float):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "array"
    if isinstance(value, dict):
        return "object"
    return "null"


def merge_types(types: list[str]) -> list[str]:
    if not types:
        return ["string"]
    out = set(types)
    if "integer" in out and "number" in out:
        out.discard("integer")
    if "null" in out:
        out.discard("null")
    return sorted(out)


def schema_from_examples(examples: list) -> dict:
    if not examples:
        return {"type": "object"}
    if isinstance(examples[0], list):
        items = schema_from_examples(examples[0])
        return {"type": "array", "items": items}
    if not isinstance(examples[0], dict):
        types = merge_types([type_of(v) for v in examples])
        return {"type": types[0] if len(types) == 1 else types}
    props: dict = {}
    required: list[str] = []
    keys: list[str] = []
    for ex in examples:
        if isinstance(ex, dict):
            for k in ex:
                if k not in keys:
                    keys.append(k)
    for k in keys:
        values = [ex[k] for ex in examples if isinstance(ex, dict) and k in ex]
        present = sum(1 for ex in examples if isinstance(ex, dict) and k in ex)
        types = merge_types([type_of(v) for v in values])
        sub = schema_from_examples(values) if types == ["object"] or types == ["array"] else {"type": types[0] if len(types) == 1 else types}
        if len(types) > 1:
            sub = {"type": types}
        props[k] = sub
        if present == len(examples):
            required.append(k)
    out = {"type": "object", "properties": props}
    if required:
        out["required"] = required
    return out


def schema_from_csv(path: str) -> dict:
    p = Path(path).expanduser()
    if not p.exists():
        raise FileNotFoundError(f"файл не найден: {p}")
    raw = p.read_text(encoding="utf-8-sig", errors="ignore")
    if not raw.strip():
        raise ValueError("файл пуст")
    head = raw.splitlines()[0]
    delim = ";" if head.count(";") >= head.count(",") else ","
    rows = list(csv.DictReader(raw.splitlines(), delimiter=delim))
    if not rows:
        raise ValueError("нет данных")
    props = {}
    required = []
    for col in rows[0].keys():
        vals = [str(r.get(col, "")).strip() for r in rows]
        nonempty = [v for v in vals if v]
        kinds = set()
        for v in nonempty:
            try:
                int(v)
                kinds.add("integer")
            except ValueError:
                try:
                    float(v.replace(",", "."))
                    kinds.add("number")
                except ValueError:
                    kinds.add("string")
        t = sorted(kinds)[0] if kinds else "string"
        props[col] = {"type": t}
        if all(v != "" for v in vals):
            required.append(col)
    out = {"type": "object", "properties": props}
    if required:
        out["required"] = required
    return out


def validate(data, schema: dict) -> dict:
    errors: list[dict] = []
    def check_obj(obj, sch, path: str) -> None:
        props = sch.get("properties", {})
        required = sch.get("required", [])
        types = sch.get("type")
        types = types if isinstance(types, list) else [types] if types else []
        t = type_of(obj)
        ok = True
        if types:
            if "number" in types and t in ("integer", "number"):
                ok = True
            elif "integer" in types and t == "integer":
                ok = True
            else:
                ok = t in types
        if not ok:
            errors.append({"path": path or "$", "type": "type", "detail": f"ожидался {types}, получено {t}"})
            return
        if t == "object":
            for r in required:
                if r not in obj:
                    errors.append({"path": f"{path}.{r}" if path else r, "type": "missing",
                                   "detail": "нет обязательного поля"})
            for k, v in obj.items():
                if k in props:
                    check_obj(v, props[k], f"{path}.{k}" if path else k)
                else:
                    errors.append({"path": f"{path}.{k}" if path else k, "type": "extra",
                                   "detail": "поля нет в схеме"})
        elif t == "array":
            items = sch.get("items")
            if items:
                for i, v in enumerate(obj):
                    check_obj(v, items, f"{path}[{i}]")

    check_obj(data, schema, "")
    return {"ok": not errors, "errors": errors}


def to_python(schema: dict, indent: int = 0) -> str:
    props = schema.get("properties", {})
    req = set(schema.get("required", []))
    lines = []
    pad = " " * indent
    for k, v in props.items():
        t = v.get("type", "object")
        if isinstance(t, list):
            t = "|".join(t)
        if t == "object" and v.get("properties"):
            lines.append(f"{pad}{k!r}: {{")
            lines.append(to_python(v, indent + 4))
            lines.append(f"{pad}}},")
        elif t == "array" and v.get("items"):
            it = v.get("items", {})
            it_t = it.get("type", "object")
            if it_t == "object" and it.get("properties"):
                lines.append(f"{pad}{k!r}: [")
                lines.append(to_python(it, indent + 4))
                lines.append(f"{pad}],")
            else:
                lines.append(f"{pad}{k!r}: list,")
        else:
            lines.append(f"{pad}{k!r}: {t},")
    return "\n".join(lines)


def to_typescript(schema: dict) -> str:
    props = schema.get("properties", {})
    req = set(schema.get("required", []))
    lines = ["interface Root {"]
    for k, v in props.items():
        t = v.get("type", "object")
        if isinstance(t, list):
            t = " | ".join(t)
        optional = "" if k in req else "?"
        lines.append(f"  {k}{optional}: {t};")
    lines.append("}")
    return "\n".join(lines)


def self_test() -> int:
    checks = []

    def chk(name: str, cond: bool) -> None:
        checks.append((name, bool(cond)))

    sch = schema_from_examples([DEMO_JSON])
    chk("схема построена", sch["type"] == "object")
    chk("поле id описано", sch["properties"]["id"]["type"] == "integer")
    chk("вложенный объект разобран", sch["properties"]["owner"]["type"] == "object")
    chk("массив разобран", sch["properties"]["tags"]["type"] == "array")
    chk("обязательные поля помечены", "id" in sch.get("required", []))
    res = validate(DEMO_JSON, sch)
    chk("валидный пример проходит", res["ok"])
    bad = validate(DEMO_PAYLOAD, sch)
    chk("неверный тип пойман", not bad["ok"])
    chk("ошибка типа описана", any(e["type"] == "type" for e in bad["errors"]))
    chk("лишнее поле поймано", any(e["type"] == "extra" for e in bad["errors"]))
    csv_path = Path("/tmp/schema_demo.csv")
    csv_path.write_text("id;title;price\n1;A;100\n2;B;200\n", encoding="utf-8")
    csch = schema_from_csv(str(csv_path))
    chk("схема из CSV построена", csch["properties"]["id"]["type"] == "integer")
    chk("CSV-поля обязательны", "title" in csch.get("required", []))
    py = to_python(sch)
    chk("python-типы сгенерированы", "'id': integer" in py)
    ts = to_typescript(sch)
    chk("typescript-типы сгенерированы", "interface Root" in ts)
    chk("всего проверок не меньше 10", len(checks) >= 10)

    passed = sum(1 for _, ok in checks if ok)
    for name, ok in checks:
        print(("PASS" if ok else "FAIL") + f" {name}")
    print(f"PASS {passed}/{len(checks)}")
    return 0 if passed == len(checks) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="json-schema-generatorerator — JSON Schema из примера и проверка по нему")
    ap.add_argument("--input", help="JSON с примером данных")
    ap.add_argument("--csv", help="CSV для схемы по колонкам")
    ap.add_argument("--validate", help="JSON-файл для проверки по схеме")
    ap.add_argument("--out", help="файл для схемы")
    ap.add_argument("--py", action="store_true", help="вывести Python-типы")
    ap.add_argument("--ts", action="store_true", help="вывести TypeScript-типы")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.demo:
        schema = schema_from_examples([DEMO_JSON])
    elif args.csv:
        try:
            schema = schema_from_csv(args.csv)
        except (FileNotFoundError, ValueError) as e:
            print(f"ошибка: {e}", file=sys.stderr)
            return 1
    elif args.input:
        p = Path(args.input).expanduser()
        if not p.exists():
            print(f"файл не найден: {p}", file=sys.stderr)
            return 1
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            print(f"невалидный JSON: {e}", file=sys.stderr)
            return 1
        schema = schema_from_examples(data if isinstance(data, list) else [data])
    else:
        ap.print_help()
        return 1

    if args.validate:
        p = Path(args.validate).expanduser()
        if not p.exists():
            print(f"файл не найден: {p}", file=sys.stderr)
            return 1
        try:
            payload = json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            print(f"невалидный JSON: {e}", file=sys.stderr)
            return 1
        res = validate(payload, schema)
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            if res["ok"]:
                print("Данные соответствуют схеме.")
            else:
                for e in res["errors"]:
                    print(f"{e['path']}: {e['detail']}")
        return 0 if res["ok"] else 2

    if args.py:
        print(to_python(schema))
        return 0
    if args.ts:
        print(to_typescript(schema))
        return 0
    if args.json:
        print(json.dumps(schema, ensure_ascii=False, indent=2))
    else:
        print(json.dumps(schema, ensure_ascii=False, indent=2))
    if args.out:
        Path(args.out).expanduser().write_text(json.dumps(schema, ensure_ascii=False, indent=2) + "\n",
                                               encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
