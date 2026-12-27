#!/usr/bin/env python3
"""quote_miner.py: low-token helper for the customer-sentence-miner skill.

Standard library only. Subcommands:

  ingest   normalize sources (JSONL, JSON, CSV, Markdown) into sources.jsonl
  verify   check every quote appears verbatim in its cited source record
  score    score angles on unique-buyer frequency, provability, distinctiveness
  export   apply the "no proof, no claim" gate and emit the top angles
  weekend  verify + score + export in one pass, with a compact summary

Exit codes: 0 ok, 1 a check failed (unverified quote, nothing passed the gate,
bad input), 2 usage error.
"""
import argparse
import csv
import json
import os
import re
import sys

WEIGHTS = {"frequency": 0.4, "provability": 0.3, "distinctiveness": 0.3}
EMPTY_PROOF = {"", "none", "n/a", "na", "tbd", "-", "no proof", "todo"}
SOURCE_TYPES = {
    "sales_call", "support_ticket", "lost_deal", "competitor_review",
    "own_review", "reddit", "x", "forum", "survey", "interview", "other",
}
TYPE_ALIASES = {
    "call": "sales_call", "sales call": "sales_call", "sales_calls": "sales_call",
    "transcript": "sales_call", "ticket": "support_ticket",
    "support": "support_ticket", "lost deal": "lost_deal", "lost": "lost_deal",
    "review": "competitor_review", "competitor review": "competitor_review",
    "twitter": "x", "thread": "forum",
}


class InputError(Exception):
    pass


# ---------------------------------------------------------------- loading

def read_text(path):
    try:
        with open(path, "r", encoding="utf-8-sig") as fh:
            return fh.read()
    except OSError as exc:
        raise InputError("cannot read %s: %s" % (path, exc.strerror))


