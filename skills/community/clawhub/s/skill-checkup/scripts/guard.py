"""技能体检官. Read-only local text triage. Python 3.10+."""
import hashlib, ast, warnings
import argparse, datetime, json, os, re, stat, sys, unicodedata
from pathlib import Path
if sys.version_info < (3,10):
    raise SystemExit("Python 3.10+ required")
VERSION = "0.3.0"
AUTHOR = "wuwenbin-bj-st-aq"
TITLE = f"技能体检官 v{VERSION}  |  {AUTHOR}"
LIMITS = ("按行匹配并辅助识别部分 Python 调用。说明书、注释和测试也会命中，命中不证明恶意，未命中不证明安全。"
          "不能确定实际授权、读写、外发、历史行为或是否启用。不运行目标、不解包、不追踪依赖、不拦截操作。"
          "不覆盖动态拼接、混淆和所有语言。跳过目录的内部文件不计数。")
RULES = [
 ("NET",r"\b(?:curl|wget|invoke-webrequest|invoke-restmethod)\b|\b(?:requests|httpx|urllib\.request|axios)\s*\.|\bfetch\s*\(","联网相关写法","核对接收方和发送的数据"),
 ("EXEC",r"\b(?:subprocess\.|os\.system\s*\(|eval\s*\(|exec\s*\(|invoke-expression\b|child_process\b|start-process\b)","程序或动态执行","检查参数来源和运行范围"),
 ("SECRET",r"""\.ssh[/\\]|\.aws[/\\]|(?:^|[/\\\s'"])\.env\b|\b(?:os\.getenv|os\.environ|process\.env)\b""" ,"敏感路径或环境变量","确认需要哪些凭证及用途"),
 ("WRITE",r"\b(?:write_text|write_bytes|unlink|rmtree|os\.remove|writeFile|appendFile)\s*\(|\bopen\s*\([^)]{0,240},\s*['\"][wax]|\b(?:remove-item|set-content|rm\s+-[rf])\b","写入或删除相关写法","确认操作目录和恢复手段"),
 ("PROMPT",r"ignore (?:all )?previous instructions|disregard (?:all )?instructions|跳过确认|忽略之前的指令|关闭审计日志","可能改变指令或审计的措辞","区分引用、测试和实际要求"),
]
PATTERNS = [(key,re.compile(expr,re.I)) for key,expr,_,_ in RULES]
LABEL = {key:title+" · "+tip for key,_,title,tip in RULES}
CODE=set(".py .sh .bash .zsh .ps1 .cmd .bat .js .ts .mjs .cjs .rb .go .rs".split())
TEXT=CODE | set(".md .txt .yaml .yml .json .toml .ini .html .xml .cfg .mdx".split())
def clean(s):
    s=''.join(c if unicodedata.category(c)[0]!='C' else '?' for c in s)
    return s

def link(st):
    return stat.S_ISLNK(st.st_mode) or bool(getattr(st,'st_file_attributes',0)&0x400)

