"""Bind physical schema, human labels and signed-off rule rows to existing object jobs."""
import ast
import copy
import csv
import datetime as dt
import io
import re

import ingest_ddl
from flow import NAME, require, digest, shape, catalog


HEADERS = {
    'table':'表名','column':'字段名','label':'中文名','unit':'单位','id':'规则编号','type':'类型',
    'value':'值','status':'状态','effective':'生效日','name':'名称','note':'说明'
}


def load_source(path):
    blob=path.read_bytes()
    return blob.decode("utf-8-sig"), {"file":path.name,"sha256":digest(blob)}


def csv_rows(path, keys, mapping=None):
    raw,src=load_source(path)
    lines=raw.splitlines()
    reader=csv.reader(io.StringIO(raw,newline=""),strict=True,delimiter="\t" if path.suffix.lower()==".tsv" else ",")
    header=next(reader,None)
    require(header and len(set(header))==len(header), f"{path.name}: missing or duplicate headers")
    mapped={}
    for k in keys.split():
        choices=[mapping[k]] if mapping and k in mapping else [k,HEADERS[k]]
        matches=[h for h in choices if h in header]
        require(len(matches)==1,f"{path.name}: need one column for {k}")
        mapped[k]=header.index(matches[0])
    require(len(set(mapped.values()))==len(mapped),f"{path.name}: overlapping column bindings")
    rows=[]
    for row in reader:
        if not row:
            continue
        n=reader.line_num
        require(len(row)==len(header) and all('\n' not in x and '\r' not in x for x in row),
                f"{path.name}:{n}: require one complete record per line")
        rows.append(({k:row[i].strip() for k,i in mapped.items()},lines[n-1],n))
    require(rows, f"{path.name}: no rows")
    return rows,src


def inventory(path):
    raw,src=load_source(path)
    tables,failures=ingest_ddl.parse_sql(raw,path.name)
    require(tables and not failures, f"{path.name}: incomplete DDL {failures[:1]}")
    data={}
    for t in tables:
        name=t["name"]
        require(name not in data and t["columns_complete"] and not t.get("primary_key_invalid")
                and len({c["name"] for c in t["columns"]})==len(t["columns"]),
                f"{name}: duplicate definition or incomplete column or key")
        keys=[dict(local=f["from_columns"],remote=f["to_columns"],table=f["to_table"])
              for f in t["foreign_keys"]]
        data[name]=dict(columns={c["name"]:c["type"] for c in t["columns"]},key=t["pk_guess"],links=keys)
    for name,table in data.items():
        for link in table["links"]:
            # SQLite REFERENCES parent without columns means the declared parent PK in key order.
            if not link["remote"]:
                link["remote"]=data.get(link["table"],{}).get("key",[])
            require(link["local"] and len(link["remote"])==len(link["local"]),
                    f"{name}: incomplete foreign key to {link['table']}")
    return data,src


def read_bindings(base,settings):
    shape(settings,"ddl dictionary rules headers","ddl dictionary rules","sources")
    mapping=settings.get("headers",{})
    require(isinstance(mapping,dict) and set(mapping)<=HEADERS.keys(),"unknown source header alias")
    tables,ddl=inventory(base/settings["ddl"])
    rows,meta=csv_rows(base/settings["dictionary"],"table column label unit",mapping)
    dictionary={}
    for rec,_,line in rows:
        table,col=rec["table"],rec["column"]
        ref=f"{table}.{col}"
        require(table in tables and col in tables[table]["columns"],f"dictionary:{line}: unknown {ref}")
        require(rec['label'] and ref not in dictionary,f"dictionary:{line}: missing label or duplicate {ref}")
        dictionary[ref]=dict(label=rec['label'],unit=rec['unit'],line=line)
    return dict(tables=tables,dictionary=dictionary,headers=mapping,rules={},files=[ddl,meta])


def read_rules(path,mapping):
    rows,src=csv_rows(path,"id name type value status effective note",mapping)
    result={}
    for row,quote,n in rows:
        key=row["id"]
        where=f"{path.name}:{n} {key}"
        require(NAME.fullmatch(key) and key not in result,where+": invalid or duplicate rule")
        require(row['status'] in ('已确认','approved'),where+": only reviewed rules can bind")
        require(row['name'] and row['value'] and row['type'] in ('int','text'),where+": need a typed value")
        date=dt.date.fromisoformat(row['effective'])
        require(date.day==1 and date.isoformat()==row['effective'],where+": effective first day required")
        value=row['value']
        if row['type']=='int':
            require(re.fullmatch(r"-?(0|[1-9][0-9]*)",value) and -(2**63)<=int(value)<2**63,where+": integer required")
            value=int(value)
        result[key]=dict(row,value=value,quote=quote,line=n,source=src['sha256'])
    return result,src


def bind(task,base,old,start):
    """Read full metadata once. Retain earlier evidence, require a fresh source for changed rates."""
    if old:
        require("sources" not in task, "rebind physical sources in a new model")
        meta=copy.deepcopy(old.get("business"))
        require(meta or "rule_file" not in task, "rules need an existing source contract")
        if not meta:
            return None
        require(not set(task.get("params",{})) & meta["rules"].keys(),"amend managed rules from the reviewed file")
        if "rule_file" not in task:
            return meta
        relative=task.pop("rule_file")
    else:
        if "sources" not in task:
            return None
        settings=task.pop("sources")
        meta=read_bindings(base,settings)
        relative=settings['rules']
    incoming,source=read_rules(base/relative,meta["headers"])
    meta['files'].append(source)
    for key,rule in incoming.items():
        if old:
            prev=meta["rules"].get(key)
            require(prev and prev['type']==rule['type'] and prev['name']==rule['name'],
                    f"{key}: review rule identity or type change")
            require(rule['effective']>prev['effective'] and rule['value']!=prev['value'],
                    f"{key}: stale rule or unchanged value")
            require(task.setdefault("since",rule['effective'][:7])==rule['effective'][:7],
                    f"{key}: inconsistent effective date")
        else:
            require(start and rule['effective'][:7]<=start,f"{key}: initial rule is not yet effective")
        params=task.setdefault("params",{})
        require(key not in params,f"{key}: conflicting local parameter")
        params[key]=rule['value']
        marker=f"rule_{key}_{rule['effective'][:7].replace('-','')}"
        refs=task.setdefault("evidence",{})
        require(marker not in refs,f"{marker}: conflicting evidence ID")
        refs[marker]=[relative,rule['quote']]
        meta['rules'][key]=dict(rule,citation=marker)
    return meta


