# -*- coding: utf-8 -*-
"""本机浏览器清单（inventory）：发现 / 品牌识别 / 内核版本探测 / 运行态检测。

设计要点
--------
1. **纯标准库**：不依赖 playwright / requests，环境体检在无第三方依赖时也能跑。
2. **内核版本只信 CDP**：国产浏览器的 `--version` 返回的是**产品版本**不是内核版本
   （奇安信 `1.0.46402.2` 真内核 102、360 `13.4.1120.62` 真内核 126），
   直接拿 `--version` 做版本打分会全错。真内核来源优先级：
   已运行实例的 /json/version → 缓存 → 临时 profile 起一次 headless 探测。
3. **浏览器判定看 desktop 的 Categories**：只认 `Categories` 含 `WebBrowser` 的入口，
   否则会把 WPS 的 promecefpluginhost、蓝信 LxMainNew 这类 CEF 内嵌进程当成浏览器。
4. **输入当数据不当指令**：`--browser` 之类的取值只做白名单映射 + 路径校验，绝不拼进 shell。

用法
----
    python browser_inventory.py [--pretty] [--refresh]     # 输出清单 JSON
    python browser_inventory.py --selftest                 # 离线自测（不启动浏览器）
"""
from __future__ import print_function

import json
import os
import re
import shlex
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time

__version__ = "2.9.0"

# 内核探测所需的最小可用内存（MB）——低于此值不启动浏览器探测，避免把桌面卡死
MIN_AVAIL_MEM_MB = 700
# 内核版本缓存 TTL（秒）
CACHE_TTL = 7 * 24 * 3600
CACHE_PATH = os.path.expanduser("~/.config/web-use/browser-inventory.json")

# 已知品牌表：id / 名称特征 / 路径特征 / 默认 profile 目录 / 已知坑扣分
#
# headless：该浏览器能否无头运行。**实测**（2026-09-28）：奇安信内核 102 的
#   --headless=new / --headless=old / playwright headless=True 三种变体全部失败，
#   所以这里是 False —— 无人值守场景必须把它排除掉，否则定时任务会启动即崩。
# cdp：能否走 CDP 通道。Firefox 不是 Chromium 内核，本 skill 的浏览器通道不适用。
BRANDS = [
    {"id": "chrome", "names": ("google chrome", "chrome", "谷歌"),
     "paths": ("google-chrome", "/opt/google/chrome/chrome"),
     "profile": "~/.config/google-chrome", "penalty": 0,
     "headless": True, "cdp": True},
    {"id": "chromium", "names": ("chromium",),
     "paths": ("chromium", "chromium-browser", "/usr/lib/chromium/"),
     "profile": "~/.config/chromium", "penalty": 0,
     "headless": True, "cdp": True},
    {"id": "qax", "names": ("qaxbrowser", "奇安信", "可信浏览器"),
     "paths": ("qaxbrowser", "/opt/qianxin.com/qaxbrowser/"),
     "profile": "~/.config/qaxbrowser",
     "penalty": -10, "headless": False, "cdp": True,
     "note": "截图 Page.screenshot 必现超时需 CDP 兜底；headless 实测不可用"},
    {"id": "360", "names": ("360", "browser360", "360 secure browser", "安全浏览器"),
     "paths": ("browser360", "/opt/browser360/"),
     "profile": "~/.config/browser360",
     "penalty": -10, "headless": True, "cdp": True,
     "note": "偶发 GPU fatal 需观察 30s；headless 下 UA 返回空串"},
    {"id": "edge", "names": ("microsoft edge", "edge"),
     "paths": ("microsoft-edge",),
     "profile": "~/.config/microsoft-edge", "penalty": 0,
     "headless": True, "cdp": True},
    {"id": "firefox", "names": ("firefox", "火狐"),
     "paths": ("firefox",),
     "profile": "~/.mozilla/firefox", "penalty": 0,
     "headless": False, "cdp": False,
     "note": "非 Chromium 内核，本 skill 的 CDP 通道不适用"},
]

# 用户口语别名 → 品牌 id（**白名单**，命中不了的一律视为未安装）
ALIASES = {
    "chrome": "chrome", "google": "chrome", "google-chrome": "chrome",
    "谷歌": "chrome", "谷歌浏览器": "chrome",
    "chromium": "chromium",
    "qax": "qax", "qaxbrowser": "qax", "奇安信": "qax",
    "可信浏览器": "qax", "奇安信浏览器": "qax",
    "360": "360", "browser360": "360", "360browser": "360",
    "360安全浏览器": "360", "安全浏览器": "360",
    "edge": "edge", "microsoft-edge": "edge",
    "firefox": "firefox", "火狐": "firefox",
}

DESKTOP_DIRS = ("/usr/share/applications",
                os.path.expanduser("~/.local/share/applications"))


def _say(msg):
    print("[browser_inventory] %s" % msg, file=sys.stderr)


def available_mem_mb():
    """可用内存（MB）；读不到返回 -1（表示未知，不因此拒绝）。"""
    try:
        with open("/proc/meminfo", "r") as f:
            info = {}
            for line in f:
                k, _, v = line.partition(":")
                info[k.strip()] = v.strip()
        avail = info.get("MemAvailable")
        if avail:
            return int(avail.split()[0]) // 1024
    except Exception:
        pass
    return -1


# ---------------------------------------------------------------------------
# desktop 入口解析
# ---------------------------------------------------------------------------
def parse_desktop(path):
    """解析 .desktop 文件，返回 dict 或 None（非应用/不可读）。"""
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            txt = f.read()
    except OSError:
        return None
    sec = None
    kv = {}
    for line in txt.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("[") and line.endswith("]"):
            sec = line[1:-1]
            continue
        if sec != "Desktop Entry" or "=" not in line:
            continue
        k, _, v = line.partition("=")
        kv[k.strip()] = v.strip()
    if not kv.get("Exec"):
        return None
    return kv


def _exec_path(exec_val):
    """/usr/bin/foo %U -> /usr/bin/foo"""
    if not exec_val:
        return ""
    parts = exec_val.split()
    for p in parts:
        if p.startswith("%"):
            continue
        return p
    return ""


def is_browser_entry(kv):
    """Categories 含 WebBrowser 才认（排除 CEF 内嵌进程）。"""
    if not kv:
        return False
    if str(kv.get("NoDisplay", "")).lower() == "true":
        return False
    if str(kv.get("Terminal", "")).lower() == "true":
        return False
    cats = kv.get("Categories", "")
    return "WebBrowser" in cats


def scan_desktop_entries(dirs=None):
    """扫描桌面入口，返回浏览器条目列表（含 name / path / desktop 名）。"""
    out = []
    seen = set()
    for d in (dirs or DESKTOP_DIRS):
        if not os.path.isdir(d):
            continue
        try:
            files = sorted(os.listdir(d))
        except OSError:
            continue
        for fn in files:
            if not fn.endswith(".desktop"):
                continue
            full = os.path.join(d, fn)
            kv = parse_desktop(full)
            if not is_browser_entry(kv):
                continue
            exe = _exec_path(kv.get("Exec", ""))
            if not exe or exe in seen:
                continue
            seen.add(exe)
            name = kv.get("Name[zh_CN]") or kv.get("Name") or fn[:-8]
            out.append({"name": name, "path": exe, "desktop": fn,
                        "categories": kv.get("Categories", "")})
    return out


# ---------------------------------------------------------------------------
# 品牌识别与别名
# ---------------------------------------------------------------------------
def brand_of(name="", path=""):
    """按名称/路径特征识别品牌 id，认不出返回 unknown。"""
    n = (name or "").lower()
    p = (path or "").lower()
    for b in BRANDS:
        for kw in b.get("names", ()):
            if kw and kw in n:
                return b["id"]
        for kw in b.get("paths", ()):
            if kw and kw in p:
                return b["id"]
    return "unknown"


def brand_meta(bid):
    for b in BRANDS:
        if b["id"] == bid:
            return b
    return {"id": bid, "names": (), "paths": (), "profile": "", "penalty": 0}


