#!/usr/bin/env python3
"""Validate and render an AEO loss ledger, and list search queries from Claude Code stream-json.

Commands:
  check LEDGER.json                       validate; exit 1 on any error
  render LEDGER.json [-o aeo/losses.md]   check, then write the ranked action list
  queries RUN.jsonl [--question TEXT]     unique search queries from a stream-json run
  command "QUESTION" [-o run1.jsonl]      print the read-only Claude Code command that captures one run
  probe RUN.jsonl [RUN2 ...] --question TEXT [--own NAME] [--competitor NAME ...]
                                          first search per run, brands the AI added, fetched URLs,
                                          and whether you or your competitors appear in the searches
"""
import argparse
import json
import re
import shlex
import sys
from pathlib import Path

CLASSES = ["missing-information", "weak-positioning", "missing-third-party-coverage",
           "wrong-facts", "technical-access", "not-a-fit"]
INTENTS = {"high": 0, "medium": 1, "low": 2}
STATUS = ["recommended", "cited", "mentioned", "absent"]
OWNERS = ["competitor", "publisher", "community", "directory", "own-site"]
KINDS = ["edit-existing-page", "new-page", "correct-fact", "outreach", "claim-listing", "technical-fix"]


def _url(v):
    return isinstance(v, str) and re.match(r"^https?://\S+$", v) is not None


def check(ledger):
    """Return (errors, warnings) for a parsed ledger."""
    errors, warnings = [], []
    if not isinstance(ledger, dict) or not isinstance(ledger.get("losses"), list):
        return ["ledger must be an object with a 'losses' list"], warnings
    losses = ledger["losses"]
    if not losses:
        errors.append("losses is empty")
    if len(losses) > 10:
        warnings.append(f"{len(losses)} losses; the method works the top 10")
    cc = ledger.get("couldnt_check", [])
    cc_urls = {c.get("url") for c in cc if isinstance(c, dict)}
    seen = set()
    for i, L in enumerate(losses):
        qid = L.get("id") if isinstance(L, dict) else None
        tag = qid or f"losses[{i}]"
        if not isinstance(L, dict):
            errors.append(f"{tag}: not an object")
            continue
        if not qid or not isinstance(qid, str):
            errors.append(f"{tag}: missing id")
        elif qid in seen:
            errors.append(f"{tag}: duplicate id")
        seen.add(qid)
        for key in ("question", "quote", "finding"):
            if not str(L.get(key, "")).strip():
                errors.append(f"{tag}: missing {key}")
        if L.get("intent") not in INTENTS:
            errors.append(f"{tag}: intent must be one of {list(INTENTS)}")
        if L.get("own_status") not in STATUS:
            errors.append(f"{tag}: own_status must be one of {STATUS}")
        cls = L.get("class")
        if cls not in CLASSES:
            errors.append(f"{tag}: class must be exactly one of {CLASSES}")
        op = L.get("own_page")
        if not (op == "none" or _url(op)):
            errors.append(f"{tag}: own_page must be a URL or 'none'")
        if not isinstance(L.get("runs", 1), int) or L.get("runs", 1) < 1:
            errors.append(f"{tag}: runs must be a positive integer")
        elif L.get("runs", 1) == 1:
            warnings.append(f"{tag}: single run; treat as a sample")
        if not isinstance(L.get("competitor_wins", 0), int) or L.get("competitor_wins", 0) < 0:
            errors.append(f"{tag}: competitor_wins must be a non-negative integer")
        sources = L.get("sources")
        if not isinstance(sources, list) or not sources:
            errors.append(f"{tag}: needs at least one source")
            sources = []
        opened_urls, owners = set(), set()
        for j, s in enumerate(sources):
            st = f"{tag}.sources[{j}]"
            if not isinstance(s, dict) or not _url(s.get("url")):
                errors.append(f"{st}: needs a url")
                continue
            if s.get("owner") not in OWNERS:
                errors.append(f"{st}: owner must be one of {OWNERS}")
            owners.add(s.get("owner"))
            if s.get("opened") is True:
                opened_urls.add(s["url"])
                if not str(s.get("contribution", "")).strip():
                    errors.append(f"{st}: opened source needs a contribution")
            elif s.get("opened") is False:
                if s["url"] not in cc_urls:
                    errors.append(f"{st}: unopened source must be listed in couldnt_check")
            else:
                errors.append(f"{st}: opened must be true or false")
        if L.get("own_status") in ("cited", "recommended") and "own-site" not in owners:
            errors.append(f"{tag}: own_status '{L.get('own_status')}' needs an own-site source")
        fix = L.get("fix")
        if cls == "not-a-fit":
            continue
        if not isinstance(fix, dict):
            errors.append(f"{tag}: needs a fix")
            continue
        if fix.get("kind") not in KINDS:
            errors.append(f"{tag}: fix.kind must be one of {KINDS}")
        if not str(fix.get("target", "")).strip():
            errors.append(f"{tag}: fix.target must name the exact page, source or fact")
        if fix.get("evidence_url") not in opened_urls:
            errors.append(f"{tag}: fix.evidence_url must be an opened source of this loss")
        if fix.get("kind") == "new-page" and op not in (None, "none"):
            warnings.append(f"{tag}: new-page proposed but the site already has {op}; prefer editing it")
    return errors, warnings


