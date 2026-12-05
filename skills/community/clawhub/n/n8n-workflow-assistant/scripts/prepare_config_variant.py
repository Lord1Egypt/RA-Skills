"""Make a hashed, separately saved configuration variant. No Code evaluation or network."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import re


def digest(data):
    return hashlib.sha256(data).hexdigest()


def equal(a,b):
    return json.dumps(a,sort_keys=True,ensure_ascii=False,allow_nan=False)==json.dumps(b,sort_keys=True,ensure_ascii=False,allow_nan=False)


def make_variant(source,spec,output):
    source,spec,output=Path(source),Path(spec),Path(output)
    if output.exists():raise ValueError('Output directory already exists; preserve previous evidence')
    raw=source.read_bytes();spec_raw=spec.read_bytes()
    original=json.loads(raw.decode('utf-8-sig'));rules=json.loads(spec_raw.decode('utf-8-sig'))
    if not isinstance(original.get('nodes'),list) or not isinstance(original.get('connections'),dict):raise ValueError('Not a workflow export')
    if rules.get('schema_version')!=1 or not (rules.get('constants') or rules.get('parameters')):raise ValueError('Empty or invalid variant specification')
    w=copy.deepcopy(original);nodes={n['name']:n for n in w['nodes']}
    if len(nodes)!=len(w['nodes']):raise ValueError('Duplicate node names')
    changes=[];seen=set()
    for rule in rules.get('constants',[]):
        name=rule['name'];node=nodes[rule['node']]
        if node['type']!='n8n-nodes-base.code' or not re.fullmatch(r'[A-Za-z_$][\w$]*',name):raise ValueError('Invalid constant target')
        if re.search(r'password|secret|token|authorization|cookie|api_?key',name,re.I):raise ValueError('Secret constants are not supported')
        key=(node['name'],name)
        if key in seen:raise ValueError('Duplicate edit')
        seen.add(key)
        value=rule['value']
        if value is not None and type(value) not in (str,bool,int,float):raise ValueError('Only scalar configuration literals are supported')
        code=node['parameters']['jsCode']
        literal=r'''("(?:\\.|[^"\\])*"|'[^'\\]*'|true|false|null|-?\d+(?:\.\d+)?)'''
        pattern=re.compile(r'(?m)^(\s*const\s+'+re.escape(name)+r'\s*=\s*)'+literal+r'\s*;')
        matches=list(pattern.finditer(code))
        if len(matches)!=1:raise ValueError('Expected exactly one simple const declaration')
        match=matches[0];old=match.group(2)
        old=old[1:-1] if old.startswith("'") else json.loads(old)
        if 'expected' not in rule or not equal(old,rule['expected']):raise ValueError('Constant expected value mismatch')
        if equal(old,value):raise ValueError('No-op constant edit')
        encoded=json.dumps(value,ensure_ascii=False,allow_nan=False)
        node['parameters']['jsCode']=code[:match.start()]+match.group(1)+encoded+';'+code[match.end():]
        changes.append({'node':node['name'],'constant':name})
    for rule in rules.get('parameters',[]):
        node=nodes[rule['node']];parts=rule['path'].split('.')
        if len(parts)<2 or parts[0]!='parameters' or any(k in {'jsCode','credentials','__proto__','constructor','prototype'} or re.search(r'password|secret|token|authorization|cookie',k,re.I) for k in parts):raise ValueError('Unsupported configuration parameter path')
        key=(node['name'],rule['path'])
        if key in seen:raise ValueError('Duplicate edit')
        seen.add(key);parent=node
        for k in parts[:-1]:parent=parent[int(k)] if isinstance(parent,list) else parent[k]
        key=int(parts[-1]) if isinstance(parent,list) else parts[-1]
        if 'expected' not in rule or not equal(parent[key],rule['expected']):raise ValueError('Parameter expected value mismatch')
        if equal(parent[key],rule['value']):raise ValueError('No-op parameter edit')
        parent[key]=copy.deepcopy(rule['value']);changes.append({'node':node['name'],'path':rule['path']})
    data=(json.dumps(w,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode('utf-8')
    report={'artifact_role':'configuration-variant-report','importable_workflow':False,'source_sha256':digest(raw),'variant_sha256':digest(data),'spec_sha256':digest(spec_raw),'changes':changes,'code_executed':False,'network_called':False,'variant_file':'configured-workflow.json','scope':'explicit configuration edits only; not a production-ready or tested workflow declaration'}
    output.mkdir(parents=True)
    with (output/'configured-workflow.json').open('xb') as f:f.write(data)
    with (output/'variant-report.json').open('x',encoding='utf-8') as f:json.dump(report,f,ensure_ascii=False,indent=2)
    assert json.loads((output/'configured-workflow.json').read_text(encoding='utf-8'))==w
    assert source.read_bytes()==raw
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('workflow',type=Path);p.add_argument('spec',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args()
    try:print(json.dumps(make_variant(a.workflow,a.spec,a.output),ensure_ascii=False,indent=2))
    except (ValueError,OSError,KeyError,TypeError,IndexError):
        print(json.dumps({'status':'failed','code':'variant_input_or_output_error'}));raise SystemExit(2)
