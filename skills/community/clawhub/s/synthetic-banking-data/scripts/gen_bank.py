#!/usr/bin/env python3
"""Generate a synthetic retail bank: customers, accounts and labelled transactions.

    python gen_bank.py --customers 2000 --days 90 --fraud-rate 0.02 --out bank/ [--calibrate sample.csv]

Six fraud typologies are injected with labels (is_fraud, fraud_type, fraud_case_id):
card_testing, card_not_present, account_takeover, money_mule, bust_out, atm_cashout.
--calibrate learns category mix, amount distributions, hour-of-day and activity rate from a real
transaction sample (aggregates only; no rows are copied): CSV, TSV or semicolon text, Excel, Parquet or JSON,
signed or debit/credit amounts in any common style. Needs numpy and pandas.
"""
from __future__ import annotations

import argparse, json, os, time
import numpy as np
import pandas as pd

# category: (log-mean amount, log-sd, direction, channel weights {channel: w}, hour profile)
DAY, EVE, WORK, ANY = "day", "evening", "work", "any"
CATS = {
    "groceries": (3.6, 0.6, "debit", {"card_present": .85, "ecommerce": .15}, DAY),
    "restaurants": (3.2, 0.6, "debit", {"card_present": .8, "ecommerce": .2}, EVE),
    "fuel": (3.8, 0.35, "debit", {"card_present": 1}, DAY),
    "online_retail": (3.9, 0.9, "debit", {"ecommerce": 1}, ANY),
    "electronics": (5.2, 0.8, "debit", {"card_present": .4, "ecommerce": .6}, DAY),
    "travel": (5.6, 0.9, "debit", {"ecommerce": .8, "card_present": .2}, ANY),
    "entertainment": (3.4, 0.7, "debit", {"card_present": .5, "ecommerce": .5}, EVE),
    "healthcare": (4.2, 0.8, "debit", {"card_present": .9, "ecommerce": .1}, WORK),
    "utilities": (4.6, 0.4, "debit", {"ach": 1}, WORK),
    "atm_withdrawal": (4.5, 0.6, "debit", {"atm": 1}, DAY),
    "p2p_out": (3.9, 0.9, "debit", {"p2p": 1}, ANY),
    "p2p_in": (3.9, 0.9, "credit", {"p2p": 1}, ANY),
    "gift_cards": (4.0, 0.6, "debit", {"card_present": .5, "ecommerce": .5}, DAY),
    "transfer_out": (6.4, 1.0, "debit", {"ach": .7, "wire": .3}, WORK),
    "transfer_in": (6.2, 1.0, "credit", {"ach": .7, "wire": .3}, WORK),
    "cash_advance": (5.3, 0.5, "debit", {"atm": 1}, DAY),
}
# every segment also does these sometimes, so fraud categories also occur in normal traffic
COMMON = {"gift_cards": .3, "transfer_out": .25, "transfer_in": .15, "cash_advance": .04}
ROUND20 = {"atm_withdrawal", "cash_advance"}
RECURRING = {"salary", "rent_mortgage", "subscription"}
HOURS = {DAY: np.r_[[.2] * 7, [1] * 3, [1.5] * 9, [1] * 3, [.4] * 2], EVE: np.r_[[.1] * 7, [.3] * 4, [1] * 3, [.6] * 3, [2] * 5, [.5] * 2],
         WORK: np.r_[[.05] * 8, [2] * 9, [.2] * 7], ANY: np.r_[[.3] * 7, [1] * 17]}
