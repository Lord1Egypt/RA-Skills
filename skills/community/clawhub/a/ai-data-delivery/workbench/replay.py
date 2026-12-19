"""Deterministic membership checks on explicitly supplied, flat text records.

One metric in the semantic graph owns the computation. Only the local project
retains small counterexamples. Nothing in a package is evaluated as code.
"""
import copy
from datetime import date, timedelta

from workbench.scenario_contract import basis, closure, fingerprint

ENGINE = "distinct-members/v1"


def text(value, name):
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise ValueError(f"{name} 需要非空文本，不能含首尾空白。请核对原值，勿猜测或补零")
    return value


def day(value, name):
    try:
        if date.fromisoformat(value).isoformat() == value:
            return value
    except (ValueError, TypeError):
        pass
    raise ValueError(f"{name} 日期无效，请使用 YYYY-MM-DD")


def schema(obj, required, optional=()):
    if not isinstance(obj, dict) or set(obj) - set(required) - set(optional) or set(required) - set(obj):
        raise ValueError(f"请核对字段。必填 {sorted(required)}，可选 {sorted(optional)}")


def validate_plan(plan):
    schema(plan, ("key", "date", "group"), ("where", "overrides", "unique_group"))
    columns = {text(plan[k], k) for k in ("key", "date", "group")}
    if type(plan.get("unique_group", False)) is not bool:
        raise ValueError("unique_group 须为布尔值")
    rules = plan.get("overrides", [])
    if not isinstance(rules, list) or len(rules) > 100:
        raise ValueError("overrides 须为至多 100 项的列表")
    for rule in rules:
        schema(rule, ("when", "group"), ("from", "until"))
        columns.add(text(rule["group"], "group"))
        if "from" in rule:
            day(rule["from"], "from")
        if "until" in rule:
            day(rule["until"], "until")
        if rule.get("from", "") >= rule.get("until", "~"):
            raise ValueError("例外的起日必须早于截止日（不含）")
    for cond in ([plan["where"]] if "where" in plan else []) + [r["when"] for r in rules]:
        if not isinstance(cond, dict) or not cond:
            raise ValueError("条件须为非空的列名到文本值的映射")
        for k, v in cond.items():
            columns.add(text(k, "column"))
            text(v, k)
    return sorted(columns)


def members(plan, rows, start, end):
    """Half-open interval. IDs remain strings. Empty inputs are not zero evidence."""
    columns = validate_plan(plan)
    if day(start, "start") >= day(end, "end"):
        raise ValueError("统计起日须早于截止日（不含）")
    if not isinstance(rows, list) or not rows:
        raise ValueError("没有输入明细，请核对提取范围，不能直接记为零")
    groups, owners = {}, {}
    for i, row in enumerate(rows, 1):
        if not isinstance(row, dict) or set(columns) - set(row):
            missing = sorted(set(columns) - set(row)) if isinstance(row, dict) else columns
            raise ValueError(f"第 {i} 条缺少所需列 {missing}，请补充原始字段")
        def get(col):
            return text(row[col], f"第 {i} 条 {col}")
        def matches(cond):
            return all(get(k) == v for k, v in sorted(cond.items()))
        dt = day(get(plan["date"]), f"第 {i} 条 {plan['date']}")
        if not start <= dt < end or not matches(plan.get("where", {})):
            continue
        picked = [r["group"] for r in plan.get("overrides", [])
                  if r.get("from", "") <= dt < r.get("until", "~") and matches(r["when"])]
        if len(picked) > 1:
            raise ValueError(f"第 {i} 条同时命中多个例外，请确认互斥条件")
        key, group = get(plan["key"]), get(picked[0] if picked else plan["group"])
        if plan.get("unique_group") and owners.setdefault(key, group) != group:
            raise ValueError(f"第 {i} 条同一对象归属冲突，请核对原始记录")
        groups.setdefault(group, set()).add(key)
    return {g: sorted(ids) for g, ids in sorted(groups.items())}


def canonical(expected):
    if not isinstance(expected, dict):
        raise ValueError("预期须为分组到唯一对象编号列表的映射")
    norm = {}
    for group, ids in expected.items():
        text(group, "group")
        if not isinstance(ids, list) or not ids or len(set(text(i, "key") for i in ids)) != len(ids):
            raise ValueError(f"{group} 请给出非空、不重复的编号列表。零笔组省略，全无命中用 {{}}")
        norm[group] = sorted(ids)
    return norm


