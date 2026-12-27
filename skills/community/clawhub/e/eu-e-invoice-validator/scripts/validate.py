#!/usr/bin/env python3
"""Validate e-invoices (UBL, CII, Factur-X/ZUGFeRD PDF) against the official EN 16931 rules and, where the invoice
says it follows them, XRechnung or Peppol BIS. Explains each problem in plain words and summarises the invoice.

    python validate.py invoice.xml --rules en16931-rules.zip
    python validate.py invoices/ --rules rules/ --out report        # a folder: one report each plus a summary
    python validate.py facture.pdf --rules rules/ --france on

--rules takes folders, zips or .sch files (repeat it): the official releases as downloaded, unzipped or not.
Without --rules, the skill's own rules/ folder is used if it exists.
Without rules it still reads the invoice and runs the quick checks (totals, check digits, France 2026 mentions),
and says that the full validation wasn't done. Exit code: 0 valid, 1 errors, 2 not fully checked, 3 bad input.
"""
import argparse
import json
import os
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import checks  # noqa: E402
import einvoice  # noqa: E402
import explain  # noqa: E402

KNOWN = {  # rule set key: (file name, preferred over another file of the same kind)
    "cen-UBL": ["EN16931-UBL-validation-preprocessed.sch", "CEN-EN16931-UBL.sch", "EN16931-UBL-validation.sch"],
    "cen-CII": ["EN16931-CII-validation-preprocessed.sch", "CEN-EN16931-CII.sch", "EN16931-CII-validation.sch"],
    "peppol-UBL": ["PEPPOL-EN16931-UBL.sch"],
    "peppol-CII": ["PEPPOL-EN16931-CII.sch"],
    "xrechnung-UBL": ["XRechnung-UBL-validation.sch"],
    "xrechnung-CII": ["XRechnung-CII-validation.sch"],
}
NAMES = {"cen": "EN 16931", "peppol": "Peppol BIS Billing", "xrechnung": "XRechnung"}
INVOICE_EXT = (".xml", ".pdf")


class RuleCatalog:
    """Finds the official rule files in the folders/zips given, and compiles them when first needed."""

    def __init__(self, paths):
        self.found, self.extra, self._compiled = {}, [], {}
        for p in paths:
            if p.lower().endswith(".sch") and os.path.isfile(p):
                self._offer(os.path.basename(p), (None, p), explicit=True)
            elif zipfile.is_zipfile(p):
                zf = zipfile.ZipFile(p)
                for n in zf.namelist():
                    self._offer(n.rsplit("/", 1)[-1], (p, n))
            elif os.path.isdir(p):
                for root, _d, files in os.walk(p):
                    for f in files:
                        full = os.path.join(root, f)
                        if zipfile.is_zipfile(full) and f.lower().endswith(".zip"):
                            for n in zipfile.ZipFile(full).namelist():
                                self._offer(n.rsplit("/", 1)[-1], (full, n))
                        else:
                            self._offer(f, (None, full))
            else:
                sys.exit(f"--rules: {p} is not a folder, zip or .sch file")

    def _offer(self, fname, where, explicit=False):
        for key, names in KNOWN.items():
            if fname in names:
                rank = names.index(fname)
                if key not in self.found or rank < self.found[key][0]:
                    self.found[key] = (rank, where)
                return
        if explicit:
            self.extra.append(where)

    def get(self, key_or_where):
        where = self.found[key_or_where][1] if isinstance(key_or_where, str) else key_or_where
        if where not in self._compiled:
            from schematron import Schematron  # needs elementpath; only loaded when rules are used
            zpath, name = where
            if zpath:
                zf = zipfile.ZipFile(zpath)
                sch = Schematron(name, opener=lambda n: zf.read(n).decode("utf-8"))
            else:
                sch = Schematron(name.replace(os.sep, "/"))
            self._compiled[where] = sch
        return self._compiled[where]


def pick(catalog, info):
    """Rule sets for this invoice, and what couldn't be applied."""
    syn, fam = info["syntax"], info["family"]
    want, missing, skipped = [], [], []
    if fam in ("minimum", "basicwl"):
        skipped.append(f"EN 16931 rules: a {info['spec']} file is not a full EN 16931 invoice")
    else:
        want.append("cen")
    if fam in ("peppol", "xrechnung"):
        want.append(fam)
    sets = []
    for kind in want:
        key = f"{kind}-{syn}"
        if key in catalog.found:
            sets.append((NAMES[kind], catalog.get(key)))
        else:
            missing.append(f"{NAMES[kind]} rules for {syn}")
    for where in catalog.extra:
        sch = catalog.get(where)
        sets.append((sch.title, sch))
    return sets, missing, skipped


