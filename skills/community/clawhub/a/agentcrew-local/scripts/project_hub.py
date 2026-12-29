"""Local dashboard project directory. No client launch, no chat or profile copying."""
import json
import re
import sqlite3
import secrets
from pathlib import Path
from types import SimpleNamespace as NS
import budget
import peerloop
import project_team as pt


def propose(goal):
    files=re.findall(r'(?<![A-Za-z0-9_./-])([A-Za-z0-9_/-]+\.(?:py|js|ts|css|html|md|txt|json|csv))(?![A-Za-z0-9_])',goal)
    if files:
        return [(name,"实现目标中该文件的职责并核对接口") for name in dict.fromkeys(files)]
    if re.search(r"知识库|收藏夹|提示词库",goal):
        return [("index.html","实现可离线使用的响应式单页，含新增、编辑、检索、删除、本地持久化和备份恢复")]
    if re.search(r"网站|页面|网页|前端|看板|html|web",goal,re.I):
        return [("index.html","页面结构和内容"),("ui/style.css","布局与响应式样式"),("ui/app.js","交互与状态处理")]
    if re.search(r"文案|报告|文章|调研|策划|宣传|演讲|方案",goal):
        return [("research/outline.md","列出要点与待核实事项"),("draft.md","撰写正文并核对事实")]
    if re.search(r"订单|统计|数据|汇总|分析|表格|csv",goal,re.I):
        return [("src/prepare.py","校验输入并清洗记录"),("src/report.py","计算指标并生成结果"),("tests/test_report.py","覆盖边界和异常输入")]
    return [("src/main.py","实现核心需求并定义接口"),("tests/test_main.py","验证正常与异常情况")]


def safe(base,path):
    return path.resolve()==path and not path.is_symlink() and path.is_relative_to(base) and not getattr(path,"is_junction",lambda:False)()


def create(c,home,payload):
    c.require(set(payload)=={"action","goal","lead","files"} and all(isinstance(v,str) for v in payload.values()),"Invalid project request")
    goal=payload["goal"].strip()
    c.require(0<len(goal)<=1200,"请填写项目目标")
    files=payload["files"].split()
    parts=[(name,"按目标实现并核对接口") for name in files] if files else propose(goal)
    c.require(1<=len(parts)<=8 and len({n.lower() for n,_ in parts})==len(parts),"请提供 1 至 8 个不同文件")
    db=sqlite3.connect((home/"crew.sqlite").as_uri()+"?mode=ro",uri=True)
    db.row_factory=sqlite3.Row
    try:
        roster=[dict(r) for r in db.execute("SELECT name,tool,model FROM members ORDER BY rowid") if peerloop.supported(r)]
    finally:
        db.close()
    lead=next((m for m in roster if m["name"]==payload["lead"]),None)
    c.require(lead,"请选择受支持的主管")
    team=[lead]+[m for m in roster if peerloop.pair_ok(lead,m)]
    c.require(len(team)>1,"至少需要两个不同的可用模型")
    draft=[]
    for i,(name,role) in enumerate(parts):
        author=team[i%len(team)]
        critic=min((m for m in team if peerloop.pair_ok(author,m)),key=lambda m:m["tool"]==author["tool"])
        draft.append(dict(file=name,task=role,author=author["name"],reviewer=critic["name"]))
    parent=home/"projects"
    c.require(safe(home,parent),"Invalid project directory")
    key="p-"+secrets.token_hex(5)
    folder=parent/key
    for name,_ in parts:
        pt.checked_path(folder,name)
    parent.mkdir(exist_ok=True)
    folder.mkdir()
    src_bridges=home/"bridges.json"
    if src_bridges.is_file() and safe(home,src_bridges):
        try:
            bcfg=json.loads(src_bridges.read_text(encoding="utf-8-sig"))
            if isinstance(bcfg,dict):
                clean={k:v for k,v in bcfg.items() if k in ("AGENTCREW_AGY","AGENTCREW_CODEBUDDY","AGENTCREW_NODE") and isinstance(v,str) and v.strip()}
                if clean:
                    (folder/"bridges.json").write_text(json.dumps(clean,ensure_ascii=False,indent=2),encoding="utf-8")
        except (OSError,ValueError):
            pass
    c.init(folder,"standard",0,quiet=True)
    db=c.connect(folder)
    try:
        with budget.atomic(db):
            for member in team:
                c.members.register(db,member["name"],member["tool"],member["model"])
            pt.brief(c,db,folder,NS(id=key,goal=goal,lead=lead["name"],allow=[f for f,_ in parts]))
            c.log(db,key,"project-draft",c.dump(draft))
    finally:
        db.close()
    return dict(id=key,draft=draft)


def overview(c,home):
    parent=home/"projects"
    if not safe(home,parent) or not parent.is_dir():
        return []
    result=[]
    for folder in sorted(parent.iterdir(),key=lambda p:p.name):
        key=folder.name
        path=folder/"crew.sqlite"
        if not re.fullmatch("p-[a-f0-9]{10}",key) or not safe(home,folder) or not safe(home,path) or not path.is_file():
            continue
        try:
            db=sqlite3.connect(path.as_uri()+"?mode=ro",uri=True,timeout=0.1)
            db.row_factory=sqlite3.Row
            try:
                db.execute("BEGIN")
                item=pt.status(c,db,key)
                item.update(id=key,phase=c.job(db,key)["state"],draft=pt.event(db,key,"project-draft") or [])
                import project_desk
                item["desk"]=project_desk.summary(c,db,folder,key)
                result.append(item)
            finally:
                db.close()
        except (sqlite3.Error,OSError,ValueError,KeyError,TypeError):
            result.append(dict(id=key,error=True,goal="暂时无法读取项目"))
    return result
