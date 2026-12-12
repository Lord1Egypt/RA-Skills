#!/usr/bin/env python3
"""Scrumball Lite skill helper: credentials, refresh, MCP calls. Python 3.8+ stdlib only."""
import base64
import contextlib
import hashlib
import json
import os
import pathlib
import re
import socket
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

VERSION = "0.1.5"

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
def _file_lock():
    home = home_dir()
    home.mkdir(parents=True, exist_ok=True)
    fd = os.open(str(home / "credentials.lock"), os.O_RDWR | os.O_CREAT, 0o600)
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
        out["warning"] = e.code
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
    if not args:
        raise SblError("bad_args", "Usage: call <tool> [<json> | -]")
    creds = _require_creds()
    raw = "{}"
    if len(args) > 1:
        raw = sys.stdin.read() if args[1] == "-" else args[1]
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


def _vtuple(v):
    try:
        return tuple(int(x) for x in str(v).split("."))
    except ValueError:
        return (0,)


def _update_notice(out):
    """At most one version.json request per day; failures are silent."""
    try:
        creds = load_creds()
        if not creds or creds.get("env") not in ENVS:
            return
        site = ENVS[creds["env"]]["sites"].get(creds.get("site", "com"))
        if time.time() - creds.get("version_checked_at", 0) >= DAY:
            try:
                status, _h, body = http_request(site + "/ai/scrumball-lite/version.json", "GET", {}, timeout=5)
                latest = _json_or_empty(body).get("version") if status == 200 else None
            except OSError:
                latest = None
            fields = {"version_checked_at": time.time()}
            if latest:
                fields["latest_version"] = str(latest)
            creds = update_creds(**fields) or creds
        latest = creds.get("latest_version")
        if latest and _vtuple(latest) > _vtuple(VERSION):
            out["update_available"] = {"version": latest, "install_url": site + "/ai/scrumball-lite/install.md"}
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
    try:
        out = COMMANDS[argv[0]](argv[1:])
        rc = 0
    except SblError as e:
        out = {"ok": False, "error": e.code, "message": e.message}
        out.update(e.extra)
        if e.code in _NEEDS_PLUGIN:
            out["plugin_url"] = PLUGIN_URL
        rc = 1
    except Exception as e:  # never leak a traceback with credentials in locals
        out = {"ok": False, "error": "server_unavailable", "message": "Unexpected error: %s" % type(e).__name__}
        rc = 1
    if rc == 0 and argv[0] in ("status", "tools", "call"):
        _update_notice(out)
    print(json.dumps(out, ensure_ascii=False))
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
