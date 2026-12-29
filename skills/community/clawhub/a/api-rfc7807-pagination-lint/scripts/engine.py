#!/usr/bin/env python3
"""对结构化 REST 契约和样例执行离线审计。"""

import argparse
import json
import re
import sys
from decimal import (Context, Decimal as D, DecimalException, DivisionByZero, InvalidOperation,
                     MAX_EMAX, MIN_EMIN, Overflow, ROUND_HALF_UP, localcontext)
from pathlib import Path

TITLE = "REST API 分页契约、幂等键、RFC 7807 错误规范与 Webhook 签名设计静态审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅为静态辅助工具，不构成最终审计结论。"
CASES = {"snake_case": r"[a-z][a-z0-9]*(?:_[a-z0-9]+)*",
         "camelCase": r"[a-z][A-Za-z0-9]*"}
PART = r"(?:0|[1-9][0-9]*)"
# 非纯数字标识符按首个字母或短横线分界，避免在非法尾字符前反复回溯。
PRE = rf"(?:{PART}|[0-9]*[A-Za-z-][0-9A-Za-z-]*)"
VERSION = rf"{PART}\.{PART}\.{PART}(?:-{PRE}(?:\.{PRE})*)?(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?"
HEADER = r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*"
NAME = r"[A-Za-z_][A-Za-z0-9_-]*"


def check(ok, message):
    if not ok:
        raise ValueError(message)


def fields(obj, required="", optional=""):
    keys = set(required.split())
    check(isinstance(obj, dict) and keys <= obj.keys() <= keys.union(optional.split()),
          f"对象字段不符，必填 {required or '无'}，可选 {optional or '无'}")


def token(value, pattern, label):
    check(isinstance(value, str) and re.fullmatch(pattern, value), f"{label} 格式错误")
    return value


def quantity(value, label, low="0", high="999999999999999999"):
    check(not isinstance(value, bool) and isinstance(value, (D, int)), f"{label} 需要数字")
    n = D(value)
    check(n.is_finite() and D(low) <= n <= D(high) and n == n.to_integral_value(),
          f"{label} 必须为 {low} 至 {high} 的整数")
    return D(0) if not n else n.quantize(D(1), rounding=ROUND_HALF_UP)


def array(value, label):
    check(isinstance(value, list), f"{label} 需要数组")
    return value


def names(obj, key, headers=False):
    result = set()
    for item in array(obj.get(key, []), key):
        name = token(item, HEADER if headers else NAME, key)
        name = name.lower() if headers else name
        check(name not in result, f"{key} 重复")
        result.add(name)
    return result


def pagination(ep, params, cap, issue):
    cursors = params & {"cursor", "page_token", "pageToken"}
    offset = "offset" in params
    if len(cursors) > 1 or (cursors and offset):
        issue("PAGE_MODE_CONFLICT", "只能选择一种游标或偏移分页方式。")
    elif not cursors and not (offset and "limit" in params):
        issue("PAGE_PARAMS", "补充 cursor、page_token 或 limit 与 offset。", "WARNING")

    maximum = None
    if "max_page_size" not in ep:
        issue("UNBOUNDED", "未声明服务端分页上限，存在无界集合 DoS 风险。")
    else:
        maximum = quantity(ep["max_page_size"], "max_page_size", "1")
        if maximum > cap:
            issue("PAGE_CAP", f"分页上限 {maximum} 超过 {POLICY} 的 {cap}。",
                  "CRITICAL" if maximum > D(1000) else "WARNING")

    page = ep.get("page", {})
    fields(page, "", "total next_cursor nextCursor has_more returned offset")
    next_keys = page.keys() & {"next_cursor", "nextCursor"}
    check(len(next_keys) <= 1, "下一游标字段重复")
    next_key = next(iter(next_keys), None)
    following = page.get(next_key)
    if following is not None:
        token(following, r"[!-~]+", "下一游标")
    if cursors and not next_key:
        issue("NEXT_MISSING", "游标响应应显式给出下一游标，末页用 null。", "WARNING")
    if offset and "total" not in page:
        issue("TOTAL_MISSING", "偏移分页响应缺少 total。", "WARNING")
    if offset and next_key:
        issue("OFFSET_CURSOR", "偏移分页混入下一游标。")
    if "offset" in page:
        check(offset, "样例 offset 需要对应查询参数")
    more = page.get("has_more")
    if "has_more" in page:
        check(type(more) is bool, "has_more 必须为布尔值")
    if next_key and more is not None and more != (following is not None):
        issue("CURSOR_CONFLICT", "has_more 与下一游标矛盾。")
    total = quantity(page["total"], "total") if "total" in page else None
    start = quantity(page.get("offset", 0), "offset")
    count = quantity(page["returned"], "returned") if "returned" in page else None
    if count is not None and maximum is not None and count > maximum:
        issue("PAGE_OVERFLOW", "实际返回条数超过声明上限。")
    if total is not None:
        remaining = total - start
        if count and count > remaining:
            issue("TOTAL_CONFLICT", "非空页的结束位置超过 total。")
        # 未知条数时，仅在所有可能的返回条数都与后页标记矛盾时报告。
        least = count if count is not None else D(0)
        most = count if count is not None else maximum
        if offset and ((more is True and least >= remaining) or
                       (more is False and most is not None and most < remaining)):
            issue("MORE_CONFLICT", "has_more 与偏移量、返回条数及总数矛盾。")
        if cursors and least == total and (following is not None or more):
            issue("END_CONFLICT", "已返回全部记录却仍指示有后页。")
    return next_keys


