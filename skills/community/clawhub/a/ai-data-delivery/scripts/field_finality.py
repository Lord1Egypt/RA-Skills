"""Decision readiness is distinct from table availability. The host obtains the current receipt from the named office."""
from datetime import date, timedelta
from itertools import combinations
import sqlite3

import field_assets as assets
import field_trust as trust
import flow
from flow import read, require, shape, text


def validate(card, mode):
    for name, attr in (('closure','office'), ('witness','origin')):
        if name in card:
            require(mode == 'trace', 'external evidence requires trace mode')
            shape(card[name],attr,attr,name)
            require(trust._id(card[name][attr]),f'{name}: use a registered {attr}')


def deadline(card, month):
    start=date.fromisoformat(month+'-01')
    end=(start.replace(day=28)+timedelta(days=4)).replace(day=1)
    days=max((delay for r in card['assets'].values() for delay in r.get('lag_days',{}).values()),default=0)
    return (end+timedelta(days=days)).isoformat()


def check(folder,project,batch,month,card,snapshot):
    if 'closure' not in card:
        return None,[]
    department=card['closure']['office']
    due=deadline(card,month)
    def gap(code,why,action):
        return None,[dict(code=code,reason=why,owner=department,next=action,required_through=due)]
    path=folder/'closure.json'
    seals=read(path) if path.is_file() else {}
    key=card['id']
    entry=seals.get(key) if isinstance(seals,dict) else None
    required=dict(project=project,batch=batch,month=month,capability=key,office=department,
                  revision=card['revision'],binding=card['binding'],snapshot=snapshot)
    if (not isinstance(entry,dict) or any(entry.get(k)!=v for k,v in required.items())
        or set(entry)!=set(required)|{'ref','through','as_of','state','pending'} or not text(entry.get('ref'))):
        return gap('closure_scope','缺少有效的本期业务定案回执','请责任部门提供绑定当前快照和业务版本的最新回执')
    through,as_of=[assets._date(entry[k]) for k in ('through','as_of')]
    if not through or not as_of or through>as_of or through.isoformat()<due:
        return gap('closure_window','业务异议期或复核期尚未覆盖','核实真实截止时点，重新取得覆盖至 '+due+'（不含）的结案回执')
    if entry['state']!='closed' or type(entry['pending']) is not int or entry['pending']!=0:
        return gap('closure_open','存在未决事项或已重开','核清在途、撤回和复议事项，再取得最新结案回执')
    return flow.ledger_hash(entry),[]


def challenge(db, catalog, rules, start, end):
    """Find actual dates that disagree on period membership. Never silently select one."""
    tests=[]
    for table,rule in rules.items():
        keys=rule.get('key',[])
        if not keys or table not in catalog:continue
        available=set(catalog[table]['fields'])
        if not set(keys)<=available:continue
        clocks=[c for c in rule.get('clocks',[]) if c in available]
        for a,b in combinations(clocks[:8],2):
            cols=keys+[a,b]
            q=flow.identifier
            query='SELECT '+','.join(map(q,cols))+' FROM main.'+q(table)+' WHERE ('+q(a)+' >= ? AND '+q(a)+' < ?) <> ('+q(b)+' >= ? AND '+q(b)+' < ?) LIMIT 5'
            try:
                for row in db.execute(query,(start.isoformat(),end.isoformat())*2):
                    dates=[assets._date(x) for x in row[-2:]]
                    if not all(dates) or not all(type(x) is int or text(x) for x in row[:-2]):continue
                    tests.append(dict(table=table,key=dict(zip(keys,row)),dates=dict(zip([a,b],row[-2:])),
                            in_month=[start<=d<end for d in dates],action='向业务原件持有人核对归属期间，保留会改变结果的反例'))
                    break
            except (ValueError, sqlite3.Error):continue
            if len(tests)>=12:return tests
    return tests
