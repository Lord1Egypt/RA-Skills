#!/usr/bin/env python3
"""Work alongside Microsoft Presidio (github.com/microsoft/presidio): share column decisions, and use Presidio as an
independent second check on the de-identified output.

    python presidio_bridge.py export plan.json --out entity_mapping.json
        Writes {table: {column: PRESIDIO_ENTITY}} for presidio-structured's StructuredAnalysis(entity_mapping=...).
    python presidio_bridge.py import entity_mapping.json --plan plan.json --out plan.json
        Takes column types from a Presidio mapping (one table's {column: entity}, or {table: {column: entity}}) into the
        plan; each changed column says "from Presidio" in its evidence. Review the plan afterwards as usual.
    python presidio_bridge.py check plan.json deidentified/ [--model en_core_web_lg] [--threshold 0.6] [--out presidio_check.json]
        Runs Presidio's analyzer over every free-text and kept text column of the output and lists anything it still
        finds, leaving out this skill's own fakes (names from its fake-name lists, reserved phone ranges, example.com
        emails, 10.x IPs, test cards). Exit code 1 if something remains. Needs: pip install presidio-analyzer, plus a
        spaCy model (python -m spacy download en_core_web_lg). Treat its findings as leads to check, not proof:
        statistical name detection also flags ordinary capitalised words.
Export and import need only the standard library.
"""
import argparse, csv, importlib.util, io, json, os, re, sys

TO_PRESIDIO = {"email": "EMAIL_ADDRESS", "phone": "PHONE_NUMBER", "us_ssn": "US_SSN", "uk_nino": "UK_NINO", "national_id": "US_SSN",
               "card_number": "CREDIT_CARD", "iban": "IBAN_CODE", "ip_address": "IP_ADDRESS", "date_of_birth": "DATE_TIME",
               "first_name": "PERSON", "last_name": "PERSON", "full_name": "PERSON", "street_address": "LOCATION", "city": "LOCATION",
               "account_number": "US_BANK_NUMBER", "vehicle_id": "US_DRIVER_LICENSE", "postcode": "ZIP_CODE"}
FROM_PRESIDIO = {"EMAIL_ADDRESS": "email", "PHONE_NUMBER": "phone", "US_SSN": "us_ssn", "UK_NINO": "uk_nino", "CREDIT_CARD": "card_number",
                 "IBAN_CODE": "iban", "IP_ADDRESS": "ip_address", "PERSON": "full_name", "LOCATION": "street_address", "DATE_TIME": "date_of_birth",
                 "US_BANK_NUMBER": "account_number", "US_DRIVER_LICENSE": "national_id", "US_PASSPORT": "national_id", "US_ITIN": "national_id",
                 "UK_NHS": "national_id", "MEDICAL_LICENSE": "national_id", "NRP": "sensitive", "ZIP_CODE": "postcode", "AGE": "other"}
TEXTY = ("scrub_text", "keep", "redact", "generalise_rare")


def load_profile_actions():
    """ACTIONS and QUASI from profile_pii.py next to this script, so imported types get the same default actions."""
    spec = importlib.util.spec_from_file_location("profile_pii", os.path.join(os.path.dirname(os.path.abspath(__file__)), "profile_pii.py"))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m.ACTIONS, m.QUASI


def export(a):
    plan = json.load(open(a.plan, encoding="utf-8"))
    out = {t: {c["column"]: TO_PRESIDIO[c["type"]] for c in info["columns"] if c["type"] in TO_PRESIDIO} for t, info in plan["tables"].items()}
    json.dump(out, open(a.out, "w", encoding="utf-8"), indent=1)
    print(f"Written {a.out}: " + "; ".join(f"{t}: {len(v)} column(s)" for t, v in out.items()))


def import_(a):
    actions, quasi = load_profile_actions()
    plan = json.load(open(a.plan, encoding="utf-8")); mp = json.load(open(a.mapping, encoding="utf-8"))
    if mp and all(isinstance(v, str) for v in mp.values()):  # a single table's mapping
        mp = {t: mp for t in plan["tables"]}
    n = 0
    for t, cols in mp.items():
        for c in plan["tables"].get(t, {}).get("columns", []):
            ent = cols.get(c["column"])
            if ent and FROM_PRESIDIO.get(ent) and TO_PRESIDIO.get(c["type"]) != ent:  # already that kind of entity: keep the finer type
                typ = FROM_PRESIDIO[ent]
                c.update(type=typ, action=actions.get(typ, "keep"), quasi=typ in quasi)
                c.setdefault("evidence", []).append(f"from Presidio: {ent}"); n += 1
    json.dump(plan, open(a.out, "w", encoding="utf-8"), indent=1)
    print(f"Written {a.out}: {n} column(s) changed from the Presidio mapping; review the plan before deidentify.py")


