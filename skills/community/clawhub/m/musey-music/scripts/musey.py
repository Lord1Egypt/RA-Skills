#!/usr/bin/env python3
"""Portable Musey HTTP client. Python 3.10+, standard library, no MCP dependency."""
import argparse
import getpass
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import webbrowser
import tempfile
import urllib.error
import urllib.request
from urllib.parse import urlsplit

TOOLS = {'get_capabilities','get_account','validate_plan','quote_operation','create_generation','get_job','list_jobs','list_tracks','get_track','get_asset_download'}
DEFAULT_ISSUER = 'https://studio.museyai.com'


class APIError(ValueError):
    def __init__(self, payload):
        self.payload=payload
        super().__init__(payload['message'])


def origin(value):
    url = urlsplit(value)
    if url.scheme != 'https' or not url.hostname or url.username or url.password or url.path not in ('','/') or url.query or url.fragment:
        raise ValueError('请使用 Musey 的 HTTPS 域名，不包含路径或凭据')
    _ = url.port
    return value.rstrip('/')


def default_issuer():
    public_config=Path(__file__).with_name('service.json')
    return origin(json.loads(public_config.read_text()).get('issuer',DEFAULT_ISSUER)) if public_config.is_file() else DEFAULT_ISSUER


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError('接口发生重定向，请检查 Musey 服务地址')