def load_records(path):
    """Load JSONL, a JSON array, or {"records": [...]} / {"sources": [...]}."""
    raw = read_text(path)
    stripped = raw.strip()
    if not stripped:
        return []
    if stripped[0] in "[{":
        try:
            data = json.loads(stripped)
            if isinstance(data, dict):
                for key in ("records", "sources", "quotes", "angles", "items"):
                    if isinstance(data.get(key), list):
                        return data[key]
                return [data]
            if isinstance(data, list):
                return data
        except ValueError:
            pass  # fall through to JSONL
    out = []
    for n, line in enumerate(raw.splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except ValueError:
            raise InputError("%s line %d is not valid JSON" % (path, n))
    return out


def write_jsonl(path, rows):
    text = "".join(json.dumps(r, ensure_ascii=True, sort_keys=True) + "\n" for r in rows)
    if path:
        with open(path, "w", encoding="ascii") as fh:
            fh.write(text)
    else:
        sys.stdout.write(text)


def norm_type(value):
    v = (value or "").strip().lower().replace("-", "_")
    v = TYPE_ALIASES.get(v, TYPE_ALIASES.get(v.replace("_", " "), v))
    return v if v in SOURCE_TYPES else (v or "other")


def clean_id(value):
    return re.sub(r"\s+", " ", str(value or "")).strip()


# ---------------------------------------------------------------- ingest

MD_HEAD = re.compile(r"^#{1,6}\s+(?:source\s*[:\-]\s*)?(.+?)\s*$", re.I)
MD_META = re.compile(r"^\s*(?:[-*]\s*)?(customer_id|customer|speaker|source_type|type|url|link|id)\s*:\s*(.+?)\s*$", re.I)


def parse_markdown(text, default_id):
    records, cur, body = [], None, []

    def close():
        if cur is not None:
            cur["text"] = "\n".join(body).strip()
            records.append(cur)

    for line in text.splitlines():
        m = MD_HEAD.match(line)
        if m and line.lstrip().startswith("#") and is_record_heading(line):
            close()
            cur, body = {"id": clean_id(m.group(1))}, []
            continue
        if cur is None:
            continue
        mm = MD_META.match(line)
        if mm and not body_started(body):
            key = mm.group(1).lower()
            key = {"customer": "customer_id", "speaker": "customer_id",
                   "type": "source_type", "link": "url"}.get(key, key)
            cur[key] = mm.group(2).strip()
            continue
        body.append(line)
    close()
    if not records and text.strip():
        records.append({"id": default_id, "text": text.strip()})
    return records


def is_record_heading(line):
    """A level-1 heading is a document title unless it says 'source:'."""
    stripped = line.lstrip()
    level = len(stripped) - len(stripped.lstrip("#"))
    return level >= 2 or bool(re.match(r"^#\s+source\s*[:\-]", stripped, re.I))


def body_started(body):
    return any(b.strip() for b in body)


def load_sources_any(path):
    """Load one file (jsonl/json/csv/md) or a directory of such files."""
    paths = []
    if os.path.isdir(path):
        for name in sorted(os.listdir(path)):
            if name.lower().endswith((".jsonl", ".json", ".csv", ".md", ".markdown", ".txt")):
                paths.append(os.path.join(path, name))
    else:
        paths.append(path)
    out = []
    for p in paths:
        ext = os.path.splitext(p)[1].lower()
        stem = os.path.splitext(os.path.basename(p))[0]
        if ext == ".csv":
            with open(p, "r", encoding="utf-8-sig", newline="") as fh:
                rows = list(csv.DictReader(fh))
            for r in rows:
                out.append({(k or "").strip().lower(): (v or "") for k, v in r.items()})
        elif ext in (".md", ".markdown", ".txt"):
            out.extend(parse_markdown(read_text(p), stem))
        else:
            out.extend(load_records(p))
        for r in out:
            r.setdefault("_file", p)
    return out


def normalize_sources(records):
    out, seen, warnings = [], set(), []
    for i, r in enumerate(records, 1):
        if not isinstance(r, dict):
            raise InputError("source record %d is not an object" % i)
        low = {(k or "").strip().lower(): v for k, v in r.items()}
        sid = clean_id(low.get("id") or low.get("source_id") or low.get("record_id")) or "s%03d" % i
        if sid in seen:
            warnings.append("duplicate source id %s dropped" % sid)
            continue
        seen.add(sid)
        cust = clean_id(low.get("customer_id") or low.get("customer") or low.get("speaker")
                        or low.get("speaker_id") or low.get("author"))
        text = low.get("text") or low.get("transcript") or low.get("body") or low.get("content") or ""
        rec = {
            "id": sid,
            "customer_id": cust,
            "source_type": norm_type(low.get("source_type") or low.get("type")),
            "url": clean_id(low.get("url") or low.get("link")),
            "text": str(text).replace("\r\n", "\n").strip(),
        }
        if low.get("_file") and os.path.basename(low["_file"]) != "":
            rec["file"] = os.path.basename(low["_file"])
        if not cust:
            warnings.append("%s has no customer_id; it counts as its own buyer" % sid)
        if not rec["text"]:
            warnings.append("%s has empty text" % sid)
        out.append(rec)
    return out, warnings


def load_sources(path):
    recs, _ = normalize_sources(load_sources_any(path))
    return {r["id"]: r for r in recs}


# ---------------------------------------------------------------- quotes

QUOTE_MAP = {"\u2018": "'", "\u2019": "'", "\u201a": "'", "\u201c": '"',
             "\u201d": '"', "\u201e": '"', "\u2013": "-", "\u2014": "-",
             "\u00a0": " ", "\u2026": "..."}


def collapse_ws(s):
    return re.sub(r"\s+", " ", s).strip()


def fold_typography(s):
    return "".join(QUOTE_MAP.get(ch, ch) for ch in s)


def strip_outer_quotes(s):
    s = s.strip()
    pairs = [('"', '"'), ("'", "'"), ("\u201c", "\u201d")]
    for a, b in pairs:
        if len(s) >= 2 and s[0] == a and s[-1] == b:
            return s[1:-1].strip()
    return s


def match_kind(quote, source, strict=False):
    """Return 'exact', 'whitespace', 'typography', or None."""
    if not quote:
        return None
    if quote in source:
        return "exact"
    if strict:
        return None
    q, s = collapse_ws(quote), collapse_ws(source)
    if q and q in s:
        return "whitespace"
    q2, s2 = fold_typography(q), fold_typography(s)
    if q2 and q2 in s2:
        return "typography"
    return None


def normalize_quotes(records):
    out, seen = [], set()
    for i, r in enumerate(records, 1):
        if isinstance(r, str):
            r = {"text": r}
        low = {(k or "").strip().lower(): v for k, v in r.items()}
        qid = clean_id(low.get("quote_id") or low.get("id")) or "q%03d" % i
        if qid in seen:
            raise InputError("duplicate quote id %s" % qid)
        seen.add(qid)
        angles = low.get("angle_ids") or low.get("angles") or low.get("angle_id") or []
        if isinstance(angles, str):
            angles = [a.strip() for a in re.split(r"[;,|]", angles) if a.strip()]
        out.append({
            "quote_id": qid,
            "source_id": clean_id(low.get("source_id") or low.get("source")),
            "customer_id": clean_id(low.get("customer_id") or low.get("customer") or low.get("speaker")),
            "text": str(low.get("text") or low.get("quote") or ""),
            "angle_ids": [clean_id(a) for a in angles],
        })
    return out


def load_quotes(path):
    if path.lower().endswith(".csv"):
        with open(path, "r", encoding="utf-8-sig", newline="") as fh:
            return normalize_quotes(list(csv.DictReader(fh)))
    return normalize_quotes(load_records(path))


def verify_quotes(sources, quotes, strict=False):
    results = []
    for q in quotes:
        res = {"quote_id": q["quote_id"], "source_id": q["source_id"], "status": "FAIL",
               "match": None, "reason": ""}
        src = sources.get(q["source_id"])
        text = q["text"].strip()
        if not q["source_id"]:
            res["reason"] = "no source_id cited"
        elif src is None:
            res["reason"] = "cited source %s not found" % q["source_id"]
        elif not text:
            res["reason"] = "empty quote"
        else:
            kind = match_kind(text, src["text"], strict)
            if kind is None and not strict:
                inner = strip_outer_quotes(text)
                if inner != text:
                    kind = match_kind(inner, src["text"], strict)
                    if kind:
                        kind = kind + "+outer_quotes_ignored"
            if kind:
                res.update(status="PASS", match=kind)
            else:
                res["reason"] = "quote text not found verbatim in %s (invented, paraphrased or edited)" % q["source_id"]
        cust = src["customer_id"] if src else ""
        if src and q["customer_id"] and cust and q["customer_id"].lower() != cust.lower():
            res["note"] = "quote customer_id %s differs from source customer_id %s; source wins" % (q["customer_id"], cust)
        res["customer_id"] = cust or q["customer_id"] or ("source:" + q["source_id"])
        results.append(res)
    return results


# ---------------------------------------------------------------- angles

def proof_items(angle):
    proof = angle.get("proof")
    if proof is None:
        return []
    if isinstance(proof, (str, dict)):
        proof = [proof]
    items = []
    for p in proof:
        if isinstance(p, dict):
            text = clean_id(p.get("text") or p.get("evidence") or "")
            src = clean_id(p.get("source") or p.get("url") or "")
        else:
            text, src = clean_id(p), ""
        if text.lower() in EMPTY_PROOF:
            continue
        items.append({"text": text, "source": src})
    return items


def clamp(v, lo=0, hi=3):
    try:
        v = int(round(float(v)))
    except (TypeError, ValueError):
        return None
    return max(lo, min(hi, v))


def normalize_angles(records):
    out, seen = [], set()
    for i, r in enumerate(records, 1):
        low = {(k or "").strip().lower(): v for k, v in r.items()}
        aid = clean_id(low.get("angle_id") or low.get("id")) or "a%02d" % i
        if aid in seen:
            raise InputError("duplicate angle id %s" % aid)
        seen.add(aid)
        qids = low.get("quote_ids") or low.get("quotes") or []
        if isinstance(qids, str):
            qids = [a.strip() for a in re.split(r"[;,|]", qids) if a.strip()]
        out.append({
            "angle_id": aid,
            "angle": clean_id(low.get("angle") or low.get("promise") or low.get("name")),
            "quote_ids": [clean_id(x.get("quote_id") if isinstance(x, dict) else x) for x in qids],
            "proof": proof_items(low),
            "offer": clean_id(low.get("offer") or low.get("headline") or ""),
            "provability": clamp(low.get("provability")) if low.get("provability") not in (None, "") else None,
            "distinctiveness": clamp(low.get("distinctiveness")) if low.get("distinctiveness") not in (None, "") else None,
        })
    return out


def load_angles(path):
    if path.lower().endswith(".csv"):
        with open(path, "r", encoding="utf-8-sig", newline="") as fh:
            return normalize_angles(list(csv.DictReader(fh)))
    return normalize_angles(load_records(path))


def load_corrections(path):
    if not path:
        return {}
    try:
        data = json.loads(read_text(path) or "{}")
    except ValueError:
        raise InputError("%s is not valid JSON" % path)
    if not isinstance(data, dict):
        raise InputError("corrections must be a JSON object")
    return data


def alias_fn(corrections):
    aliases = {clean_id(k).lower(): clean_id(v) for k, v in (corrections.get("customer_aliases") or {}).items()}

    def resolve(cust):
        seen = set()
        c = cust
        while c.lower() in aliases and c.lower() not in seen:
            seen.add(c.lower())
            c = aliases[c.lower()]
        return c.lower()
    return resolve


# ---------------------------------------------------------------- scoring

def score_angles(sources, quotes, angles, corrections=None, strict=False):
    corrections = corrections or {}
    resolve = alias_fn(corrections)
    quote_customer = {clean_id(k): clean_id(v) for k, v in (corrections.get("quote_customer") or {}).items()}
    excluded_quotes = {clean_id(x) for x in (corrections.get("exclude_quotes") or [])}
    angle_corr = corrections.get("angles") or {}

    verified = {r["quote_id"]: r for r in verify_quotes(sources, quotes, strict)}
    qmap = {q["quote_id"]: q for q in quotes}

    # quotes can also point at angles via angle_ids
    links = {a["angle_id"]: list(a["quote_ids"]) for a in angles}
    for q in quotes:
        for aid in q["angle_ids"]:
            if aid in links and q["quote_id"] not in links[aid]:
                links[aid].append(q["quote_id"])

    rows = []
    for a in angles:
        corr = angle_corr.get(a["angle_id"]) or {}
        buyers, used, dropped, raw = set(), [], [], 0
        for qid in links[a["angle_id"]]:
            v = verified.get(qid)
            if v is None:
                dropped.append({"quote_id": qid, "reason": "unknown quote id"})
                continue
            if qid in excluded_quotes:
                dropped.append({"quote_id": qid, "reason": "excluded by corrections"})
                continue
            if v["status"] != "PASS":
                dropped.append({"quote_id": qid, "reason": v["reason"]})
                continue
            raw += 1
            cust = quote_customer.get(qid) or v["customer_id"]
            buyers.add(resolve(cust))
            used.append(qid)
        proof = proof_items(corr) if "proof" in corr else a["proof"]
        prov = a["provability"]
        if prov is None:
            prov = 0 if not proof else 2
        dist = a["distinctiveness"]
        dist_default = dist is None
        if dist is None:
            dist = 1
        if "provability" in corr and clamp(corr["provability"]) is not None:
            prov = clamp(corr["provability"])
        if "distinctiveness" in corr and clamp(corr["distinctiveness"]) is not None:
            dist = clamp(corr["distinctiveness"])
            dist_default = False
        offer = clean_id(corr.get("offer", a["offer"]))
        rows.append({
            "angle_id": a["angle_id"],
            "angle": clean_id(corr.get("angle", a["angle"])),
            "offer": offer,
            "unique_buyers": len(buyers),
            "buyers": sorted(buyers),
            "verified_quotes": raw,
            "quote_ids": used,
            "dropped_quotes": dropped,
            "proof": proof,
            "provability": prov,
            "distinctiveness": dist,
            "distinctiveness_defaulted": dist_default,
            "excluded": bool(corr.get("exclude")),
            "note": clean_id(corr.get("note", "")),
        })

    top = max([r["unique_buyers"] for r in rows] or [0])
    for r in rows:
        freq = (r["unique_buyers"] / top) if top else 0.0
        r["frequency_norm"] = round(freq, 3)
        r["score"] = round(100 * (WEIGHTS["frequency"] * freq
                                  + WEIGHTS["provability"] * r["provability"] / 3
                                  + WEIGHTS["distinctiveness"] * r["distinctiveness"] / 3), 1)
        reasons = []
        if r["excluded"]:
            reasons.append("excluded by corrections")
        if not r["quote_ids"]:
            reasons.append("no verified quote")
        if not r["proof"]:
            reasons.append("no proof")
        if r["proof"] and r["provability"] == 0:
            reasons.append("provability 0")
        r["gate"] = "PASS" if not reasons else "BLOCKED"
        r["gate_reasons"] = reasons
    rows.sort(key=lambda r: (-r["score"], -r["unique_buyers"], r["angle_id"]))
    for i, r in enumerate(rows, 1):
        r["rank"] = i
    failed = [v for v in verified.values() if v["status"] != "PASS"]
    return rows, list(verified.values()), failed


def kept_angles(rows, top):
    return [r for r in rows if r["gate"] == "PASS"][:top]


# ---------------------------------------------------------------- output

def md_cell(s, width=70):
    s = str(s).replace("|", "\\|").replace("\n", " ")
    return s if len(s) <= width else s[: width - 3] + "..."


def quote_text(qmap, qid):
    return qmap.get(qid, {}).get("text", "").strip()


def render_verify(results, fmt):
    failed = [r for r in results if r["status"] != "PASS"]
    if fmt == "json":
        return json.dumps({"checked": len(results), "passed": len(results) - len(failed),
                           "failed": len(failed), "results": results}, ensure_ascii=True)
    lines = ["Verified %d/%d quotes." % (len(results) - len(failed), len(results)), "",
             "| quote | source | status | match | reason |", "|---|---|---|---|---|"]
    for r in results:
        lines.append("| %s | %s | %s | %s | %s |" % (r["quote_id"], r["source_id"], r["status"],
                                                     r["match"] or "", md_cell(r["reason"] or r.get("note", ""))))
    return "\n".join(lines)


def render_score(rows, fmt):
    if fmt == "json":
        slim = [{k: r[k] for k in ("rank", "angle_id", "angle", "unique_buyers", "verified_quotes",
                                   "provability", "distinctiveness", "score", "gate", "gate_reasons")}
                for r in rows]
        return json.dumps({"angles": slim, "weights": WEIGHTS}, ensure_ascii=True)
    lines = ["| # | angle | unique buyers | quotes | prov | dist | score | gate |",
             "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        gate = r["gate"] if r["gate"] == "PASS" else "BLOCKED: " + "; ".join(r["gate_reasons"])
        lines.append("| %d | %s (%s) | %d | %d | %d | %d | %.1f | %s |" % (
            r["rank"], md_cell(r["angle"], 50), r["angle_id"], r["unique_buyers"], r["verified_quotes"],
            r["provability"], r["distinctiveness"], r["score"], gate))
    return "\n".join(lines)


def render_export(rows, quotes, sources, top, fmt):
    qmap = {q["quote_id"]: q for q in quotes}
    kept = kept_angles(rows, top)
    blocked = [r for r in rows if r["gate"] != "PASS"]
    if fmt == "json":
        out = []
        for r in kept:
            out.append({
                "rank": r["rank"], "angle_id": r["angle_id"], "angle": r["angle"],
                "offer": r["offer"], "score": r["score"], "unique_buyers": r["unique_buyers"],
                "quotes": [{"quote_id": q, "text": quote_text(qmap, q),
                            "source_id": qmap[q]["source_id"],
                            "url": sources.get(qmap[q]["source_id"], {}).get("url", "")} for q in r["quote_ids"]],
                "proof": r["proof"],
            })
        return json.dumps({"kept": out, "blocked": [{"angle_id": b["angle_id"], "reasons": b["gate_reasons"]} for b in blocked]},
                          ensure_ascii=True)
    lines = ["# Offer-ready angles (top %d)" % top, ""]
    if not kept:
        lines.append("No angle passed the proof gate. No proof, no claim.")
    for i, r in enumerate(kept, 1):
        lines.append("## %d. %s" % (i, r["offer"] or r["angle"]))
        lines.append("")
        lines.append("Angle %s: %s. Score %.1f, %d unique buyers." % (r["angle_id"], r["angle"], r["score"], r["unique_buyers"]))
        lines.append("")
        lines.append("| quote | customer words (verbatim) | source | link |")
        lines.append("|---|---|---|---|")
        for q in r["quote_ids"]:
            sid = qmap[q]["source_id"]
            lines.append("| %s | \"%s\" | %s | %s |" % (q, md_cell(quote_text(qmap, q), 200), sid,
                                                        sources.get(sid, {}).get("url", "") or "(no link)"))
        lines.append("")
        lines.append("Proof:")
        for p in r["proof"]:
            lines.append("- %s%s" % (p["text"], (" (" + p["source"] + ")") if p["source"] else ""))
        lines.append("")
    if blocked:
        lines.append("## Blocked by the proof gate")
        lines.append("")
        for b in blocked:
            lines.append("- %s (%s): %s" % (b["angle_id"], md_cell(b["angle"], 50), "; ".join(b["gate_reasons"])))
    return "\n".join(lines).rstrip() + "\n"


def render_weekend(rows, results, failed, quotes, sources, top):
    kept = kept_angles(rows, top)
    lines = ["Sources: %d. Quotes checked: %d, verified: %d, failed: %d. Angles scored: %d. Kept: %d." % (
        len(sources), len(results), len(results) - len(failed), len(failed), len(rows), len(kept)), ""]
    if failed:
        lines.append("Unverified quotes (fix or drop before using them):")
        for f in failed:
            lines.append("- %s: %s" % (f["quote_id"], f["reason"]))
        lines.append("")
    lines.append(render_score(rows, "md"))
    lines.append("")
    lines.append(render_export(rows, quotes, sources, top, "md").rstrip())
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- CLI

def emit(text, out):
    if out:
        with open(out, "w", encoding="utf-8") as fh:
            fh.write(text if text.endswith("\n") else text + "\n")
    else:
        sys.stdout.write(text if text.endswith("\n") else text + "\n")


def add_common(p, need_angles=True):
    p.add_argument("--sources", required=True, help="normalized sources JSONL (or any ingest input)")
    p.add_argument("--quotes", required=True, help="quotes JSONL/JSON/CSV")
    if need_angles:
        p.add_argument("--angles", required=True, help="angles JSONL/JSON/CSV")
        p.add_argument("--corrections", help="corrections.json saved from earlier passes")
    p.add_argument("--strict", action="store_true", help="require byte-exact matches (no whitespace/typography tolerance)")
    p.add_argument("--format", choices=("md", "json"), default="md")
    p.add_argument("-o", "--out", help="write output to this file instead of stdout")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="quote_miner.py", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd")
    pi = sub.add_parser("ingest", help="normalize sources into JSONL")
    pi.add_argument("input", help="file or directory: JSONL, JSON, CSV, Markdown")
    pi.add_argument("-o", "--out")
    pv = sub.add_parser("verify", help="check quotes are verbatim in their sources")
    add_common(pv, need_angles=False)
    ps = sub.add_parser("score", help="score angles")
    add_common(ps)
    pe = sub.add_parser("export", help="export proof-backed angles")
    add_common(pe)
    pe.add_argument("--top", type=int, default=5)
    pw = sub.add_parser("weekend", help="verify + score + export")
    add_common(pw)
    pw.add_argument("--top", type=int, default=5)
    args = ap.parse_args(argv)
    if not args.cmd:
        ap.print_help()
        return 2
    try:
        if args.cmd == "ingest":
            recs, warnings = normalize_sources(load_sources_any(args.input))
            write_jsonl(args.out, recs)
            sys.stderr.write("ingested %d sources\n" % len(recs))
            for w in warnings:
                sys.stderr.write("warning: %s\n" % w)
            return 0
        sources = load_sources(args.sources)
        quotes = load_quotes(args.quotes)
        if args.cmd == "verify":
            results = verify_quotes(sources, quotes, args.strict)
            emit(render_verify(results, args.format), args.out)
            return 1 if any(r["status"] != "PASS" for r in results) else 0
        angles = load_angles(args.angles)
        corrections = load_corrections(args.corrections)
        rows, results, failed = score_angles(sources, quotes, angles, corrections, args.strict)
        if args.cmd == "score":
            emit(render_score(rows, args.format), args.out)
            return 0
        if args.cmd == "export":
            emit(render_export(rows, quotes, sources, args.top, args.format), args.out)
            return 0 if kept_angles(rows, args.top) else 1
        if args.format == "json":
            text = json.dumps({
                "sources": len(sources), "quotes_checked": len(results), "quotes_failed": len(failed),
                "failed": failed, "scores": json.loads(render_score(rows, "json"))["angles"],
                "export": json.loads(render_export(rows, quotes, sources, args.top, "json")),
            }, ensure_ascii=True)
        else:
            text = render_weekend(rows, results, failed, quotes, sources, args.top)
        emit(text, args.out)
        if failed:
            return 1
        return 0 if kept_angles(rows, args.top) else 1
    except InputError as exc:
        sys.stderr.write("error: %s\n" % exc)
        return 1


if __name__ == "__main__":
    sys.exit(main())
