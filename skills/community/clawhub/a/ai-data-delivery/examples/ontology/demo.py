"""Offline handoff exercise. Synthetic records and host grants never leave this process."""
from pathlib import Path
import json
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import ontology as model
import ontology_api as api


def exercise():
    months = ["2026-01", "2026-02", "2026-03"]
    assets = {
        "project": "workshop", "title": "Training hours", "relations": [],
        "objects": [{"id": "shifts", "name": "Shifts", "key": "id",
                     "columns": ["id", "day", "team", "duration"],
                     "rows": [[2*i+j, m+"-1"+str(j), "West", hours]
                              for i, m in enumerate(months) for j, hours in enumerate([6, 5])]}],
        "documents": [{"id": "normal", "title": "Regular terms", "version": "1",
                       "month": months[0], "text": "Credit up to 8 hours per team per month."}],
    }
    form = {
        "project": assets["project"],
        "parameters": {"cap": [{"since": months[0], "value": 8, "source": "normal"}]},
        "nodes": [
            {"id": "hours", "name": "Recorded hours", "description": "Monthly total by team",
             "fields": {"team": "Team", "actual": "Recorded hours"}, "grain": ["team"],
             "depends": ["shifts"], "sources": ["normal"], "source": "shifts",
             "select": {"team": "team", "actual": "sum(duration)"},
             "where": "day >= :start AND day < :end", "group": ["team"]},
            {"id": "credited", "name": "Credited hours", "description": "Monthly cap per team",
             "fields": {"team": "Team", "actual": "Recorded hours", "credit": "Credited hours"},
             "grain": ["team"], "depends": ["hours"], "sources": ["normal"], "source": "hours",
             "select": {"team": "team", "actual": "actual", "credit": "min(actual,:cap)"}},
        ],
        "checks": [{"node": "credited", "month": m, "column": "credit",
                    "op": "sum", "equals": 8} for m in months],
    }
    baseline = model.publish(form, assets, months)
    feb = {"id": "exception", "title": "February exception", "version": "1",
           "month": months[1], "text": "In February only, credit up to 9 hours per team."}
    data, revised, _ = model.amend(
        baseline, assets, feb, "cap", 9, [dict(form["checks"][1], equals=9)], until=months[1])

    # The receiving side loads the delivered file. Customer data and grants stay with the host.
    with tempfile.TemporaryDirectory() as folder:
        dest = Path(folder) / "handoff"
        model.deliver(revised, data, dest)
        saved = model.read(dest / "model.json")
    grant = dict(project="workshop", enabled=True, expires=time.time()+60,
                 revision=saved["revision"], months=months, nodes=["credited"],
                 documents=["normal", "exception"], tables=[])

    def ask(request):
        return api.answer(saved, data, grant, request)

    query = dict(op="query", node="credited", months=months, columns=["period", "actual", "credit"])
    answer = ask(query)
    citations = {m: e["sources"] for m, e in answer["evidence"].items()}
    verify = dict(op="validate", request=query, receipt=answer["receipt"], citations=citations)
    if not ask(verify)["ok"]:
        raise RuntimeError("Expected a current receipt")
    grant["withdrawn"] = ["exception"]
    try:
        ask(verify)
    except ValueError as exc:
        if "knowledge unavailable" not in str(exc):
            raise
    else:
        raise RuntimeError("A withdrawn source must invalidate the receipt")
    remaining = ask(dict(query, months=[months[0], months[2]]))
    return dict(columns=answer["columns"], rows=answer["rows"], citations=citations,
                receipt_after_withdrawal="blocked", still_available=remaining["rows"])


if __name__ == "__main__":
    print(json.dumps(exercise(), ensure_ascii=False, indent=2))
