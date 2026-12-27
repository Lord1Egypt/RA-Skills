#!/usr/bin/env python3
"""Writes the analysis from cash_flow_1084.py: the Markdown worksheet, a CSV of the lines, the JSON result and a
small .xlsx (Summary, Worksheet, Flags). Also the input template. Standard library only."""
import csv, json, os, sys, zipfile
from collections import OrderedDict
from decimal import Decimal
from xml.sax.saxutils import escape

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cash_flow_1084 import BUSINESS_FORMS, ZERO, money
from rules_1084 import FORM_1084, GUIDE, LINES


def xlsx(path, sheets):
    def cell(ref, v):
        if isinstance(v, (int, float, Decimal)) and not isinstance(v, bool):
            return f'<c r="{ref}"><v>{v}</v></c>'
        return f'<c r="{ref}" t="inlineStr"><is><t xml:space="preserve">{escape(str(v))}</t></is></c>'

    def col(i):
        s = ""
        i += 1
        while i:
            i, r = divmod(i - 1, 26)
            s = chr(65 + r) + s
        return s
    ct = "application/vnd.openxmlformats-officedocument.spreadsheetml"
    z = zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED)
    z.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
               '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
               '<Default Extension="xml" ContentType="application/xml"/>'
               f'<Override PartName="/xl/workbook.xml" ContentType="{ct}.sheet.main+xml"/>'
               f'<Override PartName="/xl/styles.xml" ContentType="{ct}.styles+xml"/>'
               + "".join(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="{ct}.worksheet+xml"/>'
                         for i in range(1, len(sheets) + 1)) + "</Types>")
    z.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
               '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
    z.writestr("xl/workbook.xml", '<?xml version="1.0" encoding="UTF-8"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
               'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>'
               + "".join(f'<sheet name="{escape(n)}" sheetId="{i}" r:id="rId{i}"/>' for i, (n, _) in enumerate(sheets, 1)) + "</sheets></workbook>")
    z.writestr("xl/_rels/workbook.xml.rels", '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
               + "".join(f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
                         f'Target="worksheets/sheet{i}.xml"/>' for i in range(1, len(sheets) + 1))
               + f'<Relationship Id="rId{len(sheets) + 1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/'
               'relationships/styles" Target="styles.xml"/></Relationships>')
    z.writestr("xl/styles.xml", '<?xml version="1.0" encoding="UTF-8"?><styleSheet xmlns="http://schemas.openxmlformats.org/'
               'spreadsheetml/2006/main"><fonts count="1"><font><sz val="11"/><name val="Calibri"/></font></fonts>'
               '<fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill>'
               '</fills><borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>'
               '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
               '<cellXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/></cellXfs>'
               '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>')
    for i, (_, rows) in enumerate(sheets, 1):
        body = "".join(f'<row r="{n}">' + "".join(cell(f"{col(c)}{n}", v) for c, v in enumerate(row) if v not in ("", None))
                       + "</row>" for n, row in enumerate(rows, 1))
        z.writestr(f"xl/worksheets/sheet{i}.xml", '<?xml version="1.0" encoding="UTF-8"?><worksheet xmlns="http://schemas.openxmlformats.org/'
                   f'spreadsheetml/2006/main"><sheetData>{body}</sheetData></worksheet>')
    z.close()


