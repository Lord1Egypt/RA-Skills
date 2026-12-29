"""Read-only checks against the current flow transaction and a source batch receipt.

Clock values are non-null ISO dates. Coverage is a source assertion about a
half-open interval, not the min/max of observed events. The snapshot can
contain other months. A complete, reconciled zero-row batch is legitimate.
"""
from datetime import date, timedelta
import sqlite3

if __package__:
    from . import flow
else:
    import flow


def _issue(code, table, field, reason, action):
    return dict(code=code, table=table, field=field, reason=reason, next=action)


def _date(value):
    if isinstance(value, str) and len(value) == 10:
        try:
            day = date.fromisoformat(value)
            if day.isoformat() == value:
                return day
        except ValueError:
            pass
    return None


def _names(values):
    return (flow.names(values) and all(flow.text(v) and "\0" not in v for v in values)
            and len(set(values)) == len(values))


def valid_delays(rule):
    window = rule.get("lag_days", {})
    return isinstance(window, dict) and all(
        col in rule.get("clocks", []) and type(n) is int and n >= 0
        for col, n in window.items())


def _contract_error(rule):
    if not isinstance(rule, dict) or set(rule) - {"key", "required", "clocks", "links", "compare", "lag_days"}:
        return "contract"
    for name in ("key", "required", "clocks", "compare"):
        if not _names(rule.get(name, [])) or (name == "key" and not rule.get(name)):
            return name
    if not valid_delays(rule):
        return "lag_days"
    if set(rule["key"]).intersection(rule.get("compare", [])):
        return "compare"
    if not isinstance(rule.get("links", []), list):
        return "links"
    for link in rule.get("links", []):
        if not (isinstance(link, dict) and set(link) == {"fields", "to", "target"}
                and _names([link["to"]]) and _names(link["fields"]) and link["fields"]
                and _names(link["target"]) and len(link["fields"]) == len(link["target"])):
            return "links"


def _receipt(db, table, rule, entry, start, end):
    if not isinstance(entry, dict):
        yield _issue("missing_receipt", table, "", "缺少该表的批次回执", "补交本批该表的行数和完整性回执")
        return
    if entry.get("complete") is not True:
        yield _issue("incomplete", table, "", "来源未确认本批已到齐", "等待迟到数据补齐后重新取得完整回执")
    rows = entry.get("rows")
    if type(rows) is not int or rows < 0:
        yield _issue("invalid_rows", table, "", "回执行数缺失或无效", "提供来源确认的非负整数行数")
    elif db.execute(f"SELECT count(*) FROM main.{flow.identifier(table)}").fetchone()[0] != rows:
        yield _issue("row_count", table, "", "快照行数与来源回执不符", "核对同一批次的完整导出及回执")
    for field in rule.get("clocks", []):
        bounds = []
        for name in ("since", "through"):
            values = entry.get(name)
            bounds.append(_date(values.get(field)) if isinstance(values, dict) else None)
        lower, upper = bounds
        delay = rule.get("lag_days", {}).get(field, 0)
        try:
            due = end + timedelta(days=delay)
        except OverflowError:
            yield _issue("invalid_coverage", table, field, "期后覆盖天数超过可验证日期", "核对业务日期和期后截止")
            continue
        if not lower or not upper or lower >= upper:
            yield _issue("invalid_coverage", table, field, "回执覆盖起止日期缺失或无效",
                         "按 YYYY-MM-DD 补齐有效的 since 和 through，含起不含止")
        elif lower > start or upper < due:
            reason = f"回执未覆盖整月及后续 {delay} 天" if delay else "该时间字段的回执未覆盖整月"
            yield _issue("coverage", table, field, reason,
                         f"待数据到齐后取得至少覆盖 [{start}, {due}) 的回执")


def _values(db, table, rule):
    q = flow.identifier
    source = "main." + q(table)
    keys = ", ".join(map(q, rule["key"]))
    if db.execute(f"SELECT 1 FROM {source} GROUP BY {keys} HAVING count(*) > 1 LIMIT 1").fetchone():
        yield _issue("duplicate_key", table, ",".join(rule["key"]), "存在重复业务键",
                     "核对业务粒度和重复导入，修正来源后重取")
    clocks = set(rule.get("clocks", []))
    fields = sorted(set(rule["key"]) | set(rule.get("required", [])) | clocks)
    missing, invalid = set(), set()
    for row in db.execute(f"SELECT {', '.join(map(q, fields))} FROM {source}"):
        for field, value in zip(fields, row):
            if value is None or isinstance(value, (str, bytes)) and not value.strip():
                missing.add(field)
            elif field in clocks and _date(value) is None:
                invalid.add(field)
    for field in sorted(missing):
        yield _issue("missing_value", table, field, "业务键、必填字段或时间字段存在空值", "补齐该字段后重新导出")
    for field in sorted(invalid):
        yield _issue("invalid_date", table, field, "时间字段存在非法日期", "按 YYYY-MM-DD 提供真实日历日期")


