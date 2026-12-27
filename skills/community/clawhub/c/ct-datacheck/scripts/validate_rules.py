#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
validate_rules.py -- 校验自定义规则 JSON 是否符合 references/rule_schema.json。

零依赖、离线可用（B 档·不出域）。

支持三种输入形态（向后兼容 --rules 既有配置覆盖用法）：
  1. 规则数组：[{...}, {...}]
  2. 含 "rules" 键的对象：{"rules": [{...}]}
  3. 单条规则对象：{...}
  4. 纯配置覆盖对象（含 REQUIRED_VARS/RANGE_SPECS/CROSS_CFG 等且无 "rules" 键）：
     视为既有 --rules 配置覆盖用法，跳过规则对象校验（向后兼容）。

单条规则对象的必填字段与类型定义在 references/rule_schema.json（draft-07）。
"""
import os
import re
import sys
import json
import argparse

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_SCHEMA = os.path.join(HERE, "..", "references", "rule_schema.json")

# 既有 --rules 配置覆盖用法的已知键（无 "rules" 数组时按旧逻辑放行）
_LEGACY_CONFIG_KEYS = {
    "REQUIRED_VARS", "RANGE_SPECS", "CROSS_CFG", "CLINICAL_RANGES",
    "OUTLIER_CFG", "CT_TERMS", "CLINICAL_RANGES_LB", "CLINICAL_RANGES_VS",
}


def _load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _type_ok(value, typ):
    if typ == "string":
        return isinstance(value, str)
    if typ == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if typ == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if typ == "boolean":
        return isinstance(value, bool)
    if typ == "object":
        return isinstance(value, dict)
    if typ == "array":
        return isinstance(value, list)
    if typ == "null":
        return value is None
    return True


def _validate_obj(obj, schema, path_prefix, errors):
    """针对单条规则对象（type=object 的 schema）做校验。"""
    if not isinstance(obj, dict):
        errors.append("%s: 期望对象(object)，得到 %s" % (path_prefix, type(obj).__name__))
        return
    props = schema.get("properties", {})
    # required
    for req in schema.get("required", []):
        if req not in obj:
            errors.append("%s: 缺少必填字段 '%s'" % (path_prefix, req))
    # 各属性 + additionalProperties
    for key, val in obj.items():
        if key in props:
            _validate_value(val, props[key], "%s.%s" % (path_prefix, key), errors)
        else:
            if schema.get("additionalProperties", True) is False:
                errors.append("%s: 不允许的额外字段 '%s'" % (path_prefix, key))


def _validate_value(value, schema, path_prefix, errors):
    if not isinstance(schema, dict):
        return
    if "type" in schema:
        typ = schema["type"]
        if isinstance(typ, list):
            if not any(_type_ok(value, t) for t in typ):
                errors.append("%s: 类型应为 %s 之一，得到 %s"
                              % (path_prefix, typ, type(value).__name__))
        else:
            if not _type_ok(value, typ):
                errors.append("%s: 类型应为 %s，得到 %s"
                              % (path_prefix, typ, type(value).__name__))
    if "enum" in schema and value not in schema["enum"]:
        errors.append("%s: 值 %r 不在允许枚举 %s 中" % (path_prefix, value, schema["enum"]))
    if "minLength" in schema and isinstance(value, str) and len(value) < schema["minLength"]:
        errors.append("%s: 字符串长度应 ≥ %d（当前 %d）"
                      % (path_prefix, schema["minLength"], len(value)))
    if "pattern" in schema and isinstance(value, str) and not re.match(schema["pattern"], value):
        errors.append("%s: 值 %r 不匹配模式 %s" % (path_prefix, value, schema["pattern"]))
    if "items" in schema and isinstance(value, list):
        for i, item in enumerate(value):
            _validate_value(item, schema["items"], "%s[%d]" % (path_prefix, i), errors)
    if isinstance(value, dict) and (schema.get("type") == "object" or "properties" in schema):
        _validate_obj(value, schema, path_prefix, errors)


def _extract_objects(rules_data):
    """返回 (objects_or_None, kind)。objects 为 None 表示无需校验（legacy 配置 / 非法）。"""
    if isinstance(rules_data, list):
        return rules_data, "array"
    if isinstance(rules_data, dict):
        if "rules" in rules_data:
            return rules_data["rules"], "rules-key"
        if set(rules_data.keys()) & _LEGACY_CONFIG_KEYS:
            return None, "legacy-config"
        return [rules_data], "single-object"
    return None, "invalid"


def validate_rules(rules_data, schema_path=DEFAULT_SCHEMA):
    """校验规则数据。返回 (ok: bool, errors: list[str], n_objects: int)。"""
    with open(schema_path, encoding="utf-8") as f:
        schema = json.load(f)
    objects, kind = _extract_objects(rules_data)
    if objects is None:
        if kind == "legacy-config":
            return True, ["note: 检测到既有 --rules 配置覆盖用法（无 'rules' 数组），跳过规则对象校验"], 0
        return False, ["顶层数据应为规则数组 / 含 'rules' 键的对象 / 单条规则对象，得到 %s"
                       % type(rules_data).__name__], 0
    errors = []
    for i, obj in enumerate(objects):
        _validate_obj(obj, schema, "rules[%d]" % i, errors)
    return (len(errors) == 0), errors, len(objects)


def validate_file(path, schema_path=DEFAULT_SCHEMA):
    try:
        data = _load_json(path)
    except Exception as e:  # noqa: BLE001
        return False, ["无法解析 JSON 文件 %s: %s" % (path, e)], 0
    return validate_rules(data, schema_path)


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="校验自定义规则 JSON 是否符合 references/rule_schema.json")
    ap.add_argument("--rules", required=True, help="待校验的规则 JSON 文件")
    ap.add_argument("--schema", default=DEFAULT_SCHEMA, help="JSON Schema 文件路径")
    args = ap.parse_args(argv)
    ok, errors, n = validate_file(args.rules, args.schema)
    if ok:
        note = ""
        if errors:
            note = "（%s）" % errors[0]
        print("OK: 规则文件 %s 通过 schema 校验，共 %d 条规则%s" % (args.rules, n, note))
        return 0
    print("ERROR: 规则文件 %s 未通过 schema 校验：" % args.rules)
    for e in errors:
        print("  - %s" % e)
    return 1


if __name__ == "__main__":
    sys.exit(main())