def difference(old, new):
    changes = {}
    for g in sorted(set(old) | set(new)):
        left, right = set(old.get(g, [])), set(new.get(g, []))
        if left != right:
            changes[g] = {"added": sorted(right-left), "removed": sorted(left-right),
                          "before": len(left), "after": len(right)}
    return changes


def check_period(assets, start, end):
    if day(start, "start") >= day(end, "end"):
        raise ValueError("统计起日须早于截止日（不含）")
    last = (date.fromisoformat(end) - timedelta(days=1)).isoformat()
    for a in assets:
        if (a.get("effective_from") and start < a["effective_from"] or
                a.get("effective_to") and last > a["effective_to"]):
            raise ValueError(f"所选期间超出 {a['id']} 的有效期，请核对期间或拆分复算")


def applicable(sem, aid):
    ids = closure(sem, [aid])
    return [a for a in sem["assets"] if a["id"] in ids]


def context_boundaries(assets):
    """Keep unverified prerequisites separate from declared limits of an answer."""
    gaps, limits = [], []
    for a in assets:
        props = a.get("properties", {})
        for key, target in (("knowledge_gaps", gaps), ("scope_limits", limits)):
            for note in props.get(key, []):
                target.append({"asset_id": a["id"], "message": note})
    return {"blocking_gaps": gaps, "scope_limits": limits}


def evaluate(plan, cases, assets):
    results = []
    for case in cases:
        try:
            check_period(assets, case["start"], case["end"])
            actual = members(plan, case["rows"], case["start"], case["end"])
            delta = difference(case["expected"], actual)
            results.append({"id": case["id"], "status": "failed" if delta else "matched",
                            "actual": actual, "against_expected": delta})
        except ValueError as e:
            results.append({"id": case["id"], "status": "error", "error": str(e)})
    return results


def plan_basis(sem, know, aid):
    return fingerprint([ENGINE, basis({"asset_ids": [aid]}, sem, know)])


def checks(sem, know, ids=None, *, detail=False):
    result = []
    records = know.get("replay_reviews", {})
    for a in sem["assets"]:
        aid = a["id"]
        if ids is not None and aid not in ids:
            continue
        plan = a.get("properties", {}).get("replay")
        previous = records.get(aid)
        if previous is None and plan is None:
            continue
        cases = previous["cases"] if previous else []
        assets = applicable(sem, aid)
        boundaries = context_boundaries(assets)
        tests = evaluate(plan, cases, assets) if cases else []
        if not cases:
            status = "no_examples"
        elif any(t["status"] != "matched" for t in tests):
            status = "failed"
        elif boundaries["blocking_gaps"]:
            status = "needs_review"
        elif previous["basis"] != plan_basis(sem, know, aid):
            status = "stale"
        else:
            status = "matched"
        result.append({"metric": aid, "status": status, "examples": len(cases),
                       "mismatches": sum(t["status"] != "matched" for t in tests),
                       **boundaries,
                       **({"results": tests} if detail else {})})
    return result


