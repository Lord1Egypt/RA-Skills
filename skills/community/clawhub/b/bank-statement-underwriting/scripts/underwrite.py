#!/usr/bin/env python3
"""Classify transactions and compute lender metrics and red flags from transactions.json (parse_statements.py).

    python underwrite.py transactions.json [--decisions decisions.json] [--proposed-payment 450 --frequency daily]
                         [--out underwriting.json] [--strict]

Rules (English and common European wording, then the data source's category) classify every transaction; own
transfers are paired, recurring debits grouped, and anything ambiguous goes to "review_queue". Decide each item in
decisions.json (SKILL.md), re-run with --decisions --strict (exits 1 until all are decided), then run report.py.
Categories: references/categories.md.
"""
import argparse, json, re, statistics as st, sys, unicodedata
from collections import Counter, defaultdict
from datetime import date, timedelta

REVENUE = {"card_settlement", "customer_payment", "cash_deposit", "other_revenue"}
NONREV_IN = {"own_transfer_in", "loan_proceeds", "refund_reversal", "owner_injection", "interest", "non_revenue_in"}
OUT = {"payroll", "rent", "tax", "debt_repayment", "card_payment", "owner_draw", "own_transfer_out", "nsf_fee",
       "overdraft_fee", "returned_deposit", "gambling", "operating"}
CATS = REVENUE | NONREV_IN | OUT
LENDER = r"\b(?:FUNDING|FUNDERS?|CAPITAL|LENDING|LENDERS?|LOANS?|ADVANCE|FINANC\w*|CREDIT LINE|LOC|MERCHANT CASH|MCA|RECEIVABLES? PURCHASE|BNPL|KAPITAL)\b"
RULES_IN = [
    ("refund_reversal", r"\bREFUND\b|\bREVERSAL\b|\bREVERSED\b|\bCHARGEBACK REV"),
    ("interest", r"\bINTEREST\b|\bINT PAID\b"),
    ("owner_injection", r"\bOWNER\b|\bCAPITAL CONTRIBUTION\b|\bDIRECTOR'?S? LOAN\b|\bSHAREHOLDER\b|\bFROM PERSONAL\b"),
    ("own_transfer_in", r"\b(?:ONLINE|INTERNAL|BOOK) TRANSFER\b|\bTRANSFER FROM (?:SAVINGS|CHECKING|CURRENT|ACCT|ACCOUNT|X+\d+|\*+\d+)|\bTFR FROM\b"),
    ("card_settlement", r"\bSTRIPE\b|\bSQUARE\b|\bSQ \*|\bSHOPIFY\b|\bPAYPAL\b|\bWORLDPAY\b|\bADYEN\b|\bCLOVER\b|\bTOAST\b|\bMERCHANT (?:DEP|SETTLE)|\bBANKCARD\b|\bCARD SETTLE|\bELAVON\b|\bSUMUP\b|\bZETTLE\b|\bDOJO\b|\bHEARTLAND\b"),
    ("cash_deposit", r"\bCASH DEP|\bATM DEP|\bBRANCH DEP|\bCOUNTER CREDIT\b|\bCASH IN\b|\bTELLER DEP"),
    ("loan_proceeds", LENDER),
    ("customer_payment", r"\bACH (?:CREDIT|DEP)|\bPAYMENT FROM\b|\bFASTER PAYMENT|\bFPS\b|\bBACS\b|\bWIRE (?:IN|FROM)|\bINCOMING WIRE|\bZELLE FROM\b|\bINV(?:OICE)?\b|\bDEPOSIT\b|\bCREDIT FROM\b|\bREMITTANCE\b"),
]
# Other languages (matched without accents) and brands
XL = {"refund_reversal": "R?UCKERSTATTUNG|ERSTATTUNG|REMBOURSEMENT|REEMBOLSO|RIMBORSO|STORNO",
      "interest": "HABENZINS\\w*|INTERETS|INTERESES|INTERESSI", "owner_injection": "EINLAGE|PRIVATEINLAGE|APPORT",
      "own_transfer_in": "UMBUCHUNG|UBERTRAG|VIREMENT INTERNE|TRASPASO|GIROCONTO", "cash_deposit": "BAREINZAHLUNG|VERSEMENT ESPECES|INGRESO EFECTIVO|VERSAMENTO",
      "card_settlement": "PAYONE|CONCARDIS|NEXI|WORLDLINE|REDSYS|MOLLIE|KLARNA",
      "customer_payment": "GUTSCHRIFT|UBERWEISUNG|VIREMENT RECU|VIR RECU|VIR SEPA RECU|TRANSFERENCIA|BONIFICO|ABONO|OVERBOEKING",
      "nsf_fee": "R?UCKLASTSCHRIFT\\w*|LASTSCHRIFTRUCKGABE|REJET\\w*|IMPAYE\\w*|DEVOLUCION|INSOLUTO|STORNERING",
      "overdraft_fee": "UBERZIEHUNG\\w*|SOLLZINS\\w*|DISPO\\w*|AGIOS|DESCUBIERTO|SCOPERTO",
      "own_transfer_out": "UMBUCHUNG|UBERTRAG|VIREMENT INTERNE|TRASPASO|GIROCONTO", "owner_draw": "PRIVATENTNAHME|ENTNAHME|PRELEVEMENT PERSO\\w*",
      "payroll": "GEHALT|LOHN|SALAIRES?|NOMINA|STIPENDI\\w*|SALARIS", "rent": "MIETE|LOYER|ALQUILER|AFFITTO|HUUR",
      "tax": "FINANZAMT|UMSATZSTEUER|DGFIP|IMPOTS|URSSAF|TVA|AEAT|HACIENDA|IVA|AGENZIA ENTRATE|F24|BELASTINGDIENST",
      "gambling": "LOTTO|WETTEN|TIPICO|BET365|BETFAIR|DRAFTKINGS|FANDUEL|BETMGM|WILLIAM HILL|PADDY POWER|SKY BET|PARIS SPORTIFS|APUESTAS"}