def responses(ep, issue):
    seen = set()
    for row in array(ep.get("errors", []), "errors"):
        fields(row, "status", "headers body")
        status = quantity(row["status"], "status", "400", "599")
        check(status not in seen, "错误响应状态重复")
        seen.add(status)
        headers = names(row, "headers", True)
        if status == D(429):
            if "retry-after" not in headers:
                issue("RETRY_AFTER", "429 缺少 Retry-After。", "WARNING")
            if not any(h.startswith("ratelimit-") for h in headers):
                issue("RATE_LIMIT", "429 缺少 RateLimit-*。", "WARNING")
        body = row.get("body", {})
        check(isinstance(body, dict), "body 需要对象")
        missing = []
        for key, value in body.items():
            token(key, NAME, "错误字段")
            if key in ("type", "title", "detail", "instance", "trace_id"):
                check(isinstance(value, str), "问题详情文本类型错误")
        for key in ("type", "title", "detail"):
            if not body.get(key, "").strip():
                missing.append(key)
        if "status" not in body:
            missing.append("status")
        elif quantity(body["status"], "body.status", "400", "599") != status:
            issue("STATUS_CONFLICT", f"{status} 与问题详情状态码不一致。")
        if not any(body.get(k, "").strip() for k in ("instance", "trace_id")):
            missing.append("instance/trace_id")
        if missing:
            issue("PROBLEM_FIELDS", f"{status} 缺少 " + "、".join(missing), "WARNING")


def decimal_context():
    # 解码与计算均使用独立上下文，避免调用方的指数范围或异常设置导致静默 NaN。
    return localcontext(Context(prec=40, rounding=ROUND_HALF_UP, Emin=MIN_EMIN, Emax=MAX_EMAX,
                                clamp=0, traps=[InvalidOperation, DivisionByZero, Overflow]))


def audit(data):
    with decimal_context():
        return _audit(data)


