"""Reconcile and analyze an Amazon seller P&L. Read local JSON and print JSON."""
import json
import math
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

ROW_KINDS = ("product", "no_product", "unallocated_ads")
GRANULARITIES = ("total", "daily", "weekly", "monthly")
FEE_BASES = ("charged", "incurred")
COGS_RULES = ("SELLABLE_RETURNS", "REFUNDS", "MIXED", "NOT_APPLICABLE")
COST_STATES = ("FULL", "PARTIAL", "NONE", "CURRENCY_MISMATCH", "NOT_APPLICABLE", "ADS_PENDING")

FEE_GROUPS = (
    "order_fees",
    "refund_return_fees",
    "inventory_fees",
    "deals_coupons",
    "reimbursements",
    "other",
)

FAMILY_TO_GROUP = {
    "referral": "order_fees",
    "fba_fulfilment": "order_fees",
    "other_order": "order_fees",
    "refunded_referral": "refund_return_fees",
    "refund_charges": "refund_return_fees",
    "storage": "inventory_fees",
    "long_term_storage": "inventory_fees",
    "star_storage": "inventory_fees",
    "storage_reservation": "inventory_fees",
    "inbound": "inventory_fees",
    "upstream_awd": "inventory_fees",
    "removal": "inventory_fees",
    "disposal_liquidation": "inventory_fees",
    "deals_coupons": "deals_coupons",
    "inventory_reimbursement": "reimbursements",
    "other": "other",
}

FEE_FAMILIES = tuple(FAMILY_TO_GROUP.keys())
# When the two periods fail for different reasons, the first one listed here is reported.
UNIT_COST_GAPS = ("missing_cost", "unknown_costed_units", "net_returns", "partly_costed_units", "partial_cost")
NON_ORDER_GROUPS = ("inventory_fees", "deals_coupons", "other")

