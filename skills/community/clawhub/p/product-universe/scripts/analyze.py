"""Check a screened Product Universe refresh. Read local JSON and print JSON."""
import json
import sys
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

PERF_SOURCES = ("sqp", "sp_ads", "sb_ads")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fields(row, *names):
    require(isinstance(row, dict) and row.keys() == set(names),
            "expected fields: " + ", ".join(names))
    return [row[name] for name in names]


def label(value):
    require(isinstance(value, str) and value and value.strip() == value,
            "expected nonempty text without outer spaces")
    return value


def identifier(value):
    value = label(value)
    require(value.isascii() and value.isalnum() and len(value) == 10,
            "expected full ASIN")
    return value.upper()


def identifiers(values):
    require(isinstance(values, list) and values, "expected ASIN list")
    return {identifier(x) for x in values}


def day(value):
    result = date.fromisoformat(label(value))
    require(result.isoformat() == value, "use YYYY-MM-DD dates")
    return result


def bounds(pair, as_of, weekly=False):
    require(isinstance(pair, list) and len(pair) == 2, "expected two dates")
    start, end = map(day, pair)
    require(start <= end <= as_of, "invalid time window")
    if weekly:
        require(start.weekday() == end.weekday() == 0, "use Monday labels")
        require(end + timedelta(days=5) < as_of, "incomplete week")
    return start, end


def rates(counts):
    if counts is None:
        return None
    require(isinstance(counts, list) and len(counts) == 3 and
            all(type(v) is int and v >= 0 for v in counts), "invalid counts")
    views, clicks, orders = counts
    return dict(counts=counts, ctr_pct=round(100 * clicks / views, 4) if views else None,
                cvr_pct=round(100 * orders / clicks, 4) if clicks else None)


def term_record(row, as_of):
    term, fit, priority, reason, sources, uses, refresh, volume, sfr, when, sqp, sp_ads, sb_ads = fields(
        row, "term", "fit", "priority", "reason", "sources", "uses", "refresh",
        "volume", "sfr", "sfr_week", "sqp", "sp_ads", "sb_ads")
    require(fit in ("core", "adjacent", "uncertain"), "unknown fit")
    require(type(refresh) is bool, "refresh must be boolean")
    require(volume is None or (type(volume) is int and volume >= 0), "invalid volume")
    require((sfr is None and when is None) or
            (type(sfr) is int and sfr > 0 and day(when).weekday() == 0 and
             day(when) + timedelta(days=5) < as_of), "invalid dated SFR")
    require(all(isinstance(v, list) and v for v in (sources, uses)), "missing source or use")
    return dict(term=label(term).lower(), fit=fit, priority=label(priority),
                reason=label(reason), sources=sorted(set(map(label, sources))),
                uses=sorted(set(map(label, uses))), refresh=refresh, volume=volume,
                sfr=sfr, sfr_week=when, sqp=rates(sqp), sp_ads=rates(sp_ads), sb_ads=rates(sb_ads))


def difference(before, after):
    return dict(added=sorted(after - before), absent=sorted(before - after))


def rank_map(evidence):
    ranks = defaultdict(list)
    for row in evidence.get("observations", []):
        ranks[row["asin"]].append(row["rank"])
    return {asin: sorted(values) for asin, values in ranks.items()}


def rate_delta(before_counts, after_counts):
    if before_counts is None or after_counts is None:
        return None, None
    b_views, b_clicks, b_orders = before_counts
    a_views, a_clicks, a_orders = after_counts
    ctr_pp = round(100 * (a_clicks / a_views - b_clicks / b_views), 4) if (b_views and a_views) else None
    cvr_pp = round(100 * (a_orders / a_clicks - b_orders / b_clicks), 4) if (b_clicks and a_clicks) else None
    return ctr_pp, cvr_pp


