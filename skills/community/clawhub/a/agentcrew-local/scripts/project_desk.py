"""Dashboard controls for the existing project ledger."""
import threading, subprocess, sys, json, re, contextlib, os, time
from types import SimpleNamespace as NS
import project_team as pt
import peerloop, budget

lock = threading.RLock()
running = {}

def summary(c, db, folder, key):
    people = [dict(r) for r in db.execute("select name,tool,model from members") if peerloop.supported(r)]
    waiting = [dict(r) for r in db.execute("select id,note text,(select max(seq) from events e where e.id=j.id and kind='waiting') ref from jobs j where state='waiting'")]
    labels = dict(running="启动",queued="排队",review="待验收",accepted="通过",failed="未通过",waiting="等待答复",timeout="超时")
    labels.update({"peer-queued":"待审查","author-turn":"交付","reviewer-turn":"审查"})
    events=[]
    for row in db.execute("SELECT time(ts,'unixepoch','localtime'),id,kind,body FROM events ORDER BY seq DESC LIMIT 80"):
        at,task,kind,body=row
        if kind not in labels: continue
        detail=""
        if kind in ("author-turn","reviewer-turn"):
            call=json.loads(body)
            if call.get("state") not in ("review","accepted"):continue
            detail=call.get("member","")
        elif kind in ("running","failed","waiting","timeout") or str(body).startswith(("Peer ","Rework:")):
            detail=str(body)[:280]
        events.append(f"{at} · {task.split('-')[-1] if task!=key else '主管'} · {labels[kind]} {detail}")
        if len(events)>=12:break
    current=db.execute("select target, (select max(ts) from events e where e.id=j.id and kind='running') from jobs j where state='running' limit 1").fetchone()
    meter=budget.snapshot(db)
    return dict(meter=meter, folder=str(folder/'workspace') if pt.event(db,key,'project-applied') else '', current=list(current) if current else None,people=people, waiting=waiting, events=events[::-1],busy=folder in running,
        cancelled=pt.event(db,key,'desk-stop')=='cancel',analysis=pt.event(db,key,'desk-analysis'),
        message=pt.event(db,key,'desk-message') or '本地草案，尚未调用主管')

def parts(c, folder, rows, roster):
    c.require(type(rows)==list and 1<=len(rows)<=8,'请指定 1–8 个文件')
    seen=set()
    for r in rows:
        c.require(isinstance(r,dict) and all(isinstance(r.get(k),str) and r[k].strip() for k in ('file','task','author','reviewer')), "分工信息不完整")
        pt.checked_path(folder,r['file'])
        c.require(r['file'].lower() not in seen and len(r['task'])<=2000,'文件重复或要求太长')
        seen.add(r['file'].lower())
        c.require(peerloop.pair_ok(roster.get(r['author']),roster.get(r['reviewer'])),'执行和审查需选择不同的可用模型')

