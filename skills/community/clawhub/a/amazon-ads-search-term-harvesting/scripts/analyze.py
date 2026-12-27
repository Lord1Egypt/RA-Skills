"""Evaluate settled Sponsored Products search terms against current coverage."""
import json
import re
import sys
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal
from fractions import Fraction
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fields(value, *names):
    require(isinstance(value, dict) and value.keys() == set(names),
            f"expected fields: {', '.join(names)}")
    return [value[name] for name in names]


def label(value):
    require(isinstance(value, str) and value.strip() == value and value,
            "expected non-empty text without outer whitespace")
    return value


def term(value):
    return " ".join(label(value).casefold().split())


def day(value):
    parsed = date.fromisoformat(label(value))
    require(parsed.isoformat() == value, "use YYYY-MM-DD dates")
    return parsed


def number(value, minimum=0, integer=False):
    require(type(value) in ({int} if integer else {int, Decimal})
            and minimum <= value <= 10**12, "invalid numeric value")
    return value


def unique(mapping, key, value):
    require(key not in mapping, "duplicate row or ambiguous grain")
    mapping[key] = value


def dataset(bundle, scope):
    identity, rows = fields(bundle, "scope", "rows")
    require(identity == scope, "cross-scope dataset")
    require(isinstance(rows, list), "rows must be an array")
    return rows


def tokens(query):
    return " " + " ".join(re.findall(r"\w+", query)) + " "


def matching_negatives(exclusions, owner, query_kind, query):
    campaign, group = owner
    return [key for key, (c, g, kind, value, enabled) in sorted(exclusions.items())
            if enabled and c == campaign and g in (None, group)
            and ((query_kind == "product" and kind == "product" and value == query)
                 or (query_kind == "keyword" and kind == "exact" and value == query)
                 or (query_kind == "keyword" and kind == "phrase" and tokens(value) in tokens(query)))]


def present(value):
    return float(round(value, 4)) if value is not None else None