def check_one(path, catalog, france="auto"):
    res = {"file": path, "findings": [], "applied": [], "missing": [], "skipped": []}
    try:
        root, info = einvoice.load(path)
    except einvoice.NotAnInvoice as e:
        res.update(verdict="NOT AN E-INVOICE", reason=str(e))
        return res
    s = einvoice.summary(root, info)
    res.update(info=info, summary=s)
    sets, res["missing"], res["skipped"] = pick(catalog, info)
    quick = checks.arithmetic(s)
    by_rule = {q["id"]: q for q in quick}
    cen_applied = False
    extended = info["family"] == "extended"
    if extended:
        res["skipped"].append("a verdict from the EN 16931 rules: EXTENDED goes beyond EN 16931 (sub-lines, extra data), "
                              "so its EN 16931 findings are shown as warnings; the official Factur-X EXTENDED rules "
                              "decide (add them with --rules)")
    for name, sch in sets:
        res["applied"].append(f"{name} {sch.version} ({len(sch.rule_ids)} rules)")
        cen_applied |= name == NAMES["cen"]
        soften = extended and name == NAMES["cen"]
        seen = set()
        for rid, flag, msg, where in sch.validate(root):
            if (rid, where) in seen:
                continue
            seen.add((rid, where))
            level = {"fatal": "error", "error": "error", "warning": "warning", "information": "info",
                     "unchecked": "unchecked"}.get(flag, "warning")
            if soften and level == "error":
                level = "warning"
            mean, fix = explain.explain(rid, msg)
            f = {"id": rid, "level": level, "source": name, "official": msg, "where": where,
                 "meaning": mean, "fix": fix, "terms": explain.terms(msg)}
            if rid in by_rule:
                f["here"] = by_rule[rid]["detail"]
            res["findings"].append(f)
    if not cen_applied:  # without the official rules, the arithmetic quick checks stand in for the totals rules
        for q in quick:
            res["findings"].append(dict(q, source="quick check", meaning=q["title"], here=q["detail"]))
    for q in checks.line_amounts(s):
        res["findings"].append(dict(q, source="line check", meaning=q["title"], here=q["detail"]))
    ids = {f["id"] for f in res["findings"]}
    if {"BR-CO-14", "BR-CO-15"} <= ids and s["vat"] and None not in (s["BT-109"], s["BT-112"]):
        vsum = sum((v["BT-117"] or 0) for v in s["vat"])
        if checks.r2(s["BT-112"] - s["BT-109"]) == checks.r2(vsum):  # one wrong figure behind both rules
            for f in res["findings"]:
                if f["id"] in ("BR-CO-14", "BR-CO-15"):
                    f["fix"] = (f"Both errors come from one figure: the total VAT (BT-110) should be {_m(vsum)}, "
                                f"not {_m(s['BT-110'])}. Correct it and the totals add up.")
    for q in checks.container(info):
        res["findings"].append(dict(q, source="format", meaning=q["title"], here=q["detail"]))
    for q in checks.identifiers(s):
        res["findings"].append(dict(q, source="check digits", meaning=q["title"], here=q["detail"]))
    res["france"] = france == "on" or (france == "auto" and checks.is_french(s))
    if res["france"]:
        for q in checks.france(s, info):
            res["findings"].append(dict(q, source="France 2026", meaning=q["title"], here=q["detail"]))
    n = {lvl: sum(1 for f in res["findings"] if f["level"] == lvl) for lvl in ("error", "warning", "info", "unchecked")}
    res["counts"] = n
    if n["error"]:
        res["verdict"] = "NOT VALID"
    elif (extended and not catalog.extra) or not res["applied"] or (not cen_applied and not res["skipped"]):
        res["verdict"] = "NOT FULLY CHECKED"
    else:
        res["verdict"] = "VALID" if not res["missing"] else "VALID FOR THE RULES APPLIED"
    return res


# ---------------------------------------------------------------- reports

def _short(t, n=80):
    return t if not t or len(t) <= n else t[:n].rsplit(" ", 1)[0] + "..."


def _m(v):
    return checks.money(v)


