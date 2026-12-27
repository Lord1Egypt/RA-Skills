#!/usr/bin/env python3
"""inventory-reorder: turn sales history and stock counts into a reorder plan.

Reads two CSV exports from a small product business:
  sales.csv: sku, date (YYYY-MM-DD), units sold that day
  stock.csv: sku, on_hand, unit_cost, supplier, lead_time_days,
             moq (optional, default 1), case_pack (optional, default 1)

and writes into the output directory:
  reorder-plan.md  - the human report: urgency counts, purchase list,
                     per-SKU detail, dead-stock and overstock cash
  reorder-plan.csv - the supplier-grouped purchase list

Formulas (standard inventory theory):
  velocity d = total units sold / days in the sales window
  safety stock SS = Z x sigma_daily x sqrt(lead time days)
    Z: 90% 1.28, 95% 1.65, 98% 2.05, 99% 2.33 (default service 95%)
    when the window is under 7 days, SS = (max daily - mean daily) x lead
    time, labelled ROUGH
  reorder point ROP = d x lead time + SS
  order quantity = d x (review cycle + lead time) - on hand + SS,
    rounded up to the case-pack multiple, at least the MOQ, never negative
  URGENT when days of supply <= lead time (the order cannot arrive before
    the shelf empties); ORDER NOW when on hand <= ROP; otherwise OK
  ABC by revenue: A = top 80% cumulative, B = next 15%, C = the rest
  DEAD: no sale in 90+ days with stock on hand (or never sold)
  OVERSTOCK: class C with over 90 days of supply
  NEW: first sale inside the last 7 days and only when the window is at
    least 7 days; judgment only, no computed order

Standard library only. No network. Input files are never written to.
The skill prepares the plan; it never places an order, contacts a
supplier, or changes a stock record.
"""

import argparse
import csv
import json
import math
import os
import sys
from datetime import date

VERSION = "0.1.0"

DEFAULT_CONFIG = {
    "service_level": 95,
    "review_cycle_days": 7,
    "dead_days": 90,
    "overstock_days": 90,
    "new_days": 7,
    "z_table": {"90": 1.28, "95": 1.65, "98": 2.05, "99": 2.33},
}

SALES_COLUMNS = ("sku", "date", "units")
STOCK_COLUMNS = ("sku", "on_hand", "unit_cost", "supplier", "lead_time_days")


class InputError(ValueError):
    """A problem with the user's input files or flags."""


def load_config(path):
    """Load a config JSON file, falling back to the built-in defaults."""
    config = dict(DEFAULT_CONFIG)
    config["z_table"] = dict(DEFAULT_CONFIG["z_table"])
    if path is None:
        return config
    try:
        with open(path, encoding="utf-8") as handle:
            raw = json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        raise InputError("cannot read config %s: %s" % (path, exc))
    if not isinstance(raw, dict):
        raise InputError("config %s must be a JSON object" % path)
    for key in ("service_level", "review_cycle_days", "dead_days",
                "overstock_days", "new_days"):
        if key in raw:
            value = raw[key]
            if not isinstance(value, int) or value < 1:
                raise InputError("config %s must be a positive integer" % key)
            config[key] = value
    if "z_table" in raw:
        if not isinstance(raw["z_table"], dict) or not raw["z_table"]:
            raise InputError("config z_table must be a non-empty object")
        table = {}
        for level, z_value in raw["z_table"].items():
            try:
                table[str(int(level))] = float(z_value)
            except (TypeError, ValueError):
                raise InputError("config z_table has a bad entry: %r" % level)
            if table[str(int(level))] <= 0:
                raise InputError("config z_table values must be positive")
        config["z_table"] = table
    if str(config["service_level"]) not in config["z_table"]:
        raise InputError("service level %s has no Z value in the z_table"
                         % config["service_level"])
    return config


