#!/usr/bin/env python3
"""Add labelled money-laundering patterns to a bank made by gen_bank.py.

    python aml_patterns.py bank/ --cases 20 [--types fan_out,fan_in,cycle,...] [--structuring 0.5] [--seed 1]

Patterns (the eight used by IBM's AMLSim and AMLworld): fan_out (one account pays many), fan_in (many pay one),
cycle (money returns to where it started), scatter_gather (fan out to intermediaries who all pay one account),
gather_scatter (fan in to a hub that fans out), bipartite (a group of senders pays a group of receivers), stack
(two bipartite layers in a row), random (a chain through several accounts that doesn't come back).

Each case uses the bank's own checking accounts as the mules and intermediaries (the accounts a monitoring model
has to flag), with accounts at other banks ("X" + bank code + number) where money enters or leaves. Intermediaries
keep a small cut (1-3%) and pass the rest on within hours or days. With --structuring, a share of cases starts with
cash deposits kept just under 10,000 (placement), the classic way to avoid a currency transaction report; this applies to fan_out and fan_in cases.

Writes, in the same folder: transactions.csv with every new row labelled (is_laundering = 1, aml_pattern,
aml_case_id; existing rows get is_laundering = 0), aml_cases.csv (one line per case: pattern, accounts, dates,
amount) and the counts in manifest.json. Each transfer between two of the bank's accounts appears twice, as the
sender's debit and the receiver's credit, with counterparty_id pointing at the other account. Standard library only.
"""
import argparse, csv, json, os, random
from datetime import datetime, timedelta

