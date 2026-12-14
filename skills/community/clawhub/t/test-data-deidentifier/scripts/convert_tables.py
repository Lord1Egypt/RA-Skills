#!/usr/bin/env python3
"""Convert JSON, JSON Lines and Excel tables to CSV for de-identification, and convert the results back.

    python convert_tables.py to-csv customers.jsonl orders.json book.xlsx --out work/
    python convert_tables.py back deidentified/ --formats work/formats.json --out final/

to-csv: one CSV per table in work/ plus work/formats.json (how to rebuild each source).
  .json / .jsonl / .ndjson: one row per record; nested objects become dotted columns (address.postcode); lists
    of plain values become indexed columns (phones.0, phones.1); lists of objects stay as JSON text in one column
    (review it as free text). null becomes an empty cell and is restored as null.
  .xlsx: every sheet with data becomes a table named <file>_<sheet>; the first non-empty row is the header.
  Delimited text (.csv, .tsv, .txt) needs no conversion: the other scripts read it directly and keep its format.
back: rebuilds each source from the de-identified CSVs: JSON with the original nesting, order and value types
  (numbers and true/false stay typed when the new value still reads as one), Excel with one sheet per table
  (values only: formatting, formulas and charts aren't kept).
Standard library only.
"""
import argparse, csv, json, os, re, sys, zipfile
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

M = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def flatten(rec, pre="", out=None, types=None):
    out = {} if out is None else out
    if isinstance(rec, dict) and rec:
        for k, v in rec.items():
            flatten(v, f"{pre}.{k}" if pre else str(k), out, types)
    elif isinstance(rec, list) and rec and all(not isinstance(x, (dict, list)) for x in rec):
        for i, v in enumerate(rec):
            flatten(v, f"{pre}.{i}", out, types)
    else:
        kind = ("null" if rec is None else "bool" if isinstance(rec, bool) else "int" if isinstance(rec, int) else "float" if isinstance(rec, float)
                else "json" if isinstance(rec, (dict, list)) else "str")
        types.setdefault(pre, set()).add(kind)
        out[pre] = "" if rec is None else json.dumps(rec, ensure_ascii=False) if kind in ("json", "bool") else str(rec)
    return out


def load_json(path):
    text = open(path, encoding="utf-8-sig").read()
    if path.lower().endswith((".jsonl", ".ndjson")):
        return [json.loads(x) for x in text.splitlines() if x.strip()], {"layout": "lines"}
    data = json.loads(text)
    if isinstance(data, list):
        return data, {"layout": "array"}
    if isinstance(data, dict):
        k = next((k for k, v in data.items() if isinstance(v, list) and v and isinstance(v[0], dict)), None)
        if k:
            return data[k], {"layout": "wrapped", "key": k, "rest": {x: y for x, y in data.items() if x != k}}
    sys.exit(f"{path}: expected a list of records, one record per line, or an object holding a list of records")


def xlsx_sheets(path):
    z = zipfile.ZipFile(path)
    shared = []
    if "xl/sharedStrings.xml" in z.namelist():
        shared = ["".join(t.text or "" for t in si.iter(M + "t")) for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall(M + "si")]
    wb = ET.fromstring(z.read("xl/workbook.xml"))
    rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
    target = {r.get("Id"): r.get("Target") for r in rels}
    rid = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
    for sh in wb.iter(M + "sheet"):
        t = target[sh.get(rid)].lstrip("/")
        t = t if t.startswith("xl/") else "xl/" + t
        rows = []
        for r in ET.fromstring(z.read(t)).iter(M + "row"):
            row = {}
            for c in r.findall(M + "c"):
                col = 0
                for ch in re.match(r"[A-Z]+", c.get("r")).group():
                    col = col * 26 + ord(ch) - 64
                typ, v = c.get("t"), c.find(M + "v")
                if typ == "inlineStr":
                    val = "".join(x.text or "" for x in c.iter(M + "t"))
                elif v is None:
                    val = ""
                elif typ == "s":
                    val = shared[int(v.text)]
                else:
                    val = v.text or ""
                    if typ is None and re.fullmatch(r"-?\d+\.0", val):
                        val = val[:-2]
                row[col] = val
            rows.append([row.get(k, "") for k in range(1, max(row, default=0) + 1)])
        rows = [r for r in rows if any(x.strip() for x in r)]
        if rows:
            yield sh.get("name"), rows


