#!/usr/bin/env python3
"""离线数据契约读写兼容检查。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, ROUND_CEILING, ROUND_FLOOR, localcontext
from pathlib import Path

TITLE = "JSON Schema / Protobuf / Avro 数据契约演进前向/后向/全兼容破坏性变更校验器"
POLICY = "命名、文档、弃用及门禁策略均为拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅为静态辅助工具，非最终审计结论，发布前请复核真实读写样本。"
IDENT = r"[A-Za-z_][A-Za-z0-9_]*"
SNAKE = r"[a-z][a-z0-9]*(?:_[a-z0-9]+)*"
JSON_TYPES = "object array string boolean integer number null".split()
AVRO = "null boolean int long float double bytes string".split()
# 先用整数算出精确上界，避免 Decimal 上下文精度截断有效位。
AVRO_MAX = {"float": D((2**24 - 1) * 2**104), "double": D((2**53 - 1) * 2**971)}
PROMOTE = {"int": ("long", "float", "double"), "long": ("float", "double"),
           "float": ("double",), "bytes": ("string",), "string": ("bytes",)}
WIRES = {kind: wire for wire, kinds in (
    ("varint", "int32 int64 uint32 uint64 sint32 sint64 bool enum"),
    ("fixed32", "fixed32 sfixed32 float"), ("fixed64", "fixed64 sfixed64 double"),
    ("length", "string bytes message")) for kind in kinds.split()}
PROTO_TYPES = {token: kind for kind in WIRES for token in (kind, "TYPE_" + kind.upper())}
PROTO_LABELS = {token: label for label in ("optional", "required", "repeated")
                for token in (label, "LABEL_" + label.upper())}


def check(ok, reason="结构或取值不符合约定"):
    if not ok:
        raise ValueError(reason)


def keys(obj, required, optional=""):
    need = set(required.split())
    check(isinstance(obj, dict) and need <= obj.keys() <= need.union(optional.split()),
          "对象有缺失或未知字段，必填 " + required)


def name(value, dotted=False):
    check(isinstance(value, str) and all(re.fullmatch(IDENT, part)
          for part in (value.split(".") if dotted else [value])), "标识符无效")
    return value


def unique(items, allowed=None):
    check(isinstance(items, list))
    for item in items:
        if allowed is None:
            name(item)
        else:
            check(item in allowed)
    check(len(set(items)) == len(items), "列表存在重复项")
    return set(items)


def number(value):
    check(not isinstance(value, bool) and isinstance(value, (int, D)), "需要数值")
    n = D(value)
    check(n.is_finite(), "非有限数值")
    return n if n else D(0)


def integer(value):
    n = number(value)
    check(n == n.to_integral_value(rounding=ROUND_HALF_UP), "需要整数")
    return n


def metadata(obj, doc="doc"):
    check(isinstance(obj.get(doc, ""), str))
    check(type(obj.get("deprecated", False)) is bool)


def governance(namespace, title, fields, warn):
    if not namespace or not all(re.fullmatch(SNAKE, p) for p in namespace.split(".")):
        warn("NAMESPACE", "$", "命名空间缺失或不符合小写分段规范")
    if not re.fullmatch(r"[A-Z][A-Za-z0-9]*", title):
        warn("TYPE_NAME", "$", "类型名缺失或不符合大驼峰规范")
    for path, doc, deprecated in sorted(fields):
        if not re.fullmatch(SNAKE, path.split(".")[-1].partition("#")[0]):
            warn("FIELD_NAME", path, "建议使用小写下划线字段名")
        if not doc.strip():
            warn("MISSING_DOC", path, "缺少字段说明")
        if deprecated:
            warn("DEPRECATED", path, "已标记弃用，请核对迁移计划")


def json_node(obj, path, fields):
    keys(obj, "type", "description deprecated default title" +
         (" namespace $id" if path == "$" else "") +
         " properties required additionalProperties items enum minimum maximum minLength maxLength")
    metadata(obj, "description")
    for key in ("title", "$id", "namespace"):
        if key in obj:
            check(isinstance(obj[key], str) and obj[key].strip())
    types = obj["type"]
    kinds = unique(types if isinstance(types, list) else [types], JSON_TYPES)
    check(kinds)
    if "number" in kinds:
        kinds.add("integer")
    for family, keywords in (({"object"}, "properties required additionalProperties"),
                             ({"array"}, "items"), ({"string"}, "minLength maxLength enum"),
                             ({"number", "integer"}, "minimum maximum")):
        if obj.keys() & set(keywords.split()):
            check(kinds & family)
    node = dict(types=kinds, props={}, required=set(), additional=True)
    for low, high in (("minimum", "maximum"), ("minLength", "maxLength")):
        for key in (low, high):
            if key in obj:
                n = number(obj[key]) if low == "minimum" else integer(obj[key])
                check(low == "minimum" or n >= 0)
                node[key] = n
        if low in node and high in node:
            check(node[low] <= node[high], "范围上下界倒置")
    if "enum" in obj:
        values = obj["enum"]
        check(kinds == {"string"} and isinstance(values, list) and values
              and all(isinstance(v, str) for v in values) and len(set(values)) == len(values))
        low, high = node.get("minLength", 0), node.get("maxLength")
        node["enum"] = {v for v in values if low <= len(v) and (high is None or len(v) <= high)}
        check(node["enum"], "长度区间不含可用枚举值")
    if "number" in kinds and "minimum" in node and node["minimum"] == node.get("maximum"):
        point = node["minimum"]
        if point == point.to_integral_value(rounding=ROUND_HALF_UP):
            kinds.remove("number")  # 只剩已加入 kinds 的 integer 和可能的非数值类型。
    if "integer" in kinds and "number" not in kinds:
        for key, rounding in (("minimum", ROUND_CEILING), ("maximum", ROUND_FLOOR)):
            if key in node:
                node[key] = number(node[key].to_integral_value(rounding=rounding))
        if "minimum" in node and "maximum" in node:
            check(node["minimum"] <= node["maximum"], "区间不含整数")
    if "object" in kinds:
        props = obj.get("properties", {})
        check(isinstance(props, dict))
        node["additional"] = obj.get("additionalProperties", True)
        check(type(node["additional"]) is bool)
        node["required"] = unique(obj.get("required", []))
        check(node["required"] <= props.keys(), "必填字段未声明")
        for key, child in sorted(props.items()):
            p = path + "." + name(key)
            node["props"][key] = json_node(child, p, fields)
            fields.append((p, child.get("description", ""), child.get("deprecated", False)))
    if "items" in obj:
        node["items"] = json_node(obj["items"], path + "[]", fields)
    return node


def unrestricted_json(node):
    """本子集中接受任意 JSON 值的节点，包括无实质约束的子节点。"""
    return (node["types"] == set(JSON_TYPES)
            and not ({"minimum", "maximum", "maxLength", "enum"} & node.keys())
            and not node.get("minLength") and node["additional"] and not node["required"]
            and ("items" not in node or unrestricted_json(node["items"]))
            and all(unrestricted_json(prop) for prop in node["props"].values()))


def compare_json(w, r, path, fail):
    if w["types"] - r["types"]:
        fail("TYPE_NARROWED", path, "读端不接受部分写端类型")
    shared = w["types"] & r["types"]
    if "string" in shared and "enum" in r:
        allowed = w.get("enum", {""} if w.get("maxLength") == 0 else None)
        if allowed is None or allowed - r["enum"]:
            fail("ENUM_NARROWED", path, "读端字符串枚举范围缩小")
    for key in ("minimum", "maximum", "minLength", "maxLength"):
        if key not in r or not ({"string"} if key.endswith("Length")
                                else {"integer", "number"}) & shared:
            continue
        if key.endswith("Length") and "enum" in r:
            continue  # 读端枚举已与长度区间取交集。
        if key.endswith("Length") and "enum" in w:
            bound = min if key == "minLength" else max
            old = bound(map(len, w["enum"]))
        else:
            old = w.get(key, D(0) if key == "minLength" else None)
        if old is None or (r[key] > old if key.startswith("min") else r[key] < old):
            fail("RANGE_NARROWED", path, "读端收紧 " + key)
    if "array" in shared and "items" in r:
        if "items" in w:
            compare_json(w["items"], r["items"], path + "[]", fail)
        elif not unrestricted_json(r["items"]):
            fail("ITEMS_CONSTRAINED", path, "读端新增数组元素约束")
    if "object" not in shared:
        return
    for key in sorted(r["required"] - w["required"]):
        fail("REQUIRED_ADDED", path + "." + key, "写端无法保证读端必填项")
    if w["additional"] and not r["additional"]:
        fail("OBJECT_CLOSED", path, "读端禁止额外属性")
    for key in sorted(w["props"].keys() | r["props"].keys()):
        p = path + "." + key
        if key not in r["props"]:
            if not r["additional"]:
                fail("PROPERTY_REJECTED", p, "读端禁止该属性")
        elif key not in w["props"]:
            if w["additional"] and key not in r["required"] and not unrestricted_json(r["props"][key]):
                fail("OPEN_PROPERTY", p, "写端允许该属性携带任意值，读端新增约束")
        else:
            compare_json(w["props"][key], r["props"][key], p, fail)


def avro_type(value, namespace, path, fields, seen, first_match=False):
    if isinstance(value, list):
        check(value and not any(isinstance(v, list) for v in value))
        branches = [avro_type(v, namespace, path, fields, seen, first_match) for v in value]
        check(len({(b["kind"], b["id"]) for b in branches}) == len(branches), "联合分支重复")
        return dict(kind="union", branches=branches)
    if isinstance(value, str):
        check(value in AVRO, "未支持的 Avro 类型")
        return dict(kind=value, id=value)
    keys(value, "type", "name namespace doc fields symbols default items values")
    kind = value["type"]
    if kind in AVRO:
        keys(value, "type")
        return avro_type(kind, namespace, path, fields, seen, first_match)
    if kind in ("array", "map"):
        key = "items" if kind == "array" else "values"
        keys(value, "type " + key)
        child = avro_type(value[key], namespace, path+"[]", fields, seen, first_match)
        return dict(kind=kind, id=kind, child=child)
    check(kind in ("record", "enum"))
    keys(value, "type name " + ("fields" if kind == "record" else "symbols"),
         "namespace doc" + (" default" if kind == "enum" else ""))
    metadata(value)
    ns = name(value["namespace"], True) if "namespace" in value else namespace
    short = name(value["name"])
    check(short not in AVRO, "原语名不能用于命名类型")
    full = ".".join(filter(None, [ns, short]))
    check(full not in seen, "命名类型冲突")
    seen.add(full)
    node = dict(kind=kind, id=full, name=short)
    if kind == "enum":
        symbols = unique(value["symbols"])
        check(symbols and value.get("default", value["symbols"][0]) in symbols)
        node.update(symbols=symbols, fallback="default" in value)
        return node
    check(isinstance(value["fields"], list))
    node["fields"] = {}
    for f in value["fields"]:
        keys(f, "name type", "doc default deprecated")
        metadata(f)
        key = name(f["name"])
        check(key not in node["fields"], "字段重名")
        p = path + "." + key
        fields.append((p, f.get("doc", ""), f.get("deprecated", False)))
        child = avro_type(f["type"], ns, p, fields, seen, first_match)
        if "default" in f:
            validate_default(child, f["default"], first_match)
        node["fields"][key] = (child, "default" in f)
    return node


def validate_default(node, v, first_match=False):
    k = node["kind"]
    if k == "union":
        if not first_match:
            return validate_default(node["branches"][0], v)
        for branch in node["branches"]:
            try:
                return validate_default(branch, v, first_match)
            except ValueError:
                continue
        raise ValueError("默认值与所有联合分支均不匹配")
    elif k == "null":
        check(v is None)
    elif k == "boolean":
        check(type(v) is bool)
    elif k in ("int", "long"):
        bound = D("2147483648") if k == "int" else D("9223372036854775808")
        check(-bound <= integer(v) < bound)
    elif k in ("float", "double"):
        check(number(v).copy_abs() <= AVRO_MAX[k])
    elif k in ("string", "bytes", "enum"):
        check(isinstance(v, str))
        if k == "enum":
            check(v in node["symbols"])
        if k == "bytes":
            check(all(ord(c) <= 255 for c in v))
    elif k == "record":
        check(isinstance(v, dict) and v.keys() <= node["fields"].keys())
        for key, (child, default) in node["fields"].items():
            if key in v:
                validate_default(child, v[key], first_match)
            else:
                check(default)
    else:
        check(isinstance(v, list if k == "array" else dict))
        for item in (v if k == "array" else v.values()):
            validate_default(node["child"], item, first_match)


def compare_avro(w, r, path, fail):
    if w["kind"] == "union":
        for branch in w["branches"]:
            compare_avro(branch, r, path+"<"+branch["id"]+">", fail)
        return
    for target in r.get("branches", [r]):
        # 声明按全名去重，读写按种类和短名选定首个分支，递归失败也不回退。
        if (w["kind"] == target["kind"] and w.get("name") == target.get("name")
                or target["kind"] in PROMOTE.get(w["kind"], ())):
            break
    else:
        fail("UNION_BRANCH_REMOVED" if "<" in path and path.endswith(">") else "TYPE_NARROWED",
             path, "读端无可解析的类型或同名分支")
        return
    if w["kind"] == "record":
        for key, (child, default) in sorted(target["fields"].items()):
            p = path + "." + key
            if key in w["fields"]:
                compare_avro(w["fields"][key][0], child, p, fail)
            elif not default:
                fail("NO_DEFAULT", p, "写端缺失该字段，读端未提供默认值")
    elif w["kind"] == "enum":
        if w["symbols"] - target["symbols"] and not target["fallback"]:
            fail("ENUM_REMOVED", path, "读端缺失枚举符号且没有枚举默认值")
    elif w["kind"] in ("array", "map"):
        compare_avro(w["child"], target["child"], path+"[]", fail)


def proto_path(key, tag):
    return "$." + key + "#" + format(tag, ".0f")


def proto_json_name(key):
    return re.sub(r"_+([a-z]?)", lambda match: match[1].upper(), key)


def proto_schema(obj, fields):
    if "messageType" in obj:
        keys(obj, "messageType", "package syntax name")
        messages = obj["messageType"]
        check(isinstance(messages, list) and len(messages) == 1)
        if "name" in obj:
            check(isinstance(obj["name"], str) and obj["name"].strip())
        msg = messages[0]
        keys(msg, "name field", "reservedRange reservedName")
    else:
        msg = obj
        keys(msg, "name", "field fields package syntax reservedRange reservedName")
        check(("field" in msg) != ("fields" in msg))
    title = name(msg["name"])
    ns = name(obj["package"], True) if "package" in obj else ""
    syntax = obj.get("syntax", "proto2")
    check(syntax in ("proto2", "proto3"))
    reserved = unique(msg.get("reservedName", []))
    ranges = msg.get("reservedRange", [])
    check(isinstance(ranges, list))
    spans = []
    for span in ranges:
        keys(span, "start end")
        start, end = integer(span["start"]), integer(span["end"])
        check(D(1) <= start < end <= D(536870912))
        check(not spans or spans[-1][1] <= start, "保留区间重叠或乱序")
        spans.append((start, end))
    rows = msg.get("field", msg.get("fields"))
    check(isinstance(rows, list))
    tags, names, json_names = {}, {}, {}
    for row in rows:
        keys(row, "name number type", "label typeName doc deprecated options jsonName")
        metadata(row)
        opts = row.get("options", {})
        keys(opts, "", "deprecated")
        metadata(opts)
        check("deprecated" not in opts or "deprecated" not in row)
        key, tag = name(row["name"]), integer(row["number"])
        json_name = name(row["jsonName"]) if "jsonName" in row else proto_json_name(key)
        check(json_name not in json_names, "字段 JSON 名称重复")
        check(D(1) <= tag <= D(536870911) and not D(19000) <= tag <= D(19999),
              "字段号超出可用范围")
        check(tag not in tags and key not in names and key not in reserved
              and not any(a <= tag < b for a, b in spans), "字段名或编号重复或已保留")
        names[key] = tag
        json_names[json_name] = tag
        typ = row["type"]
        label = row.get("label", "optional")
        check(isinstance(typ, str) and typ in PROTO_TYPES, "字段类型无效")
        check(isinstance(label, str) and label in PROTO_LABELS, "字段标签无效")
        typ, label = PROTO_TYPES[typ], PROTO_LABELS[label]
        check(syntax != "proto3" or label != "required")
        check(("typeName" in row) == (typ in ("message", "enum")))
        ref = row.get("typeName", "")
        if "typeName" in row:
            check(isinstance(ref, str))
            ref = name(ref.removeprefix("."), True)
        tags[tag] = (key, typ, label, ref, json_name)
        fields.append((proto_path(key, tag), row.get("doc", ""), opts.get("deprecated", row.get("deprecated", False))))
    return dict(tags=tags, names=names, json_names=json_names, spans=spans, reserved=reserved), ns, title


def compare_proto(w, r, path, fail):
    for tag, (key, typ, label, ref, json_name) in sorted(r["tags"].items()):
        p = proto_path(key, tag)
        # 字段改号和 JSON 键复用都可能发生在写端没有该编号时。
        name_tag = w["names"].get(key)
        if name_tag is not None and name_tag != tag:
            fail("FIELD_RENUMBERED", p, "同名字段编号改变，写端为 " + proto_path(key, name_tag))
        json_tag = w["json_names"].get(json_name)
        if json_tag is not None and json_tag != tag and json_tag != name_tag:
            writer_path = proto_path(w["tags"][json_tag][0], json_tag)
            fail("JSON_NAME_REUSED", p, f"跨编号复用 JSON 名称 {json_name}，写端为 {writer_path}")
        if tag not in w["tags"]:
            if label == "required":
                fail("REQUIRED_ADDED", p, "写端不提供读端必填字段")
            continue
        other, old, prior, old_ref, old_json_name = w["tags"][tag]
        if other != key:
            fail("TAG_REUSED", p, "同号字段名称不同，写端为 " + other)
        elif old_json_name != json_name:
            fail("JSON_NAME_CHANGED", p, "同号同名字段的 JSON 名称改变，写端为 " + old_json_name)
        if WIRES[old] != WIRES[typ]:
            fail("WIRE_CHANGED", p, "线型变化 " + WIRES[old] + " → " + WIRES[typ])
        elif old_ref != ref or (old != typ and (old, typ) not in (
                ("int32", "int64"), ("uint32", "uint64"), ("sint32", "sint64"), ("string", "bytes"))):
            fail("SEMANTIC_TYPE", p, "同线型存在类型收窄或语义变化")
        if (label == "required" and prior != label) or ((label == "repeated") != (prior == "repeated")):
            fail("CARDINALITY", p, "必填或重复性不兼容")


def parse_schema(kind, obj, avro_union_first_match=False):
    check(isinstance(obj, dict))
    fields = []
    if kind == "PROTOBUF":
        node, ns, title = proto_schema(obj, fields)
        return node, fields, ns, title
    if kind == "AVRO":
        node = avro_type(obj, "", "$", fields, set(), avro_union_first_match)
        check(node["kind"] in ("record", "enum"))
        return node, fields, obj.get("namespace", ""), obj["name"]
    node = json_node(obj, "$", fields)
    return node, fields, obj.get("namespace", ""), obj.get("title", "")


def audit(data, *, avro_union_first_match=False):
    validate_json_strings(data)
    keys(data, "format mode baseline candidate")
    kind, mode = data["format"], data["mode"]
    check(kind in ("JSON_SCHEMA", "PROTOBUF", "AVRO"), "契约格式无效")
    check(mode in ("BACKWARD", "FORWARD", "FULL"), "兼容模式无效")
    check(not avro_union_first_match or kind == "AVRO", "联合默认值选项仅适用于 AVRO")
    old, _, old_ns, old_title = parse_schema(kind, data["baseline"], avro_union_first_match)
    new, fields, ns, title = parse_schema(kind, data["candidate"], avro_union_first_match)
    findings = []

    def add(level, direction, code, path, message):
        findings.append(dict(level=level, direction=direction, code=code, path=path, message=message))

    def warn(code, path, message):
        add("WARNING", "GOVERNANCE", code, path, message)

    governance(ns, title, fields, warn)
    if kind == "PROTOBUF":
        if (old_ns, old_title) != (ns, title):
            warn("MESSAGE_NAME", "$", "消息全名变更，请核对类型绑定")
        for tag, row in sorted(new["tags"].items()):
            key = row[0]
            if any(a <= tag < b for a, b in old["spans"]):
                add("CRITICAL", "BOTH", "RESERVED_REUSED", proto_path(key, tag), "使用基线保留号")
            if key in old["reserved"]:
                add("CRITICAL", "BOTH", "RESERVED_NAME_REUSED", proto_path(key, tag), "使用基线保留字段名")
        for tag in sorted(old["tags"].keys() - new["tags"].keys()):
            if not any(a <= tag < b for a, b in new["spans"]):
                warn("UNRESERVED", proto_path(old["tags"][tag][0], tag), "删除字段后建议保留原编号")
    compare = {"JSON_SCHEMA": compare_json, "AVRO": compare_avro, "PROTOBUF": compare_proto}[kind]
    for direction, writer, reader in (("BACKWARD", old, new), ("FORWARD", new, old)):
        if mode in ("FULL", direction):
            def fail(code, path, message):
                add("CRITICAL", direction, code, path, message)
            compare(writer, reader, "$", fail)
    blocked = any(f["level"] == "CRITICAL" for f in findings)
    return dict(format=kind, mode=mode, verdict="BLOCK" if blocked else "PASS",
                compatible=not blocked, policy=POLICY, disclaimer=NOTICE, findings=findings)


def demo():
    stable = dict(name="event_id", type="string", doc="事件标识")
    return dict(format="AVRO", mode="FULL",
                baseline=dict(type="record", namespace="demo.bus", name="Event",
                              fields=[stable, dict(name="amount", type="long")]),
                candidate=dict(type="record", namespace="demo.bus", name="Event",
                               fields=[stable, dict(name="amount", type="int", doc="数量"),
                                       dict(name="source", type="string"),
                                       dict(name="note", type=["null", "string"], default=None,
                                            doc="旧备注", deprecated=True)]))


def markdown(report):
    lines = ["# " + TITLE, "", "## 兼容门禁", "",
             f"{report['format']} · {report['mode']} · **{report['verdict']}**", "",
             report["policy"], "", report["disclaimer"], "", "## 变更与治理提示", ""]
    for f in report["findings"]:
        lines.append("- **{level}** {direction} · {code} · `{path}`　{message}".format(**f))
    if not report["findings"]:
        lines.append("未发现规则范围内的风险。")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    check(len(obj) == len(pairs), "JSON 键重复")
    return obj


def reject_constant(_):
    raise ValueError("非有限数值")


def validate_json_strings(value):
    if isinstance(value, str):
        check(not re.search(r"[\x00-\x1f\x7f-\x9f\ud800-\udfff]", value),
              "JSON 字符串含控制字符或孤立代理码位")
    elif isinstance(value, dict):
        for key, item in value.items():
            validate_json_strings(key)
            validate_json_strings(item)
    elif isinstance(value, list):
        for item in value:
            validate_json_strings(item)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数无效，请使用 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏样例")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="门禁阻断时返回 2")
    parser.add_argument("--avro-union-first-match", action="store_true",
                        help="仅 AVRO，允许联合默认值匹配首个可接受该值的分支")
    args = parser.parse_args(argv)
    try:
        with localcontext() as ctx:
            ctx.rounding = ROUND_HALF_UP
            data = demo() if args.demo else json.loads(
                args.input.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object,
                parse_float=D, parse_int=D, parse_constant=reject_constant)
            report = audit(data, avro_union_first_match=args.avro_union_first_match)
            print(markdown(report) if args.format == "md" else
                  json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
            return 2 if args.strict_exit and not report["compatible"] else 0
    except (OSError, UnicodeError, RecursionError, DecimalException, TypeError):
        reason = "文件不可读、编码错误、嵌套过深或字段类型无效"
    except ValueError as exc:
        reason = str(exc)
    print("[ERROR] 输入无效，" + reason, file=sys.stderr)
    return 1


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    raise SystemExit(main())
