"""Analyze one normalized Sponsored Products report bundle offline."""

import json
import re
import sys
from datetime import date, datetime, timedelta
from decimal import Decimal, DecimalException
from fractions import Fraction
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


REQUIRED_PLACEMENTS = {"top_of_search", "rest_of_search", "product_pages"}
COUNTS = ("impressions", "clicks", "orders")
METRICS = ("impressions", "clicks", "spend", "orders", "sales")


def timestamp(value):
    require(isinstance(value, str) and re.fullmatch(
        r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(Z|[+-][0-9]{2}:[0-9]{2})",
        value), "edit timestamps need seconds and an explicit local UTC offset")
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def timeline(bundle, start, as_of):
    selected = timestamp(bundle["selected_edit"])
    edits = {}
    local_stamps = {}
    for row in array(bundle["edits"], "edits"):
        fields(row, "at entity field before after")
        at = timestamp(row["at"])
        require(start <= at.date() <= as_of, "edit outside timeline")
        for key in ("entity", "field", "before", "after"):
            label(row[key], key)
        require(row["before"] != row["after"], "edit before and after must differ")
        group = edits.setdefault(at, {})
        key = row["entity"], row["field"]
        stamp = local_stamps.setdefault(at, at.isoformat())
        require(key not in group and at.isoformat() == stamp,
                "duplicate or conflicting edit timestamp")
        group[key] = row
    require(selected in edits, "selected edit absent from timeline")
    ordered = sorted(edits)
    labels = [at.date() for at in ordered]
    require(labels == sorted(labels), "inconsistent local edit dates")
    chosen = ordered[ordered.index(selected)]
    require(selected.isoformat() == chosen.isoformat(), "selected edit offset differs from timeline")
    index = ordered.index(chosen)
    previous = ordered[index - 1].date() if index else start - DAY
    later = ordered[index + 1] if index + 1 < len(ordered) else None
    applied = [edits[chosen][key] for key in sorted(edits[chosen])]
    return previous, later, applied


def read_days(bundle, placements, start, as_of):
    result = {}
    expected_placements = set(placements)
    for row in array(bundle["days"], "days"):
        fields(row, "date complete in_stock price promotion placements")
        d = day(row["date"])
        require(start <= d < as_of and d not in result, "duplicate or out-of-range day")
        flag(row["complete"], "complete")
        if row["in_stock"] is not None:
            flag(row["in_stock"], "in_stock")
        if row["price"] is not None:
            amount(row["price"], "price", Decimal("0.000001"))
        if row["promotion"] is not None:
            label(row["promotion"], "promotion")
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
        result[d] = row
    return result


def matched(before, after, readings, as_of, lag, mature):
    excluded = {}
    groups = [{}, {}]
    for dates, grouped in zip((reversed(before), after), groups):
        for d in dates:
            row = readings.get(d)
            if row is None or not row["complete"]:
                reason = "missing" if row is None else "partial"
            elif row["in_stock"] is not True:
                reason = "stock_constrained" if row["in_stock"] is False else "stock_unknown"
            elif row["price"] is None or row["promotion"] is None:
                reason = "price_or_promotion_unknown"
            elif mature and (as_of - d).days <= lag:
                reason = "immature_attribution"
            elif mature and any(p["sales"] is None for p in row["placements"].values()):
                reason = "conversions_unavailable"
            else:
                key = d.weekday(), row["price"], row["promotion"]
                grouped.setdefault(key, []).append(d)
                continue
            excluded[d.isoformat()] = reason
    left, right = groups
    pairs = sorted((a, b) for key in left.keys() & right.keys()
                   for a, b in zip(left[key], right[key]))
    used = {d for pair in pairs for d in pair}
    for group in groups:
        for key, dates in group.items():
            for d in dates:
                if d not in used:
                    other = right if group is left else left
                    same_weekday = any(k[0] == key[0] for k in other)
                    if key in other:
                        reason = "unpaired_extra_day"
                    elif same_weekday:
                        reason = "price_or_promotion_mismatch"
                    else:
                        reason = "weekday_unmatched"
                    excluded[d.isoformat()] = reason
    return pairs, excluded


def acos_delta(pre, post):
    before = Fraction(pre["spend"]) / Fraction(pre["sales"])
    after = Fraction(post["spend"]) / Fraction(post["sales"])
    return after - before


def comparison(pairs, placements, readings, mature, min_pairs, min_clicks):
    keys = METRICS if mature else METRICS[:3]
    sections = []
    raw = []
    for side in (0, 1):
        totals = {p: {key: sum(readings[pair[side]]["placements"][p][key] for pair in pairs)
                      for key in keys} for p in placements}
        summed = {key: sum(totals[p][key] for p in placements) for key in keys}
        raw.append(summed)
        sections.append({**totals, "total": summed})

    results = {}
    for cell in (*placements, "total"):
        pre, post = [section[cell] for section in sections]
        result = {"sample_sufficient": len(pairs) >= min_pairs and (
            not mature or min(pre["clicks"], post["clicks"]) >= min_clicks
        )}
        for label_, row in (("before", pre), ("after", post)):
            if not pairs:
                result[label_] = None
                continue
            value = {key: row[key] if key in COUNTS else number(row[key]) for key in keys}
            value.update({"impressions_per_day": ratio(row["impressions"], len(pairs)),
                          "cpc": ratio(row["spend"], row["clicks"]),
                          "ctr": ratio(row["clicks"], row["impressions"])})
            if mature:
                value.update({"acos": ratio(row["spend"], row["sales"]),
                              "cvr": ratio(row["orders"], row["clicks"]),
                              "order_value": ratio(row["sales"], row["orders"])})
            result[label_] = value
        result["impression_change_fraction"] = (
            ratio(post["impressions"] - pre["impressions"], pre["impressions"]) if pairs else None
        )
        result["acos_change_points"] = (
            number(100 * acos_delta(pre, post))
            if mature and pre["sales"] and post["sales"] else None
        )
        results[cell] = result
    return results, raw


