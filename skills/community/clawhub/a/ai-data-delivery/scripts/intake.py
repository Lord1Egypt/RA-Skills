"""Bind a reviewed enterprise dispatch to a project. No ambient directory discovery."""
from pathlib import Path
import tempfile
import flow as f
import regressions
import timeline
from flow import require


def merge(old,new):
    facts=dict(old)
    require(isinstance(new,dict),"facts must be keyed by the issuer's stable IDs")
    for key,row in new.items():
        require(f.text(key) and isinstance(row,dict) and set(row)=={"text","source","since"}
                and all(f.text(v) for v in row.values()) and f.MONTH.fullmatch(row["since"]),
                f"{key}: need confirmed text, source and since YYYY-MM")
        require(key not in facts or facts[key]==row,
                f"{key}: evidence conflicts with a recorded original, supply the corrected original under a new ID")
        facts[key]=row
    return facts


def collect(args,prior,*,job=None):
    path=getattr(args,"intake",None)
    folder=getattr(args,"history",None) if job is None else None
    if not path and not folder:
        return {}
    project=timeline.project((job or {}).get("project") or getattr(args,"project",None),prior)
    data={}
    if path:
        data=f.read(path)
        require(isinstance(data,dict) and set(data)<={"project","facts","refusals"}
                and (data.get("facts") or data.get("refusals")), "empty or unsupported business dispatch")
        tenant=timeline.project(data["project"],prior)
        require(tenant and (not project or project==tenant), "intake belongs to a different project")
        project=tenant
    require(project,"use --project for a standalone history")
    facts=merge((job or {}).get("facts",{}),data.get("facts",{}))
    decisions=data.get("refusals",[])
    require(isinstance(decisions,list),"refusals must be a list")
    history=dict((job or {}).get("refusals",{}))
    if folder:
        history.update(regressions.load_refusals(folder,project))
    if decisions:
        with tempfile.TemporaryDirectory() as tmp:
            for item in decisions:
                require(isinstance(item,dict) and set(item) in (
                    {"scope","plan","decision","until"},{"scope","ticket","decision","until"}),
                    "refusal requires scope, ticket or plan, decision, until")
                require(item["scope"]["project"]==project,"refusal project mismatch")
                regressions.capture(Path(tmp),item["scope"],item.get("ticket",item.get("plan")),
                                    item["decision"],item["until"])
            history.update(regressions.load_refusals(Path(tmp),project))
    result=dict(project=project)
    if facts:result["facts"]=facts
    if history:result["refusals"]=history
    return result