def perf_compare(old_period, new_period, a, b):
    has_perf = any(rec.get(k) is not None for rec in (a, b) for k in ("volume", *PERF_SOURCES))
    if not has_perf:
        return None
    if old_period is None or new_period is None:
        return {"status": "missing performance period"}
    if old_period == new_period and all(a.get(k) == b.get(k) for k in ("volume", *PERF_SOURCES)):
        return None
    old_start, old_end = map(day, old_period)
    new_start, new_end = map(day, new_period)
    if old_end >= new_start:
        return {"status": "overlapping performance periods"}
    if (old_end - old_start).days != (new_end - new_start).days:
        return {"status": "unequal performance periods"}
    diff = {}
    if a["volume"] != b["volume"]:
        diff["volume"] = dict(
            before=a["volume"], after=b["volume"],
            delta=(b["volume"] - a["volume"]) if (a["volume"] is not None and b["volume"] is not None) else None,
        )
    for src in PERF_SOURCES:
        prev_src, curr_src = a.get(src), b.get(src)
        if prev_src == curr_src:
            continue
        prev_counts = prev_src["counts"] if prev_src else None
        curr_counts = curr_src["counts"] if curr_src else None
        ctr_pp, cvr_pp = rate_delta(prev_counts, curr_counts)
        count_delta = ([curr_counts[i] - prev_counts[i] for i in range(3)]
                       if (prev_counts is not None and curr_counts is not None) else None)
        diff[src] = dict(before=prev_src, after=curr_src, count_delta=count_delta,
                         ctr_pp=ctr_pp, cvr_pp=cvr_pp)
    return diff or None


def compare(previous, current):
    if previous is None:
        return None
    require(isinstance(previous, dict) and all(previous[k] == current[k]
            for k in ("scope", "marketplace", "children")), "different seller or product scope")
    require(day(previous["catalog_as_of"]) < day(current["catalog_as_of"]),
            "use an earlier snapshot")
    old, new = previous["terms"], current["terms"]
    require(isinstance(old, dict), "invalid previous snapshot")
    old_period, new_period = previous.get("metrics_period"), current.get("metrics_period")
    changes = {}
    for t in sorted(old.keys() & new.keys()):
        a, b = old[t], new[t]
        changed = {}
        for key in ("fit", "priority", "refresh"):
            if a[key] != b[key]:
                changed[key] = [a[key], b[key]]
        if a["sfr"] != b["sfr"] or a["sfr_week"] != b["sfr_week"]:
            changed["sfr"] = dict(
                before=a["sfr"], before_week=a["sfr_week"],
                after=b["sfr"], after_week=b["sfr_week"],
                delta=(b["sfr"] - a["sfr"]) if (a["sfr"] is not None and b["sfr"] is not None) else None,
            )
        perf = perf_compare(old_period, new_period, a, b)
        if perf:
            changed["performance"] = perf
        if not (a["refresh"] and b["refresh"]):
            changed["status"] = "not retested" if not b["refresh"] else "newly tested"
        else:
            for grain in ("day", "week"):
                x, y = a["evidence"].get(grain), b["evidence"].get(grain)
                if not x and not y:
                    continue
                if not x or not y or not x["complete"] or not y["complete"]:
                    changed[grain] = {"status": "insufficient coverage"}
                    continue
                raw_delta = {}
                for key in ("parents", "clicked_asins"):
                    if x[key] != y[key]:
                        raw_delta[key] = difference(set(x[key]), set(y[key]))
                old_ranks, new_ranks = rank_map(x), rank_map(y)
                swaps = {
                    asin: dict(before=old_ranks[asin], after=new_ranks[asin])
                    for asin in sorted(old_ranks.keys() & new_ranks.keys())
                    if old_ranks[asin] != new_ranks[asin]
                }
                if swaps:
                    raw_delta["rank_changes"] = swaps
                if not previous["ownership_checked"] or not current["ownership_checked"]:
                    delta = {"status": "incomplete ownership checks"}
                elif x.get("unresolved") or y.get("unresolved"):
                    delta = {"status": "unresolved family links"}
                elif x["requested"] != y["requested"]:
                    delta = {"status": "different window lengths"}
                elif x["complete"] != x["requested"] or y["complete"] != y["requested"]:
                    delta = {
                        "status": "partial coverage",
                        "coverage": {
                            "before": dict(complete=x["complete"], partial=x["partial"],
                                           unknown=x["unknown"], requested=x["requested"]),
                            "after": dict(complete=y["complete"], partial=y["partial"],
                                          unknown=y["unknown"], requested=y["requested"]),
                        },
                    }
                    if raw_delta and x["partial"] == 0 and y["partial"] == 0:
                        delta["observed_diff"] = raw_delta
                else:
                    delta = raw_delta
                if delta:
                    changed[grain] = delta
        if changed:
            changes[t] = changed
    return dict(since=previous["catalog_as_of"], terms=difference(set(old), set(new)),
                observed_changes=changes, prior_windows=previous["windows"],
                prior_metrics_period=old_period)


