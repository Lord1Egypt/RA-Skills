"""Portable, versioned decisions and structural edits for the monthly compiler."""
import ast
from collections import defaultdict
import copy
import re
import unicodedata
import business
from flow import fingerprint, require, text

def expand(task,old,root,state):
    """Normalize user deltas before validation; never update the source object in place."""
    if "aliases" in task:
        require("objects" in task or (old and "objects" in old),"aliases require an object job")
    if "on" in task:
        require(old and "base" not in task and task.pop("on")==state["revision"],
                "stale handoff, resume against the last published receipt")
        task["base"]=old["revision"]
    if "notice" in task:
        name=task.pop("notice")
        quote=(root/name).read_bytes().decode("utf-8-sig").strip()
        require(quote and len(quote)<=12000,"notice must be a short, reviewed text; cite specific lines instead")
        key="notice_"+fingerprint([name,quote])[:16]
        evidence=task.setdefault("evidence",{})
        require(key not in evidence,"duplicate notice")
        evidence[key]=[name,quote]
    if not ("links" in task or "put" in task):
        return []
    require(old and old.get("objects"),"structural correction requires a released object model")
    changes=task.setdefault("set",{})
    touched=[]
    for name,edits in task.pop("links",{}).items():
        prop=name+".join"
        require(name in old["objects"] and prop not in changes and edits,
                f"{name}: choose links or a full join replacement")
        joins=copy.deepcopy(old["objects"][name].get("join",{}))
        for key,expr in edits.items():
            require(text(key) and (text(expr) or expr is None),f"{prop}: invalid link")
            if expr is None:
                require(key in joins,f"{prop}: missing {key}")
                del joins[key]
            else:
                require(joins.get(key)!=expr,f"{prop}: {key} unchanged")
                joins[key]=expr
            touched.append([name,key])
        changes[prop]=joins
    for ref,value in task.pop("put",{}).items():
        parts=ref.split(".")
        require(len(parts)==2 and parts[0] in old["objects"],f"{ref}: use object.field")
        name,key=parts
        prop=f"{name}.fields.{key}"
        require(prop not in changes and name+".fields" not in changes,f"{ref}: overlapping edits")
        if isinstance(value,str) and 'PREVIOUS' in value:
            source=old["objects"][name].get("fields",{}).get(key)
            require(source is not None,f"{ref}: PREVIOUS needs an existing expression")
            require(name+".from" not in changes,f"{ref}: restate formula after changing the source")
            class Prior(ast.NodeTransformer):
                def visit_Name(self,node):
                    if node.id=='PREVIOUS':
                        return ast.parse(str(source).strip(),mode="eval").body
                    return node
            try:
                value=ast.unparse(Prior().visit(ast.parse(value.strip(),mode="eval")))
            except (SyntaxError,RecursionError) as exc:
                raise ValueError(f"{ref}: invalid replacement") from exc
        changes[prop]=value
    return touched


def describe(task,links):
    decision=dict(links=links,edits=sorted(task.get("set",{})),added=sorted(task.get("objects",{})),
                  params=sorted(task.get("params",{})),sources=list(task.get("evidence",{})))
    if "aliases" in task:
        aliases=task.pop("aliases")
        require(isinstance(aliases,dict) and aliases,
                "aliases require a mapping of object.field to approved names in an object job")
        decision["aliases"]=aliases
    return decision


def _normalize(value):
    return unicodedata.normalize("NFKC",value).casefold().strip()


def _aliases(objects,prior,updates):
    """An update replaces the list for one field. Never transfer a name to a different field."""
    refs={f"{name}.{key}" for name,obj in objects.items() for key in obj.get("fields",{})}
    aliases={k:v for k,v in prior.get("aliases",{}).items() if k in refs}
    for ref,labels in updates.items():
        require(ref in refs,f"{ref}: aliases need an existing object.field")
        require(isinstance(labels,list) and all(text(label) and re.search(r"\w",label) for label in labels),
                f"{ref}: supply an array of nonempty names")
        require(len({_normalize(label) for label in labels})==len(labels),f"{ref}: duplicate alias")
        if labels:
            aliases[ref]=[label.strip() for label in labels]
        else:
            aliases.pop(ref,None)
    return aliases


