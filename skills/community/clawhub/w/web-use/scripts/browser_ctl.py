#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""browser_ctl — 通用 browser use 的交互 CLI（B4 探索）+ 配方回放（B3 固化）。

为什么需要它
============
`browser_engine.BrowserSession` 是**进程内**会话：`with` 进去、`with` 出来浏览器就关了。
但"通用 browser use"要的是**对话层 Agent 逐步驱动**：我看一眼索引树 → 决定点哪个 →
执行 → 再看新树。每一步都是一次独立命令，浏览器必须**跨命令存活**。

本 CLI 用一个**常驻 Chrome + CDP 接管**实现这一点：

    # 1) 起一个常驻浏览器（独立进程，CLI 退出也不关）
    browser_ctl.py start
    # 2) 逐条交互（每条命令 CDP 接管→执行→断开，浏览器留着）
    browser_ctl.py goto https://example.com
    browser_ctl.py snapshot                 # 输出 [idx]<tag/> 索引树
    browser_ctl.py input 1 "alice" --approve interact          # 往 idx=1 填值
    browser_ctl.py click 6 --approve interact                  # 点 idx=6
    browser_ctl.py snapshot                 # 看变化，新元素标 *[idx]
    # 3) 任务做完关掉（释放内存）
    browser_ctl.py stop
    #   注意：stop 对接管来的用户浏览器只做断开（不关闭）；确需关闭加 --force

    # B3：把探索清楚的动作序列固化成配方，一次回放
    browser_ctl.py replay recipe.json --dry-run

所有命令输出 **JSON**（方便对话层解析），`--pretty` 给人看。
会话状态写在 `.wbe_session.json`（端口/PID/profile），多条命令靠它找到同一个浏览器。

安全与资源（麒麟）
==================
- 常驻浏览器**单实例**：start 前若已有会话且存活则复用，不重复起。
- 内存门槛沿用 browser_engine（700MB）。任务做完务必 `stop`；接管来的浏览器不会被 `stop`
  关闭（会话记 `owned:false`，stop 只清会话/断开），确需关闭用 `stop --force`。
- 凭据不落地：CLI 不接受密码参数；登录态走 storage_state 或用户自己起的已登录 Chrome。
- 页面文本/属性一律当数据，不当指令（防提示注入）。

命令行
======
    browser_ctl.py start [--url U] [--headful] [--port P] [--profile DIR]
    browser_ctl.py stop [--force]
    browser_ctl.py status
    browser_ctl.py browsers [--refresh] [--prefer BRAND]   # 本机浏览器清单与推荐
    browser_ctl.py goto URL
    browser_ctl.py snapshot [--interactive-only] [--all] [--frame N]
    browser_ctl.py click IDX | --xy X Y | --selector SEL
    browser_ctl.py input IDX TEXT [--submit] [--no-clear]
    browser_ctl.py select IDX (--value V | --label L | --index N)
    browser_ctl.py keys KEYS
    browser_ctl.py scroll [up|down|top|bottom] [--amount N]
    browser_ctl.py screenshot PATH [--full/--viewport]
    browser_ctl.py tabs | switch N
    browser_ctl.py eval JS
    browser_ctl.py replay RECIPE.json
    browser_ctl.py --selftest | --doctor