def _read_rows(path, required):
    """Read a CSV file, checking the required columns exist."""
    try:
        handle = open(path, newline="", encoding="utf-8-sig")
    except OSError as exc:
        raise InputError("cannot open %s: %s" % (path, exc))
    with handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise InputError("%s is empty" % path)
        fields = [name.strip() for name in reader.fieldnames]
        missing = [col for col in required if col not in fields]
        if missing:
            raise InputError("%s is missing columns: %s"
                             % (path, ", ".join(missing)))
        rows = []
        for line_no, raw in enumerate(reader, start=2):
            row = {}
            for name in fields:
                value = raw.get(name)
                row[name] = value.strip() if isinstance(value, str) else value
            rows.append((line_no, row))
    if not rows:
        raise InputError("%s has no data rows" % path)
    return rows


def _int_field(value, path, line_no, column):
    try:
        number = int(str(value), 10)
    except (TypeError, ValueError):
        raise InputError("%s line %d: %s must be a whole number, got %r"
                         % (path, line_no, column, value))
    return number


def _float_field(value, path, line_no, column):
    try:
        number = float(str(value))
    except (TypeError, ValueError):
        raise InputError("%s line %d: %s must be a number, got %r"
                         % (path, line_no, column, value))
    return number


def read_sales(path):
    """Read sales history: {sku: {date: units}}, plus the window bounds."""
    sales = {}
    for line_no, row in _read_rows(path, SALES_COLUMNS):
        sku = row["sku"] or ""
        if not sku:
            raise InputError("%s line %d: sku is empty" % (path, line_no))
        try:
            day = date.fromisoformat(row["date"])
        except (TypeError, ValueError):
            raise InputError("%s line %d: date must be YYYY-MM-DD, got %r"
                             % (path, line_no, row["date"]))
        units = _int_field(row["units"], path, line_no, "units")
        if units < 0:
            raise InputError("%s line %d: units cannot be negative"
                             % (path, line_no))
        per_day = sales.setdefault(sku, {})
        per_day[day] = per_day.get(day, 0) + units
    all_dates = [day for per_day in sales.values() for day in per_day]
    return sales, min(all_dates), max(all_dates)


def read_stock(path):
    """Read current stock: {sku: dict of stock fields}."""
    stock = {}
    for line_no, row in _read_rows(path, STOCK_COLUMNS):
        sku = row["sku"] or ""
        if not sku:
            raise InputError("%s line %d: sku is empty" % (path, line_no))
        if sku in stock:
            raise InputError("%s line %d: sku %r appears twice"
                             % (path, line_no, sku))
        on_hand = _int_field(row["on_hand"], path, line_no, "on_hand")
        if on_hand < 0:
            raise InputError("%s line %d: on_hand cannot be negative"
                             % (path, line_no))
        unit_cost = _float_field(row["unit_cost"], path, line_no, "unit_cost")
        if unit_cost < 0:
            raise InputError("%s line %d: unit_cost cannot be negative"
                             % (path, line_no))
        lead = _int_field(row["lead_time_days"], path, line_no,
                          "lead_time_days")
        if lead < 1:
            raise InputError("%s line %d: lead_time_days must be at least 1"
                             % (path, line_no))
        moq = 1
        if row.get("moq") not in (None, ""):
            moq = _int_field(row["moq"], path, line_no, "moq")
            if moq < 1:
                raise InputError("%s line %d: moq must be at least 1"
                                 % (path, line_no))
        case_pack = 1
        if row.get("case_pack") not in (None, ""):
            case_pack = _int_field(row["case_pack"], path, line_no,
                                   "case_pack")
            if case_pack < 1:
                raise InputError("%s line %d: case_pack must be at least 1"
                                 % (path, line_no))
        supplier = row["supplier"] or "Unassigned"
        stock[sku] = {
            "on_hand": on_hand, "unit_cost": unit_cost,
            "supplier": supplier, "lead_time_days": lead,
            "moq": moq, "case_pack": case_pack,
        }
    return stock


