#!/usr/bin/env python3
"""Read bank data that isn't a table: ISO 20022 CAMT.053/052/054 XML, SWIFT MT940/MT942, and transaction JSON from
aggregator and open-banking APIs (Plaid, FDX / Akoya / MX-style, UK Open Banking, Berlin Group / GoCardless / Nordigen).

    python bank_formats.py statement.xml [--out-dir csv/]     # one CSV per account (Date, Description, Amount, Balance, Category)

parse_statements.py calls this automatically for these files, so you rarely run it yourself. What it does:
- Signs: every amount is money in (+) or out (-). Plaid reports outflows as positive; that is reversed here.
- Pending items are left out (only booked / posted transactions count).
- Balances: CAMT and MT940 statements carry opening and closing balances, so a running balance is rebuilt from the
  opening balance, and each statement is checked: opening + entries must equal the stated closing balance, and each
  statement must open where the previous one closed. A difference means missing or altered entries. Plaid gives only
  today's balance, so the running balance is rebuilt backwards from it (marked as derived). UK Open Banking items
  that carry a balance are used as given.
- Category hints: Plaid's personal_finance_category (v1 or v2) is mapped to the underwriting categories where the
  meaning is clear (loan payments, transfers between own accounts, NSF and overdraft fees, rent, tax, gambling,
  loan proceeds). Rules in underwrite.py still run first; the hint is used when no rule matches.
Standard library only.
"""
import argparse, csv, json, os, re, sys
import xml.etree.ElementTree as ET
from datetime import date, datetime

PLAID = [  # detailed or primary prefix -> underwriting category
    (r"CREDIT_CARD_PAYMENT", "card_payment"), (r"^LOAN_PAYMENTS", "debt_repayment"), (r"CASH_ADVANCES_AND_LOANS|LOAN_DISBURSEMENT", "loan_proceeds"),
    (r"TRANSFER_(?:IN|OUT)_(?:ACCOUNT_TRANSFER|SAVINGS)", "own_transfer"), (r"INSUFFICIENT_FUNDS", "nsf_fee"), (r"OVERDRAFT", "overdraft_fee"),
    (r"RENT_AND_UTILITIES_RENT$", "rent"), (r"TAX_PAYMENT", "tax"), (r"GAMBLING", "gambling"), (r"INTEREST_EARNED", "interest"),
    (r"TAX_REFUND|REFUND", "refund_reversal"), (r"INVESTMENT_AND_RETIREMENT_FUNDS", "non_revenue_in"),
]


def money(s):
    s = str(s).strip().replace(" ", "")
    if re.fullmatch(r"-?\d+,\d*", s):
        s = s.replace(",", ".")
    return round(float(s.replace(",", "") or 0), 2)


def plaid_hint(cat, amount):
    if not isinstance(cat, dict):
        return ""
    key = cat.get("detailed") or cat.get("primary") or ""
    for rx, c in PLAID:
        if re.search(rx, key):
            if c == "own_transfer":
                return "own_transfer_in" if amount > 0 else "own_transfer_out"
            return c
    return ""


def tx(date_, desc, amount, balance=None, hint="", ref=""):
    return {"date": date_, "description": re.sub(r"\s+", " ", desc or "").strip(), "amount": round(amount, 2), "balance": balance,
            "hint": hint, "ref": ref}


def statement_checks(stmts):
    """stmts: [(opening, [tx...], closing, label)] in order -> running balances set; list of breaks."""
    breaks, prev_close = [], None
    for opening, items, closing, label in stmts:
        if opening is not None and prev_close is not None and abs(opening - prev_close) > 0.005:
            d = items[0]["date"] if items else ""
            breaks.append({"row": label, "date": d, "expected": prev_close, "shown": opening, "difference": round(opening - prev_close, 2),
                           "note": "statement opens at a different balance than the previous one closed (missing statement or entries)"})
        run = opening
        for t in items:
            if run is not None:
                run = round(run + t["amount"], 2); t["balance"] = run
        if closing is not None and run is not None and abs(run - closing) > 0.005:
            breaks.append({"row": label, "date": items[-1]["date"] if items else "", "expected": run, "shown": closing, "difference": round(closing - run, 2),
                           "note": "opening balance + entries doesn't equal the stated closing balance (missing or altered entries)"})
        prev_close = closing if closing is not None else run
    return breaks