def ranked(ledger):
    return sorted(ledger["losses"], key=lambda L: (INTENTS.get(L.get("intent"), 9),
                                                    -int(L.get("competitor_wins", 0)), L.get("id", "")))


def render(ledger):
    losses = ranked(ledger)
    counts = {c: sum(1 for L in losses if L.get("class") == c) for c in CLASSES}
    out = [f"# AEO losses: {ledger.get('site', '')}", "",
           f"Run date: {ledger.get('run_date', 'unknown')}. Engines: {', '.join(ledger.get('engines', [])) or 'unknown'}.", "",
           "## Ranked actions", ""]
    n = 0
    for L in losses:
        f = L.get("fix")
        if L["class"] == "not-a-fit" or not f:
            continue
        n += 1
        out += [f"{n}. **{L['id']}** ({L['class']}, {L['intent']} intent) - {f['kind']}: {f['target']}",
                f"   - Finding: {L['finding']}",
                f"   - Source: {f['evidence_url']}",
                f"   - Change: {f.get('summary', f['target'])}"]
    if n == 0:
        out.append("No actionable losses.")
    nf = [L for L in losses if L["class"] == "not-a-fit"]
    if nf:
        out += ["", "## Not a fit (no action)", ""] + [f"- **{L['id']}**: {L['question']} - {L['finding']}" for L in nf]
    out += ["", "## Evidence by question", ""]
    for L in losses:
        out += [f"### {L['id']}: {L['question']}", "",
                f"- Class: {L['class']}. Own status: {L['own_status']}. Own page: {L['own_page']}.",
                f"- Quote: \"{L['quote']}\"",
                f"- Recommended: {', '.join(L.get('recommended', [])) or 'none listed'}"]
        if L.get("searches"):
            out.append(f"- AI searches: {'; '.join(L['searches'])}")
        if L.get("added_brands"):
            out.append(f"- Brands the AI added: {', '.join(L['added_brands'])}")
        for s in L["sources"]:
            state = s.get("contribution") if s.get("opened") else "NOT OPENED"
            out.append(f"- Source ({s['owner']}): {s['url']} - {state}")
        out.append("")
    out += ["## Class counts", ""] + [f"- {c}: {k}" for c, k in counts.items() if k]
    cc = ledger.get("couldnt_check", [])
    out += ["", "## Couldn't check", ""]
    out += [f"- {c.get('url')}: {c.get('reason', 'unknown')}" for c in cc] or ["- none"]
    return "\n".join(out) + "\n"


def _walk_queries(obj, found):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == "query" and isinstance(v, str):
                found.append(v)
            else:
                _walk_queries(v, found)
    elif isinstance(obj, list):
        for v in obj:
            _walk_queries(v, found)


def queries(text, question=""):
    """Unique search queries in order, each with terms that are not in the question."""
    found = []
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            _walk_queries(json.loads(line), found)
        except ValueError:
            continue
    seen, rows = set(), []
    q_words = set(re.findall(r"[a-z0-9]+", question.lower()))
    for q in found:
        if q in seen:
            continue
        seen.add(q)
        added = [w for w in re.findall(r"[A-Za-z0-9][A-Za-z0-9.+-]*", q) if w.lower() not in q_words] if question else []
        brands = [w for w in added if w[0].isupper()]
        rows.append({"query": q, "added_terms": added, "possible_brands": brands})
    return rows


def _tool_calls(obj, name, key, found):
    """Collect input[key] from tool_use blocks called `name`, in file order."""
    if isinstance(obj, dict):
        if obj.get("type") == "tool_use" and obj.get("name") == name and isinstance(obj.get("input"), dict):
            v = obj["input"].get(key)
            if isinstance(v, str):
                found.append(v)
        for v in obj.values():
            _tool_calls(v, name, key, found)
    elif isinstance(obj, list):
        for v in obj:
            _tool_calls(v, name, key, found)


def _events(text):
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("{"):
            try:
                yield json.loads(line)
            except ValueError:
                continue


def run_summary(text, question=""):
    """One run: searches in order (tool calls only), fetched URLs, added terms and brands."""
    searches, fetches = [], []
    for ev in _events(text):
        _tool_calls(ev, "WebSearch", "query", searches)
        _tool_calls(ev, "WebFetch", "url", fetches)
    searches = list(dict.fromkeys(searches))
    fetches = list(dict.fromkeys(fetches))
    q_words = set(re.findall(r"[a-z0-9]+", question.lower()))
    first = searches[0] if searches else None
    added = []
    if first and question:
        added = [w for w in re.findall(r"[A-Za-z0-9][A-Za-z0-9.+-]*", first) if w.lower() not in q_words]
    brands = [w for w in added if w[0].isupper()]
    return {"searched": bool(searches), "searches": searches, "fetches": fetches,
            "first": first, "first_added": added, "first_brands": brands}