def assess(bundle, later, delivery, mature, impression_limit, acos_limit):
    delivery_cells, (pre, post) = delivery
    mature_cells, (m_pre, m_post) = mature
    breaches = []
    if delivery_cells["total"]["sample_sufficient"] and pre["impressions"]:
        if pre["impressions"] - post["impressions"] >= impression_limit * pre["impressions"]:
            breaches.append("delivery_impression_loss")
    if mature_cells["total"]["sample_sufficient"] and m_pre["sales"]:
        if m_post["sales"]:
            if acos_delta(m_pre, m_post) >= Fraction(acos_limit):
                breaches.append("mature_acos_increase")
        elif m_post["spend"]:
            breaches.append("mature_spend_without_sales")

    if later:
        guidance = "evaluate_later_edit_separately"
    elif not bundle["history_verified"] or not bundle["settings_match_selected"]:
        guidance = "verify_history_and_current_settings"
    elif breaches:
        guidance = "verify_then_review_rollback"
    elif not delivery_cells["total"]["sample_sufficient"]:
        guidance = "revisit_with_comparable_delivery_days"
    elif not mature_cells["total"]["sample_sufficient"]:
        guidance = "revisit_after_attribution_and_sample"
    elif not m_pre["sales"] or not m_post["sales"]:
        guidance = "review_conversion_evidence"
    else:
        guidance = "review_observed_results"
    return guidance, breaches


def analyze(bundle):
    fields(bundle, "scope campaign as_of history_start selected_edit edits history_verified "
                   "settings_match_selected placements limits days")
    scope(bundle["scope"])
    label(bundle["campaign"], "campaign")
    for key in ("history_verified", "settings_match_selected"):
        flag(bundle[key], key)
    start, as_of = day(bundle["history_start"]), day(bundle["as_of"])
    require(0 < (as_of - start).days <= 366, "history must span 1 to 366 closed days")
    catalog = array(bundle["placements"], "placements")
    placements = sorted(label(p, "placement") for p in catalog)
    require(REQUIRED_PLACEMENTS <= set(placements) and len(set(placements)) == len(placements)
            and "total" not in placements, "placements must be distinct and cover all three core placements")
    limits = bundle["limits"]
    fields(limits, "before_days after_days maturity_days min_pairs min_clicks "
                   "max_impression_loss max_acos_increase")
    before_days = count(limits["before_days"], "before_days", 1, 366)
    after_days = count(limits["after_days"], "after_days", 1, 366)
    lag = count(limits["maturity_days"], "maturity_days", 0, 365)
    min_pairs = count(limits["min_pairs"], "min_pairs", 1, min(before_days, after_days))
    min_clicks = count(limits["min_clicks"], "min_clicks", 1)
    impression_limit = amount(limits["max_impression_loss"], "max_impression_loss",
                              Decimal("0.000001"), 1)
    acos_limit = amount(limits["max_acos_increase"], "max_acos_increase", Decimal("0.000001"))
    selected = timestamp(bundle["selected_edit"]).date()
    previous, later, applied = timeline(bundle, start, as_of)
    readings = read_days(bundle, placements, start, as_of)

    before = days(max(start, previous + DAY, selected - before_days * DAY), selected)
    after = days(selected + DAY, min(as_of, selected + (after_days + 1) * DAY,
                                    later.date() if later else as_of))
    delivery_pairs, delivery_exclusions = matched(before, after, readings, as_of, lag, False)
    mature_pairs, mature_exclusions = matched(before, after, readings, as_of, lag, True)
    delivery = comparison(delivery_pairs, placements, readings, False, min_pairs, min_clicks)
    mature = comparison(mature_pairs, placements, readings, True, min_pairs, min_clicks)
    guidance, breaches = assess(bundle, later, delivery, mature, impression_limit, acos_limit)
    windows = {}
    for name, pairs, excluded, comparison_result in (
        ("delivery", delivery_pairs, delivery_exclusions, delivery),
        ("mature", mature_pairs, mature_exclusions, mature),
    ):
        windows[name] = {
            "paired_dates": [[a.isoformat(), b.isoformat()] for a, b in pairs],
            "excluded_dates": excluded, "results": comparison_result[0],
        }
    pending = [day(date_) + (lag + 1) * DAY for date_, reason in mature_exclusions.items()
               if reason == "immature_attribution" and day(date_) in after]
    return {
        "scope": bundle["scope"], "campaign": bundle["campaign"], "selected_edits": applied,
        "later_edit": later.isoformat() if later else None,
        "next_maturity_check": min(pending).isoformat() if pending else None,
        "windows": windows, "guardrail_breaches": breaches, "guidance": guidance,
    }


if __name__ == "__main__":
    main()