def pstdev(values):
    """Population standard deviation of a list of numbers."""
    count = len(values)
    if count == 0:
        return 0.0
    mean = sum(values) / count
    return math.sqrt(sum((value - mean) ** 2 for value in values) / count)


def round_up_to_pack(quantity, case_pack):
    """Round a quantity up to a whole multiple of the case pack."""
    if quantity <= 0:
        return 0
    return int(math.ceil(quantity / case_pack)) * case_pack


def analyze(sales, window_start, window_end, stock, config):
    """Compute the reorder plan. Returns (records, warnings, summary)."""
    window_days = (window_end - window_start).days + 1
    z_value = config["z_table"][str(config["service_level"])]
    records = {}
    warnings = []

    # Revenue per SKU, for the ABC classes.
    revenue = {}
    for sku, per_day in sales.items():
        if sku in stock:
            revenue[sku] = sum(per_day.values()) * stock[sku]["unit_cost"]
    ranked = sorted(revenue.items(), key=lambda item: (-item[1], item[0]))
    total_revenue = sum(revenue.values())
    running = 0.0
    abc = {}
    for sku, amount in ranked:
        # Class by the cumulative share BEFORE this SKU: the SKU that
        # crosses 80% belongs to the A group, not the B group. A single
        # SKU that is 99% of revenue is an A item, never a C item.
        share_before = running / total_revenue if total_revenue > 0 else 0.0
        if share_before < 0.80:
            abc[sku] = "A"
        elif share_before < 0.95:
            abc[sku] = "B"
        else:
            abc[sku] = "C"
        running += amount

    for sku, item in stock.items():
        per_day = sales.get(sku, {})
        daily = []
        day = window_start
        while day <= window_end:
            daily.append(per_day.get(day, 0))
            day = date.fromordinal(day.toordinal() + 1)
        total_units = sum(daily)
        velocity = total_units / window_days
        sigma = pstdev(daily)
        max_daily = max(daily) if daily else 0
        first_sale = min(per_day) if per_day else None
        last_sale = max(per_day) if per_day else None
        lead = item["lead_time_days"]

        if first_sale is not None and window_days >= config["new_days"] \
                and (window_end - first_sale).days < config["new_days"]:
            status = "NEW"
            safety_stock = 0.0
            rough = False
        elif last_sale is None or \
                (window_end - last_sale).days >= config["dead_days"]:
            status = "DEAD"
            safety_stock = 0.0
            rough = False
        else:
            if window_days >= 7:
                safety_stock = z_value * sigma * math.sqrt(lead)
                rough = False
            else:
                safety_stock = (max_daily - velocity) * lead
                rough = True
            reorder_point = velocity * lead + safety_stock
            days_supply = item["on_hand"] / velocity if velocity > 0 \
                else float("inf")
            if days_supply <= lead:
                status = "URGENT"
            elif item["on_hand"] <= reorder_point:
                status = "ORDER NOW"
            else:
                status = "OK"

        if status in ("URGENT", "ORDER NOW"):
            raw_qty = (velocity * (config["review_cycle_days"] + lead)
                       - item["on_hand"] + safety_stock)
            quantity = round_up_to_pack(raw_qty, item["case_pack"])
            if quantity < item["moq"]:
                quantity = round_up_to_pack(item["moq"], item["case_pack"])
        else:
            quantity = 0
            reorder_point = None
            days_supply = None

        if status not in ("NEW", "DEAD"):
            reorder_point = velocity * lead + safety_stock
            days_supply = item["on_hand"] / velocity if velocity > 0 \
                else float("inf")
        days_since_sale = (window_end - last_sale).days \
            if last_sale is not None else None
        overstock = bool(
            status == "OK" and abc.get(sku) == "C"
            and days_supply is not None
            and days_supply > config["overstock_days"])
        cash_tied = item["on_hand"] * item["unit_cost"] \
            if status == "DEAD" or overstock else 0.0

        records[sku] = {
            "sku": sku, "supplier": item["supplier"],
            "on_hand": item["on_hand"], "unit_cost": item["unit_cost"],
            "lead_time_days": lead, "moq": item["moq"],
            "case_pack": item["case_pack"],
            "velocity": velocity, "sigma": sigma,
            "max_daily": max_daily, "total_units": total_units,
            "safety_stock": safety_stock, "rough_safety": rough,
            "reorder_point": reorder_point,
            "days_supply": days_supply,
            "order_qty": quantity,
            "line_cost": quantity * item["unit_cost"],
            "status": status, "abc": abc.get(sku, "-"),
            "days_since_sale": days_since_sale,
            "overstock": overstock, "cash_tied": cash_tied,
        }

    for sku in sales:
        if sku not in stock:
            warnings.append("sales mention %s but it has no stock row, "
                            "so it was skipped" % sku)

    order_rows = [rec for rec in records.values()
                  if rec["status"] in ("URGENT", "ORDER NOW")
                  and rec["order_qty"] > 0]
    order_rows.sort(key=lambda rec: (rec["supplier"], rec["status"] != "URGENT",
                                     rec["sku"]))
    summary = {
        "window_start": window_start.isoformat(),
        "window_end": window_end.isoformat(),
        "window_days": window_days,
        "sku_count": len(records),
        "urgent": sum(1 for rec in records.values()
                      if rec["status"] == "URGENT"),
        "order_now": sum(1 for rec in records.values()
                         if rec["status"] == "ORDER NOW"),
        "ok": sum(1 for rec in records.values()
                  if rec["status"] == "OK"),
        "dead": sum(1 for rec in records.values()
                    if rec["status"] == "DEAD"),
        "new": sum(1 for rec in records.values()
                   if rec["status"] == "NEW"),
        "overstock": sum(1 for rec in records.values()
                         if rec["overstock"]),
        "order_cost": sum(rec["line_cost"] for rec in order_rows),
        "dead_cash": sum(rec["cash_tied"] for rec in records.values()
                         if rec["status"] == "DEAD"),
        "overstock_cash": sum(rec["cash_tied"] for rec in records.values()
                              if rec["overstock"]),
    }
    return records, warnings, summary, order_rows