def write_csv(path, head, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(head); w.writerows(rows)


def to_csv(a):
    os.makedirs(a.out, exist_ok=True)
    formats = {}
    for p in a.tables:
        base, ext = os.path.splitext(os.path.basename(p)); ext = ext.lower()
        if ext in (".json", ".jsonl", ".ndjson"):
            recs, info = load_json(p)
            types = {}; flat = [flatten(r, types=types) for r in recs]
            head = list(dict.fromkeys(k for r in flat for k in r))
            nulls = {c: [i for i, r in enumerate(recs) if c in flat[i] and flat[i][c] == "" and "null" in types[c] and _get(r, c) is None]
                     for c in head if "null" in types[c]}
            missing = {c: [i for i, r in enumerate(flat) if c not in r] for c in head}
            write_csv(os.path.join(a.out, base + ".csv"), head, [[r.get(c, "") for c in head] for r in flat])
            formats[base] = dict(info, kind="json", source=os.path.abspath(p), file=os.path.basename(p), columns=head,
                                 types={c: sorted(types[c]) for c in head}, nulls={c: v for c, v in nulls.items() if v},
                                 missing={c: v for c, v in missing.items() if v}, records=len(recs))
            print(f"{p}: {len(recs)} records, {len(head)} columns -> {base}.csv")
        elif ext in (".xlsx", ".xlsm"):
            sheets = []
            for name, rows in xlsx_sheets(p):
                t = f"{base}_{re.sub(r'[^A-Za-z0-9]+', '_', name).strip('_')}"
                w = max(len(r) for r in rows)
                write_csv(os.path.join(a.out, t + ".csv"), rows[0] + [""] * (w - len(rows[0])), [r + [""] * (w - len(r)) for r in rows[1:]])
                sheets.append({"table": t, "sheet": name}); print(f"{p} [{name}]: {len(rows) - 1} rows -> {t}.csv")
            formats[base] = {"kind": "xlsx", "source": os.path.abspath(p), "file": os.path.basename(p), "sheets": sheets}
        else:
            sys.exit(f"{p}: delimited text needs no conversion; give it to profile_pii.py directly")
    json.dump(formats, open(os.path.join(a.out, "formats.json"), "w", encoding="utf-8"), indent=1)
    print(f"Written CSVs and formats.json to {a.out}. Next: profile_pii.py on the CSVs in {a.out}")


def _get(rec, dotted):
    cur = rec
    for k in dotted.split("."):
        if isinstance(cur, list):
            cur = cur[int(k)] if k.isdigit() and int(k) < len(cur) else None
        elif isinstance(cur, dict):
            cur = cur.get(k)
        else:
            return None
    return cur


def typed(v, kinds):
    if "int" in kinds and re.fullmatch(r"-?\d+", v):
        return int(v)
    if ("float" in kinds or "int" in kinds) and re.fullmatch(r"-?\d+\.\d*(?:[eE][-+]?\d+)?", v):
        return float(v)
    if "bool" in kinds and v in ("true", "false"):
        return v == "true"
    if "json" in kinds and v[:1] in "[{":
        try:
            return json.loads(v)
        except ValueError:
            pass
    return v


def setpath(rec, dotted, value):
    keys = dotted.split("."); cur = rec
    for k, nxt in zip(keys, keys[1:]):
        cur = cur.setdefault(k, [] if nxt.isdigit() else {}) if isinstance(cur, dict) else cur
        if isinstance(cur, list) and not nxt.isdigit():
            break
    last = keys[-1]
    if isinstance(cur, list):
        cur.append(value)
    else:
        cur[last] = value


def lists_fix(x):
    if isinstance(x, dict):
        return {k: lists_fix(v) for k, v in x.items()}
    if isinstance(x, list):
        return [lists_fix(v) for v in x]
    return x


def back(a):
    formats = json.load(open(a.formats, encoding="utf-8"))
    os.makedirs(a.out, exist_ok=True)
    for base, f in formats.items():
        if f["kind"] == "json":
            src = os.path.join(a.deidentified, base + ".csv")
            rows = list(csv.reader(open(src, encoding="utf-8-sig", newline="")))
            head, body = rows[0], rows[1:]
            nulls = {c: set(v) for c, v in f["nulls"].items()}; missing = {c: set(v) for c, v in f["missing"].items()}
            recs = []
            for i, r in enumerate(body):
                rec = {}
                for c in f["columns"]:  # original column order; dropped columns are simply absent
                    if c not in head or i in missing.get(c, ()):
                        continue
                    v = r[head.index(c)]
                    setpath(rec, c, None if i in nulls.get(c, ()) or (v == "" and f["types"][c] == ["null"]) else typed(v, f["types"][c]))
                recs.append(lists_fix(rec))
            out = os.path.join(a.out, f["file"])
            with open(out, "w", encoding="utf-8") as fh:
                if f["layout"] == "lines":
                    fh.write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs))
                else:
                    json.dump(recs if f["layout"] == "array" else dict(f["rest"], **{f["key"]: recs}), fh, ensure_ascii=False, indent=2)
            print(f"{out}: {len(recs)} records")
        else:
            sheets = []
            for s in f["sheets"]:
                rows = list(csv.reader(open(os.path.join(a.deidentified, s["table"] + ".csv"), encoding="utf-8-sig", newline="")))
                sheets.append((s["sheet"], rows))
            write_xlsx(os.path.join(a.out, f["file"]), sheets); print(f"{os.path.join(a.out, f['file'])}: {len(sheets)} sheet(s)")


