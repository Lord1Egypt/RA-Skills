"""Safe workbench builder with explicit preview confirmation: validate a supervisor-proposed data manifest."""
import re
import copy
import json
import sqlite3
import hashlib
import hmac
from types import SimpleNamespace
import members
import budget
from pathlib import Path
import skills
def preview_workbench(spec, *, registered_tools, available_skills, skill_conflicts=()):
    """Pure planning: no DB writes, no installs, no launch. All values are data."""
    if not isinstance(spec,dict) or set(spec)!={'version','name','roles','steps'} or type(spec['version']) is not int or spec['version']!=1:
        raise ValueError('Unsupported workbench schema')
    ident=lambda v:isinstance(v,str) and re.fullmatch('[a-z][a-z0-9-]{0,31}',v)
    text=lambda v,limit:isinstance(v,str) and 0<len(v.strip())<=limit
    if not ident(spec['name']):raise ValueError('Invalid workbench ID')
    roles,steps=spec['roles'],spec['steps']
    if not isinstance(roles,list) or not 1<=len(roles)<=16 or not isinstance(steps,list) or not 1<=len(steps)<=32:raise ValueError('Bounded roles and steps')
    rolemap={}
    pending=[]
    for role in roles:
        if not isinstance(role,dict) or set(role)!={'id','responsibility','tool','model','skills'} or not ident(role['id']) or role['id'] in rolemap:
            raise ValueError('Duplicate or invalid role')
        if not text(role['responsibility'],600) or not text(role['tool'],48) or not isinstance(role['model'],str) or not re.fullmatch('[a-zA-Z0-9][a-zA-Z0-9._-]{0,100}',role['model']) or not isinstance(role['skills'],list) or not all(text(s,80) for s in role['skills']):
            raise ValueError('Invalid role capability details')
        if role['tool'] not in members.SUPPORTED_TOOLS:raise ValueError('Unsupported role tool')
        if role['tool']=='dot':pending.append({'kind':'dot_external_chat_only','role':role['id']})
        if role['tool'] not in registered_tools or role['model'] not in registered_tools[role['tool']]:
            pending.append({'kind':'tool_model_unconfirmed','role':role['id'],'tool':role['tool'],'model':role['model']})
        for skill in dict.fromkeys(role['skills']):
            if skill in skill_conflicts:pending.append({'kind':'skill_conflict','role':role['id'],'skill':skill})
            elif skill not in available_skills:pending.append({'kind':'skill_missing','role':role['id'],'skill':skill})
        rolemap[role['id']]=role
    stepmap={}
    for step in steps:
        if not isinstance(step,dict) or set(step)!={'id','role','goal','after','acceptance'} or not ident(step['id']) or step['id'] in stepmap:
            raise ValueError('Duplicate or invalid step')
        if not ident(step['role']) or step['role'] not in rolemap or not text(step['goal'],2000) or not isinstance(step['after'],list) or not all(ident(x) for x in step['after']) or len(set(step['after']))!=len(step['after']):
            raise ValueError('Unknown role or invalid dependency or goal')
        if not isinstance(step['acceptance'],list) or not 1<=len(step['acceptance'])<=12 or not all(text(x,250) for x in step['acceptance']):
            raise ValueError('Explicit acceptance criteria required')
        if len(_goal(step))>4000:raise ValueError('Goal plus acceptance exceeds task length limit')
        stepmap[step['id']]=step
    if any(dep not in stepmap for step in steps for dep in step['after']):raise ValueError('Unknown predecessor')
    todo=set(stepmap);order=[]
    while todo:
        wave=sorted(x for x in todo if all(d in order for d in stepmap[x]['after']))
        if not wave: raise ValueError('Dependency cycle')
        order+=wave;todo.difference_update(wave)
    modes={rolemap[step['role']]['tool']=='mock' for step in steps}
    if len(modes)>1:pending.append({'kind':'mixed_simulation_live_workflow'})
    return {'name':spec['name'],'preview_only':True,'ready_to_create':not pending,'live_ready':False,'model_status':'registered roles only; quota, CLI and billing are not verified','pending':pending,'ordered_steps':copy.deepcopy([stepmap[x] for x in order]),'roles':copy.deepcopy(roles),'live_launches':0}

def _goal(step):
    return step["goal"]+"\nAcceptance (human supervisor; not auto-approval):\n"+"\n".join("- "+x for x in step["acceptance"])


def _has_table(db, table):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())


def read_manifest(spec_file):
    path=Path(spec_file).resolve(strict=True)
    if not path.is_file() or path.stat().st_size>65536:
        raise ValueError("Expected a workbench JSON file no larger than 64 KiB")
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _physical_name(name, kind, ident, limit):
    stem="wb-"+name+"-"+kind+"-"+ident
    return stem if len(stem)<=limit else stem[:limit-9]+"-"+hashlib.sha256(stem.encode()).hexdigest()[:8]


def _sha_json(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode("utf8")).hexdigest()