def build_record(compiler,old,objects,task,spec,change):
    """Pins are integrity checks, not a trust boundary. Compiler changes force revalidation."""
    prior=(old or {}).get("compilation",{})
    same=compiler==prior.get("compiler")
    rebuilt=sorted(task["nodes"])
    retained=[]
    checked=[]
    pins={}
    def pin(obj,node):
        return fingerprint([obj,node])
    import concepts
    for name,obj in objects.items():
        node=spec["nodes"][name]
        obj["cite"]=node["cite"]
        if name in task["nodes"]:
            require(task["nodes"][name]["sql"]==node["sql"],f"{name}: compilation mismatch")
        elif same:
            previous=old["spec"]["nodes"][name]
            require(prior["pins"].get(name)==pin(old["objects"][name],previous)
                    and previous["sql"]==node["sql"],f"{name}: invalid compiled object, reopen reviewed copy")
            retained.append(name)
        else:
            # A previous-generation or differently compiled model is never blindly trusted.
            require(concepts.render(business.resolve(obj,old.get("business")))["sql"]==node["sql"],
                    f"{name}: legacy expression differs from compiled logic")
            checked.append(name)
        pins[name]=pin(obj,node)
    result=dict(compiler=compiler,pins=pins,compiled=rebuilt,reused=sorted(retained),
                revalidated=sorted(checked),decision=change)
    aliases=_aliases(objects,prior,change.get("aliases",{}))
    if aliases:
        result["aliases"]=aliases
    return result


def inherited(state):
    if "decisions" in state:
        return state["decisions"]
    # Pre-0.12 deliveries did not keep decisions. Index only observable versions
    # and months, never infer a lost approval, superseded month, or restatement.
    periods=state["periods"]
    entries=[]
    for digest in dict.fromkeys(periods[m]["version"] for m in sorted(periods)):
        model=state["versions"][digest]
        visible=sorted(m for m,v in periods.items() if v["version"]==digest)
        entries.append(dict(model=digest,since=visible[0],edits=[],added=list(model.get("objects",{})),
                            params=list(model["spec"].get("params",{})),restated=None,
                            citations=list(model["sources"]),legacy=True,visible=visible))
    return entries


def record(model,prior,job,month,impact,changed):
    """One entry per adopted decision. Do not copy formula trees or row data into the index."""
    entries=list(inherited(prior)) if prior else []
    decision=job["compilation"]["decision"]
    changed_paths=sorted({row["path"][0] for diff in changed.values() for row in diff})
    entries.append(dict(adopted=month,since=job["since"] or job["start"],model=model["revision"],
                        edits=decision["edits"],links=decision["links"],added=decision["added"],
                        params=decision["params"],citations=decision["sources"],
                        candidates=impact.get("affected_outputs",[]),restated=changed_paths))
    return entries


def index(state):
    return dict(format="monthly-memory/v1",on=state["revision"],active=state["active"],
                periods={k:v["version"] for k,v in state["periods"].items()},
                decisions=state.get("decisions",[]),checks=sum(len(x) for c in state["controls"]
                                                     for x in c["expect"].values()))


_TOKEN=re.compile(r"[a-z_][a-z_0-9]*(?:\.[a-z_][a-z_0-9]*)?",re.I)


def _terms(value):
    """Only adjacent Chinese characters within a phrase, never across punctuation."""
    return set(re.findall(r"(?=([\u3400-\u9fff]{2}))",value))


