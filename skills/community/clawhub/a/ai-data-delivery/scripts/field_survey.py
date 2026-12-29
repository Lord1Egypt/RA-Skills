"""Read-only discovery on an optional frozen batch. Never build or approve a model."""
from contextlib import closing
from datetime import timedelta
from itertools import groupby
from pathlib import Path
import re
import sqlite3

if __package__:
    from . import field_assets as assets, flow
else:
    import field_assets as assets
    import flow


def _validate(plan):
    flow.shape(plan, "project batch month cards", "project month cards", "survey")
    flow.require(flow.text(plan["project"]) and flow.text(plan.get("batch", "-")), "请说明项目和已知批次")
    month = plan["month"]
    start = assets._date(month + "-01") if isinstance(month, str) else None
    flow.require(start and month != "9999-12", "请指定可计算次月的业务月 YYYY-MM")
    flow.require(isinstance(plan["cards"], list) and plan["cards"], "请提供至少一个业务目标")
    ids = set()
    for card in plan["cards"]:
        flow.shape(card, "id goal owner steward hypothesis evidence conflicts assets alternatives",
                   "id goal", "survey card")
        key = card["id"]
        flow.require(flow.text(key) and re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_-]{0,79}", key)
                     and key not in ids, "能力标识无效或重复")
        ids.add(key)
        for k in ("goal", "owner", "steward", "hypothesis"):
            flow.require(k not in card or flow.text(card[k]), f"{key}.{k} 应为非空描述")
        flow.require(assets._names(card.get("evidence", [])), f"{key} 请逐条列出出处与关键原话")
        rules = card.get("assets", {})
        flow.require(isinstance(rules, dict) and assets._names(list(rules)), f"{key} 请按表名列出字段")
        for table, spec in rules.items():
            flow.shape(spec, "key required clocks links compare lag_days", "", table)
            for k in ("key", "required", "clocks", "compare"):
                flow.require(assets._names(spec.get(k, [])), f"{table}.{k} 需无重复的列名")
            flow.require(assets.valid_delays(spec), f"{table}.lag_days 需指定已登记时间字段和非负整数天数")
            flow.require(not set(spec.get("key", [])) & set(spec.get("compare", [])),
                         f"{table} 对账字段不能重复业务键")
            flow.require(isinstance(spec.get("links", []), list), f"{table}.links 应为数组")
            for link in spec.get("links", []):
                _validate_link(link, False)
        for name in ("conflicts", "alternatives"):
            flow.require(isinstance(card.get(name, []), list), f"{key}.{name} 应为数组")
        for dispute in card.get("conflicts", []):
            flow.shape(dispute, "owner a b original example table clocks", "a b original", "conflict")
            flow.require(all(flow.text(v) for k, v in dispute.items() if k != "clocks")
                         and dispute["a"].strip() != dispute["b"].strip(), f"{key} 请列出有分歧的两个口径和裁决原件")
            if "table" in dispute or "clocks" in dispute:
                pair = dispute.get("clocks")
                flow.require(assets._names(pair) and len(pair) == 2 and dispute.get("table") in rules,
                             f"{key} 请指定已登记表和按两种口径排列的两个日期列")
            else:
                flow.require("example" in dispute, f"{key} 请给出能区分两种口径的例子")
        for path in card.get("alternatives", []):
            _validate_link(path, True)
    return start, (start.replace(day=28) + timedelta(days=4)).replace(day=1)


def _validate_link(link, trial):
    keys = "fields to target" + (" name from" if trial else "")
    flow.shape(link, keys, keys, "alternative" if trial else "link")
    flow.require(all(flow.text(link[k]) for k in keys.split() if k not in ("fields", "target"))
                 and assets._names(link["fields"]) and link["fields"]
                 and assets._names(link["target"]) and len(link["fields"]) == len(link["target"]),
                 "请指定来源、目标和两侧等长且非空的关联字段")


def _gap(code, reason, action, table="", field=""):
    return dict(code=code, table=table, field=field, reason=reason, next=action)


def _receipt(plan, path, sha):
    if not path.is_file():
        return {}, None
    try:
        doc = flow.read(path)
    except (OSError, ValueError):
        doc = None
    if not isinstance(doc, dict) or not isinstance(doc.get("tables"), dict):
        return {}, _gap("invalid_receipt", "无法读取分表回执", "重新提供本批 receipt.json 的分表记录")
    if (doc.get("project") != plan["project"] or not flow.text(doc.get("batch"))
            or "batch" in plan and plan["batch"] != doc["batch"]):
        return {}, _gap("receipt_mismatch", "项目或批次不符", "先核对项目、批次及授权快照目录")
    if sha and doc.get("snapshot") != sha:
        return {}, _gap("snapshot_mismatch", "回执未绑定到这份快照", "核对本批 ledger.db 和回执的快照指纹")
    return doc, None