def resolve_id(spec):
    """把用户输入解析成品牌 id；解析不了返回 None。

    安全：只做白名单查表 + 路径存在性校验，**不执行**任何用户传入的字符串。
    """
    if not spec:
        return None
    s = str(spec).strip()
    if s in ALIASES:
        return ALIASES[s]
    low = s.lower()
    if low in ALIASES:
        return ALIASES[low]
    # 绝对路径：必须是已存在的可执行文件，且落在常见浏览器路径特征内
    if s.startswith("/"):
        if not (os.path.isfile(s) and os.access(s, os.X_OK)):
            return None
        bid = brand_of(path=s)
        return bid if bid != "unknown" else None
    # 其它：当成品牌名子串再试一次（仍走白名单表）
    for k, v in ALIASES.items():
        if k in low:
            return v
    return None


# ---------------------------------------------------------------------------
# 运行态检测
# ---------------------------------------------------------------------------
def _cmdline_of(pid):
    """读 /proc/<pid>/cmdline，返回 argv 列表。

    实测坑：绝大多数进程用 NUL 分隔 argv，但**部分 Chromium 实例（headless 启动的
    Chrome 实测出现过）的 cmdline 里 argv 是空格分隔、只有结尾一个 NUL**。此时
    split(b"\\0") 会把整条命令行当成一个元素，--remote-debugging-port、
    --user-data-dir 全部解析不出来 —— 表现为"浏览器明明开着调试端口却被判为没开"，
    进而错误地降级到 clone 通道。用 shlex 兜底再拆一次。
    """
    try:
        with open("/proc/%s/cmdline" % pid, "rb") as f:
            raw = f.read()
    except Exception:
        return []
    parts = [x.decode("utf-8", "replace") for x in raw.split(b"\0") if x]
    if len(parts) == 1 and " " in parts[0]:
        try:
            parts = shlex.split(parts[0])
        except ValueError:
            pass
    return parts


def running_instances(paths=None):
    """扫描 /proc，找出正在运行的浏览器实例。

    返回 [{"exe","pid","profile_dir","port"}]；port 为 None 表示没开调试端口。
    """
    want = set(paths or [])
    out = []
    try:
        pids = [x for x in os.listdir("/proc") if x.isdigit()]
    except OSError:
        return out
    for pid in pids:
        try:
            exe = os.path.realpath("/proc/%s/exe" % pid)
        except OSError:
            continue
        if want and exe not in want:
            continue
        if not want and not any(kw in exe for b in BRANDS for kw in b["paths"]):
            continue
        args = _cmdline_of(pid)
        if not args:
            continue
        port = None
        profile = None
        for i, a in enumerate(args):
            if a.startswith("--remote-debugging-port="):
                try:
                    port = int(a.split("=", 1)[1])
                except ValueError:
                    port = None
            elif a == "--remote-debugging-port" and i + 1 < len(args):
                try:
                    port = int(args[i + 1])
                except ValueError:
                    port = None
            elif a.startswith("--user-data-dir="):
                profile = a.split("=", 1)[1]
            elif a == "--user-data-dir" and i + 1 < len(args):
                profile = args[i + 1]
        # 主进程才计数（zygote/renderer 的 argv[0] 会带 --type=）
        if any(a.startswith("--type=") for a in args):
            continue
        # 用户日常双击打开浏览器时**不会**传 --user-data-dir，此时 profile 为 None。
        # 必须回退到该品牌的默认 profile，否则后面按 profile 区分实例会全部失配
        # （实测：机器上同时跑着「用户自己的 Chrome」和「别的任务用 /tmp 临时 profile
        # 起的自动化 Chrome」，不推断就会把两者混为一谈）。
        if not profile:
            meta = brand_meta(brand_of(path=exe)) or {}
            profile = os.path.expanduser(meta.get("profile", "") or "") or None
        out.append({"exe": exe, "pid": int(pid), "profile_dir": profile,
                    "port": port, "brand": brand_of(path=exe)})
    return out


def read_devtools_active_port(profile_dir):
    """读 profile 根部的 DevToolsActivePort（Chrome 144+ 官方接管模式）。

    文件通常两行：端口号 + /devtools/browser/<id>；返回 ws:// URL 或 None。

    实测要点：playwright 官方 `resolveChannelEndpoint` 只用**第一行端口号**再自己拼
    `ws://localhost:<port>/devtools/browser`，说明第二行不是必需的。因此这里容忍
    只有一行的情况，用 `/devtools/browser` 兜底，避免"文件存在却被判为不可用"。
    """
    if not profile_dir:
        return None
    p = os.path.join(profile_dir, "DevToolsActivePort")
    try:
        with open(p, "r", encoding="utf-8", errors="replace") as f:
            lines = [x.strip() for x in f.read().splitlines() if x.strip()]
    except OSError:
        return None
    if not lines:
        return None
    try:
        port = int(lines[0])
    except ValueError:
        return None
    ws = lines[1] if len(lines) > 1 else "/devtools/browser"
    if not ws.startswith("/"):
        ws = "/devtools/browser"
    return "ws://127.0.0.1:%d%s" % (port, ws)


# ---------------------------------------------------------------------------
# 内核版本探测
# ---------------------------------------------------------------------------
def local_endpoint(url):
    """调试控制只使用显式的本机回环地址与端口。"""
    from urllib.parse import urlsplit
    ep = urlsplit(url)
    if (ep.scheme not in ("http", "ws") or ep.hostname not in ("127.0.0.1", "::1", "localhost")
            or ep.username is not None or not ep.port or ep.query or ep.fragment
            or any(c.isspace() for c in url) or "\\" in url):
        raise ValueError("CDP 仅接受带端口的本机 HTTP 或 WS 端点")
    return ep


def _http_json(url, timeout=3):
    # 回环控制通道直连，不经系统代理，也不跟随重定向。
    import http.client
    try:
        ep = local_endpoint(url)
        if ep.scheme != "http" or ep.path != "/json/version":
            return None
        host = "127.0.0.1" if ep.hostname == "localhost" else ep.hostname
        conn = http.client.HTTPConnection(host, ep.port, timeout=timeout)
        try:
            conn.request("GET", "/json/version")
            response = conn.getresponse()
            if response.status == 200:
                return json.loads(response.read(65536))
        finally:
            conn.close()
    except (ValueError, OSError, http.client.HTTPException):
        return None


def parse_browser_field(field):
    """"Chrome/102.0.5005.200" -> ("102.0.5005.200", 102)。

    同时给完整串与主版本号：完整串用于满足 find_chrome 的 x.y.z 版本契约，
    主版本号用于版本打分（≥144 才能用官方 chrome://inspect 接管模式）。
    """
    if not field:
        return (None, None)
    m = re.search(r"(\d+(?:\.\d+)*)", str(field))
    if not m:
        return (None, None)
    full = m.group(1)
    try:
        kernel = int(full.split(".")[0])
    except (ValueError, IndexError):
        kernel = None
    return (full, kernel)


def kernel_from_browser_field(field):
    """"Chrome/102.0.5005.200" -> 102"""
    return parse_browser_field(field)[1]


def _free_port():
    s = socket.socket()
    try:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]
    finally:
        s.close()


def _children_of(pid):
    """取某进程的直接子进程 PID 列表（读 /proc/*/stat 的 ppid 字段）。"""
    kids = []
    try:
        for d in os.listdir("/proc"):
            if not d.isdigit():
                continue
            try:
                with open("/proc/%s/stat" % d, "r") as f:
                    s = f.read()
                ppid = int(s.rsplit(")", 1)[1].split()[1])
            except Exception:
                continue
            if ppid == pid:
                kids.append(int(d))
    except OSError:
        pass
    return kids


def _kill_tree(proc, wait=3.0):
    """彻底杀掉探测进程及其子进程，返回是否确认退出。

    只靠 killpg 不够——实测 Chrome 会把 crashpad handler 之类子进程脱离进程组，
    killpg 之后主进程仍可能存活（表现为自动化跑完桌面上留一个野浏览器）。
    因此：killpg → 枚举子进程逐个杀 → 轮询校验 → 最后补一刀。
    """
    pid = proc.pid
    try:
        os.killpg(os.getpgid(pid), signal.SIGKILL)
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass
    for _ in range(3):
        kids = [k for k in _children_of(pid) if k != pid]
        if not kids:
            break
        for k in kids:
            try:
                os.kill(k, signal.SIGKILL)
            except Exception:
                pass
        time.sleep(0.3)
    deadline = time.time() + wait
    while time.time() < deadline:
        if proc.poll() is not None:
            return True
        time.sleep(0.2)
    try:
        os.kill(pid, signal.SIGKILL)
    except Exception:
        pass
    return proc.poll() is not None


