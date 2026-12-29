"""Offline capability commissioning. Requests select a published contract, never files or SQL."""
import argparse
import copy
import datetime
import re
import shutil
import sqlite3
from pathlib import Path

import concepts
import field_assets
import field_words
import field_review
import field_memory
import field_finality
import field_recheck
import field_portal
import field_survey
import field_evidence
import field_intent
import flow as f
from flow import require, read, write, file_hash, ledger_hash, text, shape

FORMAT = "field-agent/v1"
ID = re.compile(r"[a-zA-Z][a-zA-Z0-9_-]{0,79}")
ROOT = Path(__file__).resolve().parent


def period(t):
    require(isinstance(t,str) and f.MONTH.fullmatch(t), "expected YYYY-MM")
    datetime.date.fromisoformat(t+"-01")
    return t


def modules(host):
    return {Path(m.__file__).name:Path(m.__file__) for m in (host,f,*host.SUPPORT)}


def active(package, month):
    period(month)
    selected={}
    for card in package['cards']:
        if card['since']<=month and (not card.get('until') or month<card['until']):
            require(card['id'] not in selected, 'overlapping definitions')
            selected[card['id']]=card
    return selected


def load(host,root):
    doc=host.pinned(root/'agent.json')
    require(doc['format']==FORMAT, 'wrong capability package')
    for name,p in modules(host).items():
        require(doc['runtime'].get(name)==file_hash(p)==file_hash(root/name),
                'runtime mismatch, restore the reviewed package')
    return doc


def review_examples(doc):
    checks=[]
    for card in doc['cards']:
        tests=card['examples']
        require(type(tests)==list and {True,False}=={x['accept'] for x in tests},
                'each release needs positive and out-of-scope questions')
        for case in tests:
            shape(case,'question month accept','question month accept','question example')
            month=period(case['month'])
            visible=active(doc,month)
            if (card.get('until','9999-99')<=month and
                any(r['id']==card['id'] and r.get('replaces')==card['revision'] for r in doc['cards'])):
                checks.append(dict(id=card['id'],month=month,retired=True,revision=card['revision']))
                continue
            require(visible.get(card['id'])==card,'example outside effective range')
            r=field_words.route(doc,case['question'],month,visible)
            hit=r.get('id')==card['id'] and r['status']=='BOUND'
            require(hit is case['accept'],f"{card['id']}: example failed at {case['question']}")
            checks.append(dict(id=card['id'],month=month,accept=hit))
    return checks+field_words.test(doc,active)