def _inspect(db, catalog, rules, tables, start, end, gaps):
    fields = {t: set().union(*(r.get(k, []) for k in ("key", "required", "clocks", "compare")))
              for t, r in rules.items()}
    for t, rule in rules.items():
        for link in rule.get("links", []):
            fields[t].update(link["fields"])
            fields.setdefault(link["to"], set()).update(link["target"])
    found = {}
    for table, needed in fields.items():
        rule = rules.get(table, {})
        if not rule.get("key"):
            gaps.append(_gap("missing_key", "尚未明确一行代表什么", "给出能唯一定位业务记录的列和一笔原件", table))
        if db is None:
            continue
        if table not in catalog:
            gaps.append(_gap("missing_table", "快照缺少依赖表", "核实表名，补取该表及完整性回执", table))
            continue
        columns = catalog[table]["fields"]
        for c in sorted(needed - columns.keys()):
            gaps.append(_gap("missing_field", "快照缺少所需列", "核对原件字段与导出映射，补列后重取", table, c))
        observed = found[table] = dict(fields=columns, rows=db.execute(
            f"SELECT count(*) FROM main.{flow.identifier(table)}").fetchone()[0])
        entry = tables.get(table)
        if isinstance(entry, dict):
            if type(entry.get("rows")) is int:
                observed["receipt_rows"] = entry["rows"]
            for bound in ("since", "through"):
                dates = entry.get(bound)
                if isinstance(dates, dict):
                    observed[bound] = {c: dates[c] for c in rule.get("clocks", []) if assets._date(dates.get(c))}
        gaps.extend(assets._receipt(db, table, rule, tables.get(table), start, end))
        if rule.get("key") and set(rule["key"]) <= columns.keys():
            # A missing field must not hide defects in other available fields.
            visible = {k: [c for c in rule.get(k, []) if c in columns] for k in ("key", "clocks", "required")}
            gaps.extend(assets._values(db, table, visible))
    for table, rule in rules.items():
        for link in rule.get("links", []):
            if not _missing(catalog, table, link):
                gaps.extend(assets._relation(db, table, link))
    return found


def _missing(catalog, table, link):
    return [f"{t}.{c}" for t, cols in [(table, link["fields"]), (link["to"], link["target"])]
            for c in cols if t not in catalog or c not in catalog[t]["fields"]]


def _trial(db, catalog, path):
    """Count source rows, including repeated keys. A join must never multiply the denominator."""
    table = path["from"]
    missing = _missing(catalog, table, path)
    if db is None or missing:
        reason = "请先提供可核对的冻结快照" if db is None else "请先核实或补取 " + "、".join(missing)
        return dict(path, status="UNTESTED", next=reason)
    q = flow.identifier
    source = ", ".join(f"s.{q(c)} AS c{i}" for i, c in enumerate(path["fields"]))
    targets = [f"t.{q(c)}" for c in path["target"]]
    join = " AND ".join(f"x.c{i}={target}" for i, target in enumerate(targets))
    # Use ordinary SQLite equality to detect multiple hits due to type affinity.
    # Even a single hit is uncertain when values differ in type or spelling.
    query = (f"WITH x AS (SELECT row_number() OVER () AS n, {source} FROM main.{q(table)} s) "
             f"SELECT x.*, {', '.join(targets)} FROM x LEFT JOIN main.{q(path['to'])} t ON {join} ORDER BY x.n")
    counts = dict(rows=0, matched=0, ambiguous=0, unmatched=0, invalid_key=0, coercion=0)
    width = len(targets)
    for _, rows in groupby(db.execute(query), key=lambda row: row[0]):
        counts["rows"] += 1
        row = next(rows)
        key, hits = row[1:1+width], row[1+width:]
        if any(type(v) is not int and not flow.text(v) for v in key):
            counts["invalid_key"] += 1
            counts["unmatched"] += 1
        elif hits[0] is None:
            counts["unmatched"] += 1
        elif next(rows, None) is not None:
            counts["ambiguous"] += 1
        elif any(type(a) is not type(b) or a != b for a, b in zip(key, hits)):
            counts["coercion"] += 1
            counts["ambiguous"] += 1
        else:
            counts["matched"] += 1
    if not counts["rows"]:
        status, action = "EMPTY", "请提供有关联和无关联的原件，空批无法验证替代路径"
    elif counts["matched"] < counts["rows"]:
        steps = []
        if counts["invalid_key"]:
            steps.append("补齐来源键，使用非空文本或整数")
        if counts["unmatched"] > counts["invalid_key"]:
            steps.append("核对目标表是否覆盖未配来源")
        if counts["coercion"]:
            steps.append("核实类型或写法不同的编号能否视为同一对象")
        if counts["ambiguous"] > counts["coercion"]:
            steps.append("对一行多配的记录核对复合键与生效范围")
        status, action = "ISSUES", "。".join(steps)
    else:
        status, action = "UNIQUE", "逐笔核对实际归属，另试同名、跨期和缺号记录，再请业务负责人裁决能否替代"
    return dict(path, status=status, scope="整份快照，按来源行", next=action, **counts)