def write(res, data, out):
    ys = res["years"]
    by_line = OrderedDict()
    for ln in res["lines"]:
        key = (ln["source"], ln["line"], ln["label"], ln["ref"])
        by_line.setdefault(key, {})
        by_line[key][ln["year"]] = by_line[key].get(ln["year"], ZERO) + ln["amount"]
    who = data.get("borrower", "the borrower")
    md = [f"# Self-employed income analysis: {who}", "",
          f"Cash flow analysis following {FORM_1084}. Tax years {', '.join(map(str, ys))}.", ""]
    if res["missing"]:
        md += ["**Not complete:** a schedule the return refers to is missing (see Flags). The figures below leave it out "
               "and must not be used until it is provided.", ""]
    r = res["result"]
    if res["missing"]:
        md += ["## Qualifying monthly income", "", "Not worked out: a schedule is missing.", ""]
    else:
        md += ["## Qualifying monthly income", ""]
    if res["missing"]:
        pass
    elif r["declining_sources"]:
        md += [f"- Sources that are stable, increasing or one-year: **{money(r['total_monthly_settled'])}** a month.",
               f"- With the declining source(s) at their most recent year (only if the decline has stabilized): "
               f"**{money(r['total_if_declines_stabilized'])}** a month.",
               f"- Averaging the declining source(s) would give {money(r['total_averaged_not_allowed'])}; the Selling "
               "Guide doesn't allow averaging a declining trend. The underwriter decides.", ""]
    else:
        md += [f"**{money(r['total_monthly_settled'])}** a month.", ""]
    if not res["missing"]:
        md += ["| Source | " + " | ".join(str(y) for y in ys) + " | Change | Method | Monthly |",
               "|---|" + "---|" * len(ys) + "---|---|---|"]
    for s in ([] if res["missing"] else res["sources"]):
        ch = f"{s['change_pct']:+}%" if s.get("change_pct") is not None else "-"
        mon = money(s["monthly"]) if s.get("monthly") is not None else \
            f"{money(s['recent12'])} if stabilized (24-month {money(s['avg24'])} not allowed)"
        md.append(f"| {s['source']} | " + " | ".join(money(s["years"][y]) if y in s["years"] else "-" for y in ys)
                  + f" | {ch} | {s['method']} | {mon} |")
    md += ["", "## Worksheet", "", "| Source | 1084 line | Item | Tax-return line | " + " | ".join(map(str, ys)) + " |",
           "|---|---|---|---|" + "---|" * len(ys)]
    for (src, ln, label, ref), vals in by_line.items():
        md.append(f"| {src} | {ln} | {label} | {ref} | " + " | ".join(money(vals[y]) if y in vals else "" for y in ys) + " |")
    if res["liquidity"]:
        md += ["", "## K-1 income, distributions and business liquidity", "",
               "| Source | Year | K-1 income | Distributions | Ratio | Result |", "|---|---|---|---|---|---|"]
        for q in res["liquidity"]:
            md.append(f"| {q['source']} | {q['year']} | {money(q['k1_income'])} | "
                      f"{money(q['distributions']) if q['distributions'] is not None else 'not given'} | "
                      f"{q.get('ratio', '-')} | {q['result']} |")
    md += ["", "## Flags", ""] + ([f"- {f}" for f in res["flags"]] or ["- None."])
    if res["assumptions"]:
        md += ["", "## Assumptions", ""] + [f"- {a}" for a in res["assumptions"]]
    md += ["", "## Conditions for the loan file", "",
           "- Signed personal returns (and business returns where required) for the years used, or IRS transcripts "
           "matching them (Form 4506-C).",
           "- The underwriter's written assessment of income stability and the business's ability to keep generating it."]
    if any(q["result"] != "supported by distributions" for q in res["liquidity"]):
        md.append("- Business liquidity documentation where K-1 income isn't backed by distributions.")
    md += [f"- {s['source']}: a year-to-date profit and loss statement and recent business bank statements, to show "
           "whether the decline has stabilized." for s in res["sources"] if s.get("decision")]
    md += [f"- {x}" for x in res.get("documents", [])]
    if res.get("notes"):
        md += ["", "## Notes from the file", ""] + [f"- {x}" for x in res["notes"]]
    md += ["", f"Rules: {GUIDE}. Decision support, not an underwriting decision. Not affiliated with or endorsed by "
           "Fannie Mae.", ""]
    open(out + ".md", "w", encoding="utf-8").write("\n".join(md))
    js = json.loads(json.dumps(res, default=str))
    json.dump(js, open(out + ".json", "w", encoding="utf-8"), indent=1)
    with open(out + ".csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["source", "line_1084", "item", "tax_line"] + [str(y) for y in ys])
        for (src, ln, label, ref), vals in by_line.items():
            w.writerow([src, ln, label, ref] + [str(vals.get(y, "")) for y in ys])
    sheet1 = [["Source"] + [str(y) for y in ys] + ["Change %", "Method", "Monthly"]]
    for s in res["sources"]:
        sheet1.append([s["source"]] + [float(s["years"][y]) if y in s["years"] else "" for y in ys]
                      + [float(s["change_pct"]) if s.get("change_pct") is not None else "", s["method"],
                         float(s["monthly"]) if s.get("monthly") is not None else "decision"])
    sheet1 += [[], ["Monthly (settled sources)", float(r["total_monthly_settled"]) if r["total_monthly_settled"] is not None
                    else "not worked out: a schedule is missing"]]
    if r["declining_sources"]:
        sheet1.append(["Monthly with declining sources at most recent year", float(r["total_if_declines_stabilized"])])
    sheet2 = [["Source", "1084 line", "Item", "Tax-return line"] + [str(y) for y in ys]]
    for (src, ln, label, ref), vals in by_line.items():
        sheet2.append([src, ln, label, ref] + [float(vals[y]) if y in vals else "" for y in ys])
    sheet3 = [["Flags, assumptions and notes"]] + [[f] for f in res["flags"] + res["assumptions"] + res.get("notes", [])]
    xlsx(out + ".xlsx", [("Summary", sheet1), ("Worksheet", sheet2), ("Flags", sheet3)])


def template(forms):
    out = {"borrower": "Name", "form_1040": [{"year": 2025, "schedule1_line3": 0, "schedule1_line5": 0, "schedule1_line6": 0}]}
    for f in forms:
        fields = OrderedDict([("business", "Business name"), ("year", 2025)])
        if f in ("k1_1065", "k1_1120s", "form_1120"):
            fields["ownership_pct"] = 100
        if f in ("k1_1065", "k1_1120s"):
            fields["distributions"] = 0
        if f == "schedule_c":
            fields["business_miles"] = 0
            fields["meals_deductible"] = 0
        for fm, field, ln, label, sign, ref in LINES:
            if fm == f and field not in ("mileage_depreciation", "meals_excluded"):  # worked out from miles and meals
                fields[field] = 0
        if f in BUSINESS_FORMS or f == "form_1120":
            fields.update(notes_roll_over="no")
        if f in BUSINESS_FORMS:
            fields.update(current_assets=0, inventory=0, current_liabilities=0, inventory_reliant="no")
        if f == "schedule_c":
            fields["standard_mileage"] = "yes"
        if f == "k1_1065":
            fields["guaranteed_payments_history"] = "no"
        if f == "w2":
            fields["ein_matches"] = "yes"
        fields["note"] = ""
        out[f] = [fields]
    return out


