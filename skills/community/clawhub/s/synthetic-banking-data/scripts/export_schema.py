#!/usr/bin/env python3
"""Write a bank made by gen_bank.py (and aml_patterns.py) in the layouts that existing fraud and AML code expects.

    python export_schema.py bank/ --schema paysim|amlworld|amlsim --out exported/ [--currency "US Dollar"]

paysim   -> paysim.csv: step, type, amount, nameOrig, oldbalanceOrg, newbalanceOrig, nameDest, oldbalanceDest,
            newbalanceDest, isFraud, isFlaggedFraud (the Kaggle PaySim layout). step = hours from the start. type: card and
            online purchases PAYMENT, bills and subscriptions DEBIT, ATM and cash advances CASH_OUT, cash deposits and
            incoming pay CASH_IN, transfers and person-to-person payments TRANSFER. Each account is C + account number
            (so balances carry on row to row), merchants and other banks' accounts M + id. Balances are running balances per account, starting from the lowest opening
            balance that never goes below zero (the generator has no opening balances); merchants' balances are 0 as in
            PaySim. isFraud = fraud or laundering (see the label columns in transactions.csv to tell them apart);
            isFlaggedFraud = a transfer over 200,000, as in PaySim.
amlworld -> transactions.csv: Timestamp, From Bank, Account, To Bank, Account, Amount Received, Receiving Currency,
            Amount Paid, Payment Currency, Payment Format, Is Laundering (IBM's AMLworld / "IBM Transactions for
            Anti Money Laundering" layout, read by IBM's Multi-GNN format_kaggle_files.py), plus patterns.txt with one
            BEGIN/END LAUNDERING ATTEMPT block per case. The bank's own accounts are bank 001; other banks use the
            code in the counterparty id; merchants and employers are bank 999.
amlsim   -> accounts.csv, transactions.csv, alert_accounts.csv, alert_transactions.csv in AMLSim's output column names
            (acct_id, orig_acct, bene_acct, tx_type, base_amt, tran_timestamp, is_sar, alert_id ...).
A transfer between two of the bank's own accounts is written once (from the sender's debit row). Standard library only.
"""
import argparse, csv, os
from datetime import datetime

FMT = "%Y-%m-%d %H:%M:%S"
PAYSIM = {"atm_withdrawal": "CASH_OUT", "cash_advance": "CASH_OUT", "cash_deposit": "CASH_IN", "salary": "CASH_IN", "utilities": "DEBIT",
          "subscription": "DEBIT", "rent_mortgage": "DEBIT", "transfer_out": "TRANSFER", "transfer_in": "TRANSFER", "p2p_out": "TRANSFER",
          "p2p_in": "TRANSFER"}
FORMATS = {"card_present": "Credit Card", "ecommerce": "Credit Card", "atm": "Cash", "branch": "Cash", "ach": "ACH", "wire": "Wire", "p2p": "ACH"}


def load(bank):
    tx = list(csv.DictReader(open(os.path.join(bank, "transactions.csv"), newline="")))
    acc = {r["account_id"]: r for r in csv.DictReader(open(os.path.join(bank, "accounts.csv"), newline=""))}
    return sorted(tx, key=lambda r: r["timestamp"]), acc


def edges(tx, acc):
    """One record per movement: (row, from, to). Internal transfers once, from the debit side."""
    out = []
    for r in tx:
        cp = r.get("counterparty_id") or ""
        if r["direction"] == "credit" and cp in acc:
            continue  # the sender's debit row already records it
        other = cp or (("M" + r["merchant_id"]) if r.get("merchant_id") else "EXTERNAL")
        out.append((r, r["account_id"], other) if r["direction"] == "debit" else (r, other, r["account_id"]))
    return out


def label(r):
    return int(r.get("is_fraud") == "1" or r.get("is_laundering") == "1")


