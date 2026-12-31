#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""browser_engine — 浏览器通道的统一底座（C3 渲染 / C4 交互 / C5 CDP 共用）。

支持系统 Chrome、Playwright Chromium 及本机 CDP。使用浏览器前请阅读
references/access-policy.md 和 references/browser-attach.md，确认授权、环境隔离和资源条件。
低层库调用需要显式传入 BrowserPolicy，CLI 会按参数设置策略。

典型用法
========
    from browser_engine import BrowserSession

    from access_policy import BrowserPolicy
    with BrowserSession(channel="auto", policy=BrowserPolicy("https://spa.example.com")) as bs:
        page = bs.page
        bs.goto("https://spa.example.com/list")
        html = bs.content()
        bs.screenshot("/tmp/shot.png")
        for row in bs.table_rows("table.data"):
            print(row)

命令行
======
    python3 browser_engine.py --doctor        # 环境体检：三通道各自能否用
    python3 browser_engine.py --selftest      # 离线自测（不发网络请求）
"""
from __future__ import print_function

import base64
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time

from har_guard import redact_text, redact_url, write_private_json
from browser_inventory import local_endpoint, _http_json

__version__ = "2.9.0"

# DOM 索引树序列化器（注入浏览器执行），与本文件同目录
SNAPSHOT_JS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dom_snapshot.js")
# 交互动作后的默认限速（ms）：对标 SKILL.md 硬约束「浏览器 ≥0.8s」，给页面反应时间
ACTION_SETTLE_MS = 800

# 可选安装使用的镜像地址
PIP_MIRROR = "https://pypi.tuna.tsinghua.edu.cn/simple"
PW_DOWNLOAD_HOST = "https://cdn.npmmirror.com/binaries/playwright"

# 启动参数：非 root + 小 /dev/shm + 无独显环境的最小可用集
DEFAULT_ARGS = [
    "--no-sandbox",              # 兼容参数，须在隔离环境中运行
    "--disable-gpu",             # 无独显/软件渲染，避免 GPU 进程崩溃
    "--disable-dev-shm-usage",   # /dev/shm 小时 Chrome 会崩
    "--disable-blink-features=AutomationControlled",  # 降低被识别为自动化的概率
    "--disable-extensions",
    "--no-first-run",
    "--no-default-browser-check",
]

# 常见 Chrome/Chromium 可执行文件位置（按麒麟环境实际存在情况排序）
CHROME_CANDIDATES = [
    "/usr/bin/google-chrome",
    "/usr/bin/google-chrome-stable",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
    "/usr/bin/qaxbrowser-safe",        # 奇安信可信浏览器（麒麟预装，Chromium 内核）
    "/opt/google/chrome/chrome",
    "/usr/lib/chromium/chromium",
    shutil.which("google-chrome") or "",
    shutil.which("chromium") or "",
    shutil.which("chromium-browser") or "",
]

# 等待策略降级链：SPA 上 networkidle 可能永远不满足
WAIT_CHAIN = ("networkidle", "load", "domcontentloaded")

# 可用内存下限（MB）。低于此值启动 Chrome 极可能 OOM 或把桌面卡死
MIN_AVAIL_MEM_MB = 700
# 单实例内存经验值：headless Chrome ≈ 200-400 MB
TYPICAL_CHROME_MB = 400


class BrowserError(Exception):
    """浏览器通道不可用 / 启动失败 / 环境资源不足。"""


# ---------------------------------------------------------------------------
# 环境探测
# ---------------------------------------------------------------------------
def available_mem_mb():
    """读 /proc/meminfo 的 MemAvailable（比 MemFree 更能反映真实可用量）。"""
    try:
        with open("/proc/meminfo", encoding="utf-8") as f:
            for line in f:
                if line.startswith("MemAvailable:"):
                    return int(re.findall(r"\d+", line)[0]) // 1024
    except (IOError, OSError, ValueError, IndexError):
        pass
    return -1


def find_chrome(prefer=None):
    """找到可用的 Chrome/Chromium 可执行文件，返回 (path, version) 或 (None, None)。

    参数
    ----
    prefer : 指定品牌（"chrome"/"qax"/"360"/"谷歌"/"奇安信"… 或绝对路径）。
              给了就把它排到候选表最前面；解析不出来就忽略，退回默认顺序。

    坑1：`--version` 在某些浏览器上会因 fontconfig 警告污染 stdout，需容错解析。
    坑2：**`--version` 对国产浏览器返回的是产品版本，不是内核版本**——
          奇安信报 `1.0.46402.2`（真内核 102）、360 报 `13.4.1120.62`（真内核 126）。
          拿它做版本判断/打分会全错，所以优先用 browser_inventory 的内核探测结果
          （只读缓存与已运行实例，**不启动浏览器**，避免探测副作用）。
    """
    candidates = list(CHROME_CANDIDATES)
    if prefer:
        try:
            import browser_inventory as _bi
            bid = _bi.resolve_id(prefer)
            if bid:
                hit = [i for i in _bi.list_browsers(detect=False)
                       if i.get("id") == bid and i.get("installed")]
                if hit:
                    candidates.insert(0, hit[0]["path"])
        except Exception:
            pass  # inventory 不可用就退回默认顺序，不影响主流程

    for path in candidates:
        if not path or not os.path.exists(path):
            continue
        if not os.access(path, os.X_OK):
            continue
        version = ""
        try:
            out = subprocess.run([path, "--version"], capture_output=True,
                                 timeout=25, text=True).stdout or ""
            m = re.search(r"(\d+(?:\.\d+){1,3})", out)
            if m:
                version = m.group(1)
        except Exception:
            pass
        kver = None
        try:
            import browser_inventory as _bi
            # 用完整内核版本串（如 102.0.5005.200），保持 find_chrome 的 x.y.z 版本契约
            kver = _bi.detect_version(path, refresh=False, allow_launch=False)
        except Exception:
            pass
        return path, (kver or version)
    return None, None


def playwright_available():
    """playwright 是否可导入。"""
    try:
        import playwright  # noqa: F401
        return True
    except ImportError:
        return False


def bundled_chromium_ready():
    """playwright 自带的 Chromium/headless-shell 是否已下载。"""
    cache = os.path.expanduser("~/.cache/ms-playwright")
    if not os.path.isdir(cache):
        return False, cache, []
    found = [d for d in sorted(os.listdir(cache))
             if d.startswith("chromium") and os.path.isdir(os.path.join(cache, d))]
    return bool(found), cache, found


def _cdp_socket(endpoint, timeout=6):
    ep = local_endpoint(endpoint)
    if ep.scheme == "ws":
        return endpoint
    info = _http_json(endpoint.rstrip("/") + "/json/version", timeout)
    websocket = (info or {}).get("webSocketDebuggerUrl")
    if not websocket:
        raise BrowserError("本机 CDP 未返回 WebSocket 调试地址")
    ws = local_endpoint(websocket)
    if (ws.scheme != "ws" or ws.port != ep.port or
            ws.hostname.replace("localhost", "127.0.0.1") != ep.hostname.replace("localhost", "127.0.0.1")):
        raise BrowserError("调试地址与已批准的本机端点不匹配")
    return websocket


def cdp_alive(endpoint, timeout=6):
    """只探测本机回环端点，不向其他主机发送请求。"""
    import socket
    try:
        ep = local_endpoint(endpoint)
        if ep.scheme == "ws":
            with socket.create_connection((ep.hostname, ep.port), timeout=timeout):
                return True, "ws 端点直连"
        info = _http_json(endpoint.rstrip("/") + "/json/version", timeout)
        if isinstance(info, dict):
            return True, info.get("Browser", "?")
    except (OSError, ValueError, TypeError):
        pass
    return False, ""


def doctor(verbose=True):
    """环境体检：逐个检查依赖、浏览器通道、资源，返回结构化结论 + 可读报告。

    这是**做任何浏览器自动化之前的第一步**——不体检直接跑，报错信息会非常难懂。
    """
    chrome, cver = find_chrome()
    pw = playwright_available()
    bundled_ok, cache, bundled_dirs = bundled_chromium_ready()
    mem = available_mem_mb()
    report = {
        "playwright": {
            "installed": pw,
            "fix": ("%s -m pip install -i %s playwright" % (sys.executable, PIP_MIRROR))
                   if not pw else None,
        },
        "channels": {
            "system_chrome": {
                "available": bool(chrome),
                "path": chrome,
                "version": cver,
                "note": "首选：零下载、实测冷启动 0.8s",
            },
            "mirror_chromium": {
                "available": bundled_ok and pw,
                "cache": cache,
                "dirs": bundled_dirs,
                "fix": ("PLAYWRIGHT_DOWNLOAD_HOST=%s %s -m playwright install "
                        "chromium-headless-shell" % (PW_DOWNLOAD_HOST, sys.executable))
                       if not bundled_ok else None,
                "note": "备选：版本与 playwright 严格匹配；261 MB / 镜像约 22s",
            },
        },
        "resources": {
            "mem_available_mb": mem,
            "mem_ok": (mem < 0) or (mem >= MIN_AVAIL_MEM_MB),
            "min_required_mb": MIN_AVAIL_MEM_MB,
            "disk_free_mb": None,
            "warn": ("可用内存 %d MB 低于 %d MB，启动 Chrome 可能 OOM 或卡死桌面。"
                     "建议关闭部分程序后重试。" % (mem, MIN_AVAIL_MEM_MB))
                    if 0 <= mem < MIN_AVAIL_MEM_MB else None,
        },
        "recommend": None,
    }
    # 磁盘
    try:
        st = os.statvfs(os.path.expanduser("~"))
        report["resources"]["disk_free_mb"] = int(st.f_bavail * st.f_frsize / 1024 / 1024)
    except Exception:
        pass
    # 推荐通道
    if not pw:
        report["recommend"] = "先装 playwright（见 playwright.fix），否则三个通道都不可用"
    elif chrome:
        report["recommend"] = "system-chrome（首选，零下载）"
    elif bundled_ok:
        report["recommend"] = "mirror-chromium（系统无 Chrome，用镜像 Chromium）"
    else:
        report["recommend"] = "无可用浏览器：装镜像 Chromium（见 mirror_chromium.fix）"
    report["usable"] = pw and (bool(chrome) or bundled_ok)

    if verbose:
        print("=" * 66)
        print("  浏览器环境体检  (browser_engine v%s)" % __version__)
        print("=" * 66)
        print("  playwright      : %s" % ("已安装" if pw else "未安装 ✗"))
        if report["playwright"]["fix"]:
            print("                    修复: %s" % report["playwright"]["fix"])
        print("  通道1 系统Chrome : %s" % ("可用 ✓ %s (%s)" % (chrome, cver or "版本未知")
                                           if chrome else "未找到 ✗"))
        print("  通道2 镜像Chromium: %s" % ("可用 ✓ %s" % ", ".join(bundled_dirs)
                                            if bundled_ok else "未下载 ✗"))
        if report["channels"]["mirror_chromium"]["fix"]:
            print("                    修复: %s" % report["channels"]["mirror_chromium"]["fix"])
        print("  可用内存        : %s%s" % (
            ("%d MB" % mem) if mem >= 0 else "未知",
            "  ⚠ 偏低" if 0 <= mem < MIN_AVAIL_MEM_MB else ""))
        if report["resources"]["disk_free_mb"] is not None:
            print("  磁盘可用        : %d MB" % report["resources"]["disk_free_mb"])
        print("-" * 66)
        print("  推荐通道        : %s" % report["recommend"])
        print("  结论            : %s" % ("可以开始浏览器自动化"
                                          if report["usable"] else "需先修复上述问题"))
        print("=" * 66)
    return report


# ---------------------------------------------------------------------------
# 会话
# ---------------------------------------------------------------------------
class BrowserSession(object):
    """统一的浏览器会话（context manager），封装通道选择、资源保护、进程清理。

    参数
    ----
    channel : "auto" | "system-chrome" | "mirror-chromium" | "cdp"
    cdp_endpoint : channel=cdp 时的端点，如 http://127.0.0.1:9333
    headless : 是否无头（默认 True；需要过风控或调试时用 False）
    storage_state : 复用登录态的 json 路径（含 Cookie + localStorage）
    record_har : HAR 录制输出路径（用于接口嗅探）
    timeout_ms : 单次导航超时（默认 30s）
    check_mem : 启动前是否检查内存（默认 True）
    browser : 指定用哪个浏览器（品牌 id / 别名 / 绝对路径）；None=自动选
    attach : 接管策略 auto | never | prefer | require；None=按 browser 推导
        （指定了 browser → auto；没指定 → never，保持 v2.0.0 的既有行为）
        auto    —— 能零重启接管就接管，不能则复制 profile 起第二实例
        never   —— 绝不接管，自己新起（无人值守场景用这个）
        prefer  —— 能接管就接管，不能就新起（不关用户的窗口、不复制 profile）
        require —— 必须接管已运行的实例，做不到就报错（不静默降级）
    allow_relaunch : 是否允许"关掉用户浏览器再带端口重开"（破坏性，**默认 False**）
    dialog_policy : JS 原生对话框（alert/confirm/prompt/beforeunload）处置策略
        "dismiss"（**默认**，与 Playwright 既有行为一致，零回归）/ "accept"（放行确认框）。
        无论哪种策略，对话框的 type + message 都会记进 `dialog_records`／随命令输出带出，
        不会像默认行为那样静默消失。prompt 的填入文本见 dialog_prompt_text。
    dialog_prompt_text : policy=accept 时填进 prompt 输入框的文本
    """

    def __init__(self, channel="auto", cdp_endpoint=None, headless=True,
                 storage_state=None, record_har=None, timeout_ms=30000,
                 check_mem=True, user_agent=None, viewport=None,
                 wait_until="networkidle", extra_args=None, reuse_page=False,
                 log_to_stderr=False, browser=None, attach=None,
                 allow_relaunch=False, scenario=None, skip_inspect=False,
                 dialog_policy=None, dialog_prompt_text=None, policy=None):
        self.policy = policy
        self.channel = "cdp" if cdp_endpoint else channel
        self.cdp_endpoint = cdp_endpoint
        # 新增（v2.1.0 接管层）：用哪个浏览器 + 怎么接管。
        # 注意：字段名不能用 self.browser —— 它与上面返回 playwright Browser 对象的
        # property 同名，直接赋值会被 property 的"无 setter"挡住（AttributeError）。
        self._browser_spec = browser
        # 场景：interactive（依赖登录态、要点要填）/ unattended（定时、headless 取数）。
        # 不传时按 headless 推导——无人值守基本都是无头跑，这是最贴近意图的默认。
        self.scenario = scenario or ("unattended" if headless else "interactive")
        # v2.4.0：跳过官方 inspect 通道。实测该通道每次连接都要人在浏览器上点「允许」，
        # 无人值守会一直挂到超时；脚本/定时任务应显式跳过，走 clone/relaunch。
        self.skip_inspect = skip_inspect
        # 默认值推导（**向后兼容的关键**）：
        #   没指定浏览器 → never，行为与 v2.0.0 完全一致（自己新起浏览器）；
        #   指定了浏览器 → auto，走接管决策（用户的意图就是要控制那个浏览器）。
        # 若默认一律 auto，老的无值守脚本在"用户正好开着 Chrome"时会被改成
        # 复制 profile 起有头实例——那是静默改变既有行为，必须避免。
        if attach is None:
            attach = "auto" if browser else "never"
        self.attach = attach if attach in ("auto", "never", "prefer", "require") else "never"
        self.allow_relaunch = bool(allow_relaunch)
        # 接管计划（可解释性要求：任何降级都要能说清"为什么"）
        self.attach_plan = None
        # 由本会话启动的浏览器进程（clone/relaunch 通道），close() 时要清理
        self._owned_proc = None
        # 指定品牌启动时的品牌 id（用于 channel_used 显示实际用的是谁）
        self._launch_brand = None
        # clone 出来的临时 profile 目录（close() 时删掉，不留垃圾）
        self._clone_dir = None
        self.headless = headless
        self.storage_state = storage_state
        self.record_har = record_har
        self.timeout_ms = timeout_ms
        self.check_mem = check_mem
        self.user_agent = user_agent
        self.viewport = viewport or {"width": 1366, "height": 900}
        self.wait_until = wait_until
        self.extra_args = extra_args or []
        # reuse_page=True：CDP 接管已有浏览器时复用现有标签页，不新开（B4 持久会话用）
        self.reuse_page = reuse_page
        # log_to_stderr=True：_say 日志走 stderr，stdout 留纯 JSON（browser_ctl CLI 用，
        # 否则日志会污染 JSON 输出，对话层无法解析）
        self.log_to_stderr = log_to_stderr
        self._pw = None
        self._browser = None
        self._context = None
        self._page = None
        self._pid = None
        self._actual_channel = None
        self._log = []
        # 是否由本会话创建了 context（决定 close 时能否关它；CDP 复用别人的 context 时不可关）
        self._owns_context = True
        # 通用 browser use：最近一次快照的 selector_map（idx → 定位信息）与原始节点
        self._selector_map = {}
        self._last_snapshot = None
        self._snapshot_js = None
        # 最近一次快照所属的 frame 序号（None/0=主文档）。iframe 内元素定位/坐标兜底要用它，
        # 否则 _resolve 会在主文档里找不到 frame 内的 data-wb-idx。
        self._snapshot_frame_idx = None
        # v2.6.0：JS 原生对话框（alert/confirm/prompt/beforeunload）的记录与处置。
        # 动机：Playwright 默认**自动 dismiss 且不记录**，于是「点删除 → 弹出 confirm →
        # 被静默取消 → 后续流程照着"已删除"走」这类事故没有任何痕迹。这里一律先记录再处置。
        # 默认 dismiss 是刻意为之：与 Playwright 默认行为完全一致，老脚本零回归。
        self._dialogs = []
        self._dialog_policy = "dismiss"
        self._dialog_prompt_text = None
        # 下载接管目录（set_download_dir 设过之后 expect_download 会优先用它）
        self._download_dir = None
        if dialog_policy:
            self.set_dialog_policy(dialog_policy, dialog_prompt_text)

    # -- 上下文管理 ---------------------------------------------------------
    def __enter__(self):
        try:
            self.start()
        except Exception:
            self.close()
            raise
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()
        return False

    def _say(self, msg):
        line = "[%s] %s" % (time.strftime("%H:%M:%S"), redact_text(msg))
        self._log.append(line)
        # CLI 模式日志走 stderr，保证 stdout 是纯 JSON（对话层可解析）
        print(line, file=sys.stderr if self.log_to_stderr else sys.stdout)

    # -- 启动 ---------------------------------------------------------------
    def start(self):
        if not playwright_available():
            raise BrowserError(
                "未安装 playwright。安装命令（务必用镜像源，官方源在本环境实测超时）：\n"
                "  %s -m pip install -i %s playwright" % (sys.executable, PIP_MIRROR))
        if self.check_mem:
            mem = available_mem_mb()
            if 0 <= mem < MIN_AVAIL_MEM_MB:
                raise BrowserError(
                    "可用内存仅 %d MB（低于 %d MB），拒绝启动浏览器以免卡死桌面。\n"
                    "处理：关闭部分程序后重试；或改用 C1/C2 通道（不需要浏览器）：\n"
                    "  python3 probe_site.py <url>   # 先看能不能不启浏览器拿到数据"
                    % (mem, MIN_AVAIL_MEM_MB))

        from playwright.sync_api import sync_playwright
        self._pw = sync_playwright().start()

        if self._should_attach():
            self._start_attach()
        elif self.channel == "cdp":
            self._start_cdp()
        else:
            self._start_launch()
        self._context = self._make_context()
        # B4 持久会话：复用已有标签页（CLI 每条命令重连，不应每次都新开/关掉用户的页）
        if self.reuse_page and self._context.pages:
            self._page = self._context.pages[-1]
            self._say("复用已有标签页 (%d 个)，当前=%s"
                      % (len(self._context.pages), self._page.url[:50]))
        else:
            self._page = self._context.new_page()
        # v2.6.0：接管 JS 原生对话框（必须挂在 page 建好之后；reuse_page 分支同样要挂）
        if self.policy:
            self.policy.protect(self._page, self._owns_context)
        self._register_dialogs()
        # 注意：headless 只对自有 launch 通道（system-chrome / mirror-chromium）有意义；
        # CDP 接管模式下浏览器由外部启动，其是否有头由对方启动参数决定，本对象无从得知，
        # 打印 self.headless 会恒显示 True 误导排障，故标注为「接管(未知)」。
        _ch = self._actual_channel or ""
        if _ch.startswith("cdp"):
            _hmode = "接管(未知)"
        else:
            _hmode = str(self.headless)
        self._say("浏览器就绪 通道=%s headless=%s pid=%s"
                  % (_ch, _hmode, self._pid or "-"))
        return self

    # -- JS 原生对话框（v2.6.0）----------------------------------------------
    def _register_dialogs(self):
        """给当前 page 挂对话框 handler。

        不挂的话 Playwright 会自动 dismiss 且不留任何记录——这是带确认框的删除/提交流程
        会静默走错方向的根因。注册失败只告警不致命（取数类任务不受影响）。
        """
        if self._page is None:
            return
        try:
            self._page.on("dialog", self._on_dialog)
        except Exception as e:
            self._say("对话框 handler 注册失败（已忽略）：%s" % type(e).__name__)

    def _on_dialog(self, d):
        """统一处置：先记后处置。记录永远发生，处置按策略。"""
        rec = {"type": getattr(d, "type", "?") or "?",
               "message": getattr(d, "message", "") or ""}
        try:
            if self._dialog_policy == "accept":
                # prompt_text 对非 prompt 类型无效，Playwright 会忽略，可无条件传入
                d.accept(self._dialog_prompt_text)
                rec["action"] = "accept"
            else:
                d.dismiss()
                rec["action"] = "dismiss"
        except Exception as e:
            rec["action"] = "error:%s" % type(e).__name__
        self._dialogs.append(rec)
        self._say("对话框(%s) 「%s」→ %s" % (rec["type"], rec["message"][:40], rec["action"]))
        return rec

    @property
    def dialog_records(self):
        """本次会话已记录的全部对话框（不去重、不清空）。"""
        return list(self._dialogs)

    def drain_dialogs(self):
        """取出并清空已记录的对话框。

        CLI 每条命令是独立进程，痕迹必须随"触发它的那个动作"的输出带出才有意义，
        所以 _run 会在动作返回后 drain 一次并挂到结果上。
        """
        out = list(self._dialogs)
        self._dialogs = []
        return out

    def wait_dialog(self, timeout_ms=5000):
        """等待下一个对话框出现（配方/CLI 做断言用）。超时返回 []，不抛异常。"""
        deadline = time.time() + max(0, int(timeout_ms)) / 1000.0
        while time.time() < deadline:
            if self._dialogs:
                return self.drain_dialogs()
            # 必须用 page.wait_for_timeout 而不是 time.sleep：Playwright 同步 API 的事件在
            # 它自己的内部循环里派发，time.sleep 会把整个进程堵死，对话框永远收不到。
            if self._page is not None:
                try:
                    self._page.wait_for_timeout(100)
                except Exception:
                    time.sleep(0.1)
            else:
                time.sleep(0.05)
        return []

    def set_dialog_policy(self, policy, prompt_text=None):
        """切换处置策略：accept（放行确认框）/ dismiss（默认，等同 Playwright 默认）。"""
        if policy not in ("accept", "dismiss"):
            raise BrowserError("dialog_policy 只支持 accept / dismiss，收到：%r" % (policy,))
        self._dialog_policy = policy
        if prompt_text is not None:
            self._dialog_prompt_text = prompt_text
        self._say("对话框策略 → %s" % policy)
        return {"dialog_policy": policy, "dialog_prompt_text": self._dialog_prompt_text}

    # -- 下载（v2.6.0）-------------------------------------------------------
    def set_download_dir(self, path):
        """用 CDP 把下载行为接管到指定目录：不弹「另存为」，直接落盘。

        边界：它接管的是**网页触发的下载**（点"导出"按钮等）。浏览器菜单里的
        「保存网页」走的是原生保存对话框，不受本方法控制——那属 OS 层，不在本技能范围。
        """
        if not path:
            raise BrowserError("set_download_dir 需要目录路径")
        path = os.path.abspath(os.path.expanduser(str(path)))
        if not os.path.isdir(path):
            try:
                os.makedirs(path)
            except OSError:
                if not os.path.isdir(path):
                    raise BrowserError("下载目录无法创建：%s" % path)
        try:
            cdp = self._context.new_cdp_session(self._page)
            cdp.send("Browser.setDownloadBehavior",
                     {"behavior": "allow", "downloadPath": path, "eventsEnabled": True})
        except Exception as e:
            raise BrowserError("设置下载目录失败（%s）：%s"
                               % (type(e).__name__, str(e)[:160]))
        self._download_dir = path
        self._say("下载目录已接管 → %s" % path)
        return {"download_dir": path}

    def expect_download(self, action, download_path=None, timeout_ms=30000):
        """执行 action 并等待它触发的下载落盘。

        action        : 触发下载的可调用对象（无参），如 `lambda: s.click_index(7)`
        download_path : 落盘目录；None → 用 set_download_dir 设过的，再没有则系统临时目录
        timeout_ms    : 等待超时；超时**抛 BrowserError**，绝不静默返回"成功"

        返回 {"ok","path","filename","size"}。
        """
        if not callable(action):
            raise BrowserError("expect_download 的 action 必须可调用，收到：%r" % (type(action),))
        if download_path or not self._download_dir:
            self.set_download_dir(download_path or tempfile.gettempdir())
        target_dir = self._download_dir
        # 触发前先给目录里的文件拍个 mtime 快照：同名文件二次下载时，旧内容的 mtime 没变，
        # 不能拿它当"这次下载已完成"（否则重跑导出会拿到上一次的旧文件）。
        pre_mtime = {}
        try:
            for fn in os.listdir(target_dir):
                fp = os.path.join(target_dir, fn)
                if os.path.isfile(fp):
                    pre_mtime[fn] = os.path.getmtime(fp)
        except OSError:
            pass
        try:
            with self._page.expect_download(timeout=timeout_ms) as dl_info:
                action()      # 必须在 expect_download 上下文内触发，否则事件已过、等不到
            d = dl_info.value
        except BrowserError:
            raise
        except Exception as e:
            raise BrowserError("等待下载超时/失败（%s）：%s"
                               % (type(e).__name__, str(e)[:160]))
        name = d.suggested_filename or ("download_%d" % int(time.time()))
        target = os.path.join(target_dir, name)
        # 关键（v2.6.0 实测）：设过 CDP downloadPath 之后，是**浏览器自己**把文件写进
        # target_dir 的，Playwright 那一侧拿不到字节流（实测 d.path() 指向一个根本不存在
        # 的临时文件）。此时若照常调 d.save_as(target)，会用空内容**覆盖**浏览器刚写好的
        # 文件——实测把 34 字节的 csv 写成 0 字节，属于主动破坏数据。
        # 正确做法：先等浏览器自己落盘并观察大小稳定；只有在目录里始终拿不到文件时，
        # 才退回 save_as（那种情况说明 CDP 行为没生效，字节在 Playwright 手里）。
        deadline = time.time() + max(1.0, timeout_ms / 1000.0)
        last, stable, size = -1, 0, -1
        while time.time() < deadline:
            self._page.wait_for_timeout(300)
            if os.path.exists(target):
                try:
                    size = os.path.getsize(target)
                    fresh = os.path.getmtime(target) != pre_mtime.get(name)
                except OSError:
                    size, fresh = -1, False
                stable = stable + 1 if (size > 0 and size == last and fresh) else 0
                last = size
                if stable >= 2:      # 连续两次读到同样的非零大小且是本次新写的 → 写完
                    break
        if not os.path.exists(target) or size <= 0:
            try:
                d.save_as(target)
                size = os.path.getsize(target) if os.path.exists(target) else -1
            except Exception as e:
                raise BrowserError("下载未落盘，且 save_as 兜底失败（%s）：%s"
                                   % (type(e).__name__, str(e)[:160]))
        if not os.path.exists(target) or size <= 0:
            raise BrowserError(
                "等待下载落盘超时（%sms）：%s 未产生有效文件（最后大小=%s）。\n"
                "提示：浏览器菜单里的「保存网页」走原生保存对话框，不受下载接管控制。"
                % (timeout_ms, target, size))
        self._say("下载完成 → %s (%s 字节)" % (target, size))
        return {"ok": True, "path": target, "filename": name, "size": size}

    # -- 接管层（v2.1.0）：C5 四个子通道 -------------------------------------
    def _should_attach(self):
        """是否进入接管流程。

        向后兼容：不传新参数时完全走老路径（channel=cdp 直连 / 常规 launch）。
        """
        if self.attach == "never":
            return False
        # 显式给了 cdp_endpoint 的老用法 → 走原来的 _start_cdp
        if self.cdp_endpoint:
            return False
        return True

    def _start_attach(self):
        """按 plan_attach 的决策接管/启动浏览器。"""
        try:
            import browser_inventory as _bi
        except Exception as e:
            if self.attach == "require":
                raise BrowserError("必须接管，但 browser_inventory 不可用") from e
            self._say("browser_inventory 不可用（%s），回退常规启动" % type(e).__name__)
            return self._start_launch()
        item, reason = _bi.resolve(self._browser_spec, scenario=self.scenario)
        if not item:
            if self.attach == "require":
                raise BrowserError("attach=require 但无法确定目标浏览器：%s" % reason)
            self._say("未确定目标浏览器（%s），回退常规启动" % reason)
            return self._start_launch()
        self._say("浏览器选择：%s —— %s" % (item["id"], reason))
        plan = _bi.plan_attach(item, self.attach, self.allow_relaunch,
                               skip_inspect=self.skip_inspect)
        self.attach_plan = plan
        self._say("接管计划：%s —— %s" % (plan["mode"], plan["reason"]))
        if plan["user_action"]:
            self._say("需人工配合：%s" % plan["user_action"])

        mode = plan["mode"]
        if mode in ("port", "inspect"):
            self._connect_cdp(plan["endpoint"], mode)
        elif mode == "clone":
            self._start_clone(item)
        elif mode == "relaunch":
            self._start_relaunch(item)
        elif mode == "blocked":
            msg = plan["reason"]
            if plan["user_action"]:
                msg += "\n补救：%s" % plan["user_action"]
            raise BrowserError(msg)
        else:  # launch
            self._start_launch()

    def _connect_cdp(self, endpoint, kind):
        """连 CDP 端点。http:// 与 ws:// 都支持（playwright 原生认 ws://）。"""
        alive, info = cdp_alive(endpoint)
        if not alive:
            raise BrowserError(
                "CDP 端点不可达：%s\n"
                "浏览器可能已被关闭，或调试端口未真正监听。\n"
                "处理：确认浏览器还在运行；或改用 --attach auto 让脚本自己起实例。" % endpoint)
        try:
            # 官方 inspect 模式（ws-only）**必须给短超时**：实测 Chrome 151 在用户点
            # 「允许」之前会把握手一直挂着不返回，用默认的 30s 会让任务假死半分钟
            # 才报错。15s 足够人在旁边点一次，超时就明确回退。
            tmo = 15000 if kind == "inspect" else None
            self._browser = self._pw.chromium.connect_over_cdp(
                _cdp_socket(endpoint), **({"timeout": tmo} if tmo else {}))
        except Exception as e:
            if kind == "inspect":
                raise BrowserError(
                    "连接官方接管端点超时：%s\n"
                    "官方模式（chrome://inspect 远程调试）每建立一次连接都需要你在浏览器"
                    "界面上点一次「允许」；没点（或无人值守）时握手会一直挂着。\n"
                    "处理：① 在浏览器上点允许后重跑；② 改用 --attach never / auto，"
                    "走复制 profile 起第二实例（clone），同样能带上登录态且不需要人工确认。"
                    % endpoint)
            raise
        self._actual_channel = "cdp-%s:%s (%s)" % (kind, endpoint, info)
        self._cdp_endpoint = endpoint
        self._say("已连接 %s 端点：%s" % (kind, endpoint))

    def _launch_with_debug_port(self, exe, profile_dir, timeout=30):
        """用给定 profile 启动浏览器并开调试端口，返回 ws:// 端点。

        关键点：不再用 HTTP `/json/version` 等就绪（144+ 官方模式没有 HTTP 接口），
        改为轮询 `<profile>/DevToolsActivePort` —— 这是官方 `resolveChannelEndpoint`
        的做法，对老内核同样有效。
        """
        import browser_inventory as _bi
        port = _bi._free_port()
        args = [exe,
                "--remote-debugging-port=%d" % port,
                "--user-data-dir=%s" % profile_dir,
                # 实测（Chrome 151）：CDP 的 WebSocket 握手有 Origin 校验，带 Origin
                # 的客户端一律 403（"Rejected ... use --remote-allow-origins"）。
                # 此兼容参数允许任意 Origin，调试端口只能用于受隔离的本机环境。
                "--remote-allow-origins=*",
                "--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu",
                "--no-first-run", "--no-default-browser-check",
                "--disable-extensions"]
        # 实测：奇安信（内核 102）不认 new headless，三种 headless 变体全部失败；
        # 接管场景本就要可见窗口与真实登录态，故这里默认有头，只有显式 headless 才加参数。
        if self.headless:
            args.append("--headless=new")
        args.append("about:blank")
        self._say("启动浏览器：%s（profile=%s，端口=%d）" % (exe, profile_dir, port))
        proc = subprocess.Popen(args, stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL, start_new_session=True)
        self._owned_proc = proc
        deadline = time.time() + timeout
        while time.time() < deadline:
            if proc.poll() is not None:
                break
            # ① HTTP 探活为主：实测 Chrome 151 用 --remote-debugging-port 启动时
            #    **根本不写 DevToolsActivePort 文件**（profile 下找不到），
            #    但 /json/version 是正常的，且能直接拿到精确的 webSocketDebuggerUrl。
            info = _http_json("http://127.0.0.1:%d/json/version" % port, 1.5)
            if info and info.get("webSocketDebuggerUrl"):
                self._pid = proc.pid
                return info["webSocketDebuggerUrl"]
            # ② DevToolsActivePort 兜底：官方 chrome://inspect 模式（ws-only，无 HTTP 接口）
            ws = _bi.read_devtools_active_port(profile_dir)
            if ws and _bi.port_alive(port):
                self._pid = proc.pid
                return ws
            time.sleep(0.4)
        raise BrowserError(
            "浏览器启动后未能就绪（%ds 内没拿到 DevToolsActivePort）：%s\n"
            "常见原因：① 该 profile 已被另一个实例占用（Singleton 锁）；\n"
            "        ② 奇安信等老内核不支持 --headless=new（去掉 --headless 重试）；\n"
            "        ③ 可用内存不足。" % (timeout, exe))

    def _start_clone(self, item):
        """C5-clone：复制 profile 起第二实例（不动用户正在用的窗口）。"""
        import browser_inventory as _bi
        src = item.get("profile_dir") or os.path.expanduser(
            (_bi.brand_meta(item["id"]) or {}).get("profile", "") or "")
        if not src or not os.path.isdir(src):
            self._say("源 profile 不可用（%s），改为常规启动" % (src or "未知"))
            return self._start_launch()
        # 副本放**系统临时目录**而不是 ~/.config 下：
        # ① 不在用户配置目录里堆垃圾；
        # ② 这份副本含 Cookie 明文，若进程被强杀来不及清理，留在 /tmp 的暴露面
        #    比留在 ~/.config 小得多（且 /tmp 会被定期清理）。
        dst = tempfile.mkdtemp(prefix="wbuse-clone-%s-" % item["id"])
        ok, nbytes = _bi.clone_profile(src, dst)
        if not ok:
            self._say("复制 profile 失败，改为常规启动")
            return self._start_launch()
        self._clone_dir = dst
        self._say("已复制 profile → %s（%.1f MB，已跳过缓存目录）" % (dst, nbytes / 1048576.0))
        try:
            ws = self._launch_with_debug_port(item["path"], dst)
        except BrowserError as e:
            if self.headless:
                raise BrowserError(
                    "%s\n提示：%s 可能不支持 headless（实测奇安信内核 102 不认 "
                    "--headless=new）。接管场景请用有头模式重试。" % (e, item["id"]))
            raise
        self._connect_cdp(ws, "clone")

    def _start_relaunch(self, item):
        """C5-relaunch：关掉现有实例 → 同 profile 带端口重启（需 allow_relaunch）。

        破坏性操作：会关闭用户当前窗口（未保存的输入可能丢失），因此必须显式确认。
        """
        import browser_inventory as _bi
        if not self.allow_relaunch:
            raise BrowserError(
                "需要关闭 %s 的现有实例才能接管，但未提供确认。\n"
                "这是破坏性操作（会关掉你当前的窗口），确认可执行：加 --yes" % item["id"])
        # 只关**同一 profile** 的实例（v2.4.0）：同品牌但用别的 profile 的实例
        # （别的任务用 /tmp 临时 profile 起的自动化浏览器）不在本次接管范围内，
        # 误杀等于破坏别人的任务。匹配不到就直接报错，绝不退化成"按品牌全杀"。
        insts = _bi.instances_for(item["id"], item.get("profile_dir"))
        if not insts:
            raise BrowserError(
                "没找到 %s 使用 profile %s 的运行实例，无法 relaunch。\n"
                "可能该 profile 当前并未被占用（那就不需要 relaunch），也可能实例用的是"
                "别的 profile（用 `browser_ctl.py browsers` 看 other_instances）。"
                % (item["id"], item.get("profile_dir")))
        for inst in insts:
            try:
                os.kill(inst["pid"], signal.SIGTERM)
                self._say("已请求关闭 PID %s（profile=%s）"
                          % (inst["pid"], inst.get("profile_dir")))
            except Exception as e:
                self._say("关闭 PID %s 失败（忽略）：%s" % (inst["pid"], type(e).__name__))
        # 等它真正退出，否则新实例会因 profile 占用而启动失败
        for _ in range(20):
            if not _bi.instances_for(item["id"], item.get("profile_dir")):
                break
            time.sleep(0.5)
        profile = item.get("profile_dir") or os.path.expanduser(
            (_bi.brand_meta(item["id"]) or {}).get("profile", "") or "")
        # 清掉遗留的 Singleton 锁，避免"profile 已被占用"导致启动失败
        for n in (os.listdir(profile) if os.path.isdir(profile) else []):
            if n.startswith("Singleton"):
                try:
                    os.remove(os.path.join(profile, n))
                except OSError:
                    pass
        ws = self._launch_with_debug_port(item["path"], profile)
        # relaunch 出来的是用户的主浏览器，close() 时不要把它杀掉
        self._owned_proc = None
        self._connect_cdp(ws, "relaunch")

    def _start_cdp(self):
        """C5：接管用户已登录的浏览器（免抓 Cookie）。"""
        endpoint = self.cdp_endpoint or os.environ.get("WB_CDP_ENDPOINT") \
            or "http://127.0.0.1:9333"
        alive, info = cdp_alive(endpoint)
        if not alive:
            raise BrowserError(
                "CDP 端点不可达：%s\n"
                "需要用户先以调试端口启动浏览器（复用其登录态）：\n"
                "  google-chrome --remote-debugging-port=9333 \\\n"
                "    --user-data-dir=$HOME/.config/google-chrome-cdp &\n"
                "或改用 channel=auto 让脚本自己起 headless 浏览器。" % endpoint)
        self._browser = self._pw.chromium.connect_over_cdp(_cdp_socket(endpoint))
        self._actual_channel = "cdp:%s (%s)" % (endpoint, info)
        self._cdp_endpoint = endpoint

    def _start_launch(self):
        """C3/C4：自己起浏览器。按 system-chrome → mirror-chromium 顺序尝试。

        v2.3.0：指定了 `browser` 时用它（launch 模式同样要尊重"指定优先"），
        且在该品牌实测不支持 headless 时提前报错——否则会是"启动即崩"，
        报错信息（TargetClosedError）完全看不出真正原因。
        """
        if self._browser_spec:
            try:
                import browser_inventory as _bi
                item, why = _bi.resolve(self._browser_spec, scenario=self.scenario)
                if item:
                    self._say("按指定选择浏览器：%s（%s）" % (item["id"], why))
                    meta = _bi.brand_meta(item["id"]) or {}
                    if self.headless and not meta.get("headless"):
                        raise BrowserError(
                            "%s（内核 %s）实测不支持 headless：--headless=new / --headless=old "
                            "三种写法均启动失败。\n"
                            "处理：改用有头模式（BrowserSession(headless=False) / 去掉 --headless），"
                            "或换用支持 headless 的浏览器。" % (item["id"], item.get("kernel")))
                    chrome, cver = item["path"], str(item.get("kernel") or "")
                    self._launch_brand = item["id"]
                else:
                    # 指定了却选不出来：**必须报错**，不能静默换一个浏览器。
                    # 否则用户以为在跑奇安信、实际跑的是 Chrome —— 登录态对不上，
                    # 排查成本极高（这正是方案里定的红线）。
                    raise BrowserError(
                        "指定的浏览器 %s 不可用：%s\n"
                        "不自动改用其它浏览器（避免「以为在用 A、实际跑 B」的登录态错位），"
                        "请显式换一个或去掉 --browser。" % (self._browser_spec, why))
            except BrowserError:
                raise
            except Exception:
                chrome, cver = find_chrome()
        else:
            chrome, cver = find_chrome()
        bundled_ok, _cache, _dirs = bundled_chromium_ready()
        order = []
        if self.channel == "system-chrome":
            order = ["system-chrome"]
        elif self.channel == "mirror-chromium":
            order = ["mirror-chromium"]
        else:  # auto
            order = [c for c, ok in (("system-chrome", bool(chrome)),
                                     ("mirror-chromium", bundled_ok)) if ok]
        if not order:
            raise BrowserError(
                "找不到可用浏览器。\n"
                "  系统 Chrome: %s\n"
                "  镜像 Chromium: %s\n"
                "修复（二选一）：\n"
                "  装镜像 Chromium：PLAYWRIGHT_DOWNLOAD_HOST=%s %s -m playwright install "
                "chromium-headless-shell\n"
                "  或安装系统 Chrome/Chromium"
                % (chrome or "未找到", "已就绪" if bundled_ok else "未下载",
                   PW_DOWNLOAD_HOST, sys.executable))
        errors = []
        for ch in order:
            try:
                kwargs = {
                    "headless": self.headless,
                    "args": DEFAULT_ARGS + self.extra_args,
                }
                if ch == "system-chrome":
                    kwargs["executable_path"] = chrome
                    self._say("尝试通道 system-chrome: %s (%s)" % (chrome, cver or "?"))
                else:
                    self._say("尝试通道 mirror-chromium")
                self._browser = self._pw.chromium.launch(**kwargs)
                # 带上实际品牌，否则指定奇安信时这里仍显示 system-chrome，排障会被误导
                self._actual_channel = ("%s:%s" % (ch, self._launch_brand)
                                        if getattr(self, "_launch_brand", None) else ch)
                try:
                    self._pid = self._browser.process.pid if self._browser.process else None
                except Exception:
                    self._pid = None
                return
            except Exception as e:
                errors.append("%s: %s: %s" % (ch, type(e).__name__, str(e)[:200]))
                self._say("通道 %s 启动失败，尝试下一个" % ch)
        raise BrowserError("所有浏览器通道均启动失败：\n  " + "\n  ".join(errors))

    def _make_context(self):
        """创建 context。CDP 通道复用已有 context（保留用户登录态）。"""
        if self._actual_channel and self._actual_channel.startswith("cdp"):
            if self.storage_state:
                raise BrowserError("接管模式使用已有登录态，请移除外部 storage state")
            ctxs = self._browser.contexts
            if ctxs:
                ctx = ctxs[0]
                self._owns_context = False  # 复用别人的 context，close 时不能关它
                self._say("CDP 复用已有 context（含用户登录态），pages=%d" % len(ctx.pages))
            else:
                ctx = self._browser.new_context()
                self._owns_context = True
                self._say("CDP 浏览器无 context，新建一个")
            return ctx
        kwargs = {"viewport": self.viewport}
        if self.policy:
            kwargs["service_workers"] = "block"
        if self.user_agent:
            kwargs["user_agent"] = self.user_agent
        if isinstance(self.storage_state, dict) or (self.storage_state and os.path.exists(self.storage_state)):
            kwargs["storage_state"] = self.storage_state
            self._say("已载入登录态")
        if self.record_har:
            kwargs["record_har_path"] = self.record_har
            kwargs["record_har_content"] = "omit"   # 只记元信息，HAR 体积可控
            self._say("HAR 录制 → %s" % self.record_har)
        return self._browser.new_context(**kwargs)

    # -- 属性 ---------------------------------------------------------------
    @property
    def browser(self):
        return self._browser

    @property
    def context(self):
        return self._context

    @property
    def page(self):
        return self._page

    @property
    def channel_used(self):
        return self._actual_channel

    # -- 导航（含等待降级）---------------------------------------------------
    def goto_next(self, initial_url, next_url, **kwargs):
        """受控会话按来源许可翻页，旧调用默认仅同源。"""
        from urllib.parse import urlsplit

        def origin(url):
            p = urlsplit(url)
            if p.scheme not in ("http", "https") or not p.hostname or p.username is not None:
                raise BrowserError("分页地址不是有效的 HTTP(S) 地址")
            port = p.port if p.port is not None else (443 if p.scheme == "https" else 80)
            return p.scheme, p.hostname, port

        if self.policy:
            return self.goto(next_url, **kwargs)
        if origin(initial_url) != origin(next_url):
            raise BrowserError("已阻止跨来源翻页，请核对目标地址")
        return self.goto(next_url, **kwargs)

    def goto(self, url, wait_until=None, timeout_ms=None, retries=1):
        """导航并按 networkidle → load → domcontentloaded 自动降级等待。

        坑：SPA 常有长连接/轮询，`networkidle` 永远不满足 → 直接超时。
        降级链保证「最坏也能拿到 DOM」，而不是整个任务失败。
        """
        if self.policy:
            self.policy.check(url)
        timeout = timeout_ms or self.timeout_ms
        chain = [wait_until] if wait_until else list(WAIT_CHAIN)
        last_err = None
        for state in chain:
            try:
                t0 = time.time()
                resp = self._page.goto(url, wait_until=state, timeout=timeout)
                self._say("goto %s 完成 (%s, %.1fs, http=%s)"
                          % (redact_url(url)[:70], state, time.time() - t0,
                             resp.status if resp else "?"))
                return resp
            except Exception as e:
                if self.policy and self.policy.blocked:
                    raise BrowserError("；".join(sorted(self.policy.blocked))) from None
                last_err = e
                msg = str(e)[:120]
                if state != chain[-1]:
                    self._say("等待 %s 超时/失败(%s)，降级到下一级" % (state, msg))
                    continue
        if retries > 0:
            self._say("导航失败，重试（剩 %d 次）" % retries)
            time.sleep(1.5)
            return self.goto(url, wait_until=chain[-1], timeout_ms=timeout,
                             retries=retries - 1)
        raise BrowserError("导航失败 %s: %s" % (redact_url(url), redact_text(str(last_err))))

    def wait_selector(self, selector, timeout_ms=15000, state="attached"):
        """等某个选择器出现（比 sleep 可靠得多）。失败返回 False 而非抛异常。"""
        try:
            self._page.wait_for_selector(selector, timeout=timeout_ms, state=state)
            return True
        except Exception as e:
            self._say("等待选择器超时 %s: %s" % (selector, str(e)[:90]))
            return False

    def wait_ms(self, ms):
        self._page.wait_for_timeout(ms)

    # -- 内容获取 -----------------------------------------------------------
    def content(self):
        """渲染后的完整 HTML（JS 执行后的 DOM）。"""
        return self._page.content()

    def text(self, selector=None):
        """页面或指定元素的可见文本。"""
        if selector:
            return self._page.inner_text(selector)
        return self._page.inner_text("body")

    def eval_js(self, expression):
        """执行 JS 表达式（取 window 变量、数据岛等）。"""
        return self._page.evaluate(expression)

    def scroll_to_bottom(self, max_rounds=30, settle_ms=1200, step_ratio=0.85,
                         sentinel_selector=None):
        """滚动触发懒加载 / 无限滚动，连续 2 轮无增长即停。

        为什么不能只 `window.scrollBy`：真实站点的懒加载有两种实现，只滚窗口会漏掉第二种——
          1) 监听 window scroll 事件（滚窗口即可）
          2) IntersectionObserver 盯一个哨兵元素（必须让**哨兵进入视口**才触发）
        因此每轮同时做三件事：滚窗口、把页面最后一个元素 scrollIntoView、
        （可选）把指定哨兵 scrollIntoView。

        增长判据同时看 `document.body.scrollHeight` 与**可滚动容器内条目数**，
        避免"内部容器加载了新数据但文档高度没变"导致提前退出。

        返回 {"rounds", "final_height", "final_items", "grew"}。
        """
        js_probe = """
        (sel) => {
          const count = (root) => root ? root.querySelectorAll('*').length : 0;
          let items = count(document.body);
          if (sel) {
            const els = document.querySelectorAll(sel);
            els.forEach(e => { if (e.scrollIntoView) e.scrollIntoView({block:'end'}); });
          }
          // 把最后一个块级元素滚进视口，触发 IntersectionObserver 型懒加载
          const last = document.body ? document.body.lastElementChild : null;
          if (last && last.scrollIntoView) last.scrollIntoView({block: 'end'});
          return {h: document.body ? document.body.scrollHeight : 0, n: items};
        }
        """
        last_h, last_n, stale, rounds = 0, 0, 0, 0
        for i in range(max_rounds):
            rounds = i + 1
            # 1) 滚窗口
            self._page.evaluate("window.scrollBy(0, window.innerHeight * %f)" % step_ratio)
            # 2) 把哨兵 / 最后一个元素滚进视口（IntersectionObserver 型懒加载必须这样）
            self._page.evaluate(js_probe, sentinel_selector)
            # 3) **先等再测**：懒加载是异步的，测早了会误判"无增长"而提前退出
            self._page.wait_for_timeout(settle_ms)
            info = self._page.evaluate(js_probe, sentinel_selector)
            h, n = info.get("h", 0), info.get("n", 0)
            if h <= last_h and n <= last_n:
                stale += 1
                if stale >= 2:
                    break
            else:
                stale = 0
            last_h, last_n = h, n
        self._say("滚动完成 %d 轮，最终高度 %s px / 节点 %s 个" % (rounds, last_h, last_n))
        return {"rounds": rounds, "final_height": last_h,
                "final_items": last_n, "grew": rounds > 1}

    def table_rows(self, selector="table"):
        """直接从 DOM 取表格（含 colspan/rowspan 展开），走浏览器内的 JS。

        与 html_extract.extract_tables 的区别：这里拿的是**渲染后**的表格，
        SPA 页面必须用这个；SSR 页面用 html_extract 更快。
        """
        js = """
        (sel) => {
          const out = [];
          const seen = new Set();
          const tables = [];
          // 选择器可指向 table/tbody/thead/tfoot/tr 任意粒度，统一规整到所属
          // table 并去重（传 "tbody tr" 命中多个 tr 也只算一张表，不重复抓）
          document.querySelectorAll(sel).forEach(el => {
            const tbl = (el && el.closest) ? el.closest('table') : null;
            if (tbl && !seen.has(tbl)) { seen.add(tbl); tables.push(tbl); }
          });
          tables.forEach(tbl => {
            const rows = [];
            const occupied = {};
            let maxCols = 0;
            tbl.querySelectorAll('tr').forEach((tr, r) => {
              let c = 0;
              const cells = [];
              Array.from(tr.children).filter(e => /^(TD|TH)$/.test(e.tagName)).forEach(cell => {
                while (occupied[r + ',' + c]) c++;
                const cs = parseInt(cell.getAttribute('colspan') || 1);
                const rs = parseInt(cell.getAttribute('rowspan') || 1);
                const txt = (cell.innerText || '').replace(/\\s+/g, ' ').trim();
                for (let dr = 0; dr < rs; dr++)
                  for (let dc = 0; dc < cs; dc++)
                    occupied[(r+dr) + ',' + (c+dc)] = txt;
                cells.push(txt);
                c += cs;
                if (c > maxCols) maxCols = c;
              });
              rows.push(cells);
            });
            // 用 occupied 重建成规整矩阵
            const grid = [];
            for (let r = 0; r < rows.length; r++) {
              const line = [];
              for (let c = 0; c < maxCols; c++) line.push(occupied[r + ',' + c] || '');
              grid.push(line);
            }
            if (grid.length) out.push({n_rows: grid.length, n_cols: maxCols, grid: grid});
          });
          return out;
        }
        """
        return self._page.evaluate(js, selector)

    # =====================================================================
    # 通用 browser use：DOM 索引树快照（眼睛）+ 交互动作（手）
    # ---------------------------------------------------------------------
    # 设计：决策留在对话层（Agent 读树定动作），本类只提供确定性的"看"与"做"，
    # 零内嵌 LLM、零在线依赖。对标 browser-use 的 serializer + tools，但走
    # Playwright 栈。snapshot() 给每个可交互元素注入 data-wb-idx 并返回
    # [idx]<tag/> 紧凑树；click_index/input_index 等按 idx 定位执行。
    # =====================================================================
    def _load_snapshot_js(self):
        """读取 dom_snapshot.js 源码（缓存）。"""
        if self._snapshot_js is None:
            if not os.path.isfile(SNAPSHOT_JS):
                raise BrowserError("缺少 DOM 快照脚本：%s" % SNAPSHOT_JS)
            with open(SNAPSHOT_JS, encoding="utf-8") as f:
                self._snapshot_js = f.read()
        return self._snapshot_js

    def _require_idx(self, i):
        """校验 idx 在 selector_map 内，返回其定位信息。"""
        i = int(i)
        if i not in self._selector_map:
            valid = sorted(self._selector_map.keys())
            raise BrowserError(
                "idx=%s 不在最近一次快照内（有效 idx：%s）。"
                "页面可能已变化，请先重新 snapshot()。"
                % (i, valid[:20] if valid else "空"))
        return self._selector_map[i]

    def _settle(self, ms=None):
        """动作后限速 + 让页面反应（对标硬约束：浏览器 ≥0.8s）。"""
        self._page.wait_for_timeout(ms if ms is not None else ACTION_SETTLE_MS)

    def snapshot(self, interactive_only=False, viewport_only=True, include_text=True,
                 max_nodes=300, as_text=True, frame_idx=None):
        """抓当前页面的 DOM 索引树（眼睛）。

        返回 dict：{tree, selector_map, url, title, meta, nodes}。
        - selector_map：idx → {tag, xy, rect, role, disabled, attrs, css}，供 click_index 等定位。
        - tree：给对话层 Agent 读的 [idx]<tag attr/> 缩进文本（as_text=True 时生成）。
        - 新出现的可交互元素标 *[idx]（JS 端用持久 data-wb-uid 跨快照判定，不受 idx 重排影响）。
        密码字段的 value 已在 JS 端剥离，不会进快照（防泄露/防注入外传）。
        调用本方法会重置 selector_map——**每次交互后都应重新 snapshot**。
        """
        js = self._load_snapshot_js()
        opt = {
            "viewportOnly": bool(viewport_only),
            "includeText": bool(include_text),
            "interactiveOnly": bool(interactive_only),
            "maxNodes": int(max_nodes),
            "indexBase": 0,
            "clear": True,
        }
        page = self._page if frame_idx is None else self._page.frames[frame_idx]
        fidx = 0 if frame_idx is None else int(frame_idx)
        raw = page.evaluate(js, opt)
        selector_map = {}
        for n in raw.get("nodes", []):
            if n.get("kind") != "el":
                continue
            rect = n.get("rect") or {}
            selector_map[n["idx"]] = {
                "tag": n.get("tag"),
                "xy": [rect.get("x"), rect.get("y")],
                "rect": rect,
                "role": n.get("role") or "",
                "disabled": bool(n.get("disabled")),
                "attrs": n.get("attrs") or {},
                # data-wb-idx 是快照时注入的短期标记；data-wb-uid 是跨快照持久身份
                "css": '[data-wb-idx="%s"]' % n["idx"],
                "uid": n.get("uid"),
                # 元素所属 frame 序号：iframe 内元素定位要用对应 frame 的 locator，
                # 坐标兜底要加 iframe 在主文档的偏移（见 _resolve / click_index）
                "frame_idx": fidx,
            }
        self._selector_map = selector_map
        self._snapshot_frame_idx = fidx
        # url 统一用主页面 URL：iframe 快照时 raw.url 是 frame 自己的 URL（如 frame.html），
        # 但 browser_ctl 跨命令的 selector_map 校验是拿主页面 URL 比的，用 frame URL 会
        # 误判"页面已变"导致 iframe 内的 idx 映射被丢弃（→"有效 idx：空"）。
        raw_out = {
            "url": self._page.url or raw.get("url"),
            "title": raw.get("title") or "",
            "selector_map": selector_map,
            "nodes": raw.get("nodes", []),
            "meta": {
                "n_interactive": len(selector_map),
                "n_text": raw.get("textCount", 0),
                "truncated": raw.get("truncated", False),
                "viewport": [raw.get("vw"), raw.get("vh")],
                "frame_idx": frame_idx,
                "n_frames": len(self._page.frames),
            },
        }
        if as_text:
            raw_out["tree"] = self._render_tree(raw.get("nodes", []))
        self._last_snapshot = raw_out
        return raw_out

    @staticmethod
    def _render_tree(nodes):
        """把节点列表渲染成给 Agent 读的缩进文本树。"""
        lines = []
        for n in nodes:
            kind = n.get("kind")
            pad = "\t" * int(n.get("depth", 0))
            if kind == "el":
                attrs = n.get("attrs") or {}
                a = " ".join("%s=%s" % (k, v) for k, v in attrs.items())
                tag = n.get("tag", "")
                mark = "*" if n.get("is_new") else ""
                head = "%s%s[%s]<%s%s />" % (
                    pad, mark, n.get("idx"), tag, (" " + a) if a else "")
                r = n.get("rect") or {}
                if r.get("x") is not None:
                    head += " @(%s,%s)" % (r.get("x"), r.get("y"))
                if n.get("disabled"):
                    head += " (disabled)"
                lines.append(head)
            elif kind == "text":
                lines.append("%s%s" % (pad, n.get("text", "")))
            elif kind == "frame":
                lines.append("%s|IFRAME| src=%s name=%s" % (
                    pad, n.get("src", ""), n.get("name", "")))
            elif kind == "shadow":
                lines.append("%s|SHADOW(open)|" % pad)
            elif kind == "shadowend":
                lines.append("%s|SHADOWEND|" % pad)
        return "\n".join(lines)

    # -- 交互动作（手）------------------------------------------------------
    def _frame_for(self, info):
        """按快照记录的 frame_idx 返回元素所属 Frame（0/None=主文档）。
        iframe 内元素的 data-wb-idx 只存在于该 frame 的文档里，page.locator 穿不进去，
        必须用对应 frame 的 locator。"""
        fidx = info.get("frame_idx") or 0
        if not fidx:
            return self._page
        try:
            frames = self._page.frames
            if 0 <= fidx < len(frames):
                return frames[fidx]
        except Exception:
            pass
        return self._page

    def _viewport_xy(self, info):
        """把元素中心坐标转成主页面视口坐标。iframe 内元素的 xy 是相对 iframe 视口的，
        坐标点击兜底时必须加上 iframe 元素在主文档的偏移，否则点错位置。"""
        xy = info.get("xy") or []
        if len(xy) != 2 or xy[0] is None or xy[1] is None:
            return None
        x, y = float(xy[0]), float(xy[1])
        fidx = info.get("frame_idx") or 0
        if fidx:
            try:
                frames = self._page.frames
                if 0 <= fidx < len(frames):
                    bb = frames[fidx].frame_element().bounding_box()
                    if bb:
                        x += bb.get("x", 0); y += bb.get("y", 0)
            except Exception:
                pass
        return [x, y]

    def _resolve(self, i):
        """把 idx 解析成 Playwright locator（优先 data-wb-idx，穿透 shadow 时坐标兜底）。
        iframe 内元素用其所属 frame 的 locator（page.locator 穿不进 iframe）。"""
        info = self._require_idx(i)
        css = info.get("css")
        frame = self._frame_for(info)
        try:
            loc = frame.locator(css)
            if loc.count() > 0:
                return loc.first, info
        except Exception:
            pass
        return None, info

    def click_index(self, i, timeout_ms=8000, settle=None, force=False):
        """按 idx 点击。优先 locator.click()（可处理滚动到可见），
        失败/被遮挡时用坐标点击兜底（CDP 鼠标事件在合成器层穿透 iframe/shadow/cross-origin，
        对标 browser-use 的坐标点击优先设计）。"""
        loc, info = self._resolve(i)
        if self.policy:
            if loc is None:
                self.policy.require("interact", "write")
            else:
                self.policy.check_click(loc)
        where = "locator"
        try:
            if loc is not None:
                loc.click(timeout=timeout_ms, force=force)
            else:
                raise BrowserError("locator 不可用")
        except Exception as e:
            xy = self._viewport_xy(info)
            if xy:
                if self.policy:
                    raise BrowserError("点击结果不确定，请重新快照后核实，已停止坐标重试") from e
                where = "xy-fallback"
                self._say("idx=%s locator 点击失败(%s)，改坐标点击 @%s"
                          % (i, str(e)[:60], xy))
                self._page.mouse.click(xy[0], xy[1])
            else:
                raise BrowserError("idx=%s 点击失败且无坐标兜底：%s" % (i, str(e)[:120]))
        self._settle(settle)
        self._say("click idx=%s (%s) 完成" % (i, where))
        return {"ok": True, "idx": i, "via": where}

    def click_xy(self, x, y, settle=None):
        """坐标点击（穿透 iframe/shadow/自定义控件时用）。"""
        if self.policy:
            self.policy.require("interact", "write")
        self._page.mouse.click(float(x), float(y))
        self._settle(settle)
        self._say("click xy=(%s,%s) 完成" % (x, y))
        return {"ok": True, "xy": [x, y]}

    def click(self, selector, timeout_ms=8000, settle=None):
        """按 CSS 选择器点击（已知稳定选择器时直接用，省去 snapshot）。

        v2.6.0 加坐标兜底，与 click_index 保持同一套策略。实测原因：
        `locator.click()` 在**点击会触发 confirm/alert** 时会被堵到超时——模态对话框一开，
        渲染进程主线程就被占住，Playwright 等不到点击的回执；更糟的是**对话框事件在阻塞
        期间根本派发不出来**，handler 收不到 → 既不处置也不留痕，对话框一直挂在浏览器上。
        `mouse.click()` 走裸输入事件、不等"点击被处理完"，因此能正常弹框并被记录。
        """
        if self.policy:
            self.policy.check_click(self._page.locator(selector).first)
        try:
            self._page.click(selector, timeout=timeout_ms)
            where = "locator"
        except Exception as e:
            if self.policy:
                raise BrowserError("点击结果不确定，请重新快照后核实，已停止坐标重试") from e
            box = None
            try:
                loc = self._page.locator(selector).first
                if loc.is_visible():
                    box = loc.bounding_box()
            except Exception:
                box = None
            if not box:
                raise BrowserError("点击 %s 失败：%s" % (selector, str(e)[:160]))
            where = "xy-fallback"
            self._say("选择器点击超时(%s)，改坐标点击 @(%s,%s)"
                      % (str(e)[:50], int(box["x"] + box["width"] / 2),
                         int(box["y"] + box["height"] / 2)))
            self._page.mouse.click(box["x"] + box["width"] / 2,
                                   box["y"] + box["height"] / 2)
        self._settle(settle)
        self._say("click %s (%s) 完成" % (selector, where))
        return {"ok": True, "selector": selector, "via": where}

    def hover_index(self, i, settle=None):
        """按 idx 悬停。**只用坐标法**（`mouse.move`），不用 `locator.hover()`。

        两个实测理由：
        ① **合成事件骗不过 CSS**。`dispatchEvent(new MouseEvent('mouseover'))` 只能让
           JS 监听器触发，**纯 CSS 的 `:hover` 伪类不会响应**——实测元素背景与子项
           `display` 均不变。而大量导航菜单靠 CSS `:hover` 展开，必须真指针移动。
        ② `locator.hover()` 与 `locator.click()` 同源，在 CDP 接管通道下会卡在
           "waiting for element to be stable" 直到超时（2026-09-29 实测复现）。

        返回 `hovered` 标记该坐标上是否真的命中了目标元素（用 `elementFromPoint` 校验），
        否则 hover 可能落在遮挡层上，属**静默失败**，必须报出来。
        """
        loc, info = self._resolve(i)
        xy = self._viewport_xy(info)
        if not xy:
            raise BrowserError("idx=%s 无坐标信息，无法悬停（请先 snapshot）" % i)
        x, y = float(xy[0]), float(xy[1])
        if y < 0 or x < 0:
            # 元素在视口外：先滚到可见再取一次坐标
            try:
                if loc is not None:
                    loc.scroll_into_view_if_needed(timeout=3000)
                    self._page.wait_for_timeout(250)
                    box = loc.bounding_box()
                    if box:
                        x = box["x"] + box["width"] / 2
                        y = box["y"] + box["height"] / 2
            except Exception as e:
                raise BrowserError("idx=%s 不在视口内且滚动到可见失败：%s"
                                   % (i, str(e)[:100]))
            if y < 0 or x < 0:
                raise BrowserError("idx=%s 滚动后仍在视口外 (x=%s,y=%s)，无法悬停"
                                   % (i, int(x), int(y)))
        self._page.mouse.move(x, y)
        hit = self._hit_test(x, y, info)
        self._settle(settle)
        self._say("hover idx=%s @(%d,%d) 完成%s"
                  % (i, int(x), int(y), "" if hit["hovered"] else "（坐标未命中目标，见 hit）"))
        return {"ok": True, "idx": i, "xy": [int(x), int(y)], "via": "mouse-move",
                "hovered": bool(hit["hovered"]), "hit": hit}

    def _hit_test(self, x, y, info=None):
        """查该视口坐标上最顶层的元素是什么，用于判定悬停/点击是否真命中目标。

        这是防**静默失败**的关键：菜单被弹窗遮挡、被 sticky 头盖住时，动作照样返回 ok，
        但指针其实落在别处。把命中元素的身份回传给对话层，才能判断该不该继续。

        `hovered` 的判定：坐标上有元素（elementFromPoint 非空）**且**——若传入了 info，
        该元素落在目标内（`closest(css)` 命中；悬停子节点同样触发父级 `:hover`）。
        """
        css = (info or {}).get("css") or ""
        out = {"hovered": False, "top_tag": None, "top_id": None, "top_class": None}
        try:
            out = self._page.evaluate(
                """([x, y, css]) => {
                    const el = document.elementFromPoint(x, y);
                    if (!el) return {hovered: false, top_tag: null,
                                     top_id: null, top_class: null};
                    let hit = true;
                    if (css) {
                        try { hit = !!el.closest(css); }
                        catch (e) { hit = true; }   // 选择器异常时不误判为未命中
                    }
                    return {
                        hovered: hit,
                        top_tag: el.tagName.toLowerCase(),
                        top_id: el.id || null,
                        top_class: (el.className && typeof el.className === 'string')
                                   ? el.className.slice(0, 60) : null
                    };
                }""", [float(x), float(y), css]) or out
        except Exception as e:
            out["error"] = str(e)[:80]
        return out

    def _selector_box(self, selector, scroll=True, scroll_timeout=3000):
        """取选择器命中元素的中心坐标（视口坐标）。三级兜底，返回 (x, y) 或 None。

        坑（2026-09-29 实测）：CDP 接管通道下 `locator.scroll_into_view_if_needed` 会抛
        TimeoutError（与 `locator.click/hover` 卡死同源——locator 的 actionability 检查
        在此环境不可靠），但 `bounding_box()` 和 `getBoundingClientRect()` 都正常。
        所以**滚动失败绝不能当成"元素不存在"**，必须继续用可靠通道取坐标。
        """
        if scroll:
            try:
                self._page.locator(selector).first.scroll_into_view_if_needed(
                    timeout=scroll_timeout)
            except Exception:
                pass   # 滚动失败不致命，交给下面取坐标
        # 通道 1：locator.bounding_box()
        try:
            box = self._page.locator(selector).first.bounding_box()
            if box and box.get("width", 0) > 0:
                return box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
        except Exception:
            pass
        # 通道 2：evaluate getBoundingClientRect（最不依赖 locator 行为）
        try:
            r = self._page.evaluate(
                """(sel) => {
                    const el = document.querySelector(sel);
                    if (!el) return null;
                    const b = el.getBoundingClientRect();
                    if (!b.width && !b.height) return null;
                    return {x: b.x + b.width / 2, y: b.y + b.height / 2};
                }""", selector)
            if r:
                return r["x"], r["y"]
        except Exception:
            pass
        return None

    def hover(self, selector, timeout_ms=6000, settle=None):
        """按 CSS 选择器悬停。同样**只用坐标法**，理由见 `hover_index`。

        取坐标走 `_selector_box`（三级兜底）：滚动失败不误判为"元素不存在"，
        因为 CDP 接管下 locator 的 actionability 检查不可靠（见 `_selector_box`）。
        """
        xy = self._selector_box(selector, scroll_timeout=min(timeout_ms, 3000))
        if not xy:
            raise BrowserError("悬停 %s 失败：元素不存在、不可见或无边界框" % selector)
        x, y = xy
        self._page.mouse.move(x, y)
        hit = self._hit_test(x, y, {"css": selector})
        self._settle(settle)
        self._say("hover %s @(%d,%d) 完成" % (selector, int(x), int(y)))
        return {"ok": True, "selector": selector, "xy": [int(x), int(y)],
                "via": "mouse-move", "hovered": bool(hit["hovered"]), "hit": hit}

    def hover_xy(self, x, y, settle=None):
        """按坐标悬停（自定义控件、canvas 菜单等 DOM 定位不到的场景）。"""
        self._page.mouse.move(float(x), float(y))
        hit = self._hit_test(x, y)
        self._settle(settle)
        self._say("hover xy=(%s,%s) 完成" % (x, y))
        return {"ok": True, "xy": [x, y], "via": "mouse-move",
                "hovered": bool(hit["hovered"]), "hit": hit}

    def hover_off(self, settle=None):
        """把指针移出（悬停到视口左上角外的空白处），用于收起已展开的 CSS 菜单。

        纯 CSS `:hover` 菜单不会自己收——不移开指针，后续 snapshot 会一直带着展开态，
        容易误判页面结构。
        """
        self._page.mouse.move(1, 1)
        self._settle(settle or 300)
        self._say("hover_off 完成（指针已移出）")
        return {"ok": True}

    def input_index(self, i, text, clear=True, submit=False, settle=None):
        """按 idx 往输入框填值。clear 先清空；submit=True 末尾按 Enter。"""
        loc, info = self._resolve(i)
        if loc is None:
            raise BrowserError("idx=%s 无法定位输入框" % i)
        if (loc.get_attribute("type") or "").lower() == "password":
            raise BrowserError("密码框须由用户本人操作")
        if clear:
            loc.fill("")
        loc.fill(text)
        if submit:
            loc.press("Enter")
        self._settle(settle)
        self._say("input idx=%s 填入 %d 字符%s" % (i, len(text), " +Enter" if submit else ""))
        return {"ok": True, "idx": i, "len": len(text), "submitted": bool(submit)}

    def select_index(self, i, value=None, label=None, index=None, settle=None):
        """按 idx 操作原生 <select>：三选一（value / label / 序号）。"""
        loc, info = self._resolve(i)
        if loc is None:
            raise BrowserError("idx=%s 无法定位 select" % i)
        kw = {}
        if value is not None:
            kw["value"] = value
        elif label is not None:
            kw["label"] = label
        elif index is not None:
            kw["index"] = int(index)
        else:
            raise BrowserError("select_index 需要 value / label / index 之一")
        loc.select_option(**kw)
        self._settle(settle)
        self._say("select idx=%s → %s" % (i, kw))
        return {"ok": True, "idx": i, "selected": kw}

    def send_keys(self, keys, settle=None):
        """发送按键（Enter/Tab/Escape/组合键如 'Control+a'）。作用于当前焦点元素。"""
        self._page.keyboard.press(keys)
        self._settle(settle)
        self._say("send_keys %s 完成" % keys)
        return {"ok": True, "keys": keys}

    def scroll(self, direction="down", amount=None, settle=400):
        """滚动页面。direction: up/down/top/bottom。amount 为像素（默认 0.85 视口）。"""
        d = (direction or "down").lower()
        js_map = {
            "down": "window.scrollBy(0, %d)",
            "up": "window.scrollBy(0, -%d)",
            "top": "window.scrollTo(0, 0)",
            "bottom": "window.scrollTo(0, document.body.scrollHeight)",
        }
        if d not in js_map:
            raise BrowserError("scroll 方向需为 up/down/top/bottom，收到 %s" % direction)
        amt = amount if amount is not None else int(self.viewport.get("height", 900) * 0.85)
        expr = js_map[d] % amt if "%d" in js_map[d] else js_map[d]
        self._page.evaluate(expr)
        self._settle(settle)
        self._say("scroll %s 完成" % d)
        return {"ok": True, "direction": d}

    def go_back(self, settle=None):
        """浏览器后退。"""
        self._page.go_back()
        self._settle(settle)
        self._say("go_back 完成")
        return {"ok": True}

    def reload(self, wait_until=None, timeout_ms=None):
        """刷新当前页。**不等价于 `goto(当前 URL)`**——实测：POST 表单提交后停在结果页，
        `goto(url)` 会重新发一个 **GET**（拿到完全不同的页面），只有 `reload()` 才会
        **重放原 POST**。后台系统"提交后刷新看结果"的场景，用 goto 会静默拿错页面。

        等待沿用 goto 的 networkidle→load→domcontentloaded 降级链（SPA 长连接下
        networkidle 永不满足，直接等会超时）。刷新后 DOM 重建，**旧 idx 全部失效**，
        故清空索引表并提示重新 snapshot，避免拿旧 idx 点到错位的元素。
        """
        timeout = timeout_ms or self.timeout_ms
        chain = [wait_until] if wait_until else list(WAIT_CHAIN)
        last_err = None
        for state in chain:
            try:
                t0 = time.time()
                self._page.reload(wait_until=state, timeout=timeout)
                self._selector_map = {}
                self._snapshot_frame_idx = None
                self._say("reload 完成 (%s, %.1fs)；DOM 已重建，请重新 snapshot"
                          % (state, time.time() - t0))
                return {"ok": True, "url": self._page.url, "state": state}
            except Exception as e:
                last_err = e
                if state != chain[-1]:
                    self._say("reload 等待 %s 超时/失败(%s)，降级到下一级"
                              % (state, str(e)[:100]))
                    continue
        raise BrowserError("reload 失败：%s" % str(last_err)[:160])

    def go_forward(self, settle=None):
        """浏览器前进。"""
        self._page.go_forward()
        self._settle(settle)
        self._say("go_forward 完成")
        return {"ok": True}

    def upload_file(self, i, path, settle=None):
        """按 idx 给 <input type=file> 设置文件（对标 browser-use upload_file）。"""
        loc, info = self._resolve(i)
        if loc is None:
            raise BrowserError("idx=%s 无法定位 file input" % i)
        loc.set_input_files(path)
        self._settle(settle)
        self._say("upload idx=%s ← %s" % (i, path))
        return {"ok": True, "idx": i, "path": path}

    def evaluate(self, js, settle=None):
        """执行任意 JS。**会改 DOM**——执行后必须重新 snapshot（对标 browser-use 约束）。"""
        out = self._page.evaluate(js)
        self._settle(settle)
        self._say("evaluate 完成（DOM 可能已变，请重新 snapshot）")
        return {"ok": True, "result": out}

    def list_tabs(self):
        """列出当前 context 内所有标签页。"""
        return [{"i": n, "url": p.url, "title": p.title()}
                for n, p in enumerate(self._context.pages)]

    def switch_tab(self, i):
        """切换到第 i 个标签页（对标 browser-use switch）。"""
        pages = self._context.pages
        i = int(i)
        if i < 0 or i >= len(pages):
            raise BrowserError("标签页 idx=%s 越界（共 %d 个）" % (i, len(pages)))
        if self.policy:
            self.policy.check(pages[i].url)
            if pages[i] != self._page:
                self.policy.protect(pages[i], self._owns_context)
        self._page = pages[i]
        self._page.bring_to_front()
        self._say("switch_tab → %d (%s)" % (i, self._page.url[:60]))
        return {"ok": True, "i": i, "url": self._page.url}

    # -- 产出物 -------------------------------------------------------------
    def screenshot(self, path, full_page=True, selector=None, timeout_ms=15000, retries=2):
        """截图（取证与验收用）。

        headless=new + 系统 Chrome 在麒麟上有个实测怪癖：**每隔一次截图会卡在
        "waiting for fonts to load" 直到超时**（与 full_page/viewport 无关，纯交替）。
        截图是存证关键能力，不能靠运气——这里带短超时重试：单次失败就重试，
        交替失败时第二次必成。retries=0 可关闭重试（回到旧行为）。

        但**国产浏览器上是必现超时而非交替**（实测 360 安全浏览器 13.4 / Chromium 126：
        连续重试全部卡死在同一句），重试救不回来。因此重试耗尽后会降级到
        `Page.captureScreenshot` 直抓——绕开 playwright 的字体等待管线，实测可用。
        full_page=selector 元素截图在兜底分支里退化为整页截图（保出图优先）。
        """
        os.makedirs(os.path.dirname(os.path.abspath(path)) or ".", exist_ok=True)

        def _do_shot():
            if selector:
                el = self._page.query_selector(selector)
                if el:
                    el.screenshot(path=path, timeout=timeout_ms)
                    return "元素截图"
            self._page.screenshot(path=path, full_page=full_page, timeout=timeout_ms)
            return "截图"

        def _cdp_shot():
            """终极兜底：页面级 CDP Page.captureScreenshot（绕开字体等待管线）。"""
            cdp = self._context.new_cdp_session(self._page)
            try:
                params = {"format": "png"}
                if full_page and not selector:
                    params["captureBeyondViewport"] = True
                res = cdp.send("Page.captureScreenshot", params)
                with open(path, "wb") as fh:
                    fh.write(base64.b64decode(res["data"]))
            finally:
                try:
                    cdp.detach()
                except Exception:
                    pass
            return "整页截图" if (full_page and not selector) else "CDP 截图"

        last_err = None
        for attempt in range(retries + 1):
            try:
                kind = _do_shot()
                if attempt:
                    self._say("%s（第 %d 次重试成功）→ %s" % (kind, attempt, path))
                else:
                    self._say("%s → %s" % (kind, path))
                return path
            except Exception as e:
                last_err = e
                self._say("截图第 %d 次失败(%s)，%s"
                          % (attempt + 1, str(e)[:60].replace("\n", " "),
                             "重试" if attempt < retries else "转 CDP 兜底"))
        # 重试全废 → 降级 CDP 直抓（国产浏览器必现超时场景的唯一活路）
        try:
            kind = _cdp_shot()
            self._say("%s（CDP 兜底）→ %s" % (kind, path))
            return path
        except Exception as e2:
            raise BrowserError(
                "截图失败：playwright 重试 %d 次 + CDP 兜底均未成功\n"
                "  playwright: %s\n  CDP: %s"
                % (retries, str(last_err)[:120], str(e2)[:120]))

    def pdf(self, path, format="A4"):
        """导出 PDF（**仅 headless 支持**，且仅 Chromium）。"""
        if not self.headless:
            raise BrowserError("PDF 导出要求 headless=True（Chromium 限制）")
        os.makedirs(os.path.dirname(os.path.abspath(path)) or ".", exist_ok=True)
        self._page.pdf(path=path, format=format, print_background=True)
        self._say("PDF → %s" % path)
        return path

    def isolated_state(self):
        if not self._owns_context:
            raise BrowserError("禁止导出接管浏览器的共享登录态")
        return self._context.storage_state()

    def save_state(self, path):
        """保存登录态（Cookie + localStorage），供下次免登录复用。

        **安全**：该文件等同登录凭证，必须 gitignore、勿外发。
        """
        write_private_json(path, self.isolated_state())
        self._say("登录态已保存 → %s（等同凭证，注意保管）" % path)
        return path

    def set_cookie_header(self, cookie_string, domain=None, target_url=None):
        """把一行 `k1=v1; k2=v2` 形式的 Cookie 注入 context（复用 web_client 的凭据格式）。"""
        if not cookie_string:
            return 0
        if self.policy and not self._owns_context:
            raise BrowserError("接管模式使用已有登录态，禁止向共享浏览器注入 Cookie")
        if not domain:
            from urllib.parse import urlsplit
            target = urlsplit(target_url or self._page.url or "")
            if target.scheme not in ("http", "https") or not target.hostname or target.username is not None:
                raise BrowserError("注入 Cookie 需要明确的 HTTP(S) 目标")
            origin = "%s://%s/" % (target.scheme, target.netloc)
        cookies = []
        for part in cookie_string.split(";"):
            part = part.strip()
            if not part or "=" not in part:
                continue
            k, v = part.split("=", 1)
            c = {"name": k.strip(), "value": v.strip()}
            if domain:
                c["domain"] = domain
                c["path"] = "/"
            else:
                c["url"] = origin
            cookies.append(c)
        if cookies:
            self._context.add_cookies(cookies)
            self._say("注入 %d 个 Cookie（domain=%s）" % (len(cookies), domain or "-"))
        return len(cookies)

    def new_page(self):
        """在同一 context 内开新标签（复用登录态）。"""
        return self._context.new_page()

    # -- 关闭与清理 ---------------------------------------------------------
    def close(self):
        """关闭浏览器并清理自己启动的进程。**必须在 finally 里调用**。

        CDP 接管（B4 持久会话）时只断开连接，不关别人的 context/page——
        否则会误关用户的标签页，下一条 CLI 命令重连时就没页面可用了。
        """
        if self.policy:
            self.policy.finish()
        is_cdp = bool(self._actual_channel and str(self._actual_channel).startswith("cdp"))
        # 复用别人的 context：不关 context、不关 page
        if self._owns_context:
            try:
                if self._context is not None:
                    self._context.close()
            except Exception as e:
                self._say("关闭 context 出错（忽略）: %s" % str(e)[:80])
        elif is_cdp:
            self._say("CDP 复用模式：保留 context/标签页，仅断开连接")
        # CDP 接管时 browser.close() 会断开 WebSocket 连接（不杀用户的 Chrome 进程）
        try:
            if self._browser is not None:
                self._browser.close()
        except Exception as e:
            self._say("关闭 browser 出错（忽略）: %s" % str(e)[:80])
        try:
            if self._pw is not None:
                self._pw.stop()
        except Exception:
            pass
        self._context = self._browser = self._pw = self._page = None
        # 清理本会话启动的实例（clone 通道）。relaunch 出来的属于用户的主浏览器，不杀。
        if self._owned_proc is not None:
            try:
                import browser_inventory as _bi
                _bi._kill_tree(self._owned_proc, wait=3.0)
                self._say("已关闭本会话启动的浏览器实例 pid=%s" % self._owned_proc.pid)
            except Exception as e:
                self._say("清理实例进程出错（忽略）：%s" % type(e).__name__)
            self._owned_proc = None
        # 清掉复制出来的临时 profile，避免每次运行都在 ~/.config 下堆一份
        # 只删本会话自己 mkdtemp 出来的 clone 副本（self._clone_dir 无其它赋值来源）
        if self._clone_dir and os.path.isdir(self._clone_dir):
            try:
                # 带重试：浏览器子进程可能仍未释放文件，单次 rmtree 会静默失败
                for _ in range(3):
                    shutil.rmtree(self._clone_dir, ignore_errors=True)
                    if not os.path.isdir(self._clone_dir):
                        break
                    time.sleep(0.6)
                if os.path.isdir(self._clone_dir):
                    self._say("临时 profile 未能完全清理（进程仍占用）：%s" % self._clone_dir)
                else:
                    self._say("已清理临时 profile：%s" % self._clone_dir)
            except Exception:
                pass
            self._clone_dir = None

    def kill_leftover(self):
        """兜底清理：杀掉本会话启动但没正常退出的浏览器进程。"""
        if not self._pid:
            return False
        try:
            os.kill(self._pid, 9)
            self._say("清理残留进程 pid=%s" % self._pid)
            return True
        except (OSError, ProcessLookupError):
            return False