DEFAULT_THRESHOLDS = {
    "fee_reconcile_tolerance": 0.05,
    "high_refund_rate_pct": 12.0,
    "lumpy_fee_share_pct": 5.0,
    "min_ordered_sales_for_triage": 100.0,
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def r4(value):
    if value is None:
        return None
    out = round(float(value), 4)
    return 0.0 if out == 0.0 else out


def r2(value):
    if value is None:
        return None
    out = round(float(value), 2)
    return 0.0 if out == 0.0 else out


def pct(num, den):
    if num is None or den is None or den <= 0:
        return None
    return round(100.0 * num / den, 2)


def ratio(num, den):
    if num is None or den is None or den <= 0:
        return None
    return round(num / den, 4)


def label(value):
    require(isinstance(value, str) and value and value.strip() == value,
            "expected nonempty text without outer spaces")
    return value


def opt_label(value):
    if value is None or value == "":
        return None
    require(isinstance(value, str) and value.strip() == value,
            "expected text without outer spaces")
    return value


def is_num(value):
    return type(value) in (int, float) and math.isfinite(value)


def num(value, name, *, allow_null=False, non_negative=False):
    if value is None:
        require(allow_null, f"missing numeric field: {name}")
        return None
    require(is_num(value), f"expected finite number for {name}")
    out = float(value)
    if non_negative:
        require(out >= 0.0, f"expected non-negative number for {name}")
    return out


def whole(value, name, *, allow_null=False, non_negative=False):
    if value is None:
        require(allow_null, f"missing integer field: {name}")
        return None
    require(type(value) is int, f"expected integer for {name}")
    if non_negative:
        require(value >= 0, f"expected non-negative integer for {name}")
    return value


def flag(value, name):
    require(type(value) is bool, f"expected boolean for {name}")
    return value


def iso_day(value, name):
    text = label(value)
    parsed = date.fromisoformat(text)
    require(parsed.isoformat() == text, f"use YYYY-MM-DD for {name}")
    return parsed


def check_keys(obj, required, optional=()):
    require(isinstance(obj, dict), "expected JSON object")
    keys = set(obj.keys())
    req = set(required)
    allowed = req | set(optional)
    missing = sorted(req - keys)
    extra = sorted(keys - allowed)
    require(not missing, "missing fields: " + ", ".join(missing))
    require(not extra, "unexpected fields: " + ", ".join(extra))


def parse_thresholds(raw):
    out = dict(DEFAULT_THRESHOLDS)
    if raw is None:
        return out
    check_keys(raw, (), DEFAULT_THRESHOLDS.keys())
    for key, default in DEFAULT_THRESHOLDS.items():
        if key in raw and raw[key] is not None:
            out[key] = num(raw[key], f"thresholds.{key}", non_negative=True)
        else:
            out[key] = default
    return out


def parse_fee_families(raw, row_label):
    if raw is None:
        return None
    require(isinstance(raw, dict), f"expected fee_families object on {row_label}")
    unknown = sorted(set(raw.keys()) - set(FEE_FAMILIES))
    require(not unknown, "unknown fee families: " + ", ".join(unknown))
    return {fam: num(raw.get(fam, 0.0), f"fee_families.{fam}") for fam in FEE_FAMILIES}


def sum_groups(families):
    groups = {g: 0.0 for g in FEE_GROUPS}
    for fam, amount in families.items():
        groups[FAMILY_TO_GROUP[fam]] += amount
    return {g: round(v, 4) for g, v in groups.items()}


def parse_row(raw, period_id, ads_pending, tol, issues):
    check_keys(
        raw,
        (
            "row_kind",
            "ordered_sales",
            "refunded_sales",
            "net_sales",
            "units_ordered",
            "units_refunded",
            "net_units_sold",
            "total_fees",
            "ads_spend_total",
            "net_proceeds",
            "net_profit",
        ),
        (
            "msku",
            "asin",
            "parent_asin",
            "parent_sku",
            "title",
            "cost_completeness",
            "is_estimated",
            "returns_estimated",
            "units_returned_sellable",
            "cogs_units",
            "costed_units",
            "fee_families",
            "ads_spend_sp",
            "ads_spend_sb",
            "ads_spend_sd",
            "ads_spend_other",
            "ads_sales_total",
            "ads_units_total",
            "ordered_cogs",
            "returned_cogs",
            "total_cogs",
            "vendor_cogs",
            "shipping_cogs",
            "additional_cogs",
            "orders_profit",
            "expected_returns",
            "orders_profit_after_returns",
            "breakeven_acos_pct",
            "target_acos_pct",
        ),
    )
    row_kind = label(raw["row_kind"])
    require(row_kind in ROW_KINDS, f"unknown row_kind: {row_kind}")
    msku = opt_label(raw.get("msku"))
    asin = opt_label(raw.get("asin"))
    parent_asin = opt_label(raw.get("parent_asin"))
    parent_sku = opt_label(raw.get("parent_sku"))
    title = opt_label(raw.get("title"))
    row_id = msku or asin or row_kind

    cost_state = raw.get("cost_completeness")
    if cost_state is None:
        cost_state = "NOT_APPLICABLE" if row_kind != "product" else "NONE"
    else:
        cost_state = label(cost_state)
        require(cost_state in COST_STATES, f"unknown cost_completeness: {cost_state}")

    is_est = flag(raw.get("is_estimated", False), "is_estimated")
    ret_est = flag(raw.get("returns_estimated", False), "returns_estimated")

    ordered_sales = num(raw["ordered_sales"], "ordered_sales", non_negative=True)
    refunded_sales = num(raw["refunded_sales"], "refunded_sales", non_negative=True)
    net_sales = num(raw["net_sales"], "net_sales")
    units_ordered = whole(raw["units_ordered"], "units_ordered", non_negative=True)
    units_refunded = whole(raw["units_refunded"], "units_refunded", non_negative=True)
    net_units_sold = whole(raw["net_units_sold"], "net_units_sold")
    units_ret_sell = whole(raw.get("units_returned_sellable"), "units_returned_sellable",
                           allow_null=True, non_negative=True)
    cogs_units = whole(raw.get("cogs_units"), "cogs_units", allow_null=True)
    costed_units = whole(raw.get("costed_units"), "costed_units", allow_null=True)

    total_fees = num(raw["total_fees"], "total_fees")
    fee_families = parse_fee_families(raw.get("fee_families"), row_id)

    ads_sp = num(raw.get("ads_spend_sp"), "ads_spend_sp", allow_null=True, non_negative=True)
    ads_sb = num(raw.get("ads_spend_sb"), "ads_spend_sb", allow_null=True, non_negative=True)
    ads_sd = num(raw.get("ads_spend_sd"), "ads_spend_sd", allow_null=True, non_negative=True)
    ads_other = num(raw.get("ads_spend_other"), "ads_spend_other", allow_null=True, non_negative=True)
    ads_pending = ads_pending or cost_state == "ADS_PENDING"
    ads_total = num(raw["ads_spend_total"], "ads_spend_total",
                    allow_null=ads_pending, non_negative=True)
    ads_sales = num(raw.get("ads_sales_total"), "ads_sales_total", allow_null=True, non_negative=True)
    ads_units = num(raw.get("ads_units_total"), "ads_units_total", allow_null=True, non_negative=True)

    ordered_cogs = num(raw.get("ordered_cogs"), "ordered_cogs", allow_null=True)
    returned_cogs = num(raw.get("returned_cogs"), "returned_cogs", allow_null=True)
    total_cogs = num(raw.get("total_cogs"), "total_cogs", allow_null=True)
    vendor_cogs = num(raw.get("vendor_cogs"), "vendor_cogs", allow_null=True)
    shipping_cogs = num(raw.get("shipping_cogs"), "shipping_cogs", allow_null=True)
    additional_cogs = num(raw.get("additional_cogs"), "additional_cogs", allow_null=True)

    net_proceeds = num(raw["net_proceeds"], "net_proceeds", allow_null=True)
    net_profit = num(raw["net_profit"], "net_profit", allow_null=True)
    orders_profit = num(raw.get("orders_profit"), "orders_profit", allow_null=True)
    expected_returns = num(raw.get("expected_returns"), "expected_returns", allow_null=True)
    orders_profit_after_returns = num(raw.get("orders_profit_after_returns"),
                                      "orders_profit_after_returns", allow_null=True)
    breakeven_acos = num(raw.get("breakeven_acos_pct"), "breakeven_acos_pct", allow_null=True)
    target_acos = num(raw.get("target_acos_pct"), "target_acos_pct", allow_null=True)

    if abs((ordered_sales - refunded_sales) - net_sales) > tol:
        issues.append(dict(period=period_id, row=row_id, check="net_sales_mismatch",
                           expected=r4(ordered_sales - refunded_sales), observed=r4(net_sales)))
    if (units_ordered - units_refunded) != net_units_sold:
        issues.append(dict(period=period_id, row=row_id, check="net_units_mismatch",
                           expected=units_ordered - units_refunded, observed=net_units_sold))
    if fee_families is not None:
        fam_sum = sum(fee_families.values())
        if abs(fam_sum - total_fees) > tol:
            issues.append(dict(period=period_id, row=row_id, check="fee_families_mismatch",
                               expected=r4(total_fees), observed=r4(fam_sum)))
    if not ads_pending and all(v is not None for v in (ads_sp, ads_sb, ads_sd, ads_other)):
        ads_parts = ads_sp + ads_sb + ads_sd + ads_other
        if abs(ads_parts - ads_total) > tol:
            issues.append(dict(period=period_id, row=row_id, check="ads_channel_sum_mismatch",
                               expected=r4(ads_total), observed=r4(ads_parts)))
    if ordered_cogs is not None and returned_cogs is not None and total_cogs is not None:
        if abs((ordered_cogs - returned_cogs) - total_cogs) > tol:
            issues.append(dict(period=period_id, row=row_id, check="cogs_identity_mismatch",
                               expected=r4(ordered_cogs - returned_cogs), observed=r4(total_cogs)))
    if not ads_pending:
        exp_proceeds = net_sales - total_fees - ads_total
        if net_proceeds is not None and abs(exp_proceeds - net_proceeds) > tol:
            issues.append(dict(period=period_id, row=row_id, check="net_proceeds_mismatch",
                               expected=r4(exp_proceeds), observed=r4(net_proceeds)))
        exp_profit = (net_proceeds if net_proceeds is not None else exp_proceeds) - (total_cogs or 0.0)
        if net_profit is not None and abs(exp_profit - net_profit) > tol:
            issues.append(dict(period=period_id, row=row_id, check="net_profit_mismatch",
                               expected=r4(exp_profit), observed=r4(net_profit)))
        if (orders_profit is not None and expected_returns is not None and
                orders_profit_after_returns is not None):
            exp_opar = orders_profit - expected_returns
            if abs(exp_opar - orders_profit_after_returns) > tol:
                issues.append(dict(period=period_id, row=row_id,
                                   check="orders_profit_after_returns_mismatch",
                                   expected=r4(exp_opar),
                                   observed=r4(orders_profit_after_returns)))

    if ads_pending:
        ads_sp = ads_sb = ads_sd = ads_other = None
        ads_total = ads_sales = ads_units = None
        net_proceeds = None
        net_profit = None
        orders_profit = None
        orders_profit_after_returns = None

    return {
        "row_kind": row_kind,
        "row_id": row_id,
        "msku": msku,
        "asin": asin,
        "parent_asin": parent_asin or asin,
        "parent_sku": parent_sku or msku,
        "title": title,
        "cost_completeness": cost_state,
        "is_estimated": is_est,
        "returns_estimated": ret_est,
        "ordered_sales": ordered_sales,
        "refunded_sales": refunded_sales,
        "net_sales": net_sales,
        "units_ordered": units_ordered,
        "units_refunded": units_refunded,
        "net_units_sold": net_units_sold,
        "units_returned_sellable": units_ret_sell,
        "cogs_units": cogs_units,
        "costed_units": costed_units,
        "total_fees": total_fees,
        "fee_families": fee_families,
        "ads_spend_sp": ads_sp,
        "ads_spend_sb": ads_sb,
        "ads_spend_sd": ads_sd,
        "ads_spend_other": ads_other,
        "ads_spend_total": ads_total,
        "ads_sales_total": ads_sales,
        "ads_units_total": ads_units,
        "ordered_cogs": ordered_cogs,
        "returned_cogs": returned_cogs,
        "total_cogs": total_cogs,
        "vendor_cogs": vendor_cogs,
        "shipping_cogs": shipping_cogs,
        "additional_cogs": additional_cogs,
        "net_proceeds": net_proceeds,
        "net_profit": net_profit,
        "orders_profit": orders_profit,
        "expected_returns": expected_returns,
        "orders_profit_after_returns": orders_profit_after_returns,
        "breakeven_acos_pct": breakeven_acos,
        "target_acos_pct": target_acos,
    }


def parse_fee_details(raw_list, period_id):
    if raw_list is None:
        return None
    require(isinstance(raw_list, list), f"expected fee_details list in {period_id}")
    out = []
    for item in raw_list:
        check_keys(item, ("row_kind", "fee_group", "fee_family", "fee_key", "fee_amount"))
        rk = label(item["row_kind"])
        require(rk in ("product", "no_product"), f"invalid fee_details row_kind: {rk}")
        fg = label(item["fee_group"])
        require(fg in FEE_GROUPS, f"unknown fee_group: {fg}")
        ff = label(item["fee_family"])
        require(ff in FAMILY_TO_GROUP, f"unknown fee_family: {ff}")
        require(FAMILY_TO_GROUP[ff] == fg, f"fee_family {ff} does not belong to {fg}")
        fk = label(item["fee_key"])
        amt = num(item["fee_amount"], "fee_amount")
        out.append(dict(row_kind=rk, fee_group=fg, fee_family=ff, fee_key=fk, fee_amount=amt))
    return out


def parse_inventory(raw, period_id, tol, issues):
    if raw is None:
        return None
    check_keys(
        raw,
        ("captured_fba", "captured_awd", "fba_units", "grand_total_units",
         "fba_cogs", "grand_total_cogs", "grand_total_uncosted"),
        ("awd_available_units", "awd_inbound_units", "awd_available_cogs", "awd_inbound_cogs"),
    )
    cap_fba = flag(raw["captured_fba"], "captured_fba")
    cap_awd = flag(raw["captured_awd"], "captured_awd")
    fba_units = whole(raw["fba_units"], "fba_units", allow_null=True, non_negative=True)
    awd_avail_units = whole(raw.get("awd_available_units"), "awd_available_units",
                            allow_null=True, non_negative=True)
    awd_inb_units = whole(raw.get("awd_inbound_units"), "awd_inbound_units",
                          allow_null=True, non_negative=True)
    grand_units = whole(raw["grand_total_units"], "grand_total_units",
                        allow_null=True, non_negative=True)
    fba_cogs = num(raw["fba_cogs"], "fba_cogs", allow_null=True, non_negative=True)
    awd_avail_cogs = num(raw.get("awd_available_cogs"), "awd_available_cogs",
                         allow_null=True, non_negative=True)
    awd_inb_cogs = num(raw.get("awd_inbound_cogs"), "awd_inbound_cogs",
                       allow_null=True, non_negative=True)
    grand_cogs = num(raw["grand_total_cogs"], "grand_total_cogs",
                     allow_null=True, non_negative=True)
    uncosted = whole(raw["grand_total_uncosted"], "grand_total_uncosted",
                     allow_null=True, non_negative=True)

    capture_complete = cap_fba and cap_awd
    if not capture_complete:
        return dict(
            status="unknown_capture_gap",
            captured_fba=cap_fba,
            captured_awd=cap_awd,
            fba_units=fba_units if cap_fba else None,
            awd_available_units=awd_avail_units if cap_awd else None,
            awd_inbound_units=awd_inb_units if cap_awd else None,
            grand_total_units=None,
            fba_cogs=r2(fba_cogs) if cap_fba else None,
            awd_available_cogs=r2(awd_avail_cogs) if cap_awd else None,
            awd_inbound_cogs=r2(awd_inb_cogs) if cap_awd else None,
            grand_total_cogs=None,
            grand_total_uncosted=None,
        )

    if grand_units is not None and fba_units is not None:
        exp_units = fba_units + (awd_avail_units or 0) + (awd_inb_units or 0)
        if exp_units != grand_units:
            issues.append(dict(period=period_id, row="inventory_end",
                               check="inventory_units_sum_mismatch",
                               expected=exp_units, observed=grand_units))
    if grand_cogs is not None and fba_cogs is not None:
        exp_cogs = fba_cogs + (awd_avail_cogs or 0.0) + (awd_inb_cogs or 0.0)
        if abs(exp_cogs - grand_cogs) > tol:
            issues.append(dict(period=period_id, row="inventory_end",
                               check="inventory_cogs_sum_mismatch",
                               expected=r2(exp_cogs), observed=r2(grand_cogs)))

    status = "partial_inventory_valuation" if (uncosted or 0) > 0 else "complete"
    return dict(
        status=status,
        captured_fba=cap_fba,
        captured_awd=cap_awd,
        fba_units=fba_units,
        awd_available_units=awd_avail_units,
        awd_inbound_units=awd_inb_units,
        grand_total_units=grand_units,
        fba_cogs=r2(fba_cogs),
        awd_available_cogs=r2(awd_avail_cogs),
        awd_inbound_cogs=r2(awd_inb_cogs),
        grand_total_cogs=r2(grand_cogs),
        grand_total_uncosted=uncosted,
    )


def parse_payout_bridge(raw, net_proceeds, net_profit):
    if raw is None:
        return None
    check_keys(
        raw,
        (),
        (
            "ledger_amount_released",
            "ledger_amount_deferred",
            "ledger_amount_deferred_released",
            "ledger_amount_disbursed",
            "payouts_paid",
            "payouts_in_transit",
            "expected_open_payout",
        ),
    )
    released = num(raw.get("ledger_amount_released"), "ledger_amount_released", allow_null=True)
    deferred = num(raw.get("ledger_amount_deferred"), "ledger_amount_deferred", allow_null=True)
    def_rel = num(raw.get("ledger_amount_deferred_released"),
                  "ledger_amount_deferred_released", allow_null=True)
    disbursed = num(raw.get("ledger_amount_disbursed"), "ledger_amount_disbursed", allow_null=True)
    paid = num(raw.get("payouts_paid"), "payouts_paid", allow_null=True)
    in_transit = num(raw.get("payouts_in_transit"), "payouts_in_transit", allow_null=True)
    expected_open = num(raw.get("expected_open_payout"), "expected_open_payout", allow_null=True)
    return {
        "ledger_amount_released": r2(released),
        "ledger_amount_deferred": r2(deferred),
        "ledger_deferred_released_info": r2(def_rel),
        "deferred_released_note": "Already included inside ledger_amount_released; never add both.",
        "ledger_amount_disbursed": r2(disbursed),
        "payouts_paid": r2(paid),
        "payouts_in_transit": r2(in_transit),
        "expected_open_payout": r2(expected_open),
        "released_minus_net_proceeds": (
            r2(released - net_proceeds)
            if released is not None and net_proceeds is not None else None
        ),
        "paid_minus_net_profit": (
            r2(paid - net_profit)
            if paid is not None and net_profit is not None else None
        ),
    }


def parse_order_diagnostics(raw, store_net_profit):
    if raw is None:
        return None
    check_keys(
        raw,
        (),
        (
            "amazon_line_orders",
            "amazon_line_profit",
            "mcf_line_orders",
            "mcf_line_fees",
            "excluded_charges_count",
            "paid_amount",
            "unpaid_amount",
        ),
    )
    amz_orders = whole(raw.get("amazon_line_orders"), "amazon_line_orders",
                       allow_null=True, non_negative=True)
    amz_profit = num(raw.get("amazon_line_profit"), "amazon_line_profit", allow_null=True)
    mcf_orders = whole(raw.get("mcf_line_orders"), "mcf_line_orders",
                       allow_null=True, non_negative=True)
    mcf_fees = num(raw.get("mcf_line_fees"), "mcf_line_fees", allow_null=True)
    excl_cnt = whole(raw.get("excluded_charges_count"), "excluded_charges_count",
                     allow_null=True, non_negative=True)
    paid = num(raw.get("paid_amount"), "paid_amount", allow_null=True)
    unpaid = num(raw.get("unpaid_amount"), "unpaid_amount", allow_null=True)
    return dict(
        amazon_line_orders=amz_orders,
        amazon_line_profit=r2(amz_profit) if store_net_profit is not None else None,
        mcf_line_orders=mcf_orders,
        mcf_line_fees=r2(mcf_fees),
        excluded_charges_count=excl_cnt,
        paid_amount=r2(paid),
        unpaid_amount=r2(unpaid),
        unpaid_share_pct=(
            pct(unpaid, paid + unpaid)
            if paid is not None and unpaid is not None and (paid + unpaid) != 0 else None
        ),
        line_profit_minus_store_net_profit=(
            r2(amz_profit - store_net_profit)
            if amz_profit is not None and store_net_profit is not None else None
        ),
        scope_note="orders_pnl uses purchase_day for order lines and posted_day for account charges, and includes MCF lines separately.",
    )


def attributed_total(rows, field, has_pending):
    # Spend without a reported result would make ACOS too low and organic sales too high.
    if has_pending or any(r["ads_spend_total"] > 0 and r[field] is None for r in rows):
        return None
    vals = [r[field] for r in rows if r[field] is not None]
    return r4(sum(vals)) if vals else None


def aggregate_rows(rows, ads_pending_period):
    has_pending = ads_pending_period or any(
        r["cost_completeness"] == "ADS_PENDING" or r["net_proceeds"] is None or r["net_profit"] is None
        for r in rows
    )
    ordered_sales = sum(r["ordered_sales"] for r in rows)
    refunded_sales = sum(r["refunded_sales"] for r in rows)
    net_sales = sum(r["net_sales"] for r in rows)
    units_ordered = sum(r["units_ordered"] for r in rows)
    units_refunded = sum(r["units_refunded"] for r in rows)
    net_units_sold = sum(r["net_units_sold"] for r in rows)

    ret_sell_vals = [r["units_returned_sellable"] for r in rows if r["units_returned_sellable"] is not None]
    units_returned_sellable = sum(ret_sell_vals) if ret_sell_vals else None

    cogs_unit_vals = [r["cogs_units"] for r in rows if r["cogs_units"] is not None]
    cogs_units = sum(cogs_unit_vals) if cogs_unit_vals else None
    costed_unit_vals = [r["costed_units"] for r in rows if r["costed_units"] is not None]
    costed_units = sum(costed_unit_vals) if costed_unit_vals else None

    total_fees = sum(r["total_fees"] for r in rows)
    has_families = any(r["fee_families"] is not None for r in rows)
    all_have_families = bool(rows) and all(r["fee_families"] is not None for r in rows)
    families = {f: 0.0 for f in FEE_FAMILIES}
    if all_have_families:
        for r in rows:
            for fam, val in r["fee_families"].items():
                families[fam] += val
        families = {f: round(v, 4) for f, v in families.items()}
        fee_groups = sum_groups(families)
    else:
        families = None if not has_families else None
        fee_groups = None

    ads_total = None if has_pending else sum(r["ads_spend_total"] for r in rows)
    ads_channels = {}
    for ch in ("ads_spend_sp", "ads_spend_sb", "ads_spend_sd", "ads_spend_other"):
        vals = [r[ch] for r in rows if r[ch] is not None]
        ads_channels[ch] = r4(sum(vals)) if not has_pending and rows and len(vals) == len(rows) else None
    ads_sales_total = attributed_total(rows, "ads_sales_total", has_pending)
    ads_units_total = attributed_total(rows, "ads_units_total", has_pending)

    cogs_vals = [r["total_cogs"] for r in rows if r["total_cogs"] is not None]
    total_cogs = round(sum(cogs_vals), 4) if cogs_vals else None
    ord_cogs_vals = [r["ordered_cogs"] for r in rows if r["ordered_cogs"] is not None]
    ordered_cogs = round(sum(ord_cogs_vals), 4) if ord_cogs_vals else None
    ret_cogs_vals = [r["returned_cogs"] for r in rows if r["returned_cogs"] is not None]
    returned_cogs = round(sum(ret_cogs_vals), 4) if ret_cogs_vals else None
    comp_cogs = {}
    for comp in ("vendor_cogs", "shipping_cogs", "additional_cogs"):
        vals = [r[comp] for r in rows if r[comp] is not None]
        comp_cogs[comp] = round(sum(vals), 4) if vals else None

    if has_pending:
        net_proceeds = None
        net_profit = None
        orders_profit = None
        expected_returns = None
        orders_profit_after_returns = None
    else:
        net_proceeds = round(sum(r["net_proceeds"] for r in rows), 4)
        net_profit = round(sum(r["net_profit"] for r in rows), 4)
        op_vals = [r["orders_profit"] for r in rows if r["orders_profit"] is not None]
        er_vals = [r["expected_returns"] for r in rows if r["expected_returns"] is not None]
        opar_vals = [r["orders_profit_after_returns"] for r in rows if r["orders_profit_after_returns"] is not None]
        orders_profit = round(sum(op_vals), 4) if op_vals else None
        expected_returns = round(sum(er_vals), 4) if er_vals else None
        orders_profit_after_returns = round(sum(opar_vals), 4) if opar_vals else None

    organic_sales = (round(ordered_sales - ads_sales_total, 4)
                     if ads_sales_total is not None else None)
    organic_units = (round(units_ordered - ads_units_total, 4)
                     if ads_units_total is not None else None)
    cogs_cov = pct(costed_units, cogs_units) if (costed_units is not None and cogs_units) else None

    product_rows = [r for r in rows if r["row_kind"] == "product"]
    missing_cost_skus = [
        r for r in product_rows
        if r["units_ordered"] > 0 and (
            r["cost_completeness"] in ("NONE", "CURRENCY_MISMATCH") or r["total_cogs"] is None
        )
    ]
    partial_component_skus = [
        r for r in product_rows
        if r["units_ordered"] > 0 and r["cost_completeness"] == "PARTIAL" and r["total_cogs"] is not None
    ]

    share_of_ordered_sales = dict(
        ordered_sales_pct=100.0 if ordered_sales else None,
        refunded_sales_pct=pct(-refunded_sales, ordered_sales),
        net_sales_pct=pct(net_sales, ordered_sales),
        amazon_fees_pct=pct(-total_fees, ordered_sales),
        advertising_pct=pct(-ads_total, ordered_sales) if ads_total is not None else None,
        net_proceeds_pct=pct(net_proceeds, ordered_sales),
        net_cogs_pct=pct(-(total_cogs or 0.0), ordered_sales) if total_cogs is not None else None,
        net_profit_pct=pct(net_profit, ordered_sales),
        orders_profit_pct=pct(orders_profit, ordered_sales),
        orders_profit_after_returns_pct=pct(orders_profit_after_returns, ordered_sales),
    )

    ratios_ordered_basis = dict(
        avg_selling_price=ratio(ordered_sales, units_ordered),
        tacos_ordered_pct=pct(ads_total, ordered_sales),
        orders_margin_pct=pct(orders_profit, ordered_sales),
        orders_after_returns_margin_pct=pct(orders_profit_after_returns, ordered_sales),
        sales_refund_rate_pct=pct(refunded_sales, ordered_sales),
        units_refund_rate_pct=pct(units_refunded, units_ordered),
        organic_sales_pct=pct(organic_sales, ordered_sales),
        acos_pct=pct(ads_total, ads_sales_total),
    )

    ratios_net_basis = dict(
        net_profit_margin_pct=pct(net_profit, net_sales),
        net_proceeds_margin_pct=pct(net_proceeds, net_sales),
        net_fees_rate_pct=pct(total_fees, net_sales),
        net_tacos_pct=pct(ads_total, net_sales),
        net_profit_per_unit=ratio(net_profit, net_units_sold),
        net_proceeds_per_unit=ratio(net_proceeds, net_units_sold),
    )

    return {
        "ads_pending": has_pending,
        "ordered_sales": r4(ordered_sales),
        "refunded_sales": r4(refunded_sales),
        "net_sales": r4(net_sales),
        "units_ordered": units_ordered,
        "units_refunded": units_refunded,
        "net_units_sold": net_units_sold,
        "units_returned_sellable": units_returned_sellable,
        "cogs_units": cogs_units,
        "costed_units": costed_units,
        "cogs_unit_coverage_pct": cogs_cov,
        "profit_may_be_overstated": bool(missing_cost_skus),
        "has_partial_component_cogs": bool(partial_component_skus),
        "total_fees": r4(total_fees),
        "fee_groups": fee_groups,
        "fee_families": families,
        "ads_spend_total": r4(ads_total),
        "ads_spend_channels": ads_channels,
        "ads_sales_total": ads_sales_total,
        "ads_units_total": ads_units_total,
        "organic_sales": organic_sales,
        "organic_units": organic_units,
        "ordered_cogs": ordered_cogs,
        "returned_cogs": returned_cogs,
        "total_cogs": total_cogs,
        "cogs_components": comp_cogs,
        "net_proceeds": net_proceeds,
        "net_profit": net_profit,
        "orders_profit": orders_profit,
        "expected_returns": expected_returns,
        "orders_profit_after_returns": orders_profit_after_returns,
        "share_of_ordered_sales": share_of_ordered_sales,
        "ratios_ordered_basis": ratios_ordered_basis,
        "ratios_net_basis": ratios_net_basis,
    }


def summarize_fee_details(fee_details, rows, period_id, tol, issues):
    if fee_details is None:
        return None
    detail_total = round(sum(item["fee_amount"] for item in fee_details), 4)
    row_total = round(sum(r["total_fees"] for r in rows), 4)
    diff = round(detail_total - row_total, 4)
    if abs(diff) > tol:
        issues.append(dict(period=period_id, row="fee_details",
                           check="fee_details_total_mismatch",
                           expected=row_total, observed=detail_total, diff=diff))
    by_group = defaultdict(float)
    by_family = defaultdict(float)
    by_key = defaultdict(float)
    by_row_kind = defaultdict(float)
    for item in fee_details:
        amt = item["fee_amount"]
        by_group[item["fee_group"]] += amt
        by_family[item["fee_family"]] += amt
        by_key[(item["row_kind"], item["fee_group"], item["fee_family"], item["fee_key"])] += amt
        by_row_kind[item["row_kind"]] += amt

    if rows and all(r["fee_families"] is not None for r in rows):
        scalar_fams = defaultdict(float)
        for r in rows:
            for fam, val in r["fee_families"].items():
                scalar_fams[fam] += val
        for fam in FEE_FAMILIES:
            s_val = round(scalar_fams[fam], 4)
            d_val = round(by_family.get(fam, 0.0), 4)
            if abs(d_val - s_val) > tol:
                issues.append(dict(period=period_id, row=f"fee_family:{fam}",
                                   check="fee_detail_family_mismatch",
                                   expected=s_val, observed=d_val,
                                   diff=round(d_val - s_val, 4)))

    keys_ranked = [
        dict(row_kind=rk, fee_group=fg, fee_family=ff, fee_key=fk, fee_amount=round(amt, 4))
        for (rk, fg, ff, fk), amt in sorted(by_key.items(), key=lambda x: (-abs(x[1]), x[0]))
    ]
    return dict(
        reconciled=abs(diff) <= tol,
        detail_total=detail_total,
        economics_total=row_total,
        diff=diff,
        by_row_kind={k: round(v, 4) for k, v in sorted(by_row_kind.items())},
        by_group={g: round(by_group.get(g, 0.0), 4) for g in FEE_GROUPS},
        top_keys=keys_ranked,
    )


def anonymous_products(rows, ads_pending):
    items = [r for r in rows if r["row_kind"] == "product" and not (r["msku"] or r["asin"])]
    return dict(row_count=len(items), **aggregate_rows(items, ads_pending))


def summarize_products(rows, ads_pending, thresholds):
    prod_rows = [r for r in rows if r["row_kind"] == "product" and (r["msku"] or r["asin"])]
    sku_buckets = defaultdict(list)
    for r in prod_rows:
        sku_buckets[r["row_id"]].append(r)

    skus = []
    for row_id, items in sku_buckets.items():
        agg = aggregate_rows(items, ads_pending)
        msku_val = next((r["msku"] for r in items if r["msku"]), None)
        asin_val = next((r["asin"] for r in items if r["asin"]), None)
        parent_asin_val = next((r["parent_asin"] for r in items if r["parent_asin"]), asin_val)
        parent_sku_val = next((r["parent_sku"] for r in items if r["parent_sku"]), msku_val)
        title_val = next((r["title"] for r in items if r["title"]), None)
        cost_states = sorted({r["cost_completeness"] for r in items})
        be_vals = [r["breakeven_acos_pct"] for r in items if r["breakeven_acos_pct"] is not None]
        tg_vals = [r["target_acos_pct"] for r in items if r["target_acos_pct"] is not None]
        be_acos = be_vals[-1] if be_vals and not agg["ads_pending"] else None
        tg_acos = tg_vals[-1] if tg_vals and not agg["ads_pending"] else None

        non_order_fees = None
        non_order_share = None
        if agg["fee_groups"] is not None:
            non_order_fees = r4(sum(agg["fee_groups"][g] for g in NON_ORDER_GROUPS))
            non_order_share = pct(non_order_fees, agg["ordered_sales"])

        flags = []
        if agg["profit_may_be_overstated"]:
            flags.append("missing_cogs")
        elif agg["has_partial_component_cogs"]:
            flags.append("partial_component_cogs")
        if agg["net_profit"] is not None and agg["net_profit"] < 0:
            flags.append("negative_net_profit")
        if (agg["orders_profit"] is not None and agg["orders_profit"] > 0 and
                agg["orders_profit_after_returns"] is not None and
                agg["orders_profit_after_returns"] <= 0):
            flags.append("return_drag_erases_orders_profit")
        if (agg["ordered_sales"] >= thresholds["min_ordered_sales_for_triage"] and
                agg["ratios_ordered_basis"]["sales_refund_rate_pct"] is not None and
                agg["ratios_ordered_basis"]["sales_refund_rate_pct"] >= thresholds["high_refund_rate_pct"]):
            flags.append("high_sales_refund_rate")
        acos = agg["ratios_ordered_basis"]["acos_pct"]
        if agg["ads_spend_total"] is not None and agg["ads_spend_total"] > 0:
            if agg["ads_sales_total"] == 0:
                flags.append("spend_with_no_attributed_sales")
            if acos is not None and be_acos is not None and acos > be_acos:
                flags.append("acos_above_breakeven")
            if acos is not None and tg_acos is not None and acos > tg_acos:
                flags.append("acos_above_target")
        if (agg["ordered_sales"] >= thresholds["min_ordered_sales_for_triage"] and
                non_order_share is not None and non_order_share >= thresholds["lumpy_fee_share_pct"]):
            flags.append("lumpy_non_order_fees")
        if agg["organic_sales"] is not None and agg["organic_sales"] < 0:
            flags.append("negative_organic_ad_halo")

        skus.append(dict(
            row_id=row_id,
            msku=msku_val,
            asin=asin_val,
            parent_asin=parent_asin_val,
            parent_sku=parent_sku_val,
            title=title_val,
            cost_completeness=cost_states[0] if len(cost_states) == 1 else "MIXED",
            is_estimated=any(r["is_estimated"] for r in items),
            returns_estimated=any(r["returns_estimated"] for r in items),
            breakeven_acos_pct=be_acos,
            target_acos_pct=tg_acos,
            non_order_fees=non_order_fees,
            non_order_fee_share_pct=non_order_share,
            flags=flags,
            **agg,
        ))

    skus.sort(key=lambda item: (-item["ordered_sales"], item["row_id"]))

    sku_parent = {s["row_id"]: (s["parent_asin"] or s["parent_sku"] or s["row_id"]) for s in skus}
    parent_buckets = defaultdict(list)
    for sku in skus:
        parent_buckets[sku_parent[sku["row_id"]]].append(sku)

    parents = []
    for parent_key, children in parent_buckets.items():
        raw_children = [r for r in prod_rows if sku_parent[r["row_id"]] == parent_key]
        agg = aggregate_rows(raw_children, ads_pending)
        losing_children = [
            c["row_id"] for c in children
            if (c["net_profit"] is not None and c["net_profit"] < 0) or
               (c["orders_profit_after_returns"] is not None and c["orders_profit_after_returns"] < 0)
        ]
        parent_flags = []
        if agg["net_profit"] is not None and agg["net_profit"] > 0 and losing_children:
            parent_flags.append("losing_child_in_profitable_parent")
        if agg["profit_may_be_overstated"]:
            parent_flags.append("missing_cogs")
        parents.append(dict(
            parent_key=parent_key,
            parent_asin=children[0]["parent_asin"],
            parent_sku=children[0]["parent_sku"],
            child_count=len(children),
            child_ids=[c["row_id"] for c in children],
            losing_children=losing_children,
            flags=parent_flags,
            **agg,
        ))
    parents.sort(key=lambda item: (-item["ordered_sales"], item["parent_key"]))
    return parents, skus


def sku_price_effect(prev_skus, curr_skus):
    price = 0.0
    for key in sorted(prev_skus.keys() & curr_skus.keys()):
        old, new = prev_skus[key], curr_skus[key]
        if old["units_ordered"] > 0 and new["units_ordered"] > 0:
            old_price = old["ordered_sales"] / old["units_ordered"]
            new_price = new["ordered_sales"] / new["units_ordered"]
            price += (new_price - old_price) * new["units_ordered"]
    return r4(price)


def period_unit_cost(rows):
    """Return one SKU's unit cost, units ordered and the reason it cannot be compared, if any."""
    if all(r["total_cogs"] is None for r in rows):
        return None, None, "missing_cost"
    # A row without a recorded cost has no costed units, even when the count is left out.
    if any(r["cogs_units"] is None or
           (r["costed_units"] is None and r["total_cogs"] is not None) for r in rows):
        return None, None, "unknown_costed_units"
    units = sum(r["cogs_units"] for r in rows)
    if units <= 0:
        return None, None, "net_returns"
    if sum(r["costed_units"] or 0 for r in rows) != units:
        return None, None, "partly_costed_units"
    if any(r["cost_completeness"] == "PARTIAL" for r in rows):
        return None, None, "partial_cost"
    if any(r["cost_completeness"] != "FULL" or r["total_cogs"] is None for r in rows):
        return None, None, "missing_cost"
    # Use units ordered, because returned units can carry a different unit cost.
    ordered = sum(r["units_ordered"] for r in rows)
    if ordered <= 0:
        return None, None, "net_returns"
    if any(r["units_ordered"] and r["ordered_cogs"] is None for r in rows):
        return None, None, "missing_cost"
    return r4(sum(r["ordered_cogs"] or 0 for r in rows) / ordered), ordered, None


def compare_unit_costs(prev_rows, curr_rows):
    """List SKUs whose unit cost changed, and SKUs whose unit costs cannot be compared."""
    periods = []
    for rows in (prev_rows, curr_rows):
        skus = defaultdict(list)
        for r in rows:
            if r["row_kind"] == "product" and (r["msku"] or r["asin"]):
                skus[r["row_id"]].append(r)
        # Leave out SKUs without units or cost, such as those with only a storage fee.
        periods.append({row_id: items for row_id, items in skus.items() if any(
            r[key] for r in items for key in
            ("units_ordered", "units_refunded", "cogs_units", "costed_units", "total_cogs"))})
    prev_skus, curr_skus = periods

    changes, not_compared = [], []
    for row_id in sorted(prev_skus.keys() & curr_skus.keys()):
        prev_cost, _, prev_reason = period_unit_cost(prev_skus[row_id])
        curr_cost, units, curr_reason = period_unit_cost(curr_skus[row_id])
        if prev_reason or curr_reason:
            not_compared.append(dict(row_id=row_id, reason=next(
                reason for reason in UNIT_COST_GAPS if reason in (prev_reason, curr_reason))))
            continue
        change = r4(curr_cost - prev_cost)
        if abs(change) > 0.005:
            changes.append(dict(
                row_id=row_id,
                title=next((r["title"] for r in curr_skus[row_id] + prev_skus[row_id] if r["title"]), None),
                unit_cost_prev=prev_cost,
                unit_cost_curr=curr_cost,
                unit_cost_change=change,
                units_ordered_curr=units,
            ))
    changes.sort(key=lambda item: (-abs(item["unit_cost_change"]) * item["units_ordered_curr"], item["row_id"]))
    return changes, not_compared


def build_profit_bridge(prev_p, curr_p, prev_rows, curr_rows, tol, issues):
    warnings = []
    if prev_p["is_partial"] or curr_p["is_partial"]:
        warnings.append("partial_period_included")
    if prev_p["days"] != curr_p["days"]:
        warnings.append("unequal_period_lengths")
    if prev_p["is_estimated"] or curr_p["is_estimated"]:
        warnings.append("estimated_orders_or_fees_included")
    if prev_p["returns_estimated"] or curr_p["returns_estimated"]:
        warnings.append("open_return_window_estimates_included")
    if prev_p["cogs_rule"] != curr_p["cogs_rule"]:
        warnings.append("cogs_return_rule_changed")
    if prev_p["store"]["profit_may_be_overstated"] or curr_p["store"]["profit_may_be_overstated"]:
        warnings.append("incomplete_cogs_coverage")

    prev_s = prev_p["store"]
    curr_s = curr_p["store"]
    if prev_s["ads_pending"] or curr_s["ads_pending"]:
        return dict(
            from_period=prev_p["period"],
            to_period=curr_p["period"],
            status="blocked_ads_pending",
            warnings=warnings + ["ads_pending_blocks_profit_bridge"],
        )

    prev_prod = prev_p["by_row_kind"]["product"]
    curr_prod = curr_p["by_row_kind"]["product"]
    prev_np = prev_p["by_row_kind"]["no_product"]
    curr_np = curr_p["by_row_kind"]["no_product"]
    prev_ua = prev_p["by_row_kind"]["unallocated_ads"]
    curr_ua = curr_p["by_row_kind"]["unallocated_ads"]

    prev_skus = {s["row_id"]: s for s in prev_p["by_sku"]}
    curr_skus = {s["row_id"]: s for s in curr_p["by_sku"]}
    price_effect = sku_price_effect(prev_skus, curr_skus)
    ordered_delta = r4(curr_s["ordered_sales"] - prev_s["ordered_sales"])
    vol_effect = 0.0
    if prev_s["units_ordered"] > 0:
        prev_asp = prev_s["ordered_sales"] / prev_s["units_ordered"]
        vol_effect = r4((curr_s["units_ordered"] - prev_s["units_ordered"]) * prev_asp)
    mix_effect = r4(ordered_delta - vol_effect - price_effect)

    refunds_effect = r4(prev_s["refunded_sales"] - curr_s["refunded_sales"])
    prod_fees_effect = r4(-(curr_prod["total_fees"] - prev_prod["total_fees"]))
    fee_group_effects = None
    if prev_prod["fee_groups"] is not None and curr_prod["fee_groups"] is not None:
        fee_group_effects = {
            g: r4(-(curr_prod["fee_groups"][g] - prev_prod["fee_groups"][g]))
            for g in FEE_GROUPS
        }

    prod_ads_effect = r4(-(curr_prod["ads_spend_total"] - prev_prod["ads_spend_total"]))
    prev_cogs = prev_prod["total_cogs"] or 0.0
    curr_cogs = curr_prod["total_cogs"] or 0.0
    cogs_effect = r4(-(curr_cogs - prev_cogs))
    unit_cost_changes, unit_cost_not_compared = compare_unit_costs(prev_rows, curr_rows)

    no_product_fees_effect = r4(-(curr_np["total_fees"] - prev_np["total_fees"]))
    unallocated_ads_effect = r4(-(curr_ua["ads_spend_total"] - prev_ua["ads_spend_total"]))

    effects = {
        "ordered_sales_volume_effect": vol_effect,
        "ordered_sales_price_effect": price_effect,
        "ordered_sales_product_mix_effect": mix_effect,
        "refunds_effect": refunds_effect,
        "product_amazon_fees_effect": prod_fees_effect,
        "product_advertising_effect": prod_ads_effect,
        "product_cogs_effect": cogs_effect,
        "account_fees_no_product_effect": no_product_fees_effect,
        "unallocated_ads_effect": unallocated_ads_effect,
    }
    # Account rows can also carry costs outside their usual fee or spend column.
    extra_effects = {
        "no_product_advertising_effect": prev_np["ads_spend_total"] - curr_np["ads_spend_total"],
        "unallocated_ads_fees_effect": prev_ua["total_fees"] - curr_ua["total_fees"],
        "no_product_cogs_effect": (prev_np["total_cogs"] or 0) - (curr_np["total_cogs"] or 0),
        "unallocated_ads_cogs_effect": (prev_ua["total_cogs"] or 0) - (curr_ua["total_cogs"] or 0),
    }
    effects.update({key: r4(value) for key, value in extra_effects.items() if value})
    delta_profit = round(curr_s["net_profit"] - prev_s["net_profit"], 4)
    bridge_sum = round(sum(effects.values()), 4)
    check_diff = round(bridge_sum - delta_profit, 4)
    status = "ok_with_warnings" if warnings else "ok"
    if abs(check_diff) > tol:
        status = "unreconciled"
        issues.append(dict(period=curr_p["period"], from_period=prev_p["period"],
                           check="profit_bridge_mismatch", expected=delta_profit, observed=bridge_sum))

    def pp(curr_val, prev_val):
        if curr_val is None or prev_val is None:
            return None
        return round(curr_val - prev_val, 2)

    rate_bridge_ordered_pp = dict(
        refunded_sales_pp=pp(curr_s["ratios_ordered_basis"]["sales_refund_rate_pct"],
                             prev_s["ratios_ordered_basis"]["sales_refund_rate_pct"]),
        amazon_fees_pp=pp(pct(curr_s["total_fees"], curr_s["ordered_sales"]),
                          pct(prev_s["total_fees"], prev_s["ordered_sales"])),
        tacos_ordered_pp=pp(curr_s["ratios_ordered_basis"]["tacos_ordered_pct"],
                            prev_s["ratios_ordered_basis"]["tacos_ordered_pct"]),
        net_cogs_pp=pp(pct(curr_s["total_cogs"], curr_s["ordered_sales"]),
                       pct(prev_s["total_cogs"], prev_s["ordered_sales"])),
        net_profit_share_pp=pp(curr_s["share_of_ordered_sales"]["net_profit_pct"],
                               prev_s["share_of_ordered_sales"]["net_profit_pct"]),
        orders_after_returns_margin_pp=pp(
            curr_s["ratios_ordered_basis"]["orders_after_returns_margin_pct"],
            prev_s["ratios_ordered_basis"]["orders_after_returns_margin_pct"],
        ),
    )
    rate_bridge_net_pp = dict(
        net_fees_rate_pp=pp(curr_s["ratios_net_basis"]["net_fees_rate_pct"],
                            prev_s["ratios_net_basis"]["net_fees_rate_pct"]),
        net_tacos_pp=pp(curr_s["ratios_net_basis"]["net_tacos_pct"],
                        prev_s["ratios_net_basis"]["net_tacos_pct"]),
        net_proceeds_margin_pp=pp(curr_s["ratios_net_basis"]["net_proceeds_margin_pct"],
                                  prev_s["ratios_net_basis"]["net_proceeds_margin_pct"]),
        net_profit_margin_pp=pp(curr_s["ratios_net_basis"]["net_profit_margin_pct"],
                                prev_s["ratios_net_basis"]["net_profit_margin_pct"]),
    )

    movers = []
    for row_id in sorted(set(prev_skus) | set(curr_skus)):
        a = prev_skus.get(row_id)
        b = curr_skus.get(row_id)
        a_prof = a["net_profit"] if a else 0.0
        b_prof = b["net_profit"] if b else 0.0
        if a_prof is None or b_prof is None:
            continue
        a_opar = a["orders_profit_after_returns"] if a else None
        b_opar = b["orders_profit_after_returns"] if b else None
        movers.append(dict(
            row_id=row_id,
            title=(b["title"] if b else a["title"]),
            ordered_sales_delta=round((b["ordered_sales"] if b else 0.0) - (a["ordered_sales"] if a else 0.0), 4),
            refunded_sales_delta=round((b["refunded_sales"] if b else 0.0) - (a["refunded_sales"] if a else 0.0), 4),
            fees_delta=round((b["total_fees"] if b else 0.0) - (a["total_fees"] if a else 0.0), 4),
            ads_delta=round((b["ads_spend_total"] if b else 0.0) - (a["ads_spend_total"] if a else 0.0), 4),
            cogs_delta=round(((b["total_cogs"] or 0.0) if b else 0.0) - ((a["total_cogs"] or 0.0) if a else 0.0), 4),
            net_profit_prev=round(a_prof, 4),
            net_profit_curr=round(b_prof, 4),
            net_profit_delta=round(b_prof - a_prof, 4),
            orders_profit_after_returns_delta=(
                round(b_opar - a_opar, 4) if a_opar is not None and b_opar is not None else None
            ),
            cost_completeness_curr=(b["cost_completeness"] if b else "ABSENT"),
        ))
    movers.sort(key=lambda item: (item["net_profit_delta"], item["row_id"]))

    return {
        "from_period": prev_p["period"],
        "to_period": curr_p["period"],
        "status": status,
        "warnings": warnings,
        "net_profit_prev": prev_s["net_profit"],
        "net_profit_curr": curr_s["net_profit"],
        "delta_net_profit": delta_profit,
        "ordered_sales_delta": ordered_delta,
        "effects": effects,
        "product_fee_group_effects": fee_group_effects,
        "unit_cost_changes": unit_cost_changes,
        "unit_cost_not_compared": unit_cost_not_compared,
        "bridge_check_diff": check_diff,
        "rate_bridge_ordered_pp": rate_bridge_ordered_pp,
        "rate_bridge_net_pp": rate_bridge_net_pp,
        "sku_movers": movers,
    }


def analyze(payload):
    check_keys(
        payload,
        ("scope", "marketplace", "currency", "as_of", "granularity", "fee_basis", "periods"),
        ("thresholds",),
    )
    scope = label(payload["scope"])
    marketplace = label(payload["marketplace"])
    currency = label(payload["currency"])
    as_of = iso_day(payload["as_of"], "as_of")
    granularity = label(payload["granularity"])
    require(granularity in GRANULARITIES, f"unknown granularity: {granularity}")
    fee_basis = label(payload["fee_basis"])
    require(fee_basis in FEE_BASES, f"unknown fee_basis: {fee_basis}")
    thresholds = parse_thresholds(payload.get("thresholds"))
    tol = thresholds["fee_reconcile_tolerance"]

    raw_periods = payload["periods"]
    require(isinstance(raw_periods, list) and raw_periods, "expected non-empty periods list")

    issues = []
    periods_out = []
    seen_periods = set()
    prev_end = None
    all_rows = []
    period_rows = []
    any_ads_pending = False

    for raw_p in raw_periods:
        check_keys(
            raw_p,
            ("period", "start", "end", "is_partial", "ads_pending", "is_estimated",
             "returns_estimated", "cogs_rule", "rows"),
            ("fee_details", "inventory_end", "payout_bridge", "order_diagnostics"),
        )
        p_id = label(raw_p["period"])
        require(p_id not in seen_periods, f"duplicate period: {p_id}")
        seen_periods.add(p_id)
        start = iso_day(raw_p["start"], f"{p_id}.start")
        end = iso_day(raw_p["end"], f"{p_id}.end")
        require(start <= end <= as_of, f"invalid date bounds on {p_id}")
        if prev_end is not None:
            require(start > prev_end, f"periods must be chronological and non-overlapping at {p_id}")
        prev_end = end
        days = (end - start).days + 1

        is_partial = flag(raw_p["is_partial"], f"{p_id}.is_partial")
        ads_pending = flag(raw_p["ads_pending"], f"{p_id}.ads_pending")
        is_estimated = flag(raw_p["is_estimated"], f"{p_id}.is_estimated")
        returns_estimated = flag(raw_p["returns_estimated"], f"{p_id}.returns_estimated")
        cogs_rule = label(raw_p["cogs_rule"])
        require(cogs_rule in COGS_RULES, f"unknown cogs_rule: {cogs_rule}")
        any_ads_pending = any_ads_pending or ads_pending

        raw_rows = raw_p["rows"]
        require(isinstance(raw_rows, list) and raw_rows, f"expected non-empty rows in {p_id}")
        parsed_rows = [parse_row(r, p_id, ads_pending, tol, issues) for r in raw_rows]
        all_rows.extend(parsed_rows)
        period_rows.append(parsed_rows)

        store = aggregate_rows(parsed_rows, ads_pending)
        by_row_kind = {
            rk: aggregate_rows([r for r in parsed_rows if r["row_kind"] == rk], ads_pending)
            for rk in ROW_KINDS
        }
        fee_details = parse_fee_details(raw_p.get("fee_details"), p_id)
        fee_audit = summarize_fee_details(fee_details, parsed_rows, p_id, tol, issues)
        inv = parse_inventory(raw_p.get("inventory_end"), p_id, tol, issues)
        payouts = parse_payout_bridge(raw_p.get("payout_bridge"),
                                      store["net_proceeds"], store["net_profit"])
        orders = parse_order_diagnostics(raw_p.get("order_diagnostics"), store["net_profit"])
        parents, skus = summarize_products(parsed_rows, ads_pending, thresholds)

        periods_out.append(dict(
            period=p_id,
            start=start.isoformat(),
            end=end.isoformat(),
            days=days,
            is_partial=is_partial,
            ads_pending=store["ads_pending"],
            is_estimated=is_estimated or any(r["is_estimated"] for r in parsed_rows),
            returns_estimated=returns_estimated or any(r["returns_estimated"] for r in parsed_rows),
            cogs_rule=cogs_rule,
            store=store,
            by_row_kind=by_row_kind,
            anonymous_products=anonymous_products(parsed_rows, ads_pending),
            fee_audit=fee_audit,
            inventory_end=inv,
            payout_bridge=payouts,
            order_diagnostics=orders,
            by_parent=parents,
            by_sku=skus,
        ))

    combined_store = aggregate_rows(all_rows, any_ads_pending)
    combined_by_row_kind = {
        rk: aggregate_rows([r for r in all_rows if r["row_kind"] == rk], any_ads_pending)
        for rk in ROW_KINDS
    }
    bridge = (build_profit_bridge(periods_out[-2], periods_out[-1],
                                  period_rows[-2], period_rows[-1], tol, issues)
              if len(periods_out) >= 2 else None)

    latest = periods_out[-1]
    latest_skus = latest["by_sku"]
    unallocated = latest["by_row_kind"]["unallocated_ads"]["ads_spend_total"]
    account_overhead_dollars = (
        r4(latest["by_row_kind"]["no_product"]["total_fees"] + unallocated)
        if unallocated is not None and not latest["by_row_kind"]["no_product"]["ads_pending"] else None
    )

    alerts = {
        "ads_pending_periods": [p["period"] for p in periods_out if p["ads_pending"]],
        "partial_or_estimated_periods": [
            {"period": p["period"], "is_partial": p["is_partial"],
             "is_estimated": p["is_estimated"], "returns_estimated": p["returns_estimated"]}
            for p in periods_out
            if p["is_partial"] or p["is_estimated"] or p["returns_estimated"]
        ],
        "reconciliation_issues": issues,
        "missing_cogs": [
            {"row_id": s["row_id"], "title": s["title"], "cost_completeness": s["cost_completeness"],
             "units_ordered": s["units_ordered"], "ordered_sales": s["ordered_sales"],
             "net_proceeds": s["net_proceeds"]}
            for s in latest_skus if "missing_cogs" in s["flags"]
        ],
        "partial_component_cogs_count": sum(
            1 for s in latest_skus if "partial_component_cogs" in s["flags"]
        ),
        "partial_component_cogs_note": (
            "PARTIAL means 1 or 2 of vendor, shipping, and additional cost are set; "
            "recorded COGS is already deducted from net_profit."
        ),
        "negative_net_profit_skus": [
            {"row_id": s["row_id"], "title": s["title"], "net_profit": s["net_profit"],
             "orders_profit_after_returns": s["orders_profit_after_returns"]}
            for s in latest_skus if "negative_net_profit" in s["flags"]
        ],
        "return_drag_skus": [
            {"row_id": s["row_id"], "title": s["title"], "orders_profit": s["orders_profit"],
             "expected_returns": s["expected_returns"],
             "orders_profit_after_returns": s["orders_profit_after_returns"],
             "sales_refund_rate_pct": s["ratios_ordered_basis"]["sales_refund_rate_pct"],
             "flags": [f for f in s["flags"] if "return" in f or "refund" in f]}
            for s in latest_skus
            if "return_drag_erases_orders_profit" in s["flags"] or "high_sales_refund_rate" in s["flags"]
        ],
        "above_breakeven_acos_skus": [
            {"row_id": s["row_id"], "title": s["title"],
             "acos_pct": s["ratios_ordered_basis"]["acos_pct"],
             "breakeven_acos_pct": s["breakeven_acos_pct"]}
            for s in latest_skus
            if "acos_above_breakeven" in s["flags"]
        ],
        "above_target_acos_skus": [
            {"row_id": s["row_id"], "title": s["title"],
             "acos_pct": s["ratios_ordered_basis"]["acos_pct"],
             "target_acos_pct": s["target_acos_pct"]}
            for s in latest_skus if "acos_above_target" in s["flags"]
        ],
        "spend_with_no_attributed_sales_skus": [
            {"row_id": s["row_id"], "title": s["title"],
             "ads_spend_total": s["ads_spend_total"], "ads_sales_total": s["ads_sales_total"]}
            for s in latest_skus if "spend_with_no_attributed_sales" in s["flags"]
        ],
        "lumpy_non_order_fee_skus": [
            {"row_id": s["row_id"], "title": s["title"],
             "non_order_fees": s["non_order_fees"],
             "non_order_fee_share_pct": s["non_order_fee_share_pct"]}
            for s in latest_skus if "lumpy_non_order_fees" in s["flags"]
        ],
        "negative_organic_halo_skus": [
            {"row_id": s["row_id"], "title": s["title"],
             "ordered_sales": s["ordered_sales"], "ads_sales_total": s["ads_sales_total"],
             "organic_sales": s["organic_sales"]}
            for s in latest_skus if "negative_organic_ad_halo" in s["flags"]
        ],
        "losing_children_in_profitable_parents": [
            {"parent_key": p["parent_key"], "parent_net_profit": p["net_profit"],
             "losing_children": p["losing_children"]}
            for p in latest["by_parent"] if "losing_child_in_profitable_parent" in p["flags"]
        ],
        "account_overhead_latest": {
            "period": latest["period"],
            "no_product_fees": latest["by_row_kind"]["no_product"]["total_fees"],
            "unallocated_ads": latest["by_row_kind"]["unallocated_ads"]["ads_spend_total"],
            "total_account_overhead": account_overhead_dollars,
            "share_of_ordered_sales_pct": pct(account_overhead_dollars, latest["store"]["ordered_sales"]),
        },
        "inventory_warnings": [
            {"period": p["period"], "status": p["inventory_end"]["status"],
             "grand_total_uncosted": p["inventory_end"]["grand_total_uncosted"]}
            for p in periods_out
            if p["inventory_end"] is not None and p["inventory_end"]["status"] != "complete"
        ],
    }

    return dict(
        meta=dict(
            scope=scope,
            marketplace=marketplace,
            currency=currency,
            as_of=as_of.isoformat(),
            granularity=granularity,
            fee_basis=fee_basis,
            period_count=len(periods_out),
            thresholds=thresholds,
            ratio_denominators=dict(
                ordered_sales_basis=(
                    "share_of_ordered_sales, tacos_ordered_pct, orders_margin_pct, "
                    "orders_after_returns_margin_pct, sales_refund_rate_pct, "
                    "units_refund_rate_pct, avg_selling_price, organic_sales_pct"
                ),
                net_sales_basis=(
                    "net_profit_margin_pct, net_proceeds_margin_pct, net_fees_rate_pct, "
                    "net_tacos_pct, net_profit_per_unit, net_proceeds_per_unit"
                ),
            ),
        ),
        combined=dict(store=combined_store, by_row_kind=combined_by_row_kind,
                      anonymous_products=anonymous_products(all_rows, any_ads_pending)),
        periods=periods_out,
        profit_bridge=bridge,
        alerts=alerts,
    )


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
        sys.exit("invalid input: check JSON format, dates, numeric values and fields")
