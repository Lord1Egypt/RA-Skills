#!/usr/bin/env python3
"""Normalise bank-statement exports into one transactions file, and check that running balances add up.

    python parse_statements.py operating.csv savings.csv [--account-names "Operating,Savings"] [--out transactions.json]
                               [--date-format auto|dmy|mdy|ymd]

Each file is one account (or one per account inside it). Reads CSV, TSV or semicolon text (UTF-8 or Windows),
Excel .xlsx (first sheet), OFX/QFX and QIF; CAMT, MT940 and bank API JSON through bank_formats.py. Title rows above
the header are skipped (an account number or IBAN there is kept in ACCOUNT_NO). Columns are found by name in six
languages: date; description (with Counter Party in front when there is one); a debit + credit pair (Debit Amount
+ Credit Amount, Money out + Money in, Paid out + Paid in, Withdrawals + Deposits) or else a signed amount;
balance and type / CR-DR (optional). Amounts may use symbols, comma or dot decimals, parentheses, CR/DR or OD.
Dates: ISO, US or UK numeric, "5 Mar 2026", "Mar 5, 2026", Excel serials; with "auto" the day/month order is
inferred from values over 12 (else AMBIGUOUS) and should be confirmed. A row with no date and no amount under a
transaction is a wrapped description. For PDF statements, extract the table to CSV first.

Balance check: where a balance column exists, each row's balance should equal the previous balance plus the
amount. Breaks are listed (possible missing pages, edits or misread rows). Standard library only.
"""
import argparse, csv, json, os, re, sys, unicodedata, zipfile
import xml.etree.ElementTree as ET
from datetime import date, timedelta

COLS = {
    "date": ("transaction date", "posting date", "posted date", "date posted", "booking date", "date", "posted", "trans date", "txn date",
             "buchungstag", "buchungsdatum", "datum", "date operation", "date de l'operation", "fecha", "fecha operacion", "data operazione",
             "data", "boekdatum", "value date", "valuta", "date valeur"),
    "party": ("counter party", "counterparty"),
    "desc": ("description", "transaction description", "details", "narrative", "memo", "payee", "particulars", "reference", "name",
             "verwendungszweck", "libelle", "libelle de l'operation", "concepto", "descripcion", "descrizione", "causale", "omschrijving",
             "mededelingen", "transaction"),
    "amount": ("amount", "transaction amount", "value", "amt", "betrag", "umsatz", "montant", "importe", "importo", "bedrag"),
    "debit": ("debit", "debits", "withdrawal", "withdrawals", "paid out", "money out", "out", "soll", "cargo", "cargos", "addebiti", "af"),
    "credit": ("credit", "credits", "deposit", "deposits", "paid in", "money in", "in", "haben", "abono", "abonos", "accrediti", "bij"),
    "balance": ("balance", "running balance", "ledger balance", "available balance", "closing balance", "saldo", "solde", "kontostand"),
    "type": ("type", "cr/dr", "dr/cr", "transaction type", "debit/credit", "af bij", "af/bij"),
    "hint": ("category",),
}


def fold(x):
    return "".join(c for c in unicodedata.normalize("NFKD", str(x)) if not unicodedata.combining(c)).strip().lower()


def find_cols(header):
    """Exact header names first, then headers containing a known word (e.g. "Transaction details")."""
    h = [fold(x) for x in header]
    out = {}

    def find(key, exact):
        for n in COLS[key]:
            hit = [i for i, x in enumerate(h) if (x == n if exact else len(n) > 3 and re.search(r"\b" + re.escape(n) + r"\b", x))
                   and i not in out.values() and (key == "type" or x not in COLS["type"])]
            if hit:
                return hit[0]
    for k in ("debit", "credit"):  # a debit + credit pair wins over a signed amount
        i = find(k, True)
        out[k] = find(k, False) if i is None else i
    if None in out.values():
        out = {}
    for exact in (True, False):
        for key in COLS:
            if key not in out and not (key == "amount" and "debit" in out):
                i = find(key, exact)
                if i is not None:
                    out[key] = i
    return out


def money(s):
    if s is None:
        return None
    if isinstance(s, (int, float)):
        return float(s)
    t = str(s).strip().translate({0x2212: 45, 0x2013: 45, 0x2012: 45, 0xfe63: 45, 0xff0d: 45, 0xa0: 32, 0x202f: 32})
    if not t or t in ("-", "--"):
        return None
    neg = bool(t.startswith("(") and t.endswith(")") or re.match(r"^[^\d]*-", t) or t.endswith("-") or re.search(r"\b(?:DR|OD)\b|\d\s*D$", t, re.I))
    t = re.sub(r"(?i)\b(?:CR|DR|OD)\b|[^\d.,]", "", t)
    if re.search(r",\d{1,2}$", t) and t.rfind(",") > t.rfind("."):  # 1.234,56 or 12,5 (comma decimal)
        t = t.replace(".", "").replace(",", ".")
    t = t.replace(",", "")
    if not t or t == ".":
        return None
    v = float(t)
    return -v if neg else v