def write_xlsx(path, sheets):
    def ref(i):
        s = ""
        while i:
            i, r = divmod(i - 1, 26); s = chr(65 + r) + s
        return s

    def cell(r, c, v):
        if re.fullmatch(r"-?(?:0|[1-9]\d{0,14})(?:\.\d+)?", v):
            return f'<c r="{ref(c)}{r}"><v>{v}</v></c>'
        return f'<c r="{ref(c)}{r}" t="inlineStr"><is><t xml:space="preserve">{escape(v)}</t></is></c>'
    ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    rns = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    pk = "http://schemas.openxmlformats.org/package/2006/relationships"
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        ct = "".join(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
                     for i in range(1, len(sheets) + 1))
        z.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                   '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
                   f'<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>{ct}</Types>')
        z.writestr("_rels/.rels", f'<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="{pk}"><Relationship Id="rId1" '
                   f'Type="{rns}/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr("xl/workbook.xml", f'<?xml version="1.0" encoding="UTF-8"?><workbook {ns} xmlns:r="{rns}"><sheets>' +
                   "".join(f'<sheet name="{escape(n[:31])}" sheetId="{i}" r:id="rId{i}"/>' for i, (n, _) in enumerate(sheets, 1)) + "</sheets></workbook>")
        z.writestr("xl/_rels/workbook.xml.rels", f'<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="{pk}">' +
                   "".join(f'<Relationship Id="rId{i}" Type="{rns}/worksheet" Target="worksheets/sheet{i}.xml"/>' for i in range(1, len(sheets) + 1)) + "</Relationships>")
        for i, (_, rows) in enumerate(sheets, 1):
            data = "".join(f'<row r="{n}">' + "".join(cell(n, c, v) for c, v in enumerate(r, 1) if v != "") + "</row>" for n, r in enumerate(rows, 1))
            z.writestr(f"xl/worksheets/sheet{i}.xml", f'<?xml version="1.0" encoding="UTF-8"?><worksheet {ns}><sheetData>{data}</sheetData></worksheet>')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("to-csv"); t.add_argument("tables", nargs="+"); t.add_argument("--out", required=True)
    b = sub.add_parser("back"); b.add_argument("deidentified"); b.add_argument("--formats", required=True); b.add_argument("--out", required=True)
    a = ap.parse_args()
    to_csv(a) if a.cmd == "to-csv" else back(a)


if __name__ == "__main__":
    main()
