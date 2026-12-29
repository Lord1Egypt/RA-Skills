"""Check host-supplied controls against a scoped SQLite snapshot and one report.

The host authorizes the whole batch and obtains independent originals. Agreement
cannot authenticate their source. Never populate controls from a computed result.
"""
import math
import sqlite3

if __package__:
    from . import flow
else:
    import flow


def _issue(code, field, reason, action, table="", **details):
    return {"code": code, "table": table, "field": field, "reason": reason, "next": action, **details}


def _scalar(value):
    return (type(value) is int or flow.text(value)
            or type(value) is float and math.isfinite(value))


def _matches(actual, expected):
    # Python equality would accept True for 1 even inside a nested array.
    if type(actual) is not type(expected):
        return False
    if isinstance(actual, dict):
        return actual.keys() == expected.keys() and all(
            flow.text(k) and _matches(v, expected[k]) for k, v in actual.items())
    if isinstance(actual, list):
        return len(actual) == len(expected) and all(map(_matches, actual, expected))
    return (type(actual) is bool or _scalar(actual)) and actual == expected


def _outputs(report, expected):
    if (not isinstance(report, dict) or not isinstance(expected, dict)
            or not report.keys() - {"month"} or not all(map(flow.text, report))
            or report.keys() - {"month"} != expected.keys() - {"month"}):
        return [_issue("proof_expected", "expected", "独立对账项缺失或超出本次输出范围",
                       "按本次业务输出逐项提供独立原件的预期结果")]
    return [_issue("output_mismatch", name, "输出缺值或与独立原件的结构、类型或数值不符",
                   "按原件复查该项口径、归期和来源记录")
            for name, value in report.items() if name != "month" and not _matches(value, expected[name])]


def _lines(db, table, key, fields, control):
    names = key + fields
    if (not isinstance(control, dict) or set(control) != {"columns", "rows"}
            or not isinstance(control["rows"], list) or not flow.names(control["columns"])
            or len(control["columns"]) != len(names) or set(control["columns"]) != set(names)):
        return [_issue("line_columns", "columns", "整批对账明细缺失或列范围有误",
                       "提供全批明细，列名须与业务键及对账字段一致", table)]

    positions = [control["columns"].index(c) for c in names]
    expected = {}
    issues = []

    def problem(code, column, reason, identity=None, **where):
        if identity is not None:
            where["key"] = dict(zip(key, identity))
        issues.append(_issue(code, column, reason, "按业务键复核本批原件与快照",
                             table, **where))

    def checked(row, source, number):
        for c, v in zip(key, row):
            if type(v) is not int and not flow.text(v):
                problem("line_key", c, source + "的业务键须为非空文本或整数", row=number)
                return None
        identity = row[:len(key)]
        for c, v in zip(fields, row[len(key):]):
            if not _scalar(v):
                problem("line_value", c, source + "的字段须为非空文本或有限数值", identity)
                return None
        return identity

    for number, raw in enumerate(control["rows"], 1):
        if not isinstance(raw, list) or len(raw) != len(names):
            problem("line_width", "rows", "原件明细行长度与列数不符", row=number)
            return issues
        row = tuple(raw[i] for i in positions)
        identity = checked(row, "原件", number)
        if identity is None:
            return issues
        if identity in expected:
            problem("line_duplicate", ",".join(key), "原件业务键重复", identity)
            return issues
        expected[identity] = row[len(key):]

    # Qualify every column to prevent SQLite interpreting a missing quoted
    # identifier as a literal. Ignore temp tables created during flow.compute.
    columns = ",".join("t." + flow.identifier(c) for c in names)
    query = f"SELECT {columns} FROM main.{flow.identifier(table)} AS t"
    seen = set()
    for number, row in enumerate(db.execute(query), 1):
        identity = checked(tuple(row), "快照", number)
        if identity is None:
            return issues
        if identity in seen:
            problem("line_duplicate", ",".join(key), "快照业务键重复", identity)
        elif identity not in expected:
            problem("line_extra", ",".join(key), "快照中的业务键在原件中不存在", identity)
        else:
            diff = [c for c, a, b in zip(fields, row[len(key):], expected[identity])
                    if type(a) is not type(b) or a != b]
            if diff:
                problem("line_mismatch", ",".join(diff), "快照与原件的字段值或类型不符", identity)
        seen.add(identity)
        if len(issues) >= 5:
            return issues
    for identity in expected:
        if identity not in seen:
            problem("line_missing", ",".join(key), "原件中的业务键在快照中不存在", identity)
            if len(issues) >= 5:
                break
    return issues


def compare(db, report, proof, contract, project, batch, month, capability, revision, *, calibrated=False):
    """Return scoped discrepancies, exposing only key values for up to five rows per table."""
    scope = dict(project=project, batch=batch, month=month, capability=capability, revision=revision)
    for field, value in scope.items():
        if (not isinstance(proof, dict) or not flow.text(value) or proof.get(field) != value
                or field == "month" and not flow.MONTH.fullmatch(value)):
            return [_issue("proof_scope", field, "原件缺少范围标识或与本次请求不符",
                           "按本次项目、批次、月份、能力和修订取得对应原件")]
    if not flow.text(proof.get("source")):
        return [_issue("proof_source", "source", "缺少独立原件出处", "标明可追溯的业务原件来源")]
    if set(proof) - scope.keys() - {"source", "expected", "lines"}:
        return [_issue("proof_scope", "proof", "原件包含未约定字段", "按单项能力的原件格式提交")]

    expected = proof.get("expected")
    if any(isinstance(item, dict) and item.get("month", month) != month for item in (report, expected)):
        return [_issue("proof_scope", "month", "报表或对账项月份不符", "核对本次业务月份并重新取件")]
    # A host-pinned calibration may replace the total, never a missing line
    # control or a conflicting total. Never copy a computed value to proof.
    if calibrated and "expected" not in proof:
        if (not isinstance(report, dict) or set(report) != {"value"}
                or not _matches(report["value"], report["value"])):
            return [_issue("invalid_value", "value", "实际结果缺失或含无效值", "确认空集合口径并重新核算")]
        issues = []
    else:
        issues = _outputs(report, expected)
    lines = proof.get("lines", {})
    if not isinstance(contract, dict) or not all(flow.text(t) and isinstance(s, dict)
                                                for t, s in contract.items()):
        return issues + [_issue("line_contract", "contract", "缺少有效表约定", "恢复本批已核准的表约定")]
    tables = {t: s for t, s in contract.items() if s.get("compare", []) != []}
    if not isinstance(lines, dict) or lines.keys() - tables.keys():
        return issues + [_issue("line_scope", "lines", "明细范围不符",
                                "仅提供已声明逐笔核对字段的表")]
    for table, spec in tables.items():
        key, fields = spec.get("key"), spec["compare"]
        if (not key or not flow.names(key) or not flow.names(fields)
                or not all(map(flow.text, key + fields)) or len(set(key + fields)) != len(key + fields)):
            issues.append(_issue("line_contract", "compare", "业务键或对账字段缺失、重复",
                                 "分别声明业务键和待比对字段，移除重复项", table))
            continue
        try:
            issues.extend(_lines(db, table, key, fields, lines.get(table)))
        except (sqlite3.Error, ValueError):
            issues.append(_issue("line_read", "columns", "无法读取本批约定列",
                                 "核对冻结快照与已核准的表列映射", table))
    return issues