def _inputs(model,obj,expr):
    """Read explicit formula references, following unchanged projections to their physical labels."""
    meta=model.get("business",{})
    dictionary=meta.get("dictionary",{})
    objects=model["objects"]
    tables={s.split()[-1]:s.split()[0] for s in [obj["from"],*obj.get("join",{})]}
    def physical(table,col):
        seen=set()
        while table in objects and table not in seen:
            seen.add(table)
            source=objects[table]
            if col in source.get("fields",{}):
                return None
            table=source["from"].split()[0]
        return table+"."+col
    tree=ast.parse(str(business.bind_expr(expr,tables,meta) if meta else expr).strip(),mode="eval")
    # A code tested by a conditional is not necessarily the business value it returns.
    skip={item for n in ast.walk(tree) if isinstance(n,ast.IfExp) for item in ast.walk(n.test)}
    skip.update(n.func for n in ast.walk(tree) if isinstance(n,ast.Call))
    skip.update(n.value for n in ast.walk(tree) if isinstance(n,ast.Attribute))
    for node in ast.walk(tree):
        if node in skip:
            continue
        if isinstance(node,ast.Attribute) and isinstance(node.value,ast.Name):
            alias=node.value.id
            if alias=="p":
                rule=meta.get("rules",{}).get(node.attr)
                if rule:
                    yield rule["name"],rule["citation"]
                continue
            refs=[physical(tables[alias],node.attr)] if alias in tables else []
        elif isinstance(node,ast.Name) and len(tables)==1:
            refs=[physical(next(iter(tables.values())),node.id)]
        else:
            continue
        for ref in refs:
            if ref in dictionary:
                yield dictionary[ref]["label"],"@"+ref


def _lookup(model,entries,body):
    """Build an ephemeral field index from this model only. Never infer a new binding."""
    meta=model.get("business",{})
    aliases=model.get("compilation",{}).get("aliases",{})
    evidence=model["spec"].get("evidence",{})
    changes={}
    for entry in entries:
        for path in entry["edits"]:
            if ".fields." in path or path.endswith(".fields"):
                changes[path]=entry["citations"]
    query=_normalize(body)
    terms=_terms(query)
    tokens=set(_TOKEN.findall(query))
    exact=defaultdict(set)
    hits=defaultdict(dict)
    origins=defaultdict(dict)
    sources={}
    qualified=set()
    def add(label,source,weight,*,explicit=False):
        label=_normalize(label)
        if not label:
            return
        if explicit and (label in tokens if _TOKEN.fullmatch(label) else label in query):
            exact[ref].add(label)
            origins[ref][label]=source
        for term in terms & _terms(label):
            if weight>hits[ref].get(term,0):
                hits[ref][term]=weight
                origins[ref][term]=source
    for name,obj in model["objects"].items():
        fields=obj.get("fields",{})
        for key,expr in fields.items():
            ref=name+"."+key
            if _normalize(ref) in tokens:
                qualified.add(ref)
            add(key,"id",0,explicit=True)
            for label in aliases.get(ref,[]):
                add(label,"alias",0,explicit=True)
            for label,source in _inputs(model,obj,expr):
                add(label,source,5,explicit=True)
            if len(fields)==1:
                add(obj.get("title",""),"title",2,explicit=True)
            changed=changes.get(name+".fields."+key,changes.get(name+".fields"))
            provided=obj.get("cite",[])
            cites=[c for c in (provided.split() if isinstance(provided,str) else provided)
                   if changed is None or c in changed]
            direct=[]
            for tag in cites:
                quote=evidence.get(tag,["",""])[1]
                sentences=[s for s in re.split(r"[。！？\n]",quote) if key in _TOKEN.findall(s)]
                if sentences:
                    direct.append(tag)
                    add(quote if changed else "。".join(sentences),tag,5 if changed else 3)
                elif changed or len(fields)==1:
                    add(quote,tag,1)
            sources[ref]=direct or cites
    result=dict(model=model["revision"],candidates=[])
    if qualified or exact:
        picked=sorted(qualified or exact)
        result["via"]="identifier" if qualified else "exact"
    else:
        # One common fragment cannot identify a formula. Discount terms shared by multiple fields.
        counts=defaultdict(int)
        for matches in hits.values():
            for term in matches:
                counts[term]+=1
        scores={ref:sum(weight/counts[t] for t,weight in sorted(matches.items()))
                for ref,matches in hits.items() if len(matches)>=2}
        best=max(scores.values(),default=0)
        picked=sorted((ref for ref in scores if scores[ref]>=best*.75),key=lambda r:(-scores[r],r))
        result["via"]="phrase"
    for ref in picked[:6]:
        words=sorted(exact.get(ref) or hits.get(ref,{}) or [ref])[:8]
        citations=[]
        relevant=[origins[ref].get(term) for term in words]
        for tag in dict.fromkeys(relevant+sources[ref]):
            if tag and tag.startswith("@"):
                row=meta["dictionary"][tag[1:]]
                files=meta.get("files",[])
                citations.append(dict(id=tag,file=files[1]["file"] if len(files)>1 else "dictionary",
                                      line=row.get("line")))
            elif tag in model["sources"]:
                src=model["sources"][tag]
                citations.append(dict(id=tag,file=src["file"],line=src["line"]))
        result["candidates"].append(dict(field=ref,terms=words,sources=citations[:3]))
    result["status"]="not_found" if not picked else "ambiguous" if len(picked)>1 else "matched"
    if len(picked)>6:
        result["total"]=len(picked)
    if len(picked)!=1:
        result["next"]="Specify object.field or a reviewed alias in the selected model."
    return result


