"""Portable read service. Deploy with ontology.py, a separately approved model, assets and host grants."""
import argparse
import hmac
import json
import os
from http.server import BaseHTTPRequestHandler,HTTPServer
import sqlite3
import time
from contextlib import closing
if __package__:
    from . import ontology as o
else:
    import ontology as o


def fields(seq, available):
    o.require(type(seq) is list and len(seq)==len(set(seq)) and all(k in available for k in seq),'unknown or repeated column')
    return ','.join(o.ident(k) for k in seq)


def project(frames, request, role=None, policy=None):
    """Aggregate a checked relation, retaining the native keys of both sides of a role."""
    allowed = {'op','node','months','columns','where','group','measures','order','limit','revision','join','scope'}
    o.require(not set(request)-allowed,'unsupported scope: '+str(sorted(set(request)-allowed)))
    o.require(('join' in request)==(role is not None),'join requires a verified role')
    cols = ['period']+next(iter(frames.values()))['columns']
    data = [[m]+row for m,r in frames.items() for row in r['rows']]
    o.require(all(v['columns']==cols[1:] for v in frames.values()),'incompatible revisions')
    group = request.get('group',[])
    measures = request.get('measures',{})
    o.require(isinstance(measures,dict),'expected named measures')
    matched = 'scope' in request
    if matched:
        o.require(request['scope']=='matched_parent' and role and measures,
                  'scope must be matched_parent with a join and parent measures')
    # Use the actual role schema. Left columns may start with the very same prefix.
    parent = []
    mapped = {}
    rules = dict(policy or {})
    if role:
        edge,parents = role
        o.require(edge['id']==request['join'] and parents.keys()==frames.keys(),'incompatible join scope')
        names = next(iter(parents.values()))['columns']
        parent = [edge['id']+'_'+name for name in names]
        o.require(all(v['columns']==names for v in parents.values()) and cols[-len(parent):]==parent,
                  'incompatible parent columns')
        mapped = {left:edge['id']+'_'+right for left,right in edge['on'].items()}
        rules.update({edge['id']+'_'+name:ops for name,ops in edge.get('measures',{}).items()})
    parent_cols = ['period',*parent]
    reductions = set()
    extra = []
    group_sql = fields(group,cols)
    o.require(not matched or all(c in parent_cols for c in group),
              'matched_parent can group by period and parent fields only')
    def col(k):
        o.require(k in cols,'unknown column '+str(k))
        return o.ident(k)
    def expr(arg, level=0):
        o.require(type(arg) is list and len(arg) in (2,3) and level<6,'invalid aggregation')
        op,key = arg[:2]
        if len(arg)==2:
            o.require(op in ('sum','min','max','avg','count','distinct'), 'unknown reduction')
            if op=='count' and key=='*':
                return 'count(*)'
            source = col(key)
            o.require(not matched or key in parent,'matched_parent requires a parent measure or count(*)')
            if key in rules:
                o.require(op in rules[key],op+' forbidden on '+key+'; allowed: '+(', '.join(rules[key]) or 'detail only'))
            if key in parent and op!='distinct':
                reductions.add(op)
            # SQLite silently coerces a text minimum/maximum to zero in arithmetic.
            if op in ('avg','sum') or (level and op in ('min','max')):
                pos = cols.index(key)
                o.require(all(r[pos] is None or o.number(r[pos]) for r in data),'non-numeric measure '+key)
            if op=='distinct':
                return 'count(DISTINCT '+source+')'
            return op+'('+source+')'
        a,b = expr(key,level+1),expr(arg[2],level+1)
        if op=='ratio':
            return '(1.0*'+a+'/nullif('+b+',0))'
        o.require(op in ('add','subtract'), 'unknown combination')
        return '('+a+('+' if op=='add' else '-')+b+')'
    if measures:
        o.require('columns' not in request and not set(group)&set(measures),'column/group mismatch')
        output = group+list(measures)
        sql = 'SELECT '+','.join([col(c) for c in group]+[expr(v)+' AS '+o.ident(k) for k,v in measures.items()])
        fields(output,output)
    else:
        output = request.get('columns',cols)
        o.require(not group and output,'declare measures for grouping')
        sql = 'SELECT '+fields(output,cols)
    o.require(len(set(c.lower() for c in output))==len(output),'ambiguous output')
    predicates = []
    parent_predicates = []
    parent_args = []
    filters = request.get('where',[])
    o.require(isinstance(filters,(list,tuple)) and all(isinstance(p,(list,tuple)) and len(p)==3 for p in filters),
              'expected a list of filters')
    for field,op,v in filters:
        o.require(op in ('=','!=','>','>=','<','<='),'unsupported filter')
        o.require(type(v) is str or o.number(v),'expected non-null comparison value')
        col(field)
        pos = cols.index(field)
        samples = (r[pos] for r in data)
        ref = mapped.get(field,field)
        if ref=='period':
            samples = frames.keys()
        elif ref in parent and (reductions or matched):
            # Even a month with no children can have parents that the filter must cover.
            index = parent.index(ref)
            samples = (r[index] for frame in parents.values() for r in frame['rows'])
        o.require(all(x is None or o.number(x)==o.number(v) for x in samples),'filter value type mismatches field '+field)
        predicates.append(col(field)+' '+op+' ?')
        extra.append(v)
        # Only a parent attribute, period or equivalent foreign key can narrow
        # the parent baseline. Child-only predicates prove no such equivalence.
        if ref in parent_cols:
            parent_predicates.append(col(ref)+' '+op+' ?')
            parent_args.append(v)
    where = ' WHERE '+' AND '.join(predicates) if predicates else ''
    if reductions or matched:
        keys = fields(['period',*mapped.values()],parent_cols)
        hits = 'SELECT '+keys+' FROM "input"'+where
    if matched:
        # A semijoin selects original parent rows, including equal-valued siblings.
        sql += ' FROM "parents" WHERE ('+keys+') IN ('+hits+')'
    else:
        sql += ' FROM "input"'+where
    if group:
        sql += ' GROUP BY '+group_sql
    order = []
    for key,direction in request.get('order',[]):
        o.require(key in output and direction in ('asc','desc'),'invalid ordering')
        order.append(str(output.index(key)+1)+' '+direction)
    if order:
        sql += ' ORDER BY '+','.join(order)
    limit = request.get('limit')
    if limit is not None:
        o.require(order and type(limit) is int and 1<=limit<=10000,'rank needs order and 1..10000 limit')
        sql += ' LIMIT '+str(limit)
    with closing(sqlite3.connect(':memory:')) as db:
        o.put(db,'input',cols,data)
        if reductions or matched:
            o.put(db,'parents',parent_cols,([m]+row for m,r in parents.items() for row in r['rows']))
        if reductions and not matched:
            baseline = 'SELECT '+keys+' FROM "parents"'
            if parent_predicates:
                baseline += ' WHERE '+' AND '.join(parent_predicates)
            expected = set(db.execute(baseline,parent_args))
            seen = set()
            duplicate = False
            for key in db.execute(hits,extra):
                duplicate |= key in seen
                seen.add(key)
            repeated = duplicate and reductions.intersection({'sum','avg','count'})
            issues = (['repeated'] if repeated else [])+(['incomplete'] if seen!=expected else [])
            o.require(not issues,'parent grain '+edge['right']+' '+', '.join(issues)+
                      ' after filtering; query '+edge['right']+' directly or use scope=matched_parent for matching keys only')
        rows = [list(r) for r in db.execute(sql,extra).fetchmany(10001)]
    o.require(len(rows)<=10000,'too many rows, narrow scope')
    o.require(all(x is None or type(x) is str or o.number(x) for row in rows for x in row),'non-finite projection')
    result = dict(columns=output,rows=rows,sources=sorted(set().union(*(r['sources'] for r in frames.values()))))
    if matched:
        result['scope'] = 'matched_parent'
    return result


