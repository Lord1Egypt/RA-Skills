"""Analyze one normalized Sponsored Products report bundle offline."""

import json
import re
import sys
from datetime import date, timedelta
from decimal import Decimal, DecimalException, ROUND_CEILING, ROUND_FLOOR
from pathlib import Path


DAY = timedelta(days=1)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fields(value, names):
    require(isinstance(value, dict) and value.keys() == set(names.split()),
            f"expected object with fields: {names}")


def array(value, name):
    require(isinstance(value, list), f"{name} must be an array")
    return value


def label(value, name):
    require(isinstance(value, str) and value and value == value.strip(),
            f"{name} must be a nonempty string without surrounding whitespace")
    return value


def flag(value, name):
    require(type(value) is bool, f"{name} must be true or false")
    return value


def amount(value, name, minimum=0, maximum=10**12):
    require(type(value) in (int, Decimal), f"{name} must be a number")
    value = Decimal(value)
    require(value.is_finite() and minimum <= value <= maximum, f"{name} out of range")
    return value


def count(value, name, minimum=0, maximum=10**12):
    require(type(value) is int and minimum <= value <= maximum, f"{name} out of range")
    return value


def day(value):
    require(isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value),
            "dates must use YYYY-MM-DD")
    return date.fromisoformat(value)


def days(start, end):
    return [start + offset * DAY for offset in range((end - start).days)]


def scope(value):
    fields(value, "seller profile marketplace currency timezone")
    for name, key in value.items():
        label(key, name)
    require(re.fullmatch(r"[A-Z]{3}", value["currency"]), "currency must be a 3-letter code")


def ratio(numerator, denominator):
    return float(round(numerator / denominator, 6)) if denominator else None


def number(value):
    return float(round(value, 6))


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON property")
        result[key] = value
    return result


def invalid_constant(_):
    raise ValueError("numbers must be finite")


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: python3 scripts/analyze.py INPUT.json")
    try:
        bundle = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"),
                            parse_float=Decimal, parse_constant=invalid_constant,
                            object_pairs_hook=unique_pairs)
        result = analyze(bundle)
        print(json.dumps(result, allow_nan=False, indent=2, sort_keys=True))
    except (ValueError, OSError, OverflowError, DecimalException) as error:
        sys.exit(f"invalid input: {error}")


CORE = {"top_of_search", "rest_of_search", "product_pages"}


def lattice(value, rounding):
    return int(value.to_integral_value(rounding=rounding))


def simulate(base, modifiers, evidence, settings):
    tick, min_bid, cut, cap, step = settings
    before = {placement: base * (100 + pct) / 100 for placement, pct in modifiers.items()}
    weak = {p for p, row in evidence.items() if row["classification"] == "above_target"}
    if not weak:
        return None
    low_base = max(min_bid, base * (1 - cut))
    first = lattice(low_base / tick, ROUND_CEILING)
    last = int(base / tick)
    require(last - first <= 10000, "bid search exceeds 10000 ticks; narrow the range")

    best = None
    best_score = None
    for ticks in range(last, first - 1, -1):
        new_base = ticks * tick
        proposed = {}
        remaining_gap = Decimal(0)
        for p, old in before.items():
            classification = evidence[p]["classification"]
            if p in weak:
                floor_bid = old * (1 - cut)
                # Scale the observed CPC goal by today's nominal bid/CPC ratio.
                # This is a scenario target; actual CPC and volume are auction outcomes.
                cpc, goal = evidence[p]["model"]
                desired = max(floor_bid, old * goal / cpc)
                ceiling_bid = old
            elif classification == "no_recent_delivery":
                floor_bid, ceiling_bid = old * (1 - cut), old
                desired = new_base * (100 + modifiers[p]) / 100
            else:
                floor_bid = ceiling_bid = desired = old

            low = max(0, lattice((100 * floor_bid / new_base - 100) / step, ROUND_CEILING))
            high = min(cap // step,
                       lattice((100 * ceiling_bid / new_base - 100) / step, ROUND_FLOOR))
            if low > high:
                break
            units = lattice((100 * desired / new_base - 100) / step, ROUND_FLOOR)
            pct = min(high, max(low, units)) * step
            effective = new_base * (100 + pct) / 100
            # Recheck on the actual grid, including exact equality for protected sites.
            if not floor_bid <= effective <= ceiling_bid:
                break
            if p in weak:
                remaining_gap += abs(effective - desired) / old
            proposed[p] = pct, effective
        if len(proposed) != len(modifiers) or all(proposed[p][1] == before[p] for p in weak):
            continue
        score = (remaining_gap, base - new_base,
                 sum(abs(proposed[p][0] - modifiers[p]) for p in modifiers))
        if best_score is None or score < best_score:
            best_score, best = score, (new_base, proposed)
    return best


