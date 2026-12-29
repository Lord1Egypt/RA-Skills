"""Operator-managed connections. Only separately authorized single-turn API chat."""
from __future__ import annotations
import ctypes, http.client, ipaddress, json, os, re, secrets, socket, sqlite3, time
from contextlib import contextmanager
from ctypes import wintypes
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.parse import urlsplit

PRESETS = {"deepseek": "https://api.deepseek.com", "openai": "https://api.openai.com/v1"}
ERROR = "settings:"

def fail(code):
    raise ValueError(ERROR + code)

def url(raw):
    if not isinstance(raw, str) or not raw.isascii() or len(raw)>300 or re.search(r"[\s\\?#%]", raw): fail("url")
    try:
        p=urlsplit(raw); host=p.hostname; port=p.port
    except ValueError: fail("url")
    if not host or p.username is not None or p.password is not None or not re.fullmatch(r"/?[A-Za-z0-9_./-]*", p.path) or ".." in p.path: fail("url")
    loop=host in ("127.0.0.1", "::1")
    if p.scheme!="https" and not (loop and p.scheme=="http"): fail("url")
    if not loop and (not re.fullmatch(r"[a-z0-9.-]+",host) or "." not in host or host.endswith((".local",".localhost","."))): fail("url")
    if port is not None and not (1<=port<=65535): fail("url")
    return p.geturl().rstrip("/")

def crypt(value, decrypt=False):
    # Windows Data Protection API; no plaintext or portable fallback.
    if os.name!="nt": fail("vault")
    class Blob(ctypes.Structure):
        _fields_=[("cbData",wintypes.DWORD),("pbData",ctypes.POINTER(ctypes.c_ubyte))]
    buf=ctypes.create_string_buffer(value); inp=Blob(len(value),ctypes.cast(buf,ctypes.POINTER(ctypes.c_ubyte))); out=Blob()
    fn=ctypes.windll.crypt32.CryptUnprotectData if decrypt else ctypes.windll.crypt32.CryptProtectData
    if not fn(ctypes.byref(inp),None,None,None,None,1,ctypes.byref(out)): fail("vault")
    try: return ctypes.string_at(out.pbData,out.cbData)
    finally: ctypes.windll.kernel32.LocalFree(ctypes.cast(out.pbData,ctypes.c_void_p))

def dbpath(home): return Path(home)/"api-connections.sqlite"

@contextmanager
def dbconn(home):
    db=sqlite3.connect(dbpath(home), timeout=5)
    try:
        with db:
            db.execute("CREATE TABLE IF NOT EXISTS prefs(k TEXT PRIMARY KEY,v TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS connections(id TEXT PRIMARY KEY,name TEXT NOT NULL,kind TEXT NOT NULL,base TEXT NOT NULL,model TEXT NOT NULL,secret BLOB,quota TEXT,checked REAL,models TEXT)")
            db.execute("CREATE TABLE IF NOT EXISTS chat_routes(cid TEXT PRIMARY KEY, revision TEXT NOT NULL)")
            yield db
    finally: db.close()

def language(home):
    # Unrelated settings I/O must never take down the main dashboard.
    path=dbpath(home)
    if not path.exists(): return "zh"
    try:
        with contextmanager_read(path) as db: row=db.execute("SELECT v FROM prefs WHERE k='language'").fetchone()
        return "en" if row and row[0]=="en" else "zh"
    except (sqlite3.Error,OSError): return "zh"

@contextmanager
def contextmanager_read(path):
    db=sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True,timeout=2)
    try: yield db
    finally: db.close()

def get(home):
    out={"language":"zh","connections":[]}
    if not dbpath(home).exists(): return out
    with dbconn(home) as db:
        row=db.execute("SELECT v FROM prefs WHERE k='language'").fetchone()
        if row: out["language"]=row[0]
        for k,n,t,b,m,has,q,ts,models,rev in db.execute("SELECT id,name,kind,base,model,secret IS NOT NULL,quota,checked,models,revision FROM connections LEFT JOIN chat_routes ON cid=id ORDER BY name COLLATE NOCASE,id"):
            out["connections"].append(dict(id=k,name=n,kind=t,base=b,model=m,has_key=bool(has),quota=json.loads(q) if q else None,checked=ts,models=json.loads(models) if models else None,chat_enabled=bool(rev),revision=rev))
    return out

def contains_key(obj,key):
    if not key:return False
    if isinstance(obj,str): return key in obj
    if isinstance(obj,list): return any(contains_key(v,key) for v in obj)
    if isinstance(obj,dict): return any(contains_key(k,key) or contains_key(v,key) for k,v in obj.items())
    return False