def report_md(res):
    name = os.path.basename(res["file"])
    out = [f"# E-invoice check: {name}", ""]
    if "info" not in res:
        out += [f"**Result: {res['verdict']}.** {res['reason']}.", ""]
        return "\n".join(out)
    n, info, s = res["counts"], res["info"], res["summary"]
    tail = f" ({n['unchecked']} rule(s) could not be evaluated)" if n["unchecked"] else ""
    out += [f"**Result: {res['verdict']}**: {n['error']} error(s), {n['warning']} warning(s){tail}.", ""]
    src = f"Factur-X/ZUGFeRD PDF (attachment {info.get('attachment') or 'found'})" if info["source"] == "pdf" else "XML"
    out += [f"- Format: {info['syntax']} {info['doc']} from {src}",
            f"- Specification (BT-24): {info['spec']}" + (f" `{info['spec_id']}`" if info["spec_id"] else " (missing)")]
    out += [f"- Rules applied: {', '.join(res['applied']) or 'none'}"]
    for m in res["missing"]:
        out.append(f"- **Not checked: {m}.** Add the official rule files with --rules (see references/rules-setup.md).")
    for m in res["skipped"]:
        out.append(f"- Skipped: {m}.")
    for note in info.get("pdf_notes") or []:
        out.append(f"- PDF: {note}")
    for level, head in (("error", "Errors (must be fixed)"), ("warning", "Warnings"), ("info", "Notes"),
                        ("unchecked", "Rules that could not be evaluated")):
        items, groups = [], {}
        for f in res["findings"]:
            if f["level"] != level:
                continue
            key = (f["id"], f["source"], f.get("official") or f.get("title"), f.get("here"))
            if key in groups:
                groups[key]["places"].append(f.get("where"))
            else:
                groups[key] = dict(f, places=[f.get("where")])
                items.append(groups[key])
        if not items:
            continue
        out += ["", f"## {head}", ""]
        for i, f in enumerate(items, 1):
            title = f["meaning"] or f.get("official") or f.get("title")
            times = f" ({len(f['places'])} places)" if len(f["places"]) > 1 else ""
            out.append(f"{i}. **{f['id']}** ({f['source']}): {title}{times}")
            if f.get("here"):
                out.append(f"   - Here: {f['here']}")
            if f.get("fix"):
                out.append(f"   - Fix: {f['fix']}")
            tech = [f"fields {'; '.join(f['terms'])}"] if f.get("terms") else []
            places = [p for p in f["places"] if p]
            if places and f["source"] not in ("quick check", "check digits", "France 2026", "format", "line check"):
                more = f" and {len(places) - 3} more" if len(places) > 3 else ""
                tech.append("at " + ", ".join(f"`{p}`" for p in places[:3]) + more)
            if f.get("official") and f["meaning"]:
                tech.append(f"official text: {f['official']}")
            if tech:
                out.append("   - Technical details: " + " | ".join(tech))
    if res.get("france"):
        out += ["", "## France 2026 mentions", "", "| Mention | On this invoice |", "|---|---|"]
        out += [f"| {k} | {v} |" for k, v in checks.france_mentions(s)]
    out += ["", "## The invoice", ""]
    cur = s["BT-5"] or ""
    out.append(f"- {s['doc']} {s['BT-1'] or '(no number)'}, issued {s['BT-2'] or '?'}, due {s['BT-9'] or _short(s.get('BT-20')) or '-'}, "
               f"type {s['BT-3'] or '?'}, currency {cur}")
    for who in ("seller", "buyer"):
        p = s[who]
        ids = ", ".join(x for x in (p.get("vat_id") and f"VAT {p['vat_id']}",
                                    p.get("legal_id") and f"reg. {p['legal_id']}") if x)
        addr = ", ".join(x for x in (p.get("street"), p.get("postcode"), p.get("city"), p.get("country")) if x)
        out.append(f"- {who.title()}: {p.get('name') or p.get('trading_name') or '(missing)'}" + (f" ({ids})" if ids else "")
                   + (f", {addr}" if addr else ""))
    if s["lines"]:
        out += ["", "| Line | Item | Qty | Net price | VAT | Amount |", "|---|---|---|---|---|---|"]
        for ln in s["lines"][:25]:
            vat = f"{ln['BT-151'] or ''} {ln['BT-152'] if ln['BT-152'] is not None else ''}%".strip()
            out.append(f"| {ln['BT-126'] or ''} | {(ln['BT-153'] or '')[:50]} | {ln['BT-129'] if ln['BT-129'] is not None else ''} "
                       f"{ln['unit'] or ''} | {_m(ln['BT-146'])} | {vat} | {_m(ln['BT-131'])} |")
        if len(s["lines"]) > 25:
            out.append(f"| | ... {len(s['lines']) - 25} more lines | | | | |")
    if s["vat"]:
        out += ["", "| VAT category | Rate | Taxable | VAT |", "|---|---|---|---|"]
        for v in s["vat"]:
            cat = f"{v['BT-118']} ({explain.VAT_CATEGORIES.get(v['BT-118'], '?')})"
            out.append(f"| {cat} | {v['BT-119'] if v['BT-119'] is not None else ''}% | {_m(v['BT-116'])} | {_m(v['BT-117'])} |")
    ac = "".join(f", {lbl} {_m(s[bt])}" for bt, lbl in (("BT-107", "allowances -"), ("BT-108", "charges +")) if s[bt])
    out += [""] if s["doc_ac"] else []
    for a in s["doc_ac"]:
        out.append(f"- Document {'charge' if a['charge'] else 'allowance'}: {_m(a['amount'])} {a.get('reason') or ''}".rstrip())
    out += ["", f"Totals ({cur}): lines {_m(s['BT-106'])}{ac}, without VAT {_m(s['BT-109'])}, VAT {_m(s['BT-110'])}, "
            f"with VAT {_m(s['BT-112'])}, paid {_m(s['BT-113'])}, **due {_m(s['BT-115'])}**"]
    if s.get("BT-84") or s.get("BT-81"):
        out.append(f"Payment: means {s.get('BT-81') or '?'}, account {s.get('BT-84') or '-'}, reference {s.get('BT-83') or '-'}")
    out += ["", "Checked with the official rule files named above, run by this skill's own engine; not a certificate "
            "of compliance."]
    return "\n".join(out)