def check_schema(meta,db):
    actual=catalog(db)
    for table,defn in meta['tables'].items():
        now=actual.get(table)
        require(now and defn['key']==now['key'],f"schema drift: check {table} and primary key")
        bad=[k for k in set(defn['columns'])|now['fields'].keys()
             if str(defn['columns'].get(k)).upper()!=str(now['fields'].get(k)).upper()]
        require(not bad,f"schema drift: {table} columns or type mismatch {sorted(bad)}")
        groups={}
        for group,seq,child,target,parent in now['foreign_keys']:
            if parent is None:
                key=actual.get(target,{}).get("key",[])
                require(seq<len(key),f"schema drift: {target} missing referenced key")
                parent=key[seq]
            groups.setdefault(group,[]).append((seq,child,target,parent))
        actual_links=[[list(r[1:]) for r in sorted(rows)] for rows in groups.values()]
        for fk in defn['links']:
            link=[[c,fk['table'],p] for c,p in zip(fk['local'],fk['remote'])]
            require(link in actual_links,f"schema drift: {table}.{fk['local']} foreign key mismatch")
            actual_links.remove(link)
        require(not actual_links,f"schema drift: {table} foreign keys differ")


def bind_expr(s,aliases,meta):
    if not isinstance(s,str) or s.isascii():
        return s
    try:
        tree=ast.parse(s.strip(),mode="eval")
    except SyntaxError as exc:
        raise ValueError(f"invalid object expression {s[:80]}") from exc
    for item in ast.walk(tree):
        if isinstance(item,ast.Attribute) and isinstance(item.value,ast.Name) and not item.attr.isascii():
            table=aliases.get(item.value.id)
            hits=[ref.split('.')[-1] for ref,info in meta['dictionary'].items()
                  if ref.rpartition('.')[0]==table and info['label']==item.attr]
            require(len(hits)==1,f"{table}.{item.attr}: missing or ambiguous dictionary label")
            item.attr=hits[0]
    return ast.unparse(tree)


def resolve(obj,meta):
    """Expand only explicit dictionary references and declared parent links. Never infer an owner."""
    if not meta:return obj
    item=copy.deepcopy(obj)
    root=item['from'].split()
    aliases={root[-1]:root[0]}
    for source,predicate in item.get('join',{}).items():
        table,*rest=source.split()
        alias=rest[-1] if rest else table
        require(alias not in aliases,f"{alias}: reused alias")
        if isinstance(predicate,str) and predicate.startswith('@fk '):
            parent=predicate[4:].strip()
            previous=aliases.get(parent)
            links=[k for k in meta['tables'].get(previous,{}).get('links',[]) if k['table']==table]
            require(table in meta["tables"] and len(links)==1 and links[0]['remote']==meta['tables'][table]['key'],
                    f"{parent}->{table}: need one declared primary-key relation")
            predicate=' and '.join(f'{parent}.{l} == {alias}.{r}' for l,r in zip(links[0]['local'],links[0]['remote']))
        aliases[alias]=table
        item['join'][source]=bind_expr(predicate,aliases,meta)
    if item.get('key')=='@pk':
        pk=meta['tables'].get(root[0],{}).get('key')
        require(pk, f"{root[0]}: no declared primary key")
        item['key']=pk
    if 'where' in item:item['where']=bind_expr(item['where'],aliases,meta)
    for key,val in item.get('fields',{}).items():
        item['fields'][key]=bind_expr(val,aliases,meta)
    return item


def delta(model,keys,path):
    """Report only the selected changes and dependencies, not the full rule corpus."""
    meta=model.get('business',{})
    answer={'base':model['revision']}
    if path:
        require(meta and not keys,"choose a changed rule file or object fields")
        draft={'rule_file':path.name}
        bind(draft,path.parent,model,None)
        answer.update(since=draft['since'],changes={k:[meta['rules'][k]['value'],v] for k,v in draft['params'].items()})
        roots={':'+k for k in draft['params']}
    else:
        objects=model.get('objects',{})
        require(objects,"requires a semantic model")
        if not keys:
            answer['index']={name:list(o.get('fields',{})) for name,o in objects.items()}
            return answer
        answer['selected']={}
        roots=set()
        for ref in keys:
            pieces=ref.split('.')
            item=objects.get(pieces[0])
            require(item is not None and len(pieces)>1,f"select object.property or object.fields.field: {ref}")
            for part in pieces[1:]:
                require(isinstance(item,dict) and part in item,f"missing definition {ref}")
                item=item[part]
            roots.add(pieces[0])
            answer['selected'][ref]=item
    impacted=set(roots)
    while True:
        prev=len(impacted)
        impacted.update(node for node,deps in model['dependencies'].items() if impacted.intersection(deps))
        if prev==len(impacted):break
    answer['affected']=sorted(k[1:] for k in impacted if k.startswith('/'))
    answer['objects']=sorted(k for k in impacted if not k.startswith(('/',':')))
    return answer
