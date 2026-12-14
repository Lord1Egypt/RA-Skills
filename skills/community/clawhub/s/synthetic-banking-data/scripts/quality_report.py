#!/usr/bin/env python3
"""Score how closely a generated bank matches a real transaction sample, column by column, and check no real row was copied.

    python quality_report.py real_sample.csv bank/transactions.csv [--out quality.json]

Compares the columns both files share after the same name matching gen_bank.py --calibrate uses (amount, category,
channel, direction) plus hour of day from the timestamp. If SDMetrics (github.com/sdv-dev/SDMetrics, MIT) is installed,
its single-table QualityReport is used, so the score is the same one SDV users already quote. Otherwise the same
column-shape metrics are computed here: KSComplement for numbers (1 - Kolmogorov-Smirnov distance) and TVComplement
for categories (1 - total variation distance); 1.0 means identical distributions. Also reports the share of
synthetic rows that exactly repeat a real row on these columns (should be no higher than chance for
these coarse columns; the report prints the rate between two halves of the real sample as the chance level). Needs numpy
and pandas, like gen_bank.py.
"""
import argparse, importlib.util, json, os, sys
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("gen_bank", os.path.join(HERE, "gen_bank.py"))
gb = importlib.util.module_from_spec(spec); spec.loader.exec_module(gb)


def prepare(path):
    df = gb.load_sample(path)
    if "amount" not in df or "category" not in df:
        sys.exit(f"{path}: needs an amount and a category column")
    out = pd.DataFrame({"amount": df["amount"].abs().astype(float), "category": df["category"].astype(str)})
    for c in ("channel", "direction"):
        if c in df:
            out[c] = df[c].astype(str).str.lower()
    if "timestamp" in df:
        out["hour"] = pd.to_datetime(df["timestamp"], errors="coerce").dt.hour.astype("Int64").astype(str)
    return out


def ks_complement(a, b):
    a, b = np.sort(a.dropna().values), np.sort(b.dropna().values)
    grid = np.concatenate([a, b])
    return 1 - float(np.max(np.abs(np.searchsorted(a, grid, side="right") / len(a) - np.searchsorted(b, grid, side="right") / len(b))))


def tv_complement(a, b):
    pa, pb = a.value_counts(normalize=True), b.value_counts(normalize=True)
    return 1 - 0.5 * float(sum(abs(pa.get(k, 0) - pb.get(k, 0)) for k in set(pa.index) | set(pb.index)))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("real"); ap.add_argument("synthetic"); ap.add_argument("--out", default="quality.json")
    a = ap.parse_args()
    real, syn = prepare(a.real), prepare(a.synthetic)
    cols = [c for c in real.columns if c in syn.columns]
    real, syn = real[cols], syn[cols]
    real = real[~real["category"].isin(gb.RECURRING)]; syn = syn[~syn["category"].isin(gb.RECURRING)]  # scheduled rows aren't calibrated
    res = {"columns": cols, "rows": {"real": len(real), "synthetic": len(syn)}}
    try:
        from sdmetrics.reports.single_table import QualityReport
        meta = {"columns": {c: {"sdtype": "numerical" if c == "amount" else "categorical"} for c in cols}}
        rep = QualityReport(); rep.generate(real, syn, meta, verbose=False)
        res["engine"] = "SDMetrics QualityReport"
        res["overall"] = round(float(rep.get_score()), 4)
        det = rep.get_details("Column Shapes")
        res["column_shapes"] = {r["Column"]: round(float(r["Score"]), 4) for _, r in det.iterrows()}
        res["properties"] = {r["Property"]: round(float(r["Score"]), 4) for _, r in rep.get_properties().iterrows()}
    except ImportError:
        res["engine"] = "built-in (KSComplement / TVComplement)"
        res["column_shapes"] = {c: round(ks_complement(real[c], syn[c]) if c == "amount" else tv_complement(real[c], syn[c]), 4) for c in cols}
        res["overall"] = round(float(np.mean(list(res["column_shapes"].values()))), 4)
    key = lambda d: set(map(tuple, d.assign(amount=d["amount"].round(2)).astype(str).values))
    half = real.sample(frac=1, random_state=0)  # same-size comparisons: synthetic vs half the real sample, and real half vs real half
    h1, h2 = half.iloc[: len(half) // 2], half.iloc[len(half) // 2:]
    s1 = syn.sample(n=min(len(h1), len(syn)), random_state=0)
    res["exact_row_repeats"] = round(len(key(s1) & key(h2)) / max(len(s1), 1), 4)
    res["chance_repeats_real_vs_real"] = round(len(key(h1) & key(h2)) / max(len(h1), 1), 4)
    json.dump(res, open(a.out, "w"), indent=1)
    print(f"{res['engine']}: overall {res['overall']:.1%}")
    for c, v in res["column_shapes"].items():
        print(f"  {c:10} {v:.1%}")
    print(f"synthetic rows that exactly repeat a real row on these columns: {res['exact_row_repeats']:.2%} "
          f"(two halves of the real sample repeat each other {res['chance_repeats_real_vs_real']:.2%}: that much is chance)")


if __name__ == "__main__":
    main()