# ---------------------------------------------------------------------------
# 离线自测（不发网络请求，只验证纯逻辑与环境探测）
# ---------------------------------------------------------------------------
def _selftest():
    ok, fail = [], []

    def check(name, cond, detail=""):
        (ok if cond else fail).append(
            "%s %s%s" % ("PASS" if cond else "FAIL", name,
                         ("  → " + str(detail)[:110]) if detail and not cond else ""))

    # 1) 内存读取
    mem = available_mem_mb()
    check("内存-MemAvailable可读", mem == -1 or mem > 0, mem)

    # 2) Chrome 查找（版本解析容错）
    chrome, cver = find_chrome()
    check("Chrome-路径为可执行文件或None",
          chrome is None or (os.path.exists(chrome) and os.access(chrome, os.X_OK)), chrome)
    check("Chrome-版本号格式", cver is None or cver == "" or re.match(r"^\d+(\.\d+)+$", cver),
          cver)

    # 3) playwright 可用性判断
    pw = playwright_available()
    check("playwright-探测返回bool", isinstance(pw, bool))

    # 4) bundled 检测
    b_ok, cache, dirs = bundled_chromium_ready()
    check("bundled-cache目录类型", isinstance(cache, str))
    check("bundled-dirs为列表", isinstance(dirs, list))

    # 5) doctor 结构完整
    rep = doctor(verbose=False)
    for key in ("playwright", "channels", "resources", "recommend", "usable"):
        check("doctor-含%s" % key, key in rep)
    check("doctor-channels含三通道信息",
          "system_chrome" in rep["channels"] and "mirror_chromium" in rep["channels"])
    check("doctor-fix命令含镜像源",
          (rep["playwright"]["fix"] is None
           or PIP_MIRROR in rep["playwright"]["fix"]))
    check("doctor-chromium修复含npmmirror",
          (rep["channels"]["mirror_chromium"]["fix"] is None
           or PW_DOWNLOAD_HOST in rep["channels"]["mirror_chromium"]["fix"]))
    check("doctor-usable为bool", isinstance(rep["usable"], bool))
    check("doctor-usable与recommend一致",
          (rep["usable"] is True) == ("先装" not in (rep["recommend"] or "")
                                      and "无可用浏览器" not in (rep["recommend"] or "")))

    # 6) 常量正确性
    check("常量-no-sandbox在默认参数", "--no-sandbox" in DEFAULT_ARGS)
    check("常量-disable-dev-shm-usage在默认参数",
          "--disable-dev-shm-usage" in DEFAULT_ARGS)
    check("常量-等待降级链三级", WAIT_CHAIN == ("networkidle", "load", "domcontentloaded"))
    check("常量-pip镜像为清华源", "tuna" in PIP_MIRROR)
    check("常量-下载源为npmmirror", "npmmirror" in PW_DOWNLOAD_HOST)

    # 7) 会话参数与内存保护逻辑
    s = BrowserSession(channel="auto", headless=True)
    check("会话-默认headless", s.headless is True)
    check("会话-默认viewport", s.viewport["width"] == 1366)
    check("会话-默认等待策略", s.wait_until == "networkidle")
    # 内存不足时必须拒绝启动（构造极端阈值验证保护逻辑生效）
    global MIN_AVAIL_MEM_MB
    saved = MIN_AVAIL_MEM_MB
    try:
        MIN_AVAIL_MEM_MB = 10 ** 9   # 设成天文数字，必然触发保护
        if not playwright_available():
            # start() 里"playwright 是否安装"的检查排在"内存保护"之前，缺 playwright 时
            # 抛出的 BrowserError 文案是"未安装 playwright"而非"可用内存…"。
            # 这条断言此时**测不到内存保护逻辑**，属环境不具备条件 → 按 skip 记通过，
            # 与下面 mem < 0 的"跳过（无法读内存）"保持同一套语义。
            # 否则在低配/未装 playwright 的机器上跑自测会显示 FAIL，看起来像一次回归失败。
            check("内存保护-不足时拒绝启动", True, "跳过（未装 playwright）")
        elif mem >= 0:
            try:
                BrowserSession(check_mem=True).start()
                check("内存保护-不足时拒绝启动", False, "竟然启动成功了")
            except BrowserError as e:
                check("内存保护-不足时拒绝启动", "可用内存" in str(e), str(e)[:80])
        else:
            check("内存保护-不足时拒绝启动", True, "跳过（无法读内存）")
    finally:
        MIN_AVAIL_MEM_MB = saved

    # 8) CDP 端点探测（不可达时必须干净返回 False，不抛异常）
    alive, info = cdp_alive("http://127.0.0.1:59999", timeout=3)
    check("CDP-不可达返回False不抛异常", alive is False)

    # 8b) 接管层（v2.2.0）：默认值推导与向后兼容
    s_plain = BrowserSession()
    check("接管-未指定浏览器时默认never（保持老行为）", s_plain.attach == "never",
          s_plain.attach)
    check("接管-未指定浏览器时不进接管流程", s_plain._should_attach() is False)
    s_spec = BrowserSession(browser="chrome")
    check("接管-指定浏览器时默认auto", s_spec.attach == "auto", s_spec.attach)
    check("接管-指定浏览器时进接管流程", s_spec._should_attach() is True)
    s_old = BrowserSession(cdp_endpoint="http://127.0.0.1:9333")
    check("接管-老cdp用法不进接管流程（向后兼容）", s_old._should_attach() is False)
    check("接管-非法attach值回退never",
          BrowserSession(attach="乱写").attach == "never")
    # ws:// 端点必须走 TCP 探活而不是 HTTP（144+ 官方模式没有 HTTP 发现接口）
    alive_ws, _ = cdp_alive("ws://127.0.0.1:59999/devtools/browser/x", timeout=2)
    check("CDP-ws端点未监听时返回False", alive_ws is False)
    check("CDP-ws端点不抛异常", isinstance(alive_ws, bool))

    # 9) 通用 browser use：索引树渲染（纯逻辑，离线可测）
    nodes = [
        {"kind": "el", "depth": 0, "idx": 1, "tag": "input",
         "attrs": {"id": "q", "type": "text"}, "role": "searchbox",
         "disabled": False, "rect": {"x": 60, "y": 30}},
        {"kind": "text", "depth": 1, "text": "搜索框下方提示"},
        {"kind": "el", "depth": 0, "idx": 2, "tag": "button",
         "attrs": {"aria-label": "Submit"}, "role": "",
         "disabled": True, "rect": {"x": 200, "y": 30}, "is_new": True},
        {"kind": "frame", "depth": 0, "src": "http://x/ad", "name": "ad"},
        {"kind": "shadow", "depth": 0, "open": True},
        {"kind": "shadowend", "depth": 0},
    ]
    tree = BrowserSession._render_tree(nodes)
    check("render_tree-可交互行含idx与标签", "[1]<input" in tree and "id=q" in tree)
    check("render_tree-坐标已渲染", "@(60,30)" in tree)
    check("render_tree-disabled标注", "(disabled)" in tree)
    check("render_tree-新元素星标", "*[2]<button" in tree)
    check("render_tree-文本行缩进", "\n\t搜索框下方提示" in tree)
    check("render_tree-iframe标记", "|IFRAME| src=http://x/ad" in tree)
    check("render_tree-shadow标记", "|SHADOW(open)|" in tree and "|SHADOWEND|" in tree)
    check("render_tree-空列表返回空串", BrowserSession._render_tree([]) == "")

    # 10) _require_idx：未知 idx 必须抛 BrowserError 且提示重新 snapshot
    s2 = BrowserSession()
    s2._selector_map = {3: {"tag": "button", "xy": [1, 2], "css": '[data-wb-idx="3"]'}}
    try:
        s2._require_idx(99)
        check("require_idx-未知idx抛异常", False, "竟未抛")
    except BrowserError as e:
        check("require_idx-未知idx抛异常", "重新 snapshot" in str(e), str(e)[:60])
    check("require_idx-已知idx返回信息", s2._require_idx(3)["tag"] == "button")

    # 11) 常量：快照脚本路径存在、动作限速 ≥0.8s（对标硬约束）
    check("常量-dom_snapshot.js存在", os.path.isfile(SNAPSHOT_JS), SNAPSHOT_JS)
    check("常量-动作限速≥800ms", ACTION_SETTLE_MS >= 800, ACTION_SETTLE_MS)

    # 12) JS 原生对话框（v2.6.0）：必须留痕 + 默认行为零回归
    class _FakeDialog(object):
        def __init__(self, t, msg):
            self.type = t
            self.message = msg
            self.acted = None
        def accept(self, v=None):
            self.acted = "accept:%s" % v
        def dismiss(self):
            self.acted = "dismiss"

    sd = BrowserSession()
    check("对话框-默认策略为dismiss（等同Playwright默认，零回归）",
          sd._dialog_policy == "dismiss", sd._dialog_policy)
    d1 = _FakeDialog("confirm", "确定删除？")
    sd._on_dialog(d1)
    check("对话框-默认处置为dismiss", d1.acted == "dismiss", d1.acted)
    check("对话框-记录含type", sd._dialogs[0]["type"] == "confirm")
    check("对话框-记录含message（可审计）",
          sd._dialogs[0]["message"] == "确定删除？", sd._dialogs[0])
    sd.set_dialog_policy("accept")
    d2 = _FakeDialog("prompt", "请输入名称")
    sd._on_dialog(d2)
    check("对话框-accept策略生效", (d2.acted or "").startswith("accept"), d2.acted)
    check("对话框-accept也留痕", len(sd._dialogs) == 2, len(sd._dialogs))
    sd.set_dialog_policy("accept", prompt_text="abc")
    d3 = _FakeDialog("prompt", "请输入名称")
    sd._on_dialog(d3)
    check("对话框-prompt_text传入", d3.acted == "accept:abc", d3.acted)
    try:
        sd.set_dialog_policy("随便写")
        check("对话框-非法策略报错", False, "竟未抛")
    except BrowserError:
        check("对话框-非法策略报错", True)
    check("对话框-drain返回全部并清空",
          len(sd.drain_dialogs()) == 3 and sd.drain_dialogs() == [])
    check("对话框-wait_dialog超时返回空列表（不抛异常）",
          sd.wait_dialog(timeout_ms=0) == [])
    check("对话框-dialog_records为副本", isinstance(sd.dialog_records, list))

    # 13) 下载（v2.6.0）：参数校验与失败可解释（不碰文件系统、不起浏览器）
    check("下载-初始无接管目录", sd._download_dir is None)
    try:
        sd.set_download_dir("")
        check("下载-空路径报错", False, "竟未抛")
    except BrowserError:
        check("下载-空路径报错", True)
    try:
        sd.expect_download("不是可调用对象")
        check("下载-action必须可调用", False, "竟未抛")
    except BrowserError:
        check("下载-action必须可调用", True)
    check("下载-有expect_download方法", callable(sd.expect_download))

    # 14) hover / reload（v2.6.1）：坐标法悬停 + 命中校验 + 刷新（离线，用 fake page）
    check("悬停-有hover_index方法", callable(sd.hover_index))
    check("悬停-有hover方法", callable(sd.hover))
    check("悬停-有hover_xy方法", callable(sd.hover_xy))
    check("悬停-有hover_off方法", callable(sd.hover_off))
    check("刷新-有reload方法", callable(sd.reload))
    check("刷新-有go_forward方法", callable(sd.go_forward))

    # 14a) hover_index 无坐标信息必须报错（纯逻辑：_resolve+_viewport_xy 不碰 page）
    sh = BrowserSession()
    sh._selector_map = {7: {"tag": "li", "css": '[data-wb-idx="7"]'}}  # 无 xy
    try:
        sh.hover_index(7)
        check("悬停-无坐标信息报错", False, "竟未抛")
    except BrowserError as e:
        check("悬停-无坐标信息报错", "snapshot" in str(e) or "坐标" in str(e), str(e)[:60])

    # 14b) _hit_test：用 fake page 验证 closest 命中判定与返回结构
    class _FakeMouse:
        def __init__(self): self.moves = []
        def move(self, x, y): self.moves.append((x, y))

    class _FakePage:
        def __init__(self, top_in_target=True):
            self.mouse = _FakeMouse()
            self.url = "http://x/result"
            self._top_in_target = top_in_target
            self.waited = []
        def wait_for_timeout(self, ms): self.waited.append(ms)
        def evaluate(self, expr, arg=None):
            if isinstance(arg, list) and len(arg) == 3:   # _hit_test 的 [x,y,css]
                css = arg[2]
                if not css:
                    return {"hovered": True, "top_tag": "li", "top_id": None,
                            "top_class": "item"}
                return {"hovered": self._top_in_target, "top_tag": "li",
                        "top_id": None, "top_class": "item"}
            return None
        def reload(self, wait_until=None, timeout=None):
            self.waited.append("reload:%s" % wait_until)

    fp_hit = _FakePage(top_in_target=True)
    sh2 = BrowserSession(); sh2._page = fp_hit
    r_hit = sh2._hit_test(100, 50, {"css": '[data-wb-idx="7"]'})
    check("命中校验-命中目标hovered为真", r_hit["hovered"] is True, r_hit)
    check("命中校验-返回顶层元素身份", r_hit["top_tag"] == "li", r_hit)
    fp_miss = _FakePage(top_in_target=False)
    sh3 = BrowserSession(); sh3._page = fp_miss
    r_miss = sh3._hit_test(100, 50, {"css": '[data-wb-idx="7"]'})
    check("命中校验-被遮挡时hovered为假（防静默失败）", r_miss["hovered"] is False, r_miss)
    r_nocss = sh2._hit_test(100, 50)   # 不传 css：只表示坐标上有元素
    check("命中校验-无css时坐标有元素即hovered", r_nocss["hovered"] is True, r_nocss)

    # 14c) hover_xy 走 mouse.move + 返回 hovered/hit 字段
    sh4 = BrowserSession(); sh4._page = _FakePage(top_in_target=True)
    r_xy = sh4.hover_xy(120, 60)
    check("悬停-hover_xy真发指针移动", sh4._page.mouse.moves == [(120.0, 60.0)],
          sh4._page.mouse.moves)
    check("悬停-hover_xy经mouse-move（非locator）", r_xy["via"] == "mouse-move", r_xy)
    check("悬停-hover_xy返回命中信息", "hit" in r_xy and r_xy["ok"] is True, r_xy)

    # 14d) reload 走降级链、刷新后清空旧 idx（防拿旧 idx 点错位）
    sh5 = BrowserSession(); sh5._page = _FakePage()
    sh5._selector_map = {1: {"css": "a"}}; sh5._snapshot_frame_idx = 2
    rr = sh5.reload(wait_until="load")
    check("刷新-reload调用page.reload", any(str(w).startswith("reload:")
                                          for w in sh5._page.waited), sh5._page.waited)
    check("刷新-reload后清空idx映射", sh5._selector_map == {}, sh5._selector_map)
    check("刷新-reload后清frame序号", sh5._snapshot_frame_idx is None)
    check("刷新-reload返回url", rr.get("url") == "http://x/result", rr)

    print("=" * 64)
    print("  browser_engine.py --selftest (v%s, 离线，无网络请求)" % __version__)
    print("=" * 64)
    for line in ok:
        print("  " + line)
    for line in fail:
        print("  " + line)
    print("-" * 64)
    print("  通过 %d / %d" % (len(ok), len(ok) + len(fail)))
    print("  当前环境: playwright=%s chrome=%s bundled=%s mem=%sMB"
          % (pw, chrome or "-", b_ok, mem))
    print("=" * 64)
    return 0 if not fail else 1


def _cli():
    import argparse
    ap = argparse.ArgumentParser(description="浏览器通道底座（环境体检 / 自测）")
    ap.add_argument("--doctor", action="store_true", help="环境体检：三通道能否用")
    ap.add_argument("--json", action="store_true", help="doctor 输出 JSON")
    ap.add_argument("--selftest", action="store_true", help="离线自测")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(_selftest())
    rep = doctor(verbose=not a.json)
    if a.json:
        print(json.dumps(rep, ensure_ascii=False, indent=2))
    if not a.doctor and not a.json:
        sys.exit(0 if rep["usable"] else 1)
    sys.exit(0 if rep["usable"] else 1)


if __name__ == "__main__":
    if "--selftest" in sys.argv[1:]:
        sys.exit(_selftest())
    _cli()
