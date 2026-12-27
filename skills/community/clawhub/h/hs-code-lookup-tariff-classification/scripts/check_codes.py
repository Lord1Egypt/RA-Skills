#!/usr/bin/env python3
"""Check HTS codes against the schedule and against what the product description says: for a finished worksheet,
a catalog's existing codes, or the lines of a commercial invoice.

    python check_codes.py worksheet.csv [--hts hts.json] [--rulings rulings/] [--code-column code] [--out checked]
                          [--strict]

For every row with a code:
- the code is a reportable 10-digit line in this schedule (a 6 or 8-digit code lists the lines to choose from;
  a code that isn't there is usually an old statistical suffix or a typo), and isn't Chapter 98 or 99;
- the general duty rate, the special programs, and Chapter 99 provisions its footnotes point to;
- the description doesn't contradict the code: the material that predominates (a "100% cotton" shirt under
  "of man-made fibers"), knitted against woven (Chapter 61 is knitted, 62 is not), men's against women's;
- the same product doesn't carry two codes, and a change from the code already in use is shown;
- each ruling cited (column 'rulings') was fetched, names this code or a near one, and isn't revoked.
Writes <out>.csv (the input plus the check columns) and <out>.md (problems first). --strict exits with 2 when there
are errors, for a CI job or a spreadsheet gate. Standard library only.
"""
import argparse, csv, io, os, re, sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hts_data import digits, find_schedule, fmt
from rulings import NUM, agree, load_dir
from textmatch import MATERIALS, chief_material, compatible, construction, gender, materials

LABELS = dict({g: label for g, label, _ in MATERIALS}, base_metal="base metal")

CODE_COLS = ("code", "hts", "hts code", "hts_code", "hs code", "hs_code", "tariff number", "tariff code",
             "harmonized code", "harmonized system code", "existing_code", "commodity code", "hts number")
TEXT_COLS = ("title", "name", "product", "description", "item", "goods description", "description of goods",
             "material_stated", "material", "composition", "fabric")


from code_hints import sub_materials, suggest_material, suggest_gender, not_for  # noqa: E402,F401


KNIT_WOVEN = {"6101": "6201", "6102": "6202", "6103": "6203", "6104": "6204", "6105": "6205", "6106": "6206",
              "6107": "6207", "6108": "6208", "6111": "6209", "6112": "6211", "6114": "6211", "6116": "6216", "6117": "6217"}
WOVEN_KNIT = {v: k for k, v in KNIT_WOVEN.items() if k not in ("6114",)}












