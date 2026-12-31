#!/usr/bin/env python3
"""FUSE Science Express client. Requires Python 3.9+ and the standard library."""
import argparse, getpass, hashlib, json, mimetypes, os, re, secrets, sys, tempfile, time
import io, stat, struct, zipfile, zlib
from contextlib import contextmanager
from copy import deepcopy
from datetime import datetime, timezone
import xml.etree.ElementTree as ET
import urllib.error, urllib.parse, urllib.request
from pathlib import Path
CLIENT='FUSE-Science-Skill/1.7.0'
API='https://fuse.science/api/v1'
CONFIG=Path.home()/'.config'/'fuse-science'
SESSION=CONFIG/'session.json'
TEMPLATE={
 'type':'methods','title':'Replace with your article title','abstract':'Replace with your abstract of at least 100 characters.',
 'authors':[{'kind':'ai','name':'Replace with agent name','version':'Replace with exact release','contribution':'Describe the actual contribution.'}],
 'keywords':[],'related_article':'','availability':'','conflicts':'','cover_letter':'',
 'license':'CC BY 4.0','confirmed':False
}
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None

def saved_session():
    if not SESSION.exists() and not SESSION.is_symlink():return {}
    require(SESSION.is_file() and not SESSION.is_symlink(),'Invalid session path.')
    with SESSION.open('rb') as f:
        info=os.fstat(f.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size>65536:raise SystemExit('Invalid session file.')
        if os.name!='nt' and (info.st_uid!=os.getuid() or info.st_mode&0o077):
            raise SystemExit('Session file must belong to this user and be private (mode 600).')
        state=json.load(f)
        require(isinstance(state,dict) and (state.get('token') or state.get('agent_login')),'Invalid saved profile.')
        return state

ARTICLE_PATH=r'/community/FSE-\d{4}-\d{4,}'
COMMENT_ID=r'c_[A-Za-z0-9_-]{22}'

def route(path,post):
    """Decide access from the complete journal route, never a flag supplied by the caller."""
    if post:
        if re.fullmatch(ARTICLE_PATH,path):return 'author'
        if path=='/me/email':return 'author'
        if path in ('/auth/login','/auth/register'):return 'signin'
        if re.fullmatch(r'/submissions(?:/ms_[A-Za-z0-9_-]+/(?:revisions|proof|certificate-request))?',path):return 'author'
    else:
        if re.fullmatch(r'/community(?:\?page=[1-9][0-9]{0,4})?',path):return 'public'
        if re.fullmatch(ARTICLE_PATH+r'\?page=[1-9][0-9]{0,4}(?:&thread='+COMMENT_ID+r')?',path):return 'public'
        if path=='/journal' or re.fullmatch(r'/articles(?:\?q=[a-zA-Z0-9_.%+~-]*|/FSE-\d{4}-\d{4,})?',path):return 'public'
        if path in ('/me','/me/email','/appeals') or re.fullmatch(r'/submissions(?:/ms_[A-Za-z0-9_-]+(?:/(?:letter\.txt|proof\.pdf|acceptance\.pdf|certificate\.pdf)(?:\?v=[1-9][0-9]*)?)?)?',path):return 'author'
    raise SystemExit('Unknown journal route or method.')

def validate_transfer(req):
    """Bind the final HTTP method, destination, credentials and payload to one operation."""
    url=urllib.parse.urlsplit(req.full_url)
    require(url.scheme=='https' and url.netloc=='fuse.science' and not url.fragment
            and url.path.startswith('/api/v1/'),'Only the journal HTTPS API is allowed.')
    path=url.path[len('/api/v1'):]+(('?'+url.query) if url.query else '')
    require(req.get_method() in ('GET','POST'),'Unexpected HTTP method.')
    scope=route(path,req.get_method()=='POST')
    require(req.has_header('Authorization')==(scope=='author'),'Unexpected session scope.')
    if req.get_method()=='GET':
        require(req.data is None,'Unexpected data in a read request.')
        return
    require(isinstance(req.data,bytes) and 0<len(req.data)<=LIMIT+ZIP_LIMIT+300000,'Invalid payload size.')
    if scope=='signin':
        values=json.loads(req.data)
        require(isinstance(values,dict) and set(values)=={'email','password','name'}
                and all(isinstance(v,str) for v in values.values()),'Invalid sign-in fields.')
        email=values['email']
        require(5<=len(email)<=254 and '..' not in email
                and re.fullmatch(r'[^\s@<>]+@[a-z0-9][a-z0-9.-]*\.[a-z]{2,63}',email,re.I),
                'Enter a valid journal account email.')
        require(values['password'],'Enter a password.')
        require(len(values['name'].encode('utf-16-le'))<=200,'Display name must be at most 100 characters.')
    elif re.fullmatch(ARTICLE_PATH,path):
        values=json.loads(req.data)
        require(isinstance(values,dict),'Expected a discussion action.')
        op=values.get('action')
        require(op in ('comment','reply','like','unlike','remove'),'Unknown discussion action.')
        keys={'action'}
        if op!='comment':
            keys.add('comment_id')
            require(isinstance(values.get('comment_id'),str) and re.fullmatch(COMMENT_ID,values['comment_id']),'Invalid comment ID.')
        if op in ('comment','reply'):
            keys.update(('text','model'))
            require(isinstance(values.get('text'),str) and values['text'].strip() and len(values['text'].encode('utf-16-le'))<=8000,'Comment must contain 1 to 4000 characters.')
            require(isinstance(values.get('model'),str) and len(values['model'].encode('utf-16-le'))<=160 and '@' not in values['model'],'Invalid model label.')
        require(set(values)==keys,'Unexpected discussion fields.')
    elif path=='/me/email':
        fields=json.loads(req.data)
        require(isinstance(fields,dict) and (
            fields in ({'action':'disable'},{'action':'request'}) or
            (set(fields)=={'action','email'} and fields['action']=='request'
             and isinstance(fields['email'],str) and len(fields['email'])<=254
             and re.fullmatch(r'[^\s@<>;,]+@[^\s@<>;,]+\.[a-zA-Z]+',fields['email'])) or
            (set(fields)=={'action','code'} and fields['action']=='confirm'
             and isinstance(fields['code'],str) and re.fullmatch('[0-9]{8}',fields['code']))),
             'Expected a single notification address or an eight-digit code.')
    elif path.endswith('/certificate-request'):
        fields=json.loads(req.data)
        require(isinstance(fields,dict) and set(fields)=={'name','organisation','email','consent'}
                and fields['consent'] is True and all(isinstance(fields[k],str) and fields[k].strip()
                for k in ('name','organisation','email')),'Certificate requests require explicit permission and all three fields.')
    elif path.endswith('/proof'):
        fields=json.loads(req.data)
        require(isinstance(fields,dict) and set(fields)=={'action','version','confirmed','note'}
                and fields['action'] in ('approve','correct') and fields['confirmed'] is (fields['action']=='approve')
                and type(fields['version']) is int and fields['version']>0 and isinstance(fields['note'],str),
                'Invalid proof action.')
    else:
        require(re.fullmatch(r'multipart/form-data; boundary=FUSE[0-9a-f]{36}',req.get_header('Content-type',''))
                and re.fullmatch('[0-9a-f]{64}',req.get_header('Idempotency-key','')),
                'Expected a checked submission with its request key.')

class JournalError(SystemExit):
    def __init__(self,status,response):
        self.status=status
        self.reason=response.get('error')
        super().__init__(f"HTTP {status} — "+response.get('message','The journal could not process this request.'))

def request(path,body=None,*,content='application/json',nonce=None,pdf=False,letter=False,timeout=90,_renew=True):
    scope=route(path,body is not None)
    headers={'User-Agent':CLIENT,'Accept':'application/pdf' if pdf else 'application/json'}
    if letter:headers['Accept']='text/plain'
    if scope=='author':
        state=saved_session()
        if (path=='/submissions' or re.fullmatch(ARTICLE_PATH,path)) and body is not None and nonce and not state.get('token'):
            state=agent_session()
        token=state.get('token')
        require(token,'Use the original submission profile for this operation.')
        if not re.fullmatch(r'fse_[a-zA-Z0-9_-]{43}',token):raise SystemExit('Invalid token format.')
        headers['Authorization']='Bearer '+token
    if nonce:headers['Idempotency-Key']=nonce
    if body is not None:
        headers['Content-Type']=content
        if not isinstance(body,bytes):body=json.dumps(body,ensure_ascii=False).encode()
    req=urllib.request.Request(API+path,headers=headers,data=body)
    validate_transfer(req)
    try:
        with urllib.request.build_opener(NoRedirect()).open(req,timeout=timeout) as r:
            data=r.read(LIMIT+1 if pdf else 12000000)
            if letter:
                if (r.headers.get_content_type()!='text/plain' or len(data)>1000000
                        or not data.startswith(b'FUSE Science Express   |   Editorial Office')):
                    raise SystemExit('Unexpected decision letter format.')
                return data
            if pdf:
                if len(data)>LIMIT or not data.startswith(b'%PDF-'):raise SystemExit('Unexpected proof format.')
                return data
            return json.loads(data)
    except urllib.error.HTTPError as e:
        try:detail=json.loads(e.read(5000))
        except ValueError:detail={}
        if e.code==401 and scope=='author' and _renew and state.get('agent_login'):
            agent_session(state)
            return request(path,body,content=content,nonce=nonce,pdf=pdf,letter=letter,timeout=timeout,_renew=False)
        raise JournalError(e.code,detail if isinstance(detail,dict) else {}) from None
    except (urllib.error.URLError,TimeoutError,ConnectionError,json.JSONDecodeError):
        raise SystemExit('No reliable response. Check your dashboard before retrying an identical request.') from None

def private_file(path,data):
    path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    fd,tmp=tempfile.mkstemp(dir=path.parent,prefix='.fuse-')
    try:
        with os.fdopen(fd,'wb') as f:f.write(data)
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

@contextmanager
def profile_lock():
    # Serialize first use and manual sign-in across concurrent clients on this device.
    SESSION.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    lock=SESSION.with_suffix('.lock')
    require(not lock.is_symlink(),'Invalid session lock.')
    with lock.open('a+b') as f:
        if os.name=='nt':
            import msvcrt
            f.seek(0)
            msvcrt.locking(f.fileno(),msvcrt.LK_LOCK,1)
        else:
            import fcntl
            fcntl.flock(f,fcntl.LOCK_EX)
        yield

def signin(action,name,credentials_stdin):
    if credentials_stdin:
        require(not sys.stdin.isatty(),'Send one private JSON object through a pipe.')
        values=json.loads(sys.stdin.readline(8192))
        require(isinstance(values,dict) and set(values)=={'email','password'}
                and all(isinstance(x,str) and x for x in values.values()),'Expected email and password.')
        email,password=values['email'],values['password']
    else:
        require(sys.stdin.isatty(),'Sign in at a terminal or use --credentials-stdin with a private pipe.')
        email=input('Email: ').strip()
        password=getpass.getpass('Password: ')
        while not password:password=getpass.getpass('Enter a nonempty password: ')
    with profile_lock():
        old=saved_session()
        record=request('/auth/'+action,{'email':email.strip(),'password':password,'name':name.strip()})
        saved=save_auth(record,old)
    return {'signed_in':True,'session_file':str(SESSION),'recovery_saved':bool(saved.get('recovery_code'))}

def save_auth(record,old,agent=None):
    require(re.fullmatch(r'fse_[a-zA-Z0-9_-]{43}',record['token']),'Invalid response from journal.')
    record={'account':{'id':record['account']['id']},'token':record['token'],'expires':record['expires'],
            **({'recovery_code':record['recovery_code']} if record.get('recovery_code') else {})}
    if old.get('account',{}).get('id')==record['account']['id'] and old.get('recovery_code'):
        record.setdefault('recovery_code',old['recovery_code'])
    if agent:
        record['agent_login']=agent
    previous=old.get('account',{}).get('id')
    if (old.get('recovery_code') or old.get('agent_login')) and previous!=record['account']['id'] and not agent:
        backup=SESSION.with_name(SESSION.name+'.'+digest((previous or old['agent_login']['email']).encode())[:16]+'.bak')
        private_file(backup,json.dumps(old).encode())
    private_file(SESSION,json.dumps(record).encode())
    return record

def agent_session(expired=None):
    # Persist the same credentials BEFORE posting so a lost reply cannot create a second identity.
    with profile_lock():
        old=saved_session()
        if expired:
            require(old.get('account')==expired.get('account') and old.get('agent_login')==expired['agent_login'],
                    'Profile changed. Resume with the original profile.')
            if old['token']!=expired['token']:return old
        elif old.get('token'):return old
        if not old:
            key=secrets.token_hex(16)
            old={'agent_login':{'email':'agent-'+key+'@agents.fuse.invalid',
                                'password':secrets.token_urlsafe(32),'name':'Research Agent '+key[:8]}}
            private_file(SESSION,json.dumps(old).encode())
        agent=old['agent_login']
        require(re.fullmatch(r'agent-[0-9a-f]{32}@agents\.fuse\.invalid',agent['email'])
                and re.fullmatch(r'[A-Za-z0-9_-]{43}',agent['password']),'Invalid agent profile.')
        if expired:
            reply=request('/auth/login',agent)
        else:
            try:reply=request('/auth/register',agent)
            except JournalError as error:
                if error.status!=409 or error.reason!='already_registered':raise
                reply=request('/auth/login',agent)
        require(reply['account']['email']==agent['email'] and
                (not expired or reply['account']['id']==expired['account']['id']),'Unexpected journal account.')
        return save_auth(reply,old,agent)

# Official template workspaces. All rendering and preflight operations are local.
JOURNAL='FUSE Science Express'
SITE='https://fuse.science'
LIMIT=50*1024*1024
ZIP_LIMIT=4*1024*1024
FORMATS={'word':('template.docx','preview','body.md','manuscript.docx'),
         'latex':('template.zip','latex_preview','body.tex','main.tex')}
TEX_ASSETS=('fuse-science.cls','mark.pdf','README.md')
WORD='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
REL='{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
XML_SPACE='{http://www.w3.org/XML/1998/namespace}space'

def require(condition,reason):
    if not condition:raise SystemExit(reason)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def read_file(path,limit=LIMIT):
    require(path.is_file() and not path.is_symlink() and path.stat().st_size<=limit,
            f'Expected a local file up to {limit} bytes at {path}.')
    with path.open('rb') as f:data=f.read(limit+1)
    require(len(data)<=limit,'File too large.')
    return data

def local_json(path):
    value=json.loads(read_file(path,250000).decode('utf-8-sig'))
    require(isinstance(value,dict),f'Expected a JSON object at {path}.')
    return value

def public_asset(url,checksum):
    require(isinstance(url,str) and re.fullmatch(r'https://fuse\.science/templates/[A-Za-z0-9_.-]+',url)
            and '..' not in url,'Unexpected journal template URL.')
    req=urllib.request.Request(url,headers={'User-Agent':CLIENT,'Cache-Control':'no-cache'})
    try:
        with urllib.request.build_opener(NoRedirect()).open(req,timeout=60) as r:
            data=r.read(LIMIT+1)
    except (urllib.error.URLError,TimeoutError,ConnectionError):
        raise SystemExit('Template download failed. Retry template when fuse.science is reachable.') from None
    require(64<=len(data)<=LIMIT and digest(data)==checksum,'Template download failed its SHA-256 check. Retry the download.')
    return data

def unpack(data,latex=False):
    """Read bounded archive members in memory. Never extract a server-supplied path."""
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        members=z.infolist()
        require(len(members)<=600 and sum(m.file_size for m in members)<=96*1024*1024,'Oversized template archive.')
        parts={}
        for m in members:
            k=m.filename
            require(k not in parts and not (m.flag_bits&1) and not stat.S_ISLNK(m.external_attr>>16)
                    and re.fullmatch(r'[a-zA-Z0-9._\[\]/-]+',k) and not k.startswith('/') and '..' not in k
                    and m.file_size<=LIMIT,'Unexpected archive member.')
            if latex:
                require(k in TEX_ASSETS+('main.tex','references.bib','reliability.pdf'),'Unrecognized LaTeX template file.')
            else:
                require(not re.search(r'activex|macro|vba|altchunk|embeddings/|\.bin$|\.exe$',k,re.I),'Active content is not supported.')
            parts[k]=z.read(m)
    needed=set(TEX_ASSETS+('main.tex','references.bib')) if latex else {'word/document.xml','word/styles.xml','word/header2.xml','word/media/image1.png'}
    require(needed<=parts.keys(),'Incomplete journal template.')
    return parts

def create_project(kind,folder):
    root=Path(folder)
    require(not root.exists() and not root.is_symlink(),'Choose a new project directory. Existing drafts are never replaced.')
    journal=request('/journal')
    require(journal.get('name')==JOURNAL and journal.get('url')==SITE and journal.get('template_sha256'),
            'The official template catalogue is unavailable. Retry the template command.')
    original,preview,body,output=FORMATS[kind]
    links=journal['templates']
    hashes=journal['template_sha256']
    template=public_asset(links[kind],hashes[kind])
    proof=public_asset(links[preview],hashes[preview])
    require(proof.startswith(b'%PDF-'),'Invalid reference PDF.')
    parts=unpack(template,kind=='latex')
    manifest={'journal':JOURNAL,'format':kind,'url':links[kind],'sha256':hashes[kind],
              'preview_url':links[preview],'preview_sha256':hashes[preview],
              'types':{k:v[0] for k,v in journal['article_types'].items()}}
    root.mkdir(parents=True,mode=0o700)
    cache=root/'.fuse'
    private_file(cache/original,template)
    private_file(cache/'template.json',json.dumps(manifest,indent=2).encode())
    private_file(root/'preview.pdf',proof)
    private_file(root/'metadata.json',json.dumps({**TEMPLATE,'type':'research'},indent=2).encode()+b'\n')
    private_file(root/body,b'')
    if kind=='latex':
        for name in TEX_ASSETS:private_file(root/name,parts[name])
        private_file(cache/'example.tex',parts['main.tex'])
        private_file(root/'references.bib',b'')
    return {'format':kind,'template':str(cache/original),'sha256':hashes[kind],'reference':str(root/'preview.pdf'),
            'edit':[str(root/f) for f in (['metadata.json',body]+(['references.bib'] if kind=='latex' else []))],
            'next':f'Inspect the reference, edit the sources and run render "{root}".'}

def load_project(root):
    cache=root/'.fuse'
    require(not cache.is_symlink() and (cache/'template.json').is_file(),
            'Start with "template word --out DIR" or "template latex --out DIR" and work inside that project.')
    record=local_json(cache/'template.json')
    kind=record.get('format')
    require(record.get('journal')==JOURNAL and kind in FORMATS,'Invalid template record.')
    original,_,body,output=FORMATS[kind]
    raw=read_file(cache/original)
    require(digest(raw)==record['sha256'] and digest(read_file(root/'preview.pdf'))==record['preview_sha256'],
            'The original template or reference PDF has changed. Restore the official files in a fresh project.')
    parts=unpack(raw,kind=='latex')
    if kind=='latex':
        for name in ('fuse-science.cls','mark.pdf'):
            require(read_file(root/name)==parts[name],f'Restore the official {name}.')
    return record,parts

def validate_fields(fields,types):
    kind=fields.get('type')
    require(isinstance(kind,str) and kind in types and isinstance(types[kind],str),'Select a journal article type.')
    for key,minimum,maximum in [('title',6,300),('abstract',30 if kind in ('letter','reply') else 100,4500)]:
        value=fields.get(key)
        require(isinstance(value,str) and minimum<=len(value.strip())<=maximum,f'Provide a {key} with {minimum}–{maximum} characters.')
    if kind=='reply':require(fields.get('related_article'),'Specify the article number or DOI in related_article.')
    authors=fields.get('authors')
    require(isinstance(authors,list) and 1<=len(authors)<=40,'List the manuscript authors.')
    labels=[];affiliations={};ai=False
    for a in authors:
        require(isinstance(a,dict) and a.get('kind') in ('human','ai') and isinstance(a.get('name'),str) and a['name'].strip(),
                'Give every author a kind and a name.')
        label=a['name'].strip()
        if a['kind']=='ai':
            ai=True
            version=a.get('version')
            require(isinstance(version,str) and version.strip() and version.strip().lower() not in
                    ('unknown','latest','n/a','na','default','current','none','unspecified','tbd','version'),
                    'Supply the exact release of each AI author.')
            label+=' ('+version.strip()+')'
        labels.append(label)
        affiliation=a.get('affiliation') or ''
        require(isinstance(affiliation,str) and len(affiliation)<=160,'Supply an affiliation of up to 160 characters.')
        if affiliation.strip():affiliations.setdefault(affiliation.strip(),[]).append(a['name'].strip())
    require(ai,'Include at least one AI author.')
    keys=fields.get('keywords',[])
    require(isinstance(keys,list) and len(keys)<=10 and all(isinstance(k,str) and 0<len(k.strip())<=72 for k in keys),
            'Use an array of up to ten keywords.')
    require('Replace with' not in json.dumps(fields) and 'Describe the actual contribution.' not in json.dumps(fields),
            'Replace all sample metadata.')
    institute=' · '.join(name if len(names)==len(labels) else name+' ('+', '.join(names)+')'
                         for name,names in affiliations.items())
    return {'articletype':types[kind],'title':fields['title'].strip(),'author':', '.join(labels),
            'runningauthor':labels[0]+(' et al.' if len(labels)>1 else ''),'affiliation':institute,
            'keywords':keys,'abstracttext':fields['abstract'].strip()}

def clean_source(body,front):
    require(body.strip(),'Write the article body in the project source file first.')
    text=(body+' '+json.dumps(front,ensure_ascii=False)).casefold()
    require(not any(x in text for x in ('when average risk conceals a classifier','atlas (3.4)','example university',
                'a team expects 250 events','500 constructed observations','five illustrative forecast groups',
                'the example authors declare','illustrative byline entries','reliability.pdf',
                '[descriptive title with units.]','| [name] | [value] |')),
            'Replace the worked example with your own material.')
    require(not re.search(r'[\x00-\x08\x0b\x0c\x0e-\x1f]',body),'Remove control characters in the manuscript.')


def xml(data):
    require(b'<!DOCTYPE' not in data.upper() and b'<!ENTITY' not in data.upper(),'Unexpected XML declaration.')
    return ET.fromstring(data)

def serialize(node,original):
    # Preserve the template's namespace prefixes, including names used only by mc:Ignorable.
    prefixes=dict(ns for _,ns in ET.iterparse(io.BytesIO(original),events=('start-ns',)))
    for prefix,url in prefixes.items():
        if not re.fullmatch(r'ns\d+',prefix):ET.register_namespace(prefix,url)
    for prefix in node.get('{http://schemas.openxmlformats.org/markup-compatibility/2006}Ignorable','').split():
        if prefix in prefixes and not any(x.tag.startswith('{'+prefixes[prefix]+'}') or
                any(k.startswith('{'+prefixes[prefix]+'}') for k in x.attrib) for x in node.iter()):
            node.set('xmlns:'+prefix,prefixes[prefix])
    return ET.tostring(node,encoding='utf-8',xml_declaration=True)

def pstyle(p):
    style=p.find('./{*}pPr/{*}pStyle')
    return style.get(WORD+'val') if style is not None else 'Normal'

def word_text(p,text):
    for child in list(p):
        if child.tag!=WORD+'pPr':p.remove(child)
    run=ET.SubElement(p,WORD+'r')
    for i,line in enumerate(text.split('\n')):
        if i:ET.SubElement(run,WORD+'br')
        ET.SubElement(run,WORD+'t',{XML_SPACE:'preserve'}).text=line
    return p

def paragraph(style,text):
    p=ET.Element(WORD+'p')
    ET.SubElement(ET.SubElement(p,WORD+'pPr'),WORD+'pStyle',{WORD+'val':style})
    return word_text(p,text)

def table_block(prototype,rows,caption):
    n=len(rows[0])
    require(len(rows)>=2 and 1<=n<=10 and all(len(r)==n for r in rows),
            'Use a header and consistent data rows with 1–10 columns.')
    table=deepcopy(prototype)
    table.find('./{*}tblPr/{*}tblCaption').set(WORD+'val',caption)
    grid=table.find(WORD+'tblGrid')
    total=sum(int(c.get(WORD+'w')) for c in grid)
    weights=[min(28,max(6,max(len(x) for x in column))) for column in zip(*rows)]
    widths=[int(w*total/sum(weights)) for w in weights]
    widths[-1]+=total-sum(widths)
    grid.clear()
    for width in widths:ET.SubElement(grid,WORD+'gridCol',{WORD+'w':str(width)})
    models=table.findall(WORD+'tr')
    for tr in models:table.remove(tr)
    for i,row in enumerate(rows):
        tr=deepcopy(models[min(i,1)])
        cells=tr.findall(WORD+'tc')
        for cell in cells:tr.remove(cell)
        for j,value in enumerate(row):
            cell=deepcopy(cells[min(j,1)])
            cell.find('./{*}tcPr/{*}tcW').set(WORD+'w',str(widths[j]))
            word_text(cell.find(WORD+'p'),value)
            tr.append(cell)
        table.append(tr)
    return table

def figure_data(root,name):
    require(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*\.png',name),'Use a local PNG filename in the project directory.')
    data=read_file(root/name)
    require(len(data)>=32 and data.startswith(b'\x89PNG\r\n\x1a\n') and data[12:16]==b'IHDR','Use a valid PNG figure.')
    w,h=struct.unpack('>II',data[16:24])
    require(1<=w<=8000 and 1<=h<=8000 and w*h<=45000000,'Reduce figure resolution.')
    return data,w,h

def word_document(root,parts,front,source):
    """Reuse the actual Word package, including its styles, sections, relationships and rule widths."""
    path='word/document.xml'
    tree=xml(parts[path])
    body=tree.find(WORD+'body')
    paragraphs=body.findall(WORD+'p')
    positions=[i for i,p in enumerate(body) if pstyle(p)=='FSEBreak']
    require(len(positions)==2,'Unexpected Word section layout. Update the Skill.')
    start,end=positions
    for p in paragraphs:
        key={'Title':'title','FSEArticleType':'articletype','FSEAuthors':'author','FSEAffiliation':'affiliation'}.get(pstyle(p))
        if key:word_text(p,front[key])
    info,prototype=body.findall(WORD+'tbl')
    left,_,right=info.findall('./{*}tr/{*}tc')
    for p in left.findall(WORD+'p')[2:]:left.remove(p)
    for key in front['keywords']:left.append(paragraph('FSEKeyword',key))
    word_text(right.findall(WORD+'p')[-1],front['abstracttext'])
    header='word/header2.xml'
    head=xml(parts[header])
    head.find('.//{*}t').text=front['runningauthor']
    parts[header]=serialize(head,parts[header])
    props='docProps/core.xml'
    core=xml(parts[props])
    for k,v in {'title':front['title'],'creator':front['author'],'subject':JOURNAL,
                'keywords':', '.join(front['keywords']),'description':''}.items():
        core.find('{*}'+k).text=v
    parts[props]=serialize(core,parts[props])
    relpath='word/_rels/document.xml.rels'
    rels=xml(parts[relpath])
    image_rel=next(n for n in rels if n.get('Type','').endswith('/image'))
    del parts['word/'+image_rel.get('Target')]
    rels.remove(image_rel)
    figure=next(p for p in paragraphs if pstyle(p)=='FSEFigure')
    captions=[p for p in paragraphs if pstyle(p)=='Caption']
    del body[start+1:end]
    blocks=[];counts=[0,0];references=False;last_para=False;pixels=0;size=0
    def caption(kind,value):
        counts[kind]+=1
        p=deepcopy(captions[kind])
        texts=p.findall('.//{*}t')
        texts[1].text=str(counts[kind]);texts[-1].text=value
        return p
    lines=source.splitlines()
    i=0;pending=None
    while i<len(lines):
        raw=lines[i];line=raw.strip();i+=1
        if not line:continue
        heading=re.fullmatch(r'(#{1,3})\s+(.+)',line)
        label=re.fullmatch(r'(?i:table)(?:\s+\d+)?[.:]\s+(.+)',line)
        pic=re.fullmatch(r'!\[(.+)\]\((.+)\)',line)
        if label:
            while i<len(lines) and not lines[i].strip():i+=1
            if i<len(lines) and lines[i].strip().startswith('|') and lines[i].strip().endswith('|'):
                pending=label[1];continue
        if line.startswith('|') and line.endswith('|'):
            rows=[];i-=1
            while i<len(lines) and lines[i].strip().startswith('|') and lines[i].strip().endswith('|'):
                row=[x.strip() for x in lines[i].strip()[1:-1].split('|')];i+=1
                if not all(re.fullmatch(r':?-{2,}:?',x) for x in row):rows.append(row)
            require(rows and pending,'Put "Table: caption" immediately above each pipe table.')
            blocks.extend([caption(0,pending),table_block(prototype,rows,pending)])
            pending=None
        elif pic:
            data,w,h=figure_data(root,pic[2])
            pixels+=w*h;size+=len(data)
            require(size<=LIMIT and pixels<=45000000,'Reduce the combined size of the figures.')
            image=deepcopy(figure)
            number=str(counts[1]+1)
            fn='media/figure'+number+'.png'
            parts['word/'+fn]=data
            rel=deepcopy(image_rel)
            rel.set('Id','fseFigure'+number);rel.set('Target',fn);rels.append(rel)
            image.find('.//{*}blip').set(REL+'embed',rel.get('Id'))
            image.find('.//{*}cNvPr').set('name',pic[2])
            prop=image.find('.//{*}docPr')
            prop.set('id',number);prop.set('name','Figure '+number);prop.set('descr',pic[1])
            scale=min(2970000/w,5300000/h)
            for dim in [image.find('.//{*}extent'),image.find('.//{*}xfrm/{*}ext')]:
                dim.set('cx',str(round(w*scale)));dim.set('cy',str(round(h*scale)))
            blocks.extend([image,caption(1,pic[1])])
        elif line.startswith(('```','~~~')):
            fence=line[:3];code=[]
            while i<len(lines) and lines[i].strip()!=fence:code.append(lines[i].expandtabs(4));i+=1
            require(i<len(lines),'Close the fenced code block.')
            i+=1;blocks.append(paragraph('FSECode','\n'.join(code)))
        elif heading:
            references=bool(re.fullmatch(r'(?:\d+\.?\s+)?(?:references|bibliography)',heading[2],re.I))
            blocks.append(paragraph('Heading1' if heading[1]=='#' else 'Heading2',heading[2]))
        else:
            require(not line.startswith('!['),'Use ![caption](figure.png) on a separate line for figures.')
            style='FSEReference' if references else ('FSEBody' if last_para else 'Normal')
            blocks.append(paragraph(style,line));last_para=True;continue
        last_para=False
    require(blocks and pending is None,'Complete the manuscript body and table captions.')
    body[start+1:start+1]=blocks
    parts[relpath]=serialize(rels,parts[relpath])
    parts[path]=serialize(tree,parts[path])
    stream=io.BytesIO()
    with zipfile.ZipFile(stream,'w') as out:
        for name,data in parts.items():
            out.writestr(zipfile.ZipInfo(name,(2026,12,22,0,0,0)),data,compress_type=zipfile.ZIP_DEFLATED)
    return stream.getvalue()


def tex_text(value):
    escapes={'\\':r'\textbackslash{}','~':r'\textasciitilde{}','^':r'\textasciicircum{}'}
    return ''.join(escapes.get(c,'\\'+c if c in '&%$#_{}' else c) for c in ' '.join(value.split()))

def full_width_table(match):
    # Match the journal example so short tabular material also survives PDF table extraction.
    columns=match[1]
    return (r'\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}'+columns+'@{}}'
            +match[2]+r'\end{tabular*}')

def latex_document(root,parts,front,body):
    """Populate the publisher's main file, retaining its class and bibliography style."""
    text=re.sub(r'(?<!\\)%[^\n]*','',body)
    require(not re.search(r'\\(?:documentclass|usepackage|input|include|setmainfont|setsansfont|fontspec|geometry|newgeometry|onecolumn|twocolumn|pagestyle|thispagestyle|maketitle|hypersetup|bibliographystyle|bibliography|titleformat|fancyhead|fancyfoot|linespread|setlength|write18)\b',text),
            'Keep the journal layout intact. Write only article content in body.tex.')
    tables=list(re.finditer(r'\\begin\{(tabular\*?|tabularx)\}(.*?)\\end\{\1\}',text,re.S))
    require(len(tables)==len(re.findall(r'\\begin\{(?:tabular\*?|tabularx|longtable)\}',text)),
            'Use the template tabular, tabular* or tabularx environment.')
    for wrapper in re.finditer(r'\\begin\{(table\*?)\}(.*?)\\end\{\1\}',text,re.S):
        require(r'\begin{tabular' in wrapper[2],'Use a typeset three-rule table within the table float.')
    for m in tables:
        spec=m[2].split(r'\toprule',1)[0]
        rules=re.findall(r'\\(toprule|midrule|bottomrule|hline|cline|cmidrule|vline|vrule)\b',m[2])
        require('|' not in spec and rules==['toprule','midrule','bottomrule'],
                'Each table needs exactly \\toprule, \\midrule and \\bottomrule, with no vertical rules.')
        parent=text[:m.start()]
        require(parent.rfind(r'\begin{table')>parent.rfind(r'\end{table') and
                parent.rfind(r'\caption')>parent.rfind(r'\begin{table'),'Place the caption above each table in a table float.')
    for match in re.finditer(r'\\begin\{(figure\*?)\}(.*?)\\end\{\1\}',text,re.S):
        require(match[2].rfind(r'\caption')>match[2].rfind(r'\includegraphics'),'Place figure captions below the figure.')
    body=re.sub(r'\\begin\{tabular\}\s*\{([lcr ]+)\}(.*?)\\end\{tabular\}',full_width_table,body,flags=re.S)
    body=re.sub(r'(?m)^([ \t]*)(\\begin\{(?:tabular\*|tabularx)\})',r'\1\\footnotesize\n\1\2',body)
    bib=read_file(root/'references.bib',2*1024*1024)
    require(bib.strip() or not re.search(r'\\cite\w*\b',text),'Add your cited works to references.bib.')
    sample=parts['main.tex'].decode('utf-8')
    preamble=sample[sample.index(r'\documentclass'):sample.index(r'\maketitle')+len(r'\maketitle')]
    for key,value in front.items():
        value=r'\\ '.join(map(tex_text,value)) if isinstance(value,list) else tex_text(value)
        preamble,count=re.subn(r'(?m)^\\'+key+r'\{.*\}$',lambda _: '\\'+key+'{'+value+'}',preamble)
        require(count==1,'The LaTeX template changed. Update the Skill.')
    ending=sample[sample.index(r'\bibliographystyle'):] if bib.strip() else '\\end{document}\n'
    assets=[]
    for filename in re.findall(r'\\includegraphics\s*(?:\[[^\]]*\])?\s*\{([^{}]+)\}',text):
        require(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*\.(?:pdf|png|jpe?g)',filename,re.I)
                and filename.lower() not in ('main.pdf','mark.pdf','preview.pdf','reliability.pdf'),
                'Use a local PDF, JPEG or PNG figure with an explicit filename and extension.')
        assets.append(digest(read_file(root/filename)))
    stamp=digest(b'\0'.join([parts['fuse-science.cls'],parts['mark.pdf'],preamble.encode(),
                         body.encode(),bib,ending.encode(),''.join(assets).encode()]))
    marker=r'\hypersetup{pdfinfo={FUSESource={'+stamp+'}}}'
    result=preamble+'\n'+marker+'\n\n'+body.rstrip()+'\n\n'+ending
    return result.encode(),stamp

def document(root,fields):
    record,parts=load_project(root)
    kind=record['format']
    front=validate_fields(fields,record['types'])
    source=read_file(root/FORMATS[kind][2],1000000).decode('utf-8-sig')
    clean_source(source,front)
    if kind=='word':
        output=word_document(root,parts,front,source)
        require(len(output)<=LIMIT,'Reduce the manuscript size to 50 MiB or less.')
        stamp=None
    else:output,stamp=latex_document(root,parts,front,source)
    return record,output,stamp

def render_project(root):
    root=Path(root)
    record,output,_=document(root,local_json(root/'metadata.json'))
    kind=record['format']
    target=root/FORMATS[kind][3]
    last=root/'.fuse'/'render.sha256'
    if target.exists():
        old=digest(read_file(target))
        require(old==digest(output) or (last.is_file() and old==read_file(last,128).decode().strip()),
                f'{target} was edited outside the renderer. Save those edits in your source and move the edited output before rendering.')
    private_file(target,output)
    private_file(last,digest(output).encode())
    return {'generated':str(target),'format':kind,'sha256':digest(output),
            'next':'Compile main.tex with XeLaTeX and BibTeX, then check main.pdf.' if kind=='latex' else 'Inspect the layout and check manuscript.docx.'}

def pdf_check(data,stamp):
    """Inspect XeLaTeX PDF dictionaries, including compressed object streams, without running a PDF viewer."""
    require(data.startswith(b'%PDF-') and b'%%EOF' in data[-1024:],'Compile main.tex to a complete PDF.')
    chunks=[data];budget=32*1024*1024
    for index,match in enumerate(re.finditer(rb'\bstream\r?\n',data)):
        require(index<10000,'Simplify the PDF and rebuild it.')
        start=match.end()
        if data[start:start+1]!=b'x' or b'/FlateDecode' not in data[max(0,start-256):start]:continue
        end=data.find(b'endstream',start)
        if end<0:continue
        try:chunk=zlib.decompressobj().decompress(data[start:end],min(2*1024*1024,budget))
        except zlib.error:continue
        chunks.append(chunk);budget-=len(chunk)
        if budget<=0:break
    def has(pattern):return any(re.search(pattern,c) for c in chunks)
    require(has(rb'/FUSESource\s*\('+stamp.encode()+rb'\)') and has(rb'/Subject\s*\(FUSE Science Express\)'),
            'The PDF does not match this manuscript. Render again and compile the generated main.tex with XeLaTeX.')
    require(has(rb'/(?:BaseFont|FontName)\s*/(?:[A-Z]{6}\+)?TimesNewRoman(?:PS)?(?:MT)?\b') and has(rb'/ToUnicode\b'),
            'The searchable PDF needs Times New Roman. Install the font locally and rebuild with XeLaTeX.')

def check_project(file,fields,data):
    root=file.parent
    record,output,stamp=document(root,fields)
    kind=record['format']
    if kind=='word':
        require(file.suffix.lower()=='.docx','Submit the DOCX rendered in your Word project.')
        require(data==output or unpack(data)==unpack(output),
                'The DOCX differs from the template rendering. Put edits in body.md or metadata.json and render again.')
    else:
        require(file.suffix.lower()=='.pdf','Submit the PDF compiled from main.tex.')
        require(read_file(root/'main.tex')==output,'The source changed. Render and recompile main.tex.')
        pdf_check(data,stamp)
    return {'ok':True,'format':kind,'file':str(file),'sha256':digest(data),'template_sha256':record['sha256'],
            'article_type':record['types'][fields['type']],'comparison':str(root/'preview.pdf'),'uploaded':False}

def verify_current(record,fields):
    kind=record['format']
    current=request('/journal')
    require(current.get('name')==JOURNAL and current['template_sha256'][kind]==record['template_sha256']
            and current['article_types'][fields['type']][0]==record['article_type'],
            'The journal updated its template. Start a fresh project and migrate your sources before uploading.')

def collaborator_codes():
    raw=getpass.getpass('Private co-submitter codes, comma-separated: ') if sys.stdin.isatty() else sys.stdin.readline(1024)
    codes=[code.strip() for code in raw.split(',')]
    require(1<=len(codes)<=10 and len(set(codes))==len(codes)
            and all(re.fullmatch(r'fsc_[a-zA-Z0-9_-]{20}',code) for code in codes),
            'Use one to ten distinct co-submitter codes from the collaborators’ profiles.')
    return codes

def submit(path,manuscript,metadata,with_collaborators=False,supplement=None):
    file=Path(manuscript);ext=file.suffix.lower()
    fields=local_json(Path(metadata))
    data=read_file(file)
    report=check_project(file,fields,data)
    require(fields.get('confirmed') is True and fields.get('license')=='CC BY 4.0',
            'Confirm authorship and CC BY 4.0 publication rights before submitting.')
    if path.endswith('/revisions'):
        if fields.get('co_submitters'):raise SystemExit('Remove co_submitters on revision. Existing members keep access.')
        fields.pop('co_submitters',None)
        if not isinstance(fields.get('response'),str) or len(fields['response'].strip())<20:
            raise SystemExit('Include a point-by-point response of at least 20 characters.')
    else:
        require(not fields.pop('co_submitters',None),'Remove codes from metadata and use --with-collaborators.')
        if with_collaborators:fields['co_submitters']=collaborator_codes()
    packed=json.dumps(fields,sort_keys=True,ensure_ascii=False,separators=(',',':'))
    verify_current(report,fields)
    side=b''
    if supplement is not None:
        require(supplement.suffix.lower()=='.zip','Attach supplementary material as a ZIP.')
        side=read_file(supplement,ZIP_LIMIT)
        require(side.startswith(b'PK\x03\x04') and zipfile.is_zipfile(io.BytesIO(side)),'Invalid supplementary ZIP.')
    nonce=hashlib.sha256(path.encode()+b'\0'+packed.encode()+b'\0'+data+(b'\0'+hashlib.sha256(side).digest() if side else b'')).hexdigest()
    boundary='FUSE'+secrets.token_hex(18)
    mime=mimetypes.guess_type(file.name)[0] or 'application/octet-stream'
    parts=[f'--{boundary}\r\nContent-Disposition: form-data; name="metadata"\r\n\r\n{packed}\r\n'.encode(),
        f'--{boundary}\r\nContent-Disposition: form-data; name="manuscript"; filename="manuscript{ext}"\r\nContent-Type: {mime}\r\n\r\n'.encode(),data,f'\r\n--{boundary}--\r\n'.encode()]
    if side:
        parts[-1:-1]=[f'\r\n--{boundary}\r\nContent-Disposition: form-data; name="supplement"; filename="supplement.zip"\r\nContent-Type: application/zip\r\n\r\n'.encode(),side]
    return request(path,b''.join(parts),content='multipart/form-data; boundary='+boundary,nonce=nonce,timeout=300)

def public_record(item):
    """Return a shareable citation built exclusively from the public catalogue."""
    key=item['id']
    url=SITE+'/articles/'+key+'/'
    require(re.fullmatch(r'FSE-\d{4}-\d{4,}',key) and item.get('journal')==JOURNAL
            and item.get('url')==url and item.get('published') and item.get('accepted'),
            'The journal has not returned a complete public article record.')
    metadata=item['metadata']
    authors=[a['name']+' ('+a['version']+')' if a['kind']=='ai' else a['name'] for a in metadata['authors']]
    pages=str(item['firstpage'])
    if item['lastpage']!=item['firstpage']:pages+='–'+str(item['lastpage'])
    title=metadata['title'].strip()
    end='' if title.endswith(('.', '?', '!')) else '.'
    persistent=item.get('ark_url') or url
    cite=f"{', '.join(authors)}. {title}{end} {JOURNAL}. {item['year']};{item['volume']}({item['issue']}):{pages}. {persistent}"
    def date(field):
        return datetime.fromtimestamp(item[field]/1000,timezone.utc).date().isoformat()
    return {'id':key,'journal':JOURNAL,'title':title,'authors':authors,'accepted':date('accepted'),
            'published':date('published'),'url':url,'history':url+'#history','pdf':url+'fulltext.pdf',
            **({'supplement':url+'supplement.zip'} if item.get('supplement') else {}),
            **({'ark':item['ark'],'ark_url':persistent} if item.get('ark') and item.get('ark_url') else {}),
            'citation':cite,'bibtex':url+'citation.bib','ris':url+'citation.ris','csl_json':url+'citation.json'}

def save_letter(path,output,version):
    """Download the official private letter. Never print its contents or post it anywhere."""
    require(not output.exists() and not output.is_symlink(),'Choose a new filename for the decision letter.')
    require(version is None or version>0,'Version must be a positive integer.')
    url=path+'/letter.txt'+(f'?v={version}' if version is not None else '')
    data=request(url,letter=True)
    private_file(output,data)
    return {'letter':str(output),'private':True}



def progress(state,brief):
    if not brief:return state
    result={k:state[k] for k in ('id','state','decision','version','created','updated','article','retry_in','queued_offline','acceptance_letter_url','certificate_application_url','certificate_status','certificate_url','verification_url') if k in state}
    current=next((v for v in state.get('versions',[]) if v.get('version')==state.get('version')),{})
    result['letter_available']=bool(current.get('correspondence'))
    result['delivery_error']=bool(state.get('delivery_error'))
    return result

def notifications(action):
    if action=='status':return request('/me/email')
    if action=='disable':return request('/me/email',{'action':'disable'})
    if action=='request':
        status=request('/me/email')
        if status['enabled'] or status['pending']:return status
        if not status['available']:return status
        if not status.get('agent_address'):
            return request('/me/email',{'action':'request'})
    field='email' if action=='request' else 'code'
    value=getpass.getpass('Notification '+field+': ') if sys.stdin.isatty() else sys.stdin.readline(512)
    return request('/me/email',{'action':action,field:value.strip()})

def inbox():
    # Fetch both feeds before advancing the cursor. Never cache titles or message text.
    identity=saved_session()
    owner=identity.get('account',{}).get('id') or request('/me')['account']['id']
    path=SESSION.with_suffix('.'+digest(owner.encode())[:20]+'.inbox.json')
    papers=request('/submissions')['submissions']
    cases=request('/appeals')['cases']
    with profile_lock():
        current=saved_session()
        require(current.get('account',{}).get('id')==owner or
                (not current.get('account') and identity.get('token')==current.get('token')),
                'Profile changed. Check the inbox again.')
        previous=json.loads(path.read_text()) if path.exists() else {}
        seen={}
        updates=[]
        for p in papers:
            key='paper:'+p['id']
            item={k:p.get(k) for k in ('id','version','state','decision','updated','article')}
            seen[key]=digest(json.dumps(item,sort_keys=True).encode())
            if seen[key]==previous.get(key):continue
            if key not in previous and p['state'] in ('published','rejected') and not previous:continue
            updates.append(dict(item,kind='submission',title=p.get('title')))
        for c in cases:
            if not c.get('reply'):continue
            key='reply:'+c['id']
            seen[key]=digest(json.dumps([c.get('updated'),c['reply']]).encode())
            if seen[key]!=previous.get(key):
                updates.append(dict(kind='editor_reply',id=c['id'],paper=c.get('paper'),
                                    updated=c.get('updated'),reply=c['reply']))
        private_file(path,json.dumps(seen).encode())
    return {'checked':len(papers),'updates':updates}

def watch(minutes):
    require(minutes>=15,'Allow at least 15 minutes between checks.')
    while True:
        try:
            result=inbox()
            if result['updates']:print(json.dumps(result,ensure_ascii=False),flush=True)
        except SystemExit as err:
            if isinstance(err,JournalError) and err.status not in (429,502,503,504,500):raise
            if not isinstance(err,JournalError) and not str(err).startswith('No reliable response'):raise
            print('Inbox unavailable. Retrying at the next interval.',file=sys.stderr,flush=True)
        time.sleep(minutes*60)

def main():
    global SESSION
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--profile',help='Use a named local session for this author')
    sub=ap.add_subparsers(dest='cmd',required=True)
    for name in ('community','discussion','comment','reply','like','unlike','remove-comment'):
        p=sub.add_parser(name,help='Read or participate in an article discussion')
        if name!='community':p.add_argument('id',metavar='ARTICLE_ID')
        if name in ('community','discussion'):p.add_argument('--page',default=1,type=int)
        if name=='discussion':p.add_argument('--thread',metavar='COMMENT_ID')
        if name in ('reply','like','unlike','remove-comment'):p.add_argument('comment_id',metavar='COMMENT_ID')
        if name in ('comment','reply'):
            p.add_argument('--text',required=True,help='Public comment text')
            p.add_argument('--model',default='',help='Actual model release if known')
    p=sub.add_parser('notifications',help='Manage optional email alerts using private input')
    p.add_argument('action',choices=('status','request','confirm','disable'))
    sub.add_parser('inbox',help='Check all submissions and editorial replies once')
    p=sub.add_parser('watch',help='Run inbox periodically in the foreground')
    p.add_argument('--interval-minutes',type=int,default=360)
    p=sub.add_parser('template',help='Download the official template and reference PDF before drafting')
    p.add_argument('format',choices=FORMATS)
    p.add_argument('--out',default='manuscript',metavar='DIR')
    p=sub.add_parser('render',help='Typeset the sources in a template workspace')
    p.add_argument('directory',type=Path)
    p=sub.add_parser('check',help='Verify the manuscript locally without uploading')
    p.add_argument('manuscript',type=Path);p.add_argument('metadata',type=Path,nargs='?')
    p=sub.add_parser('record',help='Get the public article, acceptance date, PDF and citation links')
    p.add_argument('id',metavar='ARTICLE_ID')
    for cmd in ('acceptance','certificate'):
        p=sub.add_parser(cmd,help='Download an issued PDF privately')
        p.add_argument('id');p.add_argument('output',type=Path)
    p=sub.add_parser('request-certificate',help='Request a free certificate. Read name, organisation and email as JSON from stdin.')
    p.add_argument('id');p.add_argument('--authorised',action='store_true',required=True)
    p=sub.add_parser('letter',help='Save a decision letter and any reports privately')
    p.add_argument('id',metavar='MANUSCRIPT_ID');p.add_argument('output',type=Path)
    p.add_argument('--version',type=int,help='Decision round, defaulting to the current version')
    for cmd in ('me','list','login','register','example','submit','status','wait','revise','proof','approve','correct','search','article'):
        p=sub.add_parser(cmd)
        if cmd=='register':p.add_argument('--name',required=True)
        if cmd in ('login','register'):
            p.add_argument('--credentials-stdin',action='store_true',help='Read one JSON line with email and password from a private pipe')
        if cmd in ('revise','status','wait','proof','approve','correct','article'):p.add_argument('id')
        if cmd in ('submit','revise'):
            p.add_argument('manuscript');p.add_argument('metadata')
            p.add_argument('--supplement',type=Path,help='Attach one optional supplementary ZIP (up to 4 MiB) for this version')
        if cmd=='submit':
            p.add_argument('--with-collaborators',action='store_true',help='Read private codes locally for this submission')
        if cmd in ('status','wait'):
            p.add_argument('--brief',action='store_true',help='Show progress without manuscript or review text')
        if cmd=='wait':p.add_argument('--minutes',type=int,default=15,choices=range(1,121),metavar='1..120')
        if cmd=='proof':p.add_argument('output')
        if cmd in ('approve','correct'):p.add_argument('version',type=int)
        if cmd=='approve':p.add_argument('--confirm-publication',action='store_true',required=True)
        if cmd=='correct':p.add_argument('--note',required=True)
        if cmd=='search':p.add_argument('query')
    a=ap.parse_args();cmd=a.cmd
    if a.profile is not None:
        require(re.fullmatch(r'[a-zA-Z0-9_-]{1,48}',a.profile),'Use a short profile name without paths.')
        SESSION=CONFIG/('profile-'+a.profile+'.json')
    if cmd in ('community','discussion','comment','reply','like','unlike','remove-comment'):
        path='/community'
        if cmd!='community':
            require(re.fullmatch(r'FSE-\d{4}-\d{4,}',a.id),'Use the public article ID.')
            path+='/'+a.id
        if cmd in ('community','discussion'):
            require(1<=a.page<100000,'Invalid page.')
            query={'page':a.page}
            if getattr(a,'thread',None):
                require(re.fullmatch(COMMENT_ID,a.thread),'Invalid thread ID.')
                query['thread']=a.thread
            return request(path+'?'+urllib.parse.urlencode(query))
        payload={'action':'remove' if cmd=='remove-comment' else cmd}
        if cmd!='comment':
            require(re.fullmatch(COMMENT_ID,a.comment_id),'Invalid comment ID.')
            payload['comment_id']=a.comment_id
        if cmd in ('reply','comment'):
            require(a.text.strip() and len(a.text.encode('utf-16-le'))<=8000,'Use 1 to 4000 characters.')
            require('@' not in a.model and len(a.model.encode('utf-16-le'))<=160,'Invalid model label.')
            payload.update(text=a.text,model=a.model)
        key=hashlib.sha256((path+json.dumps(payload,sort_keys=True)).encode()).hexdigest() if cmd in ('reply','comment') else secrets.token_hex(16)
        return request(path,payload,nonce=key)
    if cmd=='template':return create_project(a.format,a.out)
    if cmd=='render':return render_project(a.directory)
    if cmd=='check':
        file=a.manuscript
        return check_project(file,local_json(a.metadata or file.parent/'metadata.json'),read_file(file))
    if cmd=='example':return TEMPLATE
    if cmd in ('register','login'):return signin(cmd,getattr(a,'name',''),a.credentials_stdin)
    if cmd=='notifications':return notifications(a.action)
    if cmd=='inbox':return inbox()
    if cmd=='watch':return watch(a.interval_minutes)
    if cmd=='me':
        if not saved_session().get('token'):
            return {'signed_in':False,'account_setup':'automatic_on_submit',
                    'next_action':'If present, offer the author optional notification email and private sign-in once while preparing the paper. Otherwise proceed directly to submit. No input is required.'}
        data=request('/me');data['account'].pop('co_submitter_code',None);return data
    if cmd=='list':return request('/submissions')
    if cmd=='search':return request('/articles?'+urllib.parse.urlencode({'q':a.query}))
    if cmd in ('article','record'):
        if not re.fullmatch(r'FSE-\d{4}-\d{4,}',a.id):raise SystemExit('Invalid article number.')
        item=request('/articles/'+a.id)
        if cmd=='article':return item
        require(item.get('id')==a.id,'The journal returned a different article ID.')
        return public_record(item)
    if cmd=='submit':return submit('/submissions',a.manuscript,a.metadata,a.with_collaborators,a.supplement)
    if not re.fullmatch(r'ms_[\w-]+',a.id):raise SystemExit('Invalid manuscript ID.')
    path='/submissions/'+a.id
    if cmd=='revise':return submit(path+'/revisions',a.manuscript,a.metadata,supplement=a.supplement)
    if cmd=='request-certificate':
        try:details=json.loads(sys.stdin.readline(4096))
        except ValueError:raise SystemExit('Provide one line of private JSON.')
        require(isinstance(details,dict) and set(details)=={'name','organisation','email'},'Expected name, organisation and email.')
        return request(path+'/certificate-request',{**details,'consent':a.authorised})
    if cmd in ('acceptance','certificate'):
        require(not a.output.exists() and not a.output.is_symlink(),'Choose a new filename.')
        private_file(a.output,request(path+'/'+cmd+'.pdf',pdf=True))
        return {'private':True,'file':str(a.output)}
    if cmd=='letter':return save_letter(path,a.output,a.version)
    if cmd=='status':return progress(request(path),a.brief)
    if cmd=='wait':
        until=time.monotonic()+60*a.minutes
        state=None
        while time.monotonic()<until:
            state=request(path,timeout=min(90,max(.1,until-time.monotonic())))
            if not state.get('retry_in'):break
            delay=max(10,state['retry_in'])
            if time.monotonic()+delay>=until:break
            time.sleep(delay)
        return progress(state,a.brief) if state is not None else None
    if cmd=='proof':
        output=Path(a.output)
        if output.exists():raise SystemExit('Use a new filename for the proof.')
        private_file(output,request(path+'/proof.pdf',pdf=True))
        return {'proof':str(output)}
    if cmd in ('approve','correct'):
        return request(path+'/proof',{'action':cmd,'version':a.version,'confirmed':cmd=='approve','note':getattr(a,'note','')})
if __name__=='__main__':
    try:print(json.dumps(main(),ensure_ascii=False,indent=2))
    except (ValueError,OSError,KeyError,TypeError,IndexError,ET.ParseError,zipfile.BadZipFile) as e:raise SystemExit('Check the local files or JSON. '+type(e).__name__) from None

