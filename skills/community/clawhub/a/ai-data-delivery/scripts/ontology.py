"""Compile reviewed, dated semantic relations. Standard library. No server or model dependency."""
import argparse
import copy
import datetime
import hashlib
import json
import math
from pathlib import Path
import re
import sqlite3
import shutil
import sys
import tempfile
from contextlib import closing

FORMAT = 'ai-data-delivery/relations/2'
SYSTEM = {'month', 'start', 'end'}


def require(value, why):
    if not value:
        raise ValueError(why)


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def digest(obj):
    raw = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False)
    return hashlib.sha256(raw.encode()).hexdigest()


def ident(s):
    require(isinstance(s, str) and re.fullmatch('[A-Za-z][A-Za-z0-9_]{0,79}', s)
            and not s.lower().startswith('sqlite_'), 'invalid identifier: '+str(s))
    return '"'+s+'"'


def period(m):
    require(isinstance(m, str) and re.fullmatch(r'[12]\d{3}-(0[1-9]|1[0-2])', m), 'require YYYY-MM')
    start = datetime.date.fromisoformat(m+'-01')
    return dict(month=m, start=str(start), end=str((start+datetime.timedelta(days=32)).replace(day=1)))


def number(x):
    return type(x) in (int, float) and math.isfinite(x)


def items(rows):
    require(isinstance(rows, list), 'expected records')
    out = {}
    for obj in rows:
        key = obj['id']
        ident(key)
        require(key.lower() not in {x.lower() for x in out}, 'duplicate '+key)
        out[key] = obj
    return out


def inspect(assets):
    """Preserve source identities, surface unusable edges and nulls before commissioning."""
    ident(assets['project'])
    objects = items(assets['objects'])
    docs = items(assets['documents'])
    require(objects and docs, 'missing authorized catalog or knowledge')
    for key, d in docs.items():
        period(d['month'])
        require(all(isinstance(d[k], str) and d[k].strip() for k in ('title','text','version')), 'empty clause '+key)
    schema = []
    gaps = []
    for key, t in objects.items():
        cols = t['columns']
        for c in cols:
            ident(c)
        require(t['key'] in cols and len(set(c.lower() for c in cols)) == len(cols), 'invalid columns '+key)
        rows = t['rows']
        require(all(len(r)==len(cols) and all(x is None or number(x) or type(x) is str for x in r) for r in rows), 'invalid rows '+key)
        ids = [r[cols.index(t['key'])] for r in rows]
        require(len(set(ids))==len(ids) and not set(ids).intersection((None,'')), 'missing/duplicate key '+key)
        nulls = {c:sum(r[i] is None for r in rows) for i,c in enumerate(cols)}
        if not rows:
            gaps.append(dict(table=key, reason='no rows'))
        schema.append(dict(id=key,name=t['name'],key=t['key'],columns=cols,rows=len(rows),
                           missing={k:v for k,v in nulls.items() if v}))
    seen = set()
    for edge in assets['relations']:
        a,b = objects[edge['left']],objects[edge['right']]
        src,dst = edge['leftKey'],edge['rightKey']
        pair = (a['id'],src,b['id'],dst)
        require(pair not in seen and src in a['columns'] and dst==b['key'], 'invalid or repeated edge '+str(pair))
        seen.add(pair)
        targets = {r[b['columns'].index(dst)] for r in b['rows']}
        unmatched = sum(r[a['columns'].index(src)] not in targets for r in a['rows'])
        if unmatched:
            gaps.append(dict(edge=edge,unmatched=unmatched))
    return dict(project=assets['project'], title=assets['title'], objects=schema, relations=assets['relations'],
                articles=[dict(id=k,title=d['title'],month=d['month'],version=d['version'],digest=digest(d)) for k,d in docs.items()],
                gaps=gaps, snapshot=digest(assets))