SEGMENTS = {  # share, age (mu, sd, lo, hi), monthly income log-mean/sd, tx/day, has card, category weights
    "student": (.15, (21, 2, 18, 27), (7.2, .4), 2.2, .5, {"groceries": 3, "restaurants": 4, "online_retail": 3, "entertainment": 3, "p2p_out": 3, "p2p_in": 2, "fuel": 1, "atm_withdrawal": 1}),
    "salaried": (.45, (38, 9, 23, 65), (8.3, .4), 2.6, .8, {"groceries": 5, "restaurants": 3, "fuel": 3, "online_retail": 3, "electronics": .4, "travel": .4, "entertainment": 2, "healthcare": .8, "utilities": .3, "atm_withdrawal": 1, "p2p_out": 1, "p2p_in": .5}),
    "self_employed": (.15, (44, 10, 25, 70), (8.4, .7), 3.0, .85, {"groceries": 4, "restaurants": 3, "fuel": 4, "online_retail": 3, "electronics": .7, "travel": .8, "entertainment": 1.5, "healthcare": .8, "utilities": .4, "p2p_out": 2, "p2p_in": 2}),
    "retiree": (.2, (71, 6, 62, 92), (7.8, .4), 1.6, .6, {"groceries": 6, "restaurants": 2, "fuel": 2, "online_retail": 1, "travel": .5, "healthcare": 2.5, "utilities": .4, "atm_withdrawal": 2, "p2p_out": .5}),
    "affluent": (.05, (52, 10, 30, 80), (9.4, .5), 3.4, .95, {"groceries": 4, "restaurants": 5, "fuel": 2, "online_retail": 4, "electronics": 1, "travel": 2, "entertainment": 3, "healthcare": 1, "utilities": .4, "p2p_out": 1}),
}
TYPOLOGIES = {"card_testing": .25, "card_not_present": .25, "account_takeover": .15, "money_mule": .15, "bust_out": .1, "atm_cashout": .1}


SYN = {"amount": "amount|transaction amount|transaction_amount|amt|value|betrag|montant|importe|importo|bedrag",
       "category": "category|merchant category|merchant_category|mcc description|spend category|kategorie|categorie|categoria",
       "timestamp": "timestamp|datetime|transaction date|transaction_date|date|posted|posted_at|created_at|booking date|buchungstag|fecha",
       "customer_id": "customer_id|customer id|customer|client_id|cust_id|account_id", "channel": "channel|payment method|payment_method|entry_mode",
       "direction": "direction|dr/cr|cr/dr|debit/credit|indicator", "debit": "debit|money out|paid out|withdrawal", "credit": "credit|money in|paid in|deposit"}
DIRS = {"debit": "debit", "dr": "debit", "d": "debit", "out": "debit", "withdrawal": "debit", "-": "debit", "soll": "debit",
        "credit": "credit", "cr": "credit", "c": "credit", "in": "credit", "deposit": "credit", "+": "credit", "haben": "credit"}


def money(x):
    if isinstance(x, (int, float)) or x is None:
        return x
    t = str(x).strip().replace("\u2212", "-")
    neg = t.startswith(("-", "(")) or t.endswith("-") or t.upper().endswith(("DR", " D"))
    t = "".join(c for c in t if c.isdigit() or c in ".,")
    if "," in t and t.rfind(",") > t.rfind(".") and len(t) - t.rfind(",") <= 3:
        t = t.replace(".", "").replace(",", ".")
    t = t.replace(",", "")
    return (-float(t) if neg else float(t)) if t.strip(".") else np.nan