def provenance(model, month, key, articles, traces):
    """Only the host can decide what is currently published and readable."""
    if key in model['holds'][month]:
        return dict(available=False,reason='conflicting highest revision',sources=[],parameters={})
    fact = traces[month][key]
    if not set(fact['sources'])<=articles:
        return dict(available=False,reason='required knowledge unavailable',sources=[],parameters={})
    return dict(available=True,**fact)


def answer(model,assets,grant,q):
    o.verify(model,assets)
    form = model['form']
    nodes = o.plan(form,assets)
    rev = model['revision']
    o.require(grant['project']==form['project'] and grant['revision']==rev and grant['enabled'] is True
              and o.number(grant['expires']) and time.time()<grant['expires'],'inactive, expired or mismatched grant')
    o.require(type(q)==dict and q.get('revision',rev)==rev,'wrong model version')
    permitted = set(grant['nodes'])
    o.require(permitted<=nodes.keys() and set(grant['months'])<=set(model['months']),'unknown grant scope')
    tables = o.items(assets['objects'])
    docs = o.items(assets['documents'])
    raw = set(grant.get('tables',[]))
    withdrawn = set(grant.get('withdrawn',[]))
    articles = set(grant.get('documents',[]))-withdrawn
    o.require(raw<=tables.keys() and articles<=docs.keys() and withdrawn<=docs.keys(),'unavailable source')
    base = dict(ok=True,project=form['project'],revision=rev,snapshot=model['schema']['snapshot'])
    what = q['op']
    if what=='validate':
        o.require(set(q)<={'op','request','citations','receipt','revision'} and
                  type(q.get('request')) is dict and q['request'].get('op')=='query','only query receipts can be verified')
        fresh = answer(model,assets,grant,q['request'])
        o.require(fresh['receipt']==q.get('receipt'), 'stale result, rerun query')
        expected = {m:sorted(x['sources']) for m,x in fresh['evidence'].items()}
        o.require(q.get('citations')==expected,'explanation sources differ from current monthly evidence')
        return dict(base,receipt=fresh['receipt'],evidence=fresh['evidence'])
    if what in ('document','data'):
        o.require(set(q)<={'op','id','revision'},'unsupported source scope')
        key = q['id']
        o.require(key in (articles if what=='document' else raw),'source not granted')
        if what=='document':
            return dict(base,document=docs[key])
        o.require(set(grant['months'])==set(model['months']),'raw access needs whole approved snapshot')
        return dict(base,table=tables[key])
    traces = {m:o.lineage(form,m) for m in grant['months']}
    if what=='catalog':
        o.require(set(q)<={'op','revision'},'unsupported catalog scope')
        records = []
        for key,n in nodes.items():
            if key not in permitted:
                continue
            r = {k:n[k] for k in ('id','name','description','fields','grain','depends','measures') if k in n}
            r['availability'] = {m:provenance(model,m,key,articles,traces) for m in traces}
            r['sources'] = sorted({s for f in r['availability'].values() for s in f['sources']})
            r['depends'] = [k for k in r['depends'] if k in permitted|raw]
            records.append(r)
        allowed_docs = [a for a in model['schema']['articles'] if a['id'] in articles]
        return dict(base,title=assets['title'],nodes=records,months=grant['months'],documents=allowed_docs,
                    tables=[r for r in model['schema']['objects'] if r['id'] in raw],
                    relations=[r for r in assets['relations'] if {r['left'],r['right']}<=raw],
                    entities={k:v for k,v in form.get('entities',{}).items() if k in raw},
                    links=[e for e in form.get('links',[]) if {e['left'],e['right']}<=permitted],
                    gaps=form.get('gaps',[]),notes=form.get('notes',''))
    o.require(what=='query' and q['node'] in permitted,'unknown or ungranted capability')
    key = q['node']
    months = q['months']
    o.require(type(months) is list and months and len(months)==len(set(months)) and set(months)<=set(grant['months']),
              'invalid period or insufficient permission')
    frames,parents,evidence = {},{},{}
    role = None
    if 'join' in q:
        edge = o.items(form.get('links',[]))[q['join']]
        o.require(edge['left']==key and edge['right'] in permitted,'join is not granted')
        right = nodes[edge['right']]
        role = (dict(edge,measures=right.get('measures',{})),parents)
    for m in months:
        sources,parameters = set(),{}
        def get(name):
            f = provenance(model,m,name,articles,traces)
            o.require(f['available'],name+' '+m+' '+f.get('reason','')+'; refresh or request an adjudicated release')
            sources.update(f['sources'])
            parameters.update(f['parameters'])
            frame = o.materialize(form,assets,m,name)[name]
            o.require(o.digest(frame)==model['results'][m][name] and frame['sources']==f['sources'],'computed result differs from approved release')
            return frame
        frame = get(key)
        if role:
            parents[m] = get(edge['right'])
            frame = o.linked(frame,parents[m],edge)
        frames[m] = frame
        evidence[m] = dict(sources=sorted(sources),parameters=parameters,
                           versions={s:docs[s]['version'] for s in sorted(sources)})
    response = project(frames,q,role=role,policy=nodes[key].get('measures',{}))
    source_grain = nodes[key]['grain']
    if response.get('scope')=='matched_parent':
        source_grain = [edge['id']+'_'+k for k in right['grain']]
    grain = q.get('group',[]) if q.get('measures') else ['period']+source_grain
    result = dict(base,**response,node=key,months=months,grain=grain,source_grain=source_grain,evidence=evidence)
    result['receipt'] = o.digest([q,result])
    return result