# ---------- SWIFT MT940 / MT942 ----------
def mt_date(s):
    y, m, d = 2000 + int(s[:2]), int(s[2:4]), int(s[4:6])
    while d > 28:  # some banks send value dates like 30 February
        try:
            return date(y, m, d).isoformat()
        except ValueError:
            d -= 1
    return date(y, m, d).isoformat()


def mt_balance(v):
    m = re.match(r"([CD])(\d{6})([A-Z]{3})([\d,]+)", v.replace("\n", ""))
    return (money(m[4]) * (1 if m[1] == "C" else -1), m[2], m[3]) if m else (None, None, None)


def read_mt940(text, name):
    text = text.replace("\r", "")
    accounts = {}
    for msg in re.split(r"(?m)^-\}?\s*$|\{1:", text):
        tags = re.findall(r"(?ms)^:(\d\d[A-Z]?):(.*?)(?=^:\d\d[A-Z]?:|\Z)", msg)
        if not tags:
            continue
        acct, opening, closing, items, cur = name, None, None, [], ""
        for tag, val in tags:
            val = val.strip()
            if tag == "25":
                acct = val.splitlines()[0].strip() or name
            elif tag in ("60F", "60M"):
                opening, _, cur = mt_balance(val)
            elif tag in ("62F", "62M"):
                closing = mt_balance(val)[0]
            elif tag == "61":
                m = re.match(r"(\d{6})(\d{4}|\s{4})?\s*(R?[CD])([A-Z])?\s?(\d[\d,]*)(.*)", val.replace("\n", " "), re.S)
                if not m:
                    continue
                sign = 1 if m[3] in ("C", "RD") else -1  # RC = reversal of a credit (money out), RD = reversal of a debit (in)
                rest = m[6].strip()
                items.append(tx(mt_date(m[1]), "", sign * money(m[5]), ref=rest[:40]))
                items[-1]["_supp"] = rest[4:] if re.match(r"[NF][A-Z0-9]{3}", rest) else rest
            elif tag == "86" and items:
                info = re.sub(r"\?\d\d", " ", val.replace("\n", ""))
                info = re.sub(r"^\d{3}\s", "", info)  # German GV code
                items[-1]["description"] = re.sub(r"\s+", " ", info).strip()
        for t in items:
            supp = t.pop("_supp", "")
            if not t["description"]:
                t["description"] = re.sub(r"\s+", " ", supp.split("//")[0]).strip()
        if items or opening is not None:
            accounts.setdefault(acct, []).append((opening, items, closing, f"{acct} statement {len(accounts.get(acct, [])) + 1}"))
    return [(a, s) for a, s in accounts.items()]


# ---------- ISO 20022 CAMT ----------
def local(tag):
    return tag.split("}")[-1]


def kid(el, *path):
    for p in path:
        if el is None:
            return None
        el = next((c for c in el if local(c.tag) == p), None)
    return el


def txt(el, *path):
    el = kid(el, *path)
    return (el.text or "").strip() if el is not None and el.text else ""


def find_all(el, name):
    return [c for c in el.iter() if local(c.tag) == name]