def statement(node):
    if 'sql' in node:
        require(not set(node).intersection({'source','select','where','group'}), 'choose one mapping mode')
        return node['sql']
    exprs = node['select']
    src = node['source']
    require(node['depends']==[src] and list(exprs)==list(node['fields']), 'projection differs from contract')
    sql = 'SELECT '+', '.join('('+e+') AS '+ident(k) for k,e in exprs.items())+' FROM '+ident(src)
    if 'where' in node:
        sql += ' WHERE ('+node['where']+')'
    if node.get('group'):
        sql += ' GROUP BY '+','.join(ident(c) for c in node['group'])
    return sql


def parameter_names(node):
    # Only colon bindings have a corresponding dated source. Reject alternate SQLite bind syntax.
    # SQLite ignores parameters inside comments, string literals and quoted identifiers.
    sql = re.sub(r"""--[^\n]*|/\*.*?(?:\*/|\Z)|'(?:''|[^'])*'|"(?:""|[^"])*"|`(?:``|[^`])*`|\[[^\]]*\]""",
                 ' ', statement(node), flags=re.S)
    require(not re.search(r'[@$][A-Za-z_]\w*|\?\d*', sql), 'use :named parameters '+node['id'])
    return set(re.findall(r':([A-Za-z]\w*)', sql))-SYSTEM


def active(form, month):
    return {k:live[-1] for k,rows in form.get('parameters',{}).items()
            if (live:=[r for r in rows if r['since']<=month<=r.get('until','9999-12')])}


def lineage(form,month):
    rules = active(form,month)
    result = {}
    for n in form['nodes']:
        names = parameter_names(n)
        sources = set(n['sources'])
        for k in n['depends']:
            cutoff = form.get('evidence',{}).get(k,{}).get('cutoff')
            if cutoff:
                names.add(cutoff)
            if k in result:
                names.update(result[k]['parameters'])
                sources.update(result[k]['sources'])
        require(names<=rules.keys(), n['id']+' no applicable rule for '+month+': '+str(sorted(names-rules.keys())))
        sources.update(rules[k]['source'] for k in names)
        result[n['id']] = dict(sources=sorted(sources),parameters={k:rules[k] for k in sorted(names)})
    return result


def evidence_contract(form,tables):
    specs = form.get('evidence',{})
    require(isinstance(specs,dict) and specs.keys()<=tables.keys(), 'invalid evidence tables')
    require(form.get('conflicts','stop') in ('stop','isolate'), 'unsupported conflict policy')
    used = {d for n in form['nodes'] for d in n['depends']}
    for key,t in tables.items():
        cols = set(t['columns'])
        markers = {'revision','rev','version','version_no','rev_no','revision_no'}
        if key in used and (any(c.lower() in markers for c in cols) or t.get('versioned')):
            require(key in specs, key+' needs a reviewed versioned evidence mapping')
        if key not in specs:
            continue
        s = specs[key]
        require(set(s)<={'key','revision','values','calendar','received','cutoff'},'unknown evidence settings '+key)
        roles = s['key']+[s['revision']]+s['values']
        require(s['key'] and s['values'] and len(set(roles))==len(roles)
                and set(roles)<=cols-{t['key']}, 'invalid evidence key, revision or business values '+key)
        require(('received' in s)==('cutoff' in s),'both receipt date and cutoff required '+key)
        if 'calendar' in s:
            c = s['calendar']
            host = tables[c['table']]
            require(set(c)=={'table','date','on'} and list(c['on'].values())==[host['key']]
                    and c['on'].keys()<=cols and c['date'] in host['columns'], 'invalid event calendar '+key)
            field = next(iter(c['on']))
            require((host is t and field==t['key']) or field in s['key'] or field in s['values'], 'event reference must be part of the evidence contract '+key)
        if 'received' in s:
            require('calendar' in s and s['received'] in cols and s['cutoff'] in form.get('parameters',{}),
                    'missing receipt calendar or cutoff parameter '+key)