TYPES = ["fan_out", "fan_in", "cycle", "scatter_gather", "gather_scatter", "bipartite", "stack", "random"]
FMT = "%Y-%m-%d %H:%M:%S"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("bank"); ap.add_argument("--cases", type=int, default=20); ap.add_argument("--types", default=",".join(TYPES))
    ap.add_argument("--structuring", type=float, default=0.4, help="share of cases that start with cash deposits under 10,000")
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    rnd = random.Random(a.seed)
    types = [t.strip() for t in a.types.split(",") if t.strip()]
    bad = [t for t in types if t not in TYPES]
    if bad:
        raise SystemExit(f"unknown pattern(s) {bad}; choose from {TYPES}")
    tp = os.path.join(a.bank, "transactions.csv")
    rows = list(csv.DictReader(open(tp, newline="")))
    if rows and "is_laundering" in rows[0] and any(r["is_laundering"] == "1" for r in rows):
        raise SystemExit("this bank already has laundering cases; generate a fresh bank to add more")
    accts = [r for r in csv.DictReader(open(os.path.join(a.bank, "accounts.csv"), newline="")) if r["type"] == "checking"]
    owner = {r["account_id"]: r["customer_id"] for r in accts}
    fraud = {r["account_id"] for r in rows if r.get("is_fraud") == "1"}
    pool = [x for x in owner if x not in fraud]
    ts = sorted(r["timestamp"] for r in rows)
    t_start, t_end = datetime.strptime(ts[0], FMT), datetime.strptime(ts[-1], FMT)
    used, new, cases = set(), [], []
    ext = lambda: f"X{rnd.choice(['011', '021', '026', '031', '044', '061', '071', '081', '091', '111', '121'])}{rnd.randint(10**7, 10**8 - 1)}"

    def take(n):
        free = [x for x in pool if x not in used] or pool
        pick = rnd.sample(free, min(n, len(free)))
        used.update(pick)
        return pick

    def move(case, src, dst, amt, when, fmt):
        """One transfer: a debit row for a bank account sender, a credit row for a bank account receiver."""
        amt = round(amt, 2)
        chan = "wire" if fmt == "Wire" else "ach"
        for acct, direction, cat, other in ((src, "debit", "transfer_out", dst), (dst, "credit", "transfer_in", src)):
            if acct in owner:
                new.append({"account_id": acct, "customer_id": owner[acct], "timestamp": when.strftime(FMT), "amount": f"{amt:.2f}",
                            "direction": direction, "category": cat, "channel": chan, "counterparty_id": other,
                            "aml_pattern": case["pattern"], "aml_case_id": case["id"]})
        case["edges"] += 1

    def cash_in(case, acct, total, when):
        left = total
        while left > 1:
            d = min(left, rnd.uniform(9000, 9900))
            when += timedelta(hours=rnd.uniform(2, 30))
            new.append({"account_id": acct, "customer_id": owner[acct], "timestamp": when.strftime(FMT), "amount": f"{d:.2f}",
                        "direction": "credit", "category": "cash_deposit", "channel": "branch", "counterparty_id": "",
                        "aml_pattern": case["pattern"], "aml_case_id": case["id"]})
            left -= d
        return when

    span = max((t_end - t_start).days - 12, 1)
    for k in range(a.cases):
        pat = types[k % len(types)]
        case = {"id": f"L{k + 1:05d}", "pattern": pat, "amount": 0.0, "edges": 0}
        when = t_start + timedelta(days=rnd.uniform(0, span), hours=rnd.uniform(0, 23))
        start = when
        fmt = rnd.choice(["ACH", "Wire", "ACH"])
        total = round(rnd.uniform(15000, 120000), -2)
        cut = lambda v: v * (1 - rnd.uniform(0.01, 0.03))
        step = lambda w: w + timedelta(hours=rnd.uniform(1, 40))
        n = rnd.randint(4, 8)
        structured = rnd.random() < a.structuring and pat in ("fan_out", "fan_in")  # cash placement starts these two
        if pat == "fan_out":
            src, dsts = take(1)[0], [ext() if rnd.random() < 0.4 else x for x in take(n)]
            if structured:
                when = cash_in(case, src, total, when)
            else:
                move(case, ext(), src, total, when, fmt)
            for d in dsts:
                when = step(when); move(case, src, d, cut(total) / n, when, fmt)
            members = [src] + dsts
        elif pat == "fan_in":
            srcs, dst = take(n), take(1)[0]
            for s in srcs:
                share = total / n
                if structured:
                    when = cash_in(case, s, share, when)
                else:
                    move(case, ext(), s, share, when, fmt)
                when = step(when); move(case, s, dst, cut(share), when, fmt)
            when = step(when); move(case, dst, ext(), cut(total * 0.95), when, "Wire")
            members = srcs + [dst]
        elif pat in ("cycle", "random"):
            chain = take(n)
            entry = ext()
            move(case, entry, chain[0], total, when, fmt); amt = total
            for x, y in zip(chain, chain[1:] + ([chain[0]] if pat == "cycle" else [ext()])):
                when = step(when); amt = cut(amt); move(case, x, y, amt, when, fmt)
            members = [entry] + chain
        elif pat in ("scatter_gather", "gather_scatter", "bipartite", "stack"):
            mids = take(n)
            if pat == "scatter_gather":
                src, dst = take(1)[0], take(1)[0]
                move(case, ext(), src, total, when, fmt)
                for m in mids:
                    when = step(when); move(case, src, m, total / n, when, fmt)
                for m in mids:
                    when = step(when); move(case, m, dst, cut(total / n), when, fmt)
                members = [src] + mids + [dst]
            elif pat == "gather_scatter":
                hub, outs = take(1)[0], [ext() if rnd.random() < 0.5 else x for x in take(rnd.randint(3, 6))]
                for m in mids:
                    move(case, ext(), m, total / n, when, fmt); when = step(when); move(case, m, hub, cut(total / n), when, fmt)
                for o in outs:
                    when = step(when); move(case, hub, o, cut(total * 0.97) / len(outs), when, fmt)
                members = mids + [hub] + outs
            else:
                layers = [mids[:max(2, n // 2)], mids[max(2, n // 2):] or take(2)]
                if pat == "stack":
                    layers.append(take(rnd.randint(2, 4)))
                for s in layers[0]:
                    move(case, ext(), s, total / len(layers[0]), when, fmt)
                for la, lb in zip(layers, layers[1:]):
                    for s in la:
                        for d in rnd.sample(lb, rnd.randint(1, len(lb))):
                            when = step(when); move(case, s, d, cut(total / len(la) / len(lb)), when, fmt)
                members = [x for la in layers for x in la]
        case.update(accounts=";".join(members), bank_accounts=sum(1 for m in members if m in owner), start=start.strftime(FMT),
                    end=when.strftime(FMT), structured=structured, amount=total)
        cases.append(case)
    base = int(max(r["transaction_id"][1:] for r in rows)) if rows else 0
    for i, r in enumerate(sorted(new, key=lambda r: r["timestamp"])):
        r["transaction_id"] = f"T{base + i + 1:09d}"
    cols = list(rows[0].keys()) + [c for c in ("is_laundering", "aml_pattern", "aml_case_id") if c not in rows[0]]
    for r in rows:
        r.setdefault("is_laundering", "0"); r.setdefault("aml_pattern", ""); r.setdefault("aml_case_id", "")
    for r in new:
        r.update(is_laundering="1", is_fraud=r.get("is_fraud", "0"), fraud_type="", fraud_case_id="", merchant_id="", merchant_country="",
                 device_id="", ip_country="")
    allr = sorted(rows + new, key=lambda r: r["timestamp"])
    with open(tp, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore"); w.writeheader(); w.writerows(allr)
    with open(os.path.join(a.bank, "aml_cases.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["id", "pattern", "accounts", "bank_accounts", "start", "end", "amount", "edges", "structured"])
        w.writeheader(); w.writerows(cases)
    mp = os.path.join(a.bank, "manifest.json")
    man = json.load(open(mp)) if os.path.exists(mp) else {}
    man["aml"] = {"cases": len(cases), "rows": len(new), "by_pattern": {p: sum(1 for c in cases if c["pattern"] == p) for p in types},
                  "structured_cases": sum(1 for c in cases if c["structured"]), "seed": a.seed}
    json.dump(man, open(mp, "w"), indent=1)
    print(f"Added {len(cases)} laundering case(s), {len(new)} labelled rows ({man['aml']['structured_cases']} starting with cash under 10,000)")


if __name__ == "__main__":
    main()
