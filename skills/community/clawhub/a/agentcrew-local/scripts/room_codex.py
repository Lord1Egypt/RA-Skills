"""One native Codex room turn over its documented local app-server stdio API.

No resume/import of development threads. Only the final turn/start requests a model.
Unsupported protocol, approvals or ambiguous outcomes stop without retry/fallback.
"""
import json
import os
import shutil
from pathlib import Path
import guard
import queue
import subprocess
import threading
import time


def exchange(send, receive, turn, model, cwd):
    serial=0
    pending=[]
    def read():
        obj=receive()
        if "method" in obj and "id" in obj:
            # Never approve a tool, access or account operation requested by the child.
            send({"id":obj["id"],"error":{"code":-32601,"message":"No client operations available"}})
            raise ValueError("群聊不批准客户端工具操作")
        return obj
    def request(method,params):
        nonlocal serial
        serial+=1
        send({"id":serial,"method":method,"params":params})
        while True:
            msg=read()
            if msg.get("id")==serial:
                if "error" in msg: raise ValueError("本机 Codex 不支持当前群聊协议操作，未重试")
                return msg["result"]
            if msg.get("method") in ("item/completed","turn/completed"):pending.append(msg)
    request("initialize",{"clientInfo":{"name":"agentcrew_room","version":"0.6.0"},
                          "capabilities":{"experimentalApi":True}})
    send({"method":"initialized","params":{}})
    account=request("account/read",{"refreshToken":False}).get("account") or {}
    if account.get("type")!="chatgpt":raise ValueError("未确认当前连接为订阅登录，不调用")
    opts={"cwd":str(cwd),"ephemeral":True,"sandbox":"read-only","approvalPolicy":"never","modelProvider":"openai",
          "config":{"web_search":"disabled","features.shell_tool":False}}
    if model: opts["model"]=model
    opened=request("thread/start",opts)
    if opened.get("modelProvider")!="openai" or (model and opened.get("model")!=model):raise ValueError("会话实际模型或计费渠道与请求不一致，未调用")
    thread=opened["thread"]["id"]
    if not isinstance(thread,str) or not thread:raise ValueError("未建立独立会话")
    items=turn.codex_items()
    if items:request("thread/inject_items",{"threadId":thread,"items":items})
    limits=request("account/rateLimits/read",{}).get("rateLimits")
    guard.evaluate_codex_quota(limits,caller_info={"caller":"chatroom","verified_antigravity":False},timeout_sec=120,require_zero_credits=True)
    active=request("turn/start",{"threadId":thread,"input":[{"type":"text","text":turn.text} ]})["turn"]["id"]
    final=""
    while True:
        event=pending.pop(0) if pending else read()
        params=event.get("params") or {}
        if params.get("threadId")!=thread:continue
        if event.get("method")=="item/completed" and params.get("turnId")==active:
            item=params.get("item") or {}
            if item.get("type")=="agentMessage":final=item.get("text","")
        if event.get("method")=="turn/completed" and (params.get("turn") or {}).get("id")==active:
            if params["turn"].get("status")!="completed":raise ValueError("Codex 本轮未完成，未重试")
            return final


def executable(exe):
    if os.name!="nt":return exe
    path=Path(shutil.which(str(exe)) or exe)
    if path.suffix.lower()==".exe":return str(path)
    # The cmd/Node shim can outlive a timeout. Only launch the native child that
    # can itself be waited/killed, and do not pick an arbitrary alternate install.
    if path.name.lower() not in ("codex.cmd","codex.ps1"):raise ValueError("未找到当前安装的 Codex 原生程序")
    pkg=path.parent/"node_modules"/"@openai"/"codex"
    candidates=list(pkg.glob("node_modules/@openai/codex-win32-*/vendor/*/bin/codex.exe"))+list(pkg.glob("vendor/*/codex/codex.exe"))
    if not candidates:
        candidates = list(pkg.glob("node_modules/@openai/codex-win32-*/vendor/*/codex/codex.exe")) + list(pkg.glob("vendor/*/bin/codex.exe"))
    if len(candidates)!=1:raise ValueError("无法唯一确定当前安装的 Codex 原生程序")
    return str(candidates[0])


def run(exe,turn,model,cwd,env,timeout=120):
    if any(env.get(k) for k in ("OPENAI_BASE_URL","CODEX_OPENAI_BASE_URL","OPENAI_API_BASE")):
        raise ValueError("检测到自定义服务地址；费用不明，未调用")
    deadline=time.monotonic()+timeout
    p=subprocess.Popen([executable(exe),"app-server","--listen","stdio://"],cwd=cwd,env=env,
                       stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                       creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    fifo=queue.Queue()
    def reader():
        try:
            for line in p.stdout:
                if line.strip():fifo.put(json.loads(line))
        except (ValueError,OSError):pass
        finally:fifo.put(None)
    t=threading.Thread(target=reader,daemon=True); t.start()
    def receive():
        try: obj=fifo.get(timeout=max(0,deadline-time.monotonic()))
        except queue.Empty as e:raise TimeoutError("Codex 超时，未重试") from e
        if obj is None:raise ValueError("Codex 客户端已关闭")
        return obj
    def send(obj):
        p.stdin.write((json.dumps(obj,ensure_ascii=False)+"\n").encode("utf8"));p.stdin.flush()
    try:return exchange(send,receive,turn,model,cwd)
    finally:
        try:p.stdin.close()
        except OSError:pass
        try:p.wait(timeout=3)
        except subprocess.TimeoutExpired:
            p.kill();p.wait(timeout=3)
        p.stdout.close()
