#!/usr/bin/env python3
"""离线比较 OpenAPI 操作契约。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "政务与企业 RESTful API / OpenAPI 接口变更破坏性检测（Breaking Change）与规范审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供静态审查辅助，不构成最终审计结论。"
METHODS = "get post put patch delete head options trace".split()
PII = {"phone", "mobile", "telephone", "phonenumber", "mobilephone", "mobilenumber",
       "email", "emailaddress", "idcard", "idcardno", "idcardnumber", "idnumber",
       "nationalid", "ssn", "passport", "password", "手机号", "身份证号", "邮箱"}


def check(ok, message):
    if not ok:
        raise ValueError(message)


def name(value):
    check(isinstance(value, str) and value.strip() == value and value.isprintable()
          and value, "标识符须为非空可打印字符串")
    return value


def obj(value):
    check(isinstance(value, dict), "需要 JSON 对象")
    for key in value:
        name(key)
    return value


def array(value):
    check(isinstance(value, list), "需要数组")
    return value


def flag(row, key, default=False):
    v = row.get(key, default)
    check(type(v) is bool, key + " 须为布尔值")
    return v


def number(v):
    check(not isinstance(v, bool) and isinstance(v, (D, int)), "需要十进制数")
    n = D(v)
    check(n.is_finite(), "不接受非有限数")
    return n if n else D(0)


def rate(row, default=None):
    if "x-rate-limit" not in row:
        return default
    n = number(row["x-rate-limit"])
    check(n > 0 and n == n.to_integral_value(rounding=ROUND_HALF_UP), "限流值须为正整数")
    return n


def unique(pairs):
    result = dict(pairs)
    check(len(result) == len(pairs), "重复 JSON 键")
    return result


def parse(raw):
    return json.loads(raw, object_pairs_hook=unique, parse_int=lambda s: number(D(s)),
                      parse_float=lambda s: number(D(s)), parse_constant=lambda s: number(D(s)))


def enum_key(v):
    if isinstance(v, (str, bool)) or v is None:
        return type(v), v
    return D, number(v)


def security(rows, schemes):
    protected = []
    for row in array(rows):
        for key, scopes in obj(row).items():
            check(all(isinstance(x, str) for x in array(scopes)), "授权范围须为字符串")
        protected.append(bool(row) and row.keys() <= schemes)
    return bool(protected) and all(protected)


class Spec:
    def __init__(self, doc):
        obj(doc)
        check(re.fullmatch(r"3\.[01]\.[0-9]+", name(doc.get("openapi", "3.0.0"))),
              "仅支持 OpenAPI 3.0.x 或 3.1.x")
        self.components = obj(doc.get("components", {}))
        self.budget = D(50000)
        schemes = set()
        for key, value in obj(self.components.get("securitySchemes", {})).items():
            scheme = self.resolve(value, "securitySchemes")
            kind = name(scheme.get("type"))
            check(kind in ("http", "apiKey", "oauth2", "openIdConnect", "mutualTLS"),
                  "未知认证类型")
            if kind == "http":
                name(scheme.get("scheme"))
            if kind == "apiKey":
                name(scheme.get("name"))
                check(scheme.get("in") in ("query", "header", "cookie"), "apiKey 位置错误")
            schemes.add(key)
        root_auth = security(doc.get("security", []), schemes)
        root_rate = rate(doc)
        self.ops = {}
        ids = set()
        for path, item in obj(doc.get("paths")).items():
            if path.startswith("x-"):
                continue
            check(re.fullmatch(r"/[^\s?#]*", path), "路径须以 / 开始且不含查询串或片段")
            methods = obj(item).keys() & set(METHODS)
            check(methods and all(k in METHODS + ["parameters", "summary", "description", "servers"]
                                  or k.startswith("x-") for k in item), "路径方法无效")
            shared = self.params(item)
            for method in sorted(methods):
                op = obj(item[method])
                if "operationId" in op:
                    ident = name(op["operationId"])
                    check(ident not in ids, "重复 operationId")
                    ids.add(ident)
                params = shared | self.params(op)
                body = {}
                required = False
                if "requestBody" in op:
                    request = self.resolve(op["requestBody"], "requestBodies")
                    required = flag(request, "required")
                    body = self.content(request.get("content"))
                responses = {}
                for status, value in obj(op.get("responses")).items():
                    if status.startswith("x-"):
                        continue
                    check(re.fullmatch(r"default|[1-5](?:[0-9]{2}|XX)", status), "状态码无效")
                    response = self.resolve(value, "responses")
                    responses[status] = self.content(response["content"]) if "content" in response else {}
                check(responses, "responses 不能为空")
                auth = security(op["security"], schemes) if "security" in op else root_auth
                self.ops[path, method] = dict(params=params, body=body, required=required,
                    responses=responses, deprecated=flag(op, "deprecated"), auth=auth,
                    public=flag(op, "x-public"), rate=rate(op, root_rate))

    def resolve(self, value, group):
        seen = set()
        prefix = "#/components/" + group + "/"
        while "$ref" in obj(value):
            ref = name(value["$ref"])
            check(ref.startswith(prefix) and ref not in seen and len(value) == 1,
                  "仅支持无兄弟字段、无循环的本地组件引用")
            seen.add(ref)
            key = ref[len(prefix):]
            check("/" not in key and not re.search(r"~(?![01])", key), "引用格式错误")
            value = obj(self.components.get(group, {})).get(key.replace("~1", "/").replace("~0", "~"))
        return value

    def params(self, row):
        result = {}
        for value in array(row.get("parameters", [])):
            p = self.resolve(value, "parameters")
            loc, key = p.get("in"), name(p.get("name"))
            check(loc in ("query", "path", "header", "cookie"), "参数位置无效")
            ident = loc, key.lower() if loc == "header" else key
            check(ident not in result, "重复参数")
            required = flag(p, "required")
            check(loc != "path" or required, "路径参数须为必填")
            result[ident] = (required, self.schema(p.get("schema")), flag(p, "deprecated"))
        return result

    def content(self, media):
        check(obj(media), "content 不能为空")
        return {k: self.schema(obj(v).get("schema", {})) for k, v in media.items()}

    def schema(self, raw):
        self.budget -= D(1)
        check(self.budget >= 0, "模式展开超限")
        s = self.resolve(raw, "schemas")
        check(not s.keys() & {"allOf", "anyOf", "oneOf", "not", "if", "prefixItems", "const"},
              "请预先展开组合模式或常量")
        kind = s.get("type", "object" if "properties" in s else "array" if "items" in s else "")
        check(kind in ("object", "array", "integer", "number", "string", "boolean", "null")
              or ("type" not in s and not kind), "字段类型无效")
        for low, high in (("minimum", "maximum"), ("minLength", "maxLength"),
                          ("minItems", "maxItems"), ("minProperties", "maxProperties")):
            for k in (low, high):
                if k in s:
                    n = number(s[k])
                    if low != "minimum":
                        check(n >= 0 and n == n.to_integral_value(), "长度或数量须为非负整数")
            if low in s and high in s:
                check(s[low] <= s[high], "范围倒置")
        values = None
        if "enum" in s:
            values = {enum_key(v) for v in array(s["enum"])}
            check(values and len(values) == len(s["enum"]), "枚举为空或重复")
        props = obj(s.get("properties", {}))
        required = [name(k) for k in array(s.get("required", []))]
        check(len(required) == len(set(required)) and set(required) <= props.keys(),
              "required 重复或引用未知字段")
        check(("properties" not in s or kind == "object") and
              ("items" not in s or kind == "array"), "类型与结构冲突")
        return dict(kind=kind, enum=values, required=set(required), deprecated=flag(s, "deprecated"),
                    props={k: self.schema(v) for k, v in props.items()},
                    items=self.schema(s["items"]) if "items" in s else None)


def pointer(*parts):
    return "".join("/" + p.replace("~", "~0").replace("/", "~1") for p in parts)


def compare_schema(old, new, location, request, emit):
    if old["kind"] != new["kind"]:
        emit("CRITICAL", "TYPE_CHANGED", location, "数据类型变更")
    if new["enum"] is not None and (old["enum"] is None or old["enum"] - new["enum"]):
        emit("CRITICAL", "ENUM_NARROWED", location, "枚举新增限制或丢失旧值")
    if new["deprecated"] and not old["deprecated"]:
        emit("WARN", "DEPRECATED", location, "模式标为弃用")
    if request:
        for key in sorted(new["required"] - old["required"]):
            emit("CRITICAL", "REQUEST_REQUIRED", location + pointer("properties", key), "请求字段变为必填")
    for key in sorted(old["props"].keys() | new["props"].keys()):
        loc = location + pointer("properties", key)
        if key not in new["props"]:
            if not request:
                emit("CRITICAL", "RESPONSE_REMOVED", loc, "移除响应字段")
        elif key not in old["props"]:
            if not request:
                emit("INFO", "RESPONSE_ADDED", loc, "新增响应字段")
            elif key not in new["required"]:
                emit("INFO", "REQUEST_OPTIONAL", loc, "新增可选请求字段")
        else:
            compare_schema(old["props"][key], new["props"][key], loc, request, emit)
    if old["items"] or new["items"]:
        empty = dict(kind="", enum=None, required=set(), deprecated=False, props={}, items=None)
        compare_schema(old["items"] or empty, new["items"] or empty, location + "/items", request, emit)


def compare_operation(old, new, emit):
    for key, (required, schema, deprecated) in sorted(new["params"].items()):
        loc = pointer("parameters", *key)
        before = old["params"].get(key)
        if required and (not before or not before[0]):
            emit("CRITICAL", "REQUEST_REQUIRED", loc, "参数变为必填")
        elif not before:
            emit("INFO", "REQUEST_OPTIONAL", loc, "新增可选参数")
        if deprecated and (not before or not before[2]):
            emit("WARN", "DEPRECATED", loc, "参数标为弃用")
        if before:
            compare_schema(before[1], schema, loc + "/schema", True, emit)
    if new["required"] and not old["required"]:
        emit("CRITICAL", "BODY_REQUIRED", "/requestBody", "请求体变为必填")
    for media, schema in sorted(new["body"].items()):
        loc = pointer("requestBody", "content", media, "schema")
        if media in old["body"]:
            compare_schema(old["body"][media], schema, loc, True, emit)
        elif not new["required"]:
            emit("INFO", "REQUEST_OPTIONAL", loc, "新增可选请求体格式")
    for media in sorted(old["body"].keys() - new["body"].keys()):
        emit("CRITICAL", "REQUEST_MEDIA_REMOVED", pointer("requestBody", "content", media), "移除请求格式")
    for status, replacement in response_pairs(old["responses"], new["responses"]):
        content = old["responses"][status]
        loc = pointer("responses", status)
        if replacement is None:
            emit("CRITICAL", "STATUS_REMOVED", loc, "移除原声明的响应状态")
            continue
        loc = pointer("responses", replacement)
        for media, schema in sorted(content.items()):
            where = loc + pointer("content", media)
            if media not in new["responses"][replacement]:
                emit("CRITICAL", "RESPONSE_MEDIA_REMOVED", where, "移除响应格式")
            else:
                compare_schema(schema, new["responses"][replacement][media], where + "/schema", False, emit)


def response_pairs(old, new):
    def match(table, code):
        for key in (code, code[0] + "XX", "default"):
            if key in table:
                return key
        return None

    if all(k.isdigit() for k in old.keys() | new.keys()):
        for key in sorted(old):
            yield key, key if key in new else None
        return
    seen = set()
    for code in range(100, 600):
        pair = match(old, str(code)), match(new, str(code))
        if pair[0] and pair not in seen:
            seen.add(pair)
            yield pair


def audit(data):
    check(obj(data).keys() == {"baseline", "candidate"}, "须且仅须 baseline 和 candidate")
    with localcontext() as ctx:
        ctx.rounding = ROUND_HALF_UP
        old, new = (Spec(data[k]).ops for k in ("baseline", "candidate"))
    alerts = []
    for path, method in sorted(old.keys() | new.keys()):
        def emit(level, code, location, message):
            alerts.append(dict(level=level, code=code, path=path, method=method.upper(),
                               location=location, message=message))

        a, b = old.get((path, method)), new.get((path, method))
        if not b:
            emit("CRITICAL", "OPERATION_REMOVED", "", "移除接口或方法")
            continue
        if not a:
            emit("INFO", "OPERATION_ADDED", "", "新增接口或方法")
        else:
            compare_operation(a, b, emit)
        if b["deprecated"] and not (a and a["deprecated"]):
            emit("WARN", "DEPRECATED", "/deprecated", "操作标为弃用")
        if not b["public"] and not b["auth"]:
            emit("WARN", "AUTH_MISSING", "/security", "非公开操作缺少有效认证声明")
        if b["rate"] is None:
            emit("WARN", "RATE_LIMIT_MISSING", "/x-rate-limit", "缺少限流声明")
        if not re.match(r"^/(?:api/)?v[1-9][0-9]*(?:/|$)", path):
            emit("WARN", "VERSION_MISSING", "", "缺少版本前缀")
        for loc, key in sorted(b["params"]):
            if loc == "query" and re.sub(r"[-_.]", "", key.casefold()) in PII:
                emit("WARN", "PII_QUERY", pointer("parameters", loc, key), "查询参数疑似未脱敏")
    counts = {level: alerts_count(alerts, level) for level in ("CRITICAL", "WARN", "INFO")}
    return dict(policy=POLICY, disclaimer=NOTICE, counts=counts, alerts=alerts)


def alerts_count(alerts, level):
    return int(sum((D(1) for a in alerts if a["level"] == level), D(0)))


def markdown(report):
    lines = ["# " + TITLE, "", POLICY, "", NOTICE, "", "## 汇总", "",
             "，".join(f"{k} {v}" for k, v in report["counts"].items()), "", "## 发现", ""]
    for a in report["alerts"]:
        target = f"{a['method']} {a['path']} {a['location']}".rstrip().replace("`", "%60")
        lines.append(f"- **{a['level']}** {a['code']}　`{target}`　{a['message']}")
    return "\n".join(lines if report["alerts"] else lines + ["未发现规则命中项。"])


def demo():
    def doc(required):
        schema = dict(type="object", properties={"category": dict(type="string")}, required=required)
        op = dict(requestBody=dict(content={"application/json": dict(schema=schema)}),
                  responses={"200": {"description": "受理"}})
        return dict(paths={"/v1/forms": dict(post=op)})
    candidate = doc(["category"])
    candidate["paths"]["/v1/catalog"] = dict(get={"x-public": True, "x-rate-limit": 60,
                                                "responses": {"200": {}}})
    return dict(baseline=doc([]), candidate=candidate)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] " + message + "\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--input", type=Path)
    source.add_argument("--demo", action="store_true")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else parse(args.input.read_text(encoding="utf-8-sig"))
        report = audit(data)
        print(markdown(report) if args.format == "md" else
              json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2))
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    return 2 if args.strict_exit and report["counts"]["CRITICAL"] else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
