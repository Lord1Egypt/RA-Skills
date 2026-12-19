"""Sparse journal of published reports. Business month and observation time are independent."""
import datetime
from pathlib import Path
import re
from flow import require, read, write, ledger_hash, MONTH, text


def day(value, month):
    require(isinstance(value,str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}",value)
            and value[:7]==month,"issue date must be within its publication month")
    return datetime.date.fromisoformat(value).isoformat()


def project(request, prior):
    name=(prior or {}).get("journal",{}).get("project")
    if request is not None:
        require(text(request) and request==request.strip() and len(request)<=160,"invalid project")
        require(name is None or name==request,"wrong project, reopen its own receipt")
    return name or request


def locate(root, digest):
    require(re.fullmatch("[0-9a-f]{64}",digest),"invalid report reference")
    return Path(root)/"superseded"/(digest+".json")


def check_report(path,digest):
    report=read(path)
    require(ledger_hash(report)==digest,f"{path.name}: altered period evidence")
    return report


def append(args,job,prior,state,stage):
    month=args.month
    old=(prior or {}).get("journal",{})
    tenant=project(job.get("project"),prior) or "local-"+job["revision"]
    history=dict(old.get("history",{}))
    if prior and not old:
        # The last observable delivery can be imported. Never extrapolate earlier snapshots.
        history[max(prior["periods"])]=dict(deltas=prior["periods"],issued=None,receipt=prior["revision"])
    for key in retained(history,state["periods"]):
        src=(args.prior/(key[0]+".json") if prior["periods"][key[0]]["report"]==key[1]
             else locate(args.prior,key[1]))
        dest=locate(stage,key[1])
        dest.parent.mkdir(exist_ok=True)
        write(dest,check_report(src,key[1]))
    diff={p:r for p,r in state["periods"].items() if not prior or prior["periods"].get(p)!=r}
    history[month]=dict(deltas=diff,issued=day(args.issued,month) if args.issued else None,
                        release=job["revision"])
    return dict(project=tenant,history=history)


def retained(history,latest):
    return {(p,row["report"]) for pub in history.values() for p,row in pub["deltas"].items()
            if latest[p]["report"]!=row["report"]}


def validate(root,state,preview):
    journal=state.get("journal")
    if journal is None:
        return
    require(text(journal["project"]),"missing project")
    history=journal["history"]
    latest={}
    require(history and sorted(history)==sorted(m for m in state["periods"] if m>=min(history)),
            "incomplete receipt history")
    for month,pub in sorted(history.items()):
        if pub["issued"] is not None:
            day(pub["issued"],month)
        require(month in pub["deltas"],"missing publication")
        for p,row in pub["deltas"].items():
            require(p<=month and row["version"] in state["versions"] and
                    set(row["feeds"])==set(state["views"]),"invalid historical binding")
            latest[p]=row
    require(latest==state["periods"],"journal conflicts with latest delivery")
    if not preview:
        for _,digest in retained(history,latest):
            check_report(locate(root,digest),digest)


def select(args,state):
    if args.project is not None:
        require(state.get("journal",{}).get("project")==args.project,"project mismatch or unbound delivery")
    p=args.period
    if p is None:
        require(args.as_of is None and not args.path,"--as-of and --path require --period")
        return state,None
    require(p in state["periods"],"period not retained")
    latest=max(state["periods"])
    history=state.get("journal",{}).get("history",{latest:dict(deltas=state["periods"],issued=None)})
    at=args.as_of if args.as_of is not None else "latest"
    month={"first":p,"latest":latest}.get(at,at)
    if not MONTH.fullmatch(month):
        cutoff=day(at,at[:7])
        month=cutoff[:7]
        require(month in history,"date outside retained deliveries")
        issued=history[month]["issued"]
        require(issued is not None,"issue day unknown, choose a retained publication month")
        if cutoff<issued:
            month=max((m for m in history if m<month),default="")
    require(month in history and month>=p,"requested receipt not retained or not issued")
    when=max(m for m in history if m<=month and p in history[m]["deltas"])
    pub=history[when]
    row=pub["deltas"][p]
    facts=dict(period=p,observed=month,changed_at=when,issued=pub["issued"],
               observation_issued=history[month]["issued"],project=state.get("journal",{}).get("project"),
               version=row["version"],report=row["report"])
    facts.update({k:pub[k] for k in ("release","receipt") if k in pub})
    if args.path:
        location=(args.prior/(p+".json") if state["periods"][p]["report"]==row["report"]
                  else locate(args.prior,row["report"]))
        value=check_report(location,row["report"])
        for key in args.path:
            require(isinstance(value,dict) and key in value,f"{key} unavailable in selected report")
            value=value[key]
        facts.update(path=args.path,value=value)
    # The revision is for discovery only. Never emit an amendment token for a period read.
    visible=dict(state,periods={**state["periods"],p:row})
    if "decisions" in state:
        visible["decisions"]=[r for r in state["decisions"] if r.get("adopted",when)<=month]
    return visible,facts