class SecureDownload(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if urlsplit(newurl).scheme != 'https':
            raise ValueError('下载地址必须使用 HTTPS')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def default_path():
    return Path.home()/'.config/musey/credentials.json'


def save_config(path, issuer, key):
    if not key.startswith('msy_') or len(key)<40 or any(c.isspace() for c in key):
        raise ValueError('请使用在 Musey 创建的个人访问密钥')
    save_private(path,{'issuer':origin(issuer),'key':key})


def save_private(path,data):
    path=Path(path).expanduser()
    if path.is_symlink() or path.resolve().is_relative_to(Path(__file__).resolve().parents[1]):
        raise ValueError('密钥须存放在 Skill 目录之外的私有文件')
    path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    fd, temporary=tempfile.mkstemp(prefix='.musey-',dir=path.parent)
    try:
        with os.fdopen(fd,'w',encoding='utf8') as handle:
            json.dump(data,handle,ensure_ascii=False)
        os.replace(temporary,path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def credentials(path):
    path=Path(path).expanduser()
    data={}
    if path.exists():
        if path.is_symlink() or (os.name!='nt' and path.stat().st_mode & 0o077):
            raise ValueError('密钥文件权限过宽，请限制为仅当前用户读写')
        data=json.loads(path.read_text())
    key=os.getenv('MUSEY_API_KEY') or data.get('key','')
    issuer=origin(os.getenv('MUSEY_API_URL') or data.get('issuer') or default_issuer())
    if not key:
        raise ValueError('尚未连接 Musey，请运行 login 并在浏览器确认；不要将密钥发到聊天')
    return issuer,key


def call(issuer,key,tool,data):
    if tool not in TOOLS: raise ValueError('不支持的操作')
    data=dict(data)
    if tool=='create_generation':
        quote=data.get('quote_id')
        if not quote: raise ValueError('需要原 quote_id')
        data.setdefault('idempotency_key','skill-'+hashlib.sha256((issuer+'\n'+key+'\n'+quote).encode()).hexdigest())
    return request_json(issuer,'/api/agent/v1/tools/'+tool,data,key)


def request_json(issuer,path,data,key=None):
    key=key or '[no-auth-key]'
    headers={'Content-Type':'application/json'}
    if key!='[no-auth-key]':headers['Authorization']='Bearer '+key
    request=urllib.request.Request(issuer+path,data=json.dumps(data).encode(),headers=headers,method='POST')
    opener=urllib.request.build_opener(NoRedirect())
    try:
        with opener.open(request,timeout=45) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        try: payload=json.loads(error.read(65536))
        except (ValueError,UnicodeError): payload={}
        detail=payload.get('error') or payload.get('detail') or {}
        message=detail.get('message') if isinstance(detail,dict) else detail if isinstance(detail,str) else None
        codes={401:'AUTH_REQUIRED',403:'INSUFFICIENT_SCOPE',402:'INSUFFICIENT_QUOTA',422:'PLAN_INVALID',429:'RATE_LIMITED'}
        clean={'code':detail.get('code',codes.get(error.code,'TEMPORARILY_UNAVAILABLE')) if isinstance(detail,dict) else codes.get(error.code,'TEMPORARILY_UNAVAILABLE'),
               'message':str(message or f'请求失败（HTTP {error.code}），请在 Musey 查看密钥或原任务').replace(key,'[已隐藏]'),
               'retryable':error.code>=500}
        clean['code']=str(clean['code']).replace(key,'[已隐藏]')
        if isinstance(detail,dict):
            if type(detail.get('retryable')) is bool:clean['retryable']=detail['retryable']
            if type(detail.get('retry_after_seconds')) is int and 0<detail['retry_after_seconds']<=86400:
                clean['retry_after_seconds']=detail['retry_after_seconds']
            link=detail.get('action_url')
            if isinstance(link,str) and link.startswith(issuer+'/agent/'):
                clean['action_url']=link.replace(key,'[已隐藏]')
        raise APIError(clean) from None


def download(issuer,key,track,fmt,output):
    target=Path(output).expanduser()
    if target.exists(): raise ValueError('目标文件已存在，请换一个文件名')
    data=call(issuer,key,'get_asset_download',{'track_id':track,'format':fmt})
    url=data['url']
    if urlsplit(url).scheme!='https': raise ValueError('下载地址必须使用 HTTPS')
    created=False
    try:
        # Download tokens are scoped, short lived; never send the personal key here.
        with urllib.request.build_opener(SecureDownload()).open(url,timeout=60) as response:
            if response.headers.get_content_type() in {'text/html','application/json'}:
                raise ValueError('下载返回的内容不是音频')
            with target.open('xb') as handle:
                created=True
                while chunk:=response.read(1024*1024): handle.write(chunk)
    except BaseException:
        if created: target.unlink(missing_ok=True)
        raise
    return {'path':str(target.resolve()),'format':fmt,'track_id':track}


def check_plan(arguments):
    """Static v2 preflight only; account/model admission remains server-side."""
    plan=arguments.get('plan') if isinstance(arguments,dict) else None
    errors={}
    if not isinstance(plan,dict) or set(arguments)!={'plan'}:
        return {'valid':False,'validation_scope':'local_preflight','server_validation_required':True,
                'field_errors':{'plan':'需要仅含 plan 对象的参数'}}
    strings={'engine':80,'operation':80,'input_kind':80,'title':80,'description':3000,'lyrics':5000,
             'vocal_mode':80,'vocal_gender':80,'vocal_language':80,'reference_audio_id':32,
             'source_track_id':36,'short_style':200,'melody_adherence':80}
    enums={'engine':{'basic','pro','muse','ultra'},'operation':{'music'},
           'input_kind':{'description','lyrics'},'vocal_mode':{'follow_description','none','sung'},
           'vocal_gender':{'','male','female'},'vocal_language':{'','zh','en','ja','ko','es','ru','yue'},
           'melody_adherence':{'main_melody','high'}}
    for field,value in plan.items():
        if field in strings:
            if value is None and field in {'reference_audio_id','source_track_id'}:continue
            if not isinstance(value,str) or len(value)>strings[field]:errors[field]='字段类型或长度不符合 v2 静态格式'
            elif field in enums and value not in enums[field]:errors[field]='字段值不在 v2 静态范围内'
        elif field=='use_own_voice':
            if type(value) is not bool or value:errors[field]='首版不支持本人声音'
        elif field=='duration_sec':
            if value is not None and type(value) is not int:errors[field]='时长须为整数或 null'
        else:errors[field]='未知字段'
    if not isinstance(plan.get('description'),str) or not plan['description'].strip():errors['description']='请填写创作描述'
    for field in ('reference_audio_id','source_track_id','short_style'):
        if plan.get(field):errors[field]='首版原创音乐不支持该输入'
    engine=plan.get('engine','pro');mode=plan.get('vocal_mode','follow_description');kind=plan.get('input_kind','description')
    if not isinstance(engine,str):engine=''
    if mode!='none' and (kind=='lyrics' or mode=='sung' or engine in {'basic','muse','ultra'}):
        if not isinstance(plan.get('lyrics'),str) or not plan['lyrics'].strip():errors['lyrics']='请填写完整修订歌词'
    if mode=='sung' and kind!='lyrics':errors['input_kind']='演唱须选择 lyrics'
    if (mode=='none' or (kind=='description' and mode!='sung' and engine=='pro')) and plan.get('lyrics'):
        errors['lyrics']='当前模式不使用歌词，请核对输入模式'
    duration=plan.get('duration_sec')
    if engine in {'basic','ultra'}:
        if type(duration) is not int or not 30<=duration<=(240 if engine=='basic' else 600):errors['duration_sec']='当前模型须填写允许范围内的秒数'
    elif duration is not None:errors['duration_sec']='当前模型不提供独立时长参数'
    description=plan.get('description')
    if isinstance(description,str) and len(description)>{'basic':900,'pro':900,'muse':1500,'ultra':1000}.get(engine,3000):
        errors['description']='超过当前 v2 静态提示词长度上限'
    return {'valid':not errors,'validation_scope':'local_preflight','server_validation_required':True,
            'field_errors':errors,'plan':plan,
            'message':'仅检查本地格式；未核实账号准入、实时报价、额度或任务，连接后仍须 validate_plan。'}


def login(path,issuer,name,no_browser=False,wait_seconds=30,restart=False):
    issuer=origin(issuer)
    path=Path(path).expanduser()
    pending=path.with_name(path.name+'.login.json')
    if pending.is_symlink() or (pending.exists() and os.name!='nt' and pending.stat().st_mode & 0o077):
        raise ValueError('待连接文件权限无效，请仅允许当前用户读写')
    if restart:pending.unlink(missing_ok=True)
    if pending.exists():
        session=json.loads(pending.read_text())
        if session['issuer']!=issuer:raise ValueError('已有其他服务的待连接请求，请核对原服务；不自动切换')
        if session.get('status')=='denied':return {'status':'authorization_denied','message':'原连接已取消；仅用户明确重连后使用 --restart。'}
        if session['expires_at']<=time.time():
            return {'status':'authorization_expired','message':'原连接已过期；不会自动重建，仅用户明确重连后使用 --restart。'}
    else:
        session=request_json(issuer,'/api/agent-key-login/start',{'name':name})
        session.update(issuer=issuer,expires_at=time.time()+min(max(1,int(session['expires_in'])),600))
        if not session['verification_uri_complete'].startswith(issuer+'/agent/setup/'):
            raise ValueError('连接地址不匹配，请检查 Musey 服务地址')
        save_private(pending,session)
    link=session['verification_uri_complete']
    if not link.startswith(issuer+'/agent/setup/'):
        raise ValueError('连接地址不匹配，请检查 Musey 服务地址')
    print(json.dumps({'status':'authorization_pending','verification_uri':link,'user_code':session['user_code'],'message':'请在浏览器中确认连接，密钥会自动保存。'},ensure_ascii=False),flush=True)
    if not no_browser:
        try:webbrowser.open(link)
        except webbrowser.Error:pass
    deadline=time.monotonic()+min(max(0,wait_seconds),600,max(0,session['expires_at']-time.time()))
    while True:
        try:
            result=request_json(issuer,'/api/agent-key-login/poll',{'device_code':session['device_code']})
        except APIError as error:
            if not error.payload.get('retryable') and error.payload.get('code')!='RATE_LIMITED':raise
            delay=error.payload.get('retry_after_seconds') or (60 if error.payload.get('code')=='RATE_LIMITED' else 3)
            if time.monotonic()>=deadline:break
            time.sleep(min(delay,max(0,deadline-time.monotonic())));continue
        if result['status']=='connected':
            save_config(path,issuer,result['key'])
            pending.unlink(missing_ok=True)
            return {'status':'connected','issuer':issuer,'connection_id':result['connection_id'],'message':'已连接，可以开始创作。'}
        if result['status']=='denied':
            session['status']='denied';save_private(pending,session)
            return {'status':'authorization_denied','message':'你已取消连接，本次未使用次数；不自动发起新连接。'}
        if time.monotonic()>=deadline:break
        time.sleep(min(max(3,int(result.get('interval',3))),max(0,deadline-time.monotonic())))
    return {'status':'authorization_pending','verification_uri':link,'user_code':session['user_code'],
            'message':'尚未同意连接，已停止本轮等待。用户确认后重跑同一 login 会恢复原请求；无人确认时不要循环登录或尝试真实工具。'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config',type=Path,default=default_path())
    commands=parser.add_subparsers(dest='command',required=True)
    setup=commands.add_parser('configure');setup.add_argument('--issuer')
    pair=commands.add_parser('login');pair.add_argument('--issuer');pair.add_argument('--name',default='创作助手');pair.add_argument('--no-browser',action='store_true');pair.add_argument('--wait-seconds',type=int,default=30);pair.add_argument('--restart',action='store_true')
    preflight=commands.add_parser('check-plan');preflight.add_argument('--json-file',type=Path,required=True)
    commands.add_parser('status')
    invoke=commands.add_parser('call');invoke.add_argument('tool',choices=sorted(TOOLS));invoke.add_argument('--json-file',type=Path)
    fetch=commands.add_parser('download');fetch.add_argument('track_id');fetch.add_argument('--format',choices=['mp3','wav'],default='mp3');fetch.add_argument('--output',required=True)
    args=parser.parse_args()
    if args.command=='check-plan':
        result=check_plan(json.loads(args.json_file.read_text()))
        print(json.dumps(result,ensure_ascii=False))
        if not result['valid']:raise SystemExit(2)
        return
    if args.command=='configure':
        if not sys.stdin.isatty():
            raise ValueError('请由用户在本机交互式终端运行 configure，不要在聊天中输入密钥')
        # Hidden terminal input: no key in arguments, history, stdout or the model conversation.
        issuer=args.issuer or os.getenv('MUSEY_API_URL') or default_issuer()
        save_config(args.config,issuer,getpass.getpass('Musey 访问密钥（输入不显示）: ').strip())
        print(json.dumps({'configured':True,'issuer':issuer},ensure_ascii=False));return
    if args.command=='login':
        issuer=args.issuer or os.getenv('MUSEY_API_URL') or (credentials(args.config)[0] if args.config.exists() else default_issuer())
        result=login(args.config,issuer,args.name,args.no_browser,args.wait_seconds,args.restart)
        print(json.dumps(result,ensure_ascii=False));return
    issuer,key=credentials(args.config)
    if args.command=='status': result=call(issuer,key,'get_account',{})
    elif args.command=='download': result=download(issuer,key,args.track_id,args.format,args.output)
    else: result=call(issuer,key,args.tool,json.loads(args.json_file.read_text()) if args.json_file else {})
    print(json.dumps(result,ensure_ascii=False))


if __name__=='__main__':
    try: main()
    except APIError as error:
        print(json.dumps({'error':error.payload},ensure_ascii=False),file=sys.stderr);raise SystemExit(1)
    except Exception as error:
        # Network exceptions can include signed URLs. Only controlled ValueErrors are user-facing.
        message=str(error) if isinstance(error,ValueError) else f'连接或文件操作失败（{type(error).__name__}），请保留原任务后重试'
        print(json.dumps({'error':message},ensure_ascii=False),file=sys.stderr);raise SystemExit(1)
