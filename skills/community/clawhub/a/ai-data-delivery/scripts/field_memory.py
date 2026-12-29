"""Replay tiny decision witnesses, never executable SQL from an example."""
from contextlib import closing
from datetime import date
from pathlib import Path
import sqlite3

import field_assets
import flow
from flow import require, text, shape


def _table_data(raw, allowed):
    require(isinstance(raw, dict) and set(raw) == allowed and 1 <= len(raw) <= 24,
            "样例须包含各输入表，旧版对照需新旧并集，最多 24 张")
    size = 0
    for table, data in raw.items():
        shape(data, "columns types rows", "columns rows", table)
        cols, rows = data["columns"], data["rows"]
        require(field_assets._names(cols) and 1 <= len(cols) <= 64 and type(rows) is list,
                table + ": 核对样例列、行")
        types = data.get("types", {})
        require(isinstance(types, dict) and types.keys() <= set(cols) and
                all(t in ("TEXT", "INTEGER", "REAL", "NUMERIC", "BLOB") for t in types.values()),
                table + ": 核对样例列类型")
        size += len(rows)
        require(size <= 128 and all(type(r) is list and len(r) == len(cols)
                and all(flow.scalar(v) for v in r) for r in rows), table + ": 核对列数与值，合计最多 128 行")
    require(size > 0, "请给出能区分两种算法的业务记录")


def _expectation(expected):
    shape(expected, "value keys", "value", "决策预期")
    require(type(expected["value"]) in (int, float), "请给出数值预期")
    keys = expected.get("keys")
    if "keys" in expected:
        require(type(keys) is list and all(isinstance(k, list) and k and
                all(type(v) is int or text(v) for v in k) for k in keys), "请给出业务键元组列表")
        require(len({flow.encode(k) for k in keys}) == len(keys), "业务键样例重复")
    return expected["value"], keys


def prepare(card, base):
    """Keep the actual cited line inside the private handoff. No need to reopen old sources."""
    if "decisions" not in card:
        return
    decisions = card["decisions"]
    require(type(decisions) is list and 1 <= len(decisions) <= 24 and len(flow.encode(decisions)) <= 200000,
            "每个修订请给出 1 至 24 个精简判例，合计不超过 20 万字符")
    for d in decisions:
        required = "cite why month tables approved rejected"
        shape(d, required + " since against", required, "decision")
        require(text(d["why"]) and len(d["why"]) <= 500, "说明哪种业务解释错误以及原因")
        require(d.get("against", "manual") in ("manual", "previous"), "对照必须为 previous 或 manual")
        months = [d.get("since", card["since"]), d["month"]]
        for m in months:
            require(text(m) and flow.MONTH.fullmatch(m), "判例月份应为 YYYY-MM")
            date.fromisoformat(m + "-01")
        require(card["since"] <= months[0] <= months[1] < card.get("until", "9999-99"),
                "判例超出本次业务决定有效期")
        a, ka = _expectation(d["approved"])
        b, kb = _expectation(d["rejected"])
        require((ka is None) == (kb is None), "需对两种解释同时登记或同时省略对象键")
        if kb is not None and d.get("against") != "previous":
            node = card["spec"]["outputs"]["value"]["from"]
            key = card["spec"]["nodes"][node].get("key")
            require(key and all(len(row) == len(key) for row in kb), "退回判例对象键列数不符")
        require(a != b or (ka is not None and set(map(flow.encode, ka)) != set(map(flow.encode, kb))),
                "同值同对象无法区分两种解释，请换一笔反例")
        require(type(d["cite"]) is list and len(d["cite"]) == 2, "补充业务裁决原件与行号")
        name, line = d["cite"]
        require(text(name) and not Path(name).is_absolute() and type(line) is int and line > 0,
                "核对业务裁决原件路径与行号")
        path = (base / name).resolve()
        require(path.is_relative_to(base.resolve()) and path.is_file(), "业务裁决原件缺失或超出项目目录")
        raw = path.read_bytes()
        lines = raw.decode("utf-8-sig").splitlines()
        require(line <= len(lines) and text(lines[line-1]) and len(lines[line-1]) <= 4000,
                "裁决引用行缺失、为空或超过 4000 字符")
        d["record"] = dict(quote=lines[line-1], sha256=flow.digest(raw))