def prepare(sem, know, correction):
    """Work from the current metric. Corrections never drop another person's properties."""
    schema(correction, ("metric", "actor", "reason", "definition", "plan"),
           ("cases", "properties", "add_refs", "supersede", "rules", "citation"))
    aid = text(correction["metric"], "metric")
    metric = next((a for a in sem["assets"] if a["id"] == aid and a["kind"] == "metric"), None)
    if metric is None or metric["status"] != "confirmed":
        raise ValueError(f"请先核对并确认项目中已有的指标 {aid}，再校正其计算")
    updated = copy.deepcopy(metric)
    props = updated["properties"]
    if "query_plan" in props:
        raise ValueError("此指标已有 query_plan，请核对原查询绑定和实际结果，避免维护两套算法")
    updated["definition"] = text(correction["definition"], "definition")
    evidence = [{"type": "manual", "actor": text(correction["actor"], "actor"),
                 "quote": text(correction["reason"], "reason")}]
    if "citation" in correction:
        from workbench.citation import locate
        locator = correction["citation"]
        schema(locator, (), ("source", "source_id", "fragment_id", "quote"))
        evidence.append(locate("correction", {"quote": correction["reason"], **locator}, know["sources"]))
    updated["evidence"].extend(copy.deepcopy(evidence))
    refs = correction.get("add_refs", [])
    if not isinstance(refs, list):
        raise ValueError("add_refs 须为已有资产 ID 列表")
    updated["refs"] = list(dict.fromkeys(updated["refs"] + [text(x, "ref") for x in refs]))
    extra = correction.get("properties", {})
    allowed = {"grain", "unit", "inclusions", "exclusions", "time_scope", "expression", "scope_limits"}
    if not isinstance(extra, dict) or set(extra) - allowed:
        raise ValueError(f"可同步更新的指标属性 {sorted(allowed)}")
    for k, v in extra.items():
        if k == "scope_limits":
            from workbench.semantic_package import _strings
            props[k] = list(_strings(v, k))
        else:
            props[k] = text(v, k)
    plan = correction["plan"]
    validate_plan(plan)
    old = props.get("replay")
    props["replay"] = copy.deepcopy(plan)
    review = know.get("replay_reviews", {}).get(aid, {})
    cases = copy.deepcopy(review.get("cases", []))
    known = {c["id"] for c in cases}
    new_cases, supersede = correction.get("cases", []), correction.get("supersede", {})
    if not isinstance(new_cases, list) or not isinstance(supersede, dict) or set(supersede) - known:
        raise ValueError("cases 须为列表，supersede 只能给出已有样例 ID 和替代原因")
    for case in new_cases:
        schema(case, ("id", "start", "end", "rows", "expected"))
        cid = text(case["id"], "case id")
        if cid in known:
            raise ValueError(f"样例 {cid} 已存在。请省略原样例，改变业务预期时用新 ID 明确替代")
        if not isinstance(case["rows"], list) or not 1 <= len(case["rows"]) <= 100:
            raise ValueError(f"{cid} 只接受 1–100 行获准本地保存的最小反例")
        cases.append({**case, "expected": canonical(case["expected"])})
        known.add(cid)
    if supersede and not new_cases:
        raise ValueError("替代旧预期时需提供新的独立样例")
    for reason in supersede.values():
        text(reason, "supersede reason")
    cases = [c for c in cases if c["id"] not in supersede]
    if not 1 <= len(cases) <= 50:
        raise ValueError("每个指标须保留 1–50 个有效样例")
    patches = correction.get("rules", {})
    if not isinstance(patches, dict):
        raise ValueError("rules 须为当前指标依赖的规则 ID 到修订内容的映射")
    changes = {aid: updated}
    allowed_rules = closure(sem, [aid])
    for rid, patch in patches.items():
        schema(patch, ("definition", "condition"), ("requirement", "add_refs"))
        rule = next((a for a in sem["assets"] if a["id"] == rid), None)
        if (rid not in allowed_rules or not rule or rule["kind"] != "rule" or
                rule["status"] != "confirmed" or rule["domain"] != metric["domain"] or rule["scope"] != metric["scope"]):
            raise ValueError(f"{rid} 不是同范围已确认的上游规则，请先在图谱中核对")
        changed = copy.deepcopy(rule)
        changed["definition"] = text(patch["definition"], "definition")
        changed["properties"].update(condition=text(patch["condition"], "condition"),
                                     requirement=text(patch.get("requirement", patch["definition"]), "requirement"))
        added = patch.get("add_refs", [])
        if not isinstance(added, list):
            raise ValueError(f"{rid} 的 add_refs 须为已有资产 ID 列表")
        changed["refs"] = list(dict.fromkeys(changed["refs"] + [text(x, "ref") for x in added]))
        changed["evidence"].extend(copy.deepcopy(evidence))
        changes[rid] = changed
    proposed_sem = {**sem, "assets": [changes.get(a["id"], a) for a in sem["assets"]]}
    assets = applicable(proposed_sem, aid)
    boundaries = context_boundaries(assets)
    proposed = evaluate(plan, cases, assets)
    prior = evaluate(old, cases, applicable(sem, aid)) if old else []
    for before, after in zip(prior, proposed):
        if "actual" in before and "actual" in after:
            after["change"] = difference(before["actual"], after["actual"])
    return list(changes.values()), cases, {"metric": aid, "prior": prior, "proposed": proposed, **boundaries,
                            "previous_metric_limits": metric["properties"].get("scope_limits", []),
                            "ready": not boundaries["blocking_gaps"] and all(t["status"] == "matched" for t in proposed),
                            "matched": all(t["status"] == "matched" for t in proposed),
                            "superseded": supersede}
