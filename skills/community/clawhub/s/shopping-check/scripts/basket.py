"""Small, offline, single-order what-if calculator. All money is integer fen."""
import argparse
import json
import sys
from itertools import combinations
from pathlib import Path


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or set(required) - obj.keys() or obj.keys() - set(required) - set(optional):
        raise ValueError(f"字段应为 {required}，可选 {optional}")


def amount(n, lower=0):
    if type(n) is not int or n < lower:
        raise ValueError(f"金额、件数及比例须为整数，最小值 {lower}")
    return n


def check(spec):
    fields(spec, ("required", "extras", "groups", "postage", "free_at", "mode"))
    if spec["mode"] not in ("max_discount", "selectable"):
        raise ValueError("须注明自动最大优惠或允许自由选券")
    main, extras = spec["required"], spec["extras"]
    if not isinstance(main, dict) or not main or not isinstance(extras, dict) or main.keys() & extras.keys():
        raise ValueError("必买项不能为空，且不能与加购项重名")
    items = {**main, **extras}
    for key, value in items.items():
        if not isinstance(key, str) or not key.strip():
            raise ValueError("每件商品需要独立编号")
        amount(value, 1)
    amount(spec["postage"])
    if spec["free_at"] is not None:
        amount(spec["free_at"])
    if not isinstance(spec["groups"], list) or len(extras) > 14:
        raise ValueError("限小样本，至多 14 个加购项")
    names = set()
    for group in spec["groups"]:
        fields(group, ("scope", "offers"))
        scope = group["scope"]
        if not isinstance(scope, list) or not scope or not set(scope) <= items.keys() or len(scope) != len(set(scope)):
            raise ValueError("优惠范围须列出不重复的已知商品编号")
        if not isinstance(group["offers"], list) or not group["offers"]:
            raise ValueError("每组至少一个选项")
        for offer in group["offers"]:
            fields(offer, ("name", "threshold"), ("count", "off", "bps", "cap"))
            name = offer["name"]
            if not isinstance(name, str) or not name or name in names:
                raise ValueError("优惠名称须唯一")
            names.add(name)
            amount(offer["threshold"])
            amount(offer.get("count", 1), 1)
            if ("off" in offer) == ("bps" in offer) or ("cap" in offer and "bps" not in offer):
                raise ValueError("固定减免和比例减免二选一，比例减免可设封顶")
            if "off" in offer:
                amount(offer["off"], 1)
            else:
                if amount(offer["bps"], 1) > 10000:
                    raise ValueError("比例不能超过 100%")
                if "cap" in offer:
                    amount(offer["cap"])


def group_options(group, selected):
    # One offer per explicit conflict group. Each uses the original in-scope subtotal.
    applicable = [selected[k] for k in group["scope"] if k in selected]
    subtotal = sum(applicable)
    yield 0, ()
    for offer in group["offers"]:
        if len(applicable) < offer.get("count", 1) or subtotal < offer["threshold"]:
            continue
        if "off" in offer:
            discount = offer["off"]
        else:
            discount = min((subtotal * offer["bps"] + 5000) // 10000, offer.get("cap", subtotal))
        if discount:
            yield min(subtotal, discount), (offer["name"],)


def quote(spec, added):
    items = {**spec["required"], **{k: spec["extras"][k] for k in added}}
    gross = sum(items.values())
    # Equivalent discount totals yield identical postage in this model.
    states = {0: ()}
    for group in spec["groups"]:
        options = list(group_options(group, items))
        if spec["mode"] == "max_discount":
            options = [max(options)]
        next_states = {}
        for prev, used in states.items():
            for delta, label in options:
                if prev + delta > gross:
                    raise ValueError("叠加超过订单总价，需核对分摊规则")
                next_states.setdefault(prev + delta, used + label)
        states = next_states
    choices = []
    for discount, used in states.items():
        net = gross - discount
        postage = spec["postage"] if spec["free_at"] is None or net < spec["free_at"] else 0
        choices.append(dict(total=net + postage, added=added, gross=gross, discount=discount,
                            postage=postage, offers=used))
    return min(choices, key=lambda row: (row["total"], len(row["offers"])))


def optimize(spec):
    check(spec)
    base = best = quote(spec, ())
    examined = 1
    for count in range(1, len(spec["extras"]) + 1):
        for extra in combinations(spec["extras"], count):
            examined += 1
            trial = quote(spec, extra)
            if trial["total"] < best["total"]:
                best = trial
    return dict(status="scenario_only", baseline=base, best=best, saved=base["total"] - best["total"],
                baskets=examined)


def unique(entries):
    obj = dict(entries)
    if len(obj) != len(entries):
        raise ValueError("输入存在同名字段")
    return obj


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    try:
        data = sys.stdin.read() if str(args.file) == "-" else args.file.read_text(encoding="utf-8")
        spec = json.loads(data, object_pairs_hook=unique)
        print(json.dumps(optimize(spec), ensure_ascii=False, indent=2))
    except (ValueError, TypeError, OSError) as error:
        parser.error(str(error))