MONS = "jan feb mar apr may jun jul aug sep oct nov dec".split()


def parse_date(s, order):
    if isinstance(s, (int, float)) or re.match(r"^\d{5}(\.0+)?$", str(s).strip()):
        n = float(s)
        if 20000 < n < 80000:  # Excel serial date
            return date(1899, 12, 30) + timedelta(days=int(n))
    s = str(s).strip().replace("'", "/")
    m = re.match(r"^(\d{4})(\d{2})(\d{2})(?!\d)", s)  # 20260305 (OFX)
    if m:
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    m = re.match(r"^([A-Za-z]{3})[a-z]*\.? (\d{1,2}),? (\d{4})", s)  # Mar 5, 2026
    if m and m.group(1).lower() in MONS:
        return date(int(m.group(3)), MONS.index(m.group(1).lower()) + 1, int(m.group(2)))
    m = re.match(r"^(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})", s)
    if m:
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    m = re.match(r"^(\d{1,2})[-/.](\d{1,2})[-/.](\d{2,4})", s)
    if m:
        a, b, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        y += 2000 if y < 100 else 0
        d, mo = (a, b) if order == "dmy" else (b, a)
        return date(y, mo, d)
    m = re.match(r"^(\d{1,2})[ -]([A-Za-z]{3})[a-z]*[ -,]*(\d{2,4})", s)
    if m:
        y = int(m.group(3)); y += 2000 if y < 100 else 0
        return date(y, MONS.index(m.group(2).lower()) + 1, int(m.group(1)))
    raise ValueError(f"unreadable date '{s}'")


ACCOUNT_NO = {}  # file -> account number above the header
AMBIGUOUS = "mdy"  # order assumed when no date settles it; a calling script may set "dmy" (UK banks)


def infer_order(values):
    firsts, seconds = [], []
    for v in values:
        m = re.match(r"^(\d{1,2})[-/.](\d{1,2})[-/.]\d{2,4}", str(v).strip())
        if m:
            firsts.append(int(m.group(1))); seconds.append(int(m.group(2)))
    if any(x > 12 for x in firsts):
        return "dmy", "inferred UK day/month order (a first number above 12)"
    if any(x > 12 for x in seconds):
        return "mdy", "inferred US month/day order (a second number above 12)"
    if not firsts:
        return "mdy", None  # ISO or month-name dates: no ambiguity
    return AMBIGUOUS, f"ambiguous day/month order; assumed {'UK day/month' if AMBIGUOUS == 'dmy' else 'US month/day'}: confirm with --date-format"


def read_text(path):
    raw = open(path, "rb").read()
    for enc in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            pass


