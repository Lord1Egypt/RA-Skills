#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
localization-release-copilot :: deterministic extract + locale-aware diff.

Reads a SOURCE draft and one or more TARGET-language versions, extracts
numbers (locale-normalized), proper nouns, source attributions, and optional
glossary terms, then reports what the target dropped or changed.

The checker is LOCALE-AWARE: 8.3亿 == 830M, 117亿 == 11.7B, 1.5亿 == 150M
are treated as EQUIVALENT, not mismatches.

Outputs 01-extracted-claims.json (consumed by the LLM diff-matrix step).
"""
import argparse
import json
import re
import sys

# ---- magnitude normalization -------------------------------------------------
ZH_UNIT = {"亿": 1e8, "万": 1e4}
EN_UNIT = {"billion": 1e9, "b": 1e9, "million": 1e6, "m": 1e6,
           "thousand": 1e3, "k": 1e3, "亿": 1e8, "万": 1e4}


CURRENCY = {"us$":"USD", "hk$":"HKD", "€":"EUR", "£":"GBP", "人民币":"CNY", "美元":"USD", "欧元":"EUR", "港元":"HKD"}
MAGNITUDE = re.compile(
    r"(?<![A-Z0-9_.,+\-$€£¥￥])(?:(?P<prefix>USD|CNY|RMB|EUR|GBP|HKD|US\$|HK\$|[$€£¥￥])\s*)?"
    r"(?P<value>[+-]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?)\s*"
    r"(?P<unit>[亿万%％]|(?:billion|million|thousand|[bmk])\b)"
    r"(?:\s*(?P<suffix>人民币|美元|欧元|港元|USD\b|CNY\b|RMB\b|EUR\b|GBP\b|HKD\b))?", re.I
)


def currency_key(value):
    if not value:
        return None
    return CURRENCY.get(value.lower(), "CNY" if value.upper() == "RMB" else value.upper())


def extract_numbers(text):
    """Return candidate magnitudes with the explicitly indicated dimension."""
    out = []
    for match in MAGNITUDE.finditer(text):
        literal = match['unit']
        unit = literal.lower()
        amount = float(match['value'].replace(',', ''))
        first, last = (currency_key(match[k]) for k in ('prefix', 'suffix'))
        if first and last and first != last:
            kind = ('money', 'AMBIGUOUS')
        elif unit in ('%', '％'):
            kind = ('percent', '')
        elif first or last:
            kind = ('money', first or last)
        else:
            kind = ('quantity', '')
        multiplier = 1 if kind[0] == 'percent' else EN_UNIT[unit]
        out.append({'raw':match[0], 'canonical':amount * multiplier, 'unit':literal,
                    'lang':'zh' if unit in ZH_UNIT else 'any' if kind[0] == 'percent' else 'en',
                    'dimension':kind[0], 'currency':kind[1] or None})
    return out


def num_match(source, targets):
    """No domain rounding tolerance: this is a candidate rather than claim-level proof."""
    from math import isclose, isfinite
    if source['currency'] in ('AMBIGUOUS', '$', '¥', '￥') or not isfinite(source['canonical']):
        return False
    return any(source['dimension'] == row['dimension'] and source['currency'] == row['currency']
               and isclose(source['canonical'], row['canonical'], rel_tol=1e-12, abs_tol=0)
               for row in targets)


def extract_attributions(text):
    """Heuristic (org, year) tuples. Works for ZH '（Org, 2024）' and EN 'Org (2024)'."""
    tuples = []
    # ZH full-width or half-width paren with a year
    for m in re.finditer(r"[（(]([^（）()]{2,40}?),?\s*((?:19|20)\d{2})[）)]", text):
        org = m.group(1).strip()
        year = m.group(2)
        if org:
            tuples.append({"org": org, "year": year, "raw": m.group(0)})
    # EN: Capitalized Org immediately preceding a year in parens
    for m in re.finditer(r"([A-Z][A-Za-z0-9 .&]{2,30}?)\s*\(((?:19|20)\d{2})\)", text):
        tuples.append({"org": m.group(1).strip(), "year": m.group(2),
                       "raw": m.group(0)})
    # bare year tokens (to detect year presence even without org capture)
    years = re.findall(r"(?:19|20)\d{2}", text)
    return tuples, sorted(set(years))


def extract_entities(text):
    """Heuristic proper nouns: quoted phrases + Capitalized sequences (EN) + 【】/引号 terms (ZH)."""
    ents = set()
    # quoted / bracketed
    for m in re.finditer(r"[“\"'『【]([^”\"'』】]{2,40})[”\"'』】]", text):
        ents.add(m.group(1).strip())
    # EN capitalized sequences (2+ words, filter common sentence starts handled loosely)
    for m in re.finditer(r"\b([A-Z][a-z]+(?:\s+[A-Z][a-z0-9]+){1,4})\b", text):
        ents.add(m.group(1).strip())
    return sorted(ents)


def check_glossary(src, tgt, glossary):
    rows = []
    for g in glossary:
        st = g.get("source_term", "")
        tt = g.get("target_term", "")
        mand = g.get("mandatory", False)
        rows.append({
            "source_term": st,
            "target_term": tt,
            "mandatory": mand,
            "source_present": (st in src) if st else None,
            "target_present": (tt in tgt) if tt else None,
            "violation": bool(mand and tt and tt not in tgt),
        })
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", required=True)
    ap.add_argument("--targets", nargs="+", required=True)
    ap.add_argument("--labels", nargs="+", default=None)
    ap.add_argument("--glossary", default=None, help="optional JSON file of term pairs")
    ap.add_argument("--output", required=True)
    args = ap.parse_args()

    def read(p):
        with open(p, encoding="utf-8") as f:
            return f.read()

    src = read(args.source)
    src_nums = extract_numbers(src)
    src_attr, src_years = extract_attributions(src)
    src_ents = extract_entities(src)

    glossary = []
    if args.glossary:
        glossary = json.load(open(args.glossary, encoding="utf-8"))

    files = {}
    number_diffs = []
    attr_diffs = []
    gloss_rows = []

    for i, tp in enumerate(args.targets):
        label = (args.labels[i] if args.labels and i < len(args.labels)
                 else f"target_{i+1}")
        tgt = read(tp)
        tgt_nums = extract_numbers(tgt)
        tgt_attr, tgt_years = extract_attributions(tgt)
        tgt_ents = extract_entities(tgt)
        # Candidate-only comparison: claim alignment and contextual units require human review.
        for sn in src_nums:
            if not num_match(sn, tgt_nums):
                number_diffs.append({
                    "dimension": "number",
                    "source_raw": sn["raw"],
                    "source_canonical": sn["canonical"],
                    "target_label": label,
                    "target_found": False,
                    "note": "source number not found (locale-normalized) in target",
                })
        # attribution diff: org AND year must both survive; dropping either is P1
        for sa in src_attr:
            org_ok = sa["org"] in tgt
            year_ok = sa["year"] in tgt_years
            if not (org_ok and year_ok):
                attr_diffs.append({
                    "dimension": "attribution",
                    "source_raw": sa["raw"],
                    "target_label": label,
                    "org_found": org_ok,
                    "year_found": year_ok,
                    "note": ("source attribution fully missing in target"
                             if not org_ok and not year_ok else
                             "attribution partially missing — org may be a translated"
                             " form; LLM diff step must verify before flagging P1"),
                })
        if glossary:
            gloss_rows.extend([
                {**r, "target_label": label} for r in check_glossary(src, tgt, glossary)
            ])

        files[label] = {
            "path": tp,
            "numbers": tgt_nums,
            "attributions": tgt_attr,
            "years_present": tgt_years,
            "entities_count": len(tgt_ents),
        }

    result = {
        "source": {
            "path": args.source,
            "numbers": src_nums,
            "attributions": src_attr,
            "years_present": src_years,
            "entities": src_ents,
        },
        "targets": files,
        "number_diffs": number_diffs,
        "attribution_diffs": attr_diffs,
        "glossary_compliance": gloss_rows,
        "meta": {
            "locale_aware": True,
            "equivalent_examples": ["8.3亿==830M", "117亿==11.7B", "1.5亿==150M"],
        },
    }
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(f"wrote {args.output}")
    print(f"  source numbers: {len(src_nums)}  target files: {len(args.targets)}")
    print(f"  number diffs: {len(number_diffs)}  attribution diffs: {len(attr_diffs)}  "
          f"glossary violations: {sum(1 for r in gloss_rows if r.get('violation'))}")


if __name__ == "__main__":
    main()
