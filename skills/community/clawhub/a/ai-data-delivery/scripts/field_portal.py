"""Bridge a host catalog to published capabilities. The host, never the browser, supplies two readings."""
import re
import unicodedata
import field_intent
import field_words
import flow
from flow import require,text


def projection(package,cards,month,catalog):
    """Project approved business semantics, not source rows, SQL, grants or decision samples."""
    require(package['project']==catalog['project'] and cards,'wrong tenant or inactive catalog')
    objects={o['id']:o for o in catalog['objects']}
    metrics={m['id']:m for m in catalog['metrics']}
    require(len(objects)==len(catalog['objects']) and len(metrics)==len(catalog['metrics'])
            and set(metrics)==set(cards),'duplicate or unbound semantic assets')
    relations={(x['left'],x['leftKey'],x['right'],x['rightKey']) for x in catalog['relations']}
    require(len(relations)==len(catalog['relations']),'duplicate semantic relation')
    result=[]
    for k,c in cards.items():
        m=metrics[k]
        require(text(m['name']) and m['unit']==c.get('unit') and
                (m['revision'],m['since'])==(c['revision'],c['since']),k+': metric name, unit or revision mismatch')
        for table,r in c['assets'].items():
            o=objects.get(table)
            require(o and (o['key'] if isinstance(o['key'],list) else [o['key']])==r['key'],table+': wrong object key')
            cols=set(o['columns'])
            fields=set().union(*(r.get(i,[]) for i in ('key','required','compare','clocks')))
            require(fields<=cols and len(cols)==len(o['columns']),table+': invalid or missing source columns')
            for link in r.get('links',[]):
                require(len(link['fields'])==len(link['target'])>0,table+': incomplete key')
                for a,b in zip(link['fields'],link['target']):
                    require((table,a,link['to'],b) in relations and a in cols and b in objects[link['to']]['columns'],
                            table+'.'+a+': missing approved relation')
        require(field_words.route(package,m['name']+'是多少',month,cards).get('id')==k,k+': name not bound')
        result.append(dict(id=k,name=m['name'],unit=c['unit'],revision=c['revision'],since=c['since'],
                           binding=c['binding'],definition=c['basis']))
    return dict(project=package['project'],month=month,package=package['revision'],metrics=result,
                catalog=flow.ledger_hash({k:catalog[k] for k in ('project','objects','relations','metrics')}))


def check_view(package,cards,key,month,views):
    """The current publication must describe the active card, not merely carry its hash."""
    require(isinstance(views,dict) and isinstance(views.get(key),dict),'missing publication')
    v,c=views[key],cards[key]
    require(v.get('id')==key and text(v.get('name')) and v.get('definition')==c['basis']
            and all(v.get(x)==c.get(x) for x in ('since','binding','revision','unit')),
            'stale semantic mapping')
    require(field_words.route(package,v['name']+'是多少',month,cards).get('id')==key,
            'unbound published name')


_BOUNDARY=re.compile(r'[,;?!。]+$')
_SHARED=re.compile(r'(?:两|二|三|这几|各|以上|全部|所有|前后)(?:者|项|个|条|问|指标|目标|数据)|(?:(?<!每.)(?<!每..)(?<!每...)都|一律|统一|一概|均|一起|全部(?!算上))(?:只|按|用|以|排除|不|去|限|是|算|改|看|换)|(?:范围|条件|口径)(?:相同|一样)|同上|也是如此|照上|照前|同样|也只|同一条件')