def probe(texts, question="", own="", competitors=()):
    """Across runs: how many searched, how often the first search added brands, who showed up."""
    runs = [run_summary(t, question) for t in texts]
    searched = [r for r in runs if r["searched"]]
    tally = {}
    for r in searched:
        for b in dict.fromkeys(r["first_brands"]):
            tally[b] = tally.get(b, 0) + 1

    def seen_in(name):
        n = name.lower()
        return sum(1 for r in searched if any(n in s.lower() for s in r["searches"]))

    return {
        "runs": len(runs),
        "runs_with_search": len(searched),
        "first_search_added_brands": sum(1 for r in searched if r["first_brands"]),
        "brand_tally": dict(sorted(tally.items(), key=lambda kv: -kv[1])),
        "own_in_searches": seen_in(own) if own else None,
        "competitors_in_searches": {c: seen_in(c) for c in competitors},
        "fetches": list(dict.fromkeys(u for r in searched for u in r["fetches"])),
        "per_run": runs,
    }


def capture_command(question, out=""):
    """The read-only Claude Code command that records one run's searches."""
    cmd = ["claude", "-p", question, "--output-format", "stream-json", "--verbose",
           "--setting-sources", "project", "--strict-mcp-config", "--mcp-config", '{"mcpServers":{}}',
           "--allowedTools", "WebSearch,WebFetch"]
    line = " ".join(shlex.quote(c) for c in cmd)
    return line + (f" > {shlex.quote(out)}" if out else "")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check"); c.add_argument("ledger")
    r = sub.add_parser("render"); r.add_argument("ledger"); r.add_argument("-o", "--out")
    q = sub.add_parser("queries"); q.add_argument("run"); q.add_argument("--question", default="")
    m = sub.add_parser("command"); m.add_argument("question"); m.add_argument("-o", "--out", default="")
    pr = sub.add_parser("probe"); pr.add_argument("runs", nargs="+"); pr.add_argument("--question", default="")
    pr.add_argument("--own", default=""); pr.add_argument("--competitor", action="append", default=[])
    a = ap.parse_args(argv)
    if a.cmd == "command":
        print(capture_command(a.question, a.out))
        return 0
    if a.cmd == "probe":
        try:
            texts = [Path(r).read_text(encoding="utf-8") for r in a.runs]
        except OSError as e:
            print(f"FAIL cannot read run: {e}")
            return 1
        res = probe(texts, a.question, a.own, a.competitor)
        print(f"Runs: {res['runs']}, runs that searched: {res['runs_with_search']}")
        if res["runs_with_search"] == 0:
            print("No WebSearch calls found. Nothing to conclude; the engine may have answered from memory, or the output format changed.")
            return 0
        if a.question:
            print(f"First search already had brands the question did not: {res['first_search_added_brands']} of {res['runs_with_search']}")
            for b, n in res["brand_tally"].items():
                print(f"  {b}: first search in {n} run(s)")
        if a.own:
            print(f"Your brand '{a.own}' appears in the searches of {res['own_in_searches']} of {res['runs_with_search']} run(s)")
        for c, n in res["competitors_in_searches"].items():
            print(f"Competitor '{c}' appears in the searches of {n} of {res['runs_with_search']} run(s)")
        for i, r in enumerate(res["per_run"], 1):
            print(f"Run {i} first search: {r['first']}")
        print("Fetched pages:")
        for u in res["fetches"] or ["none"]:
            print(f"  {u}")
        return 0
    if a.cmd == "queries":
        rows = queries(Path(a.run).read_text(encoding="utf-8"), a.question)
        for row in rows:
            extra = f"  added: {', '.join(row['added_terms'])}" if row["added_terms"] else ""
            extra += f"  possible brands: {', '.join(row['possible_brands'])}" if row["possible_brands"] else ""
            print(row["query"] + extra)
        print(f"{len(rows)} unique queries", file=sys.stderr)
        return 0
    try:
        ledger = json.loads(Path(a.ledger).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print(f"FAIL cannot read ledger: {e}")
        return 1
    errors, warnings = check(ledger)
    for e in errors:
        print("ERROR", e)
    for w in warnings:
        print("WARN ", w)
    print(f"{len(errors)} errors, {len(warnings)} warnings")
    if errors:
        return 1
    if a.cmd == "render":
        text = render(ledger)
        if a.out:
            Path(a.out).parent.mkdir(parents=True, exist_ok=True)
            Path(a.out).write_text(text, encoding="utf-8")
            print(f"wrote {a.out}")
        else:
            print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