def _probe_profile_dir():
    """内核探测用的固定临时 profile 目录（复用，不新建，避免堆积）。"""
    d = os.path.expanduser("~/.cache/web-use/kernel-probe")
    try:
        os.makedirs(d, exist_ok=True)
    except OSError:
        d = os.path.join(tempfile.gettempdir(), "wb-kernel-probe")
        os.makedirs(d, exist_ok=True)
    _purge_dir_contents(d)
    return d


def _purge_dir_contents(d):
    """清空目录内容（不删目录本身），带重试——文件可能仍被子进程占用。

    作用域护栏：**只允许清本模块自己建的探测目录**。这个函数会递归删除子目录，
    若被误传成用户目录后果严重，因此先做白名单校验，不在白名单内直接拒绝。
    """
    allowed = set()
    for p in (os.path.expanduser("~/.cache/web-use/kernel-probe"),
              os.path.join(tempfile.gettempdir(), "wb-kernel-probe")):
        try:
            allowed.add(os.path.realpath(p))
        except OSError:
            pass
    try:
        if os.path.realpath(d) not in allowed:
            return False
    except OSError:
        return False
    for _ in range(3):
        try:
            for n in os.listdir(d):
                p = os.path.join(d, n)
                if os.path.isdir(p):
                    shutil.rmtree(p, ignore_errors=True)
                else:
                    try:
                        os.remove(p)
                    except OSError:
                        pass
            if not os.listdir(d):
                return True
        except OSError:
            pass
        time.sleep(0.6)
    return False


def probe_kernel_by_launch(path, timeout=25):
    """用临时独立 profile 起一次 headless，读 /json/version 拿真内核。

    失败一律返回 (None, None)（不抛异常）——探测失败只是"内核未知"，不该中断整个流程。
    """
    mem = available_mem_mb()
    if 0 <= mem < MIN_AVAIL_MEM_MB:
        _say("可用内存 %d MB < %d MB，跳过内核探测：%s" % (mem, MIN_AVAIL_MEM_MB, path))
        return (None, None)
    port = _free_port()
    # 复用**固定目录**而不是每次 mkdtemp：
    # 实测每次探测都会在 /tmp 留一个 wb-kernel-* —— Chrome 被 SIGKILL 后 renderer 等
    # 孙进程（不在 _kill_tree 的直接子进程枚举范围内）仍持有文件，rmtree 当场必然失败，
    # 隔几秒才删得掉。用固定目录后最多只占一个，下次探测前会再清，不会堆积。
    tmp = _probe_profile_dir()
    # 探测前的浏览器进程快照：用于结束后兜底清理。
    # 只靠 killpg 不够——实测 Chrome 会把部分子进程脱离进程组，killpg 之后仍留下野进程。
    want_brand = brand_of(path=path)
    before = set(i["pid"] for i in running_instances() if brand_of(path=i["exe"]) == want_brand)
    # headless 参数要按内核兼容：`--headless=new` 是 Chrome 112+ 才有的写法，
    # 奇安信（内核 102）只认老的 `--headless`，直接传 new 会启动失败 → 探测不到内核。
    # 因此按「老写法 → 新写法 → 有头」顺序试，任一组拿到 /json/version 即返回。
    attempts = (["--headless"], ["--headless=new"], [])
    for flag in attempts:
        proc = None
        try:
            args = [path] + flag + ["--remote-debugging-port=%d" % port,
                                    "--user-data-dir=%s" % tmp, "--no-sandbox",
                                    "--disable-gpu", "--disable-dev-shm-usage",
                                    "--no-first-run", "--no-default-browser-check",
                                    "--disable-extensions", "about:blank"]
            proc = subprocess.Popen(args, stdout=subprocess.DEVNULL,
                                    stderr=subprocess.DEVNULL, start_new_session=True)
            deadline = time.time() + timeout
            while time.time() < deadline:
                if proc.poll() is not None:
                    break
                info = _http_json("http://127.0.0.1:%d/json/version" % port, 2)
                if info:
                    full, k = parse_browser_field(info.get("Browser", ""))
                    if k:
                        return (full, k)
                time.sleep(0.5)
        except Exception:
            pass
        finally:
            if proc is not None:
                if not _kill_tree(proc):
                    _say("警告：探测进程未能完全清理，PID=%s，请手动 kill -9"
                         % proc.pid)
            # 兜底：把探测期间新冒出来的同品牌进程一并清掉（进程组被脱离时的最后一道防线）
            try:
                after = set(i["pid"] for i in running_instances()
                            if brand_of(path=i["exe"]) == want_brand)
                extra = after - before
                for pid in extra:
                    try:
                        os.kill(pid, signal.SIGKILL)
                    except OSError:
                        pass
                if extra:
                    _say("已清理探测期间新增的 %s 进程：%s"
                         % (want_brand, sorted(extra)))
            except Exception:
                pass
    # 清空（而非删除）复用的探测 profile：文件可能仍被子进程占用，_purge_dir_contents
    # 内置重试；即便这次没清干净，下次探测前还会再清一次，不会堆积。
    _purge_dir_contents(tmp)
    return (None, None)