def eligible_rows(form, table, month):
    """Use the same as-of population for evidence checks and the reviewed SQL."""
    spec = form.get('evidence',{}).get(table['id'],{})
    if 'received' not in spec:
        return table['rows']
    day = active(form,month)[spec['cutoff']]['value']
    require(type(day) is int and 1<=day<=31,'invalid close day')
    close = datetime.date.fromisoformat(period(month)['end']).replace(day=day)
    pos = table['columns'].index(spec['received'])
    return [r for r in table['rows'] if datetime.date.fromisoformat(r[pos])<=close]


def conflicts(form,assets,month):
    """Compare all winning revisions before SQL can discard ties by sorting on receipt IDs."""
    tables = items(assets['objects'])
    problems = {}
    for name,spec in form.get('evidence',{}).items():
        table = tables[name]
        dates = {}
        if 'calendar' in spec:
            c = spec['calendar']
            host = tables[c['table']]
            ref = next(iter(c['on']))
            dates = {r[host['columns'].index(host['key'])]:datetime.date.fromisoformat(r[host['columns'].index(c['date'])])
                     for r in host['rows']}
        # A disputed event date or parent link must not partition away the other
        # copy of the same revision. Keep a local winner and look up all its peers.
        grouped, winners = {}, {}
        for vals in eligible_rows(form,table,month):
            r = dict(zip(table['columns'],vals))
            event_month = month
            if 'calendar' in spec:
                require(r[ref] in dates, name+' unknown calendar reference')
                event_month = dates[r[ref]].isoformat()[:7]
            k = tuple(r[col] for col in spec['key'])
            rev = r[spec['revision']]
            require(type(rev) is int and all(v not in (None,'') for v in k), 'missing key or noninteger revision '+name)
            grouped.setdefault((k,rev),[]).append(r)
            if event_month==month:
                winners[k] = max(rev,winners.get(k,rev))
        for k,highest in winners.items():
            rows = grouped[k,highest]
            fields = [col for col in spec['values'] if len({r[col] for r in rows})>1]
            if 'calendar' in spec and len({dates[r[ref]] for r in rows})>1:
                # For self-dated receipts, the business date is material even
                # when the form lists only the amount under values.
                field = c['date'] if host is table else ref
                if field not in fields:
                    fields.append(field)
            if fields:
                problems.setdefault(name,[]).append(dict(key=dict(zip(spec['key'],k)),revision=highest,
                    fields=fields,records=[r[table['key']] for r in rows]))
    disabled = {}
    for n in form['nodes']:
        deps = set()
        for k in n['depends']:
            if k in problems:
                deps.add(k)
            deps.update(disabled.get(k,{}))
        if deps:
            disabled[n['id']] = {k:problems[k] for k in sorted(deps)}
    if disabled and form.get('conflicts')!='isolate':
        raise ValueError('conflicting highest revision '+month+' '+str(problems)[:800])
    return disabled