def build(host,task,base,prior=None):
    shape(task,'project cards base assurance','project cards','field model')
    require(text(task['project']) and type(task['cards'])==list and task['cards'],'missing project or capabilities')
    if prior:
        require(task.get('base')==prior['revision'] and task['project']==prior['project'],'stale base or wrong project')
    else:
        require('base' not in task,'supply prior package to amend')
    mode=task.get('assurance',prior['assurance'] if prior else 'trace')
    require(mode in ('trace','legacy') and (not prior or mode==prior['assurance']),'cannot change assurance in a patch')
    rows=copy.deepcopy(prior['cards']) if prior else []
    impact=[]
    for raw in task['cards']:
        shape(raw,'id revision since until unit terms patterns grammar exclude assets model examples basis replaces closure witness decisions calendar recheck',
              'id revision since assets model examples basis','capability')
        card=copy.deepcopy(raw)
        key,rev=card['id'],card['revision']
        require(ID.fullmatch(key) and text(rev) and text(card['basis']),'invalid ID, revision or business basis')
        if 'unit' in card:require(text(card['unit']) and card['unit']==card['unit'].strip(),'invalid unit')
        start=period(card['since'])
        if 'until' in card:require(period(card['until'])>start,'empty effective window')
        previous=[a for a in rows if a['id']==key]
        if previous:
            latest=previous[-1]
            require(card.get('replaces')==latest['revision'] and start>latest['since'] and
                    all(x['revision']!=rev for x in previous),'reuse or ambiguous replacement')
            if latest.get('until'):require(latest['until']<=start,'overlap')
            else:latest['until']=start
        else:require('replaces' not in card,'unbound replacement')
        field_intent.validate_card(card)
        field_finality.validate(card, mode)
        for case in card['examples']:
            require(period(case['month'])>=start and case['month']<card.get('until','9999-99'),
                    'example outside effective range')
        assets=card['assets']
        require(type(assets)==dict and assets and any(t.get('clocks') for t in assets.values()),
                'declare assets and at least one business clock')
        for name,t in assets.items():
            shape(t,'key required clocks links compare lag_days','key',name)
            for k in ('key','required','clocks','compare'):
                require(f.names(t.get(k,[])) and len(set(t.get(k,[])))==len(t.get(k,[])),f'{name}: invalid {k}')
            require(t['key'] and not field_assets._contract_error(t),f'{name}: invalid asset rule')
        require(any(t.get('compare') for t in assets.values()),'at least one independent transaction comparison required')
        field_recheck.validate(card,mode)
        if previous and 'anchor' in latest.get('recheck',{}):
            require('anchor' in card.get('recheck',{}),
                    key+': retain the independent event control when revising a protected capability')
        spec=card.pop('model')
        for table,rule in assets.items():
            for col,days in rule.get('lag_days',{}).items():
                name=f'lag_{table}_{col}'
                require(name not in spec.setdefault('params',{}),name+': use the asset delay only')
                spec['params'][name]=days
        for ref in spec['evidence'].values():
            require((base/ref[0]).resolve().is_relative_to(base.resolve()),'evidence must stay inside source folder')
        if 'objects' in spec:
            card['objects']=concepts.compile_objects(spec,None)
        host.compile_task(spec,base,None)
        f.validate(spec)
        require(set(spec['outputs'])=={'value'},'only a reviewed value projection is public')
        card['sources']=f.evidence(spec,base)
        card['spec']=spec
        field_memory.prepare(card,base)
        card['binding']=ledger_hash({k:v for k,v in card.items() if k!='until'})
        rows.append(card)
        impact.append(dict(id=key,revision=rev,previous=card.get('replaces'),since=start,
                           sources=sorted(assets),tests=len(card['examples'])))
    doc=dict(format=FORMAT,assurance=mode,words=copy.deepcopy(prior.get('words',[])) if prior else [],project=task['project'],parent=task.get('base'),cards=rows,
             runtime={name:file_hash(p) for name,p in modules(host).items()})
    doc['impact']=impact
    doc['regression']=review_examples(doc)
    return host.sign(doc)


def pack(host,src,dest,prior=None,teach=False):
    old=load(host,prior) if prior else None
    package=(field_words.teach(host,old,read(src),src.parent,active,review_examples)
             if teach else build(host,read(src),src.parent,old))
    decisions=field_memory.replay(package)
    def populate(stage):
        for name,p in modules(host).items():shutil.copyfile(p,stage/name)
        write(stage/'agent.json',package)
        load(host,stage)
        return dict(status='BUILT',assurance=package['assurance'],revision=package['revision'],impact=package['impact'],
                    bindings={card['id']+'@'+card['revision']:card['binding'] for card in package['cards']},
                    decisions=decisions,examples=len(package['regression']))
    return host.atomic_dir(dest,populate)


def blocked(status,code,reason,action):
    return dict(status=status,issues=[dict(code=code,reason=reason,next=action)])


def lineage(graph, contract):
    """Trace the public output only. An unrelated check cannot stand in for the real clock."""
    seen=set()
    todo=['/value']
    while todo:
        ref=todo.pop()
        if ref not in seen:
            seen.add(ref)
            todo.extend(graph.get(ref,[]))
    require({':start',':end'} <= seen,'bind :start and :end on the public calculation path')
    for tag in ('clocks','compare'):
        require(any('@'+t+'.'+c in seen for t,s in contract.items() for c in s.get(tag,[])),
                'no '+tag+' field on the public calculation path')
    for table,rule in contract.items():
        for col in rule.get('lag_days',{}):
            param=f':lag_{table}_{col}'
            require({param,f'@{table}.{col}'} <= seen,param+': bind period extension and decision date on the public path')
    for item in seen:
        if not item.startswith('@'):continue
        table,_,column=item[1:].partition('.')
        rule=contract.get(table,{})
        if column:
            require(any(column in rule.get(k,[]) for k in ('key','required','clocks','compare')),
                    item+': register the actual input field')