def xlsx_rows(path):
    z = zipfile.ZipFile(path); ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    shared = []
    if "xl/sharedStrings.xml" in z.namelist():
        shared = ["".join(t.text or "" for t in si.iter("{%s}t" % ns["m"])) for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", ns)]
    sheet = sorted(n for n in z.namelist() if re.match(r"xl/worksheets/sheet\d+\.xml$", n))[0]
    rows = []
    for r in ET.fromstring(z.read(sheet)).iter("{%s}row" % ns["m"]):
        row = {}
        for c in r.findall("m:c", ns):
            col = sum((ord(ch) - 64) * 26 ** k for k, ch in enumerate(reversed(re.match(r"[A-Z]+", c.get("r")).group())))
            t, v = c.get("t"), c.find("m:v", ns)
            if t == "inlineStr":
                val = "".join(x.text or "" for x in c.iter("{%s}t" % ns["m"]))
            elif v is None:
                val = ""
            elif t == "s":
                val = shared[int(v.text)]
            elif t in ("str", "b", "e"):
                val = v.text or ""
            else:
                val = float(v.text); val = int(val) if val.is_integer() and abs(val) > 20000 else val
            row[col] = val
        rows.append([row.get(k, "") for k in range(1, max(row, default=0) + 1)])
    return rows


def sgml(block, tag):
    m = re.search(r"<%s>([^<\r\n]*)" % tag, block, re.I)
    return m.group(1).strip() if m else ""


def read_ofx(text, name):
    out = []
    stmts = re.split(r"<STMTRS>|<CCSTMTRS>", text, flags=re.I)[1:] or [text]
    for k, st in enumerate(stmts):
        acct = sgml(st, "ACCTID")
        nm = name if len(stmts) == 1 else f"{name}-{acct[-4:] or k + 1}"
        txns = []
        for n, b in enumerate(re.findall(r"<STMTTRN>(.*?)(?=</STMTTRN>|<STMTTRN>|</BANKTRANLIST>)", st, re.I | re.S), start=1):
            nmv, memo = sgml(b, "NAME"), sgml(b, "MEMO")
            desc = memo if nmv and memo.startswith(nmv) else " ".join(x for x in (nmv, memo) if x)
            txns.append({"account": nm, "row": n, "date": parse_date(sgml(b, "DTPOSTED")[:8], "mdy").isoformat(), "description": desc,
                         "amount": round(money(sgml(b, "TRNAMT")), 2), "balance": None})
        bal = sgml(st.split("<LEDGERBAL>")[-1], "BALAMT") if "<LEDGERBAL>" in st.upper() else ""
        out.append((nm, txns, [], "OFX file: no running balance per row" + (f"; ledger balance {bal}" if bal else "")))
    return out


def read_qif(text, name, order):
    txns, n = [], 0
    recs = [r for r in re.split(r"\n\^\s*", text.replace("\r", "")) if r.strip()]
    dates = [re.search(r"^D(.*)$", r, re.M).group(1) for r in recs if re.search(r"^D", r, re.M)]
    if order == "auto":
        order, note = infer_order(d.replace("'", "/") for d in dates)
    else:
        note = None
    for r in recs:
        f = {ln[0]: ln[1:].strip() for ln in r.split("\n") if ln and not ln.startswith("!")}
        if "D" not in f or ("T" not in f and "U" not in f):
            continue
        n += 1
        txns.append({"account": name, "row": n, "date": parse_date(f["D"], order).isoformat(),
                     "description": " ".join(x for x in (f.get("P", ""), f.get("M", "")) if x), "amount": round(money(f.get("T") or f["U"]), 2), "balance": None})
    return [(name, txns, [], (note + "; " if note else "") + "QIF file: no running balance")]


def find_table(rows):
    for i, r in enumerate(rows[:25]):
        c = find_cols(r)
        if "date" in c and ("amount" in c or "debit" in c or "credit" in c):
            return i, c
    return None, None


def read_account(path, name, order_opt):
    try:  # CAMT, MT940 and API JSON (Plaid, FDX, UK Open Banking, GoCardless) live in bank_formats.py
        from bank_formats import read_feed
        feed = read_feed(path)
    except ImportError:
        feed = None
    if feed is not None:
        return feed
    ext = os.path.splitext(path)[1].lower()
    if ext in (".xlsx", ".xlsm"):
        rows = xlsx_rows(path)
    elif ext == ".xls":
        sys.exit(f"{path}: old .xls workbooks aren't supported; save it as .xlsx or CSV")
    else:
        text = read_text(path)
        if re.search(r"<INVSTMTRS>", text, re.I) and not re.search(r"<STMTRS>|<CCSTMTRS>", text, re.I):
            sys.exit(f"{path}: an investment or retirement account statement (OFX INVSTMTRS), not a bank account; leave it out")
        if re.search(r"<STMTTRN>", text, re.I):
            return read_ofx(text, name)
        if re.match(r"\s*!Type:", text, re.I):
            return read_qif(text, name, order_opt)
        best = None
        for d in (",", ";", "\t", "|"):
            rows = list(csv.reader(text.splitlines(), delimiter=d))
            hi, c = find_table(rows)
            if hi is not None and (best is None or len(c) > len(best[2])):
                best = (rows, hi, c)
        if best is None:
            sys.exit(f"{path}: couldn't find a header row with a date and an amount or debit/credit columns")
        rows = best[0]
    hi, c = find_table(rows)
    if hi is None:
        sys.exit(f"{path}: couldn't find a header row with a date and an amount or debit/credit columns")
    cell = lambda r, k: r[c[k]] if k in c and len(r) > c[k] else ""
    m = re.search(r"(?i)\b(?:iban|account(?: number| no\.?)?|acct|a/c|konto(?:nummer)?)\W+([A-Z]{2}\d\d(?: ?[A-Z\d]{4}){2,7}(?: ?\d{1,3})?|\d[\d -]{5,})",
                  "\n".join(",".join(map(str, r)) for r in rows[:hi]))
    if m:
        ACCOUNT_NO[path] = m.group(1).strip(" -")
    body = [r for r in rows[hi + 1:] if any(str(x).strip() for x in r)]
    note = None
    order = order_opt
    if order == "auto":
        order, note = infer_order(cell(r, "date") for r in body)
    txns, skipped, last = [], [], None
    for n, r in enumerate(body, start=hi + 2):
        try:
            d = parse_date(cell(r, "date"), order)
        except (ValueError, IndexError):
            d = None
        if "amount" in c:
            amt = money(cell(r, "amount"))
            if amt is not None and "type" in c and re.match(r"(?i)^\s*(dr|debit|d|af|s|soll)\s*$", str(cell(r, "type"))) and amt > 0:
                amt = -amt
        else:
            dr, cr = money(cell(r, "debit")), money(cell(r, "credit"))
            amt = (abs(cr) if cr else 0) - (abs(dr) if dr else 0) if (dr or cr) else None
        desc = re.sub(r"\s+", " ", " — ".join(dict.fromkeys(x for x in (str(cell(r, "party")).strip(), str(cell(r, "desc")).strip()) if x))).strip()
        if (d is None and amt is None and desc and last == n - 1 and txns and not str(cell(r, "balance")).strip()
                and not re.search(r"(?i)balance|\btotals?\b|brought forward|carried forward|\b[bc]/f\b|saldo|solde|^page \d", desc)):  # wrapped description
            txns[-1]["description"] = (txns[-1]["description"] + " " + desc).strip()
            txns[-1]["wrapped"] = txns[-1].get("wrapped", 0) + 1
            last = n; continue
        if d is None or amt is None:
            skipped.append(n); continue
        bal = money(cell(r, "balance")) if "balance" in c else None
        txns.append({"account": name, "row": n, "date": d.isoformat(), "description": desc, "amount": round(amt, 2), "balance": bal,
                     "hint": str(cell(r, "hint")).strip()})
        last = n
    return [(name, txns, skipped, note)]


def balance_breaks(txns):
    """Check running balances in file order (and in reverse, for newest-first exports)."""
    have = [t for t in txns if t["balance"] is not None]
    if len(have) < 2:
        return [], None

    def breaks(seq):
        out = []
        for p, t in zip(seq, seq[1:]):
            exp = round(p["balance"] + t["amount"], 2)
            if abs(exp - t["balance"]) > 0.015:
                out.append({"row": t["row"], "date": t["date"], "expected": exp, "shown": t["balance"], "difference": round(t["balance"] - exp, 2)})
        return out
    fwd, rev = breaks(have), breaks(have[::-1])
    return (fwd, "oldest first") if len(fwd) <= len(rev) else (rev, "newest first")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("statements", nargs="+"); ap.add_argument("--account-names")
    ap.add_argument("--out", default="transactions.json"); ap.add_argument("--date-format", default="auto", choices=["auto", "dmy", "mdy", "ymd"])
    a = ap.parse_args()
    names = [x.strip() for x in a.account_names.split(",")] if a.account_names else [os.path.splitext(os.path.basename(p))[0] for p in a.statements]
    if len(names) != len(a.statements):
        sys.exit("--account-names needs one name per statement file")
    allt, accounts = [], []
    for path, base in zip(a.statements, names):
        for name, txns, skipped, note, *stmt in read_account(path, base, a.date_format):
            brk, order = balance_breaks(txns) if not stmt or stmt[0] is None else (stmt[0], "statement")
            txns_sorted = sorted(txns, key=lambda t: (t["date"], t["row"] if order != "newest first" else -t["row"]))
            ds = [t["date"] for t in txns_sorted]
            accounts.append({"account": name, "file": os.path.basename(path), "transactions": len(txns), "from": ds[0] if ds else None,
                             "to": ds[-1] if ds else None, "has_balance": any(t["balance"] is not None for t in txns),
                             "file_order": order, "date_note": note, "rows_skipped": skipped, "balance_breaks": brk,
                             "wrapped_descriptions": sum(t.pop("wrapped", 0) for t in txns)})
            allt += txns_sorted
    for i, t in enumerate(allt):
        t["id"] = f"t{i:05d}"
    json.dump({"accounts": accounts, "transactions": allt}, open(a.out, "w", encoding="utf-8"), indent=1)
    for x in accounts:
        print(f"{x['account']}: {x['transactions']} transactions {x['from']} to {x['to']}"
              + (f"; {len(x['balance_breaks'])} balance break(s)" if x["balance_breaks"] else "; balances reconcile" if x["has_balance"] else "; no balance column")
              + (f"; {len(x['rows_skipped'])} row(s) skipped" if x["rows_skipped"] else "") + (f"; {x['date_note']}" if x["date_note"] else ""))
    print(f"Written {a.out}")


if __name__ == "__main__":
    main()
