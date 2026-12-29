"""Trusted-host pull orders and replay-safe reads. The runtime never contacts a user-selected URL."""
from copy import deepcopy
from datetime import date
import field_evidence
import field_trust
import flow
from flow import require, text, shape, ledger_hash


def validate(card, mode):
    if 'calendar' in card:
        schedule=card['calendar']
        require(isinstance(schedule,dict) and schedule,'empty calendar')
        slots={f'lag_{t}_{k}' for t,r in card['assets'].items() for k in r.get('lag_days',{})}
        require(slots,'register calendar clocks in lag_days')
        for month,delta in schedule.items():
            require(isinstance(month,str) and flow.MONTH.fullmatch(month) and date.fromisoformat(month+'-01')
                    and type(delta) is dict and delta.keys()==slots and
                    all(type(n) is int and 0<=n<=366 for n in delta.values()),
                    'calendar must bind all registered lag parameters by YYYY-MM (0..366 days)')
    if 'recheck' not in card:return
    cfg=card['recheck']
    shape(cfg,'origins anchor','origins','recheck')
    names=cfg['origins']
    require(mode=='trace' and 'closure' in card and 'witness' in card and
            type(names) is list and 1<=len(names)<=8,'register closure, witness and at least one original holder')
    ids=[field_trust._id(s) for s in names+[card['witness']['origin']]]
    require(all(ids) and len(ids)==len(set(ids)),'duplicate, unknown or dependent original holder')
    if 'anchor' in cfg:
        anchor=field_trust._id(cfg['anchor'])
        require(anchor and anchor not in ids and anchor!=field_trust._id(card['closure']['office']),
                'register an independent event holder, separate from originals, archive and closure')
    for t,r in card['assets'].items():
        require(bool(r.get('compare')) and set(r.get('required',[])+r.get('clocks',[])) <=
                set(r['key']+r['compare']),t+': register all required fields and clocks for original comparison')


def dated(card,month):
    if 'calendar' not in card:return card
    require(month in card['calendar'],month+' 缺少已核准的业务日历，请取得该月截止日后重验')
    result=deepcopy(card)
    values=card['calendar'][month]
    for table,rule in result['assets'].items():
        for col in rule.get('lag_days',{}):
            slot=f'lag_{table}_{col}'
            result['spec']['params'][slot]=rule['lag_days'][col]=values[slot]
    return result


def orders(project, batch, month, snapshot, card):
    """This ticket carries no query text, storage address, values or expected totals."""
    cfg=card.get('recheck',{})
    holders=cfg.get('origins',[])+([cfg['anchor']] if 'anchor' in cfg else [])
    return [dict(project=project,batch=batch,month=month,snapshot=snapshot,capability=card['id'],
                 binding=card['binding'],revision=card['revision'],origin=origin,
                 fields={t:r['key']+r['compare'] for t,r in card['assets'].items()})
            for origin in holders]


def inspect(folder, project, batch, month, snapshot, card, db, report, attempts):
    key=card['id']
    path=folder/'originals.json'
    bundle=flow.read(path) if path.is_file() else {}
    replies=bundle.get(key,{}) if isinstance(bundle,dict) else {}
    roots=flow.read(folder/'trace.json')[key]
    approved=[roots[a['channel']] for a in attempts if a.get('verified')]
    accepted={}
    failures=[]
    cfg=card['recheck']
    anchor=cfg.get('anchor')
    refs=set()
    ordinary_reply=False
    def fault(code,why,origin):
        return dict(code=code,reason=why,owner=origin,next='按当期取件单向原始事件持有人重新取证，并逐键核验')
    tickets=orders(project,batch,month,snapshot,card)
    if not isinstance(replies,dict) or replies.keys()-{ticket['origin'] for ticket in tickets}:
        return {},[fault('pull_scope','回件未按本项取件单的持有人标识提交，须核实是否漏记冲突凭证',key)]
    for ticket in tickets:
        origin=ticket['origin']
        event=origin==anchor
        channel='anchor' if event else 'pull'
        supplied=origin in replies
        receipt=replies[origin] if supplied else None
        absent=isinstance(receipt,dict) and receipt.get('status') in ('timeout','unavailable')
        if not supplied or (absent and set(receipt)=={'status'}):
            issue=(fault('anchor_unavailable','未取得本期原始事件登记，其他凭据一致仍不能确认',origin)
                   if event else fault('unavailable','未取得原件',origin))
            attempts.append(dict(channel=channel,origin=origin,verified=False,issues=[issue]))
            if event:failures.append(issue)
            continue
        if not event and not absent:ordinary_reply=True
        issues=[]
        if (not isinstance(receipt,dict) or receipt.get('ticket')!=ticket or set(receipt)!={'status','ticket','ref','document','trace'}
            or receipt.get('status')!='issued' or not text(receipt.get('ref'))):
            issues=[fault(channel+'_scope','回执撤回、取件范围或口径不符',origin)]
        else:
            proof=receipt['document']
            rec=receipt['trace']
            issues=field_trust.verify(rec,project,batch,month,key,card['binding'],snapshot,ledger_hash(proof))
            if not issues:issues=field_trust.outside(rec,approved,origin)
            ref=field_trust._key(receipt['ref'])
            if not issues and (not ref or ref in refs):
                issues=[fault(channel+'_repeat','缺少独立的采集回执编号',origin)]
            if event and not issues and (not isinstance(proof,dict) or proof.get('source')!=origin):
                issues=[fault('anchor_scope','原始事件登记不属于指定持有人',origin)]
            if not issues:
                issues=field_evidence.compare(db,report,proof,card['assets'],project,batch,month,key,card['revision'],calibrated=True)
            if not issues:
                approved.append(rec)
                refs.add(ref)
                accepted[origin]=ledger_hash(receipt)
        attempts.append(dict(channel=channel,origin=origin,verified=not issues,issues=issues))
        failures.extend(dict(i,owner=origin,channel=channel) for i in issues)
    # The event control is an additional obligation, never a fallback for a
    # failed pull. A conflicting attestation always survives a successful one.
    if not ordinary_reply:
        failures.insert(0,fault('pull_unavailable','独立取件未成功，不能用备用件或事件登记自证','、'.join(cfg['origins'])))
    return accepted,failures


def current(card, state, grant):
    """The current service must still attest every used original, including after handoff."""
    if 'recheck' not in card:return True
    entries=grant.get('confirmations')
    if not isinstance(entries,dict):return False
    live=entries.get(card['id'])
    used=state.get('confirmed')
    cfg=card['recheck']
    if not isinstance(used,dict) or not used.keys() & set(cfg['origins']):return False
    if used.keys()-set(cfg['origins'])-{cfg.get('anchor')}:return False
    if 'anchor' in cfg and cfg['anchor'] not in used:return False
    return (live==used and all(isinstance(h,str) and field_trust._DIGEST.fullmatch(h)
                               for h in used.values()))