LENDER = LENDER[:-3] + "|DARLEHEN\\w*|KREDITRATE|TILGUNG|PRETS?|ECHEANCE|PRESTAMO|FINANZ\\w*|MUTUO|LENING)\\b"
RULES_IN[6] = ("loan_proceeds", LENDER)
RULES_OUT = [
    ("nsf_fee", r"\bNSF\b|\bINSUFFICIENT FUNDS\b|\bUNPAID ITEM\b|\bRETURN(?:ED)? (?:ITEM|ITM)S? (?:FEE|CHG|CHARGE)"),
    ("overdraft_fee", r"\bOVERDRAFT\b|\bOD (?:FEE|CHG|CHARGE|INT)|\bUNARRANGED\b"),
    ("returned_deposit", r"\bRETURN(?:ED)? (?:DEPOSIT|CHECK|CHEQUE|ITEM)\b|\bDEPOSIT RETURN|\bCHARGEBACK\b"),
    ("own_transfer_out", r"\b(?:ONLINE|INTERNAL|BOOK) TRANSFER\b|\bTRANSFER TO (?:SAVINGS|CHECKING|CURRENT|ACCT|ACCOUNT|X+\d+|\*+\d+)|\bTFR TO\b"),
    ("owner_draw", r"\bOWNER DRAW\b|\bDRAW(?:ING)?S?\b|\bTO PERSONAL\b|\bDIRECTOR'?S? (?:DRAW|PAYMENT|LOAN REPAY)|\bDIVIDEND\b"),
    ("payroll", r"\bGUSTO\b|\bADP\b|\bPAYCHEX\b|\bPAYROLL\b|\bSALAR(?:Y|IES)\b|\bWAGES\b|\bPAYE\b"),
    ("tax", r"\bIRS\b|\bEFTPS\b|\bHMRC\b|\bVAT\b|\bSALES TAX\b|\bSTATE TAX\b|\bFRANCHISE TAX\b|\bTAX PAYMENT\b"),
    ("rent", r"\bRENT\b|\bLEASE\b|\bLANDLORD\b|\bPROPERTY M(?:GMT|ANAGEMENT)\b"),
    ("gambling", r"\bCASINO\b|\bBETTING\b|\bSPORTSBOOK\b|\bLOTTERY\b|\bPOKER\b|\bGAMBL\w*\b|\bBOOKMAKER\b"),
    ("card_payment", r"\b(?:CREDIT CARD|AMEX|CARD SERVICES|CARDMEMBER)\b[^|]{0,20}\b(?:PAYMENT|PMT|AUTOPAY|EPAY)"),
    ("debt_repayment", LENDER + r"|\bLOAN (?:PMT|PAYMENT|REPAY)"),
]