class _Trial(sqlite3.Connection):
    """Bound a mistaken cross join before fetching the entire sample result."""
    def set_progress_handler(self, callback, instructions, /):
        if callback is None:
            return super().set_progress_handler(None, 0)
        budget = 250

        def check():
            nonlocal budget
            budget -= 1
            return int(budget <= 0 or callback())

        return super().set_progress_handler(check, min(instructions, 1000))


def _verify(card, d, expected):
    from field import lineage
    from field_recheck import dated
    card = dated(card,d["month"])
    q = flow.identifier
    with closing(sqlite3.connect(":memory:", cached_statements=0, factory=_Trial)) as db:
        db.execute("pragma trusted_schema=off")
        db.execute("pragma temp_store=memory")
        for table, rule in card["assets"].items():
            t = d["tables"][table]
            cols, types = t["columns"], t.get("types", {})
            fields = set().union(*(rule.get(k, []) for k in ("key", "required", "compare", "clocks")))
            require(fields <= set(cols), table + " 未提供全部约定字段")
            names = ",".join(q(c) + " " + types.get(c, "BLOB") for c in cols)
            db.execute(f"CREATE TABLE {q(table)} ({names})")
            marks = ",".join("?" for _ in cols)
            db.executemany(f"INSERT INTO {q(table)} VALUES ({marks})", t["rows"])
            require(not any(field_assets._values(db, table, rule)), table + " 样例的键、日期或必填值无效")
        for table, rule in card["assets"].items():
            for link in rule.get("links", []):
                require(not any(field_assets._relation(db, table, link)), table + " 样例关联无效")
        spec = card["spec"]
        result, graph, _, data = flow.compute(db, spec, d["month"])
        lineage(graph, card["assets"])
        value = result["value"]
        require(type(value) is type(expected["value"]) and value == expected["value"],
                "实际计算与判例预期不符，请核对归期、计算及单位")
        if "keys" in expected:
            node = spec["outputs"]["value"]["from"]
            key = spec["nodes"][node].get("key")
            require(key, "输出计算节点需登记对象键")
            keys = {flow.encode([r[c] for c in key]) for r in data[node][1]}
            require(keys == set(map(flow.encode, expected["keys"])), "计算对象与裁决不符，请按业务键核对")


def replay(doc):
    """Run once per build or inspection, never on each end-user request."""
    out, versions = [], {}
    for card in doc["cards"]:
        name, rev = card["id"], card["revision"]
        versions[name, rev] = card
        trials = []
        for i, d in enumerate(card.get("decisions", ()), 1):
            previous = d.get("against") == "previous"
            old = versions.get((name, card.get("replaces"))) if previous else None
            try:
                require(not previous or old, "指定旧版对照时需替换已有修订")
                _table_data(d["tables"], set(card["assets"]) | (set(old["assets"]) if old else set()))
                _verify(card, d, d["approved"])
                if previous:
                    _verify(old, d, d["rejected"])
            except (TypeError, ValueError, KeyError, sqlite3.Error, OverflowError) as exc:
                reason = str(exc).split("first:")[0][:180]
                raise ValueError(f"{name}@{rev} {d['month']} 判例 {i} 失败，{reason}") from exc
            trials.append(dict(month=d["month"], why=d["why"], cite=d["cite"],
                               historical_only=d["month"] >= card.get("until", "9999-99"),
                               previous_replayed=previous, keys_checked="keys" in d["approved"]))
        out.append(dict(id=name, revision=rev, status="REPLAYED" if trials else "UNCOVERED",
                        count=len(trials), cases=trials))
    return out
