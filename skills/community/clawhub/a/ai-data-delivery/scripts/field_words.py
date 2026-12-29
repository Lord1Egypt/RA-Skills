"""Approved, dated language additions. They never revise computation or resurrect another definition."""
import copy
import field_intent as intent
import flow
from flow import require, shape, text


def route(doc, question, month, cards, tickets=None):
    result=intent.route(question,month,cards,tickets)
    if not doc.get('words'):return result
    found=set()
    for entry in doc['words']:
        key=entry['id']
        if key not in cards or cards[key]['binding']!=entry['binding'] or month<entry['since']:continue
        # Explicit exclusions on the calculation remain in force for every added wording.
        view=entry['language'].copy()
        for field in ('exclude','unit'):
            if field in cards[key]:view[field]=cards[key][field]
        if intent.route(question,month,{key:view})['status']=='BOUND':found.add(key)
    if not found:return result
    if result['status']=='CLARIFY':return result
    if result['status']=='BOUND':found.add(result['id'])
    if len(found)!=1 or tickets is not None and tickets!=[next(iter(found))]*2:
        return dict(status='CLARIFY',reason='问法或两份解读对应不同业务口径，请明确范围')
    return dict(status='BOUND',id=next(iter(found)),reason='已确认问法')


def test(doc,active):
    out=[]
    for entry in doc.get('words',[]):
        for sample in entry['examples']:
            m=sample['month'];key=entry['id']
            cards=active(doc,m)
            if key not in cards or cards[key]['binding']!=entry['binding']:
                out.append(dict(id=key,month=m,retired=True))
                continue
            r=route(doc,sample['question'],m,cards)
            bound=r.get('id')==key and r['status']=='BOUND'
            require(bound is sample['accept'],'language regression: '+sample['question'])
            out.append(dict(id=key,month=m,accept=bound))
    return out


def teach(host, prior, task, base, active, review):
    shape(task,'base project additions','base project additions','language update')
    require(prior['revision']==task['base'] and prior['project']==task['project'],'wrong project or stale handoff')
    require(type(task['additions'])==list and task['additions'],'no new language')
    doc=copy.deepcopy(prior)
    doc['parent']=doc.pop('revision')
    doc['impact']=[]
    doc.setdefault('accepted_packages',[]).append(doc['parent'])
    for raw in task['additions']:
        shape(raw,'id since revision cite language examples','id since revision cite language examples','wording')
        row=copy.deepcopy(raw)
        key=row['id']
        card=active(doc,row['since']).get(key)
        require(card and card['revision']==row['revision'],'new wording is outside definition period')
        row['binding']=card['binding']
        shape(row['language'],'patterns terms grammar','','vocabulary only')
        view=dict(row['language'])
        if 'unit' in card:view['unit']=card['unit']
        intent.validate_card(view)
        name,line=row['cite']
        path=(base/name).resolve()
        require(path.is_relative_to(base.resolve()) and type(line)==int and line>0,'invalid evidence path or line')
        quote=path.read_text(encoding='utf-8-sig').splitlines()[line-1]
        require(text(quote),'empty citation')
        row['decision']=dict(quote=quote,sha256=flow.file_hash(path))
        tests=row['examples']
        require(type(tests)==list and {x['accept'] for x in tests}=={True,False},'supply approval and refusal examples')
        new_hit=False
        for x in tests:
            shape(x,'question month accept','question month accept','example')
            m=x['month'];q=x['question']
            visible=active(doc,m)
            require(text(q) and m>=row['since'] and visible.get(key)==card,'test outside the applicable definition')
            before=route(doc,q,m,visible)
            if x['accept'] and before['status']!='BOUND' and intent.route(q,m,{key:view})['status']=='BOUND':new_hit=True
        require(new_hit,'no new affirmative example')
        doc.setdefault('words',[]).append(row)
        doc['impact'].append(dict(id=key,since=row['since'],change='language',binding=card['binding']))
    doc['regression']=review(doc)
    return host.sign(doc)