def analyze(data):
    scope, as_of, start, end, benchmark_start, benchmark_end, snapshot, complete_reads, settings, terms, benchmarks, groups, exacts, negatives, intents = fields(
        data, "scope", "as_of", "start", "end", "benchmark_start", "benchmark_end",
        "structure_date", "complete_reads", "settings", "terms", "benchmarks", "groups", "exacts",
        "negatives", "intents")
    account, market, currency, timezone = fields(scope, "account", "marketplace", "currency", "timezone")
    for value in (account, market, currency, timezone):
        label(value)
    require(re.fullmatch(r"[A-Z]{3}", currency), "expected a currency code")
    require(type(complete_reads) is bool, "expected read completeness flag")
    as_of, start, end, benchmark_start, benchmark_end, snapshot = map(
        day, (as_of, start, end, benchmark_start, benchmark_end, snapshot))
    settle, recent, min_click, min_orders, min_missed, min_benchmark, healthy_share, min_delivery, min_volume = fields(
        settings, "settle_days", "recent_days", "min_source_clicks", "min_harvest_orders",
        "min_missed_orders", "min_benchmark_clicks", "healthy_spend_share",
        "min_exact_term_clicks", "min_searches")
    for days, minimum in ((settle, 0), (recent, 1)):
        require(number(days, minimum, integer=True) <= 3660, "invalid day setting")
    for count in (min_click, min_orders, min_benchmark, min_delivery):
        number(count, 1, integer=True)
    number(min_volume, integer=True)
    require(number(min_missed) > 0 and 0 < number(healthy_share) <= 1,
            "invalid placement or missed-order threshold")
    require(benchmark_start <= benchmark_end < start <= end < as_of == snapshot,
            "overlapping/invalid dates or stale structure")
    maturity_cutoff = as_of - timedelta(days=settle + 1)
    settled_end = min(end, maturity_cutoff)
    require(benchmark_end <= settled_end, "unsettled benchmark window")
    recent_start = maturity_cutoff - timedelta(days=recent - 1)
    delivery_start = as_of - timedelta(days=recent)

    structure = {}
    for row in dataset(groups, scope):
        campaign, group, enabled, variants, complete = fields(
            row, "campaign", "group", "enabled", "variants", "complete")
        require(type(enabled) is bool and type(complete) is bool, "invalid group state")
        require(isinstance(variants, list), "expected group variants")
        children = set(map(label, variants))
        require(len(children) == len(variants) and (not complete or children),
                "duplicate or missing advertised variations")
        unique(structure, (label(campaign), label(group)), (enabled, children, complete))

    expected_rates = {}
    for row in dataset(benchmarks, scope):
        variant, placement, clicks, orders = fields(row, "variant", "placement", "clicks", "orders")
        clicks, orders = number(clicks, integer=True), number(orders, integer=True)
        require(clicks or not orders, "benchmark orders need a click cohort")
        unique(expected_rates, (label(variant), label(placement)),
               Fraction(orders, clicks) if clicks >= min_benchmark else None)

    intentions = {}
    for row in dataset(intents, scope):
        variant, query, intent, volume, target, basis = fields(
            row, "variant", "query", "intent", "searches", "target_acos", "basis")
        require(intent in ("relevant", "wrong_intent", "unknown"), "invalid intent")
        if volume is not None:
            number(volume, integer=True)
        if target is not None:
            require(number(target) > 0, "target ACOS must be a positive ratio")
        unique(intentions, (label(variant), term(query)), (intent, volume, target, label(basis)))

    exclusions = {}
    for row in dataset(negatives, scope):
        key, campaign, group, kind, value, enabled = fields(
            row, "key", "campaign", "group", "kind", "value", "enabled")
        campaign = label(campaign)
        require(any(c == campaign for c, _ in structure), "unknown negative campaign")
        require(group is None or (campaign, label(group)) in structure, "unknown negative group")
        require(kind in ("exact", "phrase", "product") and type(enabled) is bool,
                "unknown negative type or state")
        require(kind != "phrase" or tokens(term(value)) != "  ", "empty negative phrase")
        unique(exclusions, label(key), (campaign, group, kind, term(value), enabled))

    coverage = defaultdict(list)
    exact_states = {}
    for row in dataset(exacts, scope):
        campaign, group, key, query, enabled, delivery = fields(
            row, "campaign", "group", "key", "query", "enabled", "delivery")
        owner = (label(campaign), label(group))
        require(owner in structure and type(enabled) is bool, "unknown exact group or state")
        unique(exact_states, (owner, label(key)), enabled)
        query = term(query)
        require(isinstance(delivery, list), "expected exact delivery array")
        observed = {}
        for evidence in delivery:
            first, last, placement, clicks = fields(evidence, "start", "end", "placement", "term_clicks")
            require(delivery_start <= day(first) <= day(last) < as_of, "non-recent exact delivery")
            unique(observed, label(placement), number(clicks, integer=True))
        active, children, complete = structure[owner]
        if active and enabled:
            for child in sorted(children):
                coverage[child, query].append({
                    "campaign": campaign, "group": group, "key": key,
                    "isolated": complete and len(children) == 1, "observed": observed,
                })

    buckets = defaultdict(list)
    seen = set()
    target_kinds = {}
    suppressed = []
    converting_exacts = set()
    for row in dataset(terms, scope):
        on, campaign, group, ad, target, variant, placement, kind, source_enabled, query_kind, query, clicks, spend, orders, sales = fields(
            row, "date", "campaign", "group", "ad", "target", "variant", "placement",
            "source_kind", "source_enabled", "query_kind", "query", "clicks", "spend", "orders", "sales")
        on = day(on)
        require(start <= on <= end, "term day outside requested range")
        owner = (label(campaign), label(group))
        require(owner in structure, "unknown source group")
        active, children, complete = structure[owner]
        variant, placement, ad, target = map(label, (variant, placement, ad, target))
        require(kind in ("auto", "broad", "phrase", "exact", "product", "theme")
                and query_kind in ("keyword", "product"), "unsupported term or target kind")
        require(type(source_enabled) is bool, "invalid source target state")
        target_config = (kind, source_enabled)
        require(target_kinds.setdefault((owner, target), target_config) == target_config,
                "conflicting source configurations for target")
        if (owner, target) in exact_states:
            require(kind == "exact", "conflicting match type in structure and terms")
            require(source_enabled == exact_states[owner, target],
                    "conflicting enabled state in structure and terms")
        query = term(query)
        grain = (on, owner, ad, target, variant, placement, query_kind, query)
        require(grain not in seen, "duplicate term grain")
        seen.add(grain)
        clicks, orders = number(clicks, integer=True), number(orders, integer=True)
        spend, sales = Decimal(number(spend)), Decimal(number(sales))
        trace = {"date": on.isoformat(), "campaign": campaign, "group": group, "ad": ad,
                 "target": target, "variant": variant, "placement": placement, "query": query,
                 "query_kind": query_kind, "clicks": clicks, "spend": present(spend),
                 "orders": orders, "sales": present(sales)}
        if on > settled_end:
            suppressed.append(dict(trace, reason="unsettled"))
        elif kind == "exact":
            suppressed.append(dict(trace, reason="exact_source"))
            if active and source_enabled and (orders or sales):
                # A group-level negative applies to every target serving this query.
                converting_exacts.add((owner, query_kind, query))
        elif not active or not source_enabled:
            suppressed.append(dict(trace, reason="source_inactive"))
        elif complete and variant not in children:
            suppressed.append(dict(trace, reason="historical_variation_absent"))
        else:
            buckets[(owner, variant, query_kind, query)].append(
                (on, placement, kind, clicks, spend, orders, sales, trace))

    actions = []
    audited = set()
    for (owner, variant, query_kind, query), rows in sorted(buckets.items()):
        campaign, group = owner
        _, children, complete = structure[owner]
        isolated = complete and children == {variant}
        intent, volume, target, basis = intentions.get((variant, query), ("unknown", None, None, None))
        totals = defaultdict(lambda: [0, Decimal(0), 0, Decimal(0)])
        sources = set()
        recent_clicks = 0
        for on, placement, kind, clicks, spend, orders, sales, trace in rows:
            subtotal = totals[placement]
            for index, amount in enumerate((clicks, spend, orders, sales)):
                subtotal[index] += amount
            if on >= recent_start:
                recent_clicks += clicks
            sources.add(kind)
        clicks, spend, orders, sales = map(sum, zip(*totals.values()))
        placements = []
        unbenchmarked = []
        expected = Fraction(0)
        healthy_spend = Decimal(0)
        weak_places = set()
        converting_places = set()
        for placement, (pc, cost, orders_here, revenue) in sorted(totals.items()):
            rate = expected_rates.get((variant, placement))
            expectation = None if pc and rate is None else pc * (rate or 0)
            acos = cost / revenue if revenue else None
            if orders_here:
                converting_places.add(placement)
            if expectation is None:
                unbenchmarked.append(placement)
            else:
                expected += expectation
            if cost and target is not None:
                if acos is not None and acos <= target:
                    healthy_spend += cost
                else:
                    weak_places.add(placement)
            placements.append({"placement": placement, "clicks": pc, "spend": present(cost),
                               "orders": orders_here, "sales": present(revenue), "acos": present(acos),
                               "expected_orders": present(expectation)})
        missed = None if unbenchmarked else max(0, expected - orders)
        healthy_fraction = healthy_spend / spend if spend else None

        blocked_by = matching_negatives(exclusions, owner, query_kind, query)
        audited.update(blocked_by)
        alternatives = []
        for exact in sorted(coverage.get((variant, query), []), key=lambda item: (
                item["campaign"], item["group"], item["key"])):
            exact_owner = (exact["campaign"], exact["group"])
            destination_blocks = matching_negatives(exclusions, exact_owner, "keyword", query)
            audited.update(destination_blocks)
            blocked_exact = bool(destination_blocks)
            verified_places = sorted(place for place, count in exact["observed"].items()
                                     if count >= min_delivery and exact["isolated"] and not blocked_exact
                                     and exact_owner != owner)
            alternatives.append(dict(exact, verified_placements=verified_places, blocked=blocked_exact))
        # Require one independently serving destination for every weak placement.
        replacement = bool(weak_places) and any(
            weak_places <= set(exact["verified_placements"]) for exact in alternatives)
        volume_ok = not min_volume or volume is not None and volume >= min_volume
        efficient = sales > 0 and target is not None and spend / sales <= target
        weak = target is not None and bool(weak_places) and (sales == 0 or spend / sales > target)
        strong_weakness = weak and clicks >= min_click and (
            orders >= min_orders or missed is not None and missed >= min_missed)
        eligible_source = isolated and sources <= {"auto", "broad", "phrase"}

        if not complete_reads:
            action, reason = "verify_source_scope", "required report or current inventory of settings is incomplete"
        elif query_kind == "product" or "product" in sources:
            action, reason = "review_product_target", "resolve full product variation and existing product exclusions"
        elif blocked_by:
            if intent == "relevant" and orders >= min_orders and not any(
                    converting_places <= set(exact["verified_placements"]) for exact in alternatives):
                action, reason = "audit_existing_negative", "historical orders lack a verified unblocked exact"
            else:
                action, reason = "already_blocked", "matching current exclusion at campaign or ad-group scope"
        elif not eligible_source:
            action, reason = "verify_source_scope", "check all affected offers and source targeting support"
        elif intent == "wrong_intent" and not orders and not sales and recent_clicks:
            action, reason = "propose_negative_exact", "verified wrong intent for this isolated advertised variation"
        elif intent == "wrong_intent":
            action, reason = "review_intent", "conversion evidence or missing recent activity calls for verification"
        elif intent != "relevant":
            action, reason = "review_intent", "query relevance is unverified"
        elif not recent_clicks:
            action, reason = "hold_inactive_term", "no recent settled clicks in the source"
        elif strong_weakness and healthy_fraction is not None and healthy_fraction >= healthy_share:
            action, reason = "review_placement", "healthy placements carry the configured share of source spend"
        elif strong_weakness and replacement:
            action, reason = "propose_negative_exact", "weak source has a verified exact across its weak placements"
        elif strong_weakness or (efficient and orders >= min_orders and clicks >= min_click):
            if alternatives:
                if strong_weakness:
                    action, reason = "verify_exact_delivery", "enabled exact coverage needs proof in the affected placements"
                else:
                    action, reason = "keep_source", "source meets target and an enabled exact already exists"
            elif volume_ok and (orders >= min_orders or healthy_spend):
                action, reason = "propose_exact_trial", "isolated relevant query merits a measured exact trial before any exclusion"
            else:
                action, reason = "review_missing_coverage", "missing exact and insufficient volume or conversion evidence for a trial"
        else:
            action, reason = "hold_for_evidence", "settled clicks, economics or placement benchmark are insufficient"

        if action == "propose_negative_exact" and (owner, query_kind, query) in converting_exacts:
            action, reason = "hold_for_evidence", "an enabled same-group exact has settled orders or sales for this query"

        actions.append({
            "campaign": campaign, "group": group, "variant": variant, "query": query,
            "query_kind": query_kind, "action": action, "reason": reason, "intent_basis": basis,
            "spend": present(spend), "clicks": clicks, "orders": orders, "sales": present(sales),
            "recent_settled_clicks": recent_clicks, "missed_orders": present(missed),
            "missing_benchmarks": unbenchmarked, "healthy_spend_share": present(healthy_fraction),
            "placements": placements, "searches": volume, "target_acos": present(target),
            "matching_negatives": blocked_by, "exacts": alternatives,
            "rows": sorted((row[-1] for row in rows), key=lambda row: (
                row["date"], row["target"], row["ad"], row["placement"])),
        })

    priority = {action: rank for rank, action in enumerate((
        "audit_existing_negative", "propose_exact_trial", "propose_negative_exact",
        "review_placement", "verify_exact_delivery", "review_missing_coverage",
        "verify_source_scope", "review_product_target", "review_intent", "hold_for_evidence",
        "hold_inactive_term", "keep_source", "already_blocked",
    ))}
    actions.sort(key=lambda row: (priority[row["action"]], -row["spend"], row["campaign"],
                                  row["group"], row["variant"], row["query_kind"], row["query"]))
    return {
        "scope": scope, "settled_through": settled_end.isoformat(), "complete_reads": complete_reads, "sources": actions,
        "suppressed_rows": sorted(suppressed, key=lambda row: (
            row["date"], row["campaign"], row["group"], row["ad"], row["target"],
            row["variant"], row["placement"], row["query_kind"], row["query"])),
        "unmatched_negatives": [
            {"key": key, "campaign": c, "group": g, "kind": kind, "value": value, "enabled": enabled}
            for key, (c, g, kind, value, enabled) in sorted(exclusions.items()) if key not in audited
        ],
    }


def json_object(pairs):
    result = {}
    for key, value in pairs:
        unique(result, key, value)
    return result


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: python3 scripts/analyze.py INPUT.json")
    try:
        data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"),
                          parse_float=Decimal, object_pairs_hook=json_object)
        print(json.dumps(analyze(data), indent=2, sort_keys=True, allow_nan=False))
    except (ValueError, OSError, OverflowError) as error:
        sys.exit(f"invalid input: {error}")


if __name__ == "__main__":
    main()
