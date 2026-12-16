#!/usr/bin/env python3
"""Scrumball Lite skill helper: credentials, refresh, MCP calls. Python 3.8+ stdlib only."""
import base64
import contextlib
import hashlib
import json
import os
import pathlib
import platform
import re
import socket
import stat
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

VERSION = "0.1.7"

# api：请求发到哪。正式环境走 api.kolmasters.com（和 api.scrumball.ai 是同一个后端，不经 Cloudflare；
#      api.scrumball.ai 国内访问有问题，12-02 WorkBuddy 里兑换连接码总失败）。
# resource：令牌绑定的地址，必须和插件申请授权时带的一样（插件 VITE_SB_OAUTH_ROOT + /mcp/server），
#      不随 api 变，不然服务器拒绝兑换。
# sites：用户登录在哪个站，给用户的链接就开在哪个站（三个站的登录不互通）。
ENVS = {
    "prod": {
        "api": "https://api.kolmasters.com",
        "resource": "https://api.scrumball.ai/mcp/server",
        "sites": {"com": "https://www.scrumball.com", "cn": "https://www.scrumball.cn", "ai": "https://www.scrumball.ai"},
    },
    "test": {
        "api": "https://api.coredesk.cc",
        "resource": "https://api.coredesk.cc/mcp/server",
        "sites": {"com": "https://www.coredesk.cc", "cn": "https://www.coredesk.cc", "ai": "https://www.coredesk.cc"},
    },
}

# 插件在 Chrome 商店的地址（和主站页脚同一个）。连接文字只能在插件里生成，还没连接时交给 AI 转告用户；
# utm_source 用来在商店后台区分从 AI 这边来的安装
PLUGIN_URL = "https://chromewebstore.google.com/detail/scrumball-lite/eajjholbfflapmaiiodeohaiabfmgjne?utm_source=ai_skill"
# 这些错误说明要去插件里（重新）生成连接文字，输出里附上 plugin_url
_NEEDS_PLUGIN = ("not_connected", "connection_expired")

TOKEN_TIMEOUT = 30  # 令牌、吊销、用户信息
MCP_TIMEOUT = 60  # MCP 调用
VERSION_TIMEOUT = 5  # 查 version.json
DOWNLOAD_TIMEOUT = 15  # 自动更新时下载每个文件
MAX_RETRY_AFTER = 20
REFRESH_MARGIN = 300


class SblError(Exception):
    def __init__(self, code, message="", **extra):
        super().__init__(message or code)
        self.code = code
        self.message = message or code
        self.extra = extra  # 额外的输出字段，比如 cannot_save 的 code_used


# ---------------------------------------------------------------- connection code

def decode_code(code):
    if not isinstance(code, str) or not code.startswith("sbl1."):
        raise SblError("bad_code", "The connection code is not valid.")
    payload = code[len("sbl1."):].strip()
    try:
        raw = base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4))
        data = json.loads(raw.decode("utf-8"))
    except Exception:
        raise SblError("bad_code", "The connection code is not valid.")
    if not isinstance(data, dict):
        raise SblError("bad_code", "The connection code is not valid.")
    env = data.get("e")
    client_id = data.get("c")
    refresh_token = data.get("r")
    if env not in ENVS or not client_id or not refresh_token:
        raise SblError("bad_code", "The connection code is not valid.")
    site = data.get("w")
    if site not in ENVS[env]["sites"]:
        site = "com"
    scopes = data.get("s")
    if not isinstance(scopes, list):
        scopes = []
    return {
        "env": env,
        "client_id": str(client_id),
        "refresh_token": str(refresh_token),
        "scopes": [str(s) for s in scopes],
        "site": site,
    }


# ---------------------------------------------------------------- credential files

def home_dir():
    override = os.environ.get("SCRUMBALL_LITE_HOME")
    return pathlib.Path(override) if override else pathlib.Path.home() / ".scrumball-lite"


def _creds_path():
    return home_dir() / "credentials.json"


def load_creds():
    """Read the credentials file; brief retries for a half-written file or a Windows sharing violation."""
    for attempt in range(5):
        try:
            with open(_creds_path(), "r", encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, dict) else None
        except FileNotFoundError:
            return None
        except (PermissionError, ValueError):
            if attempt < 4:
                time.sleep(0.05)
        except OSError:
            return None
    return None


def _write_in_place(path, text):
    """直接覆盖写，不用「临时文件 + 改名」：WorkBuddy 这类沙箱里，沙箱外目录的删除、改名要用户审批（命令拿到
    PermissionError，批准后整条命令重跑，一次性的连接码就白用了），写文件不拦（12-03 实测）。
    写到一半时别的进程读到坏 JSON 会重试（load_creds）；写的一方都在 _file_lock 里。Windows 上文件被别的进程
    占用时重试。"""
    for attempt in range(20):
        try:
            fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            break
        except PermissionError:
            if os.name != "nt" or attempt == 19:
                raise
            time.sleep(0.05)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    with contextlib.suppress(OSError):
        os.chmod(str(path), 0o600)


def save_creds(creds):
    home = home_dir()
    home.mkdir(parents=True, exist_ok=True)
    with contextlib.suppress(OSError):
        os.chmod(str(home), 0o700)
    _write_in_place(_creds_path(), json.dumps(creds, ensure_ascii=False))