def deid_lists():
    spec = importlib.util.spec_from_file_location("deidentify", os.path.join(os.path.dirname(os.path.abspath(__file__)), "deidentify.py"))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return {w.lower() for w in m.FIRSTS + m.LASTS + m.STREETS + m.SUFFIX}


SAFE = re.compile(r"@example\.(?:com|org)\b|^\+?(?:44 |0)7700 900\d{3}$|^\+?(?:44 |0)20 7946 0\d{3}$|555-01\d\d|^10\.\d+\.\d+\.\d+$|^400000|^9\d\d-\d\d-\d{4}$|"
                  r"^QQ|\[(?:REDACTED|DATE|POSTCODE|PLACE)\]|^fd00::")


def read(path):
    raw = open(path, "rb").read()
    for enc in ("utf-8-sig", "cp1252"):
        try:
            text = raw.decode(enc); break
        except UnicodeDecodeError:
            pass
    d = max((",", ";", "\t", "|"), key=text.splitlines()[0].count) if text else ","
    rows = list(csv.reader(io.StringIO(text, newline=""), delimiter=d))
    return rows[0], rows[1:]


def check(a):
    try:
        from presidio_analyzer import AnalyzerEngine
        from presidio_analyzer.nlp_engine import NlpEngineProvider
        nlp = NlpEngineProvider(nlp_configuration={"nlp_engine_name": "spacy", "models": [{"lang_code": "en", "model_name": a.model}]}).create_engine()
        eng = AnalyzerEngine(nlp_engine=nlp)
    except Exception as e:
        sys.exit(f"Presidio isn't available ({type(e).__name__}: {e}). Install presidio-analyzer and a spaCy model, or skip this check.")
    plan = json.load(open(a.plan, encoding="utf-8")); fakes = deid_lists()
    found, seen = [], 0
    for t, info in plan["tables"].items():
        path = os.path.join(a.out_dir, info.get("file") or t + ".csv")
        if not os.path.exists(path):
            continue
        head, rows = read(path)
        for c in info["columns"]:
            if c["action"] not in TEXTY or c["column"] not in head:
                continue
            i = head.index(c["column"])
            vals = [r[i] for r in rows if i < len(r) and len(r[i]) >= 4 and re.search(r"[A-Za-z]", r[i])]
            if c["action"] != "scrub_text" and (len(set(vals)) < 0.2 * max(len(vals), 1) or sum(map(len, vals)) / max(len(vals), 1) < 12):
                continue  # short repeated codes and categories aren't text worth analysing
            seen += len(vals)
            for k, v in enumerate(vals):
                for r in eng.analyze(v, language="en", score_threshold=a.threshold):
                    s = v[r.start:r.end]
                    if r.entity_type in ("DATE_TIME", "NRP", "URL", "ORGANIZATION") or SAFE.search(s.strip()):
                        continue
                    if r.entity_type in ("PERSON", "LOCATION") and all(w.lower().strip(".,'") in fakes for w in s.split()):
                        continue  # one of this skill's own fake names or addresses
                    if r.entity_type in ("PERSON", "LOCATION") and " " not in s.strip() and re.search(r"(?:^|[.!?]\s+)$", v[:r.start]):
                        continue  # a lone sentence-initial word ("Spoke to ...") is capitalised only by position
                    found.append({"table": t, "column": c["column"], "row": k + 1, "entity": r.entity_type, "score": round(r.score, 2),
                                  "masked": s[:2] + "…" + s[-2:] if len(s) > 6 else "…"})
    json.dump({"found": found}, open(a.out, "w", encoding="utf-8"), indent=1)
    by = {}
    for f in found:
        by[(f["table"], f["column"], f["entity"])] = by.get((f["table"], f["column"], f["entity"]), 0) + 1
    for (t, c, e), n in sorted(by.items()):
        print(f"{t}.{c}: {n} possible {e}")
    print(f"{'NOTHING FOUND' if not found else str(len(found)) + ' possible leak(s): open ' + a.out + ' and check each'} (Presidio second opinion on {seen} text value(s))")
    sys.exit(1 if found else 0)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("export"); e.add_argument("plan"); e.add_argument("--out", default="entity_mapping.json")
    i = sub.add_parser("import"); i.add_argument("mapping"); i.add_argument("--plan", required=True); i.add_argument("--out", required=True)
    c = sub.add_parser("check"); c.add_argument("plan"); c.add_argument("out_dir"); c.add_argument("--model", default="en_core_web_lg")
    c.add_argument("--threshold", type=float, default=0.6); c.add_argument("--out", default="presidio_check.json")
    a = ap.parse_args()
    {"export": export, "import": import_, "check": check}[a.cmd](a)


if __name__ == "__main__":
    main()