def preview_from_db(db, home, spec):
    configured={}
    if _has_table(db,"members"):
        for row in db.execute("SELECT tool,model FROM members"):
            configured.setdefault(row["tool"],set()).add(row["model"])
    if isinstance(spec,dict) and isinstance(spec.get("roles"),list):
        for role in spec["roles"]:
            if isinstance(role,dict) and role.get("tool")=="mock" and isinstance(role.get("model"),str):
                configured.setdefault("mock",set()).add(role["model"])

    available,conflicts,warnings,fingerprints=set(),set(),[],{}
    try:
        fresh=skills.inspect_index(db,home)
        indexed={row["name"]:row["skill_path"] for row in db.execute("SELECT name,skill_path FROM skill_index")} if _has_table(db,"skill_index") else {}
        for entry in fresh["skills"]:
            name=entry["name"]
            if indexed.get(name)==entry["skill_path"]:
                # Verify the current version has been scanned if version metadata is available.
                stored=skills.variant_status(db,name)
                if stored.get("winner_digest") not in (None,entry["digest"]):
                    continue
                available.add(name)
                fingerprints[name]=entry["digest"]
        conflicts={item["name"] for item in fresh["conflicts"]}
        if fresh.get("missing"):warnings.append(f"{len(fresh['missing'])} referenced Skill files unavailable")
    except (ValueError,OSError):
        warnings.append("A registered Skill source could not be read; re-scan before use")
    result=preview_workbench(spec,registered_tools=configured,available_skills=available,skill_conflicts=conflicts)
    result["index_warnings"]=warnings
    result["member_ids"]={r["id"]:_physical_name(spec["name"],"m",r["id"],32) for r in result["roles"]}
    result["task_ids"]={t["id"]:_physical_name(spec["name"],"t",t["id"],40) for t in result["ordered_steps"]}
    for table,field,mapped in (("members","name",result["member_ids"]),("jobs","id",result["task_ids"])):
        if len(set(mapped.values())) != len(mapped):
            result["pending"].append({"kind":"generated_id_collision","table":table})
        if _has_table(db,table):
            for logical,physical in mapped.items():
                if db.execute(f"SELECT 1 FROM {table} WHERE {field}=?",(physical,)).fetchone():
                    result["pending"].append({"kind":"existing_id_collision","table":table,"id":physical})
    if _has_table(db,"workbenches") and db.execute("SELECT 1 FROM workbenches WHERE id=?",(spec["name"],)).fetchone():
        result["pending"].append({"kind":"workbench_exists","id":spec["name"]})
    result["ready_to_create"]=not result["pending"]
    # Confirmation binds the exact manifest, generated IDs and current referenced Skill content.
    selected={s:fingerprints[s] for role in result["roles"] for s in role["skills"] if s in fingerprints}
    payload={"manifest":spec,"member_ids":result["member_ids"],"task_ids":result["task_ids"],"skill_digests":selected}
    result["confirmation"]= _sha_json(payload) if result["ready_to_create"] else None
    result["scope"]="preview only; existing ledger unchanged; no model call or permission grant"
    return result


def preview_manifest(home,spec):
    ledger=Path(home).resolve()/"crew.sqlite"
    if not ledger.is_file():raise ValueError("Existing AgentCrew ledger required")
    db=sqlite3.connect(ledger.as_uri()+"?mode=ro",uri=True,timeout=2)
    db.row_factory=sqlite3.Row
    try:return preview_from_db(db,home,spec)
    finally:db.close()


def preview_existing_ledger(home,spec_file):
    return preview_manifest(home,read_manifest(spec_file))


def create_manifest(crew,home,spec,confirmation):
    """Only explicit matching confirmation can enqueue a workbench in the existing ledger."""
    home=Path(home).resolve()
    if not (home/"crew.sqlite").is_file():raise ValueError("Existing AgentCrew ledger required")
    if not isinstance(confirmation,str) or not re.fullmatch("[0-9a-f]{64}",confirmation):
        raise ValueError("Explicit matching preview confirmation required")
    db=crew.connect(home)
    try:
        with budget.atomic(db):
            preview=preview_from_db(db,home,spec)
            if not preview["ready_to_create"] or not hmac.compare_digest(preview["confirmation"] or "",confirmation):
                raise ValueError("Preview no longer matches or has blockers; review it again")
            members.migrate(db)
            skills.migrate(db)
            db.execute("""CREATE TABLE IF NOT EXISTS workbenches(id TEXT PRIMARY KEY, confirmation TEXT NOT NULL, manifest TEXT NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS workbench_steps(job TEXT PRIMARY KEY, workbench TEXT NOT NULL, acceptance TEXT NOT NULL)""")
            db.execute("CREATE TABLE IF NOT EXISTS flow_steps(job TEXT PRIMARY KEY,template TEXT)")
            db.execute("INSERT INTO workbenches VALUES(?,?,?)",(spec["name"],confirmation,json.dumps(spec,ensure_ascii=False)))
            for role in preview["roles"]:
                mid=preview["member_ids"][role["id"]]
                members.register(db,mid,role["tool"],role["model"],role=role["id"],title=role["id"],instructions=role["responsibility"])
                if role["skills"]:
                    skills.assign(db,mid,role["skills"])
            for step in preview["ordered_steps"]:
                key=preview["task_ids"][step["id"]]
                crew.add(db,SimpleNamespace(id=key,member=preview["member_ids"][step["role"]],goal=_goal(step),
                                          after=[preview["task_ids"][x] for x in step["after"]],
                                          peer=None,peer_member=None,pool=None,contains="",json_object=False))
                db.execute("INSERT INTO flow_steps VALUES(?,?)",(key,"workbench:"+spec["name"]))
                db.execute("INSERT INTO workbench_steps VALUES(?,?,?)",(key,spec["name"],json.dumps(step["acceptance"],ensure_ascii=False)))
        return {"created":True,"name":spec["name"],"members":list(preview["member_ids"].values()),
                "tasks":list(preview["task_ids"].values()),"live_launches":0,"state":"queued; requires separate authorization to run"}
    finally:db.close()
