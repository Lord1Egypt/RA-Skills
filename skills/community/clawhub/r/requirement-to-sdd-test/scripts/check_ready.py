"""Run with Python 3.10+ and jsonschema 4."""
import sys,json,re
from pathlib import Path
from jsonschema import Draft202012Validator as V
def check(file,override=None):
 base=Path(file).resolve().parent
 def read(p):return (base/p).read_text(encoding='utf-8-sig')
 def get(p):return json.loads(read(p))
 def need(b,msg):
  if not b:raise ValueError(msg)
 m=override if override is not None else get(Path(file).name)
 if m.get('contractLevel',0)>=2:
  for key in ('pages','transitions','errors','trace','permissions','fields','fieldBindings'):
   need(m.get(key),'缺少 '+key)
  if m.get('models'):need(m.get('intents'),'缺意图')
 docs=[read(x) for x in m['documents']]
 text='\n'.join(docs)
 for p,s in zip(m['documents'],docs):
  for target in re.findall(r'\]\(([^)]+)\)',s):
   if ':' in target or target.startswith('#'):continue
   f,_,a=target.partition('#');q=(base/p).parent/f
   need(q.is_file(),'链接失效 '+target)
   if a:need(a in q.read_text('utf8'),'锚点缺失 '+a)
 need(m.get('allFirst') is True or m.get('priorities'),'缺范围')
 for word in m.get('forbidden',[]):need(word not in text,'已移除流程残留 '+word)
 for word in ['erDiagram','并发','幂等','角色','超时','保留','P95','回滚' if '回滚' in text else '切回']:need(word in text,'缺 '+word)
 api=get(m['api']);ops={}
 need(api.get('security') and api['components']['securitySchemes'],'身份')
 for path,verbs in api['paths'].items():
  for method,o in verbs.items():
   k=o['operationId'];need(k not in ops,'重复 '+k);ops[k]=o['tags']
   pars=o['parameters']
   need(set(re.findall(r'{(\w+)}',path))=={p['name'] for p in pars if p['in']=='path'},k+' 路径')
   if method!='get':need(any(p['in']=='header' and p['required'] for p in pars),k+' 幂等')
   for p in pars:
    if p['in']=='query':V(p['schema']).validate(p['example'])
   items=[o['responses'][n] for n in ('200','default')]
   if method not in ('get','delete'):items.append(o['requestBody'])
   for item in items:
    v=item['content']['application/json'];V.check_schema(v['schema']);V(v['schema']).validate(v['example'])
 need(m['errors'] and all(len(e)==4 and all(e) and e[1] in text for e in m['errors']),'错误码')
 tests=get(m['tests']);ids={c['id'] for c in tests}
 pages={p[0] for p in m['pages']}
 need(pages and len(pages)==len(m['pages']) and len(ids)==len(tests),'页面或用例编号')
 for p in m['pages']:
  need(len(p)==10 and all(p) and (p[0] if p[0].startswith('FR-') else 'FR-'+p[0]) in text and set(p[-1].split())<=ids and any(p[0] in t for t in ops.values()),'页面 '+p[0])
  need(all(x in text for x in p[1:3]),'页面正文 '+p[0])
 for c in tests:
  need(all(c[k] for k in 'pre steps input expected pages operations data ui priority automation'.split()) and set(c['operations'])<=ops.keys() and set(c['pages'])<=pages,c['id'])
 need(m['transitions'] and all(len(t)==7 and all(t) and t[5] in ops and t[2] in text for t in m['transitions']),'状态迁移')
 if m['models']:
  need(m['intents'] and all(i[2] in pages and i[3] in ids for i in m['intents']),'意图')
  schema=get(m['schema']);V.check_schema(schema);v=V(schema)
  examples=get(m['examples']);need(examples and {e['scene'] for e in examples if e['direction']=='in'}=={e['scene'] for e in examples if e['direction']=='out'},'双向示例')
  for e in examples:v.validate(e)
 if m.get('contractLevel',0)>=2:
  need(not any(t in text for t in ('读取当前对象，按角色提供操作','按配置权限展示操作，焦点位于页标题')),'模板占位')
  need(set(m['fields'])==pages==set(m['fieldBindings']),'字段表覆盖')
  need(set(ops)=={key for group in m['permissions'].values() for key in group.split()},'角色授权覆盖')
  need(len(m['trace'])==sum(map(len,ops.values())),'追踪行数')
  for p in m['pages']:
   pid=p[0]
   need(pid.startswith('FR-') and pid in text and set(p[-1].split())=={c['id'] for c in tests if pid in c['pages']},'页面反查 '+pid)
   fs=m['fields'][pid];need(fs and set(m['fieldBindings'][pid])=={r[1] for r in fs},'字段绑定 '+pid)
   for r in fs:
    need(len(r)==6 and all(r) and '|'.join(r[:5]) in text,'字段定义 '+pid+str(r))
    key=m['fieldBindings'][pid][r[1]]
    need(pid in ops.get(key,[]),'无对应接口 '+pid+' '+key)
    contract=next(o for verbs in api['paths'].values() for o in verbs.values() if o['operationId']==key)
    need('"'+r[1]+'"' in json.dumps(contract) and '|'.join([pid,r[1],key]) in text,'未绑定字段 '+pid+r[1])
  for pid,key,state,refs in m['trace']:
   need(pid in ops.get(key,[]) and refs and state and set(refs.split())=={c['id'] for c in tests if key in c['operations']},'反查 '+key)
   need('|'.join([pid,key,state,refs]) in text,'追踪表不同步 '+key)
  for c in tests:
   need(c['id'].startswith('AC-') and c['id'] in text and 'blocking' in c and not {'apiMatches','uiMatches','dataMatches'}.intersection(c['expected']),'缺具体断言 '+c['id'])
   need(set(c['pages'])=={pid for key in c['operations'] for pid in ops[key]},'页面与操作不符 '+c['id'])
  if m['models']:
   for f in m['intents']:need(f[2] in next(c['pages'] for c in tests if c['id']==f[3]),'意图验收 '+f[0])
  for t in m['transitions']:
   need('|'.join(t) in text,'迁移未同步 '+t[0])
   row=re.search(r'(?m)^\|'+re.escape(t[0])+r'\|[^|]*status=([a-z_/]+)',text)
   need(row and set((t[1]+'/'+t[4]).split('/'))<=set(row[1].split('/')),'未知状态 '+t[0])
  for path,verbs in api['paths'].items():
   for method,o in verbs.items():
    key=o['operationId']
    for item in [o['responses']['200']]+([o['requestBody']] if 'requestBody' in o else []):
     need(json.dumps(item['content']['application/json']['example'],ensure_ascii=False,separators=(',',':')) in text,'报文示例未同步 '+key)
 if m.get('contractLevel',0)>=3:
  need(m.get('standalone'),'缺独立主文档')
  for name in m['standalone']:
   s=read(name)
   anchors=re.findall(r'<a id="([^"]+)"></a>',s)
   need(len(anchors)==len(set(anchors)),name+' 重复锚点')
   need(all('app-'+c in anchors for c in 'abcdefghijk'),name+' 附录不完整')
   for url in re.findall(r'\]\(([^)]+)\)',s):need(url.startswith('#') and url[1:] in anchors,name+' 外链或断链 '+url)
   need(set(re.findall(r'^#### (AC-[A-Z0-9-]+) ',s,re.M))==ids,name+' 用例缺失')
   need(set(re.findall(r'AC-[A-Z]+[0-9]+',s))<=ids,name+' 未定义AC')
   for c in tests:
    marker='#### '+c['id']+' '
    section=s.split(marker,1)[1].split('<a id=',1)[0]
    need(c['input'] in section and json.dumps(c['expected'],ensure_ascii=False,separators=(',',':')) in section,name+' 断言不符 '+c['id'])
   for pid,fs in m['fields'].items():
    for r in fs:need('|'.join(r[:5]) in s and '|'.join([pid,r[1],m['fieldBindings'][pid][r[1]]]) in s,name+' 缺字段 '+pid+r[1])
   for row in m['trace']+m['transitions']:need('|'.join(row) in s,name+' 缺追踪或状态 '+row[0])
   for e in m['errors']:need('|'.join(e) in s,name+' 错误码缺失 '+e[1])
   need('erDiagram' in s and 'P95' in s and '回滚' in s,name+' 缺交付规则')
 return len(pages),len(ops),len(ids)
if __name__=='__main__':
 print('结构检查通过，业务和联调另验',check(sys.argv[1] if len(sys.argv)>1 else Path(__file__).with_name('readiness.json')))