def _witness(db, catalog, rules, dispute, start, end):
    if "clocks" not in dispute:
        return dict(kind="example", question=dispute["example"])
    table, clocks = dispute["table"], dispute["clocks"]
    keys = rules[table].get("key", [])
    cols = keys + clocks
    if db is not None and keys and table in catalog and set(cols) <= catalog[table]["fields"].keys():
        select = ", ".join("t." + flow.identifier(c) for c in cols)
        for row in db.execute(f"SELECT {select} FROM main.{flow.identifier(table)} t"):
            days = [assets._date(x) for x in row[-2:]]
            if all(days) and all(type(x) is int or flow.text(x) for x in row[:-2]):
                included = [start <= day < end for day in days]
                if included[0] != included[1]:
                    return dict(kind="observed", table=table, key=dict(zip(keys, row)),
                                dates=dict(zip(clocks, row[-2:])), in_month=included)
    if "example" in dispute:
        return dict(kind="example", question=dispute["example"])
    return dict(kind="example", table=table, dates=dict(zip(clocks, [start.isoformat(), end.isoformat()])),
                in_month=[True, False])


def _card(card, db, catalog, receipt, shared, start, end):
    owner, steward = card.get("owner", "业务负责人"), card.get("steward", "数据负责人")
    rules = card.get("assets", {})
    issues = [dict(item) for item in shared]
    for k, action in (("hypothesis", "说明谁按什么口径做决定，什么例外会改变结果"),
                      ("evidence", "提供能裁决该口径的原件出处、原话和适用范围"),
                      ("assets", "给一笔原件，定位来源表、业务键和所需字段")):
        if not card.get(k):
            issues.append(dict(_gap("missing_" + k, card["goal"], action), owner=owner if k != "assets" else steward))
    if rules and not any(r.get("clocks") for r in rules.values()):
        issues.append(dict(_gap("missing_clock", "尚未明确归月日期", "用发生日和登记日跨月的原件确定应按哪个日期归月"), owner=owner))
    try:
        observed = _inspect(db, catalog, rules, receipt.get("tables", {}), start, end, issues)
    except sqlite3.Error:
        observed = {}
        issues.append(_gap("asset_read", "本项所需表列读取失败", "核对本项声明的列类型、编码和快照完整性"))
    for dispute in card.get("conflicts", []):
        try:
            witness = _witness(db, catalog, rules, dispute, start, end)
        except sqlite3.Error:
            witness = _witness(None, {}, rules, dispute, start, end)
            issues.append(_gap("witness_read", "无法读取日期对照样本", "核对日期列和业务键的编码", dispute["table"]))
        action = f"请用{dispute['original']}核对该例，说明适用口径、依据及生效范围"
        issues.append(dict(_gap("conflict", dispute["a"] + " / " + dispute["b"], action),
                           owner=dispute.get("owner", owner), witness=witness, dispute=dispute))
    for gap in issues:
        gap.setdefault("owner", steward)
    trials = []
    for alt in card.get("alternatives", []):
        try:
            trial = _trial(db, catalog, alt)
        except sqlite3.Error:
            trial = dict(alt, status="UNTESTED", next="关联试算读取失败，请核对候选列的编码和比较规则")
        trials.append(dict(trial, owner=steward))
    from field_finality import challenge
    probes=challenge(db,catalog,rules,start,end) if db is not None else []
    return dict(counterexamples=probes,goal=card["goal"], hypothesis=card.get("hypothesis"), evidence=card.get("evidence", []),
                assets=rules, observed=observed, issues=issues, alternatives=trials,
                next="按缺口补证后重跑，暂缓该口径" if issues else "可先建模，另取独立原件并按批验收")


def survey(src: Path, batch: Path):
    plan = flow.read(src)
    start, end = _validate(plan)
    path = batch / "ledger.db"
    def frozen():
        return path.is_file() and not any(Path(str(path) + s).exists() for s in ("-wal", "-journal"))
    sha = flow.file_hash(path) if frozen() else None
    receipt, problem = _receipt(plan, batch / "receipt.json", sha)
    shared = [problem] if problem else []
    if not sha:
        shared.append(_gap("snapshot", "缺少冻结快照或仍有未合并日志", "提供本批已授权的静态 ledger.db 和分表回执"))
    def evaluate(db=None):
        catalog = flow.catalog(db) if db else {}
        return {c["id"]: _card(c, db, catalog, receipt, shared, start, end) for c in plan["cards"]}
    if not sha or problem and problem["code"] in ("receipt_mismatch", "snapshot_mismatch"):
        results = evaluate()
    else:
        try:
            with closing(flow.connection(path)) as db:
                db.execute("PRAGMA query_only=ON")
                results = evaluate(db)
            if not frozen() or flow.file_hash(path) != sha:
                raise sqlite3.DatabaseError("changed snapshot")
        except (sqlite3.Error, OSError):
            shared.append(_gap("snapshot_read", "快照无法稳定读取", "核实 SQLite 静态导出和列类型后重新取件"))
            results = evaluate()
    return dict(status="SURVEY", project=plan["project"], month=plan["month"],
                batch=receipt.get("batch", plan.get("batch")), snapshot=sha, results=results,
                advance=[k for k, v in results.items() if not v["issues"]],
                hold=[k for k, v in results.items() if v["issues"]],
                scope="仅供内部建模排查，未核验业务原件。试算不授权替代或发布。")
