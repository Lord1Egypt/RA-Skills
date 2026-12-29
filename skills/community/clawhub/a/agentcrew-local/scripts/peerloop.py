"""Explicit two-member review, with bounded revision and no retries on provider errors."""
import json
import os
import subprocess
import sys
import time
from types import SimpleNamespace
import budget
import members


SUPPORTED = {"doubao", "muse", "mock", "codex", "antigravity", "workbuddy"}


def project_env():
    return {k:v for k,v in os.environ.items() if not any(x in k.upper() for x in ('API_KEY','PASSWORD','SECRET','TOKEN','CREDENTIAL','GOOGLE_GENAI_USE_VERTEXAI'))}


def supported(m):
    if m and m["tool"] in ("doubao","muse"):
        return m["model"] in (("doubao-web","doubao-work-cli") if m["tool"]=="doubao" else ("muse-web",))
    return m and m["tool"] in SUPPORTED and (
        m["tool"] != "workbuddy" or m["model"] in members.POINT_MODELS or m["model"] == "hy4flash-free"
    )


def pair_ok(x,y):
    return supported(x) and supported(y) and (
        (x["tool"]=="mock") == (y["tool"]=="mock")
        and not (x["tool"]==y["tool"]=="doubao")
        and x["name"] != y["name"]
        and (x["tool"],x["model"]) != (y["tool"],y["model"])
    )


def plan(c,db,a):
    """Candidate lists express suitability. Prefer separate tools, then lightest load."""
    with budget.atomic(db):
        c.require(not db.execute("SELECT 1 FROM jobs WHERE id=?",(a.id,)).fetchone(),"Task exists")
        c.require(a.goal.strip() and len(a.goal)<=4000 and a.must and all(k.strip() and len(k)<=500 for k in a.must),"Goal and acceptance checks required")
        for dep in a.after:
            c.job(db,dep)
        roster={r["name"]:dict(r) for r in db.execute("SELECT name,tool,model FROM members")}
        pool=set(a.authors+a.reviewers)
        c.require(all(supported(roster.get(n)) for n in pool),"Unknown or unsupported candidate")
        c.require(len({roster[n]["tool"]=="mock" for n in pool})==1,"Mixed simulation/live pool")
        load=dict(db.execute("""SELECT name,count(*) FROM (
            SELECT * FROM assignments UNION ALL SELECT * FROM peer_assignments
            ) a JOIN jobs j ON j.id=a.job WHERE state NOT IN ('accepted','cancelled') GROUP BY name"""))
        pairs=[(roster[x],roster[y]) for x in a.authors for y in a.reviewers if pair_ok(roster[x],roster[y])]
        c.require(pairs,"No independent reviewer available")
        x,y=min(pairs,key=lambda pair:(pair[0]["tool"]==pair[1]["tool"],sum(load.get(m["name"],0) for m in pair)))
        inputs={}
        for key in getattr(a,"inputs",[]) or []:
            src=c.job(db,key)
            c.require(src["state"]=="accepted" and src["hash"],"Input must be accepted")
            c.require((src["agent"] in c.MOCK)==(x["tool"]=="mock"),"No simulation/live crossover")
            inputs[key]=src["hash"]
        result=dict(id=a.id,goal=a.goal,author=x,reviewer=y,after=a.after,must=a.must,inputs=inputs)
        stamp=c.digest(c.dump(result).encode())
        if a.commit is not None:
            c.require(stamp==a.commit,"Plan changed; preview again")
            c.add(db,SimpleNamespace(id=a.id,goal=a.goal,member=x["name"],peer_member=y["name"],
                                     peer=None,pool=None,after=a.after,contains="",json_object=False))
            c.log(db,a.id,"acceptance",c.dump(a.must))
            if inputs:
                c.log(db,a.id,"inputs",c.dump(inputs))
        return dict(result,confirmation=stamp,committed=a.commit is not None)


def answers_for(path):
    if not path:
        return {}
    entries=json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(entries,dict) or not all(
        key.strip() and isinstance(v,str) and v.strip() and len(v)<=2000 for key,v in entries.items()
    ):
        raise ValueError("Invalid answer map")
    return entries