def _clauses(pieces,cards,package,month):
    # Don't let the splitter turn free-standing context into a discarded target,
    # e.g. "只看西区，销售额多少，退款额呢？". A local unsupported goal can
    # still coexist with separately scoped, fully covered goals.
    raw=[unicodedata.normalize('NFKC',p['text']).strip() for p in pieces]
    clean=[_BOUNDARY.sub('',q).strip() for q in raw]
    if len(raw)>1:
        if any(not x or re.search(r'[,;?!。]',x) or _SHARED.search(x) for x in clean):
            return None
        symbols=[]
        extra=[e['language'] for e in package.get('words',[]) if e['id'] in cards and
               e['binding']==cards[e['id']]['binding'] and e['since']<=month]
        for c in [*cards.values(),*extra]:
            symbols.extend(c.get('grammar',{}).get('topics',[]))
            symbols.extend(pattern.replace('{month}','').removesuffix('是多少') for pattern in c.get('patterns',[]))
            for group in [*c.get('terms',[]),*c.get('grammar',{}).get('required',{}).values()]:
                symbols.extend(group)
        # A detached qualifier cannot be turned into its own failed goal. This
        # also covers split dates, dangling negatives and trailing exceptions.
        if any(not any(s and unicodedata.normalize('NFKC',s) in x for s in symbols) for x in clean):
            return None
    return clean


def _same_period(raw, previous, month, card):
    """Resolve a leading anaphor only after a fully understood explicit month.

    Do not trim an unsupported qualifier, expand a literal template, or let
    a substitution evade an exclusion on the caller's original words.
    """
    if not raw:
        return None
    source = field_intent._clean(raw)
    if not source.startswith(('同月', '同期')):
        return raw
    if (not previous or 'patterns' in card
            or any(field_intent._clean(x) in source for x in card.get('exclude', []))):
        return None
    return month + source[2:]


def dispatch(package,release,grant,request,active,answer):
    """One reviewed language contract for ask and dispatch. Never substitute the published label."""
    flow.shape(request,'question month segments','question month segments','dispatch')
    q,month,pieces=request['question'],request['month'],request['segments']
    require(text(q) and len(q)<=4000 and isinstance(pieces,list) and 0<len(pieces)<=24 and
            all(isinstance(p,dict) and text(p.get('text')) for p in pieces) and
            ''.join(p['text'] for p in pieces)==q,'incomplete or altered source question')
    cards=active(package,month)
    clauses=_clauses(pieces,cards,package,month)
    def clarify(reason):
        return dict(id='unknown',status='CLARIFY',reason=reason)
    if clauses is None:
        return [clarify('请把共同条件分别写进每个目标，明确各项的月份和范围。') for _ in pieces]
    out=[]
    previous_month=False
    for part,raw in zip(pieces,clauses):
        flow.shape(part,'text votes','text votes','segment')
        votes=part['votes']
        previous,previous_month=previous_month,False
        # Agreement is necessary, never sufficient. The original words, approved
        # examples, definition period and units remain in force for each goal.
        if not (isinstance(votes,list) and len(votes)==2 and isinstance(votes[0],str)
                and votes[0]==votes[1] and votes[0] in cards):
            out.append(clarify('本项目标未能一致识别，请明确要查的指标及适用范围。'))
            continue
        key=votes[0]
        resolved=_same_period(raw,previous,month,cards[key])
        if resolved is None:
            out.append(clarify('请明确本项的查询月份和范围。'))
            continue
        explicit=bool(field_intent._DATE.search(field_intent._clean(raw)))
        raw=resolved
        r=field_words.route(package,raw,month,cards,votes)
        if r['status']!='BOUND' or r['id']!=key:
            out.append(clarify(r['reason']))
            continue
        previous_month=explicit
        try:
            if not isinstance(grant,dict) or not flow.names(grant.get('allow')) or key not in grant['allow']:
                out.append(dict(id=key,status='HOLD',reason='当前查询授权不可用，请联系服务负责人核实权限。'))
                continue
            check_view(package,cards,key,month,grant.get('published'))
        except (KeyError,TypeError,ValueError,IndexError):
            out.append(dict(id=key,status='HOLD',reason='发布的指标与当期定义不符，请管理端核实发布映射。'))
            continue
        try:
            reply=answer(package,release,grant,dict(question=raw,month=month,readings=votes))
            if reply['status']=='OK':
                require(reply['capability']==key,'wrong target')
            out.append(dict(reply,id=key))
        except (ValueError,TypeError,KeyError,IndexError):
            out.append(dict(id=key,status='HOLD',reason='结果批次、口径或授权未通过复核，请服务负责人重新核验。'))
    return out