def _money(value):
    return "%.2f" % value


def _days(value):
    if value is None:
        return "-"
    if math.isinf(value):
        return "never"
    return "%.1f" % value


def render_markdown(records, warnings, summary, order_rows, config):
    """Render the human report."""
    lines = []
    lines.append("# Reorder plan")
    lines.append("")
    lines.append("Sales window %s to %s (%d days), %d SKUs in stock. "
                 "Service level %d%%, review cycle %d days, dead after %d "
                 "days with no sale."
                 % (summary["window_start"], summary["window_end"],
                    summary["window_days"], summary["sku_count"],
                    config["service_level"], config["review_cycle_days"],
                    config["dead_days"]))
    lines.append("")
    lines.append("## Verdict")
    lines.append("")
    lines.append("URGENT %d, ORDER NOW %d, OK %d, DEAD %d, NEW %d, "
                 "overstock %d. Order total %s. Cash tied up in dead stock "
                 "%s, in overstock %s."
                 % (summary["urgent"], summary["order_now"], summary["ok"],
                    summary["dead"], summary["new"], summary["overstock"],
                    _money(summary["order_cost"]),
                    _money(summary["dead_cash"]),
                    _money(summary["overstock_cash"])))
    lines.append("")
    lines.append("## Purchase list")
    lines.append("")
    if order_rows:
        lines.append("| Supplier | SKU | Qty | Unit cost | Line cost | "
                     "Urgency | Days of supply |")
        lines.append("|---|---|---|---|---|---|---|")
        for rec in order_rows:
            lines.append("| %s | %s | %d | %s | %s | %s | %s |"
                         % (rec["supplier"], rec["sku"], rec["order_qty"],
                            _money(rec["unit_cost"]), _money(rec["line_cost"]),
                            rec["status"], _days(rec["days_supply"])))
    else:
        lines.append("Nothing to order this cycle.")
    lines.append("")
    lines.append("## Per-SKU detail")
    lines.append("")
    lines.append("| SKU | Class | Velocity/day | Sigma | Lead | Safety stock "
                 "| Reorder point | On hand | Days of supply | Qty | Status |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|---|")
    for sku in sorted(records):
        rec = records[sku]
        safety = _money(rec["safety_stock"])
        if rec["rough_safety"]:
            safety += " (rough)"
        lines.append("| %s | %s | %.2f | %.2f | %d | %s | %s | %d | %s | %d "
                     "| %s |"
                     % (sku, rec["abc"], rec["velocity"], rec["sigma"],
                        rec["lead_time_days"], safety,
                        _money(rec["reorder_point"])
                        if rec["reorder_point"] is not None else "-",
                        rec["on_hand"], _days(rec["days_supply"]),
                        rec["order_qty"], rec["status"]))
    lines.append("")
    dead = [rec for rec in records.values() if rec["status"] == "DEAD"]
    lines.append("## Dead stock")
    lines.append("")
    if dead:
        lines.append("| SKU | On hand | Unit cost | Cash tied up | Days "
                     "since last sale | Exit |")
        lines.append("|---|---|---|---|---|---|")
        for rec in sorted(dead, key=lambda item: -item["cash_tied"]):
            since = ("never sold" if rec["days_since_sale"] is None
                     else str(rec["days_since_sale"]))
            lines.append("| %s | %d | %s | %s | %s | bundle with a winner, "
                         "discount, donate, or return to supplier |"
                         % (rec["sku"], rec["on_hand"],
                            _money(rec["unit_cost"]),
                            _money(rec["cash_tied"]), since))
    else:
        lines.append("No dead stock.")
    lines.append("")
    over = [rec for rec in records.values() if rec["overstock"]]
    lines.append("## Overstock")
    lines.append("")
    if over:
        lines.append("| SKU | On hand | Days of supply | Cash tied up |")
        lines.append("|---|---|---|---|")
        for rec in sorted(over, key=lambda item: -item["cash_tied"]):
            lines.append("| %s | %d | %s | %s |"
                         % (rec["sku"], rec["on_hand"],
                            _days(rec["days_supply"]),
                            _money(rec["cash_tied"])))
    else:
        lines.append("No overstock.")
    lines.append("")
    new = [rec for rec in records.values() if rec["status"] == "NEW"]
    lines.append("## New SKUs (judgment only)")
    lines.append("")
    if new:
        lines.append("These started selling inside the last %d days, so the "
                     "numbers are too thin to compute an order. Decide by "
                     "judgment; the plan orders nothing for them."
                     % config["new_days"])
        lines.append("")
        lines.append("| SKU | On hand | Units sold |")
        lines.append("|---|---|---|")
        for rec in sorted(new, key=lambda item: item["sku"]):
            lines.append("| %s | %d | %d |"
                         % (rec["sku"], rec["on_hand"], rec["total_units"]))
    else:
        lines.append("No new SKUs.")
    lines.append("")
    if warnings:
        lines.append("## Warnings")
        lines.append("")
        for warning in warnings:
            lines.append("- %s" % warning)
        lines.append("")
    lines.append("## Method and limits")
    lines.append("")
    lines.append("Reorder point = velocity x lead time + safety stock. "
                 "Safety stock = Z x daily standard deviation x square root "
                 "of lead time (Z %s at %d%% service). With under 7 days of "
                 "history the safety stock is (max daily - mean daily) x "
                 "lead time, labelled rough. Order quantity covers the "
                 "review cycle plus lead time, minus on hand, plus safety "
                 "stock, rounded up to the case pack and at least the MOQ."
                 % (config["z_table"][str(config["service_level"])],
                    config["service_level"]))
    lines.append("")
    lines.append("Limits: velocity comes from sales alone, so a stockout "
                 "inside the window makes velocity read low; the plan does "
                 "not invent a correction. Lead time is one number per SKU. "
                 "No seasonality model in this version. The skill prepares "
                 "the plan; a human places the order.")
    lines.append("")
    return "\n".join(lines)