def paysim(tx, acc, out, a):
    t0 = datetime.strptime(tx[0]["timestamp"][:10] + " 00:00:00", FMT)
    flow = {}
    for r in tx:
        flow.setdefault(r["account_id"], []).append(float(r["amount"]) * (1 if r["direction"] == "credit" else -1))
    bal = {}
    for k, v in flow.items():  # lowest opening balance that keeps the account at or above zero
        run, low = 0.0, 0.0
        for x in v:
            run += x; low = min(low, run)
        bal[k] = round(-low, 2)
    name = lambda x: ("C" + x.lstrip("A")) if x in acc else x if x.startswith("M") else "M" + x.lstrip("X")  # one name per account
    with open(os.path.join(out, "paysim.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["step", "type", "amount", "nameOrig", "oldbalanceOrg", "newbalanceOrig", "nameDest", "oldbalanceDest", "newbalanceDest",
                    "isFraud", "isFlaggedFraud"])
        for r, src, dst in edges(tx, acc):
            amt = float(r["amount"])
            typ = PAYSIM.get(r["category"], "PAYMENT")
            step = int((datetime.strptime(r["timestamp"], FMT) - t0).total_seconds() // 3600) + 1
            ob = []
            for x, sign in ((src, -1), (dst, 1)):
                if x in acc:
                    o = bal[x]; bal[x] = round(o + sign * amt, 2); ob += [o, bal[x]]
                else:
                    ob += [0.0, 0.0]
            if typ == "CASH_IN":  # PaySim records cash-in on the customer (nameOrig) side
                src, dst, ob = dst, src, [ob[2], ob[3], ob[0], ob[1]]
            w.writerow([step, typ, f"{amt:.2f}", name(src), f"{ob[0]:.2f}", f"{ob[1]:.2f}", name(dst), f"{ob[2]:.2f}", f"{ob[3]:.2f}",
                        label(r), int(typ == "TRANSFER" and amt > 200000)])


def bank_of(x, acc):
    return ("001", x) if x in acc else (x[1:4], x[4:]) if x.startswith("X") and len(x) > 4 else ("999", x)


def amlworld(tx, acc, out, a):
    rows, cases = [], {}
    for r, src, dst in edges(tx, acc):
        (fb, fa), (tb, ta) = bank_of(src, acc), bank_of(dst, acc)
        ts = datetime.strptime(r["timestamp"], FMT).strftime("%Y/%m/%d %H:%M")
        line = [ts, fb, fa, tb, ta, r["amount"], a.currency, r["amount"], a.currency, FORMATS.get(r["channel"], "ACH"), int(r.get("is_laundering") == "1")]
        rows.append(line)
        if r.get("aml_case_id"):
            cases.setdefault((r["aml_case_id"], r["aml_pattern"]), []).append(line)
    with open(os.path.join(out, "transactions.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Timestamp", "From Bank", "Account", "To Bank", "Account", "Amount Received", "Receiving Currency", "Amount Paid",
                    "Payment Currency", "Payment Format", "Is Laundering"])
        w.writerows(rows)
    with open(os.path.join(out, "patterns.txt"), "w") as f:
        for (cid, pat), lines in sorted(cases.items()):
            name = pat.upper().replace("_", "-")
            f.write(f"BEGIN LAUNDERING ATTEMPT - {name}: case {cid}\n")
            f.writelines(",".join(map(str, l)) + "\n" for l in lines)
            f.write(f"END LAUNDERING ATTEMPT - {name}\n\n")


def amlsim(tx, acc, out, a):
    alerts = {}
    with open(os.path.join(out, "transactions.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["tran_id", "orig_acct", "bene_acct", "tx_type", "base_amt", "tran_timestamp", "is_sar", "alert_id"])
        for r, src, dst in edges(tx, acc):
            sar = int(r.get("is_laundering") == "1"); aid = r.get("aml_case_id") or "-1"
            ts = datetime.strptime(r["timestamp"], FMT).strftime("%Y-%m-%dT%H:%M:%SZ")
            w.writerow([r["transaction_id"], src, dst, "TRANSFER" if PAYSIM.get(r["category"]) == "TRANSFER" else PAYSIM.get(r["category"], "PAYMENT"),
                        r["amount"], ts, sar, aid])
            if sar:
                alerts.setdefault(aid, {"type": r["aml_pattern"], "rows": [], "accts": set()})
                alerts[aid]["rows"].append([aid, r["aml_pattern"], sar, r["transaction_id"], src, dst, "TRANSFER", r["amount"], ts])
                alerts[aid]["accts"].update({src, dst})
    sar_acc = {x for al in alerts.values() for x in al["accts"]}
    with open(os.path.join(out, "accounts.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["acct_id", "dsply_nm", "type", "acct_stat", "acct_rptng_crncy", "prior_sar_count", "branch_id", "open_dt",
                                       "close_dt", "initial_deposit", "tx_behavior_id", "bank_id", "first_name", "last_name", "street_addr", "city",
                                       "state", "country", "zip", "gender", "birth_date", "ssn", "lon", "lat"])
        for x, r in acc.items():  # no names, addresses or SSNs: this data has no personal details to give
            w.writerow([x, r["customer_id"], "I", "A", "USD", str(x in sar_acc).lower(), 1, r["opened"], "", 0, 1, "bank"] + [""] * 5 + ["US"] + [""] * 6)
    with open(os.path.join(out, "alert_transactions.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["alert_id", "alert_type", "is_sar", "tran_id", "orig_acct", "bene_acct", "tx_type", "base_amt", "tran_timestamp"])
        for al in alerts.values():
            w.writerows(al["rows"])
    with open(os.path.join(out, "alert_accounts.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["alert_id", "alert_type", "acct_id", "acct_name", "is_sar", "model_id", "start", "end", "schedule_id", "bank_id"])
        for aid, al in alerts.items():
            ts = sorted(r[8] for r in al["rows"])
            for x in sorted(al["accts"]):
                w.writerow([aid, al["type"], x, acc[x]["customer_id"] if x in acc else x, "true", 1, ts[0], ts[-1], 2, "bank" if x in acc else x[1:4]])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("bank"); ap.add_argument("--schema", required=True, choices=["paysim", "amlworld", "amlsim"])
    ap.add_argument("--out", required=True); ap.add_argument("--currency", default="US Dollar")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    tx, acc = load(a.bank)
    {"paysim": paysim, "amlworld": amlworld, "amlsim": amlsim}[a.schema](tx, acc, a.out, a)
    print(f"Written {a.schema} files to {a.out}")


if __name__ == "__main__":
    main()