def action(c,home,p):
    import project_hub
    key=p.get('id')
    c.require(isinstance(key,str) and re.fullmatch('p-[a-f0-9]{10}',key),'Invalid project')
    folder=home/'projects'/key
    path=folder/'crew.sqlite'
    c.require(project_hub.safe(home,path) and path.is_file() and not folder.is_symlink()
              and path.stat().st_nlink==1,'Invalid ledger')
    op=p.get('op')
    with lock,contextlib.closing(c.connect(folder)) as db:
        status=pt.status(c,db,key)
        desk=summary(c,db,folder,key)
        def log(kind,value): c.log(db,key,'desk-'+kind,c.dump(value))
        if op in ('pause','cancel') and folder in running:
            if op=='cancel':log('stop','cancel')
            running[folder].set()
            log('message','当前调用结束后取消' if op=='cancel' else '当前调用结束后暂停')
            return {}
        c.require(folder not in running and not status['applied'],'项目运行中或已写入')
        c.require(not desk['current'],'检测到执行中的任务，请等待结束或核对中断记录')
        if op in ('cancel','restore'):
            log('stop',op)
            log('message','已取消，进度保留' if op=='cancel' else '已恢复，可继续')
            return {}
        c.require(not desk['cancelled'],'请先恢复项目')
        if op=='note':
            text=p.get('text')
            c.require(isinstance(text,str) and 0<len(text.strip())<=400,'项目约定需为 1 至 400 字')
            c.log(db,key,'project-note',text.strip())
            return {}
        if op in ('preview','apply'):
            c.require(op=='preview' or bool(p.get('commit')),'请核对差异')
            with budget.atomic(db):
                return pt.apply(c,db,folder,NS(id=key,commit=p.get('commit') if op=='apply' else None))
        if op=='revise':
            text=p.get('text')
            task=next((t for t in status['tasks'] if t['id']==p.get('task')),None)
            c.require(task and task['state'] in ('accepted','failed','timeout','interrupted','review') and
                      isinstance(text,str) and 0<len(text.strip())<=1000,'请提供具体修改要求')
            with budget.atomic(db):
                job=c.job(db,task['id'])
                c.require(job['state']==task['state'] and job['hash']==p.get('revision'),'版本已变化')
                if job['state'] in ('timeout','interrupted') and not job['artifact']:
                    c.change(db,job['id'],'queued','重新执行：'+text.strip())
                else:
                    c.retry(db,job,text.strip())
                log('message','已打回，确认预算后点继续开工')
            return {}
        if op=='answer':
            c.require(any(w['id']==p.get('task') and w['ref']==p.get('ref') for w in desk['waiting']),'问题已变化')
            with budget.atomic(db):
                c.control(db,folder,NS(command='answer',id=p['task'],ref=p['ref'],text=p['text']))
                log('message','已答复，请继续')
            return {}
        c.require(op in ('analyze','run') and p.get('ack') is True,'请确认本次启动')
        c.require(not desk['waiting'],'请先答复成员的问题')
        limit=1 if op=='analyze' else p.get('limit')
        points=p.get('points',0)
        c.require(type(limit)==type(points)==int and 1<=limit<=20 and 0<=points<=20,'检查启动预算')
        roster={m['name']:m for m in desk['people']}
        rows=p.get('rows')
        if not status['tasks']:
            parts(c,folder,rows,roster)
        if op=='run':
            requested=status['tasks'] or rows
            for row in requested:
                if row.get('state')=='accepted':continue
                for field in ('author','reviewer'):
                    member=roster[row[field]]
                    c.require(not c.disconnected(folder,member['tool']),member['name']+' 已断开，请先恢复连接')
                    if member['tool']=='workbuddy' and member['model']!='hy4flash-free':
                        c.require(points>0,'请填写允许的 WorkBuddy 积分调用次数')
        if op=='analyze':
            c.require(not status['tasks'],'已分工')
            lead=roster.get(p.get('lead'))
            c.require(lead and lead['tool'] in ('codex','antigravity','workbuddy'),'主管需支持结构化任务')
            paid_wb=lead['tool']=='workbuddy' and lead['model']!='hy4flash-free'
            if paid_wb:
                c.require(points==1 and lead['model'] in c.members.POINT_MODELS,'请确认一次 WorkBuddy 积分调用')
            c.require(not c.disconnected(folder,lead['tool']),'主管已断开')
            with budget.atomic(db):
                head=c.job(db,key)
                c.require(head['state'] in ('queued','failed','timeout','interrupted','review'),'主管任务未就绪')
                names=[r['file'] for r in rows]
                goal='以中文拆解目标，result.text 只返回JSON数组，每个文件一项 {"file":"文件名","task":"详细具体接口和验收要求，300字内","must":["最终文件必含的简短字符串"]}，不要写代码。目标：'+status['goal']+' 文件要求：'+c.dump([(r['file'],r['task']) for r in rows])
                c.require(len(goal)<=4000,'需求过长')
                c.change(db,key,'queued',goal=goal,agent=lead['tool'],hash=None,artifact=None,owner=None,target=None)
                db.execute('update assignments set name=? where job=?',(lead['name'],key))
                c.log(db,key,'project-brief',c.dump(dict(goal=status['goal'],lead=lead['name'],allow=names)))
                c.log(db,key,'project-draft',c.dump(rows))
                log('analysis',[])
        elif not status['tasks']:
            analysis=desk['analysis']
            c.require(analysis and [r['file'] for r in rows]==[r['file'] for r in analysis],'请先请主管重新分析')
            with budget.atomic(db):
                c.require(p.get('lead',status['lead'])==status['lead'],'主管已改变，请重新分析')
                c.control(db,folder,NS(command='approve',id=key,hash=c.job(db,key)['hash'],text='看板确认分工'))
                if rows!=analysis: c.log(db,key,'project-confirmed-scope',c.dump(rows))
                tasks=[]
                for i,r in enumerate(rows):
                    name=r['file']
                    task=r['task']+' Deliver only complete UTF-8 file contents of '+name+' as result text, no markdown wrappers.'
                    a=NS(id=key+'-'+str(i+1),goal=task,after=[key],must=analysis[i]['must'],authors=[r['author']],reviewers=[r['reviewer']],commit=None)
                    a.commit=peerloop.plan(c,db,a)['confirmation']
                    pair=peerloop.plan(c,db,a)
                    pair.update(file=name,base=pt.baseline(c,folder,name)[0])
                    c.log(db,a.id,'project-part',c.dump(dict(project=key,file=name,base=pair['base'])))
                    tasks.append(pair)
                c.log(db,key,'project-plan',c.dump(tasks))
        log('message','主管正在分析' if op=='analyze' else '已授权，等待执行与交叉审查')
        stop=running[folder]=threading.Event()
        def work():
            try:
                with contextlib.closing(c.connect(folder)) as conn:
                    def report(kind,value): c.log(conn,key,'desk-'+kind,c.dump(value))
                    try:
                        if stop.is_set():raise ValueError('已暂停')
                        budget.configure(conn,total=budget.snapshot(conn)['used']+limit)
                        if op=='analyze':
                            exe=c.discover()[lead['tool']]['path']
                            c.require(exe,'未找到主管 CLI')
                            if paid_wb:
                                c.require(not c.members.consent(conn,key),'存在未消费的独立授权，请先核实')
                                conn.execute('INSERT OR REPLACE INTO point_consent(job,expires,spent) VALUES(?,?,0)',(key,int(time.time())+180))
                            try:
                                proc=subprocess.run([sys.executable,'-I','-B',c.__file__,'--home',str(folder),'run','--only',key,'--live',lead['tool'],'--exe',exe,'--timeout','150'],env=peerloop.project_env(),capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                            finally:
                                if paid_wb:conn.execute('UPDATE point_consent SET spent=1 WHERE job=?',(key,))
                            j=c.job(conn,key)
                            if proc.returncode and j['state']=='queued':
                                reason='客户端未能启动，请核对登录与额度'
                                if proc.stdout.strip():
                                    try:reason=json.loads(proc.stdout.decode('utf8')).get('error',reason)
                                    except (ValueError,AttributeError):pass
                                raise ValueError(reason[:140])
                            c.require(j['state']=='review','主管未完成：'+str(j['note'])[:130])
                            data=json.loads(c.read_verified(folder,j))
                            c.require(isinstance(data,list) and len(data)==len(rows),'主管返回的文件数量不同，请调整要求后重试')
                            mapped={x['file']:x for x in data}
                            for r in rows:
                                part=mapped[r['file']]
                                r.update(task=part['task'],must=part['must'])
                                c.require(isinstance(r['must'],list) and 1<=len(r['must'])<=8 and all(isinstance(k,str) and k.strip() for k in r['must']),'验收条件无效')
                            parts(c,folder,rows,roster)
                            report('analysis',rows)
                            report('message','主管分析完成，请核对分工与验收条件')
                        else:
                            tools={x[k]['tool'] for x in pt.event(conn,key,'project-plan') for k in ('author','reviewer')}
                            pt.supervise(c,conn,folder,NS(id=key,tools=tools,live=tools!={'mock'},limit=limit,workbuddy_turns=points,reworks=2,runner=None,target=None,answers=None,stop=stop))
                            report('message','审查完成，请预览差异')
                    except Exception as exc:
                        reason=str(exc)[:180]
                        if stop.is_set():reason='当前步骤结束，已停止后续调度'
                        if 'unanswered question' in reason:reason='等待你答复下方问题'
                        if 'launch limit' in reason or 'supervisor limit' in reason:reason='本轮次数已用完，核对进度后可继续'
                        report('message','已暂停 · '+reason)
                    finally:
                        budget.configure(conn,total=budget.snapshot(conn)['used'])
            finally:
                with lock:running.pop(folder,None)
        threading.Thread(target=work,daemon=True).start()
        return dict(started=True)
