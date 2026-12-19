"""One bounded query over a retained delivery. No database, model call or writes."""
import argparse
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import flow as f
import handoff
import tickets
import timeline
from flow import require


class _Notice:
    """Reuse the notice selector for inline text, never treat text as a path."""
    def __init__(self, body):
        self.body = body

    def read_text(self, encoding):
        return self.body


def _inputs(args):
    raw = args.batch
    notice = None
    if args.file:
        if args.file.suffix.lower() == ".json":
            require(raw is None, "only one JSON brief")
            raw = str(args.file)
        else:
            notice = args.file.read_text("utf-8-sig").strip()
            require(f.text(notice), "empty correction notice")
    data = {}
    if raw is not None:
        data = json.load(sys.stdin, object_pairs_hook=f.unique) if raw == "-" else f.read(raw)
        if isinstance(data, list):
            data = dict(questions=data)
        f.shape(data, "project questions proposals notice", "", "brief")
    if "notice" in data:
        require(notice is None and f.text(data["notice"]), "supply one nonempty notice")
        notice = data["notice"]
    questions = data.get("questions", [])
    proposals = data.get("proposals", [])
    require(isinstance(questions, list) and isinstance(proposals, list), "questions and proposals must be lists")
    if any(x is not None for x in (args.question, args.period, args.path)):
        require(f.text(args.question), "give --question with --period or --path")
        row = {"question": args.question}
        if args.period is not None:
            row["period"] = args.period
        if args.path is not None:
            row["path"] = args.path
        questions.append(row)
    if args.proposal:
        p = f.read(args.proposal)
        proposals.extend(p if isinstance(p, list) else [p])
    for q in questions:
        f.shape(q, "question period path", "question", "question")
        require(f.text(q["question"]), "supply a question")
        if "period" in q:
            require(f.text(q["period"]) and f.MONTH.fullmatch(q["period"]), "period YYYY-MM required")
        if "path" in q:
            require("period" in q and f.names(q["path"]) and q["path"], "path requires period and nonempty keys")
    return data, notice, questions, proposals


def _binding(model, path):
    """Only a proven one-row projection can resolve an output column unambiguously."""
    if not path or len(path) != 3:
        return None
    output, _, column = path
    projection = model["spec"]["outputs"].get(output)
    if not (isinstance(projection, dict) and projection.get("by") and
            isinstance(projection.get("value"), list) and column in projection["value"]):
        return None
    source = projection["from"]
    seen = set()
    while source in model.get("objects", {}) and source not in seen:
        seen.add(source)
        obj = model["objects"][source]
        if column in obj.get("fields", {}):
            return source + "." + column
        keep = obj.get("keep", "" if obj.get("fields") else "*")
        if keep != "*" and column not in (keep.split() if isinstance(keep, str) else keep):
            break
        source = obj["from"].split()[0]
    return None


def _lookup(state, question, period, path, proof):
    revision = state["periods"][period]["version"] if period else state["active"]
    model = state["versions"][revision]
    if not model.get("objects"):
        return dict(status="unavailable", reason="object model not retained")
    result = handoff.recall(state, [], period=period, question=question)["lookup"]
    ref = _binding(model, path)
    if ref:
        if result["status"] == "not_found":
            result = handoff.recall(state, [], period=period, question=ref)["lookup"]
            result["via"] = "path"
        elif result["status"] == "ambiguous" and ref in {r["field"] for r in result["candidates"]}:
            result = handoff.recall(state, [], period=period, question=ref)["lookup"]
            result["via"] = "path"
        elif result["status"] == "matched" and result["candidates"][0]["field"] != ref:
            # A requested path and an independently matching question can differ.
            result.update(status="conflict", requested=ref, next="Check the question and output column.")
    if result["status"] == "matched":
        name, field = result["candidates"][0]["field"].split(".")
        result["formula"] = model["objects"][name]["fields"][field]
    if not proof:
        result.pop("model")
    return result


def _read(args, state, q, at, reports):
    p, path = q["period"], q.get("path")
    fallback = dict(status="unavailable", reason="publication not retained")
    if p not in state["periods"]:
        return fallback
    history = state.get("journal", {}).get("history", {max(state["periods"]): {}})
    if at == "first" and p not in history:
        return fallback
    selection = SimpleNamespace(period=p, project=args.project, prior=args.prior, as_of=at, path=None)
    visible, receipt = timeline.select(selection, state)
    result = {k: receipt[k] for k in ("observed", "changed_at", "issued")}
    if args.proof:
        result.update(receipt)
    version = receipt["version"]
    result["lookup"] = _lookup(visible, q["question"], p, path, args.proof)
    if path:
        digest = receipt["report"]
        location = (args.prior / (p + ".json") if digest == state["periods"][p]["report"]
                    else timeline.locate(args.prior, digest))
        if digest not in reports:
            try:
                reports[digest] = timeline.check_report(location, digest)
            except FileNotFoundError:
                return dict(result, status="unavailable", reason="restore report " + location.name)
        value = reports[digest]
        for key in path:
            if not isinstance(value, dict) or key not in value:
                return dict(result, status="unavailable", reason=f"missing report key {key}")
            value = value[key]
        require(not isinstance(value, (dict, list)), "select a scalar report field")
        result["value"] = value
    result["version"] = version
    return dict(result, status="verified" if path else result["lookup"]["status"])