def load_sample(path):
    ext = os.path.splitext(path)[1].lower()
    if ext in (".xlsx", ".xls"):
        df = pd.read_excel(path, dtype=str)
    elif ext == ".parquet":
        df = pd.read_parquet(path)
    elif ext in (".json", ".jsonl", ".ndjson"):
        df = pd.read_json(path, lines=ext != ".json", dtype=False)
    else:
        for enc in ("utf-8-sig", "cp1252"):
            try:
                df = pd.read_csv(path, sep=None, engine="python", dtype=str, encoding=enc); break
            except UnicodeDecodeError:
                pass
    low = {c: c.lower().strip() for c in df.columns}
    ren, used = {}, set()
    for k, names in SYN.items():
        hit = next((c for n in names.split("|") for c in df.columns if low[c] == n and c not in used), None)
        if hit is not None:
            ren[hit] = k; used.add(hit)
    df = df.rename(columns=ren)
    for c in ("amount", "debit", "credit"):
        if c in df:
            df[c] = df[c].map(money).astype(float)
    if "amount" not in df and {"debit", "credit"} <= set(df.columns):
        df["amount"] = df["credit"].fillna(0).abs() - df["debit"].fillna(0).abs()
    if "direction" in df:
        d = df["direction"].astype(str).str.strip().str.lower().map(DIRS)
        df["direction"] = d.fillna(pd.Series(np.where(df["amount"] < 0, "debit", "credit"), index=df.index)) if "amount" in df else d
    if "category" in df:
        df["category"] = df["category"].astype(str).str.strip().str.lower().str.replace(r"[\s/&-]+", "_", regex=True)
    return df


def calibrate(path):
    df = load_sample(path)
    need = {"amount", "category"}
    if not need <= set(df.columns):
        raise SystemExit(f"--calibrate needs columns {need}; found {list(df.columns)}")
    df = df[(df["amount"].abs() > 0) & ~df["category"].isin(RECURRING)]  # scheduled rows are generated separately
    learned, mix = {}, df["category"].value_counts(normalize=True)
    hours = pd.to_datetime(df["timestamp"], errors="coerce").dt.hour if "timestamp" in df else None
    for cat, g in df.groupby("category"):
        if len(g) < 20:
            continue
        la = np.log(g["amount"].abs())
        dirn = ("credit" if (g["amount"] > 0).mean() > .5 else "debit") if "direction" not in g else g["direction"].mode()[0]
        base = CATS.get(cat, (0, 0, dirn, {"card_present": 1}, ANY))
        ch = g["channel"].value_counts(normalize=True).to_dict() if "channel" in g else base[3]
        h = HOURS[base[4]]
        if hours is not None:
            hc = hours.loc[g.index].dropna().astype(int).value_counts().reindex(range(24), fill_value=0).values + .5
            h = hc
        learned[cat] = (float(la.mean()), float(max(la.std(), .05)), dirn, ch, h)
    rate = None
    if {"customer_id", "timestamp"} <= set(df.columns):
        t = pd.to_datetime(df["timestamp"], errors="coerce")
        span = max((t.max() - t.min()).days, 1)
        rate = float(len(df) / df["customer_id"].nunique() / span)
    summary = {"rows": int(len(df)), "categories": len(learned), "tx_per_customer_day": rate}
    return learned, {k: float(v) for k, v in mix.items() if k in learned}, rate, summary


def merchant(rng, cat, unfamiliar=False):
    k = int(rng.integers(400, 10000)) if unfamiliar or rng.random() < .03 else int(rng.zipf(1.6)) % 400
    return f"M{cat[:3].upper()}{k:04d}"


def pick(rng, weights, n=None):
    k = list(weights); p = np.array([weights[x] for x in k], float); p /= p.sum()
    return rng.choice(k, size=n, p=p)


