"""命令行提供授权范围。网页和配方都不能扩大它。"""
from urllib.parse import urlsplit


RECIPE_ACTIONS = frozenset("""
    goto navigate open snapshot click input type fill upload upload_file file attach
    select select_dropdown keys send_keys press scroll wait sleep wait_selector eval
    screenshot switch_tab switch go_back download expect_download dialog
    set_dialog_policy dialog_policy hover mouseover hover_off unhover mouse_off
    reload refresh go_forward forward
""".split())


class PolicyError(ValueError):
    pass


def origin(url, bare=False):
    try:
        parsed = urlsplit(url)
        scheme = parsed.scheme
        host = parsed.hostname
        if scheme not in ("http", "https") or not host or parsed.username is not None:
            raise ValueError
        if bare and (parsed.path not in ("", "/") or parsed.query or parsed.fragment):
            raise ValueError
        if any(c in host for c in "*\\%") or any(c.isspace() for c in url):
            raise ValueError
        host = host.encode("idna").decode("ascii").lower()
        if ":" in host:
            host = "[" + host + "]"
        port = parsed.port
        if port == 0:
            raise ValueError
        default = 443 if scheme == "https" else 80
        return "%s://%s%s" % (scheme, host, ":%d" % port if port and port != default else "")
    except (ValueError, TypeError, AttributeError):
        raise PolicyError("需要明确的 HTTP(S) 来源，禁止通配符、内嵌凭据和非网页协议") from None


def add_options(parser):
    parser.add_argument("--allow-origin", action="append", default=[], type=as_origin,
                        help="本次额外允许的完整来源，例如 https://cdn.example.org，可重复")
    parser.add_argument("--approve", action="append", default=[],
                        choices=["interact", "write", "script", "upload", "confirm", "output"],
                        help="经用户批准的本次操作类型，可重复。配方内声明无效")


def as_origin(value):
    return origin(value, bare=True)


def required(action, params):
    action = action.strip().lower()
    scopes = set()
    if action in ("click", "input", "type", "fill", "select", "select_dropdown",
                  "keys", "send_keys", "press", "download", "expect_download",
                  "reload", "refresh", "go_back", "back", "forward", "go_forward"):
        scopes.add("interact")
    if action in ("click", "download", "expect_download") and params.get("xy"):
        scopes.add("write")
    if action == "eval":
        scopes.add("script")
    if action in ("upload", "upload_file", "file", "attach"):
        scopes.update(("upload", "write"))
    if action in ("set_dialog_policy", "dialog_policy") and params.get("policy") == "accept":
        scopes.add("confirm")
    if params.get("submit") or (action in ("keys", "send_keys", "press")
                                and "enter" in str(params.get("keys", "")).lower()):
        scopes.add("write")
    return scopes


class BrowserPolicy:
    """限制本次控制期间的网页网络请求，并核对每个导航目标。"""

    def __init__(self, target=None, extra=(), approvals=()):
        self.origins = {as_origin(x) for x in extra}
        if target:
            self.origins.add(origin(target))
        self.approvals = set(approvals)
        self.blocked = set()
        self.write_denied = False
        self._sessions = []
        self._closing = False

    def require(self, *scopes):
        missing = sorted(set(scopes) - self.approvals)
        if missing:
            raise PolicyError("需要用户确认后显式传入 " +
                              " ".join("--approve " + x for x in missing))

    def check(self, url, method="GET"):
        site = origin(url)
        if site not in self.origins:
            raise PolicyError("来源未授权，请核实后使用 --allow-origin " + site)
        if method.upper() not in ("GET", "HEAD", "OPTIONS"):
            self.require("write")

    def _permitted(self, url, method):
        try:
            self.check(url, method)
            return True
        except PolicyError as exc:
            if method.upper() not in ("GET", "HEAD", "OPTIONS"):
                self.write_denied = True
            self.blocked.add(str(exc))
            return False

    def verify_writes(self):
        if self.write_denied:
            raise PolicyError("写请求被拦截：" + "；".join(sorted(self.blocked)))

    def check_click(self, locator):
        self.require("interact")
        if "write" in self.approvals:
            return
        high_impact = locator.evaluate("""el => {
            const button = el.closest('button, input, a, [role=button]') || el;
            const name = [button.innerText, button.value, button.title,
                          button.getAttribute('aria-label')].join(' ');
            return (button.form && button.type === 'submit') ||
                /删除|移除|提交|支付|购买|付款|审批|确认|发布|发送|保存|清空|注销|delete|remove|submit|pay|approve|confirm|publish|send|save/i.test(name);
        }""", timeout=3000)
        if high_impact:
            self.require("write")

    def _route(self, route):
        request = route.request
        if self._permitted(request.url, request.method):
            route.continue_()
        else:
            route.abort("blockedbyclient")

    def _socket(self, socket):
        url = "http" + socket.url[2:]
        if self._permitted(url, "WEBSOCKET"):
            socket.connect_to_server()
        else:
            socket.close()

    def protect(self, page, owned=False):
        # 共享浏览器仅对受控标签页安装规则，避免拦截用户其他标签页。
        scope = page.context if owned else page
        if not hasattr(scope, "route_web_socket"):
            raise PolicyError("浏览器网络策略需要 playwright>=1.48")
        scope.route("**/*", self._route)
        scope.route_web_socket("**/*", self._socket)
        self.watch(page)

    def watch(self, page):
        # Playwright 的 route 只保证首跳回调。CDP 逐跳复核 30x 目标。
        session = page.context.new_cdp_session(page)
        self._sessions.append(session)

        def paused(event):
            req = event["request"]
            allowed = self._permitted(req["url"], req["method"])
            params = {"requestId": event["requestId"]}
            if not allowed:
                params["errorReason"] = "BlockedByClient"
            try:
                session.send("Fetch.continueRequest" if allowed else "Fetch.failRequest", params)
            except Exception:
                if not self._closing and not page.is_closed():
                    raise

        session.on("Fetch.requestPaused", paused)
        session.send("Network.enable")
        session.send("Network.setBypassServiceWorker", {"bypass": True})
        session.send("Fetch.enable", {"patterns": [{"urlPattern": "http*://*"}]})

    def finish(self):
        self._closing = True
        for session in self._sessions:
            try:
                session.detach()
            except Exception:
                pass  # 页面可能已在流程中关闭
        self._sessions.clear()
