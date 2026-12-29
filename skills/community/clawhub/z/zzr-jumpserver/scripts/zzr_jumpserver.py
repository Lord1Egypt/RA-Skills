#!/usr/bin/env python3
"""Login to JumpServer and grep test-environment logs."""
from __future__ import annotations

import argparse
import json
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HOME = Path(os.environ.get("ZZR_JUMPSERVER_HOME") or (Path.home() / ".zzr-jumpserver"))
CONFIG = HOME / "config.json"
SESSION = HOME / "session.json"
EXAMPLE = Path(__file__).resolve().parent.parent / "config.example.json"

ENVS = {
    "deva": {"ip": "192.168.0.4", "tagged": False},
    "devb": {"ip": "192.168.0.5", "tagged": False},
    "devc": {"ip": "192.168.0.9", "tagged": True},
    "devd": {"ip": "192.168.0.8", "tagged": True},
    "deve": {"ip": "172.16.16.7", "tagged": False},
}
SERVICE_ALIASES = {
    "oms": "order",
    "deal_order": "order",
    "fr_f_deal_order": "order",
    "intlorderprovider": "order",
}
SAFE = re.compile(r"^[A-Za-z0-9._-]+$")
TRACE_SERVICE = re.compile(r"(?:^|_)(?:web_)?([A-Za-z][A-Za-z0-9]*)-(dev[a-e])_", re.I)


class Fail(Exception):
    def __init__(self, message, **extra):
        super().__init__(message)
        self.extra = extra


def emit(payload, code=0):
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return code


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        raise Fail(f"找不到文件：{path}")
    except json.JSONDecodeError:
        raise Fail(f"JSON 格式错误：{path}")


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


def init():
    HOME.mkdir(parents=True, exist_ok=True)
    if not CONFIG.exists():
        CONFIG.write_text(EXAMPLE.read_text(encoding="utf-8"), encoding="utf-8")
        try:
            os.chmod(CONFIG, 0o600)
        except OSError:
            pass
    return str(CONFIG)


def load_config():
    if not CONFIG.exists():
        raise Fail(f"未找到配置文件 {CONFIG}，请先执行 init")
    cfg = read_json(CONFIG)
    cfg.setdefault("baseUrl", "https://jumpserver-dev.flightroutes24.com")
    cfg.setdefault("sshHost", "jumpserver-dev.flightroutes24.com")
    cfg.setdefault("sshPort", 8222)
    cfg.setdefault("account", "hanglu")
    cfg.setdefault("timeoutSec", 30)
    return cfg