def read_camt(text, name):
    root = ET.fromstring(text.encode("utf-8") if isinstance(text, str) else text)
    accounts = {}
    for st in [e for e in root.iter() if local(e.tag) in ("Stmt", "Rpt", "Ntfctn")]:
        acct = txt(st, "Acct", "Id", "IBAN") or txt(st, "Acct", "Id", "Othr", "Id") or name
        bals = {}
        for b in [c for c in st if local(c.tag) == "Bal"]:
            code = txt(b, "Tp", "CdOrPrtry", "Cd") or txt(b, "Tp", "CdOrPrtry", "Prtry")
            amt = money(txt(b, "Amt") or 0) * (-1 if txt(b, "CdtDbtInd") == "DBIT" else 1)
            bals.setdefault(code, amt)
        st_day = (txt(st, "FrToDt", "ToDtTm") or txt(st, "CreDtTm") or txt(root, "BkToCstmrStmt", "GrpHdr", "CreDtTm")
                  or next((x.text for x in root.iter() if local(x.tag) == "CreDtTm" and x.text), ""))[:10]
        opening = bals.get("OPBD", bals.get("PRCD"))
        closing = bals.get("CLBD")
        items = []
        for n in [c for c in st if local(c.tag) == "Ntry"]:
            status = txt(n, "Sts", "Cd") or txt(n, "Sts")
            if status and status not in ("BOOK", "BOOKED"):
                continue
            amt = money(txt(n, "Amt")) * (-1 if txt(n, "CdtDbtInd") == "DBIT" else 1)
            d = (txt(n, "BookgDt", "Dt") or txt(n, "BookgDt", "DtTm") or txt(n, "ValDt", "Dt") or txt(n, "ValDt", "DtTm"))[:10] or st_day
            parts = [txt(n, "AddtlNtryInf")]
            for td in find_all(n, "TxDtls")[:3]:
                party = "Cdtr" if amt < 0 else "Dbtr"
                parts += [txt(td, "RltdPties", party, "Nm") or txt(td, "RltdPties", party, "Pty", "Nm")]
                parts += [x.text.strip() for x in find_all(td, "Ustrd") if x.text]
            seen, desc = set(), []
            for p in parts:
                if p and p not in seen:
                    seen.add(p); desc.append(p)
            ref = txt(n, "AcctSvcrRef") or txt(n, "NtryRef")
            desc = desc or [txt(n, "BkTxCd", "Prtry", "Cd") or txt(n, "BkTxCd", "Domn", "Fmly", "SubFmlyCd") or "entry " + ref]
            items.append(tx(d, " ".join(desc), amt, ref=ref))
        accounts.setdefault(acct, []).append((opening, items, closing, f"{acct} {txt(st, 'Id') or 'statement'}"))
    return [(a, s) for a, s in accounts.items()]


# ---------- JSON from APIs ----------
def plaid_accounts(data):
    """Plaid /transactions/get, /transactions/sync, Cash Flow (cashflow_report) and Asset Report JSON -> [(account dict, txns)]."""
    if isinstance(data, dict) and isinstance(data.get("report"), dict):  # Asset Report
        return [(a, a.get("transactions") or []) for it in data["report"].get("items", []) for a in it.get("accounts", [])]
    if not isinstance(data, dict):
        return None
    txs = data.get("transactions") if isinstance(data.get("transactions"), list) else data.get("added")
    if not (isinstance(txs, list) and txs and isinstance(txs[0], dict) and "account_id" in txs[0] and "amount" in txs[0]):
        return None
    accts = {a.get("account_id"): a for a in data.get("accounts", [])}
    by = {}
    for t in txs + [t for t in data.get("modified", []) if isinstance(t, dict)]:
        by.setdefault(t.get("account_id"), {})[t.get("transaction_id") or id(t)] = t  # modified replaces added
    return [(accts.get(k, {"account_id": k}), list(v.values())) for k, v in by.items()]


