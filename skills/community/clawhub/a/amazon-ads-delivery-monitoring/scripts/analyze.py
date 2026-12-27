"""Analyze one normalized Sponsored Products report bundle offline."""

import json
import re
import sys
from datetime import date, timedelta
from decimal import Decimal, DecimalException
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


CAUSE_READS = {
    "status": "Check effective campaign, ad group, ad and target status and dated change records.",
    "unavailable_variant": "Check dated offer eligibility and fulfillable stock for this variant.",
    "budget": "Check the budget exhaustion hour and the next local-day reset.",
    "sibling_traffic_shift": "Compare placements, targeting and offer eligibility across the sibling variants.",
    "unknown": "Check report coverage, eligibility, dated ads edits, budget and comparable sibling delivery.",
}


def observations(bundle, ads, start, end, monitor):
    result = {}
    for row in array(bundle["rows"], "rows"):
        fields(row, "date ad coverage impressions clicks spend")
        d, ad = day(row["date"]), label(row["ad"], "ad")
        require(ad in ads and (start <= d < end or d == monitor), "unexpected ad or date")
        require((ad, d) not in result, "duplicate ad/day")
        coverage = row["coverage"]
        require(coverage in ("complete", "partial"), "coverage must be complete or partial")
        if coverage == "complete" or any(row[key] is not None for key in ("impressions", "clicks", "spend")):
            impressions = count(row["impressions"], "impressions")
            clicks = count(row["clicks"], "clicks", maximum=impressions)
            spend = amount(row["spend"], "spend")
            require(clicks or not spend, "spend requires clicks")
        result[ad, d] = row
    return result


def signals(bundle, ads):
    result = {}
    for row in array(bundle["day_signals"], "day_signals"):
        fields(row, "ad status availability budget")
        ad = label(row["ad"], "ad")
        require(ad in ads and ad not in result, "duplicate or unexpected ad signal")
        for name, choices in (
            ("status", ("serving", "blocked", "unknown")),
            ("availability", ("available", "unavailable", "unknown")),
            ("budget", ("clear", "exhausted", "unknown")),
        ):
            require(row[name] in choices, f"invalid {name} signal")
        result[ad] = row
    return result


def diagnosis(deficit, peers, siblings, baseline, monitor, complete, rows, signal, min_offset):
    availability, status, budget = (signal.get(key, "unknown")
                                    for key in ("availability", "status", "budget"))
    observed = []
    if status == "blocked":
        observed.append("status")
    if availability == "unavailable":
        observed.append("unavailable_variant")
    if budget == "exhausted":
        observed.append("budget")
    if observed:
        return observed[0], observed, []
    # Compare the entire declared family on the same calendar dates.
    can_compare = all(complete(peer, d) for peer in peers for d in [monitor, *baseline])
    offsets = []
    if can_compare and peers:
        for peer in peers:
            avg = Decimal(sum(rows[peer, d]["impressions"] for d in baseline)) / len(baseline)
            offsets.append((peer, rows[peer, monitor]["impressions"] - avg))
        net_offset = sum(value for _, value in offsets)
        if (status, availability, budget) == ("serving", "available", "clear"):
            sibling_offset = sum(value for peer, value in offsets if peer in siblings)
            if min(net_offset, sibling_offset) >= deficit * min_offset:
                return "sibling_traffic_shift", [], [
                    {"ad": peer, "impression_delta": number(value)} for peer, value in sorted(offsets)
                ]
    return "unknown", [], [
        {"ad": peer, "impression_delta": number(value)} for peer, value in sorted(offsets)
    ]