def gen(args):
    rng = np.random.default_rng(args.seed)
    cats = {k: (v[0], v[1], v[2], v[3], HOURS[v[4]]) for k, v in CATS.items()}
    cal_mix, cal_rate, cal_summary = None, None, None
    if args.calibrate:
        learned, cal_mix, cal_rate, cal_summary = calibrate(args.calibrate)
        cats.update(learned)
    start = pd.Timestamp(args.start); days = args.days
    home = args.country
    seg_names = list(SEGMENTS)
    seg = rng.choice(seg_names, args.customers, p=[SEGMENTS[s][0] for s in seg_names])
    cust, accts, rows = [], [], []
    for i, s in enumerate(seg):
        _, (am, asd, lo, hi), (im, isd), tpd, card_p, mix = SEGMENTS[s]
        cid = f"C{i + 1:06d}"
        income = float(np.exp(rng.normal(im, isd)))
        age = int(np.clip(rng.normal(am, asd), lo, hi))
        score = int(np.clip(560 + 60 * (np.log(income) - 7.5) + 1.2 * (age - 18) + rng.normal(0, 45), 300, 850))
        opened = start - pd.Timedelta(days=int(rng.integers(60, 3650)))
        cust.append({"customer_id": cid, "segment": s, "age": age, "monthly_income": round(income, 2), "credit_score": score,
                     "home_country": home, "customer_since": opened.date().isoformat()})
        chk = f"A{i + 1:06d}01"
        accts.append({"account_id": chk, "customer_id": cid, "type": "checking", "opened": opened.date().isoformat(), "credit_limit": None})
        card = None
        if rng.random() < card_p:
            card = f"A{i + 1:06d}02"
            limit = float(round(min(max(income * rng.uniform(.8, 2.5), 500), 50000), -2))
            accts.append({"account_id": card, "customer_id": cid, "type": "credit_card", "opened": opened.date().isoformat(), "credit_limit": limit})
        dev = f"D{i + 1:06d}{int(rng.integers(1, 3))}"
        m = cal_mix if cal_mix else {**mix, **COMMON}
        m = {k: v * rng.gamma(4, .25) for k, v in m.items() if k in cats}
        dev2, dev2_from = (f"D{i + 1:06d}9", int(rng.integers(0, days))) if rng.random() < .05 else (None, days)
        rate = (cal_rate or tpd) * rng.gamma(4, .25)
        n = rng.poisson(rate * days)
        cs = pick(rng, m, n)
        f_inc = (income / 4000) ** .3
        for c in cs:
            mu, sd, dirn, chans, h = cats[c]
            day = int(rng.integers(0, days)); hr = int(rng.choice(24, p=h / h.sum()))
            ts = start + pd.Timedelta(days=day, hours=hr, minutes=int(rng.integers(0, 60)), seconds=int(rng.integers(0, 60)))
            ch = pick(rng, chans)
            acct = card if card and ch in ("card_present", "ecommerce") and rng.random() < .6 else chk
            abroad = (c == "travel" and rng.random() < .3) or rng.random() < .005
            amt = float(np.exp(rng.normal(mu, sd)) * (f_inc if dirn == "debit" else 1))
            amt = max(20.0, round(amt / 20) * 20) if c in ROUND20 else round(amt, 2)
            d_ = dev2 if dev2 and day >= dev2_from and rng.random() < .5 else dev
            ip = "XX" if (abroad and rng.random() < .5) or (ch in ("ecommerce", "p2p") and rng.random() < .004) else home
            cp = f"P{int(rng.integers(0, 10**6)):06d}" if ch in ("p2p", "wire") or c.startswith("transfer") else ""
            rows.append((acct, cid, ts, amt, dirn, c, ch, merchant(rng, c) if ch in ("card_present", "ecommerce", "atm") else "",
                         "XX" if abroad else home, d_ if ch in ("ecommerce", "p2p") else "", ip, cp, 0, "", ""))
        for k in range(int(np.ceil(days / 30))):  # recurring: pay, rent, subscriptions
            base = start + pd.Timedelta(days=30 * k)
            if s != "student" or rng.random() < .4:
                pay = income if s != "student" else income * .5
                rows.append((chk, cid, base + pd.Timedelta(days=int(rng.integers(0, 3)), hours=6), round(pay, 2), "credit", "salary", "ach", "", home, "", home, "EMPLOYER", 0, "", ""))
            rows.append((chk, cid, base + pd.Timedelta(days=int(rng.integers(0, 5)), hours=9), round(income * rng.uniform(.25, .35), 2), "debit", "rent_mortgage", "ach", "", home, "", home, "LANDLORD", 0, "", ""))
            for j in range(int(rng.integers(1, 4))):
                rows.append((card or chk, cid, base + pd.Timedelta(days=5 + 7 * j, hours=3), float(round(rng.choice([4.99, 9.99, 12.99, 15.49, 19.99]), 2)), "debit", "subscription", "ecommerce", f"MSUB{j:04d}", home, dev, home, "", 0, "", ""))
    fraud_cases = inject(rng, rows, cust, accts, start, days, args.fraud_rate, home)
    cols = ["account_id", "customer_id", "timestamp", "amount", "direction", "category", "channel", "merchant_id", "merchant_country",
            "device_id", "ip_country", "counterparty_id", "is_fraud", "fraud_type", "fraud_case_id"]
    tx = pd.DataFrame(rows, columns=cols)
    tx["timestamp"] = pd.to_datetime(tx["timestamp"]).dt.floor("s")
    tx = tx.sort_values("timestamp", kind="stable").reset_index(drop=True)
    tx = tx[(tx["timestamp"] >= start) & (tx["timestamp"] < start + pd.Timedelta(days=days))]
    tx.insert(0, "transaction_id", [f"T{k + 1:09d}" for k in range(len(tx))])
    return pd.DataFrame(cust), pd.DataFrame(accts), tx, fraud_cases, cal_summary