def service(provider, token, audit=None):
    """One local trust scope per instance. The host, never the caller, supplies approvals."""
    o.require(isinstance(token,str) and token.isascii() and len(token)>=24,'long, unique host credential required')
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):
            pass
        def send_json(self,code,r):
            payload = json.dumps(r,ensure_ascii=False,allow_nan=False).encode('utf8')
            self.send_response(code)
            self.send_header('Content-Type','application/json; charset=utf-8')
            self.send_header('Cache-Control','no-store')
            self.send_header('Content-Length',str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
        def do_POST(self):
            if self.path!='/v1' or self.headers.get('Origin') or not hmac.compare_digest(
                    self.headers.get('Authorization','').encode(),('Bearer '+token).encode()):
                return self.send_json(403,dict(ok=False,error='access denied'))
            try:
                size = int(self.headers.get('Content-Length',''))
                o.require(self.headers.get_content_type()=='application/json' and 0<size<=65536,'invalid JSON body')
                q = json.loads(self.rfile.read(size))
                before = provider()
                stamp = o.digest(before)
                result = answer(*before,q)
                current = provider()
                o.require(o.digest(current)==stamp and time.time()<current[2]['expires'],'approval changed')
                if audit:
                    audit(q,result)
            except (ValueError, KeyError, TypeError, OSError, sqlite3.Error, IndexError, OverflowError, AttributeError, RecursionError) as err:
                why = str(err)[:240] if isinstance(err,ValueError) else 'invalid request or unavailable approved assets'
                return self.send_json(422,dict(ok=False,error=why))
            self.send_json(200,result)
    return HTTPServer(('127.0.0.1',0),Handler)


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('model','assets','grant'):
        p.add_argument(key)
    a = p.parse_args()
    with service(lambda:tuple(o.read(f) for f in (a.model,a.assets,a.grant)),os.environ.get('ONTOLOGY_TOKEN')) as server:
        print('http://127.0.0.1:'+str(server.server_port)+'/v1',flush=True)
        server.serve_forever()