RULES_IN = [(c, rx + (r"|\b(?:" + XL[c] + r")\b" if c in XL else "")) for c, rx in RULES_IN]
RULES_OUT = [(c, rx + (r"|\b(?:" + XL[c] + r")\b" if c in XL else "")) for c, rx in RULES_OUT]
RULES_OUT[-1] = ("debt_repayment", LENDER + r"|\bLOAN (?:PMT|PAYMENT|REPAY)")
fold = lambda x: "".join(c for c in unicodedata.normalize("NFKD", x) if not unicodedata.combining(c)).upper()


def key(desc):
    s = re.sub(r"[^A-Z ]", " ", fold(desc))
    s = re.sub(r"\b(?:ACH|DEBIT|CREDIT|PMT|PAYMENT|POS|PURCHASE|CCD|PPD|WEB|ID|REF|TRN|DES|INDN|CO|ENTRY|ONLINE|DIRECT|DD|SO|SEPA|LASTSCHRIFT|UBERWEISUNG|DAUERAUFTRAG|KARTENZAHLUNG|PRLV|PRELEVEMENT|VIR|CB|ADEUDO|RECIBO|ADDEBITO|INCASSO)\b", " ", s)
    return " ".join(s.split()[:3]) or "UNKNOWN"


def classify(t):
    d = fold(t["description"])
    r = next(((c, "rule") for c, rx in (RULES_IN if t["amount"] > 0 else RULES_OUT) if re.search(rx, d)), None)
    h = t.get("hint")  # e.g. Plaid's category: beats no rule or a generic one
    if h in CATS and (h in OUT) == (t["amount"] < 0) and (not r or r[0] == "customer_payment" or h in ("loan_proceeds", "debt_repayment", "gambling")):
        return h, "source"
    return r or (("other_revenue" if t["amount"] > 0 else "operating"), "default")


def pair_transfers(tx):
    """Same amount, opposite sign, different accounts, within 2 days: own-account transfers."""
    outs = defaultdict(list)
    for t in tx:
        if t["amount"] < 0:
            outs[round(-t["amount"], 2)].append(t)
    pairs = 0
    for t in tx:
        if t["amount"] <= 0 or t.get("pair"):
            continue
        for o in outs.get(round(t["amount"], 2), []):
            if not o.get("pair") and o["account"] != t["account"] and abs((date.fromisoformat(o["date"]) - date.fromisoformat(t["date"])).days) <= 2:
                t["pair"], o["pair"] = o["id"], t["id"]
                t["category"], o["category"], t["how"], o["how"] = "own_transfer_in", "own_transfer_out", "paired", "paired"
                pairs += 1; break
    return pairs


def recurring(tx):
    g = defaultdict(list)
    for t in tx:
        if t["amount"] < 0 and t["category"] in ("operating", "debt_repayment"):
            g[key(t["description"])].append(t)
    groups = []
    for k, ts in g.items():
        if len(ts) < 4:
            continue
        ds = sorted(date.fromisoformat(t["date"]) for t in ts)
        gap = st.median((b - a).days for a, b in zip(ds, ds[1:]))
        amts = [-t["amount"] for t in ts]
        cv = st.pstdev(amts) / st.mean(amts) if st.mean(amts) else 1
        freq = "daily" if gap <= 1.6 else "weekly" if 6 <= gap <= 8 else "biweekly" if 13 <= gap <= 15 else "monthly" if 27 <= gap <= 32 else None
        if freq and cv < 0.08:
            groups.append({"id": "", "payee": k, "frequency": freq, "count": len(ts), "amount": round(st.median(amts), 2),
                           "first": ds[0].isoformat(), "last": ds[-1].isoformat(), "lender_words": bool(re.search(LENDER, k)),
                           "txns": [t["id"] for t in ts]})
    for i, x in enumerate(sorted(groups, key=lambda x: x["first"])):
        x["id"] = f"g{i}"
    return sorted(groups, key=lambda x: x["first"])