def analyze(data):
    require(isinstance(data, dict), "expected input object")
    previous = data.get("previous")
    scope, market, seed, children, as_of, period, listed, complete, families, omit, terms, windows, clicks = fields(
        {k: v for k, v in data.items() if k != "previous"},
        "scope", "marketplace", "asin", "children", "catalog_as_of", "metrics_period",
        "listed_asins", "listings_complete", "families", "omit", "terms", "windows", "top_three")
    require(type(complete) is bool, "listings_complete must be boolean")
    market_only = seed is None
    if market_only:
        require(children == [] and listed == [] and not complete and period is None,
                "market research cannot assert seller products or a performance period")
        selected, owned = set(), set()
    else:
        selected, owned = identifiers(children), identifiers(listed)
        require(identifier(seed) in selected and selected <= owned, "unverified seller ASIN")
    require(all(isinstance(v, list) for v in (families, omit, terms, clicks)) and terms,
            "expected record arrays and at least one term")
    today = day(as_of)
    if period is not None:
        bounds(period, today)
    require(isinstance(windows, dict) and windows.keys() <= {"week", "day"}, "unknown frequency")
    dates = {}
    for grain, span in windows.items():
        start, end = bounds(span, today, weekly=grain == "week")
        step = 7 if grain == "week" else 1
        dates[grain] = [(start + timedelta(days=n)).isoformat()
                        for n in range(0, (end - start).days + 1, step)]
    parents = defaultdict(set)
    members = defaultdict(set)
    sellers = set()
    for row in families:
        parent, ids = fields(row, "parent", "members")
        parent = identifier(parent)
        group = identifiers(ids)
        require(parent not in group or group == {parent}, "parent listed as a child")
        members[parent].update(group)
        for asin in group | {parent}:
            parents[asin].add(parent)
        if owned & (group | {parent}):
            sellers.add(parent)
    removed = {}
    for row in omit:
        asin, reason = fields(row, "asin", "reason")
        removed[identifier(asin)] = label(reason)
    owner_ok = complete and all(len(parents[x]) == 1 for x in selected)
    signals = {}
    for row in terms:
        signal = term_record(row, today)
        if period is None:
            require(all(signal[k] is None for k in ("volume", *PERF_SOURCES)),
                    "seller metrics require a performance period")
        term = signal["term"]
        require(term not in signals, "merge duplicate terms first")
        signals[term] = signal
    signals = dict(sorted(signals.items()))
    results = defaultdict(dict)
    reported = defaultdict(set)
    outside = 0
    for row in clicks:
        require(isinstance(row, dict) and ("week" in row) != ("day" in row),
                "supply either week or day")
        grain = "week" if "week" in row else "day"
        shares = {k: row[k] for k in ("click_share", "conversion_share") if k in row}
        require(all(v is None or (type(v) in (int, float) and 0 <= v <= 1)
                    for v in shares.values()), "invalid share fraction")
        when, term, rank, asin, parent = fields(
            {k: v for k, v in row.items() if k not in shares}, grain, "term", "rank", "asin", "parent")
        term = label(term).lower()
        require(grain == "day" or day(when).weekday() == 0, "use a report Monday")
        if (when not in dates.get(grain, []) or term not in signals or
                not signals[term]["refresh"]):
            outside += 1
            continue
        require(type(rank) is int and 1 <= rank <= 3, "expected rank 1, 2 or 3")
        asin = identifier(asin)
        pair = results[grain, when, term]
        require(rank not in pair and all(x["asin"] != asin for x in pair.values()),
                "duplicate rank or clicked ASIN")
        pair[rank] = dict(term=term, asin=asin, rank=rank, **{grain: when}, **shares)
        if parent is not None:
            reported[asin].add(identifier(parent))

    def classify(asin):
        if asin in owned:
            return None, "seller listing"
        choices = parents[asin]
        if choices and choices <= sellers:
            return None, "seller family"
        if asin in removed:
            return None, "screened out"
        if len(choices | reported[asin]) > 1:
            return None, "conflicting parents"
        if not choices:
            return None, "unconfirmed family"
        parent = next(iter(choices))
        if not owner_ok and not market_only:
            return None, "incomplete ownership checks"
        if len(parents[parent]) != 1 or (asin != parent and asin not in members[parent]):
            return None, "unconfirmed child"
        return parent, None

    excluded, unresolved, coverage = [], [], []
    groups = defaultdict(lambda: defaultdict(list))
    for term, record in signals.items():
        record["evidence"] = {}
        if not record["refresh"]:
            continue
        for grain in sorted(dates):
            seen, children_seen, observations = set(), set(), []
            counts = dict(requested=len(dates[grain]), complete=0, partial=0, unknown=0, unresolved=0)
            for when in dates[grain]:
                hits = results[grain, when, term]
                status = "complete" if len(hits) == 3 else "partial" if hits else "unknown"
                counts[status] += 1
                if status != "complete":
                    coverage.append(dict(term=term, coverage=status, ranks=sorted(hits),
                                         **{grain: when}))
                for rank, hit in sorted(hits.items()):
                    asin = hit["asin"]
                    parent, reason = classify(asin)
                    if reason:
                        skip = reason.startswith("seller") or reason == "screened out"
                        if not skip:
                            counts["unresolved"] += 1
                        if reason == "screened out":
                            reason = removed[asin]
                        (excluded if skip else unresolved).append(dict(hit, reason=reason))
                        continue
                    seen.add(parent)
                    children_seen.add(asin)
                    observations.append(dict(hit, parent=parent))
                    groups[record["fit"]][parent].append(hit)
            record["evidence"][grain] = dict(counts, parents=sorted(seen),
                                             clicked_asins=sorted(children_seen),
                                             observations=observations)

    all_clicked = {hit["asin"] for hits in results.values() for hit in hits.values()}

    def summarize(group):
        output = []
        for parent, hits in sorted(group.items()):
            clicked = {hit["asin"] for hit in hits}
            eligible = {x for x in members[parent] if classify(x)[0] == parent}
            times = {}
            for grain in sorted(dates):
                observations = [h for h in hits if grain in h]
                times[grain] = dict(positions=len(observations),
                    periods=len({h[grain] for h in observations}),
                    search_periods=len({(h[grain], h["term"]) for h in observations}))
            output.append(dict(parent=parent, parent_clicked=(parent in clicked and members[parent] != {parent}),
                               searches=sorted({h["term"] for h in hits}),
                               clicked_asins=sorted(clicked),
                               catalog_only=sorted(eligible - all_clicked), periods=times, hits=hits))
        return output

    snapshot = dict(scope=label(scope), marketplace=label(market), children=sorted(selected),
                    catalog_as_of=as_of, metrics_period=period, windows=windows, terms=signals,
                    ownership_checked=owner_ok)
    by_fit = {fit: summarize(groups[fit]) for fit in ("core", "adjacent", "uncertain")}
    result = dict(snapshot=snapshot, changes=compare(previous, snapshot), coverage_gaps=coverage,
                  unmatched_rows=outside, unresolved=unresolved, excluded=excluded)
    if market_only:
        result["potential_competitors"] = by_fit
    else:
        result.update(by_fit)
    return result


def unique_keys(pairs):
    obj = dict(pairs)
    require(len(pairs) == len(obj), "duplicate JSON key")
    return obj


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python3 scripts/analyze.py input.json")
    try:
        source = Path(sys.argv[1]).read_text(encoding="utf-8")
        result = analyze(json.loads(source, object_pairs_hook=unique_keys))
        print(json.dumps(result, indent=2, ensure_ascii=False, sort_keys=True, allow_nan=False))
    except ValueError as error:
        sys.exit(f"invalid input: {error}")
    except (TypeError, OSError, OverflowError, KeyError, AttributeError):
        sys.exit("invalid input: check JSON format, dates, fields and unique ranks")
