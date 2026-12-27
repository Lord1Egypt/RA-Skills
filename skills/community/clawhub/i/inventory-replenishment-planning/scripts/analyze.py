"""Project FBA availability and supplier replenishment from scoped evidence."""
import json
import sys
from collections import defaultdict
from datetime import date, timedelta
from fractions import Fraction
from math import ceil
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


def day(value):
    parsed = date.fromisoformat(label(value))
    require(parsed.isoformat() == value, "use YYYY-MM-DD dates")
    return parsed


def integer(value, minimum=0, maximum=10**12):
    require(type(value) is int and minimum <= value <= maximum, "invalid integer field")
    return value


def unique(mapping, key, value):
    require(key not in mapping, "duplicate row or ambiguous grain")
    mapping[key] = value


def scoped(bundle, scope):
    owner, rows = fields(bundle, "scope", "rows")
    require(owner == scope, "cross-scope dataset")
    require(isinstance(rows, list), "rows must be an array")
    return rows


def reconcile(rows, as_of):
    """Keep one dated outstanding receipt per reconciled physical shipment line."""
    movements = defaultdict(dict)
    seen_records = {}
    for row in rows:
        movement, record, origin, destination, units, eta, status, captured = fields(
            row, "movement", "record", "origin", "destination", "units", "available_date",
            "status", "captured")
        require(origin in ("awd", "external", "fba") and destination in ("awd", "fba"),
                "unknown supply route")
        require(origin == "external" or destination == "fba", "unsupported internal supply route")
        require(status in ("confirmed", "unreliable", "stuck", "reserved", "closed", "unlinked"),
                "unknown receipt status")
        if units is not None:
            integer(units)
        if eta is not None:
            day(eta)
        require(day(captured) == as_of, "receipt outside aligned snapshot")
        unique(seen_records, label(record), label(movement))
        movements[movement][record] = (origin, destination, units, eta, status)

    accepted = []
    excluded = []
    for movement, records in sorted(movements.items()):
        origins, destinations, quantities, dates, states = map(set, zip(*records.values()))
        known_quantities = quantities - {None}
        known_dates = dates - {None}
        trace = {"movement": movement, "records": sorted(records),
                 "units": next(iter(known_quantities)) if len(known_quantities) == 1 else None,
                 "available_date": next(iter(known_dates)) if len(known_dates) == 1 else None}
        if len(origins) != 1 or len(destinations) != 1 or len(known_quantities) > 1 or len(known_dates) > 1:
            excluded.append(dict(trace, reason="conflicting_records"))
        elif states != {"confirmed"}:
            excluded.append(dict(trace, reason="status_requires_exclusion", states=sorted(states)))
        elif trace["units"] is None:
            excluded.append(dict(trace, reason="unknown_quantity"))
        elif not trace["units"]:
            excluded.append(dict(trace, reason="no_outstanding_units"))
        elif trace["available_date"] is None:
            excluded.append(dict(trace, reason="unknown_availability_date"))
        elif day(trace["available_date"]) <= as_of:
            excluded.append(dict(trace, reason="overdue_unreceived"))
        else:
            accepted.append(dict(trace, origin=origins.pop(), destination=destinations.pop()))
    return accepted, excluded


def demand(data, as_of, short, long, minimum):
    rows = {}
    for item in data:
        on, state, units = fields(item, "date", "availability", "units")
        on = day(on)
        require(as_of - timedelta(days=long) < on <= as_of, "demand day outside history window")
        require(state in ("in_stock", "out_of_stock", "unknown"), "unknown availability state")
        if units is not None:
            integer(units)
        unique(rows, on, (state, units))

    rates = []
    windows = []
    for duration in sorted({short, long}):
        dates = (as_of - timedelta(days=offset) for offset in range(duration))
        observed = [rows.get(on, ("unknown", None)) for on in dates]
        stocked = [units for state, units in observed if state == "in_stock" and units is not None]
        unknown = sum(state == "unknown" or units is None and state == "in_stock"
                      for state, units in observed)
        rate = Fraction(sum(stocked), len(stocked)) if len(stocked) >= minimum else None
        if rate is not None:
            rates.append(rate)
        windows.append({"days": duration, "in_stock_days_with_sales_data": len(stocked),
                        "unknown_days": unknown, "in_stock_day_units": sum(stocked) if stocked else None,
                        "units_per_in_stock_day": shown(rate)})
    return (max(rates) if rates else None), windows


def shown(value):
    return float(round(value, 4)) if value is not None else None


def pack_up(units, pack):
    return ceil(Fraction(units, pack)) * pack


def project(opening, receipts, rate, start, days):
    balance = Fraction(opening)
    for offset in range(days):
        on = start + timedelta(days=offset)
        arriving = receipts.get(on, 0)
        balance += arriving
        unmet = max(rate - balance, Fraction(0))
        balance = max(balance - rate, Fraction(0))
        yield on, arriving, balance, unmet


