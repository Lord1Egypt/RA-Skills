#!/usr/bin/env python3
"""最小 JSON Schema 校验（required/type/enum/const/minItems/minimum/maximum）。"""
import json, sys

def validate(data, schema, path="$"):
    errors = []
    t = schema.get("type")
    if t:
        type_map = {"object":dict,"array":list,"string":str,
                    "integer":int,"number":(int,float),"boolean":bool,"null":type(None)}
        types = t if isinstance(t,list) else [t]
        py_types = tuple(type_map[x] for x in types if x in type_map)
        if py_types and not isinstance(data, py_types):
            # bool is subclass of int; exclude
            if not (isinstance(data,bool) and int in py_types and not isinstance(data,bool)):
                errors.append(f"{path}: expected type {t}, got {type(data).__name__}")
                return errors
        if "integer" in types and isinstance(data,bool):
            errors.append(f"{path}: expected integer, got bool")
            return errors
        if "integer" in types and isinstance(data,float) and data == int(data):
            pass
    if "enum" in schema and data not in schema["enum"]:
        errors.append(f"{path}: value {data!r} not in enum {schema['enum']}")
    if "const" in schema and data != schema["const"]:
        errors.append(f"{path}: expected const {schema['const']!r}, got {data!r}")
    if isinstance(data,(int,float)) and not isinstance(data,bool):
        if "minimum" in schema and data < schema["minimum"]:
            errors.append(f"{path}: {data} < minimum {schema['minimum']}")
        if "maximum" in schema and data > schema["maximum"]:
            errors.append(f"{path}: {data} > maximum {schema['maximum']}")
    if isinstance(data, dict):
        for req in schema.get("required",[]):
            if req not in data:
                errors.append(f"{path}: missing required key {req!r}")
        props = schema.get("properties",{})
        for k,v in data.items():
            if k in props:
                errors += validate(v, props[k], f"{path}.{k}")
            else:
                add_props = schema.get("additionalProperties")
                if add_props is False:
                    errors.append(f"{path}: unexpected key {k!r}")
                elif isinstance(add_props, dict):
                    errors += validate(v, add_props, f"{path}.{k}")
    if isinstance(data, list):
        if "minItems" in schema and len(data) < schema["minItems"]:
            errors.append(f"{path}: array length {len(data)} < minItems {schema['minItems']}")
        if "maxItems" in schema and len(data) > schema["maxItems"]:
            errors.append(f"{path}: array length {len(data)} > maxItems {schema['maxItems']}")
        item_schema = schema.get("items")
        if item_schema:
            for i,v in enumerate(data):
                errors += validate(v, item_schema, f"{path}[{i}]")
    return errors

def main():
    if len(sys.argv) < 3:
        print("用法: pid_validate.py <schema.json> <data.json>"); sys.exit(1)
    schema = json.load(open(sys.argv[1], encoding="utf-8"))
    data = json.load(open(sys.argv[2], encoding="utf-8"))
    errors = validate(data, schema)
    if errors:
        print("❌ Schema 校验失败 (%d 项):" % len(errors))
        for e in errors[:20]: print("  " + e)
        sys.exit(1)
    else:
        print("✅ Schema 校验通过")

if __name__ == "__main__":
    main()