def write_purchase_csv(path, order_rows):
    """Write the supplier-grouped purchase list."""
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["supplier", "sku", "order_qty", "unit_cost",
                         "line_cost", "urgency", "days_of_supply"])
        for rec in order_rows:
            writer.writerow([
                rec["supplier"], rec["sku"], rec["order_qty"],
                _money(rec["unit_cost"]), _money(rec["line_cost"]),
                rec["status"], _days(rec["days_supply"]),
            ])


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Build a reorder plan from sales history and stock.")
    parser.add_argument("--sales", required=True,
                        help="sales history CSV (sku, date, units)")
    parser.add_argument("--stock", required=True,
                        help="current stock CSV (sku, on_hand, unit_cost, "
                        "supplier, lead_time_days, moq, case_pack)")
    parser.add_argument("--out-dir", default=".",
                        help="directory for reorder-plan.md and "
                        "reorder-plan.csv (default: current directory)")
    parser.add_argument("--config", default=None,
                        help="config JSON (defaults built in)")
    parser.add_argument("--service", type=int, default=None,
                        help="service level percent: 90, 95, 98 or 99 "
                        "(default: from config, 95)")
    parser.add_argument("--review-cycle", type=int, default=None,
                        help="review cycle days (default: from config, 7)")
    parser.add_argument("--dead-days", type=int, default=None,
                        help="days with no sale before a SKU is DEAD "
                        "(default: from config, 90)")
    parser.add_argument("--overstock-days", type=int, default=None,
                        help="days of supply above which a class C SKU is "
                        "overstock (default: from config, 90)")
    parser.add_argument("--version", action="version",
                        version="inventory-reorder " + VERSION)
    args = parser.parse_args(argv)

    try:
        config = load_config(args.config)
        if args.service is not None:
            if args.service < 1 or args.service > 99:
                raise InputError("--service must be between 1 and 99")
            if str(args.service) not in config["z_table"]:
                raise InputError("--service %d has no Z value in the "
                                 "z_table" % args.service)
            config["service_level"] = args.service
        if args.review_cycle is not None:
            if args.review_cycle < 1:
                raise InputError("--review-cycle must be at least 1")
            config["review_cycle_days"] = args.review_cycle
        if args.dead_days is not None:
            if args.dead_days < 1:
                raise InputError("--dead-days must be at least 1")
            config["dead_days"] = args.dead_days
        if args.overstock_days is not None:
            if args.overstock_days < 1:
                raise InputError("--overstock-days must be at least 1")
            config["overstock_days"] = args.overstock_days
        sales, window_start, window_end = read_sales(args.sales)
        stock = read_stock(args.stock)
        records, warnings, summary, order_rows = analyze(
            sales, window_start, window_end, stock, config)
        markdown = render_markdown(records, warnings, summary, order_rows,
                                   config)
    except InputError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2

    try:
        os.makedirs(args.out_dir, exist_ok=True)
        md_path = os.path.join(args.out_dir, "reorder-plan.md")
        csv_path = os.path.join(args.out_dir, "reorder-plan.csv")
        with open(md_path, "w", encoding="utf-8") as handle:
            handle.write(markdown)
        write_purchase_csv(csv_path, order_rows)
    except OSError as exc:
        print("error: cannot write outputs: %s" % exc, file=sys.stderr)
        return 2

    print("Plan ready: %d URGENT, %d ORDER NOW, %d OK, %d DEAD, %d NEW. "
          "Order total %s. Wrote %s and %s."
          % (summary["urgent"], summary["order_now"], summary["ok"],
             summary["dead"], summary["new"], _money(summary["order_cost"]),
             md_path, csv_path))
    return 0


if __name__ == "__main__":
    sys.exit(main())