def request(base, path, key, payload=None):
    # No redirects, alternative credentials, fallback models or retries.
    if (path,payload is None) not in (("/models",True),("/user/balance",True),("/chat/completions",False)): fail("action")
    p=urlsplit(url(base)); host=p.hostname; port=p.port or (443 if p.scheme=="https" else 80)
    loop=host in ("127.0.0.1","::1")
    try:
        targets=socket.getaddrinfo(host,port,type=socket.SOCK_STREAM)
        ips=[a[4][0] for a in targets]
        if not ips or (not loop and any((not ipaddress.ip_address(x).is_global or ipaddress.ip_address(x).is_multicast) for x in ips)): fail("address")
        cls=http.client.HTTPSConnection if p.scheme=="https" else http.client.HTTPConnection
        conn=cls(host,port=port,timeout=5 if payload is None else 35)
        # Connect to the public IP we checked; TLS still validates the original host name.
        conn._create_connection=lambda addr,timeout,source_address=None: socket.create_connection((ips[0],port),timeout,source_address)
        try:
            headers={"Accept":"application/json"}
            if key: headers["Authorization"]="Bearer "+key.decode("utf8")
            if payload is None:
                conn.request("GET",p.path.rstrip("/")+path,headers=headers)
            else:
                headers["Content-Type"]="application/json"
                conn.request("POST",p.path.rstrip("/")+path,body=json.dumps(payload,ensure_ascii=False).encode("utf8"),headers=headers)
            r=conn.getresponse()
            if r.status!=200: fail("http_"+str(r.status))
            data=r.read(262145)
            if len(data)>262144: fail("reply")
            obj=json.loads(data)
            if not isinstance(obj,dict): fail("reply")
            # Reject responses that echo the Authorization token.
            if key and contains_key(obj,key.decode("utf8")): fail("reply")
            return obj
        finally: conn.close()
    except (OSError,http.client.HTTPException,UnicodeError,json.JSONDecodeError): fail("network")

def field(p,k,n):
    x=p.get(k,"")
    if not isinstance(x,str) or len(x)>n or any(ord(c)<32 for c in x): fail("input")
    return x.strip()