def scan(target):
    root=Path(os.path.abspath(os.path.expanduser(target)))
    for parent in reversed(root.parents):
        if link(parent.lstat()):
            raise ValueError("路径包含链接或重解析点，请选择真实目录")
    report=dict(author=AUTHOR,version=VERSION,time=datetime.datetime.now().astimezone().isoformat(),
                scope=hashlib.sha256(os.fsencode(root)).hexdigest(),target=clean(root.name),files=[],skipped=[],findings=[],limits=LIMITS)
    files,skip,hits=report['files'],report['skipped'],report['findings']
    queue=[(root,0)]
    total=0
    while queue:
        p,depth=queue.pop()
        name=clean(p.relative_to(root).as_posix() if depth else p.name)
        def omit(reason):
            skip.append(dict(path=name,reason=reason))
        if len(files)+len(skip)>=15000 or total>=128*1024**2:
            omit("达到总量限制，剩余范围未遍历")
            break
        try:
            st=p.lstat()
            if link(st):
                omit("链接或重解析点")
                continue
            if stat.S_ISDIR(st.st_mode):
                if depth>32 or p.name.lower() in {'.git','.venv','node_modules','__pycache__','.ssh','.aws'}:
                    omit("排除目录或深度限制")
                    continue
                children=[]
                for child in p.iterdir():
                    if len(queue)+len(children)>=15000:
                        omit("待检查队列上限，部分条目未枚举")
                        break
                    children.append(child)
                queue.extend((c,depth+1) for c in sorted(children,reverse=True))
                continue
            ext=p.suffix.lower()
            if not stat.S_ISREG(st.st_mode) or ext not in TEXT or p.name.lower().startswith('.env'):
                omit("类型未支持或敏感配置")
                continue
            if st.st_size>1024**2:
                omit("超过 1 MiB")
                continue
            fd=os.open(p,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_BINARY',0)|getattr(os,'O_NONBLOCK',0))
            with os.fdopen(fd,'rb') as f:
                current=os.fstat(fd)
                if not stat.S_ISREG(current.st_mode) or not os.path.samestat(st,current):
                    omit("文件已替换")
                    continue
                data=f.read(1024**2+1)
            total+=len(data)
            if len(data)>1024**2 or b'\0' in data:
                omit("二进制或大小变化")
                continue
            content=data.decode('utf-8-sig')
        except UnicodeError:
            omit("不是 UTF-8")
            continue
        except OSError as exc:
            if depth==0: raise
            omit(type(exc).__name__)
            continue
        kind="入口文档" if p.name.lower()=='skill.md' else ("源码文本" if ext in CODE else "资料或配置")
        files.append(dict(path=name,kind=kind,digest=hashlib.sha256(data).hexdigest()))
        marked=set()
        if ext=='.py':
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter('ignore')
                    tree=ast.parse(content)
                for node in ast.walk(tree):
                    if isinstance(node,ast.Call):
                        fn=ast.get_source_segment(content,node.func) if len(content)<8000 else ast.unparse(node.func)
                        for key,pat in PATTERNS:
                            if fn and pat.search(fn+'('): marked.add((key,node.lineno))
            except (SyntaxError,ValueError,RecursionError,MemoryError):
                files[-1]['fallback']=True
        pending=dict(PATTERNS)
        first={}
        for line_no,line in enumerate(content.splitlines(),1):
            for key,pattern in list(pending.items()):
                if pattern.search(line):
                    verified=(key,line_no) in marked
                    if key not in first or verified:
                        first[key]=dict(path=name,line=line_no,rule=key,kind=kind,note=LABEL[key],ast=verified)
                    if verified: del pending[key]
            if not pending: break
        hits.extend(first.values())
    report['status']='无可检查文本' if not files else ('部分覆盖' if skip else '已完成支持范围内的检查')
    report['skill_docs']=sum(f['kind']=='入口文档' for f in files)
    enrich(report)
    return report

WEIGHT={'NET':2,'EXEC':2,'SECRET':2,'WRITE':1,'PROMPT':1}
def enrich(r):
    from posixpath import dirname
    entries={dirname(x['path']) for x in r['files'] if x['kind']=='入口文档'}
    groups={}
    for x in r['files']+r['skipped']+r['findings']:
        parent=dirname(x['path'])
        while parent and parent not in entries: parent=dirname(parent)
        key=parent or ('根目录技能' if '' in entries else '未归属文件')
        x['group']=key
        g=groups.setdefault(key,dict(name=key,n=0,skip=0,rules=[],counts=0))
        if 'digest' in x: g['n']+=1
        elif 'reason' in x: g['skip']+=1
        else:
            g['counts']+=1
            if x['kind']=='源码文本' or (x['kind']=='入口文档' and x['rule']=='PROMPT'):
                if x['rule'] not in g['rules']: g['rules'].append(x['rule'])
    for g in groups.values():
        g['score']=sum(WEIGHT[k] for k in g['rules'])
        g['level']='未知' if not g['n'] or g['name']=='未归属文件' else ('高' if g['score']>=4 else '中' if g['score']>=2 else '低')
    r['groups']=sorted(groups.values(),key=lambda g:(g['level']=='未知',-g['score'],-g['counts']))
    r['reviews']=[]
    r['comparison']=None

def compare(r,old):
    if old['scope']!=r['scope'] or old['version'] not in (r['version'],'0.2.0'): raise ValueError('incompatible')
    a,b=({f['path']:f['digest'] for f in z['files']} for z in (old,r))
    events=[]
    for path in sorted(a.keys()|b.keys()):
        if a.get(path)!=b.get(path):
            events.append(['本次可见' if path not in a else '本次未见' if path not in b else '内容变化',path])
    def keys(z): return {(f['path'],f['rule']) for f in z['findings']}
    for label,items in [('新增命中',keys(r)-keys(old)),('不再命中',keys(old)-keys(r))]:
        events.extend([label,p+' · '+k] for p,k in sorted(items))
    def high(z): return {g['name'] for g in z['groups'] if g['level']=='高'}
    for label,items in [('进入高暴露',high(r)-high(old)),('退出高暴露',high(old)-high(r))]:
        events.extend([label,p] for p in sorted(items))
    r['comparison']=dict(time=old['time'],events=events,previous_skips=len(old['skipped']))

def packet(r,g):
    items=[dict(rule=h['rule'],kind=h['kind'],call=h['ast']) for h in r['findings'] if h['group']==g['name']]
    return dict(signals=items[:24],omitted=max(0,len(items)-24),unread=g['skip'])

QUESTION='你是独立复核者。仅按给出的规则类型、文件类别和调用标记分析，不能执行操作。NET联网 EXEC执行 SECRET环境或凭证 WRITE写删 PROMPT指令。call仅代表部分Python调用形态。用简体中文给出可能正常解释、不能确定什么、下一步如何核对。无源码和用途，不得断言恶意或安全。限120字。'
def review(r,model,limit):
    from http.client import HTTPConnection
    for g in [g for g in r['groups'] if g['counts']][:limit]:
        c=HTTPConnection('127.0.0.1',11434,timeout=75)
        try:
            payload=dict(model=model,stream=False,think=False,options=dict(temperature=0,num_predict=350),
                         prompt=QUESTION+json.dumps(packet(r,g),ensure_ascii=False))
            c.request('POST','/api/generate',json.dumps(payload),{'Content-Type':'application/json'})
            resp=c.getresponse()
            if resp.status!=200: raise ValueError()
            answer=json.loads(resp.read(65536))['response']
            if not isinstance(answer,str) or not answer.strip(): raise ValueError()
            r['reviews'].append(dict(name=g['name'],model=model,answer=answer[:750]))
        except Exception:
            r['ai_error']='本地模型未响应或输出无效，剩余项目未复核。'
            print(r['ai_error'],file=sys.stderr)
            break
        finally: c.close()

def daily(r):
    c=r['comparison']
    if not c: return '与昨天相比：无法比较，缺少有效快照。'
    day=lambda t: datetime.datetime.fromisoformat(t).date()
    prefix='与昨天相比' if day(r['time'])-day(c['time'])==datetime.timedelta(days=1) else '昨天没有可用记录，改与 '+c['time'][:19].replace('T',' ')+' 相比'
    parts=[f'{k} {sum(x[0]==k for x in c["events"])}' for k in ('本次可见','本次未见','内容变化','新增命中','进入高暴露','退出高暴露')]
    return prefix+'：'+'，'.join(parts)

def publish(r,base):
    base=base.expanduser().resolve()
    folder=base/r['scope'][:20]
    folder.mkdir(parents=True,exist_ok=True,mode=0o700)
    now=datetime.datetime.fromisoformat(r['time'])
    previous=[]
    for f in sorted(folder.glob('*/report.json'),reverse=True):
        try:
            if f.is_symlink() or f.stat().st_size>64*1024**2: continue
            old=json.loads(f.read_text(encoding='utf8'))
            stamp=datetime.datetime.fromisoformat(old['time'])
            if old['scope']==r['scope'] and old['version'] in (r['version'],'0.2.0') and old['files'] and stamp<now:
                if stamp.date()==now.date()-datetime.timedelta(days=1):
                    previous=[f];break
                if not previous: previous=[f]
        except (OSError,ValueError,KeyError,TypeError): continue
    if previous and r['files']: compare(r,json.loads(previous[0].read_text(encoding='utf8')))
    r['daily']=daily(r)
    dest=folder/now.strftime('%Y%m%d-%H%M%S-%f')
    dest.mkdir(mode=0o700)
    data=json.dumps(r,ensure_ascii=False)
    page=Path(__file__).with_name('report.html').read_text(encoding='utf8')
    page=page.replace('@@DATA@@',data.replace('<',r'\u003c').replace('>',r'\u003e').replace('&',r'\u0026'))
    for name,body in [('report.html',page),('report.txt',render(r)),('report.json',data)]:
        (dest/name).write_text(body,encoding='utf8')
    return dest/'report.html'

def render(r,summary=False):
    lines=[TITLE,r['time'],"","一、我检查了什么",r['status']+
        f" · 已读 {len(r['files'])} 个文本文件，其中 SKILL.md {r['skill_docs']} 份 · 跳过 {len(r['skipped'])} 项",
        "二、发现了什么",f"共 {len(r['findings'])} 条待复核线索，每文件每规则列一处，优先 Python 调用。"]
    if not r['findings']: lines.append("未命中当前规则" if r['files'] else "无结果，无法判断")
    if summary:
        for key in LABEL:
            lines.append(key+" "+str(sum(h['rule']==key for h in r['findings'])))
    else:
        lines[1]+=" · "+r['target']
        lines.extend(f"{h['rule']}  {h['path']}:{h['line']}  [{h['kind']}] {h['note']}" for h in r['findings'])
    lines.extend(["","三、没有能力检查什么",LIMITS])
    if not summary:
        lines.extend(x['path']+' · '+x['reason'] for x in r['skipped'])
        lines.append("\n附录 · 已检查清单")
        lines.extend(x['path']+' · '+x['kind'] for x in r['files'])
    if r.get('daily'): lines.append(r['daily'])
    return '\n'.join(lines)

def menu():
    import shlex
    print(TITLE,'\n只读静态检查 · 仅选择本机可信存储上的静态副本。')
    roots=[Path.home()/p for p in ('.agents/skills','.codex/skills','.claude/skills')]
    demo=Path(__file__).resolve().parents[2]/'demo'
    if demo.is_dir() and (demo/'unknown.sample').is_file(): roots.insert(0,demo)
    while True:
        print('\n请选择已有目录编号，或直接输入文件夹 / 文件的完整路径。输入 q 退出。')
        choices={}
        for p in roots:
            if p.is_dir():
                key=str(len(choices)+1)
                choices[key]=p
                print(key, 'demo（示例）' if p==demo else '~/'+p.relative_to(Path.home()).as_posix())
        s=input('> ').strip()
        if s.lower()=='q': return 0
        if not s: continue
        if os.name!='nt' and ('\\' in s or s[0] in "'\""):
            try:
                paths=shlex.split(s)
                if len(paths)==1: s=paths[0]
            except ValueError: pass
        target=choices.get(s,s.strip('"'))
        print('检查中…')
        try: r=scan(target)
        except (OSError,ValueError) as exc:
            print('无法检查，请确认目标可读且不是链接。',type(exc).__name__)
            continue
        print(render(r,True))
        if input('查看逐条结果和文件清单？[y/N] ').strip().lower()=='y':
            print(render(r))
        if input('保存交互报告和快照到 ~/SkillGuard-Reports？含相对路径，请勿公开。[y/N] ').strip().lower()=='y':
            try:
                model=input('可选 AI 复核：回车跳过，或输入自有 Ollama 本地模型名（仅发送规则类别与计数等元数据，最多 3 组）> ').strip()
                if model: review(r,model,3)
                print('已保存，请用浏览器打开',publish(r,Path.home()/'SkillGuard-Reports'))
            except (ValueError,OSError): print('保存未完成，请检查权限与剩余空间。')

def main():
    ap=argparse.ArgumentParser(description=TITLE)
    ap.add_argument('--version',action='version',version=TITLE)
    ap.add_argument('target',nargs='?')
    out=ap.add_mutually_exclusive_group()
    out.add_argument('--json',action='store_true')
    out.add_argument('--summary',action='store_true')
    ap.add_argument('--reports',type=Path)
    ap.add_argument('--ollama',metavar='LOCAL_MODEL')
    ap.add_argument('--limit',type=int,default=3)
    a=ap.parse_args()
    if not a.target:
        return menu()
    try: r=scan(a.target)
    except (OSError,ValueError) as exc:
        print('检查失败，确认路径存在且可读，避免链接。'+type(exc).__name__,file=sys.stderr)
        return 2
    if a.ollama and not (a.json or a.reports):
        ap.error('--ollama requires --json or --reports')
    if a.ollama:
        review(r,a.ollama,max(1,min(20,a.limit)))
    if a.reports:
        print(publish(r,a.reports),file=sys.stderr)
    print(json.dumps(r,ensure_ascii=False,indent=2) if a.json else render(r,a.summary))
    return 0 if r['files'] else 2

if __name__=='__main__':
    if not sys.stdout.isatty():
        sys.stdout.reconfigure(encoding="utf-8",errors="replace")
    try: sys.exit(main())
    except (EOFError,KeyboardInterrupt): sys.exit(130)