def run_one(host,package,folder,request,*,internal_id=None,baseline=None):
    """All files except the question and optional independent reading IDs belong to the trusted host."""
    shape(request,'question month readings','question month','request')
    month=period(request['month'])
    require(text(request['question']),'missing question')
    cards=active(package,month)
    if 'readings' in request:
        require(f.names(request['readings']) and len(request['readings'])==2,'two independent readings required')
    route=dict(status='BOUND',id=internal_id) if internal_id else field_words.route(package,request['question'],month,cards,request.get('readings'))
    if route['status']!='BOUND':
        return blocked(route['status'],'wording',route['reason'],'核对本次统计对象、期间和限制条件，不能复用其他问法的结果。')
    card=cards[route['id']]
    meta=dict(capability=card['id'],revision=card['revision'],binding=card['binding'],month=month)
    project=package['project']
    receipt=read(folder/'receipt.json')
    batch=receipt['batch']
    meta['batch']=batch
    def stop(code,reason,action):
        return dict(blocked('HOLD',code,reason,action),**meta)
    if 'unit' in card:meta['unit']=card['unit']
    grant=receipt.get('approved',{}).get(card['id'])
    if receipt.get('project')!=project or not text(batch) or grant!=card['binding']:
        return stop('approval','当前客户、批次或本体定义未获确认','由宿主核实生效版本、授权范围和发布审批。')
    dbfile=folder/'ledger.db'
    if not dbfile.is_file():return stop('snapshot','未收到业务快照','让数据负责人补齐已授权快照。')
    sha=file_hash(dbfile)
    if receipt.get('snapshot')!=sha or any(Path(str(dbfile)+x).exists() for x in ('-wal','-journal')):
        return stop('snapshot','快照与批次指纹不符或快照未封存','提供一致的离线快照与对应回执。')
    card=field_recheck.dated(card,month)
    contract=card['assets']
    db=f.connection(dbfile)
    try:
        issues=field_assets.preflight(db,contract,receipt,project,batch,month)
        if issues:return dict(status='DATA_GAP',issues=issues,**meta)
        seal,issues=field_finality.check(folder,project,batch,month,card,sha)
        if issues:return dict(status='HOLD',issues=issues,**meta)
        if seal:meta['seal']=seal
        model=dict(spec=card['spec'])
        report,_,_=host.run_sql(db,model,month)
        graph=model['dependencies']
        issues=field_assets.audit(db,graph,contract,receipt,project,batch,month)
        if issues:return dict(status='DATA_GAP',issues=issues,dependencies=graph,**meta)
        lineage(graph,contract)
        profile=ledger_hash([package['runtime'],package['assurance'],graph,model['entities']])
        prior=(baseline or {}).get('results',{}).get(card['id'],{})
        reusable=bool(baseline and baseline.get('project')==project and baseline.get('format')==FORMAT and
                      baseline.get('month','')<month and prior.get('status')=='OK' and prior.get('basis')=='direct'
                      and prior.get('binding')==card['binding'] and prior.get('profile')==profile)
        if package['assurance']=='trace':
            picked,attempts,issues=field_review.select(folder,project,batch,month,card,sha,db,report,reusable)
            meta['checks']=attempts
            if issues:return dict(status='HOLD',issues=issues,dependencies=graph,**meta)
            meta['channel'],proof=picked
            if 'recheck' in card:
                for ref in (x for seq in graph.values() for x in seq if x.startswith('@') and '.' in x):
                    table,column=ref[1:].split('.',1)
                    require(column in contract[table]['key']+contract[table]['compare'],ref+': include in independent check')
                confirmed,issues=field_recheck.inspect(folder,project,batch,month,sha,card,db,report,attempts)
                if issues:return dict(status='HOLD',issues=issues,dependencies=graph,**meta)
                meta['confirmed']=confirmed
        else:
            proof=read(folder/'proof.json').get(card['id'])
            if not isinstance(proof,dict):return stop('proof','本项缺少业务原件','请提供该口径当期独立核对材料。')
            meta['channel']='legacy'
            if 'expected' not in proof and not reusable:
                return stop('calibration','缺少本期汇总原件或已核准的同口径历史验收','先独立复算并核验该定义，再绑定同结构的历史验收。')
            issues=field_evidence.compare(db,report,proof,contract,project,batch,month,card['id'],card['revision'],
                                          calibrated=reusable)
            if issues:return dict(status='HOLD',issues=issues,dependencies=graph,**meta)
    finally:db.close()
    if file_hash(dbfile)!=sha:return stop('snapshot','取数时快照变化','取得稳定快照后复验。')
    return dict(status='OK',value=report['value'],source=proof['source'],dependencies=graph,profile=profile,
                basis='direct' if 'expected' in proof else 'calibrated',**meta)