def plan(form, assets):
    require(set(form)<={'project','nodes','parameters','checks','gaps','notes','links','entities','evidence','conflicts'} and form['project']==assets['project'], 'project or form mismatch')
    nodes = items(form['nodes'])
    tables = items(assets['objects'])
    docs = items(assets['documents'])
    require(nodes and not {x.lower() for x in tables}.intersection(x.lower() for x in nodes), 'node absent or shadows asset')
    evidence_contract(form,tables)
    params = form.get('parameters', {})
    for key, rows in params.items():
        ident(key)
        require(key not in SYSTEM and rows, 'invalid parameter '+key)
        prev = ''
        for r in rows:
            require(set(r)<={'since','until','source','value'}, 'unknown rule field '+key)
            period(r['since'])
            if 'until' in r:
                period(r['until'])
                require(r['until']>=r['since'], 'reversed temporary interval '+key)
            require(not prev or r['since']>previous.get('until',''), 'overlapping temporary interval '+key)
            previous = r
            require(r['since']>prev and number(r['value']) and docs[r['source']]['month']<=r['since'], 'invalid parameter revision '+key)
            prev = r['since']
    known = set(tables)
    for key, n in nodes.items():
        require(set(n)<={'id','name','description','grain','fields','sources','depends','sql','source','select','where','group','measures'},
                'unsupported mapping property '+key)
        require(n['name'] and n['description'] and n['fields'] and n['sources'] and set(n['sources'])<=docs.keys(), 'missing meaning/source '+key)
        require(n['depends'] and set(n['depends'])<=known, 'forward or missing dependency '+key)
        require(isinstance(n['grain'],list) and set(n['grain'])<=n['fields'].keys(), 'unknown grain '+key)
        for c, meaning in n['fields'].items():
            ident(c)
            require(c.lower()!='period' and isinstance(meaning,str) and meaning.strip(), 'missing field meaning or reserved period')
        for field,operators in n.get('measures',{}).items():
            require(field in n['fields'] and type(operators) is list and
                    set(operators)<={'sum','min','max','count','avg','distinct'}, 'unknown aggregation policy '+key)
        sql = statement(n)
        require(re.match(r'\s*(SELECT|WITH)\b',sql,re.I) and len(sql)<30000, 'expected reviewed SELECT '+key)
        known.add(key)
    for k,meaning in form.get('entities',{}).items():
        require(k in tables and type(meaning) is str and meaning.strip(), 'unknown or empty object '+k)
    for k,edge in items(form.get('links',[])).items():
        left,right = nodes[edge['left']],nodes[edge['right']]
        require(edge['name'] and edge['on'] and set(edge['on'])<=set(left['fields']) and
                list(edge['on'].values())==right['grain'], 'join must reference one full business key '+k)
    return nodes


def put(db, table, cols, rows):
    db.execute('CREATE TABLE '+ident(table)+' ('+','.join(map(ident,cols))+')')
    db.executemany('INSERT INTO '+ident(table)+' VALUES ('+','.join('?' for _ in cols)+')',rows)


def run_node(db, n, env):
    """Allow reads of declared inputs only. Materialize at a checked grain before downstream joins."""
    seen = set()
    def authorize(action, table, column, database, trigger):
        if action==sqlite3.SQLITE_READ and table in n['depends']:
            seen.add(table)
            return sqlite3.SQLITE_OK
        if action==sqlite3.SQLITE_SELECT:
            return sqlite3.SQLITE_OK
        if action==sqlite3.SQLITE_FUNCTION and column.lower() in {
            'row_number','dense_rank','rank','lag','lead','first_value','last_value',
            'sum','min','max','count','avg','total','round','abs','coalesce','ifnull','nullif',
            'iif','substr','substring','length','lower','upper','trim','replace','instr','printf',
            'date','julianday','strftime','datetime','unixepoch','floor','ceil','mod','typeof','glob','like'}:
            return sqlite3.SQLITE_OK
        return sqlite3.SQLITE_DENY
    db.set_authorizer(authorize)
    budget = 10000
    def progress():
        nonlocal budget
        budget -= 1
        return int(budget<0)
    db.set_progress_handler(progress,1000)
    try:
        cur = db.execute(statement(n),env)
        names = [c[0] for c in cur.description]
        require(names==list(n['fields']), n['id']+' output columns '+str(names))
        rows = [list(r) for r in cur.fetchmany(50001)]
    except sqlite3.Error as exc:
        raise ValueError(n['id']+' mapping: '+str(exc)) from exc
    finally:
        db.set_progress_handler(None,0)
        # Clearing the callback with None requires Python 3.11.
        db.set_authorizer(None if sys.version_info >= (3,11) else lambda *_: sqlite3.SQLITE_OK)
    require(len(rows)<=50000 and seen==set(n['depends']), n['id']+' row limit or unused dependency '+str(set(n['depends'])-seen))
    keys = [tuple(r[names.index(k)] for k in n['grain']) for r in rows]
    require(len(set(keys))==len(keys) and all(v is not None and v!='' for key in keys for v in key), 'duplicate/null grain '+n['id'])
    require(all(x is None or isinstance(x,str) or number(x) for r in rows for x in r),'invalid output '+n['id'])
    return dict(columns=names,rows=rows)