def read_json(data, name):
    out = {}
    pa = plaid_accounts(data)
    if pa is not None:
        res = []
        for acct, raw in pa:
            items = []
            for t in raw:
                if t.get("pending"):
                    continue
                amt = -money(t["amount"])  # Plaid: positive = money out
                desc = " ".join(x for x in dict.fromkeys((t.get("merchant_name"), t.get("name") or t.get("original_description"))) if x)
                items.append(tx(t["date"], desc, amt, hint=plaid_hint(t.get("personal_finance_category"), amt), ref=t.get("transaction_id", "")))
            items.sort(key=lambda t: t["date"])
            cur = (acct.get("balances") or {}).get("current")
            note, breaks = "Plaid: no balance", None
            if cur is not None:  # rebuild backwards from the current balance
                run = round(float(cur), 2)
                for t in reversed(items):
                    t["balance"] = run; run = round(run - t["amount"], 2)
                note = "Plaid: running balance rebuilt backwards from the current balance"
            hist = {h["date"]: h.get("current") for h in acct.get("historical_balances") or [] if h.get("current") is not None}
            if hist and items:  # Asset Report: compare end-of-day balances with Plaid's daily history
                breaks, eod = [], {}
                for t in items:
                    eod[t["date"]] = t["balance"]
                for d, b in sorted(hist.items()):
                    mine = eod.get(d)
                    if mine is None:
                        prior = [eod[x] for x in sorted(eod) if x < d]
                        mine = prior[-1] if prior else (items[0]["balance"] - items[0]["amount"] if items[0]["balance"] is not None else None)
                    if mine is not None and abs(mine - b) > 0.005:
                        breaks.append({"row": d, "date": d, "expected": mine, "shown": round(float(b), 2), "difference": round(float(b) - mine, 2),
                                       "note": "end-of-day balance from the transactions differs from Plaid's historical balance"})
                note += f"; checked against {len(hist)} daily historical balances"
            nm = acct.get("name") or acct.get("official_name") or acct.get("account_id") or name
            res.append((f"{nm} {acct.get('mask') or ''}".strip(), [(None, items, None, nm)], note, breaks))
        return res
    obd = data.get("Data", {}).get("Transaction") if isinstance(data, dict) and isinstance(data.get("Data"), dict) else None
    if obd is not None:  # UK Open Banking (OBReadTransaction)
        for t in obd:
            if (t.get("Status") or "Booked") not in ("Booked", "BOOK"):  # v3.1 words or v4 ISO codes
                continue
            sign = 1 if t.get("CreditDebitIndicator") in ("Credit", "CRDT") else -1
            b = t.get("Balance")
            bal = money(b["Amount"]["Amount"]) * (1 if b.get("CreditDebitIndicator", "Credit") in ("Credit", "CRDT") else -1) if b else None
            desc = " ".join(x for x in (t.get("TransactionInformation"), (t.get("MerchantDetails") or {}).get("MerchantName"),
                                         ((t.get("CreditorAccount") or t.get("DebtorAccount") or {}).get("Name"))) if x)
            out.setdefault(t.get("AccountId") or name, []).append(tx((t.get("BookingDateTime") or "")[:10], desc, sign * money(t["Amount"]["Amount"]), bal,
                                                                     ref=t.get("TransactionId", "")))
        return [(a, [(None, sorted(i, key=lambda t: t["date"]), None, a)], "UK Open Banking") for a, i in out.items()]
    bg = data.get("transactions") if isinstance(data, dict) else None
    if isinstance(bg, dict) and "booked" in bg:  # Berlin Group / GoCardless / Nordigen
        acct = (data.get("account") or {}).get("iban") or name
        items = []
        for t in bg["booked"]:
            amt = money(t["transactionAmount"]["amount"])
            party = t.get("creditorName") if amt < 0 else t.get("debtorName")
            info = t.get("remittanceInformationUnstructured") or " ".join(t.get("remittanceInformationUnstructuredArray") or []) or t.get("additionalInformation")
            bal = t.get("balanceAfterTransaction", {}).get("balanceAmount", {}).get("amount")
            if party and info and info.upper().startswith(party.upper()):
                party = None  # the remittance text already starts with the name
            items.append(tx(t.get("bookingDate") or t.get("valueDate"), " ".join(x for x in (party, info) if x), amt, money(bal) if bal else None,
                            ref=t.get("transactionId") or t.get("internalTransactionId") or ""))
        return [(acct, [(None, sorted(items, key=lambda t: t["date"]), None, acct)], "Berlin Group / GoCardless")]
    fdx = data.get("transactions") if isinstance(data, dict) else data
    if isinstance(fdx, list) and fdx and isinstance(fdx[0], dict) and "debitCreditMemo" in fdx[0]:  # FDX
        for t in fdx:
            if (t.get("status") or "POSTED") != "POSTED":
                continue
            amt = money(t["amount"]) * (-1 if t.get("debitCreditMemo") == "DEBIT" else 1)
            out.setdefault(t.get("accountId") or name, []).append(tx((t.get("postedTimestamp") or t.get("transactionTimestamp") or "")[:10],
                                                                     t.get("description") or t.get("memo") or "", amt, ref=t.get("transactionId", "")))
        return [(a, [(None, sorted(i, key=lambda t: t["date"]), None, a)], "FDX") for a, i in out.items()]
    return None