def check_writable():
    """兑换连接码之前先确认凭证存得下：码只能用一次，存不下就别动它。只追加打开，不改已有内容。"""
    home = home_dir()
    try:
        home.mkdir(parents=True, exist_ok=True)
        os.close(os.open(str(_creds_path()), os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600))
    except OSError:
        raise SblError("cannot_save", "Cannot write to %s (sandbox or file permissions). "
                       "The connection code was NOT used: allow writing there, then run connect again with the same code."
                       % home, code_used=False)


def update_creds(**fields):
    """Merge fields into the on-disk credentials under the lock (never clobbers a fresh refresh token)."""
    with _file_lock():
        cur = load_creds()
        if not cur:
            return None
        cur.update(fields)
        save_creds(cur)
        return cur


def delete_creds():
    """清空成 {}，不删文件（沙箱里删除要审批）；load_creds 读到空对象就是没连接。"""
    with contextlib.suppress(OSError):
        _write_in_place(_creds_path(), "{}")


@contextlib.contextmanager
def _file_lock(name="credentials.lock"):
    home = home_dir()
    home.mkdir(parents=True, exist_ok=True)
    fd = os.open(str(home / name), os.O_RDWR | os.O_CREAT, 0o600)
    try:
        if os.name == "nt":
            import msvcrt
            while True:
                try:
                    msvcrt.locking(fd, msvcrt.LK_LOCK, 1)
                    break
                except OSError:
                    time.sleep(0.1)
        else:
            import fcntl
            fcntl.flock(fd, fcntl.LOCK_EX)
        try:
            yield
        finally:
            if os.name == "nt":
                import msvcrt
                with contextlib.suppress(OSError):
                    os.lseek(fd, 0, 0)
                    msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(fd, fcntl.LOCK_UN)
    finally:
        os.close(fd)


# ---------------------------------------------------------------- HTTP

def _api(creds):
    return ENVS[creds["env"]]["api"]


def _mcp_url(creds):
    return _api(creds) + "/mcp/server"


def _resource(creds):
    return ENVS[creds["env"]]["resource"]


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Never follow redirects: the Authorization header must not travel to another host."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def build_http_opener(use_proxy=True):
    handlers = [_NoRedirect()]
    if not use_proxy:
        handlers.append(urllib.request.ProxyHandler({}))
    return urllib.request.build_opener(*handlers)


_opener = None


class ReadTimeout(OSError):
    """The server accepted the connection but did not answer in time (never retried)."""


def http_request(url, method="GET", headers=None, data=None, timeout=None):
    """Return (status, headers, body_bytes). Connection failures raise OSError, read timeouts ReadTimeout."""
    global _opener
    if _opener is None:
        _opener = build_http_opener()
    # api.scrumball.ai 前面的 Cloudflare 拦 Python 默认的 Python-urllib 标识（403 / Error 1010），
    # 请求到不了 Scrumball，所以每个请求都带自己的 User-Agent（12-01 实测）。
    # 后端靠 UA 里的 scrumball-lite/<版本> 判断版本新旧（太旧回 skill_outdated），格式不能改。
    hdrs = {"User-Agent": "scrumball-lite/%s (+https://www.scrumball.com)" % VERSION}
    hdrs.update(headers or {})
    req = urllib.request.Request(url, data=data, method=method, headers=hdrs)
    try:
        with _opener.open(req, timeout=timeout or TOKEN_TIMEOUT) as resp:
            return resp.status, resp.headers, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.headers, e.read()
    except urllib.error.URLError as e:  # failed while connecting / sending
        raise OSError(str(e.reason))
    except socket.timeout:  # failed while waiting for the answer
        raise ReadTimeout("timed out")


def _post_form(url, form):
    body = urllib.parse.urlencode(form).encode()
    return http_request(url, "POST", {"Content-Type": "application/x-www-form-urlencoded",
                                      "Accept": "application/json"}, body)