def materialize(form, assets, month, target=None):
    nodes = plan(form,assets)
    env = period(month)
    docs = items(assets['documents'])
    blocked = conflicts(form,assets,month)
    if target in blocked:
        raise ValueError('conflicting highest revision '+month+' '+target+'; request issuer resolution')
    provenance = lineage(form,month)
    env.update({k:r['value'] for k,r in active(form,month).items()})
    wanted = set(nodes) if target is None else {target}
    require(wanted<=nodes.keys(), 'unknown capability')
    for k,n in reversed(list(nodes.items())):
        if k in wanted:
            wanted.update(n['depends'])
    data = {}
    with closing(sqlite3.connect(':memory:',cached_statements=0)) as db:
        db.execute('PRAGMA trusted_schema=OFF')
        if hasattr(db,'setlimit'):
            db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 2000000)
        for t in assets['objects']:
            if t['id'] in wanted:
                put(db,t['id'],t['columns'],eligible_rows(form,t,month))
        for k,n in nodes.items():
            if k not in wanted:
                continue
            if k in blocked:
                continue
            sources = provenance[k]['sources']
            require(all(docs[d]['month']<=month for d in sources), k+' cites future documents')
            result = run_node(db,n,env)
            put(db,k,result['columns'],result['rows'])
            data[k] = dict(result,sources=sorted(sources))
    return data


def linked(left, right, edge):
    """A business role is directional. Never silently fan out or drop left rows."""
    keys = list(edge['on'])
    refs = list(edge['on'].values())
    targets = {tuple(r[right['columns'].index(c)] for c in refs):r for r in right['rows']}
    require(len(targets)==len(right['rows']), 'non-unique target '+edge['id'])
    combined = list(left['columns'])+[edge['id']+'_'+c for c in right['columns']]
    require(len({c.lower() for c in combined})==len(combined), 'ambiguous projection '+edge['id'])
    for c in combined:
        ident(c)
    out = []
    for row in left['rows']:
        key = tuple(row[left['columns'].index(c)] for c in keys)
        require(key in targets, 'unknown target '+edge['id'])
        out.append(list(row)+list(targets[key]))
    return dict(columns=combined,rows=out,sources=sorted(set(left['sources'])|set(right['sources'])))


def evaluate(form, assets, months):
    require(months and len(set(months))==len(months), 'missing/duplicate periods')
    history = {m:materialize(form,assets,m) for m in months}
    for m,data in history.items():
        for edge in form.get('links',[]):
            if edge['left'] in data and edge['right'] in data:
                linked(data[edge['left']],data[edge['right']],edge)
    outcomes = []
    for test in form.get('checks',[]):
        if test['node'] not in history[test['month']] and test['node'] in conflicts(form,assets,test['month']):
            outcomes.append(dict(test,blocked='same revision conflict'))
            continue
        frame = history[test['month']][test['node']]
        col = frame['columns'].index(test['column'])
        values = [r[col] for r in frame['rows']]
        op = test['op']
        require(op in ('sum','min','max','count') and values and all(v is not None for v in values), 'unusable control')
        result = {'sum':sum,'min':min,'max':max,'count':len}[op](values)
        require(result==test['equals'],'failed control '+str(test)+' observed '+str(result))
        outcomes.append(dict(test,observed=result))
    return history,outcomes


def publish(form, assets, months, prior=None):
    survey = inspect(assets)
    used = {k for node in form['nodes'] for k in node['depends']}
    affected = [g for g in survey['gaps'] if g.get('table') in used or
                'edge' in g and {g['edge']['left'],g['edge']['right']}<=used]
    require(not affected, 'resolve missing rows or unmatched relationships '+str(affected))
    history,checks = evaluate(form,assets,months)
    require(any(history.values()), 'no releasable business capability')
    model = dict(format=FORMAT,schema=survey,form=copy.deepcopy(form),months=list(months),checks=checks,
                 holds={m:conflicts(form,assets,m) for m in months},
                 results={m:{k:digest(r) for k,r in frame.items()} for m,frame in history.items()})
    if prior:
        model['prior'] = prior
    model['revision'] = digest(model)
    return model