def _question(args, state, q, reports):
    if "period" not in q:
        return dict(lookup=_lookup(state, q["question"], None, None, args.proof))
    first, latest = (_read(args, state, q, a, reports) for a in ("first", "latest"))
    missing = {"status": "unavailable", "reason": "period not retained"}
    current = latest.pop("lookup", missing)
    if first.get("lookup") == current:
        first.pop("lookup", None)
    for item in (first, latest):
        if not args.proof and "version" in item:
            item["model_hint"] = item.pop("version")[:12]
    return dict(period=q["period"], first=first, latest=latest, lookup=current)


def _change(state, notice):
    model = state["versions"][state["active"]]
    info = handoff.recall(state, [], notice=_Notice(notice))
    output = {k: info[k] for k in ("objects", "tables", "outputs", "index", "params") if k in info}
    tokens = set(handoff._TOKEN.findall(notice))
    for name, value in model["spec"].get("params", {}).items():
        if name in tokens:
            output.setdefault("params", {})[name] = value
    # Show actual link conditions and existing projections that a change could replace.
    for name, item in output.get("objects", {}).items():
        entry = output["objects"][name] = dict(item)
        obj = model["objects"][name]
        if obj.get("join"):
            entry["links"] = obj["join"]
        if obj.get("keep"):
            entry["keep"] = obj["keep"]
    if info["lookup"]["status"] != "matched":
        output["lookup"] = dict(status=info["lookup"]["status"],
                                candidates=[c["field"] for c in info["lookup"]["candidates"]])
    return output


def _proposal(state, project, row, proof):
    f.shape(row, "scope plan", "scope plan", "proposal")
    tickets._scope(row["scope"])
    require(row["scope"]["project"] == project, "proposal project mismatch or unbound delivery")
    history = state.get("regressions", {}).get("refusals")
    if history is None:
        tickets._proposal(row["scope"], row["plan"])
        return dict(status="unavailable", matches=[], requires_review=True, reason="refusal records not retained")
    response = tickets.recall(history, row["scope"], row["plan"])
    if proof:
        return response
    matches = [{k: v[k] for k in ("basis", "differences", "period", "until", "evidence")}
               for v in response["matches"]]
    return dict(status=response["status"], matches=matches, requires_review=True)


def run(argv, runner):
    parser = argparse.ArgumentParser(prog="close.py brief", description=__doc__, allow_abbrev=False)
    parser.add_argument("--prior", type=Path, required=True)
    parser.add_argument("--project")
    parser.add_argument("--file", type=Path, help="correction notice or JSON brief")
    parser.add_argument("--batch", help="JSON brief, or - for stdin")
    parser.add_argument("--question")
    parser.add_argument("--period")
    parser.add_argument("--path", nargs="+")
    parser.add_argument("--proposal", type=Path)
    parser.add_argument("--proof", action="store_true")
    parser.add_argument("--fact", action="append", help="restrict returned facts to this ID, repeatable")
    args = parser.parse_args(argv)
    data, notice, questions, proposals = _inputs(args)
    state = runner.previous(args.prior, preview=True)
    project = state.get("journal", {}).get("project")
    if args.project is not None:
        require(f.text(args.project) and args.project == project, "project mismatch or unbound delivery")
    if "project" in data:
        require(f.text(data["project"]) and data["project"] == project, "project mismatch or unbound delivery")
    reports = {}
    result = dict(project=project,
                  questions=[_question(args, state, q, reports) for q in questions],
                  proposals=[_proposal(state, project, row, args.proof) for row in proposals])
    current = notice or any("period" not in q for q in questions)
    if current:
        result["on"] = state["revision"]
    if notice:
        result["change"] = _change(state, notice)
    # Facts are current handoff evidence with a business-effective date. Never
    # insert them into the historical receipt as if they were already known then.
    dates = [q["period"] for q in questions if q.get("period") in state["periods"]]
    cutoff = max(state["periods"]) if current or not questions else max(dates, default="")
    facts = {k: v for k, v in state.get("facts", {}).items() if v["since"] <= cutoff}
    picks = list(dict.fromkeys(args.fact)) if args.fact else sorted(facts)
    if not args.proof and args.fact is None and len(picks) > 8:
        tokens = handoff._terms("\n".join(q["question"] for q in questions) + "\n" + (notice or ""))
        picks.sort(key=lambda k: -len(tokens & handoff._terms(facts[k]["text"])))
        result["other_fact_ids"] = picks[8:]
        picks = picks[:8]
    result["facts"] = {k: facts[k] for k in picks if k in facts}
    if args.fact:
        result["unavailable_facts"] = [k for k in picks if k not in facts]
    return result