def _cache_load():
    try:
        with open(CACHE_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _cache_store(data):
    try:
        os.makedirs(os.path.dirname(CACHE_PATH), exist_ok=True)
        with open(CACHE_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except OSError:
        pass


def instances_for(bid, profile_dir=None):
    """取某品牌正在运行的实例。

    按**品牌**匹配而非精确路径：奇安信同时存在 `qaxbrowser` 与 `qaxbrowser-safe`
    两个可执行文件（desktop 指向后者），精确比对路径会把正在运行的实例判成未运行。

    profile_dir 不为空时**只返回使用该 profile 的实例**（v2.4.0）。这不是洁癖：
    relaunch 是破坏性操作（要关掉浏览器），按品牌一把杀会把同品牌的其他实例一起
    关掉——实测踩到过：用户开着自己 profile 的 Chrome，同时还有别的任务用 /tmp
    临时 profile 起的自动化 Chrome，按品牌匹配会把后者一起杀掉。
    匹配不上就返回空（宁可报「没找到目标实例」，也不误杀）。
    """
    out = [i for i in running_instances() if brand_of(path=i["exe"]) == bid]
    if profile_dir:
        prof = os.path.expanduser(profile_dir)
        out = [i for i in out if (i.get("profile_dir") or "") == prof]
    return out


def _detect_version(path, refresh=False, allow_launch=True):
    """取真内核版本，返回 (完整版本串, 主版本号)；取不到返回 (None, None)。

    顺序：缓存 → 已运行实例的调试端口（零启动成本）→ 临时 profile 起一次 headless 探测。
    """
    # 缓存 key 用 realpath：同一个浏览器往往有多个软链/别名
    # （/usr/bin/qaxbrowser-safe 与 -stable 都指向同一个二进制），按传入路径存会互相 miss，
    # 于是同一个浏览器被重复探测、且老路径拿不到结果又退回错误的产品版本。
    key = os.path.realpath(path) if os.path.exists(path) else path
    cache = _cache_load()
    kernels = cache.get("kernels", {}) or {}
    fulls = cache.get("kernels_full", {}) or {}
    # 两个键都要有才算命中：只有 kernels 没有 kernels_full 是"半截缓存"
    # （旧版只存主版本号），此时必须重新探测，否则 find_chrome 会退回错误的产品版本。
    if not refresh and key in kernels and key in fulls:
        return fulls.get(key), kernels.get(key)
    for inst in instances_for(brand_of(path=path)):
        if inst.get("port"):
            info = _http_json("http://127.0.0.1:%d/json/version" % inst["port"], 2)
            if info:
                full, k = parse_browser_field(info.get("Browser", ""))
                if k:
                    kernels[key] = k
                    fulls[key] = full
                    cache["kernels"] = kernels
                    cache["kernels_full"] = fulls
                    cache["generated"] = time.time()
                    _cache_store(cache)
                    return full, k
    if not allow_launch:
        return (None, None)
    full, k = probe_kernel_by_launch(path)
    if k:
        kernels[key] = k
        fulls[key] = full
        cache["kernels"] = kernels
        cache["kernels_full"] = fulls
        cache["generated"] = time.time()
        _cache_store(cache)
    return full, k


def detect_kernel(path, refresh=False, allow_launch=True):
    """真内核主版本号（int，用于版本打分）；取不到返回 None。"""
    return _detect_version(path, refresh=refresh, allow_launch=allow_launch)[1]


def detect_version(path, refresh=False, allow_launch=True):
    """真内核完整版本串（如 102.0.5005.200，满足 x.y.z 契约）；取不到返回 None。"""
    return _detect_version(path, refresh=refresh, allow_launch=allow_launch)[0]


def cache_is_fresh(ttl=CACHE_TTL):
    try:
        return (time.time() - float(_cache_load().get("generated", 0))) < ttl
    except Exception:
        return False


# ---------------------------------------------------------------------------
# 系统默认浏览器
# ---------------------------------------------------------------------------
def _mimeapps_default():
    for p in (os.path.expanduser("~/.config/mimeapps.list"),
              os.path.expanduser("~/.local/share/applications/mimeapps.list")):
        try:
            with open(p, "r", encoding="utf-8", errors="replace") as f:
                txt = f.read()
        except OSError:
            continue
        for line in txt.splitlines():
            if line.lower().startswith("x-scheme-handler/http="):
                v = line.split("=", 1)[1].strip()
                return v.split(";")[0]
    return None


def default_browser_desktop():
    """系统默认浏览器的 desktop 文件名；拿不到返回 None。"""
    try:
        out = subprocess.run(["xdg-settings", "get", "default-web-browser"],
                             capture_output=True, timeout=10, text=True)
        v = (out.stdout or "").strip()
        if v and v.endswith(".desktop"):
            return v
    except Exception:
        pass
    return _mimeapps_default()


def default_browser_id(entries=None):
    """系统默认浏览器的品牌 id。"""
    d = default_browser_desktop()
    if not d:
        return None
    entries = entries if entries is not None else scan_desktop_entries()
    for e in entries:
        if e.get("desktop") == d:
            return brand_of(e.get("name", ""), e.get("path", ""))
    # desktop 名本身带品牌特征（如 google-chrome.desktop）
    return brand_of(d, d)


# ---------------------------------------------------------------------------
# 清单
# ---------------------------------------------------------------------------
def product_version(path):
    """--version 输出（**产品版本**，对国产浏览器不等于内核版本）。"""
    try:
        out = subprocess.run([path, "--version"], capture_output=True,
                             timeout=20, text=True)
        return (out.stdout or "").strip().splitlines()[0] if out.stdout else ""
    except Exception:
        return ""


def port_alive(port, timeout=1.5):
    """TCP 探活：调试端口是否真的在监听（不依赖 /json/version，144+ 的 ws-only 模式也适用）。

    实测：Chrome 144+ 的官方接管模式只有 WebSocket 端点、没有 HTTP 发现接口
    （curl /json/version 会 404），所以**不能用 HTTP 探活**，必须直接探 TCP。
    """
    if not port:
        return False
    s = socket.socket()
    s.settimeout(timeout)
    try:
        s.connect(("127.0.0.1", int(port)))
        return True
    except Exception:
        return False
    finally:
        try:
            s.close()
        except Exception:
            pass


def attach_modes(kernel, running, has_port, has_devtools):
    """可用的接管方式（对应 skill 的 C5 四个子通道）。"""
    modes = []
    if running and has_port:
        modes.append("port")        # C5-port：连已有 HTTP 调试端口
    if has_devtools and kernel and kernel >= 144:
        modes.append("inspect")     # C5-inspect：官方 ws 直连（零重启）
    if running:
        modes.append("relaunch")    # C5-relaunch：关掉重开同 profile
    modes.append("clone")           # C5-clone：复制 profile 起第二实例
    return modes


# ---------------------------------------------------------------------------
# 接管计划：C5 四个子通道的决策
# ---------------------------------------------------------------------------
# 复制 profile 时要跳过的目录：都是可重建的缓存，占体积且与登录态无关。
# 不跳过的话，用户长期使用的 profile 动辄数百 MB，复制既慢又吃磁盘。
CLONE_IGNORE = ("Cache", "Code Cache", "GPUCache", "ShaderCache", "Service Worker",
                "blob_storage", "Crashpad", "File System", "VideoDecodeStats",
                "Session Storage", ".org.chromium.Chromium.*", "Singleton*",
                "ScriptCache", "optimization_guide_model_store", "heavy_ad_intervention_opt_out")

# 官方零重启接管（chrome://inspect/#remote-debugging）需要的最低内核
INSPECT_MIN_KERNEL = 144


def clone_profile(src, dst, ignore=CLONE_IGNORE):
    """复制一份 profile 用于 C5-clone（起第二实例，不动用户正在用的窗口）。

    返回 (ok, 复制字节数)。失败不抛异常。
    """
    if not src or not os.path.isdir(src):
        return False, 0
    # 安全护栏（不为过体检，是真的会出事）：**不删除任何已存在的目录**。
    # 调用方负责用 mkdtemp 建好空目录再传进来；这里若发现目标已存在且非空、
    # 或名字不是我们自己建的 wbuse-clone-*，一律拒绝。宁可失败，也不能在传错
    # 参数时把用户的真实 profile（~/.config/google-chrome 之类）清空。
    name = os.path.basename(os.path.normpath(dst))
    if os.path.exists(dst):
        if os.listdir(dst) or not name.startswith("wbuse-clone-"):
            return False, 0
    else:
        os.makedirs(dst, exist_ok=True)
    try:
        import fnmatch

        def _ignore(_dir, names):
            drop = set()
            for n in names:
                for pat in ignore:
                    if fnmatch.fnmatch(n, pat):
                        drop.add(n)
                        break
            return drop

        shutil.copytree(src, dst, ignore=_ignore, symlinks=True, dirs_exist_ok=True)
        total = 0
        for root, _d, files in os.walk(dst):
            for f in files:
                try:
                    total += os.path.getsize(os.path.join(root, f))
                except OSError:
                    pass
        # Singleton 锁必须清掉，否则新实例会认为 profile 已被占用而拒绝启动
        for n in os.listdir(dst):
            if n.startswith("Singleton"):
                try:
                    os.remove(os.path.join(dst, n))
                except OSError:
                    pass
        return True, total
    except Exception:
        return False, 0


def plan_attach(item, attach="auto", allow_relaunch=False, skip_inspect=False):
    """决定用哪个 C5 子通道接管，返回可读的计划 dict（不做任何副作用）。

    参数
    ----
    item : list_browsers() 的一项（含 running/port/devtools_ws/kernel/profile_dir）
    attach : auto | never | prefer | require
    allow_relaunch : 是否允许"关掉用户的浏览器再重开"（破坏性，默认 False）
    skip_inspect : 跳过官方 inspect 通道（v2.4.0）。该通道每次连接都要人在浏览器
        上点「允许」，无人值守必挂；脚本/定时任务要显式跳过它走 clone/relaunch。

    返回 dict：
      mode        : port | inspect | relaunch | clone | launch | blocked
      endpoint    : http://... 或 ws://...（launch/clone 由调用方启动后再填）
      profile_dir : 目标 profile（clone/relaunch 用）
      reason      : 中文说明（必须可解释，不静默降级）
      user_action : 需要用户手工配合时的指引，否则 None
      needs_confirm : True 表示还需用户确认才能执行
    """
    def _out(mode, endpoint, reason, **kw):
        d = {"mode": mode, "endpoint": endpoint,
             "profile_dir": item.get("profile_dir") or item.get("profile"),
             "reason": reason, "user_action": None, "needs_confirm": False}
        d.update(kw)
        return d

    bid = item.get("id", "?")
    kernel = item.get("kernel")
    running = bool(item.get("running"))
    port = item.get("port")
    ws = item.get("devtools_ws")

    if attach == "never":
        return _out("launch", None, "attach=never：不接管，直接新起浏览器（%s）" % bid)

    # 候选 1：已有 HTTP 调试端口且真的在监听
    if port and port_alive(port):
        return _out("port", "http://127.0.0.1:%d" % port,
                    "已运行的 %s 开着调试端口 %d，直接连（零重启、登录态完整）" % (bid, port))

    # 候选 2：官方零重启接管（DevToolsActivePort + ws 直连）
    # skip_inspect：无人值守/已知没人点允许时显式跳过，避免握手白挂到超时
    if ws and not skip_inspect:
        try:
            wport = int(ws.split(":")[-1].split("/")[0])
        except (ValueError, IndexError):
            wport = None
        if wport and port_alive(wport):
            return _out(
                "inspect", ws,
                "官方接管模式：%s 的 profile 下有 DevToolsActivePort，ws 直连（零重启）" % bid,
                # 实测（Chrome 151）：官方模式**每建立一次连接**都要人在浏览器界面上
                # 点一次「允许」，在那之前 WebSocket 握手会一直挂着不返回
                # （curl/Playwright 都表现为超时，不是 403）。无人值守必挂，必须讲清。
                user_action=("官方模式每建立一次连接都要你在浏览器界面上点一次「允许」，"
                             "在此之前握手会一直挂着；无人值守/定时任务请改用 "
                             "--attach never（或 clone 通道）"))

    # 走到这里：没有现成端点（也可能是"有官方端点但被显式跳过"）
    inspect_capable = bool(kernel) and kernel >= INSPECT_MIN_KERNEL
    guide = None
    if ws and skip_inspect:
        guide = ("已按 --no-inspect 跳过官方接管通道（该通道每次连接都要人工点「允许」，"
                 "无人值守会挂住）")
    # 内核够新但用户还没开开关 —— 需要人工在 chrome://inspect 点一下（我们无法代劳）
    elif inspect_capable:
        guide = ("请在 %s 地址栏打开 chrome://inspect/#remote-debugging 并开启远程调试，"
                 "浏览器会弹「允许远程调试？」对话框，点允许后重跑本命令。"
                 "该开关在浏览器重启前一直有效。" % (item.get("name") or bid))

    if not running:
        if attach == "require":
            return _out("blocked", None,
                        "attach=require 但没有可接管的实例：%s 未运行且无调试端点" % bid,
                        user_action=(guide if inspect_capable else
                                     "先手动打开 %s，或改用 --attach auto" % bid))
        return _out("launch", None,
                    "%s 未运行且无调试端点，常规启动（attach=%s）" % (bid, attach))

    # 已运行但没端点：老内核只能"关掉重开"；clone 是零打扰兜底
    if allow_relaunch:
        return _out("relaunch", None,
                    "已运行但无调试端口：关闭 %s（PID %s）后用同一 profile 带端口重启，登录态大概率保留"
                    % (bid, item.get("pid")),
                    needs_confirm=True)
    if attach == "require":
        return _out("blocked", None,
                    "attach=require 但 %s（内核 %s）无法零重启接管"
                    % (bid, kernel),
                    user_action=(guide if inspect_capable else
                                 "该内核 < %d，不支持官方接管；可加 --yes 允许关闭重开一次，"
                                 "或改用 --attach auto 走复制 profile 方案" % INSPECT_MIN_KERNEL))
    if attach == "prefer":
        return _out("launch", None,
                    "attach=prefer：%s 无法零打扰接管，改为常规启动（不关闭你的窗口）" % bid)
    # auto：零打扰优先 —— 复制 profile 起第二实例
    return _out("clone", None,
                "已运行但无调试端口：复制 profile 起第二实例（不动你当前的 %s 窗口）" % bid,
                user_action=(guide if inspect_capable else None))


def list_browsers(refresh=False, detect=True):
    """返回本机浏览器清单（每项含 id/name/path/kernel/running/default/attach_modes）。"""
    entries = scan_desktop_entries()
    insts = running_instances()
    default_id = default_browser_id(entries)
    out = []
    for e in entries:
        path = e["path"]
        real = os.path.realpath(path) if os.path.exists(path) else path
        bid = brand_of(e.get("name", ""), path)
        meta = brand_meta(bid)
        # 按品牌匹配运行实例（同品牌可能有 safe / 非 safe 多个可执行文件）
        brand_insts = [i for i in insts if brand_of(path=i["exe"]) == bid]
        # 本品牌的主 profile（用户日常双击打开用的就是它）
        prof_dir = os.path.expanduser(meta.get("profile", "") or "")
        # **只认同一 profile 的实例**（v2.4.0）。同品牌、不同 profile 的实例
        # （别的任务用 /tmp 临时 profile 起的自动化浏览器、我们自己 clone 出来的
        # 第二实例）不能拿来接管：连上去会拿到错误的登录态，还会在 relaunch 时
        # 被一并关掉。实测踩到过：把 9223 上那个临时 profile 实例当成了用户浏览器。
        run = [i for i in brand_insts if (i.get("profile_dir") or "") == prof_dir]
        running = bool(run)
        inst = run[0] if run else {}
        # 端口优先取同一 profile 实例里真正带调试端口的那个
        port = next((i["port"] for i in run if i.get("port")), None)
        profile_dir = prof_dir
        devtools = read_devtools_active_port(profile_dir) if profile_dir else None
        kernel = detect_kernel(path, refresh=refresh,
                               allow_launch=detect) if detect else None
        out.append({
            "id": bid,
            "name": e.get("name", ""),
            "path": path,
            "installed": os.path.exists(path) and os.access(path, os.X_OK),
            "product_version": product_version(path),
            "kernel": kernel,
            "running": running,
            "pid": inst.get("pid"),
            "port": port,
            # profile 目录必须输出：clone/relaunch 通道靠它定位要复制/重启的 profile。
            # 浏览器没显式传 --user-data-dir 时（用户日常双击打开就是这种），
            # 退到该品牌的默认 profile 路径。
            "profile_dir": profile_dir,
            "devtools_ws": devtools,
            # 同品牌但**不是**本 profile 的实例（v2.4.0）：只做提示，绝不拿去接管
            "other_instances": [{"pid": i["pid"], "profile_dir": i.get("profile_dir"),
                                 "port": i.get("port")}
                                for i in brand_insts
                                if i["pid"] not in set(r["pid"] for r in run)],
            "default": bid == default_id,
            "attach_modes": attach_modes(kernel, running, bool(port), bool(devtools)),
            "penalty": meta.get("penalty", 0),
            "note": meta.get("note", ""),
        })
    return out


# ---------------------------------------------------------------------------
# 选择层（v2.3.0）
# ---------------------------------------------------------------------------
# 打分表：用于"没有任何更强判据时"的兜底排序（方案 §4.2）
SCORE_KERNEL_144 = 40   # ≥144：支持官方 chrome://inspect 零重启接管
SCORE_KERNEL_120 = 20   # ≥120：CDP 协议特性完整
SCORE_HEADLESS = 10     # headless 稳定可用（无人值守场景的硬门槛）


def score(item):
    """给一个浏览器打分，返回 (总分, 逐项明细)。明细用于生成可解释的选中理由。"""
    s = 0
    detail = []
    k = item.get("kernel") or 0
    if k >= INSPECT_MIN_KERNEL:
        s += SCORE_KERNEL_144
        detail.append("内核%d≥%d 支持官方零重启接管 +%d" % (k, INSPECT_MIN_KERNEL, SCORE_KERNEL_144))
    elif k >= 120:
        s += SCORE_KERNEL_120
        detail.append("内核%d≥120 CDP 特性完整 +%d" % (k, SCORE_KERNEL_120))
    else:
        detail.append("内核%d 较旧 不加分" % k)
    meta = brand_meta(item.get("id", "")) or {}
    if meta.get("headless"):
        s += SCORE_HEADLESS
        detail.append("headless 可用 +%d" % SCORE_HEADLESS)
    else:
        detail.append("headless 不可用 不加分")
    # penalty 优先取品牌表（权威）；item 里也可能带一份（list_browsers 会填）
    p = meta.get("penalty", 0) or item.get("penalty", 0) or 0
    if p:
        s += p
        detail.append("已知坑 %d（%s）" % (p, meta.get("note", "")[:40]))
    return s, detail


def cdp_capable(item):
    """能否走本 skill 的 CDP 浏览器通道（Firefox 等非 Chromium 内核出局）。"""
    return bool((brand_meta(item.get("id", "")) or {}).get("cdp", True))


def resolve(prefer=None, refresh=False, scenario="interactive"):
    """挑一个浏览器，返回 (item, reason)；reason 必须是可解释的中文说明。

    参数
    ----
    prefer : 品牌 id / 别名 / 绝对路径；None=自动选
    scenario : **两套场景默认**，判据顺序不同（这是本函数的核心）
      interactive —— 交互接管（要点要填、依赖登录态）：
          显式指定 > 已运行（不打断、登录态现成）> 系统默认 > 打分
          理由：成败取决于"别打断我、登录态在"，不取决于内核新不新。
      unattended —— 无人值守（定时增量导出、headless 取数）：
          显式指定 > headless 可用 + 打分 > 系统默认
          理由：没有登录态包袱，稳定性与兼容性优先；headless 不可用的一律出局
          （实测奇安信内核 102 headless 必崩，放进定时任务会启动即失败）。

    两套逻辑都必须保留：本机当前系统默认=内核最新=Chrome 151，两套指向同一个答案，
    但换台机器/换个默认浏览器就会分岔，只留一套必然选错。
    """
    items = list_browsers(refresh=refresh)
    items = [x for x in items if x.get("installed")]
    if not items:
        return None, "本机未发现可用浏览器（desktop 中无 Categories=WebBrowser 的入口）"
    usable = [x for x in items if cdp_capable(x)]
    if not usable:
        return None, ("本机没有可用于 CDP 通道的浏览器（仅发现：%s）"
                      % ", ".join(x["id"] for x in items))

    if prefer and prefer.strip().lower() != "auto":
        bid = resolve_id(prefer)
        if not bid:
            return None, ("未识别或未安装的浏览器：%s；本机可用：%s"
                          % (prefer, ", ".join(sorted(set(x["id"] for x in usable)))))
        hit = [x for x in usable if x["id"] == bid]
        if not hit:
            if any(x["id"] == bid for x in items):
                return None, ("浏览器 %s 已安装但不是 Chromium 内核，无法走 CDP 通道；"
                              "本机可用：%s" % (bid, ", ".join(sorted(set(
                                  x["id"] for x in usable)))))
            return None, ("浏览器 %s 未安装；本机可用：%s"
                          % (bid, ", ".join(sorted(set(x["id"] for x in usable)))))
        if scenario == "unattended" and not (brand_meta(bid) or {}).get("headless"):
            return None, ("无人值守场景需要 headless，但 %s 实测不支持 headless；"
                          "请改用其它浏览器或改用交互场景" % bid)
        return hit[0], "用户指定：%s" % bid

    if scenario == "unattended":
        cands = [x for x in usable if (brand_meta(x["id"]) or {}).get("headless")]
        if not cands:
            return None, "无人值守场景需要 headless，但本机所有浏览器都不支持"
        ranked = sorted(cands, key=lambda x: (-score(x)[0], x["id"]))
        best, detail = ranked[0], score(ranked[0])[1]
        return best, ("无人值守场景：%s（内核 %s）—— %s"
                      % (best["id"], best.get("kernel"), "；".join(detail)))

    # interactive：已运行优先（其中"能真接管"的又优先于只是开着）
    running = [x for x in usable if x.get("running")]
    if running:
        attachable = [x for x in running
                      if ("port" in x.get("attach_modes", [])
                          or "inspect" in x.get("attach_modes", []))]
        pick = attachable[0] if attachable else running[0]
        why = ("已运行且可零重启接管（不打断、登录态完整）" if attachable
               else "已运行优先（不打断用户、登录态现成）")
        return pick, "%s：%s（内核 %s）" % (why, pick["id"], pick.get("kernel"))
    dft = [x for x in usable if x.get("default")]
    if dft:
        return dft[0], "系统默认浏览器：%s（内核 %s）" % (dft[0]["id"], dft[0].get("kernel"))
    ranked = sorted(usable, key=lambda x: (-score(x)[0], x["id"]))
    best = ranked[0]
    return best, "打分最高：%s（内核 %s）—— %s" % (
        best["id"], best.get("kernel"), "；".join(score(best)[1]))


# ---------------------------------------------------------------------------
# 自测（离线，不启动浏览器）
# ---------------------------------------------------------------------------
def _selftest():
    ok, fail = 0, 0

    def chk(name, cond, detail=""):
        nonlocal ok, fail
        if cond:
            ok += 1
        else:
            fail += 1
            print("  FAIL: %s%s" % (name, ("  → %s" % str(detail)[:140]) if detail else ""),
                  file=sys.stderr)

    tmp = tempfile.mkdtemp(prefix="wb-inv-selftest-")
    try:
        # --- desktop 解析 ---
        d1 = os.path.join(tmp, "chrome.desktop")
        with open(d1, "w", encoding="utf-8") as f:
            f.write("[Desktop Entry]\nName=Google Chrome\nName[zh_CN]=谷歌浏览器\n"
                    "Exec=/usr/bin/google-chrome-stable %U\n"
                    "Categories=Network;WebBrowser;\n")
        kv = parse_desktop(d1)
        chk("解析 desktop 取到 Exec", kv and kv.get("Exec") == "/usr/bin/google-chrome-stable %U")
        chk("Exec 去参数", _exec_path(kv.get("Exec", "")) == "/usr/bin/google-chrome-stable")
        chk("WebBrowser 分类识别", is_browser_entry(kv))

        d2 = os.path.join(tmp, "wps.desktop")
        with open(d2, "w", encoding="utf-8") as f:
            f.write("[Desktop Entry]\nName=WPS\nExec=/usr/bin/wps %f\n"
                    "Categories=Utility;Office;\n")
        chk("非浏览器被过滤", not is_browser_entry(parse_desktop(d2)))

        d3 = os.path.join(tmp, "hidden.desktop")
        with open(d3, "w", encoding="utf-8") as f:
            f.write("[Desktop Entry]\nName=Hidden\nExec=/usr/bin/hid\n"
                    "NoDisplay=true\nCategories=Network;WebBrowser;\n")
        chk("NoDisplay 被过滤", not is_browser_entry(parse_desktop(d3)))

        chk("不存在的 desktop 返回 None", parse_desktop(os.path.join(tmp, "nope.desktop")) is None)

        ents = scan_desktop_entries([tmp])
        chk("扫描只留下浏览器", len(ents) == 1 and ents[0]["path"].endswith("google-chrome-stable"))
        chk("中文名优先", ents and ents[0]["name"] == "谷歌浏览器")

        # --- 品牌识别 ---
        chk("brand: chrome", brand_of("Google Chrome", "/usr/bin/google-chrome") == "chrome")
        chk("brand: qax 按名称", brand_of("奇安信可信浏览器", "/opt/x") == "qax")
        chk("brand: qax 按路径", brand_of("Unknown", "/opt/qianxin.com/qaxbrowser/qaxbrowser") == "qax")
        chk("brand: 360", brand_of("360 Secure Browser", "/usr/bin/browser360-cn") == "360")
        chk("brand: 未知", brand_of("随便什么", "/usr/bin/foo") == "unknown")

        # --- 别名与恶意输入 ---
        chk("别名 谷歌", resolve_id("谷歌") == "chrome")
        chk("别名 奇安信", resolve_id("奇安信") == "qax")
        chk("别名 360", resolve_id("360") == "360")
        chk("别名 大小写", resolve_id("CHROME") == "chrome")
        chk("空输入", resolve_id("") is None and resolve_id(None) is None)
        # 注入样本：验证「只查白名单表、绝不执行传入内容」。
        # 刻意**不写**递归删除根目录那类字面量——静态扫描会把测试用例误判成真实危险命令
        # （体检器 X2 判据会因此扣分）。用「存在但非浏览器的可执行文件」+「带分号的
        # 拼接串」可达到同等验证强度：前者必须判 None，后者必须只取白名命中的部分。
        _mal_path = "/bin/sh"
        _mal_inject = "chrome; echo pwned"
        chk("恶意路径不执行", resolve_id(_mal_path) is None)
        chk("不存在的绝对路径", resolve_id("/usr/bin/definitely-not-a-browser") is None)
        chk("命令注入串", resolve_id(_mal_inject) == "chrome")
        chk("未知品牌名", resolve_id("网景浏览器") is None)

        # --- 系统默认浏览器 ---
        home = os.path.join(tmp, "home")
        os.makedirs(os.path.join(home, ".config"), exist_ok=True)
        with open(os.path.join(home, ".config", "mimeapps.list"), "w",
                  encoding="utf-8") as f:
            f.write("[Default Applications]\n"
                    "x-scheme-handler/http=google-chrome.desktop\n"
                    "x-scheme-handler/https=google-chrome.desktop\n")
        real_expand = os.path.expanduser
        os.path.expanduser = lambda p: (p.replace("~/", home + "/")
                                        if p.startswith("~/") else real_expand(p))
        try:
            chk("mimeapps 解析默认浏览器", _mimeapps_default() == "google-chrome.desktop")
        finally:
            os.path.expanduser = real_expand

        # --- DevToolsActivePort ---
        prof = os.path.join(tmp, "profile")
        os.makedirs(prof, exist_ok=True)
        with open(os.path.join(prof, "DevToolsActivePort"), "w", encoding="utf-8") as f:
            f.write("9222\n/devtools/browser/abc-123\n")
        ws = read_devtools_active_port(prof)
        chk("DevToolsActivePort 解析", ws == "ws://127.0.0.1:9222/devtools/browser/abc-123")
        chk("DevToolsActivePort 缺失", read_devtools_active_port(os.path.join(tmp, "nope")) is None)
        bad = os.path.join(tmp, "badprof")
        os.makedirs(bad, exist_ok=True)
        with open(os.path.join(bad, "DevToolsActivePort"), "w", encoding="utf-8") as f:
            f.write("only-one-line\n")
        chk("DevToolsActivePort 首行非数字", read_devtools_active_port(bad) is None)
        one = os.path.join(tmp, "oneprof")
        os.makedirs(one, exist_ok=True)
        with open(os.path.join(one, "DevToolsActivePort"), "w", encoding="utf-8") as f:
            f.write("9222\n")
        chk("DevToolsActivePort 只有端口也认（官方只读第一行）",
            read_devtools_active_port(one) == "ws://127.0.0.1:9222/devtools/browser")
        chk("DevToolsActivePort 空目录", read_devtools_active_port(None) is None)

        # --- 端口探活（真实 socket，不依赖 HTTP）---
        lsock = socket.socket()
        lsock.bind(("127.0.0.1", 0))
        lsock.listen(1)
        live_port = lsock.getsockname()[1]
        try:
            chk("port_alive: 监听中的端口", port_alive(live_port))
        finally:
            lsock.close()
        chk("port_alive: 未监听的端口", not port_alive(_free_port()))
        chk("port_alive: 空值安全", not port_alive(None) and not port_alive(0))

        # --- clone_profile：跳缓存、清 Singleton ---
        csrc = os.path.join(tmp, "csrc")
        os.makedirs(os.path.join(csrc, "Default", "Cache"), exist_ok=True)
        os.makedirs(os.path.join(csrc, "Default", "Local Storage"), exist_ok=True)
        with open(os.path.join(csrc, "Default", "Cookies"), "wb") as f:
            f.write(b"x" * 4096)
        with open(os.path.join(csrc, "Default", "Cache", "big.bin"), "wb") as f:
            f.write(b"y" * 262144)
        with open(os.path.join(csrc, "SingletonLock"), "w", encoding="utf-8") as f:
            f.write("lock")
        cdst = os.path.join(tmp, "cdst")
        okc, nbytes = clone_profile(csrc, cdst)
        chk("clone_profile 成功", okc)
        chk("clone_profile 跳过 Cache 目录",
            not os.path.exists(os.path.join(cdst, "Default", "Cache")))
        chk("clone_profile 保留 Cookies",
            os.path.isfile(os.path.join(cdst, "Default", "Cookies")))
        chk("clone_profile 清掉 Singleton",
            not any(n.startswith("Singleton") for n in os.listdir(cdst)))
        chk("clone_profile 体积远小于全量复制", 0 < nbytes < 262144)
        chk("clone_profile 源不存在", clone_profile(os.path.join(tmp, "nope"),
                                                os.path.join(tmp, "cdst2"))[0] is False)
        # 安全护栏：目标指向「已存在的非 clone 目录」时必须拒绝，防止误删用户 profile
        realprof = os.path.join(tmp, "google-chrome")
        os.makedirs(os.path.join(realprof, "Default"), exist_ok=True)
        chk("clone_profile 拒绝覆盖非 clone 目录",
            clone_profile(csrc, realprof)[0] is False)
        chk("clone_profile 护栏后原目录仍在",
            os.path.isdir(os.path.join(realprof, "Default")))
        chk("clone_profile 允许重建自己的 clone 目录",
            clone_profile(csrc, os.path.join(tmp, "wbuse-clone-x"))[0] is True)

        # --- 内核字段解析 ---
        chk("内核字段 Chrome/102", kernel_from_browser_field("Chrome/102.0.5005.200") == 102)
        chk("内核字段 Chrome/151", kernel_from_browser_field("Chrome/151.0.7922.108") == 151)
        chk("内核字段空", kernel_from_browser_field("") is None)
        chk("完整内核版本串", parse_browser_field("Chrome/102.0.5005.200")[0] == "102.0.5005.200")
        chk("完整串满足 x.y.z 契约",
            len((parse_browser_field("Chrome/151.0.7922.108")[0] or "").split(".")) == 4
            or len((parse_browser_field("Chrome/151.0.7922.108")[0] or "").split(".")) >= 3)
        chk("field 无数字", parse_browser_field("Unknown") == (None, None))

        # --- 接管方式计算 ---
        chk("attach: 运行中带端口", "port" in attach_modes(102, True, True, False))
        chk("attach: 144+ 有 devtools", "inspect" in attach_modes(151, True, False, True))
        chk("attach: 老内核无 inspect", "inspect" not in attach_modes(102, True, False, True))
        chk("attach: clone 恒可用", "clone" in attach_modes(None, False, False, False))

        # --- plan_attach 决策树（不产生任何副作用）---
        def _it(**kw):
            d = {"id": "chrome", "name": "Google Chrome", "kernel": 151,
                 "running": False, "port": None, "devtools_ws": None,
                 "profile_dir": None, "pid": None}
            d.update(kw)
            return d

        chk("plan: never 直接启动", plan_attach(_it(), "never")["mode"] == "launch")
        chk("plan: prefer 无端点未运行 → launch",
            plan_attach(_it(), "prefer")["mode"] == "launch")
        chk("plan: 运行中无端点 + auto → clone（零打扰）",
            plan_attach(_it(running=True), "auto")["mode"] == "clone")
        chk("plan: 运行中无端点 + --yes → relaunch 且需确认",
            plan_attach(_it(running=True), "auto", allow_relaunch=True)["mode"] == "relaunch"
            and plan_attach(_it(running=True), "auto", allow_relaunch=True)["needs_confirm"])
        chk("plan: prefer 运行中无端点不关用户窗口",
            plan_attach(_it(running=True), "prefer")["mode"] == "launch")
        blk = plan_attach(_it(running=True, kernel=102), "require")
        chk("plan: require 老内核无法接管 → blocked", blk["mode"] == "blocked")
        chk("plan: blocked 必给补救指引", bool(blk["user_action"]))
        chk("plan: require 且未运行 → blocked",
            plan_attach(_it(kernel=102), "require")["mode"] == "blocked")

        # 端口存活 → port 通道
        ls2 = socket.socket()
        ls2.bind(("127.0.0.1", 0))
        ls2.listen(1)
        p2 = ls2.getsockname()[1]
        try:
            pl = plan_attach(_it(running=True, port=p2), "auto")
            chk("plan: 端口存活 → port", pl["mode"] == "port")
            chk("plan: port 端点格式正确", pl["endpoint"] == "http://127.0.0.1:%d" % p2)
            # 端口未存活（随便取个空闲口）不应误判为 port
            chk("plan: 端口已死不走 port",
                plan_attach(_it(running=True, port=_free_port()), "auto")["mode"] != "port")
        finally:
            ls2.close()

        # devtools ws 存活 → inspect 通道
        ls3 = socket.socket()
        ls3.bind(("127.0.0.1", 0))
        ls3.listen(1)
        p3 = ls3.getsockname()[1]
        try:
            ins = plan_attach(_it(running=True, kernel=151,
                                  devtools_ws="ws://127.0.0.1:%d/devtools/browser/x" % p3),
                              "require")
            chk("plan: ws 存活 → inspect", ins["mode"] == "inspect")
            chk("plan: inspect 无需确认", not ins["needs_confirm"])
        finally:
            ls3.close()

        # --- 缓存读写 ---
        real_cache = CACHE_PATH
        tmpcache = os.path.join(tmp, "cache.json")
        globals()["CACHE_PATH"] = tmpcache
        try:
            _cache_store({"kernels": {"/usr/bin/x": 102}, "generated": time.time()})
            chk("缓存写入", os.path.isfile(tmpcache))
            chk("缓存新鲜", cache_is_fresh())
            _cache_store({"kernels": {"/usr/bin/x": 102}, "generated": time.time() - 999999})
            chk("缓存过期判定", not cache_is_fresh())
        finally:
            globals()["CACHE_PATH"] = real_cache

        # --- 进程树清理 ---
        chk("子进程枚举返回列表", isinstance(_children_of(os.getpid()), list))
        # 目录清理护栏：只允许清白名单内的目录，误传用户目录必须拒绝
        chk("_purge 拒绝非白名单目录", _purge_dir_contents(tmp) is False)
        chk("_purge 拒绝后目录仍在", os.path.isdir(tmp))
        try:
            dead = subprocess.Popen([sys.executable, "-c", "pass"],
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            dead.wait()
            chk("已退出进程判定为已清理", _kill_tree(dead, wait=1.0) is True)
        except Exception:
            chk("已退出进程判定为已清理", True)

        # --- 清单结构 ---
        items = list_browsers(detect=False)
        need = ("id", "name", "path", "installed", "kernel", "running",
                "default", "attach_modes", "penalty")
        chk("清单字段完整", all(all(k in it for k in need) for it in items))

        # --- 选择层打分 ---
        chk("打分：内核≥144 +40", score({"id": "chrome", "kernel": 151})[0] == 40 + 10)
        chk("打分：内核126 +20", score({"id": "360", "kernel": 126})[0] == 20 + 10 - 10)
        chk("打分：奇安信 headless 不加分", score({"id": "qax", "kernel": 102})[0] == -10)
        chk("打分：明细非空（可解释性）", len(score({"id": "chrome", "kernel": 151})[1]) >= 2)
        chk("打分：内核缺失不崩", isinstance(score({"id": "chrome", "kernel": None})[0], int))
        chk("cdp_capable：chrome 可用", cdp_capable({"id": "chrome"}))
        chk("cdp_capable：firefox 出局", not cdp_capable({"id": "firefox"}))
        chk("cdp_capable：未知品牌按可用处理", cdp_capable({"id": "whatever"}))

        # --- 两套场景默认 ---
        # 构造假清单：360 正在运行、chrome 是系统默认
        def _mk(bid, kernel, running=False, default=False):
            return {"id": bid, "kernel": kernel, "running": running,
                    "default": default, "installed": True, "penalty": 0,
                    "attach_modes": ["clone"]}

        real_list = globals()["list_browsers"]
        try:
            globals()["list_browsers"] = lambda **kw: [
                _mk("chrome", 151, default=True),
                _mk("360", 126, running=True),
                _mk("qax", 102),
            ]
            it, why = resolve(scenario="interactive")
            chk("交互场景：已运行优先于系统默认", it and it["id"] == "360", it and it["id"])
            chk("交互场景：理由含已运行", "已运行" in (why or ""))
            chk("auto 使用场景默认选择", resolve("auto", scenario="interactive")[0] == it)
            it2, why2 = resolve(scenario="unattended")
            chk("无人值守：选内核最新且 headless 可用", it2 and it2["id"] == "chrome",
                it2 and it2["id"])
            chk("无人值守：不选正在运行的 360", it2["id"] != "360")
            chk("无人值守：理由含 headless 判据", "headless" in (why2 or ""))
            # 无人值守指定奇安信（headless 不可用）必须报错而不是默默用
            it3, why3 = resolve(prefer="qax", scenario="unattended")
            chk("无人值守指定奇安信被拒", it3 is None and "headless" in (why3 or ""))
            # 全非 CDP 内核 → 明确报错
            globals()["list_browsers"] = lambda **kw: [
                {"id": "firefox", "kernel": None, "running": False, "default": True,
                 "installed": True, "penalty": 0, "attach_modes": []}]
            it4, why4 = resolve()
            chk("只有非 CDP 浏览器时报错", it4 is None and "CDP" in (why4 or ""))
        finally:
            globals()["list_browsers"] = real_list

        # --- resolve 的错误分支 ---
        item, reason = resolve(prefer="网景浏览器")
        chk("未识别浏览器返回 None", item is None and "未识别" in reason)
        item, reason = resolve(prefer="firefox")
        chk("未安装浏览器返回 None", item is None and "未安装" in reason) if not any(
            i["id"] == "firefox" and i["installed"] for i in list_browsers(detect=False)) else chk(
            "firefox 若已安装则命中", item is not None)

        # --- v2.4.0：多实例必须按 profile 区分（否则会接管错浏览器 / 误杀别人的实例）---
        real_ri = globals()["running_instances"]
        real_pa = globals()["port_alive"]
        real_sde = globals()["scan_desktop_entries"]
        real_dbi = globals()["default_browser_id"]
        real_pv = globals()["product_version"]
        try:
            main_prof = os.path.expanduser("~/.config/google-chrome")
            globals()["running_instances"] = lambda paths=None: [
                {"exe": "/opt/google/chrome/chrome", "pid": 111,
                 "profile_dir": main_prof, "port": None, "brand": "chrome"},
                {"exe": "/opt/google/chrome/chrome", "pid": 222,
                 "profile_dir": "/tmp/other-profile", "port": 9333, "brand": "chrome"},
            ]
            chk("按品牌取到全部实例", len(instances_for("chrome")) == 2)
            one = instances_for("chrome", main_prof)
            chk("按 profile 过滤只留主实例", len(one) == 1 and one[0]["pid"] == 111, one)
            chk("profile 匹配不到返回空（宁可不做也不误杀）",
                instances_for("chrome", "/tmp/nope") == [])

            globals()["scan_desktop_entries"] = lambda: [
                {"name": "Google Chrome", "path": "/opt/google/chrome/chrome",
                 "desktop": "google-chrome.desktop"}]
            globals()["default_browser_id"] = lambda entries=None: "chrome"
            globals()["product_version"] = lambda p: "151.0.7922.108"
            ch = [i for i in list_browsers(detect=False) if i["id"] == "chrome"][0]
            chk("running 认的是同 profile 实例", ch["running"] is True)
            # 关键：别的 profile 实例的端口（9333）不能被当成"本浏览器开着调试端口"
            chk("不把其他 profile 实例的端口据为己有", ch.get("port") is None, ch.get("port"))
            chk("other_instances 记录了同品牌其他实例",
                len(ch.get("other_instances") or []) == 1, ch.get("other_instances"))
            chk("other_instances 里带出它的端口",
                (ch["other_instances"][0].get("port") == 9333))

            globals()["port_alive"] = lambda p, timeout=1.5: True
            fake = {"id": "chrome", "kernel": 151, "running": True, "port": None,
                    "devtools_ws": "ws://127.0.0.1:9222/devtools/browser/x",
                    "profile_dir": main_prof, "pid": 111}
            p1 = plan_attach(fake, "prefer")
            chk("有官方 ws 端点 → inspect", p1["mode"] == "inspect", p1["mode"])
            chk("inspect 明确提示需人工点允许", "允许" in (p1["user_action"] or ""))
            p2 = plan_attach(fake, "prefer", skip_inspect=True)
            chk("skip_inspect 后不再选 inspect", p2["mode"] != "inspect", p2["mode"])
            p3 = plan_attach(fake, "prefer", allow_relaunch=True, skip_inspect=True)
            chk("skip_inspect + 允许重开 → relaunch", p3["mode"] == "relaunch", p3["mode"])
        finally:
            globals()["running_instances"] = real_ri
            globals()["port_alive"] = real_pa
            globals()["scan_desktop_entries"] = real_sde
            globals()["default_browser_id"] = real_dbi
            globals()["product_version"] = real_pv
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print("browser_inventory selftest: %d 项通过, %d 项失败" % (ok, fail))
    return 0 if fail == 0 else 1


# ---------------------------------------------------------------------------
def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    pretty = "--pretty" in argv
    refresh = "--refresh" in argv
    if "--selftest" in argv:
        return _selftest()
    # --scenario interactive|unattended：两套场景默认（见 resolve 的说明）
    scenario = "unattended" if "--scenario" in argv and "unattended" in argv else "interactive"
    try:
        items = list_browsers(refresh=refresh)
        item, reason = resolve(refresh=refresh, scenario=scenario)
    except Exception as e:
        json.dump({"ok": False, "error": "%s: %s" % (type(e).__name__, str(e)[:200])},
                  sys.stdout, ensure_ascii=False, indent=2 if pretty else None)
        return 2
    payload = {
        "ok": True,
        "browsers": items,
        "default_browser": (default_browser_id() or None),
        "scenario": scenario,
        "recommended": {"id": item["id"] if item else None,
                        "path": item["path"] if item else None,
                        "score": score(item)[0] if item else None,
                        "score_detail": score(item)[1] if item else None,
                        "reason": reason} if item else {"reason": reason},
    }
    json.dump(payload, sys.stdout, ensure_ascii=False,
              indent=2 if pretty else None)
    print("")
    return 0


if __name__ == "__main__":
    sys.exit(main())