def to_json(res):
    def conv(o):
        if isinstance(o, dict):
            return {k: conv(v) for k, v in o.items()}
        if isinstance(o, list):
            return [conv(v) for v in o]
        return str(o) if o.__class__.__name__ == "Decimal" else o
    return json.dumps(conv(res), indent=1, ensure_ascii=False)


def gather(inputs):
    files = []
    for p in inputs:
        if os.path.isdir(p):
            for root, _d, fs in os.walk(p):
                files += [os.path.join(root, f) for f in sorted(fs) if f.lower().endswith(INVOICE_EXT)]
        elif os.path.isfile(p):
            files.append(p)
        else:
            sys.exit(f"not found: {p}")
    return files


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="+", help="invoice files (.xml, .pdf) or folders")
    ap.add_argument("--rules", action="append", default=[], help="folder, zip or .sch with official rules (repeatable)")
    ap.add_argument("--france", choices=("auto", "on", "off"), default="auto",
                    help="France 2026 checks: auto = when seller and buyer are in France")
    ap.add_argument("--out", help="report path without extension (one invoice) or a folder (several)")
    a = ap.parse_args(argv)
    default = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "rules")
    if not a.rules and os.path.isdir(default):
        a.rules = [default]  # rules downloaded once into the skill's own rules/ folder
    catalog = RuleCatalog(a.rules)
    files = gather(a.inputs)
    if not files:
        print("no .xml or .pdf files found")
        return 3
    results = [check_one(f, catalog, a.france) for f in files]
    if len(results) == 1:
        r = results[0]
        base = a.out or os.path.splitext(r["file"])[0] + "-check"
        open(base + ".md", "w", encoding="utf-8").write(report_md(r))
        open(base + ".json", "w", encoding="utf-8").write(to_json(r))
        c = r.get("counts", {})
        print(f"{os.path.basename(r['file'])}: {r['verdict']}"
              + (f" - {c['error']} error(s), {c['warning']} warning(s)" if c else f" - {r.get('reason', '')}"))
        for f in [f for f in r["findings"] if f["level"] == "error"][:8]:
            print(f"  {f['id']}: {f['meaning'] or f.get('official', '')}")
        for m in r["missing"]:
            print(f"  not checked: {m} (add the official rules with --rules)")
        print(f"Report: {base}.md (and .json)")
    else:
        out = a.out or "e-invoice-checks"
        os.makedirs(out, exist_ok=True)
        rows = ["file,format,specification,result,errors,warnings,first_problem"]
        lines = ["# E-invoice checks", "", "| File | Format | Specification | Result | Errors | Warnings |",
                 "|---|---|---|---|---|---|"]
        for r in results:
            name = os.path.basename(r["file"])
            base = os.path.join(out, os.path.splitext(name)[0] + "-check")
            open(base + ".md", "w", encoding="utf-8").write(report_md(r))
            c, info = r.get("counts", {}), r.get("info", {})
            first = next((f["id"] for f in r["findings"] if f["level"] == "error"), "") if c else r.get("reason", "")
            fmt = f"{info.get('syntax', '')} {'PDF' if info.get('source') == 'pdf' else ''}".strip()
            rows.append(",".join(json.dumps(str(x)) for x in (name, fmt, info.get("spec", ""), r["verdict"],
                                                              c.get("error", ""), c.get("warning", ""), first)))
            lines.append(f"| {name} | {fmt} | {info.get('spec', '')} | {r['verdict']} | {c.get('error', '')} | {c.get('warning', '')} |")
        open(os.path.join(out, "summary.csv"), "w", encoding="utf-8").write("\n".join(rows) + "\n")
        open(os.path.join(out, "summary.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
        print("\n".join(lines[2:]))
        print(f"Reports in {out}/ (summary.md, summary.csv, one -check.md per invoice)")
    verdicts = {r["verdict"] for r in results}
    if "NOT VALID" in verdicts:
        return 1
    if verdicts & {"NOT FULLY CHECKED", "NOT AN E-INVOICE"}:
        return 2 if verdicts - {"NOT AN E-INVOICE"} else 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