def _audit(data):
    fields(data, "version endpoints", "casing page_cap")
    cap = quantity(data.get("page_cap", 100), "page_cap", "1", "1000")
    casing = data.get("casing", "snake_case")
    check(isinstance(casing, str) and casing in CASES, "casing 无效")
    version = token(data["version"], r"[!-~]+", "version")
    endpoints = array(data["endpoints"], "endpoints")
    check(endpoints, "endpoints 不能为空")
    alerts = []
    ids = set()
    target = "$"

    def issue(code, message, level="CRITICAL"):
        alerts.append(dict(id=target, level=level, code=code, message=message))

    if not re.fullmatch(VERSION, version):
        issue("SEMVER", "采用主版本.次版本.修订号及合法可选后缀。", "WARNING")
    for ep in endpoints:
        fields(ep, "id method effect", "collection params headers fields errors max_page_size page webhook")
        target = token(ep["id"], r"[A-Za-z][A-Za-z0-9_-]{0,63}", "id")
        check(target not in ids, "端点 id 重复")
        ids.add(target)
        method = token(ep["method"], "GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS", "method")
        effect = token(ep["effect"], "read|create|money|update|delete", "effect")
        collection = ep.get("collection", False)
        check(type(collection) is bool, "collection 必须为布尔值")
        params = names(ep, "params")
        headers = names(ep, "headers", True)
        keys = names(ep, "fields") | params
        if method == "GET" and collection:
            keys |= pagination(ep, params, cap, issue)
        else:
            check(not ep.keys() & {"page", "max_page_size"}, "分页配置仅适用于集合 GET")
        if method == "GET" and effect != "read":
            issue("GET_MUTATION", "GET 声明了写操作，请改用写入方法。")
        if method == "POST" and effect in ("create", "money") and "idempotency-key" not in headers:
            issue("IDEMPOTENCY", "创建或资金操作应声明 Idempotency-Key。")
        if any(not re.fullmatch(CASES[casing], key) for key in keys):
            issue("CASING", f"查询参数或响应字段不符合 {casing}。", "WARNING")
        responses(ep, issue)
        if "webhook" in ep:
            hook = ep["webhook"]
            fields(hook, "", "algorithm")
            algorithm = token(hook.get("algorithm", "missing"), NAME, "algorithm")
            if algorithm.upper() != "HMAC-SHA256":
                issue("HOOK_ALGORITHM", "Webhook 需声明 HMAC-SHA256。")
            for key, code in (("X-Signature", "HOOK_SIGNATURE"), ("X-Timestamp", "HOOK_TIMESTAMP")):
                if key.lower() not in headers:
                    issue(code, f"Webhook 缺少 {key}。")
    critical = sum((D(1) for a in alerts if a["level"] == "CRITICAL"), D(0))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, page_cap=int(cap),
                hard_cap=1000, casing=casing, endpoint_count=len(ids),
                critical=int(critical), warning=int(D(len(alerts)) - critical), alerts=alerts)


def demo():
    return dict(version="1.0.0", endpoints=[
        dict(id="items", method="GET", effect="read", collection=True,
             params=["cursor"], max_page_size=100, page=dict(next_cursor=None)),
        dict(id="archive", method="GET", effect="read", collection=True),
        dict(id="transfer", method="POST", effect="money", errors=[dict(status=429)]),
        dict(id="event", method="POST", effect="update", webhook=dict(algorithm="HMAC-SHA256"),
             headers=["X-Signature", "X-Timestamp"])])


def markdown(r):
    lines = [f"# {TITLE}", "", NOTICE, "",
             f"分页阈值（{POLICY}）建议 {r['page_cap']}，硬上限 {r['hard_cap']}。命名 {r['casing']}。",
             "", f"共 {r['endpoint_count']} 个端点，严重 {r['critical']} 项，警告 {r['warning']} 项。",
             "", "## 审计发现", ""]
    for a in r["alerts"]:
        lines.append("- **{level}** 【{id}】 {code}　{message}".format(**a))
    return "\n".join(lines if r["alerts"] else lines + ["未发现违规项。"])


def unique(pairs):
    obj = dict(pairs)
    check(len(obj) == len(pairs), "JSON 字段重复")
    return obj


def invalid_constant(_):
    raise ValueError("禁止非有限数字")


def check_json_strings(value):
    if isinstance(value, str):
        check(not re.search(r"[\x00-\x1f\x7f-\x9f]", value), "JSON 字符串禁止控制字符")
    elif isinstance(value, dict):
        for key, item in value.items():
            check_json_strings(key)
            check_json_strings(item)
    elif isinstance(value, list):
        for item in value:
            check_json_strings(item)


def json_decimal(literal):
    # JSON 已验证数字语法。零的值与指数无关，先归零以免超出 Decimal 的表示范围。
    if re.fullmatch(r"-?0(?:\.0+)?[eE][+-]?[0-9]+", literal):
        return D(0)
    return D(literal)


def load(raw):
    with decimal_context():
        data = json.loads(raw.decode("utf-8-sig"), parse_int=D, parse_float=json_decimal,
                          parse_constant=invalid_constant, object_pairs_hook=unique)
    check_json_strings(data)
    return data


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 命令行参数错误，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = demo()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = load(raw)
        report = audit(data)
    except (OSError, UnicodeError, RecursionError, DecimalException, OverflowError):
        print("[ERROR] 文件读取、编码、嵌套深度或数字范围错误", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and report["critical"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