def evaluate(host,package,folder,request,*,internal_id=None,baseline=None):
    try:
        return run_one(host,package,folder,request,internal_id=internal_id,baseline=baseline)
    except (KeyError,ValueError,TypeError,OSError,sqlite3.Error,IndexError,OverflowError,AttributeError) as e:
        return blocked('HOLD','execution',str(e)[:320],'检查审批、原件、业务定义及实际列名，保留旧交付。')


def certify(host,root,folder,month,dest,baseline=None):
    """Verify each capability independently. The consumer never receives control totals or raw rows."""
    package=load(host,root)
    cards=active(package,month)
    require(cards,'no definition in effect')
    receipt=read(folder/'receipt.json')
    batch=receipt['batch']
    snap={p:file_hash(folder/p) if (folder/p).is_file() else None for p in ('receipt.json','ledger.db','proof.json','reserve.json','trace.json','closure.json','witness.json','originals.json')}
    states={};internal={}
    for name,c in cards.items():
        # No user question during batch acceptance. The semantic definition itself is the subject.
        r=evaluate(host,package,folder,{'month':month,'question':'batch'},internal_id=name,baseline=baseline)
        internal[name]=r
        if r['status']=='OK':
            states[name]={k:r[k] for k in ('value','revision','binding','status','basis','profile','channel')}
            if 'seal' in r:states[name]['seal']=r['seal']
            if 'confirmed' in r:states[name]['confirmed']=r['confirmed']
        else:
            states[name]=dict(status=r['status'],code=r['issues'][0]['code'])
    for p,digest in snap.items():
        require(digest==(file_hash(folder/p) if (folder/p).is_file() else None),'inputs changed during validation')
    release=host.sign(dict(format=FORMAT,assurance=package['assurance'],project=package['project'],package=package['revision'],batch=batch,
                           inputs=snap,month=month,results=states,baseline=(baseline or {}).get('revision')))
    def publish(stage):
        write(stage/'release.json',release)
        write(stage/'review.json',internal)
        require(host.pinned(stage/'release.json')==release,'release readback failed')
        count=sum(r['status']=='OK' for r in states.values())
        return dict(status='CHECKED' if count==len(states) else 'PARTIAL' if count else 'HOLD',
                    checked=count,total=len(states),revision=release['revision'])
    return host.atomic_dir(dest,publish)


def independent(grant, capability):
    """Only an authorized host can attest upstream provenance for this exact release."""
    origins=grant.get('origins')
    pair=origins.get(capability) if isinstance(origins,dict) else None
    if not isinstance(pair,dict) or set(pair)!={'ledger','proof'}:return False
    roots=[]
    for role in ('ledger','proof'):
        ids=pair[role]
        if not ids or not f.names(ids) or not all(ID.fullmatch(x) for x in ids):return False
        group={x.casefold() for x in ids}
        if group & {'unknown','none','null','na','pending','unverified'}:return False
        roots.append(group)
    return roots[0].isdisjoint(roots[1])