def inject(rng, rows, cust, accts, start, days, rate, home):
    card_of = {a["customer_id"]: a["account_id"] for a in accts if a["type"] == "credit_card"}
    chk_of = {a["customer_id"]: a["account_id"] for a in accts if a["type"] == "checking"}
    lim = {a["account_id"]: a["credit_limit"] for a in accts if a["type"] == "credit_card"}
    n = int(round(rate * len(cust)))
    victims = rng.choice(len(cust), size=n, replace=False) if n else []
    cases = []
    for k, vi in enumerate(victims):
        c = cust[vi]; cid = c["customer_id"]; case = f"F{k + 1:05d}"
        typ = pick(rng, TYPOLOGIES)
        if typ in ("card_testing", "card_not_present", "bust_out") and cid not in card_of:
            typ = "account_takeover"
        t0 = start + pd.Timedelta(days=int(rng.integers(5, max(days - 3, 6))), hours=int(rng.integers(0, 24)))
        add = lambda acct, ts, amt, d, cat, ch, merch="", mc=home, dev="", ip=home, cp="": rows.append(
            (acct, cid, ts, round(float(amt), 2), d, cat, ch, merch, mc, dev, ip, cp, 1, typ, case))
        if typ == "card_testing":
            fdev, m = f"D{int(rng.integers(0, 10**6)):06d}{int(rng.integers(1, 9))}", int(rng.integers(5, 21))
            for j in range(m):
                add(card_of[cid], t0 + pd.Timedelta(minutes=j * float(rng.uniform(.3, 3))), rng.uniform(.5, 5), "debit", "online_retail", "ecommerce", merchant(rng, "online_retail", rng.random() < .7), "XX", fdev, "XX")
            add(card_of[cid], t0 + pd.Timedelta(minutes=m * 2 + 20), rng.uniform(400, 1500), "debit", "electronics", "ecommerce", merchant(rng, "electronics", True), "XX", fdev, "XX")
        elif typ == "card_not_present":
            fdev = f"D{int(rng.integers(0, 10**6)):06d}{int(rng.integers(1, 9))}"
            for j in range(int(rng.integers(2, 6))):
                cat = rng.choice(["electronics", "online_retail", "gift_cards"])
                add(card_of[cid], t0 + pd.Timedelta(hours=j * float(rng.uniform(.2, 5))), np.exp(rng.normal(6.2, .5)), "debit", cat, "ecommerce", merchant(rng, str(cat), rng.random() < .6), "XX", fdev, "XX")
        elif typ == "account_takeover":
            fdev = f"D{int(rng.integers(0, 10**6)):06d}{int(rng.integers(1, 9))}"
            add(chk_of[cid], t0, 1.0, "debit", "p2p_out", "p2p", "", home, fdev, "XX", f"P{int(rng.integers(0, 10**6)):06d}")
            for j in range(int(rng.integers(2, 5))):
                add(chk_of[cid], t0 + pd.Timedelta(minutes=10 + j * float(rng.uniform(5, 40))), c["monthly_income"] * rng.uniform(.3, .8), "debit", "transfer_out", "wire", "", home, fdev, "XX", f"P{int(rng.integers(0, 10**6)):06d}")
        elif typ == "money_mule":
            total = 0.0
            for j in range(int(rng.integers(4, 12))):
                amt = rng.uniform(400, 3000); total += amt
                add(chk_of[cid], t0 + pd.Timedelta(hours=j * float(rng.uniform(1, 8))), amt, "credit", "transfer_in", "p2p", cp=f"P{int(rng.integers(0, 10**6)):06d}")
            add(chk_of[cid], t0 + pd.Timedelta(hours=60), total * rng.uniform(.85, .97), "debit", "transfer_out", "wire", ip="XX", cp=f"P{int(rng.integers(0, 10**6)):06d}")
        elif typ == "bust_out":
            spent, L = 0.0, lim[card_of[cid]]
            for j in range(40):
                if spent > L * 1.05:
                    break
                amt = min(L * rng.uniform(.05, .2), L * 1.1 - spent); spent += amt
                cat = str(rng.choice(["electronics", "gift_cards", "cash_advance"]))
                add(card_of[cid], t0 + pd.Timedelta(hours=j * float(rng.uniform(2, 12))), round(amt / 20) * 20 if cat in ROUND20 else amt, "debit", cat,
                    "atm" if cat == "cash_advance" else "card_present", merchant(rng, cat))
        else:  # atm_cashout
            for j in range(int(rng.integers(6, 15))):
                add(chk_of[cid], t0 + pd.Timedelta(minutes=j * float(rng.uniform(3, 15))), rng.choice([200, 300, 400, 500]), "debit", "atm_withdrawal", "atm", merchant(rng, "atm_withdrawal", True), "XX")
        cases.append({"fraud_case_id": case, "customer_id": cid, "fraud_type": typ, "start": t0.isoformat()})
    return cases


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--customers", type=int, default=1000); ap.add_argument("--days", type=int, default=90)
    ap.add_argument("--start", default="2026-01-01"); ap.add_argument("--fraud-rate", type=float, default=0.02, help="share of customers with a fraud case")
    ap.add_argument("--country", default="US"); ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--calibrate", help="real transaction sample CSV (amount, category[, timestamp, customer_id, channel])")
    ap.add_argument("--out", default="synthetic_bank"); ap.add_argument("--format", choices=["csv", "parquet"], default="csv")
    a = ap.parse_args()
    t = time.time()
    cust, accts, tx, cases, cal = gen(a)
    os.makedirs(a.out, exist_ok=True)
    for name, df in (("customers", cust), ("accounts", accts), ("transactions", tx), ("fraud_cases", pd.DataFrame(cases))):
        p = os.path.join(a.out, f"{name}.{a.format}")
        df.to_parquet(p, index=False) if a.format == "parquet" else df.to_csv(p, index=False)
    by_type = tx[tx.is_fraud == 1].groupby("fraud_type").size().to_dict()
    man = {"seed": a.seed, "customers": len(cust), "accounts": len(accts), "transactions": len(tx), "days": a.days,
           "start": a.start, "fraud_cases": len(cases), "fraud_transactions": int(tx.is_fraud.sum()),
           "fraud_transactions_by_type": {k: int(v) for k, v in by_type.items()}, "calibration": cal,
           "seconds": round(time.time() - t, 1)}
    json.dump(man, open(os.path.join(a.out, "manifest.json"), "w"), indent=1)
    print(json.dumps(man, indent=1))


if __name__ == "__main__":
    main()