def read_days(bundle, placements, start, as_of):
    observations = {}
    expected_placements = set(placements)
    for row in array(bundle["days"], "days"):
        fields(row, "date complete in_stock delivery placements")
        when = day(row["date"])
        require(start <= when < as_of and when not in observations, "duplicate or out-of-range day")
        for name in ("complete", "in_stock"):
            flag(row[name], name)
        require(row["delivery"] in ("clear", "budget_limited", "blocked", "unknown"),
                "invalid delivery observation")
        daily_placements = row["placements"]
        require(isinstance(daily_placements, dict) and daily_placements.keys() == expected_placements,
                "expected object with fields matching declared placements")
        for metrics in daily_placements.values():
            fields(metrics, "impressions clicks spend orders sales")
            impressions = count(metrics["impressions"], "impressions")
            clicks = count(metrics["clicks"], "clicks", maximum=impressions)
            spend = amount(metrics["spend"], "spend")
            require(clicks or not spend, "spend requires clicks")
            orders, sales = metrics["orders"], metrics["sales"]
            if orders is None or sales is None:
                require(orders is None and sales is None, "orders and sales must be paired")
            else:
                count(orders, "orders")
                amount(sales, "sales")
                require(clicks or not (orders or sales), "placement conversions require clicks")
                require(orders or not sales, "sales require orders")
        observations[when] = row
    return observations