def check_row(s, code, text, rulings_cell, rulings_db, origin=""):
    errors, warnings, info = [], [], {}
    c = digits(code)
    info["code"] = fmt(c)
    if not c:
        return ["no code"], [], info
    if c[:2] in ("98", "99"):
        errors.append(f"Chapter {c[:2]} is for special provisions and additional duties, not the product's classification")
    ln = s.get(c)
    if ln is None and len(c) < 10 and s.reportable_under(c):
        under = s.reportable_under(c)
        ln = s.reportable[under[0]] if len(under) == 1 else None
        errors.append(f"{len(c)} digits: not a line you can enter; " + (f"enter {fmt(under[0])}" if len(under) == 1 else
                      "choose one of " + ", ".join(fmt(x) for x in under[:8]) + (" ..." if len(under) > 8 else "")))
        if ln is None:
            return errors, warnings, info
    elif ln is None:
        under = s.reportable_under(c[:8]) or s.reportable_under(c[:6])
        errors.append("not in this schedule (an old statistical suffix or a typo)"
                      + (f"; lines under {fmt(c[:8] if s.reportable_under(c[:8]) else c[:6])}: "
                         + ", ".join(fmt(x) for x in under[:6]) + (" ..." if len(under) > 6 else "") if under else ""))
        return errors, warnings, info
    elif not s.is_reportable(c) and c[:2] not in ("98", "99"):
        under = s.reportable_under(c)
        errors.append(f"{len(c)} digits: not a line you can enter; choose one of " + ", ".join(fmt(x) for x in under[:8])
                      + (" ..." if len(under) > 8 else ""))
    rate, _ = s.rate(ln)
    info.update(hs6=fmt(c[:6]), general=rate, special=s.special(ln)[:120],
                path=" > ".join(p.rstrip(":") for p in ln.path),
                chapter99="; ".join(x["code"] + (f" ({x['rate'][:50]})" if x["rate"] else "") + not_for(x, origin)
                                    for x in s.chapter99(ln)))
    # does the description contradict the code?
    low = text.lower()
    cm = chief_material(low)
    sm = sub_materials(ln.path)
    sub_text = " ".join(ln.path[1:]).lower()
    groups = {m[0] for m in materials(low)}
    if cm:
        if sm and not compatible(cm[0], sm) and len(groups) > 1:
            warnings.append(f"material: the description names several materials ({', '.join(sorted(LABELS.get(g, g) for g in groups))}); "
                            f"the code is for {', '.join(sorted(LABELS.get(g, g) for g in sm))}: check which one gives the "
                            "essential character (a covering fabric or film usually doesn't)")
        elif sm and not compatible(cm[0], sm):
            named = ", ".join(sorted(LABELS.get(g, g) for g in sm))
            fix = suggest_material(s, ln, c, cm[0])
            errors.append(f"material: the description says {cm[1]}" + (f" ({cm[2]:g}%)" if cm[2] else "")
                          + f", the code is for {named}" + (f"; for {cm[1]} see {fmt(fix)}" if fix else ""))
        elif cm[0] == "cotton" and "other textile materials" in sub_text:
            errors.append("material: the description says cotton, the code is under 'of other textile materials'")
    con = construction(low)
    either = "whether or not knitted" in " ".join(ln.path).lower()
    if either:
        pass
    elif c[:2] == "61" and con == "woven":
        errors.append("construction: the description says woven, Chapter 61 is for knitted or crocheted garments"
                      + (f"; the woven equivalent is heading {KNIT_WOVEN[c[:4]]}" if c[:4] in KNIT_WOVEN else " (woven: Chapter 62)"))
    elif c[:2] == "62" and con == "knit":
        errors.append("construction: the description says knitted, Chapter 62 is for garments not knitted"
                      + (f"; the knitted equivalent is heading {WOVEN_KNIT[c[:4]]}" if c[:4] in WOVEN_KNIT else " (knitted: Chapter 61)"))
    g = gender(low)
    path_l = " ".join(ln.path).lower()
    if g == "women" and re.search(r"\bmen's or boys'|\bmen's\b(?! or)|\bboys'", sub_text + " " + ln.path[0].lower()) \
            and not re.search(r"women|girls", ln.path[0].lower() + sub_text):
        fix = suggest_gender(s, ln, c, "women")
        errors.append("gender: the description says women's or girls', the code is for men's or boys'"
                      + (f"; the women's line is {fmt(fix)}" if fix else ""))
    if g == "men" and re.search(r"women's or girls'|\bwomen's\b|\bgirls'", ln.path[0].lower() + " " + sub_text) \
            and not re.search(r"\bmen's or boys'|\bmen's\b(?! or)", ln.path[0].lower()):
        fix = suggest_gender(s, ln, c, "men")
        errors.append("gender: the description says men's or boys', the code is for women's or girls'"
                      + (f"; the men's line is {fmt(fix)}" if fix else ""))
    if g == "unisex" and c[:2] in ("61", "62") and "men's or boys'" in path_l:
        warnings.append("unisex: Chapters 61 and 62 put garments that can't be told apart as men's or women's under women's or girls'")
    # rulings cited
    cited = [x.upper() for x in NUM.findall(str(rulings_cell or "").upper())]
    for rid in cited:
        r = rulings_db.get(rid) if rulings_db is not None else None
        if rulings_db is None:
            warnings.append(f"ruling {rid}: not verified (no --rulings folder)")
        elif r is None:
            warnings.append(f"ruling {rid}: not fetched, can't verify it exists or what it decided")
        else:
            n = agree(c, r["codes"])
            if not r["status"].startswith("in force"):
                errors.append(f"ruling {rid}: {r['status']}")
            if n < 6:
                errors.append(f"ruling {rid}: decided {', '.join(fmt(x) for x in r['codes']) or 'no code'}, not this subheading")
            elif n < 10:
                warnings.append(f"ruling {rid}: same to {n} digits ({', '.join(fmt(x) for x in r['codes'])}); "
                                "the statistical suffix may have changed since, or the goods differ")
    return errors, warnings, info


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--hts")
    ap.add_argument("--rulings")
    ap.add_argument("--code-column")
    ap.add_argument("--out", default="checked")
    ap.add_argument("--strict", action="store_true")
    a = ap.parse_args()
    s = find_schedule(a.hts)
    raw = open(a.file, "rb").read().decode("utf-8-sig", "replace")
    first = raw.splitlines()[0] if raw else ""
    delim = "\t" if first.count("\t") > first.count(",") else ","
    rows = list(csv.DictReader(io.StringIO(raw), delimiter=delim))
    if not rows:
        sys.exit(f"{a.file}: no rows")
    cols = {k.strip().lower(): k for k in rows[0].keys() if k}
    code_col = cols.get(a.code_column.lower()) if a.code_column else next((cols[n] for n in CODE_COLS if n in cols and
                                                                          any((r.get(cols[n]) or "").strip() for r in rows)), None)
    if not code_col:
        sys.exit(f"{a.file}: no code column (looked for {', '.join(CODE_COLS[:6])} ...); name it with --code-column")
    text_cols = [cols[n] for n in TEXT_COLS if n in cols]
    rulings_db = load_dir(a.rulings) if a.rulings else None
    existing_col = cols.get("existing_code") if code_col != cols.get("existing_code") else None
    out, by_product = [], defaultdict(set)
    n_err = n_warn = n_ok = 0
    for i, r in enumerate(rows, start=2):
        if (r.get(cols.get("flags", ""), "") or "").strip() == "duplicate":
            continue
        code = (r.get(code_col) or "").strip()
        text = " ".join((r.get(c) or "") for c in text_cols)
        origin = next(((r.get(cols[n]) or "") for n in ("origin", "country of origin", "country_of_origin", "coo")
                       if n in cols), "")
        errs, warns, info = check_row(s, code, text, r.get(cols.get("rulings", ""), ""), rulings_db, origin)
        if code and existing_col and (r.get(existing_col) or "").strip():
            old = digits(r[existing_col])
            if old[:6] != digits(code)[:6]:
                oln = s.get(old)
                orate = s.rate(oln)[0] if oln else "?"
                warns.append(f"changes the code in use ({fmt(old)}, {orate or '-'}) to {info.get('general') or '-'} at the "
                             "6-digit level: past entries may need correcting (overpaid: a post-summary correction or "
                             "protest; underpaid: a prior disclosure); ask the broker")
            elif old != digits(code):
                warns.append(f"refines the code in use ({fmt(old)})")
        conf = (r.get(cols.get("confidence", ""), "") or "").strip().lower()
        if conf == "high" and errs:
            warns.append("marked high confidence but has errors")
        key = re.sub(r"[^a-z0-9]+", " ", " ".join((r.get(c) or "") for c in text_cols[:2]).lower()).strip()
        if key and code:
            by_product[key].add(digits(code))
        status = "error" if errs and errs != ["no code"] else "no code" if errs else "check" if warns else "ok"
        n_err += status == "error"
        n_warn += status == "check"
        n_ok += status == "ok"
        out.append(dict(r, check_status=status, check_code=info.get("code", ""), check_hs6=info.get("hs6", ""),
                        check_general_rate=info.get("general", ""), check_special=info.get("special", ""),
                        check_chapter99=info.get("chapter99", ""), check_description=info.get("path", "")[-200:],
                        check_problems="; ".join(errs), check_warnings="; ".join(warns), _line=i, _id=next(
                            ((r.get(cols[n]) or "").strip() for n in ("id", "sku", "case", "line", "item", "row") if n in cols
                             and (r.get(cols[n]) or "").strip()), ""),
                        _title=" ".join((r.get(c) or "") for c in text_cols[:1])[:60]))
    for key, codes in by_product.items():
        if len(codes) > 1:
            for o in out:
                k = re.sub(r"[^a-z0-9]+", " ", " ".join((o.get(c) or "") for c in text_cols[:2]).lower()).strip()
                if k == key:
                    o["check_warnings"] = (o["check_warnings"] + "; " if o["check_warnings"] else "") + \
                        "same product has different codes: " + ", ".join(fmt(x) for x in sorted(codes))
                    if o["check_status"] == "ok":
                        o["check_status"] = "check"
    fields = list(rows[0].keys()) + [k for k in out[0].keys() if k.startswith("check_")] if out else list(rows[0].keys())
    with open(a.out + ".csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(out)
    md = [f"# HTS code check: {os.path.basename(a.file)}", "",
          f"Schedule: {s.source['file']} (saved {s.source['file_date']}). {len(out)} row(s): {n_err} with errors, "
          f"{n_warn} to check, {n_ok} fine, {len(out) - n_err - n_warn - n_ok} without a code.", ""]
    for label, st in (("Errors", "error"), ("To check", "check")):
        rs = [o for o in out if o["check_status"] == st]
        if rs:
            md += [f"## {label} ({len(rs)})", ""]
            for o in rs:
                md.append(f"- Row {o['_line']}" + (f" ({o['_id']})" if o["_id"] else "") + f", {o['_title'] or '(no name)'}: **{o['check_code'] or '-'}**. "
                          + "; ".join(x for x in (o["check_problems"], o["check_warnings"]) if x))
            md.append("")
    none = [o for o in out if o["check_status"] == "no code"]
    if none:
        md += [f"## No code yet ({len(none)})", ""]
        for o in none:
            q = (o.get(cols.get("broker_questions", ""), "") or o.get(cols.get("questions", ""), "") or "").strip()
            md.append(f"- Row {o['_line']}, {o['_title'] or '(no name)'}" + (f": {q}" if q else ""))
        md.append("")
    ok = [o for o in out if o["check_status"] == "ok"]
    if ok:
        conf = cols.get("confidence")
        md += [f"## Fine ({len(ok)})", "", "| Row | Product | Code | General duty | Chapter 99 footnotes |"
               + (" Confidence |" if conf else ""), "|---|---|---|---|---|" + ("---|" if conf else "")]
        md += [f"| {o['_line']} | {o['_title']} | {o['check_code']} | {o['check_general_rate'] or '-'} | "
               f"{o['check_chapter99'][:90] or '-'} |" + (f" {o.get(conf) or '-'} |" if conf else "") for o in ok]
        md.append("")
    md += ["## Notes", "",
           "- The general rate is the column 1 rate. Additional duties in Chapter 99 depend on the country of origin and "
           "the entry date (for example Section 301 on products of China, Section 232 on steel, aluminum and their "
           "derivatives): footnotes show the provisions tied to a line; check the current schedule and CBP guidance for the rest.",
           "- Not a binding ruling. For certainty, ask a licensed customs broker or request a binding ruling from CBP."]
    open(a.out + ".md", "w", encoding="utf-8").write("\n".join(md) + "\n")
    print(f"{len(out)} row(s) checked: {n_err} error(s), {n_warn} to check, {n_ok} fine. Written {a.out}.csv and {a.out}.md")
    for o in [o for o in out if o["check_status"] == "error"][:20]:
        print(f"  ERROR row {o['_line']}" + (f" ({o['_id']})" if o["_id"] else "") + f" {o['_title'][:40]}: {o['check_code']}: {o['check_problems'][:200]}")
    if a.strict and n_err:
        sys.exit(2)


if __name__ == "__main__":
    main()