def _relation(db, table, link):
    # Optional foreign keys follow SQLite's NULL semantics. Put every required
    # component in 'required' (or the business key) to forbid an absent link.
    q = flow.identifier
    fields, target, other = link["fields"], link["target"], link["to"]
    present = " AND ".join(f"s.{q(f)} IS NOT NULL" for f in fields)
    match = " AND ".join(f"s.{q(a)} = t.{q(b)}" for a, b in zip(fields, target))
    keys = ", ".join(map(q, target))
    invalid = " OR ".join(f"{q(c)} IS NULL OR trim({q(c)})=''" for c in target)
    if (db.execute(f"SELECT 1 FROM main.{q(other)} WHERE {invalid} LIMIT 1").fetchone()
            or db.execute(f"SELECT 1 FROM main.{q(other)} GROUP BY {keys} HAVING count(*)>1 LIMIT 1").fetchone()):
        yield _issue("ambiguous_link", other, ",".join(target), "关联目标键缺失或不唯一",
                     "核实归属与生效期，按正确的复合键或限定后的目标映射")
        return
    # SQLite can equate distinct text keys with one numeric source (e.g. '1' and '01').
    distinct = ", ".join(map(q, fields))
    source = f"(SELECT DISTINCT {distinct} FROM main.{q(table)})"
    joined = f"SELECT 1 FROM {source} s JOIN main.{q(other)} t ON {match} WHERE {present} "
    if db.execute(joined + "GROUP BY " + ", ".join("s."+q(c) for c in fields)
                  + " HAVING count(*)>1 LIMIT 1").fetchone():
        yield _issue("ambiguous_link", table, ",".join(fields), "一项来源匹配多个目标",
                     "统一关联键的类型、比较方式和粒度，再核对关联结果")
        return
    sql = (f"SELECT 1 FROM main.{q(table)} s LEFT JOIN main.{q(other)} t ON {match} "
           f"WHERE {present} AND t.{q(target[0])} IS NULL LIMIT 1")
    if db.execute(sql).fetchone():
        yield _issue("missing_link", table, ",".join(fields), f"在 {other} 中找不到对应记录",
                     f"核对关联字段及 {other} 的 {','.join(target)} 是否完整")


def _inspect(db, reads, contract, receipt, project, batch, month):
    start = _date(month + "-01") if isinstance(month, str) else None
    if not start or month == "9999-12":
        return [_issue("invalid_month", "", "month", "无法确定业务月区间", "提供可计算次月月初的 YYYY-MM")]
    end = (start.replace(day=28) + timedelta(days=4)).replace(day=1)
    if not isinstance(receipt, dict) or not isinstance(receipt.get("tables"), dict):
        return [_issue("missing_receipt", "", "", "缺少分表回执", "取得本项目本批次的完整回执")]
    for label, expected in (("project", project), ("batch", batch)):
        if not flow.text(expected) or receipt.get(label) != expected:
            return [_issue("receipt_mismatch", "", label, "回执与所请求的项目或批次不一致", "核对回执和快照的项目与批次")]
    if not isinstance(contract, dict) or not reads:
        return [_issue("invalid_contract", "", "", "缺少来源表或字段约定", "检查实际读取的来源及业务键约定")]

    issues, rules = [], {}
    pending = list(reads)
    for table in pending:
        if table not in contract:
            issues.append(_issue("missing_contract", table, "", "依赖表缺少字段约定", "登记该表的业务键及字段要求"))
            continue
        rule = contract[table]
        error = _contract_error(rule)
        if error:
            issues.append(_issue("invalid_contract", table, error, "字段约定无效",
                                 "提供非空业务键、无重复的字段列表和等长的关联字段映射"))
            continue
        rules[table] = rule
        for link in rule.get("links", []):
            reads[table].update(link["fields"])
            other = link["to"]
            if other not in reads:
                reads[other] = set()
                pending.append(other)
            reads[other].update(link["target"])

    catalog = flow.catalog(db)
    ready = set()
    for table, rule in rules.items():
        if table not in catalog:
            issues.append(_issue("missing_table", table, "", "快照缺少依赖表", "补齐该表或核对来源绑定"))
            continue
        fields = reads[table].union(rule["key"], rule.get("required", []), rule.get("clocks", []),
                                    rule.get("compare", []))
        missing = fields.difference(catalog[table]["fields"])
        for field in sorted(missing):
            issues.append(_issue("missing_field", table, field, "快照缺少所需字段", "补齐该字段或修正字段绑定后重试"))
        try:
            issues.extend(_receipt(db, table, rule, receipt["tables"].get(table), start, end))
            if not missing:
                issues.extend(_values(db, table, rule))
                ready.add(table)
        except sqlite3.Error:
            issues.append(_issue("table_read", table, "", "无法读取来源表", "核对快照内容和字段类型后重试"))
    for table, rule in rules.items():
        for link in rule.get("links", []):
            if table in ready and link["to"] in ready:
                try:
                    issues.extend(_relation(db, table, link))
                except sqlite3.Error:
                    issues.append(_issue("link_read", table, ",".join(link["fields"]),
                                         "无法读取关联记录", "核对关联字段和目标表后重试"))
    return issues


def preflight(db, contract, receipt, project, batch, month):
    """Check the supplied capability contract before SQL compilation."""
    if not isinstance(contract, dict) or not _names(list(contract)):
        return [_issue("invalid_contract", "", "", "表名约定无效", "提供以来源表名为键的字段约定")]
    return _inspect(db, {t: set() for t in contract}, contract, receipt, project, batch, month)


def audit(db, dependencies, contract, receipt, project, batch, month):
    """Check actual physical reads, including table-only COUNT(*) and linked dependencies."""
    reads = {}
    if not isinstance(dependencies, dict) or not all(flow.names(refs) for refs in dependencies.values()):
        return [_issue("invalid_graph", "", "", "依赖图格式错误", "使用本次 flow.compute 返回的依赖图")]
    for refs in dependencies.values():
        for ref in refs:
            if ref.startswith("@"):
                table, _, field = ref[1:].partition(".")
                reads.setdefault(table, set())
                if field:
                    reads[table].add(field)
    return _inspect(db, reads, contract, receipt, project, batch, month)