def analyze(bundle):
    fields(bundle, "scope campaign target as_of last_edit_date history_start readiness "
                   "strategy settings limits days")
    scope(bundle["scope"])
    label(bundle["campaign"], "campaign")
    label(bundle["target"], "target")
    as_of, edit, start = (day(bundle[key]) for key in ("as_of", "last_edit_date", "history_start"))
    require(start < edit <= as_of and (as_of - start).days <= 366, "invalid history or edit dates")
    fields(bundle["readiness"], "settings_verified history_verified isolated_bid_scope")
    for name, value in bundle["readiness"].items():
        flag(value, name)
    strategy = label(bundle["strategy"], "strategy")
    settings = bundle["settings"]
    fields(settings, "base_bid modifiers")
    require(isinstance(settings["modifiers"], dict) and CORE <= settings["modifiers"].keys(),
            "modifiers must cover top_of_search, rest_of_search and product_pages")
    limits = bundle["limits"]
    fields(limits, "target_acos max_cut min_bid bid_tick modifier_cap modifier_step "
                   "min_days min_recent_clicks min_history_clicks min_history_orders maturity_days")
    target = amount(limits["target_acos"], "target_acos", Decimal("0.000001"))
    cut = amount(limits["max_cut"], "max_cut", Decimal("0.000001"), Decimal("0.999999"))
    base = amount(settings["base_bid"], "base_bid", Decimal("0.000001"))
    tick = amount(limits["bid_tick"], "bid_tick", Decimal("0.000001"), base)
    minimum = amount(limits["min_bid"], "min_bid", tick, base)
    require(base % tick == minimum % tick == 0, "base and minimum must align with the bid tick")
    cap = count(limits["modifier_cap"], "modifier_cap", maximum=10000)
    step = count(limits["modifier_step"], "modifier_step", 1, 10000)
    modifiers = {label(p, "placement"): count(v, "modifier", maximum=cap)
                 for p, v in settings["modifiers"].items()}
    require(all(v % step == 0 for v in modifiers.values()), "modifier off grid")
    min_days = count(limits["min_days"], "min_days", 1, 366)
    min_recent = count(limits["min_recent_clicks"], "min_recent_clicks", 1)
    min_history = count(limits["min_history_clicks"], "min_history_clicks", 1)
    min_orders = count(limits["min_history_orders"], "min_history_orders", 1)
    lag = count(limits["maturity_days"], "maturity_days", 0, 365)
    observations = read_days(bundle, modifiers, start, as_of)
    recent_days = days(edit + DAY, as_of)
    mature_days = [d for d in days(start, as_of) if (as_of - d).days > lag and d != edit]
    usable = {d for d, row in observations.items()
              if row["complete"] and row["in_stock"] and row["delivery"] == "clear"}

    missing_recent = [d.isoformat() for d in recent_days
                      if d not in observations or not observations[d]["complete"]]
    recent = [observations[d] for d in recent_days if d in usable]
    history = [observations[d] for d in mature_days if d in usable]
    evidence = {}
    for p, pct in modifiers.items():
        r = [row["placements"][p] for row in recent]
        h = [row["placements"][p] for row in history if row["placements"][p]["sales"] is not None]
        impressions, clicks, spend = (sum(row[key] for row in r)
                                       for key in ("impressions", "clicks", "spend"))
        hc, orders, sales = (sum(row[key] for row in h) for key in ("clicks", "orders", "sales"))
        cpc = Decimal(spend) / clicks if clicks else None
        goal = target * sales / hc if hc and orders else None
        implied = cpc * hc / sales if cpc is not None and sales else None
        if len(recent) >= min_days and not missing_recent and not impressions:
            classification = "no_recent_delivery"
        elif (len(recent) < min_days or len(h) < min_days or clicks < min_recent
              or hc < min_history or orders < min_orders or not sales or not spend):
            classification = "insufficient_evidence"
        elif implied > target:
            classification = "above_target"
        else:
            classification = "within_target"
        evidence[p] = {
            "classification": classification, "recent_impressions": impressions,
            "recent_clicks": clicks, "recent_spend": number(spend),
            "history_days": len(h), "history_clicks": hc, "history_orders": orders,
            "history_sales": number(sales), "history_cvr": ratio(orders, hc),
            "history_order_value": ratio(sales, orders),
            "current_cpc": number(cpc) if cpc is not None else None,
            "goal_cpc": number(goal) if goal is not None else None,
            "implied_acos": number(implied) if implied is not None else None,
            "effective_before": number(base * (100 + pct) / 100), "model": (cpc, goal),
        }

    proposal = None
    if not all(bundle["readiness"].values()) or strategy not in ("fixed", "down_only"):
        decision = "verify_settings_history_and_bid_scope"
    elif len(recent) < min_days or missing_recent:
        decision = "wait_for_covered_delivery"
    elif any(row["classification"] == "above_target" for row in evidence.values()):
        proposal = simulate(base, modifiers, evidence, (tick, minimum, cut, cap, step))
        decision = "review_bounded_proposal" if proposal else "hold_no_feasible_protected_cut"
    elif any(row["classification"] == "insufficient_evidence" for row in evidence.values()):
        decision = "wait_for_sample"
    elif any(row["classification"] == "within_target" for row in evidence.values()):
        decision = "hold_within_target"
    else:
        decision = "wait_for_delivery"

    final_base, final_modifiers = proposal or (
        base, {p: (pct, base * (100 + pct) / 100) for p, pct in modifiers.items()}
    )
    for p, row in evidence.items():
        del row["model"]
        row["modifier_before_pct"] = modifiers[p]
        row["modifier_after_pct"], effective = final_modifiers[p]
        row["effective_after"] = number(effective)
    return {
        "scope": bundle["scope"], "campaign": bundle["campaign"], "target": bundle["target"],
        "decision": decision, "target_acos": number(target), "base_before": number(base),
        "base_after": number(final_base), "placements": evidence,
        "recent_eligible_days": len(recent), "recent_missing_or_partial": missing_recent,
        "recent_excluded_days": [d.isoformat() for d in recent_days if d not in usable],
        "mature_history_excluded_days": [d.isoformat() for d in mature_days if d not in usable],
    }


if __name__ == "__main__":
    main()