def request(cfg, method, path, token=None, body=None, query=None):
    url = cfg["baseUrl"].rstrip("/") + path
    if query:
        url += "?" + urllib.parse.urlencode(query)
    data = None if body is None else json.dumps(body).encode()
    headers = {"Accept": "application/json", "Content-Type": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    ctx = ssl._create_unverified_context()
    try:
        with urllib.request.urlopen(req, context=ctx, timeout=cfg["timeoutSec"]) as resp:
            raw = resp.read().decode("utf-8", "replace")
            return resp.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        try:
            payload = json.loads(raw) if raw else {}
        except json.JSONDecodeError:
            payload = {"msg": raw[:200]}
        return e.code, payload
    except urllib.error.URLError as e:
        raise Fail(f"无法连接 JumpServer：{e.reason}")


def login(cfg, code=None):
    if not cfg.get("username") or not cfg.get("password"):
        raise Fail(f"请先在 {CONFIG} 中填写 username 和 password", stage="config")
    body = {"username": cfg["username"], "password": cfg["password"]}
    if code:
        body["code"] = code
        body["type"] = "otp"
    status, data = request(cfg, "POST", "/api/v1/authentication/auth/", body=body)
    if status in (200, 201) and data.get("token"):
        session = {
            "token": data["token"],
            "keyword": data.get("keyword") or "Bearer",
            "expires": data.get("date_expired") or "",
            "username": cfg["username"],
            "savedAt": int(time.time()),
        }
        write_json(SESSION, session)
        return session
    msg = data.get("msg") or data.get("error") or data.get("detail") or f"HTTP {status}"
    if data.get("error") in {"mfa_required", "otp_required"} or "mfa" in str(msg).lower() or "验证码" in str(msg):
        raise Fail("JumpServer 需要动态验证码，请通过 --code 传入", stage="login", needCode=True)
    raise Fail(f"JumpServer 登录失败：{msg}", stage="login", status=status)


def session_token(cfg, code=None, force=False):
    if not force and SESSION.exists():
        saved = read_json(SESSION)
        if saved.get("token") and saved.get("username") == cfg.get("username"):
            status, _ = request(cfg, "GET", "/api/v1/users/profile/", token=saved["token"])
            if status == 200:
                return saved["token"], True
    return login(cfg, code)["token"], False


def api(cfg, method, path, code=None, **kwargs):
    token, cached = session_token(cfg, code)
    status, data = request(cfg, method, path, token=token, **kwargs)
    if status == 401:
        token, cached = session_token(cfg, code, force=True)
        status, data = request(cfg, method, path, token=token, **kwargs)
    if status < 200 or status >= 300:
        msg = data.get("msg") or data.get("detail") or data.get("error") or f"HTTP {status}"
        raise Fail(f"JumpServer 接口失败：{msg}", stage="api", status=status, path=path)
    return data, cached


def paged(cfg, path, code=None, query=None):
    query = dict(query or {})
    query.setdefault("limit", 100)
    query.setdefault("offset", 0)
    items = []
    while True:
        data, cached = api(cfg, "GET", path, code=code, query=query)
        if isinstance(data, list):
            return data, cached
        items.extend(data.get("results") or [])
        if not data.get("next"):
            return items, cached
        query["offset"] = int(query["offset"]) + int(query["limit"])


def find_asset(cfg, env, code=None):
    assets, cached = paged(cfg, "/api/v1/perms/users/self/assets/", code=code, query={"search": env})
    ip = ENVS[env]["ip"]
    hits = []
    for item in assets:
        name = str(item.get("name") or item.get("hostname") or "")
        address = str(item.get("address") or item.get("ip") or "")
        if name == env or address == ip:
            hits.append(item)
    if not hits:
        raise Fail(f"当前账号看不到资产 {env}", stage="asset", candidates=[a.get("name") for a in assets[:20]])
    if len(hits) > 1:
        exact = [a for a in hits if a.get("name") == env]
        hits = exact or hits
    return hits[0], cached


def asset_detail(cfg, asset_id, code=None):
    data, _ = api(cfg, "GET", f"/api/v1/perms/users/self/assets/{asset_id}/", code=code)
    return data


def pick_account(detail, preferred):
    accounts = detail.get("permed_accounts") or detail.get("accounts") or []
    names = []
    for item in accounts:
        name = item.get("username") or item.get("name") or item.get("alias")
        if name:
            names.append((name, item))
    for name, item in names:
        if name == preferred:
            return item
    if len(names) == 1:
        return names[0][1]
    raise Fail("无法确定登录账号，请在配置中填写 account", stage="account", candidates=[n for n, _ in names])


def connection_token(cfg, asset, account, code=None):
    account_name = account.get("username") or account.get("name") or account.get("alias")
    bodies = [
        {"asset": asset["id"], "account": account_name, "protocol": "ssh", "connect_method": "ssh"},
        {"asset": asset["id"], "account": account.get("id"), "protocol": "ssh", "connect_method": "ssh"},
    ]
    last = None
    for body in bodies:
        if not body["account"]:
            continue
        try:
            data, _ = api(cfg, "POST", "/api/v1/authentication/connection-token/", code=code, body=body)
            if data.get("id") and (data.get("value") or data.get("token")):
                return data
            last = data
        except Fail as e:
            last = {"msg": str(e)}
    raise Fail("创建 JumpServer 连接令牌失败", stage="token", detail=last)


def ssh_exec(cfg, token, command):
    import paramiko

    secret = token.get("value") or token.get("token")
    users = [f"JMS-{token['id']}", token["id"]]
    last = None
    for user in users:
        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        try:
            client.connect(
                cfg["sshHost"],
                port=int(cfg["sshPort"]),
                username=user,
                password=secret,
                timeout=cfg["timeoutSec"],
                allow_agent=False,
                look_for_keys=False,
            )
            _, stdout, stderr = client.exec_command(command, timeout=cfg["timeoutSec"])
            out = stdout.read().decode("utf-8", "replace")
            err = stderr.read().decode("utf-8", "replace")
            code = stdout.channel.recv_exit_status()
            client.close()
            return code, out, err
        except Exception as e:
            last = e
            client.close()
    raise Fail(f"SSH 连接失败：{last}", stage="ssh")


def safe_name(value, label):
    if not value or not SAFE.match(value):
        raise Fail(f"{label} 只能包含字母、数字、点、下划线和短横线")
    return value


def infer_service(trace):
    m = TRACE_SERVICE.search(trace or "")
    return m.group(1) if m else ""


def resolve_dir(env, service, tag):
    env = env.lower()
    if env not in ENVS:
        raise Fail("环境只能是 deva、devb、devc、devd、deve")
    service = SERVICE_ALIASES.get(service.lower(), service)
    safe_name(service, "服务名")
    if ENVS[env]["tagged"]:
        if not tag:
            raise Fail(f"{env} 需要指定标签，例如 ztC")
        safe_name(tag, "标签")
        folder = f"{service}_{tag}"
    else:
        if tag:
            raise Fail(f"{env} 是主泳道，没有标签")
        folder = service
    return f"/home/fr/webServer/{folder}/logs", folder


def shell_quote(value):
    return "'" + value.replace("'", "'\"'\"'") + "'"


def remote_search(log_dir, service, keyword, context, limit):
    log_file = f"{service}.log"
    cmd = (
        f"dir={shell_quote(log_dir)}; "
        f"if [ ! -d \"$dir\" ]; then echo '__MISSING_DIR__'; ls -1 /home/fr/webServer 2>/dev/null | head -n 80; exit 2; fi; "
        f"cd \"$dir\" || exit 3; "
        f"if [ -f {shell_quote(log_file)} ]; then files={shell_quote(log_file)}; "
        f"else files=$(ls -1 *.log 2>/dev/null | head -n 20); fi; "
        f"if [ -z \"$files\" ]; then echo '__NO_LOG__'; ls -1 | head -n 40; exit 4; fi; "
        f"grep -n -F {('-C ' + str(context) + ' ') if context else ''}-- {shell_quote(keyword)} $files | head -n {int(limit)}"
    )
    return cmd


def cmd_status(cfg):
    saved = read_json(SESSION) if SESSION.exists() else {}
    alive = False
    if saved.get("token") and cfg.get("username") and saved.get("username") == cfg.get("username"):
        status, _ = request(cfg, "GET", "/api/v1/users/profile/", token=saved["token"])
        alive = status == 200
    return {
        "ok": True,
        "config": str(CONFIG),
        "configured": bool(cfg.get("username") and cfg.get("password")),
        "session": alive,
        "account": cfg.get("account"),
        "envs": {name: meta["ip"] for name, meta in ENVS.items()},
    }


def cmd_logs(cfg, args):
    env = (args.env or "").lower()
    keyword = args.trace or args.keyword
    if not keyword:
        raise Fail("请提供 --trace 或 --keyword")
    if any(ch in keyword for ch in "\r\n"):
        raise Fail("查询关键字不能包含换行")
    service = args.service or infer_service(keyword) or "order"
    log_dir, folder = resolve_dir(env, service, args.tag)
    service = SERVICE_ALIASES.get(service.lower(), service)
    asset, cached = find_asset(cfg, env, args.code)
    detail = asset_detail(cfg, asset["id"], args.code)
    account = pick_account(detail, cfg.get("account") or "hanglu")
    token = connection_token(cfg, asset, account, args.code)
    command = remote_search(log_dir, service, keyword, args.context, args.limit)
    exit_code, out, err = ssh_exec(cfg, token, command)
    lines = [line for line in out.splitlines() if line]
    missing = lines[:1] == ["__MISSING_DIR__"]
    no_log = lines[:1] == ["__NO_LOG__"]
    result = {
        "ok": exit_code == 0 and not missing and not no_log,
        "env": env,
        "asset": asset.get("name"),
        "address": asset.get("address") or ENVS[env]["ip"],
        "account": account.get("username") or account.get("name"),
        "service": service,
        "tag": args.tag or "",
        "dir": log_dir,
        "folder": folder,
        "keyword": keyword,
        "cachedLogin": cached,
        "exitCode": exit_code,
        "matched": 0 if missing or no_log else len(lines),
        "truncated": (not missing and not no_log and len(lines) >= args.limit),
        "lines": [] if missing or no_log else lines,
    }
    if missing:
        result["error"] = f"日志目录不存在：{log_dir}"
        result["candidates"] = lines[1:]
    elif no_log:
        result["error"] = f"目录中没有日志文件：{log_dir}"
        result["candidates"] = lines[1:]
    elif exit_code == 1 and not lines:
        result["ok"] = True
        result["error"] = "没有匹配到日志"
    elif exit_code not in (0, 1):
        result["error"] = (err or out or f"远程命令退出码 {exit_code}").strip()[:300]
    if err and not result.get("error"):
        result["stderr"] = err.strip()[:300]
    return result


def main():
    parser = argparse.ArgumentParser(description="JumpServer 测试环境日志查询")
    sub = parser.add_subparsers(dest="cmd")
    sub.add_parser("init")
    sub.add_parser("status")
    p_login = sub.add_parser("login")
    p_login.add_argument("--code")
    p_logs = sub.add_parser("logs")
    p_logs.add_argument("--env", required=True)
    p_logs.add_argument("--tag")
    p_logs.add_argument("--service")
    p_logs.add_argument("--trace")
    p_logs.add_argument("--keyword")
    p_logs.add_argument("--context", type=int, default=0)
    p_logs.add_argument("--limit", type=int, default=200)
    p_logs.add_argument("--code")
    sub.add_parser("logout")
    args = parser.parse_args()
    if not args.cmd:
        parser.print_help()
        return 1
    try:
        if args.cmd == "init":
            return emit({"ok": True, "config": init()})
        cfg = load_config()
        if args.cmd == "status":
            return emit(cmd_status(cfg))
        if args.cmd == "login":
            _, cached = session_token(cfg, args.code)
            return emit({"ok": True, "cached": cached, "username": cfg.get("username")})
        if args.cmd == "logout":
            if SESSION.exists():
                SESSION.unlink()
            return emit({"ok": True})
        if args.cmd == "logs":
            result = cmd_logs(cfg, args)
            return emit(result, 0 if result.get("ok") else 1)
        raise Fail(f"未知命令 {args.cmd}")
    except Fail as e:
        return emit({"ok": False, "error": str(e), **e.extra}, 1)


if __name__ == "__main__":
    sys.exit(main())
