"""Functions for bank_formats.py (moved out to keep the script under the size limit; edit them here)."""
import re

PLAID = [  # detailed or primary prefix -> category hint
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