def answer(package,release,grant,request):
    """Resolve a question against the current trusted release. One response, no whole-project dump."""
    shape(request,'question month readings','question month','request')
    month=period(request['month'])
    if 'readings' in request:require(f.names(request['readings']) and len(request['readings'])==2,'two readings required')
    require(all(grant[k]==release[k] for k in ('batch','project','month','revision')) and
            release['assurance']==package['assurance'] and
            (release['package']==package['revision'] or (release['package'] in package.get('accepted_packages',[])
             and grant.get('package')==package['revision'])) and grant['month']==month and
            grant['project']==package['project'] and grant.get('package',package['revision'])==package['revision'] and
            f.names(grant['allow']),'stale or unauthorized release')
    cards=active(package,month)
    r=field_words.route(package,request['question'],month,cards,request.get('readings'))
    if r['status']!='BOUND':return dict(status=r['status'],reason=r['reason'])
    k=r['id']
    require(k in grant['allow'],'not authorized')
    if 'published' in grant:
        field_portal.check_view(package,cards,k,month,grant['published'])
    data=release['results'][k]
    if data['status']!='OK':return dict(status=data['status'],reason=data['code'])
    require(data['binding']==cards[k]['binding'] and data['revision']==cards[k]['revision'],'binding changed')
    if 'closure' in cards[k]:
        seals=grant.get('seals')
        if not isinstance(seals,dict) or not data.get('seal') or seals.get(k)!=data['seal']:
            return dict(status='HOLD',reason='结案状态尚未复查或已变化，请重新核准本期结果')
    if not field_recheck.current(cards[k],data,grant):
        return dict(status='HOLD',reason='原始凭据当前不可核实或已撤回，请重新取件')
    require(data['basis'] in ('direct','calibrated'),'unknown evidence basis')
    if package['assurance']=='legacy' and data['basis']=='calibrated' and not independent(grant,k):
        return dict(status='HOLD',reason='本期缺少可独立核对的来源，请数据负责人核实上游依赖或提供独立汇总')
    return dict(status='OK',capability=k,month=month,batch=release['batch'],revision=data['revision'],
                basis=data['basis'],value=data['value'],channel=data['channel'],**({'unit':cards[k]['unit']} if 'unit' in cards[k] else {}))


def cli(host,argv):
    p=argparse.ArgumentParser(prog='close.py field',allow_abbrev=False)
    sub=p.add_subparsers(dest='action',required=True)
    for action,flags in [('survey','file batch'),('teach','file prior dest'),('pack','file dest'),('run','app batch request'),('certify','app batch month dest'),
                         ('ask','app release grant request'),('dispatch','app release grant request'),
                         ('orders','app batch month'),('portal','app month file'),('inspect','app')]:
        item=sub.add_parser(action,allow_abbrev=False)
        for flag in flags.split():
            item.add_argument('--'+flag,required=True,type=str if flag=='month' else Path)
        if action=='pack':item.add_argument('--prior',type=Path)
        if action in ('certify','run'):item.add_argument('--baseline',type=Path)
    a=p.parse_args(argv)
    if a.action=='survey':return field_survey.survey(a.file,a.batch)
    if a.action in ('pack','teach'):return pack(host,a.file,a.dest,a.prior,a.action=='teach')
    baseline=host.pinned(a.baseline/'release.json') if getattr(a,'baseline',None) else None
    if a.action=='certify':return certify(host,a.app,a.batch,a.month,a.dest,baseline)
    package=load(host,a.app)
    if a.action=='portal':
        return field_portal.projection(package,active(package,a.month),a.month,read(a.file))
    if a.action=='orders':
        rc=read(a.batch/'receipt.json')
        require(rc['project']==package['project'] and rc['snapshot']==file_hash(a.batch/'ledger.db'),'wrong snapshot')
        return [ticket for card in active(package,a.month).values() if card['binding']==rc['approved'].get(card['id'])
                for ticket in field_recheck.orders(rc['project'],rc['batch'],a.month,rc['snapshot'],card)]
    if a.action=='inspect':
        return dict(project=package['project'],assurance=package['assurance'],revision=package['revision'],impact=package['impact'],
                    examples=review_examples(package),decisions=field_memory.replay(package),bindings={r['id']+'@'+r['revision']:r['binding'] for r in package['cards']})
    request=read(a.request)
    single=isinstance(request,dict)
    items=[request] if single else request
    require(isinstance(items,list) and items,'nonempty request list required')
    if a.action in ('ask','dispatch'):
        release=host.pinned(a.release/'release.json')
        grant=read(a.grant)
        out=[]
        for q in items:
            try:
                if a.action=='dispatch':
                    out.append(field_portal.dispatch(package,release,grant,q,active,answer))
                else:out.append(answer(package,release,grant,q))
            except (KeyError,TypeError,ValueError,IndexError):
                out.append(dict(status='HOLD',reason='核对当期交付、请求范围和当前授权'))
    else:out=[evaluate(host,package,a.batch,q,baseline=baseline) for q in items]
    return out[0] if single else out
