#!/usr/bin/env python3
# Copyright 2027 Neomorphic LLC
# SPDX-License-Identifier: MIT-0
"""Compare a local personalization plan with a saved Shopify Ajax cart."""

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

LIMIT = 1024 * 1024
FIELDS = {"variant_id", "quantity", "properties"}


class Invalid(Exception):
    """Only fixed labels and row numbers may appear in these errors."""


def require(condition, location, rule):
    if not condition:
        raise Invalid(f"{location}: {rule}")


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError
        result[key] = value
    return result


def reject_constant(_):
    raise ValueError


def load(path, label):
    try:
        file = Path(path)
        require(file.is_file(), label, "need a local regular file")
        with file.open("rb") as stream:
            data = stream.read(LIMIT + 1)
        require(len(data) <= LIMIT, label, "over 1 MiB")
        doc = json.loads(data.decode("utf-8"), object_pairs_hook=unique_object,
                         parse_constant=reject_constant)
        require(type(doc) is dict, label, "need a JSON object")
        return doc
    except OSError:
        raise Invalid(f"{label}: cannot read local file") from None
    except (ValueError, RecursionError, OverflowError):
        raise Invalid(f"{label}: check UTF-8 JSON, nesting and duplicate keys") from None


def text(value):
    if type(value) is not str:
        return False
    try:
        value.encode("utf-8")
    except UnicodeError:
        return False
    return True


def positive(value):
    return type(value) is int and 0 < value < 2**64


def check_ajax(row, variant, seen, where):
    if "id" in row:
        require(positive(row["id"]) and row["id"] == variant, where, "id disagrees with variant_id")
    if "key" in row:
        key = row["key"]
        require(text(key) and re.fullmatch(rf"{variant}:[^:\s]+", key),
                where, "check line key and variant_id")
        require(key not in seen, where, "duplicate line key")
        seen.add(key)
    require(all(row.get(k) is None for k in (
        "selling_plan_allocation", "selling_plan", "selling_plan_id", "parent_relationship"
    )) and row.get("has_components", False) is False
        and row.get("item_components") in (None, [])
        and row.get("components") in (None, []), where, "need standalone one-time items")


def group(rows, field=None):
    planning = field is not None
    label = "expected" if planning else "items"
    require(type(rows) is list, label, "need an array")
    units, refs, variants = Counter(), defaultdict(list), Counter()
    values, keys = defaultdict(set), set()
    for n, row in enumerate(rows, 1):
        where = f"{label}[{n}]"
        require(type(row) is dict and FIELDS <= row.keys(), where, "need variant_id, quantity, properties")
        v, q, props = row["variant_id"], row["quantity"], row["properties"]
        require(positive(v) and positive(q), where, "need positive integer variant_id and quantity")
        if planning:
            require(row.keys() == FIELDS, where, "unexpected intent field")
        else:
            check_ajax(row, v, keys, where)
            if props is None:
                props = {}
        require(type(props) is dict and all(text(k) and k.strip() and text(p) for k, p in props.items()),
                where, "need a property map with named string values")
        if planning and field in props and props[field].strip():
            values[v].add(props[field])
        # Sort keys only. Neither private properties nor whitespace are dropped.
        identity = (v, tuple(sorted(props.items())))
        units[identity] += q
        refs[identity].append(n)
        variants[v] += q
    if planning:
        require(any(len(grouped) >= 2 for grouped in values.values()), "intent",
                "need two distinct nonblank field values on the same variant")
    return units, refs, variants


def compare(plan, cart):
    require(plan.keys() == {"field", "expected"} and text(plan["field"]) and plan["field"].strip(),
            "intent", "need only field (nonblank name) and expected")
    want, expected, intended_totals = group(plan["expected"], plan["field"])
    require(not cart.keys() & {"errors", "error", "status", "expected"},
            "cart", "need a cart snapshot without an error or intent envelope")
    got, items, cart_totals = group(cart.get("items"))
    count = cart.get("item_count")
    require(type(count) is int and count == got.total(), "cart", "item_count must equal sum of quantities")
    lines = []
    for key in list(want) + [key for key in got if key not in want]:
        lines.append({"variant_id": key[0], "expected_rows": expected[key], "item_rows": items[key],
                      "want": want[key], "got": got[key], "delta": got[key] - want[key]})
    return {"result": "MATCH" if want == got else "MISMATCH",
            "want": want.total(), "got": count, "variant_totals_match": intended_totals == cart_totals,
            "missing": (want - got).total(), "extra": (got - want).total(), "lines": lines}


def positions(rows):
    return ",".join(map(str, rows)) or "-"


def render(receipt):
    if receipt["result"] == "INVALID":
        return "INVALID 输入无效 | " + receipt["reason"]
    verdict = "MATCH 明细相符" if receipt["result"] == "MATCH" else "MISMATCH 明细不符"
    totals = "相符 equal" if receipt["variant_totals_match"] else "不符 different"
    out = [f"Shopify | 最终购物车 Final cart | {verdict}",
           f"应有 Want {receipt['want']}   实有 Got {receipt['got']}   "
           f"各变体总数 Totals by variant {totals}",
           f"按定制组合计件 By exact design   少 Missing {receipt['missing']}   多 Extra {receipt['extra']}"]
    if receipt["variant_totals_match"] and receipt["missing"]:
        out.append("先核对定制内容，再交付生产。Check the designs before production.")
    out.append("清单行 Plan | 购物车行 Cart |    变体 Variant | 应有 Want | 实有 Got | 差额 Delta")
    for row in receipt["lines"]:
        delta = format(row["delta"], "+d") if row["delta"] else "0"
        out.append(f"{positions(row['expected_rows']):>11} | {positions(row['item_rows']):>13} | "
                   f"{row['variant_id']:>15} | {row['want']:>9} | {row['got']:>8} | {delta}")
    out.append("行号从 1 开始。Rows start at 1.  - = 无对应行 / no exact row")
    return "\n".join(out)


def main(args):
    table = args[:1] == ["--receipt"]
    if table:
        args = args[1:]
    try:
        require(len(args) == 2, "usage", "python3 scripts/check_cart.py [--receipt] INTENT.json CART.json")
        receipt = compare(load(args[0], "intent"), load(args[1], "cart"))
    except Invalid as problem:
        receipt = {"result": "INVALID", "reason": str(problem)}
    if table:
        sys.stdout.reconfigure(encoding="utf-8")
        print(render(receipt))
    else:
        print(json.dumps(receipt, separators=(",", ":")))
    return {"MATCH": 0, "MISMATCH": 1, "INVALID": 2}[receipt["result"]]


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