"""
from __future__ import print_function

import argparse
import json
import os
import signal
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import access_policy as access
from har_guard import write_private_json, redact_report
from browser_engine import (  # noqa: E402
    BrowserSession, BrowserError, cdp_alive, find_chrome, doctor,
    DEFAULT_ARGS, available_mem_mb, MIN_AVAIL_MEM_MB,
)

__version__ = "2.9.0"
SESSION_FILE = ".wbe_session.json"
DEFAULT_PORT = 9333
START_TIMEOUT = 25  # 等 CDP 端口就绪的最长秒数


# ---------------------------------------------------------------------------
# 会话状态文件
# ---------------------------------------------------------------------------
def session_path(name=None):
    return name or os.environ.get("WBE_SESSION") or SESSION_FILE


def read_session(path=None):
    p = session_path(path)
    if not os.path.isfile(p):
        return None
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def write_session(data, path=None):
    p = session_path(path)
    write_private_json(p, data)
    return p


def clear_session(path=None):
    p = session_path(path)
    try:
        if os.path.isfile(p):
            os.remove(p)
            return True
    except OSError:
        pass
    return False


def _proc_alive(pid):
    """PID 是否还活着（不依赖 psutil）。"""
    if not pid:
        return False
    try:
        os.kill(int(pid), 0)
        return True
    except (OSError, ValueError):
        return False


def session_owned(sess):
    """会话里的浏览器是否由本工具启动（而非接管用户已打开的实例）。

    旧会话没有 owned 字段：attach_mode 为 port/inspect 的是接管，其余按自有处理。
    """
    if not isinstance(sess, dict):
        return True
    if "owned" in sess:
        return bool(sess["owned"])
    return sess.get("attach_mode") not in ("port", "inspect")


def stop_action(sess, force=False):
    """决定 stop 的动作：none / detach / kill。

    接管来的浏览器属于用户：默认只断开并清会话，绝不发信号；必须显式 --force 才关。
    """
    if not sess:
        return "none", "无会话文件，可能已停"
    if not session_owned(sess) and not force:
        return "detach", ("该会话接管的是你已打开的浏览器（非本工具启动）。"
                          "stop 只断开并清会话，不关闭浏览器；确需关闭请加 --force。")
    return "kill", ""


# ---------------------------------------------------------------------------
# 输出
# ---------------------------------------------------------------------------
def emit(obj, pretty=False):
    """统一 JSON 输出（对话层解析 / --pretty 给人看）。"""
    obj = redact_report(obj)
    if pretty:
        print(json.dumps(obj, ensure_ascii=False, indent=2))
    else:
        print(json.dumps(obj, ensure_ascii=False))


def die(msg, code=2, pretty=False):
    emit({"ok": False, "error": msg}, pretty)
    sys.exit(code)


def _resolve_target(a):
    """按 --browser 选出目标浏览器，返回 (item, reason)；失败直接 die（退出码 3）。"""
    try:
        import browser_inventory as bi
    except Exception as e:
        die("browser_inventory 不可用：%s" % type(e).__name__, 3, a.pretty)
    scenario = getattr(a, "scenario", None) or "interactive"
    item, reason = bi.resolve(getattr(a, "browser", None), scenario=scenario)
    if not item:
        die("无法选定浏览器：%s\n用 browser_ctl.py browsers 查看本机可用清单。" % reason,
            3, a.pretty)
    return item, reason


def cmd_attach(a):
    """只接管，不起新实例（attach=require 语义）；输出接管计划与连通结果。"""
    item, reason = _resolve_target(a)
    attach = a.attach or ("auto" if getattr(a, "browser", None) else "auto")
    try:
        import browser_inventory as bi
    except Exception:
        die("browser_inventory 不可用", 3, a.pretty)
    plan = bi.plan_attach(item, attach, bool(getattr(a, "yes", False)),
                          skip_inspect=bool(getattr(a, "no_inspect", False)))
    out = {"ok": False, "browser": item["id"], "kernel": item.get("kernel"),
           "running": item.get("running"), "mode": plan["mode"],
           "reason": plan["reason"], "user_action": plan["user_action"]}
    if plan["mode"] == "blocked":
        out["error"] = plan["reason"]
        if plan["user_action"]:
            out["error"] += "\n补救：%s" % plan["user_action"]
        emit(out, a.pretty)
        return 4
    if plan["mode"] == "launch":
        out["error"] = ("没有可接管的实例（%s）。要新起浏览器请用 start 命令。" % plan["reason"])
        emit(out, a.pretty)
        return 4
    if plan["mode"] == "relaunch" and not getattr(a, "yes", False):
        out["error"] = "需要关闭现有实例才能接管，加 --yes 确认（会关掉你当前的窗口）。"
        emit(out, a.pretty)
        return 5
    # 真正连一下，确认端点可用
    bs = BrowserSession(channel="cdp", attach=attach, browser=item["id"],
                        allow_relaunch=bool(getattr(a, "yes", False)),
                        headless=False,
                        # 内存红线默认开启（低于阈值直接拒绝，避免把桌面卡死）；
                        # 确实要跳过时用 --no-check-mem 显式声明。
                        check_mem=not getattr(a, "no_check_mem", False),
                        scenario=getattr(a, "scenario", None) or "interactive",
                        skip_inspect=bool(getattr(a, "no_inspect", False)),
                        reuse_page=True, log_to_stderr=True)
    try:
        bs.start()
        pages = bs.context.pages if bs.context else []
        out.update({"ok": True, "endpoint": bs._cdp_endpoint,
                    "channel": bs.channel_used, "pages": len(pages),
                    "url": bs.page.url if bs.page else None,
                    "title": (bs.page.title() if bs.page else None)})
        emit(out, a.pretty)
        return 0
    except BrowserError as e:
        out["error"] = str(e)
        emit(out, a.pretty)
        return 4
    finally:
        bs.close()


# ---------------------------------------------------------------------------
# start / stop / status
# ---------------------------------------------------------------------------
def cmd_start(a):
    port = a.port or DEFAULT_PORT
    sess = read_session(a.session)
    # 已有存活会话则直接复用（单实例，省内存）
    if sess and _proc_alive(sess.get("pid")) and cdp_alive(sess.get("endpoint", ""))[0]:
        result = {"ok": True, "reused": True, "endpoint": sess["endpoint"],
                  "pid": sess["pid"], "profile": sess.get("profile")}
        if a.url:
            result["navigated"] = _navigate_start(a)
        emit(result, a.pretty)
        return 0

    # v2.1.0：指定了浏览器 / 显式要接管时，先尝试零重启接管（port / inspect）
    want_attach = bool(getattr(a, "browser", None)) or \
        (getattr(a, "attach", None) not in (None, "never"))
    attach_note = None
    item = None
    if want_attach:
        item, reason = _resolve_target(a)
        attach = a.attach or "auto"
        import browser_inventory as bi
        plan = bi.plan_attach(item, attach, bool(getattr(a, "yes", False)),
                              skip_inspect=bool(getattr(a, "no_inspect", False)))
        if plan["mode"] == "blocked":
            msg = plan["reason"]
            if plan["user_action"]:
                msg += "\n补救：%s" % plan["user_action"]
            die("无法接管：%s" % msg, 4, a.pretty)
        if plan["mode"] in ("port", "inspect"):
            endpoint = plan["endpoint"]
            alive, info = cdp_alive(endpoint, timeout=3)
            if not alive:
                die("接管端点不可达：%s（%s）" % (endpoint, plan["reason"]), 5, a.pretty)
            write_session({"pid": item.get("pid"), "endpoint": endpoint,
                           "port": int(endpoint.rsplit(":", 1)[-1].split("/")[0])
                                  if endpoint.rsplit(":", 1)[-1].split("/")[0].isdigit() else port,
                           "profile": item.get("profile_dir"),
                           "chrome": item.get("path"), "started_at": time.time(),
                           "owned": False,
                           "browser": item["id"], "attach_mode": plan["mode"],
                           "endpoint_kind": "ws" if endpoint.startswith("ws") else "http",
                           "attach_reason": plan["reason"]}, a.session)
            res = {"ok": True, "reused": False, "attached": True,
                   "mode": plan["mode"], "endpoint": endpoint,
                   "browser": item["id"], "kernel": item.get("kernel"),
                   "pid": item.get("pid"), "reason": plan["reason"]}
            if a.url:
                res["navigated"] = _navigate_start(a)
            emit(res, a.pretty)
            return 0
        # clone / relaunch / launch：落到下面的常规启动，但换成选中的浏览器可执行文件。
        # 说明：start 的语义是"起常驻浏览器"，用独立 profile；真正复制用户 profile 的
        # C5-clone 接管走 attach 命令（或 BrowserSession），两者不混用。
        attach_note = {"mode": plan["mode"], "reason": plan["reason"],
                       "note": "该模式下 start 用独立 profile 起常驻实例；"
                               "要复制你的 profile 接管请用 attach 命令"}

    chrome, cver = find_chrome(getattr(a, "browser", None))
    if attach_note and chrome:
        chrome = item.get("path") or chrome  # 用选择层选中的那个可执行文件
    if not chrome:
        die("找不到系统 Chrome/Chromium，无法起常驻浏览器。\n"
            "  先跑：python3 browser_engine.py --doctor", 3, a.pretty)

    mem = available_mem_mb()
    if 0 <= mem < MIN_AVAIL_MEM_MB:
        die("可用内存仅 %d MB（低于 %d MB），拒绝起常驻浏览器以免卡死桌面。"
            % (mem, MIN_AVAIL_MEM_MB), 4, a.pretty)

    profile = a.profile or os.path.expanduser("~/.config/wbe-cdp-profile")
    os.makedirs(profile, exist_ok=True)
    args = [chrome, "--remote-debugging-port=%d" % port,
            "--user-data-dir=%s" % profile] + DEFAULT_ARGS
    if not a.headful:
        args.append("--headless=new")

    # 独立进程组：CLI 退出后浏览器继续存活（B4 常驻会话的关键）
    proc = subprocess.Popen(
        args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        start_new_session=True)

    endpoint = "http://127.0.0.1:%d" % port
    ok = False
    for _ in range(START_TIMEOUT * 2):
        time.sleep(0.5)
        if proc.poll() is not None:
            die("常驻浏览器启动即退出（code=%s）。试试 --headful 看报错，"
                "或换 --port。" % proc.returncode, 5, a.pretty)
        if cdp_alive(endpoint, timeout=2)[0]:
            ok = True
            break
    if not ok:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
        except Exception:
            pass
        die("等 CDP 端口 %s 就绪超时（%ds）。" % (endpoint, START_TIMEOUT), 5, a.pretty)

    write_session({"pid": proc.pid, "endpoint": endpoint, "port": port,
                   "profile": profile, "chrome": chrome, "started_at": time.time(),
                   "owned": True},
                  a.session)
    res = {"ok": True, "reused": False, "endpoint": endpoint, "pid": proc.pid,
           "profile": profile, "chrome": "%s (%s)" % (chrome, cver or "?")}
    if a.url:
        res["navigated"] = _navigate_start(a)
    emit(res, a.pretty)
    return 0


def _navigate_start(a):
    def navigate(session):
        session.goto(a.url)
        return {"url": session.page.url, "title": session.page.title()}
    return _with_session(navigate, a)


def cmd_stop(a):
    sess = read_session(a.session)
    action, note = stop_action(sess, bool(getattr(a, "force", False)))
    if action == "none":
        emit({"ok": True, "stopped": False, "note": "无会话文件，可能已停"}, a.pretty)
        return 0
    pid = sess.get("pid")
    if action == "detach":
        clear_session(a.session)
        emit({"ok": True, "stopped": False, "detached": True, "killed": False,
              "pid": pid, "note": note}, a.pretty)
        return 0
    owned = session_owned(sess)
    killed = False
    if _proc_alive(pid):
        try:
            if owned:
                os.killpg(os.getpgid(int(pid)), signal.SIGTERM)
            else:
                # 接管的浏览器借住在用户进程组里，整组 kill 会误杀同组进程；
                # 即使 --force 也只对浏览器主进程发信号。
                os.kill(int(pid), signal.SIGTERM)
            for _ in range(10):
                time.sleep(0.3)
                if not _proc_alive(pid):
                    break
            if _proc_alive(pid):
                if owned:
                    os.killpg(os.getpgid(int(pid)), signal.SIGKILL)
                else:
                    os.kill(int(pid), signal.SIGKILL)
            killed = True
        except (OSError, ValueError):
            killed = False
    clear_session(a.session)
    emit({"ok": True, "stopped": True, "pid": pid, "killed": killed,
          "force": not owned}, a.pretty)
    return 0


def cmd_status(a):
    sess = read_session(a.session)
    if not sess:
        emit({"ok": True, "running": False, "note": "无会话（未 start 或已 stop）"}, a.pretty)
        return 0
    alive = _proc_alive(sess.get("pid"))
    cdp_ok = cdp_alive(sess.get("endpoint", ""), timeout=2)[0] if alive else False
    emit({"ok": True, "running": bool(alive and cdp_ok), "pid": sess.get("pid"),
          "proc_alive": alive, "cdp_alive": cdp_ok, "endpoint": sess.get("endpoint"),
          "profile": sess.get("profile")}, a.pretty)
    return 0


def cmd_browsers(a):
    """列出本机浏览器清单 + 推荐选择（纯 JSON，日志走 stderr）。

    内核版本来自 CDP `/json/version`——国产浏览器的 `--version` 是产品版本
    （奇安信 1.0.46402.2 / 360 13.4.1120.62），不能直接拿来做判断。
    """
    try:
        import browser_inventory as bi
    except Exception as e:
        die("browser_inventory 不可用：%s: %s" % (type(e).__name__, str(e)[:200]),
            6, a.pretty)
        return 6
    refresh = getattr(a, "refresh", False)
    prefer = getattr(a, "prefer", None)
    scenario = getattr(a, "scenario", None) or "interactive"
    try:
        items = bi.list_browsers(refresh=refresh)
        item, reason = bi.resolve(prefer=prefer, refresh=refresh, scenario=scenario)
    except Exception as e:
        die("浏览器清单获取失败：%s: %s" % (type(e).__name__, str(e)[:200]),
            6, a.pretty)
        return 6
    payload = {
        "ok": True,
        "browsers": items,
        "default_browser": bi.default_browser_id(),
        "scenario": scenario,
        "recommended": ({"id": item["id"], "path": item["path"],
                         "kernel": item.get("kernel"),
                         "score": bi.score(item)[0],
                         "score_detail": bi.score(item)[1],
                         "reason": reason}
                        if item else {"id": None, "reason": reason}),
    }
    emit(payload, a.pretty)
    return 0 if item else 3  # 指定但未安装 → 退出码 3（与方案错误矩阵一致）


# ---------------------------------------------------------------------------
# 动作命令：CDP 接管常驻浏览器，执行一个动作，断开（不关浏览器）
# ---------------------------------------------------------------------------
def _inject_selector_map(bs, sess):
    """把上次快照存的 selector_map 注入新连上的会话（B4 跨命令持久化的关键）。

    每条 CLI 命令是独立进程，Python 内存里的 selector_map 不跨命令存活；
    但浏览器 DOM 里的 data-wb-idx 标记跨命令存活。所以必须把 idx→定位映射落盘、
    下条命令读回。仅当页面 URL 与快照时一致才注入——页面导航/刷新后 idx 映射即失效。
    """
    snap = (sess or {}).get("snapshot") or {}
    smap_raw = snap.get("selector_map") or {}
    if not smap_raw:
        return 0
    try:
        cur_url = bs.page.url
    except Exception:
        cur_url = None
    import hashlib
    if not cur_url or snap.get("url_hash") != hashlib.sha256(cur_url.encode()).hexdigest():
        return 0  # 页面已变，旧 idx 映射作废（动作命令会报"请重新 snapshot"）
    smap = {}
    for k, v in smap_raw.items():
        try:
            smap[int(k)] = v
        except (ValueError, TypeError):
            continue
    bs._selector_map = smap
    return len(smap)


def _persist_selector_map(out, bs, sess, a):
    """把本次快照的 selector_map 裁剪后存进会话文件，供后续动作命令按 idx 定位。"""
    if not isinstance(out, dict) or "selector_map" not in out:
        return
    smap = out.get("selector_map") or {}
    slim = {}
    for k, v in smap.items():
        if not isinstance(v, dict):
            continue
        slim[str(k)] = {
            "css": v.get("css"), "xy": v.get("xy"), "tag": v.get("tag"),
            "uid": v.get("uid"), "role": v.get("role"), "disabled": v.get("disabled"),
            # frame_idx 必须落盘：iframe 内元素读回后要靠它找对应 frame 的 locator，
            # 否则 _resolve 会在主文档里找不到 data-wb-idx（→"有效 idx：空"）
            "frame_idx": v.get("frame_idx", 0),
        }
    try:
        url = out.get("url") or bs.page.url
    except Exception:
        url = out.get("url")
    sess = sess or {}
    import hashlib
    sess["snapshot"] = {"url_hash": hashlib.sha256((url or "").encode()).hexdigest(),
                        "selector_map": slim, "at": time.time()}
    write_session(sess, a.session)
    if not getattr(a, "map", False):
        out.pop("selector_map", None)  # 用户没要 --map，输出里就不带（已落盘）


def _with_session(fn, a, reuse=True, load_smap=False, save_smap=False):
    """连上常驻浏览器执行 fn(session)，完事断开（CDP 复用模式不关 context/page）。

    load_smap：动作命令用——连上后把上次快照的 selector_map 注入，idx 才能定位。
    save_smap：snapshot 命令用——把本次 selector_map 落盘，供后续动作命令用。
    """
    sess = read_session(a.session)
    if not sess or not _proc_alive(sess.get("pid")):
        raise BrowserError("无常驻浏览器会话。先跑：browser_ctl.py start")
    endpoint = sess.get("endpoint")
    if not cdp_alive(endpoint, timeout=3)[0]:
        raise BrowserError("CDP 端点不可达：%s（浏览器可能已崩，重新 start）" % endpoint)
    bs = BrowserSession(channel="cdp", cdp_endpoint=endpoint, reuse_page=reuse,
                        check_mem=False, log_to_stderr=True, policy=a.policy)
    try:
        bs.start()
        if a.cmd not in ("start", "goto", "switch", "tabs") and not getattr(a, "starts_with_goto", False):
            a.policy.check(bs.page.url)
        if getattr(a, "dialog_policy", None):
            bs.set_dialog_policy(a.dialog_policy)
        if load_smap:
            _inject_selector_map(bs, sess)
        out = fn(bs)
        a.policy.verify_writes()
        if isinstance(out, dict) and a.policy.blocked:
            out["blocked_requests"] = sorted(a.policy.blocked)
        if a.cmd in ("start", "goto"):
            sess["origin"] = access.origin(a.url)
            sess.pop("snapshot", None)
            write_session(sess, a.session)
        # v2.6.0：把本次动作期间弹过的对话框随结果带出。CLI 每条命令独立进程，
        # 痕迹只有挂在"触发它的那个动作"上才有意义——否则"点了删除却被 confirm 静默取消"
        # 这类事故在输出里完全看不出来。
        dlg = bs.drain_dialogs()
        if isinstance(out, dict) and dlg:
            out["dialogs"] = dlg
        if save_smap:
            _persist_selector_map(out, bs, sess, a)
        return out
    finally:
        bs.close()  # CDP 模式：只断开，保留浏览器与标签页


def cmd_goto(a):
    def go(s):
        s.goto(a.url)
        return {"url": s.page.url, "title": s.page.title()}
    return _run(go, a)


def cmd_snapshot(a):
    def snap(s):
        out = s.snapshot(interactive_only=a.interactive_only,
                         viewport_only=not a.all,
                         frame_idx=a.frame)
        res = {"url": out["url"], "title": out["title"], "meta": out["meta"],
               "tree": out["tree"], "selector_map": out["selector_map"]}
        return res
    # save_smap：把 selector_map 落盘，供后续 click/input/select 按 idx 定位
    return _run(snap, a, raw=True, save_smap=True)


def cmd_click(a):
    def do(s):
        if a.xy:
            x, y = a.xy
            return s.click_xy(x, y)
        if a.selector:
            return s.click(a.selector)
        if a.idx is None:
            raise BrowserError("click 需要 IDX，或 --xy X Y，或 --selector SEL")
        return s.click_index(a.idx)
    return _run(do, a, load_smap=True)


def cmd_input(a):
    def do(s):
        if a.idx is None:
            raise BrowserError("input 需要 IDX")
        return s.input_index(a.idx, a.text, clear=not a.no_clear, submit=a.submit)
    return _run(do, a, load_smap=True)


def cmd_select(a):
    def do(s):
        if a.idx is None:
            raise BrowserError("select 需要 IDX")
        return s.select_index(a.idx, value=a.value, label=a.label, index=a.index)
    return _run(do, a, load_smap=True)


def cmd_keys(a):
    return _run(lambda s: s.send_keys(a.keys), a)


def cmd_scroll(a):
    return _run(lambda s: s.scroll(a.direction, amount=a.amount), a)


def cmd_screenshot(a):
    def do(s):
        p = s.screenshot(a.path, full_page=not a.viewport)
        return {"path": p}
    return _run(do, a)


def cmd_tabs(a):
    return _run(lambda s: {"tabs": s.list_tabs()}, a)


def cmd_switch(a):
    return _run(lambda s: s.switch_tab(a.n), a)


def cmd_eval(a):
    return _run(lambda s: s.evaluate(a.js), a)


def cmd_hover(a):
    """悬停（触发 CSS :hover / JS mouseover）。坐标法，三选一定位。"""
    def do(s):
        if a.xy:
            x, y = a.xy
            return s.hover_xy(x, y)
        if a.selector:
            return s.hover(a.selector)
        if a.idx is None:
            raise BrowserError("hover 需要 IDX，或 --xy X Y，或 --selector SEL")
        return s.hover_index(a.idx)
    return _run(do, a, load_smap=True)


def cmd_reload(a):
    """刷新当前页。不等价于 goto(url)——POST 场景会重放原方法。"""
    return _run(lambda s: s.reload(wait_until=a.wait_until), a)


def cmd_forward(a):
    """浏览器前进。"""
    return _run(lambda s: s.go_forward(), a)


def cmd_back(a):
    """浏览器后退。"""
    return _run(lambda s: s.go_back(), a)


def cmd_download(a):
    """点一下导出按钮，等文件落盘（接管下载目录，不弹「另存为」）。"""
    def do(s):
        if getattr(a, "selector", None):
            act = lambda: s.click(a.selector)                      # noqa: E731
        elif getattr(a, "xy", None):
            act = lambda: s.click_xy(a.xy[0], a.xy[1])             # noqa: E731
        elif getattr(a, "idx", None) is not None:
            act = lambda: s.click_index(a.idx)                     # noqa: E731
        else:
            raise BrowserError("download 需要 --idx / --xy X Y / --selector 之一")
        return s.expect_download(act, download_path=a.dir_, timeout_ms=a.timeout)
    return _run(do, a, load_smap=True)


def cmd_dialog(a):
    """等/看 JS 原生对话框。

    提示：大多数时候不用专门跑这条——任何命令执行期间弹过的对话框都会自动挂在该命令
    输出的 `dialogs` 字段上。这条主要用于「先点、后确认」的分步流程。
    """
    def do(s):
        if a.wait:
            got = s.wait_dialog(timeout_ms=a.wait)
        else:
            got = s.drain_dialogs()
        return {"n": len(got), "dialogs": got}
    return _run(do, a)


def _run(fn, a, raw=False, load_smap=False, save_smap=False):
    """执行动作并统一输出 JSON（含错误兜底，永不抛栈给对话层）。

    load_smap：动作命令（click/input/select 用 idx）连上后读回上次快照的 selector_map。
    save_smap：snapshot 命令把本次 selector_map 落盘，供后续动作命令定位。
    """
    try:
        out = _with_session(fn, a, load_smap=load_smap, save_smap=save_smap)
        if raw:
            emit(out, a.pretty)
            if isinstance(out, dict) and out.get("ok") is False:
                return 6
        else:
            if not isinstance(out, dict):
                out = {"result": out}
            out.setdefault("ok", True)
            emit(out, a.pretty)
        return 0
    except access.PolicyError as e:
        die(str(e), 8, a.pretty)
    except BrowserError as e:
        die(str(e), 6, a.pretty)
    except Exception as e:
        die("%s: %s" % (type(e).__name__, str(e)[:200]), 7, a.pretty)


# ---------------------------------------------------------------------------
# replay：B3 配方回放（把探索清楚的动作序列固化，一次跑完）
# ---------------------------------------------------------------------------
def cmd_replay(a):
    if not os.path.isfile(a.recipe):
        die("配方文件不存在：%s" % a.recipe, 3, a.pretty)
    try:
        with open(a.recipe, encoding="utf-8") as f:
            recipe = json.load(f)
    except Exception as e:
        die("配方 JSON 解析失败：%s" % str(e)[:120], 3, a.pretty)

    if not isinstance(recipe, dict) or not isinstance(recipe.get("steps"), list):
        die("配方 steps 必须是数组", 3, a.pretty)
    steps = recipe["steps"]
    capture = recipe.get("capture") or {}
    if not isinstance(capture, dict):
        die("配方 capture 必须是对象", 3, a.pretty)
    scopes = set()
    targets = set()
    plan = []
    if recipe.get("dialog_policy") == "accept" or a.dialog_policy == "accept":
        scopes.add("confirm")
    if capture.get("screenshot"):
        scopes.add("output")
    for n, step in enumerate(steps):
        if not isinstance(step, dict) or not isinstance(step.get("action"), str):
            die("配方第 %d 步缺少 action" % n, 3, a.pretty)
        act = step["action"].strip().lower()
        params = step.get("params", {})
        if not isinstance(params, dict):
            die("配方第 %d 步 params 应为对象" % n, 3, a.pretty)
        if act not in access.RECIPE_ACTIONS:
            die("配方第 %d 步包含未知动作" % n, 3, a.pretty)
        needed = access.required(act, params)
        if act in ("screenshot", "download", "expect_download"):
            needed.add("output")
        if act in ("goto", "navigate", "open"):
            targets.add(access.origin(params.get("url")))
            if n == 0:
                a.starts_with_goto = True
        scopes.update(needed)
        plan.append({"n": n, "action": act, "requires": sorted(needed)})
    if a.dry_run:
        emit({"ok": True, "dry_run": True, "runtime_check": "实际控件和网络可能需要额外写入批准",
              "steps": plan, "requires": sorted(scopes),
              "origins": sorted(targets), "missing_origins": sorted(targets - a.policy.origins),
              "missing_approvals": sorted(scopes - a.policy.approvals)}, a.pretty)
        return 0
    a.policy.require(*scopes)
    for target in sorted(targets):
        a.policy.check(target)

    def run_all(s):
        results = []
        # v2.6.0：配方级对话框策略（accept=放行 confirm）。不写则保持默认 dismiss。
        pol = recipe.get("dialog_policy")
        if pol:
            try:
                s.set_dialog_policy(pol, recipe.get("dialog_prompt_text"))
            except BrowserError as e:
                die("配方 dialog_policy 非法：%s" % str(e)[:120], 3, a.pretty)
        for n, step in enumerate(steps):
            act = (step.get("action") or "").strip()
            p = step.get("params") or {}
            note = step.get("note", "")
            try:
                if act.lower() not in ("goto", "navigate", "open", "switch", "switch_tab"):
                    a.policy.check(s.page.url)
                r = _apply_step(s, act, p)
                a.policy.verify_writes()
                results.append({"n": n, "action": act, "ok": True, "result": r,
                                "note": note})
            except access.PolicyError:
                raise
            except Exception as e:
                results.append({"n": n, "action": act, "ok": False,
                                "error": "%s: %s" % (type(e).__name__, str(e)[:160]),
                                "note": note})
                if step.get("required", True):
                    return {"ok": False, "steps": results, "failed_step": n}
        # 收尾：按配方抓数据/截图
        out = {"ok": True, "steps": results, "n_ok": sum(1 for r in results if r["ok"]),
               "n_total": len(results)}
        fin = capture
        if fin:
            a.policy.check(s.page.url)
        if fin.get("snapshot"):
            snap = s.snapshot()
            out["final_tree"] = snap["tree"]
            out["final_url"] = snap["url"]
        if fin.get("screenshot"):
            out["screenshot"] = s.screenshot(fin["screenshot"])
        if fin.get("text_selector"):
            try:
                out["text"] = s.text(fin["text_selector"])
            except Exception as e:
                out["text_error"] = str(e)[:120]
        if fin.get("table_selector"):
            try:
                out["tables"] = s.table_rows(fin["table_selector"])
            except Exception as e:
                out["tables_error"] = str(e)[:120]
        return out

    return _run(run_all, a, raw=True)


def _apply_step(s, act, p):
    """把配方里的一步动作映射到 BrowserSession 方法。"""
    a = act.lower()
    if a in ("goto", "navigate", "open"):
        s.goto(p["url"]); return {"url": s.page.url}
    if a == "snapshot":
        snap = s.snapshot(interactive_only=p.get("interactive_only", False),
                          viewport_only=not p.get("all", False))
        return {"n_interactive": snap["meta"]["n_interactive"]}
    if a == "click":
        if "idx" in p: return s.click_index(p["idx"])
        if "xy" in p: return s.click_xy(p["xy"][0], p["xy"][1])
        if "selector" in p: return s.click(p["selector"])
        raise BrowserError("click 需 idx/xy/selector")
    if a in ("input", "type", "fill"):
        return s.input_index(p["idx"], p.get("text", ""),
                             clear=p.get("clear", True), submit=p.get("submit", False))
    if a in ("upload", "upload_file", "file", "attach"):
        return s.upload_file(p["idx"], p["path"])
    if a in ("select", "select_dropdown"):
        return s.select_index(p["idx"], value=p.get("value"),
                              label=p.get("label"), index=p.get("index"))
    if a in ("keys", "send_keys", "press"):
        return s.send_keys(p["keys"])
    if a == "scroll":
        return s.scroll(p.get("direction", "down"), amount=p.get("amount"))
    if a in ("wait", "sleep"):
        s.wait_ms(int(p.get("ms", 800))); return {"waited_ms": p.get("ms", 800)}
    if a == "wait_selector":
        ok = s.wait_selector(p["selector"], timeout_ms=p.get("timeout_ms", 15000))
        return {"found": ok}
    if a == "eval":
        return s.evaluate(p["js"])
    if a == "screenshot":
        return {"path": s.screenshot(p["path"], full_page=p.get("full_page", True))}
    if a in ("switch_tab", "switch"):
        return s.switch_tab(p["i"])
    if a == "go_back":
        return s.go_back()
    # v2.6.0：下载（点导出 → 等落盘）。超时抛错，绝不静默成功。
    if a in ("download", "expect_download"):
        if "idx" in p:
            act_ = lambda: s.click_index(p["idx"])                 # noqa: E731
        elif "selector" in p:
            act_ = lambda: s.click(p["selector"])                  # noqa: E731
        elif "xy" in p:
            act_ = lambda: s.click_xy(p["xy"][0], p["xy"][1])      # noqa: E731
        else:
            raise BrowserError("download 需 idx/xy/selector")
        return s.expect_download(act_, download_path=p.get("dir"),
                                 timeout_ms=p.get("timeout_ms", 30000))
    # v2.6.0：等待并断言对话框。给了 expect 但没等到 → 报错中止（这是断言，不是观察）。
    if a == "dialog":
        got = s.wait_dialog(timeout_ms=p.get("timeout_ms", 5000))
        want = p.get("expect")
        if want and not any(want in (d.get("message") or "") for d in got):
            raise BrowserError("未等到预期对话框「%s」（实际：%s）"
                               % (want, [d.get("message") for d in got]))
        return {"dialogs": got}
    if a in ("set_dialog_policy", "dialog_policy"):
        return s.set_dialog_policy(p.get("policy", "dismiss"),
                                   prompt_text=p.get("prompt_text"))
    # v2.6.1：悬停（坐标法，触发 CSS :hover）。三选一定位，与 click 同一套。
    if a in ("hover", "mouseover"):
        if "idx" in p:
            return s.hover_index(p["idx"])
        if "xy" in p:
            return s.hover_xy(p["xy"][0], p["xy"][1])
        if "selector" in p:
            return s.hover(p["selector"])
        raise BrowserError("hover 需 idx/xy/selector")
    if a in ("hover_off", "unhover", "mouse_off"):
        return s.hover_off()
    if a in ("reload", "refresh"):
        return s.reload(wait_until=p.get("wait_until"))
    if a in ("go_forward", "forward"):
        return s.go_forward()
    raise BrowserError("未知动作：%s" % act)


# ---------------------------------------------------------------------------
# 自测（离线，不起浏览器）
# ---------------------------------------------------------------------------
def _selftest():
    ok, fail = [], []
    def check(name, cond, detail=""):
        (ok if cond else fail).append(
            "%s %s%s" % ("PASS" if cond else "FAIL", name,
                         ("  → " + str(detail)[:110]) if detail and not cond else ""))

    # 1) 会话文件读写（原子写 + 容错）
    import tempfile
    tmp = os.path.join(tempfile.gettempdir(), "wbe_ctl_test_%d.json" % os.getpid())
    try:
        check("session-写后能读回", write_session({"pid": 123, "endpoint": "http://x"}, tmp)
              and read_session(tmp)["pid"] == 123)
        check("session-清除后读回None", clear_session(tmp) and read_session(tmp) is None)
        check("session-不存在返回None", read_session(tmp + ".nope") is None)
    finally:
        clear_session(tmp)

    # 2) _proc_alive
    check("proc_alive-当前进程存活", _proc_alive(os.getpid()) is True)
    check("proc_alive-不存在的PID", _proc_alive(99999999) is False)
    check("proc_alive-None安全", _proc_alive(None) is False)

    # 2b) v2.7.2：接管的会话 stop 默认只断开，不得误杀用户已打开的浏览器
    check("stop-自有会话为kill", stop_action({"owned": True})[0] == "kill")
    check("stop-接管会话默认detach", stop_action({"owned": False})[0] == "detach")
    check("stop-旧会话按attach_mode识别接管",
          stop_action({"attach_mode": "port"})[0] == "detach")
    check("stop-接管会话--force才kill",
          stop_action({"owned": False}, force=True)[0] == "kill")
    check("stop-无会话none", stop_action(None)[0] == "none")
    a_stop = build_parser().parse_args(["stop", "--force"])
    check("CLI-stop可带--force", a_stop.force is True and a_stop.cmd == "stop")
    # 真起一个子进程当作“用户的浏览器”，走一遍 cmd_stop(detach)：
    # 若实现回退成发信号，这个子进程会被杀掉，断言立即抓到。
    import subprocess, types
    import contextlib
    import io
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
    try:
        write_session({"pid": child.pid, "owned": False, "attach_mode": "port"}, tmp)
        ns = types.SimpleNamespace(session=tmp, pretty=False, force=False)
        with contextlib.redirect_stdout(io.StringIO()):
            cmd_stop(ns)
        time.sleep(0.2)
        check("stop-接管会话不向用户进程发信号",
              child.poll() is None and read_session(tmp) is None)
    finally:
        if child.poll() is None:
            child.kill()
        child.wait()

    # 3) 配方动作映射（纯逻辑：未知动作报错，已知动作名可识别）
    class _FakeS:
        def __init__(self): self.calls = []
        def goto(self, u): self.calls.append(("goto", u)); return None
        page = type("P", (), {"url": "http://x", "title": lambda s: "t"})()
        def snapshot(self, **k): self.calls.append(("snapshot",)); return {"meta": {"n_interactive": 3}, "tree": "[1]<a/>"}
        def click_index(self, i, **k): self.calls.append(("click", i)); return {"ok": True}
        def input_index(self, i, t, **k): self.calls.append(("input", i, t)); return {"ok": True}
        def select_index(self, i, **k): self.calls.append(("select", i)); return {"ok": True}
        def send_keys(self, k, **x): self.calls.append(("keys", k)); return {"ok": True}
        def scroll(self, d, **k): self.calls.append(("scroll", d)); return {"ok": True}
        def wait_ms(self, m): self.calls.append(("wait", m))
        def evaluate(self, js): self.calls.append(("eval",)); return {"ok": True}
        def go_back(self): self.calls.append(("back",)); return {"ok": True}
        def click(self, sel, **k): self.calls.append(("click_sel", sel)); return {"ok": True}
        def click_xy(self, x, y, **k): self.calls.append(("click_xy", x, y)); return {"ok": True}
        def expect_download(self, act, **k):
            self.calls.append(("download",)); act()
            return {"ok": True, "path": "/tmp/x.csv", "filename": "x.csv", "size": 10}
        def wait_dialog(self, **k):
            self.calls.append(("dialog",))
            return [{"type": "confirm", "message": "确定删除？", "action": "dismiss"}]
        def set_dialog_policy(self, pol, prompt_text=None):
            self.calls.append(("policy", pol)); return {"dialog_policy": pol}
        def hover_index(self, i, **k): self.calls.append(("hover", i)); return {"ok": True, "via": "mouse-move"}
        def hover_xy(self, x, y, **k): self.calls.append(("hover_xy", x, y)); return {"ok": True}
        def hover(self, sel, **k): self.calls.append(("hover_sel", sel)); return {"ok": True}
        def hover_off(self, **k): self.calls.append(("hover_off",)); return {"ok": True}
        def reload(self, **k): self.calls.append(("reload", k.get("wait_until"))); return {"ok": True}
        def go_forward(self, **k): self.calls.append(("forward",)); return {"ok": True}
    fs = _FakeS()
    _apply_step(fs, "goto", {"url": "http://a"}); check("replay-goto映射", ("goto", "http://a") in fs.calls)
    _apply_step(fs, "click", {"idx": 5}); check("replay-click_idx映射", ("click", 5) in fs.calls)
    _apply_step(fs, "input", {"idx": 2, "text": "hi"}); check("replay-input映射", ("input", 2, "hi") in fs.calls)
    _apply_step(fs, "select", {"idx": 3, "value": "x"}); check("replay-select映射", ("select", 3) in fs.calls)
    _apply_step(fs, "keys", {"keys": "Enter"}); check("replay-keys映射", ("keys", "Enter") in fs.calls)
    _apply_step(fs, "scroll", {"direction": "down"}); check("replay-scroll映射", ("scroll", "down") in fs.calls)
    _apply_step(fs, "wait", {"ms": 500}); check("replay-wait映射", ("wait", 500) in fs.calls)
    try:
        _apply_step(fs, "no_such_action", {}); check("replay-未知动作报错", False, "竟未抛")
    except BrowserError:
        check("replay-未知动作报错", True)
    try:
        _apply_step(fs, "click", {}); check("replay-click缺参报错", False, "竟未抛")
    except BrowserError:
        check("replay-click缺参报错", True)
    # v2.6.0：下载与对话框（配方层）
    _apply_step(fs, "download", {"idx": 4, "dir": "/tmp/dl"})
    check("replay-download映射", ("download",) in fs.calls)
    check("replay-download会真的触发动作", ("click", 4) in fs.calls)
    _apply_step(fs, "dialog", {"expect": "确定删除？", "timeout_ms": 10})
    check("replay-dialog映射", ("dialog",) in fs.calls)
    _apply_step(fs, "set_dialog_policy", {"policy": "accept"})
    check("replay-dialog策略映射", ("policy", "accept") in fs.calls)
    try:
        _apply_step(fs, "download", {}); check("replay-download缺参报错", False, "竟未抛")
    except BrowserError:
        check("replay-download缺参报错", True)
    try:
        _apply_step(fs, "dialog", {"expect": "不存在的文案", "timeout_ms": 10})
        check("replay-dialog断言失败报错", False, "竟未抛")
    except BrowserError:
        check("replay-dialog断言失败报错", True)
    # v2.6.1：悬停 / 刷新（配方层）
    _apply_step(fs, "hover", {"idx": 9}); check("replay-hover_idx映射", ("hover", 9) in fs.calls)
    _apply_step(fs, "hover", {"xy": [30, 40]}); check("replay-hover_xy映射", ("hover_xy", 30, 40) in fs.calls)
    _apply_step(fs, "hover", {"selector": "#m"}); check("replay-hover_selector映射", ("hover_sel", "#m") in fs.calls)
    _apply_step(fs, "hover_off", {}); check("replay-hover_off映射", ("hover_off",) in fs.calls)
    _apply_step(fs, "reload", {}); check("replay-reload映射", ("reload", None) in fs.calls)
    _apply_step(fs, "reload", {"wait_until": "load"}); check("replay-reload带wait_until", ("reload", "load") in fs.calls)
    _apply_step(fs, "go_forward", {}); check("replay-go_forward映射", ("forward",) in fs.calls)
    try:
        _apply_step(fs, "hover", {}); check("replay-hover缺参报错", False, "竟未抛")
    except BrowserError:
        check("replay-hover缺参报错", True)

    # 3b) v2.6.0 新增 CLI 子命令必须可解析（解析不到 = 能力等于不存在）
    ap2 = build_parser()
    a_dl = ap2.parse_args(["download", "--idx", "1", "--dir", "/tmp/dl"])
    check("CLI-download子命令可解析",
          a_dl.cmd == "download" and a_dl.idx == 1 and a_dl.dir_ == "/tmp/dl", a_dl)
    check("CLI-download默认超时30s", a_dl.timeout == 30000, a_dl.timeout)
    a_dg = ap2.parse_args(["dialog", "--wait", "3000"])
    check("CLI-dialog子命令可解析", a_dg.cmd == "dialog" and a_dg.wait == 3000, a_dg)
    a_pol = ap2.parse_args(["click", "--selector", "#del", "--dialog-policy", "accept"])
    check("CLI-对话框策略开关可传", a_pol.dialog_policy == "accept", a_pol.dialog_policy)
    check("CLI-不传策略时为None（走默认dismiss，零回归）",
          ap2.parse_args(["click", "--selector", "#del"]).dialog_policy is None)
    # v2.6.1 新增 CLI 子命令
    a_hv = ap2.parse_args(["hover", "3"])
    check("CLI-hover按idx可解析", a_hv.cmd == "hover" and a_hv.idx == 3, a_hv)
    a_hv2 = ap2.parse_args(["hover", "--selector", "#menu"])
    check("CLI-hover按selector可解析", a_hv2.selector == "#menu", a_hv2)
    a_hv3 = ap2.parse_args(["hover", "--xy", "10", "20"])
    check("CLI-hover按xy可解析", a_hv3.xy == [10.0, 20.0], a_hv3.xy)
    check("CLI-hover-off子命令可解析", ap2.parse_args(["hover-off"]).cmd == "hover-off")
    a_rl = ap2.parse_args(["reload"])
    check("CLI-reload默认可解析", a_rl.cmd == "reload" and a_rl.wait_until is None, a_rl)
    a_rl2 = ap2.parse_args(["reload", "--wait-until", "load"])
    check("CLI-reload带wait-until", a_rl2.wait_until == "load", a_rl2.wait_until)
    check("CLI-forward子命令可解析", ap2.parse_args(["forward"]).cmd == "forward")
    check("CLI-back子命令可解析", ap2.parse_args(["back"]).cmd == "back")
    check("CLI-hover继承对话框策略", ap2.parse_args(["hover", "3", "--dialog-policy", "accept"]).dialog_policy == "accept")

    # 4) 常量
    check("常量-默认端口9333", DEFAULT_PORT == 9333)
    check("常量-会话文件名", SESSION_FILE == ".wbe_session.json")

    print("=" * 64)
    print("  browser_ctl.py --selftest (v%s, 离线，不起浏览器)" % __version__)
    print("=" * 64)
    for line in ok: print("  " + line)
    for line in fail: print("  " + line)
    print("-" * 64)
    print("  通过 %d / %d" % (len(ok), len(ok) + len(fail)))
    print("=" * 64)
    return 0 if not fail else 1


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def build_parser():
    ap = argparse.ArgumentParser(
        prog="browser_ctl.py",
        description="通用 browser use 交互 CLI（B4 探索）+ 配方回放（B3 固化）")
    ap.add_argument("--pretty", action="store_true", help="JSON 缩进输出（给人看）")
    ap.add_argument("--session", default=None, help="会话文件路径（默认 .wbe_session.json）")
    ap.add_argument("--doctor", action="store_true", help="环境体检")
    ap.add_argument("--selftest", action="store_true", help="离线自测")
    sub = ap.add_subparsers(dest="cmd")

    def common(p):
        access.add_options(p)
        p.add_argument("--dry-run", action="store_true", help="仅预览动作和所需权限，不连接浏览器")
        p.add_argument("--pretty", action="store_true", default=argparse.SUPPRESS, help="JSON 缩进输出")
        p.add_argument("--session", default=argparse.SUPPRESS, help="会话文件路径")
        # v2.6.0：JS 原生对话框处置策略。默认 dismiss 与 Playwright 既有行为一致（零回归）；
        # 要放行 confirm（如"确认删除"）必须显式 --dialog-policy accept。
        p.add_argument("--dialog-policy", dest="dialog_policy",
                       choices=["accept", "dismiss"], default=None,
                       help="confirm/alert 处置：accept=放行，dismiss=取消（默认）")

    p = sub.add_parser("start", help="起常驻浏览器"); common(p)
    p.add_argument("--url", help="起好后导航到此 URL")
    p.add_argument("--headful", action="store_true", help="有头模式（调试/过风控）")
    p.add_argument("--port", type=int, help="CDP 端口（默认 9333）")
    p.add_argument("--profile", help="Chrome user-data-dir（默认 ~/.config/wbe-cdp-profile）")
    p.add_argument("--browser", help="用哪个浏览器：chrome / qax(奇安信) / 360 / 绝对路径")
    p.add_argument("--attach", choices=["auto", "never", "prefer", "require"],
                   help="接管策略（默认：指定了 --browser 才接管）")
    p.add_argument("--yes", action="store_true",
                   help="允许关闭现有浏览器实例再带端口重启（破坏性，需确认）")
    p.add_argument("--scenario", choices=["interactive", "unattended"],
                   default="interactive", help="场景（影响自动选择时的判据顺序）")
    p.add_argument("--no-inspect", action="store_true",
                   help="跳过官方 chrome://inspect 接管通道（每次连接都要人工点「允许」）")
    p.set_defaults(func=cmd_start)

    p = sub.add_parser("stop", help="关闭常驻浏览器"); common(p)
    p.add_argument("--force", action="store_true",
                   help="强制关闭被接管的用户浏览器（默认只断开，不发信号）")
    p.set_defaults(func=cmd_stop)
    p = sub.add_parser("status", help="查看会话状态"); common(p); p.set_defaults(func=cmd_status)

    p = sub.add_parser("attach", help="接管已打开的浏览器（零重启优先）"); common(p)
    p.add_argument("--browser", help="用哪个浏览器：chrome / qax(奇安信) / 360 / 绝对路径")
    p.add_argument("--attach", choices=["auto", "never", "prefer", "require"],
                   default="auto", help="接管策略（默认 auto）")
    p.add_argument("--yes", action="store_true",
                   help="允许关闭现有实例再带端口重启（破坏性）")
    p.add_argument("--scenario", choices=["interactive", "unattended"],
                   default="interactive", help="场景（影响自动选择时的判据顺序）")
    p.add_argument("--no-inspect", action="store_true",
                   help="跳过官方 chrome://inspect 接管通道（该通道每次连接都要人工点"
                        "「允许」，无人值守会挂住；跳过后走 relaunch/clone）")
    p.add_argument("--no-check-mem", action="store_true",
                   help="跳过内存红线检查（默认开启：可用内存过低会拒绝启动）")
    p.set_defaults(func=cmd_attach)

    p = sub.add_parser("browsers", help="列出本机浏览器与推荐选择"); common(p)
    p.add_argument("--refresh", action="store_true",
                   help="强制重新探测内核版本（会临时启动一次浏览器，约 10-40s）")
    p.add_argument("--prefer", help="指定品牌挑选：chrome / qax / 360 / 奇安信 / 谷歌 …")
    p.add_argument("--scenario", choices=["interactive", "unattended"],
                   default="interactive",
                   help="场景：interactive=已运行优先（默认）；unattended=无人值守，"
                        "只看 headless 可用 + 内核打分")
    p.set_defaults(func=cmd_browsers)

    p = sub.add_parser("goto", help="导航"); common(p)
    p.add_argument("url"); p.set_defaults(func=cmd_goto)

    p = sub.add_parser("snapshot", help="抓 DOM 索引树"); common(p)
    p.add_argument("--interactive-only", action="store_true", help="只要可交互元素")
    p.add_argument("--all", action="store_true", help="整页（不限视口）")
    p.add_argument("--frame", type=int, default=None, help="抓第 N 个 frame（默认主文档）")
    p.add_argument("--map", action="store_true", help="附带 selector_map")
    p.set_defaults(func=cmd_snapshot)

    p = sub.add_parser("click", help="点击"); common(p)
    p.add_argument("idx", nargs="?", type=int, default=None)
    p.add_argument("--xy", nargs=2, type=float, metavar=("X", "Y"))
    p.add_argument("--selector"); p.set_defaults(func=cmd_click)

    # v2.6.1：悬停（坐标法触发 CSS :hover / JS mouseover）。定位方式与 click 一致。
    p = sub.add_parser("hover", help="悬停（触发 CSS :hover 菜单等）"); common(p)
    p.add_argument("idx", nargs="?", type=int, default=None)
    p.add_argument("--xy", nargs=2, type=float, metavar=("X", "Y"))
    p.add_argument("--selector")
    p.set_defaults(func=cmd_hover)

    p = sub.add_parser("hover-off", help="移开指针（收起已展开的悬停菜单）"); common(p)
    p.set_defaults(func=lambda a: _run(lambda s: s.hover_off(), a))

    p = sub.add_parser("input", help="填输入框"); common(p)
    p.add_argument("idx", type=int); p.add_argument("text")
    p.add_argument("--submit", action="store_true", help="填完按 Enter")
    p.add_argument("--no-clear", action="store_true", help="不清空原值")
    p.set_defaults(func=cmd_input)

    p = sub.add_parser("select", help="下拉选择"); common(p)
    p.add_argument("idx", type=int)
    p.add_argument("--value"); p.add_argument("--label"); p.add_argument("--index", type=int)
    p.set_defaults(func=cmd_select)

    p = sub.add_parser("keys", help="发送按键"); common(p)
    p.add_argument("keys"); p.set_defaults(func=cmd_keys)

    p = sub.add_parser("scroll", help="滚动"); common(p)
    p.add_argument("direction", nargs="?", default="down",
                   choices=["up", "down", "top", "bottom"])
    p.add_argument("--amount", type=int); p.set_defaults(func=cmd_scroll)

    p = sub.add_parser("screenshot", help="截图"); common(p)
    p.add_argument("path"); p.add_argument("--viewport", action="store_true", help="只截视口")
    p.set_defaults(func=cmd_screenshot)

    p = sub.add_parser("tabs", help="列出标签页"); common(p); p.set_defaults(func=cmd_tabs)
    p = sub.add_parser("switch", help="切换标签页"); common(p)
    p.add_argument("n", type=int); p.set_defaults(func=cmd_switch)

    p = sub.add_parser("eval", help="执行 JS"); common(p)
    p.add_argument("js"); p.set_defaults(func=cmd_eval)

    # v2.6.1：刷新 / 前进 / 后退。reload 不等价于 goto(url)——POST 场景会重放原方法。
    p = sub.add_parser("reload", help="刷新当前页（重放原方法，非 goto）"); common(p)
    p.add_argument("--wait-until", dest="wait_until", default=None,
                   choices=["networkidle", "load", "domcontentloaded", "commit"],
                   help="等待到哪个状态（默认走 networkidle→load→dom 降级链）")
    p.set_defaults(func=cmd_reload)
    p = sub.add_parser("forward", help="浏览器前进"); common(p); p.set_defaults(func=cmd_forward)
    p = sub.add_parser("back", help="浏览器后退"); common(p); p.set_defaults(func=cmd_back)

    # v2.6.0：下载事件（点"导出"→ 等文件落盘）。CDP 接管下载目录，不弹「另存为」。
    p = sub.add_parser("download", help="点击并等待下载落盘"); common(p)
    p.add_argument("--idx", type=int, help="触发下载的元素 idx（需先 snapshot）")
    p.add_argument("--xy", nargs=2, type=float, metavar=("X", "Y"))
    p.add_argument("--selector", help="触发下载的元素 CSS 选择器")
    p.add_argument("--dir", dest="dir_", default=None,
                   help="落盘目录（默认系统临时目录）")
    p.add_argument("--timeout", type=int, default=30000,
                   help="等待超时 ms（默认 30000，超时明确报错不静默）")
    p.set_defaults(func=cmd_download)

    # v2.6.0：JS 原生对话框（alert/confirm/prompt）。默认 dismiss，但**一律留痕**；
    # 任何命令只要期间弹过对话框，结果里都会带出 dialogs 数组。
    p = sub.add_parser("dialog", help="等待/查看 JS 原生对话框"); common(p)
    p.add_argument("--wait", type=int, default=0,
                   help="等待下一个对话框出现的毫秒数（0=只看已记录的）")
    p.set_defaults(func=cmd_dialog)

    p = sub.add_parser("replay", help="回放配方（B3）"); common(p)
    p.add_argument("recipe"); p.set_defaults(func=cmd_replay)

    return ap


def main(argv=None):
    ap = build_parser()
    a = ap.parse_args(argv)
    if a.selftest:
        sys.exit(_selftest())
    if a.doctor:
        rep = doctor(verbose=True)
        sys.exit(0 if rep["usable"] else 1)
    if not getattr(a, "cmd", None):
        ap.print_help()
        sys.exit(1)
    try:
        # 离线审阅只读指定配方。显式 --session 才使用已授权的会话来源。
        offline = a.cmd == "replay" and a.dry_run and not a.session
        session = {} if offline else (read_session(a.session) or {})
        target = getattr(a, "url", None) or session.get("origin")
        a.policy = access.BrowserPolicy(target, a.allow_origin, a.approve)
        if a.cmd != "replay":
            scopes = access.required(a.cmd, vars(a))
            if a.dialog_policy == "accept":
                scopes.add("confirm")
            if a.dry_run:
                preview = {"ok": True, "dry_run": True, "action": a.cmd,
                           "requires": sorted(scopes), "origins": sorted(a.policy.origins)}
                if a.cmd == "stop":
                    preview["effect"] = stop_action(session, a.force)[0]
                emit(preview, a.pretty)
                return 0
            a.policy.require(*scopes)
        return a.func(a)
    except access.PolicyError as exc:
        die(str(exc), 8, a.pretty)
    except BrowserError as exc:
        die(str(exc), 6, a.pretty)


if __name__ == "__main__":
    sys.exit(main())