def months(tx):
    m = defaultdict(list)
    for t in tx:
        m[t["date"][:7]].append(t)
    return dict(sorted(m.items()))


def full_months(first, last):
    """Calendar months the statements cover from (about) the first to the last day."""
    out, d = [], date(first.year, first.month, 1)
    while d <= last:
        nxt = date(d.year + d.month // 12, d.month % 12 + 1, 1)
        if first <= d + timedelta(days=3) and last >= nxt - timedelta(days=4):
            out.append(d.isoformat()[:7])
        d = nxt
    return out


def daily_balances(data):
    """Sum of end-of-day balances across accounts with a balance column, carried forward over calendar days."""
    per = defaultdict(dict)
    for t in data["transactions"]:
        if t["balance"] is not None:
            per[t["account"]][t["date"]] = t["balance"]
    if not per:
        return {}
    days = sorted({d for a in per.values() for d in a})
    d0, d1 = date.fromisoformat(days[0]), date.fromisoformat(days[-1])
    tot, last = {}, {}
    d = d0
    while d <= d1:
        s = d.isoformat()
        for a, b in per.items():
            if s in b:
                last[a] = b[s]
        tot[s] = round(sum(last.values()), 2)
        d += timedelta(days=1)
    return tot


def run(data, dec, pay=None, freq="daily"):
    tx = data["transactions"]
    for t in tx:
        t["category"], t["how"] = classify(t)
    pairs = pair_transfers(tx)
    groups = recurring(tx)
    dt, dg = dec.get("transactions", {}), dec.get("recurring", {})
    errors = [f"decision for unknown transaction {k}" for k in dt if k not in {t["id"] for t in tx}]
    errors += [f"decision for unknown recurring group {k}" for k in dg if k not in {g["id"] for g in groups}]
    byid = {t["id"]: t for t in tx}
    for g in groups:
        d = dg.get(g["id"])
        g["debt"] = bool(d["debt"]) if d else (g["lender_words"] and g["frequency"] in ("daily", "weekly")) or None
        g["lender"], g["type"] = (d or {}).get("lender"), (d or {}).get("type")
        for i in g["txns"]:
            if g["debt"]:
                byid[i]["category"], byid[i]["how"] = "debt_repayment", "recurring"
            elif d is not None and byid[i]["category"] == "debt_repayment":
                byid[i]["category"], byid[i]["how"] = "operating", "recurring"
    for k, d in dt.items():
        if k in byid:
            if d.get("category") not in CATS:
                errors.append(f"{k}: category '{d.get('category')}' is not one of {sorted(CATS)}")
            elif (byid[k]["amount"] > 0) != (d["category"] in REVENUE | NONREV_IN):
                errors.append(f"{k}: {d['category']} doesn't fit a {'credit' if byid[k]['amount'] > 0 else 'debit'}")
            else:
                byid[k]["category"], byid[k]["how"] = d["category"], "decided"
    rev_in = [t for t in tx if t["category"] in REVENUE]
    med = st.median([t["amount"] for t in rev_in]) if rev_in else 0
    mrev = {m: sum(t["amount"] for t in ts if t["category"] in REVENUE) for m, ts in months(tx).items()}
    seen = Counter(key(t["description"]) for t in tx if t["amount"] > 0)
    queue = []
    for t in tx:
        a, why = abs(t["amount"]), None
        if t["how"] == "default" and t["amount"] > 0 and a >= 250:
            why = "credit with no recognised source: revenue or not?"
        elif t["category"] == "loan_proceeds" and t["how"] != "decided":
            why = "looks like loan or advance proceeds: confirm (not revenue)"
        elif t["category"] in ("own_transfer_in", "own_transfer_out") and t["how"] in ("rule", "source"):
            why = "transfer wording but no matching entry in another uploaded account: own account or third party?"
        elif t["category"] in REVENUE and med and a >= 3 * med and a >= 1000 and a % 500 == 0 and t["category"] != "card_settlement" and seen[key(t["description"])] < 3:
            why = "large round-number credit: verify the source"
        elif t["how"] == "default" and t["amount"] < 0 and a >= max(1000, 0.1 * (mrev.get(t["date"][:7]) or 0)):
            why = "large debit with no recognised payee: operating cost, debt, owner draw or transfer?"
        if why:
            t["review"] = why
            queue.append({"id": t["id"], "date": t["date"], "account": t["account"], "amount": t["amount"], "description": t["description"],
                          "current_category": t["category"], "why": why, "decided": t["id"] in dt})
    for g in groups:
        if g["id"] not in dg and not (g["debt"] and g["lender_words"]) and (g["lender_words"] or g["frequency"] != "monthly" or g["amount"] >= 1000):
            queue.append({"id": g["id"], "recurring": True, "payee": g["payee"], "frequency": g["frequency"], "amount": g["amount"],
                          "count": g["count"], "why": "fixed recurring debit: debt repayment (e.g. daily or weekly advance) or a normal bill?", "decided": False})
    for k, d in list(dt.items()) + list(dg.items()):
        if not str(d.get("reason", "")).strip():
            errors.append(f"{k}: decision needs a reason")
    return tx, groups, pairs, queue, errors


def metrics(data, tx, groups, pay, freq):
    first, last = date.fromisoformat(min(t["date"] for t in tx)), date.fromisoformat(max(t["date"] for t in tx))
    fm = full_months(first, last)
    by = months(tx)
    bal = daily_balances(data)
    rows = []
    for m in fm:
        ts = by.get(m, [])
        rev = sum(t["amount"] for t in ts if t["category"] in REVENUE) + sum(t["amount"] for t in ts if t["category"] == "returned_deposit")
        c = Counter(t["category"] for t in ts)
        s = lambda cats: round(-sum(t["amount"] for t in ts if t["category"] in cats), 2)
        mb = [v for d, v in bal.items() if d.startswith(m)]
        rows.append({"month": m, "deposits": round(sum(t["amount"] for t in ts if t["amount"] > 0), 2), "revenue": round(rev, 2),
                     "revenue_days": len({t["date"] for t in ts if t["category"] in REVENUE}),
                     "debt_service": s({"debt_repayment"}), "operating_out": s({"payroll", "rent", "tax", "operating", "card_payment", "gambling"}),
                     "owner_draws": s({"owner_draw"}), "nsf": c["nsf_fee"] + c["returned_deposit"], "overdraft_fees": c["overdraft_fee"],
                     "avg_daily_balance": round(st.mean(mb), 2) if mb else None, "min_balance": min(mb) if mb else None,
                     "negative_days": sum(1 for v in mb if v < 0) if mb else None})
    revs = [r["revenue"] for r in rows]
    payers = Counter()
    for t in tx:
        if t["category"] == "customer_payment":
            payers[key(t["description"])] += t["amount"]
        elif t["category"] in REVENUE:
            payers["(" + t["category"].replace("_", " ") + ")"] += t["amount"]
    tot = sum(payers.values()) or 1
    top = [{"payer": p, "share": round(v / tot, 3), "amount": round(v, 2)} for p, v in payers.most_common(5)]
    debt = [g for g in groups if g["debt"]]
    mult = {"daily": 21.67, "weekly": 4.33, "biweekly": 2.17, "monthly": 1}
    avg = lambda k: round(st.mean(r[k] for r in rows), 2) if rows else 0
    m = {"period": [first.isoformat(), last.isoformat()], "full_months": fm, "monthly": rows,
         "avg_monthly_revenue": avg("revenue"), "avg_monthly_debt_service": avg("debt_service"), "avg_monthly_operating_out": avg("operating_out"),
         "revenue_cv": round(st.pstdev(revs) / st.mean(revs), 3) if len(revs) > 1 and st.mean(revs) else None,
         "revenue_trend": round(st.mean(revs[-3:]) / st.mean(revs[:3]) - 1, 3) if len(revs) >= 6 and st.mean(revs[:3]) else None,
         "top_payers": top, "cash_share": round(sum(t["amount"] for t in tx if t["category"] == "cash_deposit") / tot, 3),
         "active_debt_positions": [{"group": g["id"], "payee": g["payee"], "lender": g["lender"], "frequency": g["frequency"], "amount": g["amount"],
                                    "first": g["first"], "last": g["last"], "monthly": round(g["amount"] * mult[g["frequency"]], 2)} for g in debt],
         "avg_daily_balance": round(st.mean(bal.values()), 2) if bal else None, "negative_days": sum(1 for v in bal.values() if v < 0) if bal else None}
    # run-rate: positions live at the end, plus one-off debt payments in the last full month
    window = {"daily": 5, "weekly": 10, "biweekly": 17, "monthly": 35}
    live = [d for d in m["active_debt_positions"] if date.fromisoformat(d["last"]) >= last - timedelta(days=window[d["frequency"]])]
    grouped = {i for g in debt for i in g["txns"]}
    oneoff = -sum(t["amount"] for t in by.get(fm[-1], []) if t["category"] == "debt_repayment" and t["id"] not in grouped) if fm else 0
    m["current_monthly_debt_service"] = round(sum(d["monthly"] for d in live) + oneoff, 2)
    if rows and m["avg_monthly_revenue"]:
        cf = m["avg_monthly_revenue"] - m["avg_monthly_operating_out"]
        cur = m["current_monthly_debt_service"]
        m["cash_flow_before_debt"] = round(cf, 2)
        m["holdback_existing"] = round(cur / m["avg_monthly_revenue"], 3)
        m["coverage_existing"] = round(cf / cur, 2) if cur else None
        if pay:
            new = pay * mult[freq]
            m["proposed"] = {"payment": pay, "frequency": freq, "monthly": round(new, 2),
                             "holdback_with_proposed": round((cur + new) / m["avg_monthly_revenue"], 3),
                             "coverage_with_proposed": round(cf / (cur + new), 2)}
    return m


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("transactions"); ap.add_argument("--decisions"); ap.add_argument("--proposed-payment", type=float)
    ap.add_argument("--frequency", default="daily", choices=["daily", "weekly", "biweekly", "monthly"])
    ap.add_argument("--out", default="underwriting.json"); ap.add_argument("--strict", action="store_true")
    a = ap.parse_args()
    data = json.load(open(a.transactions, encoding="utf-8"))
    dec = json.load(open(a.decisions, encoding="utf-8")) if a.decisions else {}
    tx, groups, pairs, queue, errors = run(data, dec)
    m = metrics(data, tx, groups, a.proposed_payment, a.frequency)
    r = {"accounts": data["accounts"], "own_transfer_pairs": pairs, "recurring_groups": groups, "metrics": m,
         "review_queue": queue, "decision_errors": errors,
         "category_totals": {c: round(sum(t["amount"] for t in tx if t["category"] == c), 2) for c in sorted({t["category"] for t in tx})},
         "transactions": tx}
    json.dump(r, open(a.out, "w", encoding="utf-8"), indent=1)
    m = r["metrics"]
    print(f"{len(tx)} transactions, {pairs} own-account transfer pair(s), {len(groups)} recurring debit group(s); "
          f"average monthly revenue {m['avg_monthly_revenue']:,.2f} over {len(m['full_months'])} full month(s)")
    for q in queue:
        if not q["decided"]:
            print(f"REVIEW  {q['id']} " + (f"{q['date']} {q['account']} {q['amount']:,.2f} \"{q['description']}\"" if not q.get("recurring")
                  else f"{q['payee']} {q['frequency']} {q['amount']} x{q['count']}") + f": {q['why']}")
    print(f"Written {a.out}; next: decide the review items, re-run with --decisions --strict, then run report.py")
    undecided = [q["id"] for q in queue if not q["decided"]]
    for e in errors:
        print("ERROR  ", e)
    if a.strict:
        if undecided:
            print("ERROR   undecided review items: " + ", ".join(undecided))
        print("COMPLETE" if not (errors or undecided) else "NOT COMPLETE: decide every review item (with a reason) before writing the memo")
        sys.exit(1 if errors or undecided else 0)


if __name__ == "__main__":
    main()