def verify(model,assets):
    require(model['format']==FORMAT and model['revision']==digest({k:v for k,v in model.items() if k!='revision'}),'changed model')
    require(model['schema']['snapshot']==digest(assets),'source or data changed, rebuild and reapprove')


def amend(model, original, doc, parameter, value, checks, until=None):
    verify(model,original)
    key = doc['id']
    form = copy.deepcopy(model['form'])
    assets = copy.deepcopy(original)
    require(key not in items(assets['documents']), 'do not overwrite knowledge')
    assets['documents'].append(doc)
    effective = doc['month']
    require(effective in model['months'], 'no batch available for correction')
    revisions = form['parameters'][parameter]
    require(effective>revisions[-1]['since'] and number(value) and active(form,effective)[parameter]['value']!=value,'expected forward change')
    change = dict(since=effective,value=value,source=key)
    if until is not None:
        period(until)
        require(effective<=until,'invalid rule interval')
        change['until'] = until
    revisions.append(change)
    def applies(month):
        return effective<=month and (until is None or month<=until)
    nodes = plan(form,assets)
    changed = set()
    for k,n in nodes.items():
        if parameter in parameter_names(n) or any(form.get('evidence',{}).get(p,{}).get('cutoff')==parameter for p in n['depends']) or changed.intersection(n['depends']):
            changed.add(k)
    require(changed, 'parameter has no consumer')
    archived = [c for c in form.get('checks',[]) if c['node'] in changed and applies(c['month'])]
    form['checks'] = [c for c in form.get('checks',[]) if c not in archived]+checks
    require(not archived or all(any(all(c[k]==t[k] for k in ('node','month','column','op')) for t in checks) for c in archived),
            'replace affected control with a newly reviewed expectation')
    newer = publish(form,assets,model['months'],model['revision'])
    diffs = {}
    for m,frames in model['results'].items():
        diffs[m] = [k for k in nodes if newer['results'][m].get(k)!=frames.get(k) or newer['holds'][m].get(k)!=model['holds'][m].get(k)]
        require(not set(diffs[m])-changed and (applies(m) or not diffs[m]),'unrelated or historical result changed')
    return assets,newer,dict(affected=sorted(changed),replayed=diffs,prior_checks=archived,source=key)


def create(path,value):
    with Path(path).open('x',encoding='utf-8',newline='\n') as f:
        json.dump(value,f,ensure_ascii=False,indent=2,allow_nan=False)


def deliver(model, assets, dest):
    """Install the reviewed graph and its two-file runtime without customer data, keys or grants."""
    verify(model, assets)
    rebuilt = publish(model['form'], assets, model['months'], model.get('prior'))
    require(rebuilt==model, 'replay differs from published graph')
    dest = Path(dest)
    require(not dest.exists(),'choose a fresh delivery path')
    with tempfile.TemporaryDirectory(dir=dest.parent) as scratch:
        work = Path(scratch)/'package'
        work.mkdir()
        create(work/'model.json',model)
        for name in ['ontology.py','ontology_api.py']:
            shutil.copyfile(Path(__file__).with_name(name),work/name)
        create(work/'manifest.json',{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in work.iterdir()})
        work.rename(dest)


if __name__=='__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('action',choices=['inspect','build','amend','deliver'])
    ap.add_argument('assets')
    ap.add_argument('output',type=Path)
    ap.add_argument('--form')
    ap.add_argument('--months',nargs='+')
    ap.add_argument('--model')
    ap.add_argument('--patch')
    args = ap.parse_args()
    src = read(args.assets)
    if args.action=='inspect':
        create(args.output,inspect(src))
    elif args.action=='deliver':
        deliver(read(args.model),src,args.output)
    elif args.action=='build':
        create(args.output,publish(read(args.form),src,args.months))
    else:
        dataset,package,changes = amend(read(args.model),src,**read(args.patch))
        args.output.mkdir(exist_ok=False)
        for name,obj in [('assets',dataset),('model',package),('impact',changes)]:
            create(args.output/(name+'.json'),obj)