def recall(state,ids,notice=None,period=None,proof=False,*,question=None):
    require(not period or period in state["periods"],"period not retained")
    revision=state["periods"][period]["version"] if period else state["active"]
    model=state["versions"][revision]
    objs=model.get("objects",{})
    require(objs,"resume requires an object job")
    meta=model.get("business",{})
    tables=meta.get("tables",{})
    summary={"as_of":period or max(state["periods"])}
    if period:
        summary["historical_model"]=revision
    else:
        summary["on"]=state["revision"]
    selected=set(ids)
    require(question is None or text(question),"supply a nonempty question")
    body="\n".join([notice.read_text("utf-8-sig") if notice else "",question or ""]).strip()
    summary["outputs"]={k:r['from'] for k,r in model["spec"]["outputs"].items() if isinstance(r,dict)}
    summary["decisions"]=[]
    entries=[]
    for entry in inherited(state):
        if period and entry["since"]>period:continue
        entries.append(entry)
        row=dict(since=entry["since"],changed=entry["edits"]+entry["added"],
                 params=entry["params"],restated=entry["restated"])
        if entry.get("legacy"):
            row["legacy_visible_only"]=entry["visible"]
        if proof:
            version=state["versions"][entry["model"]]
            row["sources"]={k:version["sources"][k] for k in entry["citations"]}
        summary["decisions"].append(row)
        if entry["model"]==revision:break
    if body:
        lookup=_lookup(model,entries,body)
        summary["lookup"]=lookup
        if lookup["status"]=="matched":
            selected.add(lookup["candidates"][0]["field"])
        if notice:
            # Preserve the 0.12 notice contract for lists of explicit fields and source tables.
            tokens=set(_TOKEN.findall(body))
            selected.update(token.split(".")[0] for token in tokens if token.split(".")[0] in tables)
            for key in tokens:
                if "." in key:
                    name,field=key.split(".")
                    if field in objs.get(name,{}).get("fields",{}):
                        selected.add(key)
                    continue
                refs=[n+"."+key for n,obj in objs.items() if key in obj.get("fields",{})]
                if len(refs)==1:
                    selected.update(refs)
    if not selected:
        summary["index"]={n:list(o.get("fields",{})) for n,o in objs.items()}
        summary["tables"]=list(tables)
        return summary
    definitions={}
    matched=set()
    for n,o in objs.items():
        chosen={k:v for k,v in o.get('fields',{}).items() if k in selected or n+'.'+k in selected}
        if n not in selected and not chosen:continue
        if n in selected:
            definitions[n]=o
            matched.add(n)
        else:
            definitions[n]=dict(source=o["from"],links=list(o.get("join",{})),fields=chosen)
        matched.update(k for k in chosen if k in selected)
        matched.update(n+'.'+k for k in chosen if n+'.'+k in selected)
    fields={k:list(tables[k]["columns"]) for k in sorted(selected & tables.keys())}
    params={k:v for k,v in model['spec'].get('params',{}).items() if k in selected}
    summary.update(objects=definitions,tables=fields,params=params)
    missing=sorted(selected-matched-fields.keys()-params.keys())
    if missing:
        summary["unknown"]=missing
        summary["index"]={n:list(o.get("fields",{})) for n,o in objs.items()}
    return summary