def analyze(data):
    scope, as_of, params, stock, history, movements = fields(
        data, "scope", "as_of", "settings", "stock", "demand", "movements")
    for name in fields(scope, "seller", "marketplace", "pool", "sku", "timezone"):
        label(name)
    as_of = day(as_of)
    short, long, minimum, days, expedited_lead, transfer_pack, supplier_lead, safety, supplier_pack, moq = fields(
        params, "short_days", "long_days", "min_in_stock_days", "projection_days",
        "expedite_lead_days", "transfer_pack", "supplier_lead_days", "safety_days",
        "supplier_pack", "supplier_minimum")
    for value in (short, long, minimum, days, expedited_lead, supplier_lead, safety):
        integer(value, 1, 3660)
    for value in (transfer_pack, supplier_pack):
        integer(value, 1)
    integer(moq)
    require(minimum <= short <= long and days >= supplier_lead + safety - 1,
            "history or projection window is shorter than its configured requirement")

    stock_scope, captured, fulfillable, awd, fba_reserved, awd_reserved, complete = fields(
        stock, "scope", "date", "fba_sellable", "awd_available", "fba_reserved", "awd_reserved",
        "network_complete")
    require(stock_scope == scope and day(captured) == as_of and type(complete) is bool,
            "cross-scope, stale or invalid stock snapshot")
    for value in (fulfillable, awd, fba_reserved, awd_reserved):
        if value is not None:
            integer(value)
    receipts, excluded = reconcile(scoped(movements, scope), as_of)
    rate, windows = demand(scoped(history, scope), as_of, short, long, minimum)
    next_day = as_of + timedelta(days=1)
    supplier_date = as_of + timedelta(days=supplier_lead)
    safety_end = supplier_date + timedelta(days=safety - 1)
    expedites_from = as_of + timedelta(days=expedited_lead)

    result = {
        "scope": scope, "as_of": as_of.isoformat(), "units_per_in_stock_day": shown(rate),
        "demand_windows": windows, "confirmed_receipts": receipts, "excluded_receipts": excluded,
        "opening_stock": {"fba_sellable": fulfillable, "awd_available": awd,
                          "fba_reserved_excluded": fba_reserved, "awd_reserved_excluded": awd_reserved,
                          "network_complete": complete},
        "fba": None, "supplier": None, "unavailable": [],
    }
    if rate is None:
        result["unavailable"].append("insufficient verified in-stock days")
        return result
    if fulfillable is None:
        result["unavailable"].append("unknown FBA sellable stock")
        return result
    fba_receipts = defaultdict(int)
    network_receipts = defaultdict(int)
    for receipt in receipts:
        on = day(receipt["available_date"])
        if receipt["destination"] == "fba":
            fba_receipts[on] += receipt["units"]
        network_receipts[on] += receipt["units"]

    projection = []
    expedites = []
    first_stockout = None
    unmet_to_supplier = Fraction(0)
    # The expedite scenario advances available AWD stock only. Track ideal case needs
    # separately from cases that can arrive from the known source by each deadline.
    fba_balance_with_expedites = Fraction(fulfillable)
    available_to_expedite = None if awd is None else awd // transfer_pack * transfer_pack
    for on, arriving, balance, unmet in project(fulfillable, fba_receipts, rate, next_day, days):
        if unmet and first_stockout is None:
            first_stockout = on.isoformat()
        if on < supplier_date:
            unmet_to_supplier += unmet
            fba_balance_with_expedites += arriving
            shortage = max(rate - fba_balance_with_expedites, Fraction(0))
            if shortage:
                ideal = pack_up(shortage, transfer_pack)
                if on < expedites_from:
                    feasible = 0
                elif available_to_expedite is None:
                    feasible = None
                else:
                    feasible = min(ideal, available_to_expedite)
                    available_to_expedite -= feasible
                expedites.append({"required_by": on.isoformat(), "required_units_case_rounded": ideal,
                                  "feasible_awd_units": feasible, "unmet_units": shown(
                                      max(shortage - feasible, Fraction(0)) if feasible is not None else None)})
                fba_balance_with_expedites += feasible or 0
            fba_balance_with_expedites = max(fba_balance_with_expedites - rate, Fraction(0))
        projection.append({"date": on.isoformat(), "sellable_receipts": arriving,
                           "closing_sellable_units": shown(balance), "unmet_units": shown(unmet)})
    result["fba"] = {
        "first_projected_stockout": first_stockout,
        "unmet_units_before_supplier_without_expedite": shown(unmet_to_supplier),
        "expedite_earliest_available_date": expedites_from.isoformat(),
        "expedite_requirements": expedites, "daily": projection,
    }

    if awd is None or not complete:
        result["unavailable"].append("incomplete network stock or commitments for supplier quantity")
        return result
    # Network counts dated receipts once, including in-flight internal moves that
    # have already left opening available stock. New expedites add no network stock.
    opening_network = fulfillable + awd
    pre_lead_unmet = Fraction(0)
    first_network_stockout = None
    network_balance = Fraction(opening_network)
    remaining_safety_balance = None
    minimum_safety_balance = Fraction(0)
    for on in (next_day + timedelta(days=offset) for offset in range((safety_end - as_of).days)):
        network_balance += network_receipts[on] - rate
        if network_balance < 0 and first_network_stockout is None:
            first_network_stockout = on.isoformat()
        if on < supplier_date:
            pre_lead_unmet += max(-network_balance, Fraction(0))
            network_balance = max(network_balance, Fraction(0))
        else:
            minimum_safety_balance = min(minimum_safety_balance, network_balance)
            remaining_safety_balance = network_balance
    gap = -minimum_safety_balance
    purchase = pack_up(max(gap, moq), supplier_pack) if gap else 0
    result["supplier"] = {
        "earliest_available_date": supplier_date.isoformat(), "safety_window_end": safety_end.isoformat(),
        "first_projected_network_stockout_without_new_order": first_network_stockout,
        "unmet_units_before_supplier": shown(pre_lead_unmet),
        "safety_window_end_balance_without_new_order": shown(remaining_safety_balance),
        "raw_gap_units": shown(gap), "order_units": purchase,
        "order_cases": purchase // supplier_pack,
    }
    return result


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
                          object_pairs_hook=json_object)
        print(json.dumps(analyze(data), indent=2, sort_keys=True, allow_nan=False))
    except (ValueError, OSError, OverflowError) as error:
        sys.exit(f"invalid input: {error}")


if __name__ == "__main__":
    main()