def action(home,p,transport=None):
    act=p["action"]
    if act=="api_settings_read": return get(home)
    if act=="api_language":
        lang=p.get("language")
        if lang not in ("zh","en"): fail("language")
        with dbconn(home) as db: db.execute("INSERT OR REPLACE INTO prefs VALUES('language',?)",(lang,))
        return get(home)
    cid=field(p,"id",40)
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,39}",cid): fail("id")
    if act=="api_connection_save":
        kind=p.get("kind"); name=field(p,"name",64); model=field(p,"model",128)
        if kind not in (*PRESETS,"custom") or not name or any(ord(c) in (34,39,38,60,62,64) for c in name) or name.casefold() in ("all","dot","system","supervisor","所有人","全体成员"): fail("input")
        base=PRESETS[kind] if kind in PRESETS else url(field(p,"base",300))
        key=field(p,"key",4096)
        if key and (not key.isascii() or any(c.isspace() for c in key) or any(key in x for x in (name,model,base))): fail("input")
        with dbconn(home) as db:
            db.execute("BEGIN IMMEDIATE")
            old=db.execute("SELECT base,secret,kind,model FROM connections WHERE id=?",(cid,)).fetchone()
            if old and old[0]!=base and old[1] and not key: fail("rekey")
            if not old and db.execute("SELECT COUNT(*) FROM connections").fetchone()[0]>=40: fail("limit")
            secret=crypt(key.encode()) if key else (old[1] if old else None)
            if not secret and urlsplit(base).hostname not in ("127.0.0.1","::1"): fail("key")
            reset=bool(key or not old or old[0]!=base or old[2]!=kind)
            db.execute("INSERT INTO connections(id,name,kind,base,model,secret) VALUES(?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET name=excluded.name,kind=excluded.kind,base=excluded.base,model=excluded.model,secret=excluded.secret",(cid,name,kind,base,model,secret))
            if reset: db.execute("UPDATE connections SET quota=NULL,checked=NULL,models=NULL WHERE id=?",(cid,))
            if reset or old[3]!=model:
                db.execute("DELETE FROM chat_routes WHERE cid=?",(cid,))
        return get(home)
    if act=="api_connection_remove":
        if p.get("confirmed") is not True: fail("confirm")
        with dbconn(home) as db:
            db.execute("DELETE FROM chat_routes WHERE cid=?",(cid,))
            db.execute("DELETE FROM connections WHERE id=?",(cid,))
        return get(home)
    if act=="api_connection_chat":
        enabled=p.get("enabled")
        if type(enabled) is not bool or p.get("confirmed") is not True: fail("confirm")
        with dbconn(home) as db:
            db.execute("BEGIN IMMEDIATE")
            if enabled:
                row=db.execute("SELECT model,models FROM connections WHERE id=?",(cid,)).fetchone()
                if not row or not row[0] or row[0] not in (json.loads(row[1]) if row[1] else []):
                    fail("model_unverified")
                db.execute("INSERT OR REPLACE INTO chat_routes VALUES(?,?)",(cid,secrets.token_hex(16)))
            else: db.execute("DELETE FROM chat_routes WHERE cid=?",(cid,))
        return get(home)
    if act not in ("api_connection_models","api_connection_quota"): fail("action")
    with dbconn(home) as db:
        row=db.execute("SELECT kind,base,secret FROM connections WHERE id=?",(cid,)).fetchone()
    if not row: fail("missing")
    kind,base,secret=row; quota=act.endswith("quota")
    if quota and (kind!="deepseek" or base!=PRESETS["deepseek"]): fail("unsupported")
    key=crypt(secret,True) if secret else b""
    try:
        obj=(transport or request)(base,"/user/balance" if quota else "/models",key)
        if quota:
            items=obj.get("balance_infos")
            if not isinstance(items,list) or not items: fail("reply")
            parsed=[]
            for v in items[:12]:
                if not isinstance(v,dict): fail("reply")
                a=str(v.get("total_balance","")); c=str(v.get("currency",""))
                if len(a)>40 or not re.fullmatch("[A-Z]{3,6}",c): fail("reply")
                try: ok=Decimal(a).is_finite()
                except InvalidOperation: ok=False
                if not ok: fail("reply")
                parsed.append({"amount":a,"currency":c})
        else:
            items=obj.get("data")
            if not isinstance(items,list): fail("reply")
            parsed=[v["id"] for v in items[:200] if isinstance(v,dict) and isinstance(v.get("id"),str) and len(v["id"])<=160]
        with dbconn(home) as db:
            col="quota" if quota else "models"
            sql=f"UPDATE connections SET {col}=?"+(",checked=?" if quota else "")+" WHERE id=? AND base=? AND secret IS ?"
            args=[json.dumps(parsed)]+([time.time()] if quota else [])+[cid,base,secret]
            if db.execute(sql,args).rowcount!=1: fail("changed")
            if not quota:
                row=db.execute("SELECT model FROM connections WHERE id=?",(cid,)).fetchone()
                if row and row[0] not in parsed: db.execute("DELETE FROM chat_routes WHERE cid=?",(cid,))
    except ValueError:
        if quota:
            with dbconn(home) as db: db.execute("UPDATE connections SET quota=NULL,checked=NULL WHERE id=? AND base=? AND secret IS ?",(cid,base,secret))
        raise
    return get(home)

def route_available(conn):
    if not conn or not conn.get("chat_enabled") or conn.get("model") not in (conn.get("models") or []):
        return False
    if conn.get("quota") and all(Decimal(x["amount"])<=0 for x in conn["quota"]):
        return False
    return True

def connection(home,cid):
    return next((x for x in get(home)["connections"] if x["id"]==cid),None)

def chat(home,cid,revision,text,reserve):
    """Send one user-authorized turn. Consent and dedup are owned by the monitor."""
    if not isinstance(text,str) or not text.strip() or len(text)>2000: fail("input")
    if not isinstance(revision,str): fail("confirm")
    if not dbpath(home).exists(): fail("chat_disabled")
    with dbconn(home) as db:
        db.execute("BEGIN IMMEDIATE")
        row=db.execute("SELECT kind,base,model,secret,models,quota,revision FROM connections JOIN chat_routes ON id=cid WHERE id=?",(cid,)).fetchone()
        if not row or row[-1]!=revision: fail("chat_disabled")
        kind,base,model,box,models,q,_=row
        if model not in (json.loads(models) if models else []): fail("model_unverified")
        if q and all(Decimal(x["amount"])<=0 for x in json.loads(q)): fail("quota_empty")
        key=crypt(box,True) if box else b""
        reserve(model)
    payload={"model":model,"messages":[{"role":"user","content":text}],"stream":False,
             ("max_completion_tokens" if kind=="openai" else "max_tokens"):512}
    obj=request(base,"/chat/completions",key,payload)
    try:
        reply=obj["choices"][0]["message"]["content"]
        if not isinstance(reply,str) or not reply.strip() or len(reply)>65536: fail("reply")
        if key and key.decode("utf8") in reply: fail("reply")
        return reply
    except (TypeError,KeyError,IndexError): fail("reply")