def analyze(bundle):
    fields(bundle, "scope as_of monitor_date baseline_start baseline_end limits ads rows day_signals")
    scope(bundle["scope"])
    as_of, monitor, start, end = (day(bundle[key]) for key in
                                  ("as_of", "monitor_date", "baseline_start", "baseline_end"))
    require(start < end <= monitor < as_of and (end - start).days <= 366,
            "baseline must precede the closed monitor day and be at most 366 days")
    limits = bundle["limits"]
    fields(limits, "min_baseline_days min_impression_loss sibling_offset_fraction")
    min_days = count(limits["min_baseline_days"], "min_baseline_days", 1, (end - start).days)
    min_loss = count(limits["min_impression_loss"], "min_impression_loss", 1)
    min_offset = amount(limits["sibling_offset_fraction"], "sibling_offset_fraction",
                        Decimal("0.000001"), 1)
    ads, campaigns, families, variants = {}, {}, {}, {}
    for row in array(bundle["ads"], "ads"):
        fields(row, "ad campaign variant family")
        ad, campaign, variant, family = (label(row[key], key)
                                         for key in ("ad", "campaign", "variant", "family"))
        require(ad not in ads and variants.get(variant, family) == family,
                "duplicate ad or conflicting variant family")
        ads[ad] = row
        variants[variant] = family
        campaigns.setdefault(campaign, []).append(ad)
        families.setdefault(family, []).append(ad)
    require(ads, "at least one ad is required")
    rows = observations(bundle, ads, start, end, monitor)
    observed_signals = signals(bundle, ads)

    def complete(ad, d):
        return rows.get((ad, d), {}).get("coverage") == "complete"

    ranked, exceptions = [], []
    baseline_days = days(start, end)
    for campaign, members in sorted(campaigns.items()):
        baseline = [d for d in baseline_days if all(complete(ad, d) for ad in members)]
        incomplete = {ad: rows.get((ad, monitor), {}).get("coverage", "missing")
                      for ad in sorted(members) if not complete(ad, monitor)}
        if incomplete or len(baseline) < min_days:
            exceptions.append({
                "campaign": campaign, "monitor_coverage_exceptions": incomplete,
                "covered_baseline_days": len(baseline),
                "excluded_baseline_dates": [d.isoformat() for d in baseline_days if d not in baseline],
                "decision": "resolve_report_coverage",
                "next_read": "Fetch the closed-day report, all pages and the missing baseline dates.",
            })
            continue
        per_ad = []
        baseline_count = len(baseline)
        baseline_totals = dict.fromkeys(("impressions", "clicks", "spend"), 0)
        observed = dict.fromkeys(baseline_totals, 0)
        for ad in sorted(members):
            ad_totals = {key: sum(rows[ad, d][key] for d in baseline) for key in baseline_totals}
            for key, total in ad_totals.items():
                baseline_totals[key] += total
                observed[key] += rows[ad, monitor][key]
            avg = Decimal(ad_totals["impressions"]) / baseline_count
            current = rows[ad, monitor]["impressions"]
            deficit = avg - current
            if deficit < min_loss:
                continue
            # Include other ads for this variant in the family net so their losses
            # cannot make a sibling gain look like an offset for the whole family.
            family_members = families[ads[ad]["family"]]
            cause, evidence, offsets = diagnosis(
                deficit, [peer for peer in family_members if peer != ad],
                {peer for peer in family_members if ads[peer]["variant"] != ads[ad]["variant"]},
                baseline, monitor, complete, rows, observed_signals.get(ad, {}), min_offset
            )
            per_ad.append({
                "ad": ad, "variant": ads[ad]["variant"], "impressions": current,
                "expected_impressions": number(avg), "impressions_lost": number(deficit),
                "explanation": cause, "confirmed_signals": evidence,
                "family_comparison": offsets, "next_read": CAUSE_READS[cause],
            })
        loss_total = baseline_totals["impressions"] - observed["impressions"] * baseline_count
        loss = Decimal(loss_total) / baseline_count
        ranked.append((loss, {
            "campaign": campaign,
            "campaign_decision": ("investigate_loss" if loss_total >= min_loss * baseline_count
                                  else "no_ranked_net_loss"),
            "covered_baseline_dates": [d.isoformat() for d in baseline],
            "excluded_baseline_dates": [d.isoformat() for d in baseline_days if d not in baseline],
            "baseline_per_day": {key: number(Decimal(total) / baseline_count)
                                 for key, total in baseline_totals.items()},
            "monitor_day": {"impressions": observed["impressions"], "clicks": observed["clicks"],
                            "spend": number(observed["spend"])},
            "impressions_lost": number(loss),
            "loss_fraction": ratio(Decimal(loss_total), baseline_totals["impressions"]),
            "ad_exceptions": sorted(per_ad, key=lambda row: (-row["impressions_lost"], row["ad"])),
        }))
    return {
        "scope": bundle["scope"], "monitor_date": monitor.isoformat(),
        "campaigns": [row for _, row in sorted(ranked, key=lambda item: (-item[0], item[1]["campaign"]))],
        "coverage_exceptions": exceptions,
    }


if __name__ == "__main__":
    main()