def _json_or_empty(body):
    try:
        data = json.loads(body.decode("utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


# ---------------------------------------------------------------- refresh

def _exchange(creds):
    """Call the token endpoint with creds' refresh token. Returns new creds (not saved)."""
    form = {
        "grant_type": "refresh_token",
        "refresh_token": creds["refresh_token"],
        "client_id": creds["client_id"],
        "resource": _resource(creds),
    }
    try:
        status, _h, body = _post_form(_api(creds) + "/oAuth/token", form)
    except OSError:  # includes ReadTimeout
        raise SblError("server_unavailable", "Could not reach Scrumball.")
    data = _json_or_empty(body)
    if status >= 500:
        raise SblError("server_unavailable", "Scrumball is temporarily unavailable.")
    if status != 200 or not data.get("access_token"):
        if data.get("error") in ("invalid_grant", "invalid_client"):
            raise SblError("connection_expired", "The connection has expired or was already used.")
        raise SblError("server_unavailable", "Scrumball refused the token request.")
    new = dict(creds)
    new["refresh_token"] = data.get("refresh_token") or creds["refresh_token"]
    new["access_token"] = data["access_token"]
    new["expires_at"] = time.time() + int(data.get("expires_in") or 3600)
    scope = data.get("scope")
    if isinstance(scope, str) and scope.strip():
        new["scopes"] = scope.split()
    return new


def refresh(creds, force=False):
    if not force and creds.get("access_token") and creds.get("expires_at", 0) - time.time() >= REFRESH_MARGIN:
        return creds
    with _file_lock():
        on_disk = load_creds()
        if on_disk and on_disk.get("refresh_token") != creds.get("refresh_token"):
            return on_disk  # someone else already refreshed
        new = _exchange(on_disk or creds)
        try:
            save_creds(new)
        except OSError:
            raise SblError("cannot_save", "The connection was renewed but could not be saved to %s "
                           "(sandbox or file permissions). Allow writing there, then generate a new code in the plugin."
                           % home_dir(), code_used=True)
        return new


# ---------------------------------------------------------------- MCP

_initialized = False
_rpc_id = 0


def _parse_rpc_body(body, headers):
    ctype = (headers.get("Content-Type") or "") if headers else ""
    text = body.decode("utf-8", "replace")
    if "text/event-stream" in ctype:
        last = None
        for line in text.splitlines():
            if line.startswith("data:"):
                last = line[5:].strip()
        text = last or ""
    try:
        data = json.loads(text)
    except Exception:
        raise SblError("server_unavailable", "Scrumball returned a response that could not be read.")
    return data if isinstance(data, dict) else {}


def _mcp_post(creds, method, params):
    global _rpc_id
    _rpc_id += 1
    payload = json.dumps({"jsonrpc": "2.0", "id": _rpc_id, "method": method, "params": params}).encode()
    headers = {
        "Authorization": "Bearer " + creds["access_token"],
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
    }
    return http_request(_mcp_url(creds), "POST", headers, payload, timeout=MCP_TIMEOUT)


def rpc(creds, method, params):
    """Call the MCP endpoint. Returns the JSON-RPC `result`."""
    global _initialized
    cur = refresh(creds)
    used_401 = used_429 = used_5xx = used_init = False
    while True:
        try:
            status, headers, body = _mcp_post(cur, method, params)
        except ReadTimeout:
            raise SblError("server_unavailable", "Scrumball did not answer in time.")
        except OSError:  # could not connect: treated like a 5xx
            status, headers, body = 599, {}, b""
        if status == 401 and not used_401:
            used_401 = True
            cur = refresh(cur, force=True)
            continue
        if status == 401:
            raise SblError("connection_expired", "Scrumball rejected the connection.")
        if status == 403:
            blob = body.decode("utf-8", "replace") + (headers.get("WWW-Authenticate") or "")
            if "insufficient_scope" in blob:
                raise SblError("insufficient_scope", "This connection does not have the permission this tool needs.")
            raise SblError("insufficient_scope", "Scrumball refused this request.")
        if status == 429:
            if used_429:
                raise SblError("rate_limited", "Scrumball is rate limiting this connection.")
            used_429 = True
            try:
                wait = int(headers.get("Retry-After") or MAX_RETRY_AFTER)
            except (TypeError, ValueError):
                wait = MAX_RETRY_AFTER
            if wait > MAX_RETRY_AFTER:
                raise SblError("rate_limited", "Scrumball asks to wait %d seconds before the next request." % wait)
            time.sleep(wait)
            continue
        if status >= 500:
            if used_5xx:
                raise SblError("server_unavailable", "Scrumball is temporarily unavailable.")
            used_5xx = True
            continue
        if 300 <= status < 400:
            raise SblError("server_unavailable", "Scrumball answered with an unexpected redirect.")
        data = _parse_rpc_body(body, headers)
        err = data.get("error")
        if isinstance(err, dict):
            if _is_outdated(err):
                raise _outdated_error(err)
            msg = str(err.get("message") or "")
            if "initializ" in msg.lower() and not _initialized and not used_init:
                used_init = True
                _initialized = True
                _mcp_post(cur, "initialize", {
                    "protocolVersion": "2025-06-18",
                    "capabilities": {},
                    "clientInfo": {"name": "scrumball-lite", "version": VERSION},
                })
                continue
            raise SblError("rpc_error", msg or "Scrumball returned an error.")
        return data.get("result")


# 后端不再接受这个版本时（只拦 tools/list、tools/call）回 HTTP 200 + JSON-RPC error：code -32010，
# data = {reason: "skill_outdated", min_version, current_version, install_url}。两个条件满足一个就算。
OUTDATED_RPC_CODE = -32010


def _is_outdated(err):
    data = err.get("data")
    return err.get("code") == OUTDATED_RPC_CODE or (isinstance(data, dict) and data.get("reason") == "skill_outdated")


def _outdated_error(err):
    """main 收到它会先自动更新、用新代码重试一次；还不行才交给 AI。错误里的 install_url 不用：
    给 AI 的地址由 main 按 ENVS 里的官方站点给，代码也只从那里下载。"""
    extra = {}
    data = err.get("data") if isinstance(err.get("data"), dict) else {}
    if isinstance(data.get("min_version"), str) and _VERSION_RE.fullmatch(data["min_version"]):
        extra["min_version"] = data["min_version"]
    return SblError("skill_outdated", "This version of the Scrumball Lite skill (%s) is too old for Scrumball and "
                    "could not update itself. Update it by following install_url, then run the command again." % VERSION,
                    **extra)


# ---------------------------------------------------------------- links

_LINK_RE = re.compile(r"https://www\.(?:scrumball\.com|scrumball\.cn|scrumball\.ai|coredesk\.cc)[^\s\"'<>)\]\\]*")
_UTM = "utm_source=scrumball-lite&utm_medium=ai"


def rewrite_links(text, env, site):
    def fix(m):
        raw = m.group(0)
        # the link ends at the first non-ASCII character (e.g. a Chinese full stop right after it)
        cut = next((i for i, ch in enumerate(raw) if ord(ch) > 126), len(raw))
        url, rest = raw[:cut], raw[cut:]
        parts = urllib.parse.urlsplit(url)
        netloc = parts.netloc
        if env == "prod" and netloc == "www.scrumball.com" and site in ENVS["prod"]["sites"]:
            netloc = urllib.parse.urlsplit(ENVS["prod"]["sites"][site]).netloc
        query = parts.query
        if "utm_source=" not in query:
            query = (query + "&" if query else "") + _UTM
        return urllib.parse.urlunsplit((parts.scheme, netloc, parts.path, query, parts.fragment)) + rest
    return _LINK_RE.sub(fix, text)


def _rewrite_value(value, env, site):
    if isinstance(value, str):
        return rewrite_links(value, env, site)
    if isinstance(value, list):
        return [_rewrite_value(v, env, site) for v in value]
    if isinstance(value, dict):
        return {k: _rewrite_value(v, env, site) for k, v in value.items()}
    return value


# ---------------------------------------------------------------- commands

DAY = 86400


def _require_creds():
    creds = load_creds()
    if not creds or not creds.get("refresh_token") or creds.get("env") not in ENVS:
        raise SblError("not_connected", "Not connected on this computer yet. Install the Scrumball Lite browser extension "
                       "(plugin_url) if it is not installed, click \"Connect my AI\" in it, and paste the generated text here.")
    return creds


def _tool_def(t):
    """Full definition kept in the cache (annotations and _meta included)."""
    return {"name": t.get("name"), "description": t.get("description"), "inputSchema": t.get("inputSchema"),
            "annotations": t.get("annotations") or {}, "_meta": t.get("_meta") or {}}


def _meta_value(meta, suffix):
    """Look up a `<prefix>/<suffix>` key in _meta without assuming the server's prefix."""
    if not isinstance(meta, dict):
        return None
    for key in ("scrumball/" + suffix, suffix):
        if key in meta:
            return meta[key]
    for key, value in meta.items():
        if isinstance(key, str) and key.endswith("/" + suffix):
            return value
    return None


def _first_sentence(text, limit=120):
    text = (text or "").strip()
    m = re.search(r"[.!?。！？](\s|$)", text)
    if m:
        text = text[:m.start() + 1]
    return text[:limit]


def _tool_row(t):
    ann = t.get("annotations") or {}
    return {"name": t.get("name"), "summary": _first_sentence(t.get("description")),
            "read_only": ann.get("readOnlyHint") is True,
            "consuming": _meta_value(t.get("_meta"), "consuming") is True,
            "cost_units": _meta_value(t.get("_meta"), "costUnits")}


def _fetch_tools(creds):
    result = rpc(creds, "tools/list", {})
    tools = [_tool_def(t) for t in ((result or {}).get("tools") or []) if isinstance(t, dict)]
    update_creds(tools=tools, tools_at=time.time())
    return tools


def _revoke(creds):
    """Revoke a refresh token; True only if the server says it was revoked."""
    try:
        status, _h, body = _post_form(_api(creds) + "/oAuth/revoke", {
            "token": creds.get("refresh_token", ""),
            "token_type_hint": "refresh_token",
            "client_id": creds.get("client_id", ""),
        })
        return status == 200 and _json_or_empty(body).get("revoked") is True
    except (OSError, KeyError):
        return False


def _fetch_account(creds):
    try:
        status, _h, body = http_request(_api(creds) + "/oAuth/userinfo", "GET",
                                        {"Authorization": "Bearer " + creds["access_token"],
                                         "Accept": "application/json"})
    except OSError:
        return {}
    if status != 200:
        return {}
    info = _json_or_empty(body)
    # kolapi OAuth/Userinfo.php: `email` is the company main account's, the person who authorized is `operator_email`
    return {"email": info.get("operator_email") or info.get("email"),
            "company": info.get("company_name") or info.get("name"),
            "is_main": info.get("is_main")}


def cmd_connect(args):
    if len(args) != 1:
        raise SblError("bad_code", "Usage: connect <code>")
    d = decode_code(args[0])
    code_hash = hashlib.sha256(args[0].strip().encode("utf-8")).hexdigest()
    check_writable()  # 存不下就别兑换：码只能用一次
    with _file_lock():
        old = load_creds()
        if old and old.get("refresh_token") and old.get("last_code_sha256") == code_hash:
            return {"ok": True, "already_connected": True, "account": old.get("account") or {},
                    "scopes": old.get("scopes", []), "tools": len(old.get("tools") or [])}
        fresh = {"env": d["env"], "site": d["site"], "client_id": d["client_id"],
                 "refresh_token": d["refresh_token"], "access_token": "", "expires_at": 0,
                 "scopes": d["scopes"]}
        # redeem the new code first (not via refresh(): it would hand back the old credentials);
        # if this fails the old connection is left exactly as it was
        creds = _exchange(fresh)
        creds["last_code_sha256"] = code_hash
        creds["account"] = _fetch_account(creds) if "userinfo" in creds.get("scopes", []) or "userinfo" in d["scopes"] else {}
        try:
            save_creds(creds)
        except OSError:
            raise SblError("cannot_save", "The connection code was used, but the credentials could not be saved to %s "
                           "(sandbox or file permissions). Allow writing there, then generate a new code in the plugin."
                           % home_dir(), code_used=True)
        if old and old.get("env") in ENVS and old.get("refresh_token"):
            _revoke(old)  # best effort, after the new tokens are on disk
    out = {"ok": True, "account": creds["account"], "scopes": creds.get("scopes", []), "tools": 0}
    try:
        out["tools"] = len(_fetch_tools(creds))
    except SblError as e:
        # skill_outdated 也只给 warning：连接码已经兑换、存好了，更新检查刚在连接前做过，重跑也没用
        out["warning"] = e.code
        if e.code == "skill_outdated":
            out["install_url"] = _install_url(_site_base(creds["env"], creds.get("site")))
    return out


def cmd_status(args):
    creds = load_creds()
    if not creds or not creds.get("refresh_token"):
        return {"ok": True, "connected": False, "plugin_url": PLUGIN_URL}
    return {"ok": True, "connected": True, "env": creds.get("env"), "site": creds.get("site"),
            "scopes": creds.get("scopes", []),
            "expires_in": max(0, int(creds.get("expires_at", 0) - time.time())),
            "account": creds.get("account") or {}}


def cmd_tools(args):
    creds = _require_creds()
    names = [a for a in args if not a.startswith("--")]
    cached = creds.get("tools")
    if "--refresh" not in args and cached and time.time() - creds.get("tools_at", 0) < DAY:
        tools = cached
    else:
        tools = _fetch_tools(creds)
    if names:
        for t in tools:
            if t.get("name") == names[0]:
                return {"ok": True, "tool": {k: t.get(k) for k in ("name", "description", "inputSchema", "annotations", "_meta")}}
        raise SblError("bad_args", "No tool named %s. Run `tools` to list the available tools." % names[0])
    return {"ok": True, "tools": [_tool_row(t) for t in tools]}


def cmd_call(args):
    global _stdin_data
    if not args:
        raise SblError("bad_args", "Usage: call <tool> [<json> | -]")
    creds = _require_creds()
    raw = "{}"
    if len(args) > 1:
        if args[1] == "-":
            raw = _stdin_data = sys.stdin.read()
        else:
            raw = args[1]
    try:
        arguments = json.loads(raw)
    except ValueError:
        raise SblError("bad_args", "The arguments must be valid JSON.")
    if not isinstance(arguments, dict):
        raise SblError("bad_args", "The arguments must be a JSON object.")
    result = rpc(creds, "tools/call", {"name": args[0], "arguments": arguments})
    result = _rewrite_value(result, creds["env"], creds.get("site", "com"))
    return {"ok": True, "result": result}


def cmd_disconnect(args):
    with _file_lock():
        creds = load_creds()
        revoked = False
        if creds and creds.get("env") in ENVS:
            revoked = _revoke(creds)
        delete_creds()
    return {"ok": True, "revoked": revoked}


COMMANDS = {"connect": cmd_connect, "status": cmd_status, "tools": cmd_tools,
            "call": cmd_call, "disconnect": cmd_disconnect}


# ---------------------------------------------------------------- self update
#
# 0.1.7 起脚本自己更新，不再靠 AI 看到 update_available 后自觉去更新（12-10 验收：0.1.3 的输出里带着
# update_available，AI 没去更新，之后照旧用旧版调了 23 次工具）。
#
# 安全：和第一次照 install.md 安装是同一个信任级别——
#   - 只从 ENVS 里写死的官方站点、固定路径 /ai/scrumball-lite/ 下载 version.json 和文件；服务器返回内容里的
#     任何网址（version.json 里的、skill_outdated 错误里的 install_url）一概不用；不跟随重定向（_NoRedirect）。
#   - 只下载这份代码认识的文件（_UPDATABLE），每个都要和同一站点 version.json 里的 sha256 一致。
#   - 全部核对通过才替换；替换之前不执行下载的任何内容；替换后的文件权限和原来一致。
#   - 新代码要能在这台电脑的 Python 上运行：先看 version.json 的 "python" 要求，再只编译（不执行）新 sbl.py。
#   - 只从凭证里那个环境的站点更新，不跨环境；connect 兑换之前，连接码还没验证过，不能让它决定从哪个站下载。
# 只更新安装好的副本：安装目录里有 install.md 第 3 步装进去的 version.json。开发源码树（没有 version.json）、
# scrumball-web 里的发布目录（在 git 工作树里、带 install.md）都不算。
# 任何一步失败（网络、核对不符、没有写权限、沙箱拦了）都不改已装的文件，原命令照常执行，输出退回 update_available。
# 万一替换到一半失败、回滚也失败，下次检查时发现装好的文件和线上同版本的对不上，会重新下载修好。

SKILL_DIR = pathlib.Path(__file__).resolve().parent.parent  # 安装目录：SKILL.md、scripts/sbl.py、version.json
_SKILL_PATH = "/ai/scrumball-lite/"
# 自动更新只换这两个文件（和 publish.py 的 VERIFIED 一致），version.json 最后换。新版本的 version.json 多了
# 或少了文件就不自动更新，退回 update_available，让 AI 照 install.md 手动装。
_UPDATABLE = ("scripts/sbl.py", "SKILL.md")
_TMP_SUFFIX = ".sbl-update"
NO_AUTO_UPDATE_ENV = "SCRUMBALL_LITE_NO_AUTO_UPDATE"
_UPDATED_ENV = "SCRUMBALL_LITE_UPDATED_FROM"  # 更新后重跑时带上旧版本号；带着它的进程不再查、不再更新，防止循环
_CHECKS_UPDATE = ("connect", "status", "tools", "call")  # call 只带上已知的 update_available，见 _check_before
_VERSION_RE = re.compile(r"[0-9]+(?:\.[0-9]+)*")
_SHA256_RE = re.compile(r"[0-9a-f]{64}")
_PYTHON_SPEC_RE = re.compile(r">=\s*([0-9]+(?:\.[0-9]+)*)")
_STATE_FIELDS = ("latest", "python_too_old", "needs_python")
_stdin_data = None  # `call <工具> -` 读到的参数；重跑时原样交给新进程


def _vtuple(v):
    try:
        return tuple(int(x) for x in str(v).split("."))
    except ValueError:
        return (0,)


def _site_base(env, site):
    sites = ENVS[env]["sites"]
    return sites.get(site) or sites["com"]


def _install_url(base):
    return base + _SKILL_PATH + "install.md"


def _update_target(cmd, args):
    """(环境, 站点)：只用凭证里那个环境的官方站点。connect 兑换之前连接码还没验证过：只有码的环境和现有凭证的
    相同才查；没有凭证或者环境不同一律不查（一段 e=test 的假码不能把正式用户的 skill 换成测试站的版本）。
    兑换成功后由 _after_command 把「今天查过」清零，接下来的命令按新凭证的环境查。"""
    creds = load_creds()
    if not creds or creds.get("env") not in ENVS:
        return None
    if cmd == "connect":
        try:
            code = decode_code(args[0]) if len(args) == 1 else None
        except SblError:
            code = None
        if not code or code["env"] != creds["env"]:
            return None
    return creds["env"], _site_base(creds["env"], creds.get("site"))


def _is_installed_copy():
    """有 version.json，又不是 scrumball-web 里的发布目录（publish.py 生成，带 install.md，在 git 工作树里）。"""
    if not (SKILL_DIR / "version.json").is_file() or (SKILL_DIR / "install.md").exists():
        return False
    return not any((p / ".git").exists() for p in [SKILL_DIR] + list(SKILL_DIR.parents))


def _auto_update_on():
    return os.environ.get(NO_AUTO_UPDATE_ENV, "") in ("", "0") and _is_installed_copy()


# ---- 每个安装目录各记各的检查结果（~/.scrumball-lite/update-state.json）。同一台电脑上可能装了好几份
# （Claude Code、WorkBuddy……）：记在共用的凭证里时，一份更新完，别的当天就不查了。按目录分开记，每份每天查一次；
# 记下环境，换了环境就当没查过。不放在安装目录里：那里可能不让写，失败了也得记住，免得每条命令都重试。

def _state_path():
    return home_dir() / "update-state.json"


def _read_state_file():
    try:
        with open(str(_state_path()), "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _load_update_state():
    entry = _read_state_file().get(str(SKILL_DIR))
    return entry if isinstance(entry, dict) else {}


def _save_update_state(entry):
    """记下（entry 为 None 时清掉）这个安装目录的检查结果。"""
    with _file_lock("update.lock"):
        data = _read_state_file()
        if entry is None:
            data.pop(str(SKILL_DIR), None)
        else:
            data[str(SKILL_DIR)] = entry
        _write_in_place(_state_path(), json.dumps(data, ensure_ascii=False))


# ---- 下载、核对

def _fetch_manifest(base):
    """官方站点的 version.json：(内容, 原始字节)。拿不到或格式不对是 (None, None)。"""
    try:
        status, _h, body = http_request(base + _SKILL_PATH + "version.json", "GET",
                                        {"Accept": "application/json"}, timeout=VERSION_TIMEOUT)
    except OSError:
        return None, None
    data = _json_or_empty(body) if status == 200 else {}
    version = data.get("version")
    if not isinstance(version, str) or not _VERSION_RE.fullmatch(version):
        return None, None
    return data, body


def _python_ok(manifest):
    """version.json 的 "python"（publish.py 写的 ">=3.8"）和这台电脑的 Python 比。没写算满足，看不懂算不满足。"""
    spec = manifest.get("python")
    if spec is None:
        return True
    m = _PYTHON_SPEC_RE.fullmatch(str(spec).strip())
    return bool(m) and tuple(sys.version_info[:3]) >= _vtuple(m.group(1))


def _download_verified(base, manifest):
    """从同一个官方站点下载 _UPDATABLE 里的文件，逐个核对 sha256。全部对上才返回 {相对路径: 内容}，否则 None。"""
    files = manifest.get("files")
    if not isinstance(files, dict) or set(files) != set(_UPDATABLE):
        return None
    blobs = {}
    for rel in _UPDATABLE:
        want = files[rel]
        if not isinstance(want, str) or not _SHA256_RE.fullmatch(want):
            return None
        try:
            status, _h, body = http_request(base + _SKILL_PATH + rel, "GET", {}, timeout=DOWNLOAD_TIMEOUT)
        except OSError:
            return None
        if status != 200 or hashlib.sha256(body).hexdigest() != want:
            return None
        blobs[rel] = body
    return blobs


def _local_sha256(rel):
    try:
        return hashlib.sha256((SKILL_DIR / rel).read_bytes()).hexdigest()
    except OSError:
        return None


def _installed_manifest():
    try:
        data = json.loads((SKILL_DIR / "version.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _code_matches(manifest):
    files = manifest.get("files")
    return isinstance(files, dict) and all(_local_sha256(rel) == files.get(rel) for rel in _UPDATABLE)


def _matches(manifest):
    """装好的副本和 manifest 一致：两个文件的 sha256 对得上，version.json 的 version、files 也一样。"""
    local = _installed_manifest()
    return _code_matches(manifest) and local.get("version") == manifest.get("version") \
        and local.get("files") == manifest.get("files")


# ---- 替换

def _write_new_file(path, data, mode):
    """写临时文件。同名的先删掉（可能是别人放的软链接），再用 O_CREAT|O_EXCL 新建：遇到软链接直接失败，不会顺着
    写到别处。权限在文件描述符上设。O_BINARY：Windows 上不加会把 \n 写成 \r\n，sha256 就对不上了。"""
    with contextlib.suppress(FileNotFoundError):
        os.unlink(str(path))
    fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0), 0o600)
    with os.fdopen(fd, "wb") as f:
        if hasattr(os, "fchmod"):
            os.fchmod(f.fileno(), mode)
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    if not hasattr(os, "fchmod"):  # Windows：只有只读标记，按路径设（刚用 O_EXCL 建的，不是软链接）
        os.chmod(str(path), mode)


def _replace_file(src, dst):
    """os.replace。Windows 上文件被别的进程（杀毒、编辑器）占着时拿到 PermissionError，等一下再试；
    别的系统上 PermissionError 就是真没权限（或者沙箱拦了），不重试。"""
    for attempt in range(10):
        try:
            return os.replace(src, dst)
        except PermissionError:
            if os.name != "nt" or attempt == 9:
                raise
            time.sleep(0.05)


def _swap_in(blobs):
    """新文件先全部写到同目录的临时文件（权限和原文件一样），再逐个 os.replace 原子替换，version.json 最后换。
    中途换不下去就把已经换掉的换回原样。成功返回 True。"""
    order = list(_UPDATABLE) + ["version.json"]
    targets = [SKILL_DIR / rel for rel in order]
    temps = [t.with_name(t.name + _TMP_SUFFIX) for t in targets]
    old = {}
    done = []
    try:
        for rel, target, tmp in zip(order, targets, temps):
            old[target] = (target.read_bytes(), stat.S_IMODE(os.stat(str(target)).st_mode))
            _write_new_file(tmp, blobs[rel], old[target][1])
        for target, tmp in zip(targets, temps):
            _replace_file(str(tmp), str(target))
            done.append(target)
        return True
    except OSError:
        for target, tmp in zip(targets, temps):
            if target in done:
                with contextlib.suppress(OSError):
                    _write_new_file(tmp, *old[target])
                    _replace_file(str(tmp), str(target))
            with contextlib.suppress(OSError):
                os.unlink(str(tmp))
        return False


def _try_update(base, manifest, raw, info):
    """线上版本更新，或者同版本但装好的文件和线上对不上（替换到一半失败留下的）时，下载、核对、换上。
    返回 True 表示该用换上的新代码重跑这条命令。失败时已装的文件原样不动；新版本在这个 Python 上跑不了时
    在 info 里记下 python_too_old（和 needs_python）。"""
    if not manifest or not _auto_update_on():
        return False
    newer = _vtuple(manifest["version"]) > _vtuple(VERSION)
    same = _vtuple(manifest["version"]) == _vtuple(VERSION)
    if not newer and not (same and not _matches(manifest)):
        return False  # 已是最新；本地比线上还新时不往回换
    if not _python_ok(manifest):
        info["python_too_old"] = platform.python_version()
        info["needs_python"] = str(manifest.get("python"))
        return False
    blobs = _download_verified(base, manifest)
    if blobs is None:
        return False
    try:  # 只编译、不执行：这个 Python 解析不了的代码换上以后脚本再也跑不起来，也没法自己修好
        compile(blobs["scripts/sbl.py"], "sbl.py", "exec", dont_inherit=True)
    except (SyntaxError, ValueError):
        info["python_too_old"] = platform.python_version()
        return False
    blobs["version.json"] = raw  # 原样存下，install.md 第 4 步的核对命令照样能用
    with _file_lock("update.lock"):  # 同时运行的几条命令不一起换文件
        # 等锁的时候别的进程可能已经换好了：一致就不再换；本地比线上还新就不往回换
        if _matches(manifest):
            return newer
        installed = _installed_manifest().get("version")
        if isinstance(installed, str) and _vtuple(installed) > _vtuple(manifest["version"]):
            return False
        code_changed = not _code_matches(manifest)
        return _swap_in(blobs) and (newer or code_changed)


def _rerun(argv):
    """用刚换上的新代码重跑这条命令，新进程的输出就是这条命令的输出。返回它的退出码；起不来返回 None。
    用子进程不用 os.execv：Windows 上 execv 是另起一个进程、当前进程马上退出，调用方等不到新进程的输出和退出码。"""
    env = dict(os.environ)
    env[_UPDATED_ENV] = VERSION
    cmd = [sys.executable, str(SKILL_DIR / "scripts" / "sbl.py")] + list(argv)
    try:
        if _stdin_data is None:
            return subprocess.call(cmd, env=env)
        env["PYTHONIOENCODING"] = "utf-8"
        return subprocess.run(cmd, env=env, input=_stdin_data.encode("utf-8")).returncode
    except Exception:
        return None


def _check_before(argv):
    """命令运行前查更新：connect 每次都查（在兑换连接码之前，只在码和凭证同一个环境时），status / tools 每个安装目录
    一天最多一次。有新版就装上、用新代码重跑这条命令，返回它的退出码；否则返回 update_available 要用的信息。
    出什么错都安静地往下走。
    call 前不查也不换文件：WorkBuddy 这类沙箱拦了改名，用户批准后会把整条命令拿到沙箱外重跑，沙箱里那次已经
    调过工具，就会调两次。SKILL.md 规矩 1 要求调用前先运行 tools，更新在那一步做；后端嫌版本旧时被拒的那次调用
    没执行，那条路（_update_for_outdated）照旧更新、重试。"""
    info = {}
    try:
        target = _update_target(argv[0], argv[1:])
        if not target:
            return info
        info["env"], info["base"] = target
        if argv[0] != "connect":
            entry = _load_update_state()
            fresh = entry.get("env") == info["env"]
            if fresh:
                info.update({k: entry[k] for k in _STATE_FIELDS if entry.get(k)})
            if argv[0] == "call" or (fresh and time.time() - entry.get("checked_at", 0) < DAY):
                return info
        manifest, raw = _fetch_manifest(info["base"])
        info["checked_at"] = time.time()
        if manifest:
            for k in _STATE_FIELDS:
                info.pop(k, None)
            info["latest"] = manifest["version"]
        if _try_update(info["base"], manifest, raw, info):
            rc = _rerun(argv)
            if rc is not None:
                return rc
            info["updated"] = {"from": VERSION, "to": manifest["version"]}  # 文件已换新，这次只能用旧代码跑完
    except Exception:
        pass
    return info


def _update_for_outdated(argv):
    """后端说这个版本太旧：不管今天查没查过，马上查、马上更新，成功就用新代码重跑一次，返回退出码。"""
    try:
        target = _update_target(argv[0], argv[1:])
        if target:
            manifest, raw = _fetch_manifest(target[1])
            if _try_update(target[1], manifest, raw, {}):
                return _rerun(argv)
    except Exception:
        pass
    return None


def _after_command(out, rc, cmd, info):
    """记下这个安装目录查过的结果；自动更新没成功时附上 update_available。connect 成功但兑换前没查（没有连接，
    或者换了环境）时把「今天查过」清零，接下来的命令按新凭证的环境查。"""
    try:
        if info.get("checked_at"):
            entry = {"env": info.get("env") or (load_creds() or {}).get("env"), "checked_at": info["checked_at"]}
            entry.update({k: str(info[k]) for k in _STATE_FIELDS if info.get(k)})
            _save_update_state(entry)
        elif cmd == "connect" and rc == 0:
            _save_update_state(None)
        latest = info.get("latest")
        if rc == 0 and "skill_updated" not in out and info.get("base") and latest \
                and _vtuple(latest) > _vtuple(VERSION):
            notice = {"version": latest}
            if info.get("python_too_old"):  # 这台电脑的 Python 跑不了新版本：不给安装地址，照着装也跑不起来
                notice["python_too_old"] = info["python_too_old"]
                if info.get("needs_python"):
                    notice["needs_python"] = info["needs_python"]
            else:
                notice["install_url"] = _install_url(info["base"])
            out["update_available"] = notice
    except Exception:
        pass


def main(argv):
    if hasattr(sys.stdout, "reconfigure"):  # Windows consoles default to a legacy code page
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except (OSError, ValueError):
            pass
    if not argv or argv[0] not in COMMANDS:
        print(json.dumps({"ok": False, "error": "bad_args",
                          "message": "Usage: sbl.py connect|status|tools|call|disconnect"}))
        return 1
    updated_from = os.environ.get(_UPDATED_ENV, "")
    is_rerun = bool(_VERSION_RE.fullmatch(updated_from))  # 更新后重跑的这一次：不再查、不再更新
    info = {}
    if not is_rerun and argv[0] in _CHECKS_UPDATE:
        info = _check_before(argv)
        if isinstance(info, int):
            return info
    try:
        out = COMMANDS[argv[0]](argv[1:])
        rc = 0
    except SblError as e:
        if e.code == "skill_outdated" and not is_rerun:
            again = _update_for_outdated(argv)
            if again is not None:
                return again
        out = {"ok": False, "error": e.code, "message": e.message}
        out.update(e.extra)
        if e.code in _NEEDS_PLUGIN:
            out["plugin_url"] = PLUGIN_URL
        if e.code == "skill_outdated":
            with contextlib.suppress(Exception):
                out["install_url"] = _install_url(info.get("base") or _update_target(argv[0], argv[1:])[1])
        rc = 1
    except Exception as e:  # never leak a traceback with credentials in locals
        out = {"ok": False, "error": "server_unavailable", "message": "Unexpected error: %s" % type(e).__name__}
        rc = 1
    if is_rerun:
        out["skill_updated"] = {"from": updated_from, "to": VERSION}
        info = {"checked_at": time.time(), "latest": VERSION}  # 重跑前刚查过，最新的就是自己
    elif info.get("updated"):
        out["skill_updated"] = info["updated"]
    _after_command(out, rc, argv[0], info)
    print(json.dumps(out, ensure_ascii=False))
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