def sniff(path):
    head = open(path, "rb").read(4000).decode("utf-8", "replace").lstrip("﻿ \r\n\t")
    if head.startswith("<") and re.search(r"camt\.05[234]|BkToCstmr", head):
        return "camt"
    if re.search(r"(?m)^:(?:20|25|60[FM]|61):", head) and re.search(r"(?m)^:61:", open(path, "rb").read().decode("latin-1")):
        return "mt940"
    if head[:1] in "[{" and path.lower().endswith(".json"):
        return "json"
    return None


def read_feed(path):
    """-> [(account, txns, skipped, note, breaks)] in parse_statements' shape, or None if not one of these formats."""
    kind, base = sniff(path), os.path.splitext(os.path.basename(path))[0]
    if kind is None:
        return None
    raw = open(path, "rb").read()
    if kind == "json":
        res = read_json(json.loads(raw.decode("utf-8-sig")), base)
        if res is None:
            return None
        accts = [(r[0], r[1], r[2], r[3] if len(r) > 3 else None) for r in res]
    else:
        text = raw.decode("utf-8-sig") if kind == "camt" else raw.decode("utf-8", "replace") if raw[:3] != b"\xef\xbb\xbf" else raw.decode("utf-8-sig")
        if kind == "mt940" and "�" in text:
            text = raw.decode("latin-1")
        accts = [(a, s, "CAMT statement" if kind == "camt" else "MT940 statement", None) for a, s in (read_camt(text, base) if kind == "camt" else read_mt940(text, base))]
    out = []
    for a, stmts, note, given in accts:
        breaks = statement_checks(stmts) if any(s[0] is not None for s in stmts) else given
        txns = []
        for _, items, _, _ in stmts:
            txns += items
        for i, t in enumerate(txns):
            t.update(account=str(a), row=i + 1)
        out.append((str(a), txns, [], note, breaks))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+"); ap.add_argument("--out-dir", default=".")
    a = ap.parse_args()
    os.makedirs(a.out_dir, exist_ok=True)
    for p in a.files:
        res = read_feed(p)
        if res is None:
            sys.exit(f"{p}: not CAMT, MT940 or a recognised transactions JSON")
        for acct, txns, _, note, breaks in res:
            fn = os.path.join(a.out_dir, re.sub(r"[^\w.-]+", "_", acct)[:60] + ".csv")
            with open(fn, "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f); w.writerow(["Date", "Description", "Amount", "Balance", "Category", "Reference"])
                w.writerows([t["date"], t["description"], f"{t['amount']:.2f}", "" if t["balance"] is None else f"{t['balance']:.2f}", t["hint"], t["ref"]] for t in txns)
            print(f"{acct}: {len(txns)} transactions -> {fn} ({note}" + (f"; {len(breaks)} balance problem(s)" if breaks else "") + ")")
            for b in breaks or []:
                print(f"  BALANCE {b['row']}: {b['note']}; difference {b['difference']:,.2f}")


if __name__ == "__main__":
    main()