def run(c, db, home, a):
    key = a.id
    first = c.job(db, key)
    author, reviewer = members.get(db, key), members.get_peer(db, key)
    c.require(author and reviewer and first["peer"], "Two registered members required")
    live = first["agent"] in c.REAL
    c.require(live == a.live, "Explicit --live required for real members")
    c.require(pair_ok(author,reviewer) and (first["agent"],first["peer"])==(author["tool"],reviewer["tool"]),
              "Need distinct supported members matching this task")
    answers=answers_for(getattr(a,"answers",None))
    quotas={False:getattr(a,"points_writes",0),True:a.points_reviews}
    def needs_points(m):
        return m["tool"]=="workbuddy" and m["model"]!="hy4flash-free"
    c.require(a.must and all(k.strip() for k in a.must), "Specify acceptance checks")
    c.verify_team(db,key)
    c.project_inputs(db,home,key)
    tools = c.discover() if live else {}
    if live:
        for member in (author,reviewer):
            tool=member["tool"]
            c.require(not c.disconnected(home, tool), "Agent 已在看板断开，请先重新连接")
            if tool in ("doubao","muse"):
                c.require(tool in getattr(a,"project_tools",()),"Use project-run with explicit text tools")
                if tool=="doubao":
                    c.require(c.doubao_work.selected(home),"Select Doubao Work CLI first")
                    tools[tool]["path"]=c.doubao_work.detect()
                c.require(tools[tool].get("path"),"Missing project text adapter")
                continue
            exe=tools.get(tool,{}).get("path")
            c.require(exe and member["model"] in c.options.models(tool,exe),"Unavailable member: "+member["name"])
    launches = reviews = 0
    while True:
        with budget.atomic(db):
            j = c.job(db, key)
            state = j["state"]
            required = c.required_text(db,key)
            if required:
                c.require(set(a.must) == set(required),"Acceptance checks changed")
            elif state!="accepted":
                c.log(db,key,"acceptance",c.dump(a.must))
            c.require(author==members.get(db,key) and reviewer==members.get_peer(db,key),
                      "Member binding changed")
            c.require(all(c.job(db,k)["state"]=="accepted" for k in json.loads(j["deps"])),
                      "Paused: dependencies not accepted")
            if state == "waiting":
                answer=answers.get(j["note"])
                c.require(answer,"Paused: unanswered question")
                ref=db.execute("SELECT max(seq) FROM events WHERE id=? AND kind='waiting'",(key,)).fetchone()[0]
                c.control(db,home,SimpleNamespace(command="answer",id=key,text=answer,ref=ref))
                continue
            if state == "accepted":
                return dict(state=state, launches=launches, reviews=reviews)
            if state == "review" and j["reviewed"] and j["note"].startswith("Peer pass:"):
                text = c.read_verified(home,j)
                missing = [k for k in a.must if k not in text]
                diagnostic=c.project_team.check_file(db,key,text)
                if not missing and not diagnostic:
                    c.control(db,home,SimpleNamespace(command="approve",id=key,hash=j["hash"],text="Peer pass + hash + required text: "+", ".join(a.must)))
                    continue
                reason = diagnostic or "Missing: "+", ".join(missing)
            elif state == "failed" and j["reviewed"] and j["note"].startswith("Peer reject:"):
                reason = j["note"]
            elif state in ("queued","peer-queued") or (state=="review" and not j["reviewed"]):
                reason = None
            else:
                raise ValueError("Paused at "+state+": "+j["note"][:140])
            if launches >= a.limit or (live and budget.blocked(db,key)):
                raise ValueError("Paused: launch limit")
            if state=="queued" and needs_points(author):
                c.require(quotas[False]>0,"Paused: author points allowance required")
            if state in ("queued","review","peer-queued","failed") and needs_points(reviewer):
                c.require(quotas[True]>0,"Paused: reviewer points allowance required")
            if reason:
                c.require(j["retries"] < a.reworks, "Paused: rework limit")
                c.retry(db,j,reason)
                continue
            if state == "review":
                c.control(db,home,SimpleNamespace(command="review",id=key))
                continue
            if getattr(a,"stop",None) and a.stop.is_set(): raise ValueError("已暂停")
            peer = state=="peer-queued"
            tool = j["peer"] if peer else j["agent"]
            args = [sys.executable,"-I","-B",c.__file__,"--home",str(home),"run","--only",key,"--timeout","300" if tool in ("workbuddy","antigravity") and hasattr(a,"project_tools") else "100"]
            if live:
                exe = tools.get(tool,{}).get("path")
                c.require(exe,"Missing adapter")
                args += ["--live",tool,"--exe",exe]
                if tool in ("muse","doubao"): args.append("--project-text")
                if needs_points(reviewer if peer else author):
                    c.require(quotas[peer]>0,"Paused: WorkBuddy turn allowance exhausted")
                    c.require(not members.consent(db,key),"Existing point authorization; use manual run")
                    db.execute("INSERT OR REPLACE INTO point_consent(job,expires,spent) VALUES(?,?,0)",(key,int(time.time())+180))
                    if hasattr(a,"shared_points"):
                        c.require(a.shared_points[0]>0,"Paused: project WorkBuddy allowance exhausted")
                        a.shared_points[0]-=1
                        quotas[False]=quotas[True]=a.shared_points[0]
                    else:
                        quotas[peer]-=1
        try:
            r=subprocess.run(args,env=project_env(),capture_output=True,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        finally:
            if live and needs_points(reviewer if peer else author):
                db.execute("UPDATE point_consent SET spent=1 WHERE job=?",(key,))
        reviews+=int(peer)
        launches+=1
        after=c.job(db,key)
        if after["turn"]==j["turn"]+1:
            m=reviewer if peer else author
            c.log(db,key,"reviewer-turn" if peer else "author-turn",c.dump(dict(
                member=m["name"],model=m["model"],turn=after["turn"],state=after["state"],
                artifact=after["artifact"],hash=after["hash"])))
        if r.returncode or after["turn"]!=j["turn"]+1:
            raise ValueError("Paused: "+r.stdout.decode("utf8","replace")[-220:])

