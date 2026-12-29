"""Universal background CDP adapter (Doubao & Muse) using Python stdlib pipes."""

import argparse
import base64
import ctypes
import json
import os
from pathlib import Path
import queue
import re
import shutil
import socket
import struct
import subprocess
import sys
import threading
import time

TARGETS = {
    "doubao": {
        "url": "https://www.doubao.com/chat/",
        "host": "doubao.com",
        "label": "豆包",
    },
    "muse": {
        "url": "https://muse.ai/",
        "host": "muse.ai",
        "label": "Muse",
    },
    "chatexcel": {
        "url": "https://www.chatexcel.com/",
        "host": "chatexcel.com",
        "label": "元空ChatExcel",
    },
}


_TARGET_LOCKS = {k: threading.Lock() for k in ("doubao", "muse", "chatexcel")}


def _target_lock(target):
    return _TARGET_LOCKS.setdefault(target, threading.Lock())


def _is_profile_locked(profile_dir):
    lf = Path(profile_dir) / "lockfile"
    if not lf.exists():
        return False
    if os.name == "nt":
        try:
            with open(lf, "r+b"):
                pass
            return False
        except PermissionError:
            return True
        except OSError:
            return False
    return False


def _active_profile_devtools(profile_dir):
    dt = Path(profile_dir) / "DevToolsActivePort"
    if not dt.is_file():
        return None
    try:
        lines = dt.read_text(encoding="utf-8", errors="ignore").splitlines()
        if len(lines) < 2:
            return None
        port = int(lines[0].strip())
        ws_path = lines[1].strip()
        if not (1 <= port <= 65535 and ws_path.startswith("/")):
            return None
        with socket.create_connection(("127.0.0.1", port), timeout=0.8):
            pass
        return {"port": port, "ws_path": ws_path}
    except (OSError, ValueError):
        return None


def _apply_stealth(cdp_client, session_id):
    try:
        ver = cdp_client.call("Browser.getVersion", timeout=5)
        raw_ua = (ver.get("userAgent") or "").replace("HeadlessChrome/", "Chrome/")
        if raw_ua:
            m = re.search(r"Chrome/(\d+)", raw_ua)
            major = m.group(1) if m else "135"
            fv = re.search(r"Chrome/([\d.]+)", raw_ua)
            full_v = fv.group(1) if fv else f"{major}.0.0.0"
            cdp_client.call(
                "Emulation.setUserAgentOverride",
                {
                    "userAgent": raw_ua,
                    "acceptLanguage": "zh-CN,zh;q=0.9,en;q=0.8",
                    "platform": "Windows" if os.name == "nt" else "MacIntel",
                    "userAgentMetadata": {
                        "brands": [
                            {"brand": "Not=A?Brand", "version": "24"},
                            {"brand": "Chromium", "version": major},
                            {"brand": "Google Chrome", "version": major},
                        ],
                        "fullVersionList": [
                            {"brand": "Not=A?Brand", "version": "24.0.0.0"},
                            {"brand": "Chromium", "version": full_v},
                            {"brand": "Google Chrome", "version": full_v},
                        ],
                        "fullVersion": full_v,
                        "platform": "Windows" if os.name == "nt" else "macOS",
                        "platformVersion": "15.0.0",
                        "architecture": "x86",
                        "model": "",
                        "mobile": False,
                    },
                },
                session_id=session_id,
                timeout=5,
            )
    except Exception:
        pass
    try:
        cdp_client.call(
            "Page.addScriptToEvaluateOnNewDocument",
            {
                "source": (
                    "Object.defineProperty(navigator, 'webdriver', {get: () => undefined});"
                    "if (!window.chrome) { window.chrome = { runtime: {} }; }"
                )
            },
            session_id=session_id,
            timeout=5,
        )
    except Exception:
        pass


def default_profile_dir(target):
    base = Path(os.getenv("AGENTCREW_CDP_HOME") or (Path.home() / ".agentcrew/cdp"))
    return (base / target).resolve()


def _windows_default_browser():
    if os.name != "nt":
        return None
    try:
        import winreg

        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\Shell\Associations\UrlAssociations\https\UserChoice",
        ) as k:
            prog_id = winreg.QueryValueEx(k, "ProgId")[0]
        with winreg.OpenKey(
            winreg.HKEY_CLASSES_ROOT, rf"{prog_id}\shell\open\command"
        ) as k:
            cmd = winreg.QueryValueEx(k, "")[0]
        m = re.search(r'"([^"]+\.exe)"|(\S+\.exe)', cmd, re.I)
        if m:
            p = Path(m.group(1) or m.group(2))
            if p.is_file() and p.name.lower() in (
                "chrome.exe",
                "msedge.exe",
                "brave.exe",
                "chromium.exe",
            ):
                return str(p)
    except OSError:
        return None
    return None


def find_browser():
    override = os.getenv("AGENTCREW_CDP_BROWSER")
    if override:
        p = Path(override)
        if p.is_absolute() and p.is_file():
            return str(p)
        raise ValueError("Invalid AGENTCREW_CDP_BROWSER path")
    candidates = []
    default_win = _windows_default_browser()
    if default_win:
        candidates.append(Path(default_win))
    if os.name == "nt":
        for env in ("LOCALAPPDATA", "ProgramFiles", "ProgramFiles(x86)"):
            base = os.getenv(env)
            if base:
                candidates.extend(
                    [
                        Path(base) / "Google/Chrome/Application/chrome.exe",
                        Path(base) / "Microsoft/Edge/Application/msedge.exe",
                    ]
                )
    elif sys.platform == "darwin":
        candidates.extend(
            [
                Path("/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"),
                Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
            ]
        )
    for name in ("msedge", "microsoft-edge", "google-chrome", "chromium", "chrome"):
        hit = shutil.which(name)
        if hit:
            candidates.append(Path(hit))
    for c in candidates:
        if c.is_file():
            return str(c)
    return None


def active_devtools_paths():
    paths = []
    if os.name == "nt":
        local = Path(os.getenv("LOCALAPPDATA") or (Path.home() / "AppData/Local"))
        default_exe = (_windows_default_browser() or "").lower()
        ordered = [
            ("chrome", local / "Google/Chrome/User Data/DevToolsActivePort"),
            ("edge", local / "Microsoft/Edge/User Data/DevToolsActivePort"),
            ("brave", local / "BraveSoftware/Brave-Browser/User Data/DevToolsActivePort"),
        ]
        if "msedge.exe" in default_exe:
            ordered = [ordered[1], ordered[0], ordered[2]]
        elif "brave.exe" in default_exe:
            ordered = [ordered[2], ordered[0], ordered[1]]
        paths.extend(ordered)
    elif sys.platform == "darwin":
        app_sup = Path.home() / "Library/Application Support"
        paths.extend(
            [
                ("chrome", app_sup / "Google/Chrome/DevToolsActivePort"),
                ("edge", app_sup / "Microsoft Edge/DevToolsActivePort"),
            ]
        )
    else:
        cfg = Path.home() / ".config"
        paths.extend(
            [
                ("chrome", cfg / "google-chrome/DevToolsActivePort"),
                ("chromium", cfg / "chromium/DevToolsActivePort"),
                ("edge", cfg / "microsoft-edge/DevToolsActivePort"),
            ]
        )
    return paths


def find_active_devtools():
    for name, dtp in active_devtools_paths():
        if not dtp.is_file():
            continue
        try:
            lines = dtp.read_text(encoding="utf-8", errors="ignore").splitlines()
            if len(lines) < 2:
                continue
            port = int(lines[0].strip())
            ws_path = lines[1].strip()
            if not (1 <= port <= 65535 and ws_path.startswith("/")):
                continue
            with socket.create_connection(("127.0.0.1", port), timeout=1.0):
                pass
            return {"browser": name, "port": port, "ws_path": ws_path}
        except (OSError, ValueError):
            continue
    return None


class WebSocketCDP:
    """Zero-dependency RFC 6455 WebSocket client for Chrome/Edge DevToolsActivePort."""

    def __init__(self, port, ws_path):
        self.port = int(port)
        self.ws_path = str(ws_path)
        self._sock = None
        self._id = 0
        self._inbox = queue.Queue()
        self._closed = False
        self._lock = threading.Lock()

    def __enter__(self):
        s = socket.create_connection(("127.0.0.1", self.port), timeout=5)
        key = base64.b64encode(os.urandom(16)).decode("ascii")
        req = (
            f"GET {self.ws_path} HTTP/1.1\r\n"
            f"Host: 127.0.0.1:{self.port}\r\n"
            f"Upgrade: websocket\r\n"
            f"Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            f"Sec-WebSocket-Version: 13\r\n\r\n"
        )
        s.sendall(req.encode("ascii"))
        resp = b""
        while b"\r\n\r\n" not in resp:
            chunk = s.recv(4096)
            if not chunk:
                s.close()
                raise OSError("Browser DevTools handshake closed")
            resp += chunk
        if b" 101 " not in resp.split(b"\r\n", 1)[0]:
            s.close()
            raise OSError("Browser DevTools refused WebSocket upgrade")
        s.settimeout(None)
        self._sock = s
        threading.Thread(target=self._reader, daemon=True).start()
        return self

    def __exit__(self, *exc):
        self.close()

    def _send_frame(self, opcode, data):
        mask = os.urandom(4)
        hdr = bytearray([0x80 | opcode])
        n = len(data)
        if n < 126:
            hdr.append(0x80 | n)
        elif n < 65536:
            hdr.extend([0x80 | 126, (n >> 8) & 255, n & 255])
        else:
            hdr.extend([0x80 | 127, *struct.pack("!Q", n)])
        hdr.extend(mask)
        masked = bytes(b ^ mask[i & 3] for i, b in enumerate(data))
        with self._lock:
            self._sock.sendall(bytes(hdr) + masked)

    def _recv_exact(self, k):
        out = bytearray()
        while len(out) < k:
            chunk = self._sock.recv(k - len(out))
            if not chunk:
                raise EOFError("WebSocket closed")
            out.extend(chunk)
        return bytes(out)

    def _reader(self):
        frag = bytearray()
        try:
            while not self._closed:
                b1, b2 = self._recv_exact(2)
                fin = bool(b1 & 0x80)
                op = b1 & 0x0F
                n = b2 & 0x7F
                if n == 126:
                    n = struct.unpack("!H", self._recv_exact(2))[0]
                elif n == 127:
                    n = struct.unpack("!Q", self._recv_exact(8))[0]
                mask = self._recv_exact(4) if (b2 & 0x80) else None
                payload = self._recv_exact(n) if n else b""
                if mask:
                    payload = bytes(b ^ mask[i & 3] for i, b in enumerate(payload))
                if op == 8:
                    break
                if op == 9:
                    self._send_frame(10, payload)
                    continue
                if op == 10:
                    continue
                frag.extend(payload)
                if fin:
                    raw = bytes(frag)
                    frag.clear()
                    if raw:
                        try:
                            self._inbox.put(json.loads(raw.decode("utf-8", "replace")))
                        except ValueError:
                            pass
        except OSError:
            pass
        except EOFError:
            pass
        finally:
            self._inbox.put(None)

    def call(self, method, params=None, session_id=None, timeout=15):
        self._id += 1
        req_id = self._id
        payload = {"id": req_id, "method": method, "params": params or {}}
        if session_id:
            payload["sessionId"] = session_id
        self._send_frame(1, json.dumps(payload, ensure_ascii=False).encode("utf-8"))
        deadline = time.monotonic() + timeout
        while True:
            rem = deadline - time.monotonic()
            if rem <= 0:
                raise TimeoutError(f"CDP timeout waiting for {method}")
            try:
                msg = self._inbox.get(timeout=min(rem, 1.0))
            except queue.Empty:
                continue
            if msg is None:
                raise ValueError(f"Browser DevTools disconnected during {method}")
            if msg.get("id") == req_id:
                if "error" in msg:
                    raise ValueError(f"CDP {method} error: {msg['error'].get('message')}")
                return msg.get("result", {})

    def eval_js(self, session_id, expression, timeout=15):
        res = self.call(
            "Runtime.evaluate",
            {"expression": expression, "returnByValue": True, "awaitPromise": True},
            session_id=session_id,
            timeout=timeout,
        )
        if res.get("exceptionDetails"):
            raise ValueError("CDP JS evaluation error")
        return res.get("result", {}).get("value")

    def close(self):
        if self._closed:
            return
        self._closed = True
        if self._sock is not None:
            try:
                self._sock.close()
            except OSError:
                pass


class PipeCDP:
    """Zero-port Chromium DevTools transport over OS anonymous pipes (FD 3 & FD 4)."""

    def __init__(self, exe, args):
        self.exe = str(exe)
        self.args = list(args)
        self._id = 0
        self._inbox = queue.Queue()
        self._closed = False
        self._proc = None
        self._win_pi = None
        self._fd_w = None
        self._fd_r = None

    def __enter__(self):
        if os.name == "nt":
            self._start_windows()
        else:
            self._start_posix()
        threading.Thread(target=self._reader, daemon=True).start()
        return self

    def __exit__(self, *exc):
        self.close()

    def _start_windows(self):
        import ctypes.wintypes as wt
        import msvcrt
        import struct

        k32 = ctypes.WinDLL("kernel32", use_last_error=True)

        class SA(ctypes.Structure):
            _fields_ = [
                ("nLength", wt.DWORD),
                ("lpSecurityDescriptor", wt.LPVOID),
                ("bInheritHandle", wt.BOOL),
            ]

        class SI(ctypes.Structure):
            _fields_ = [
                ("cb", wt.DWORD),
                ("lpReserved", wt.LPWSTR),
                ("lpDesktop", wt.LPWSTR),
                ("lpTitle", wt.LPWSTR),
                ("dwX", wt.DWORD),
                ("dwY", wt.DWORD),
                ("dwXSize", wt.DWORD),
                ("dwYSize", wt.DWORD),
                ("dwXCountChars", wt.DWORD),
                ("dwYCountChars", wt.DWORD),
                ("dwFillAttribute", wt.DWORD),
                ("dwFlags", wt.DWORD),
                ("wShowWindow", wt.WORD),
                ("cbReserved2", wt.WORD),
                ("lpReserved2", ctypes.POINTER(ctypes.c_byte)),
                ("hStdInput", wt.HANDLE),
                ("hStdOutput", wt.HANDLE),
                ("hStdError", wt.HANDLE),
            ]

        class PI(ctypes.Structure):
            _fields_ = [
                ("hProcess", wt.HANDLE),
                ("hThread", wt.HANDLE),
                ("dwProcessId", wt.DWORD),
                ("dwThreadId", wt.DWORD),
            ]

        sa = SA(ctypes.sizeof(SA), None, True)
        r_in, w_in, r_out, w_out = wt.HANDLE(), wt.HANDLE(), wt.HANDLE(), wt.HANDLE()
        if not k32.CreatePipe(ctypes.byref(r_in), ctypes.byref(w_in), ctypes.byref(sa), 0):
            raise OSError("CreatePipe stdin failed")
        if not k32.CreatePipe(ctypes.byref(r_out), ctypes.byref(w_out), ctypes.byref(sa), 0):
            raise OSError("CreatePipe stdout failed")
        k32.SetHandleInformation(w_in, 1, 0)
        k32.SetHandleInformation(r_out, 1, 0)
        nul = os.open(os.devnull, os.O_RDWR)
        nh = msvcrt.get_osfhandle(nul)
        ptr_fmt = "Q" if ctypes.sizeof( ctypes.c_void_p ) == 8 else "I"
        buf = struct.pack(
            f"<i5B5{ptr_fmt}",
            5,
            0x41,
            0x41,
            0x41,
            0x09,
            0x09,
            nh,
            nh,
            nh,
            r_in.value,
            w_out.value,
        )
        cbuf = (ctypes.c_byte * len(buf)).from_buffer_copy(buf)
        si = SI(
            cb=ctypes.sizeof(SI),
            dwFlags=0x0101,
            wShowWindow=0,
            cbReserved2=len(buf),
            lpReserved2=ctypes.cast(cbuf, ctypes.POINTER(ctypes.c_byte)),
            hStdInput=nh,
            hStdOutput=nh,
            hStdError=nh,
        )
        pi = PI()
        cmdline = subprocess.list2cmdline([self.exe, *self.args])
        ok = k32.CreateProcessW(
            None,
            ctypes.create_unicode_buffer(cmdline),
            None,
            None,
            True,
            0x08000000,
            None,
            None,
            ctypes.byref(si),
            ctypes.byref(pi),
        )
        k32.CloseHandle(r_in)
        k32.CloseHandle(w_out)
        os.close(nul)
        if not ok:
            k32.CloseHandle(w_in)
            k32.CloseHandle(r_out)
            raise OSError(f"Failed to start CDP host ({ctypes.get_last_error()})")
        self._k32 = k32
        self._win_pi = pi
        self._fd_w = msvcrt.open_osfhandle(w_in.value, os.O_WRONLY)
        self._fd_r = msvcrt.open_osfhandle(r_out.value, os.O_RDONLY)

    def _start_posix(self):
        r_in, w_in = os.pipe()
        r_out, w_out = os.pipe()

        def setup():
            os.dup2(r_in, 3)
            os.dup2(w_out, 4)

        self._proc = subprocess.Popen(
            [self.exe, *self.args],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            pass_fds=(3, 4),
            preexec_fn=setup,
            start_new_session=True,
        )
        os.close(r_in)
        os.close(w_out)
        self._fd_w = w_in
        self._fd_r = r_out

    def _reader(self):
        buf = bytearray()
        try:
            while not self._closed:
                chunk = os.read(self._fd_r, 8192)
                if not chunk:
                    break
                buf.extend(chunk)
                while True:
                    idx = buf.find(b"\x00")
                    if idx < 0:
                        break
                    raw = bytes(buf[:idx])
                    del buf[: idx + 1]
                    if raw:
                        try:
                            self._inbox.put(json.loads(raw.decode("utf-8", "replace")))
                        except ValueError:
                            pass
        except OSError:
            pass
        finally:
            self._inbox.put(None)

    def call(self, method, params=None, session_id=None, timeout=15):
        self._id += 1
        req_id = self._id
        payload = {"id": req_id, "method": method, "params": params or {}}
        if session_id:
            payload["sessionId"] = session_id
        os.write(self._fd_w, json.dumps(payload, ensure_ascii=False).encode("utf-8") + b"\x00")
        deadline = time.monotonic() + timeout
        while True:
            rem = deadline - time.monotonic()
            if rem <= 0:
                raise TimeoutError(f"CDP timeout waiting for {method}")
            try:
                msg = self._inbox.get(timeout=min(rem, 1.0))
            except queue.Empty:
                continue
            if msg is None:
                raise ValueError(f"CDP pipe closed during {method}. Close other windows using this CDP profile.")
            if msg.get("id") == req_id:
                if "error" in msg:
                    raise ValueError(f"CDP {method} error: {msg['error'].get('message')}")
                return msg.get("result", {})

    def eval_js(self, session_id, expression, timeout=15):
        res = self.call(
            "Runtime.evaluate",
            {"expression": expression, "returnByValue": True, "awaitPromise": True},
            session_id=session_id,
            timeout=timeout,
        )
        if res.get("exceptionDetails"):
            raise ValueError("CDP JS evaluation error")
        return res.get("result", {}).get("value")

    def close(self):
        if self._closed:
            return
        if self._fd_w is not None:
            try:
                os.write(
                    self._fd_w,
                    b'{"id":999999,"method":"Browser.close","params":{}}\x00',
                )
            except OSError:
                pass
        self._closed = True
        for fd in (self._fd_w, self._fd_r):
            if fd is not None:
                try:
                    os.close(fd)
                except OSError:
                    pass
        if self._win_pi is not None:
            rc = self._k32.WaitForSingleObject(self._win_pi.hProcess, 3500)
            if rc != 0:
                killer = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32/taskkill.exe"
                subprocess.run(
                    [str(killer), "/PID", str(self._win_pi.dwProcessId), "/T", "/F"],
                    capture_output=True,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                self._k32.WaitForSingleObject(self._win_pi.hProcess, 1500)
            self._k32.CloseHandle(self._win_pi.hProcess)
            self._k32.CloseHandle(self._win_pi.hThread)
        elif self._proc is not None and self._proc.poll() is None:
            self._proc.terminate()
            try:
                self._proc.wait(3)
            except subprocess.TimeoutExpired:
                self._proc.kill()


PROBE_JS = r"""(() => {
  const vis = el => {
    if (!el) return false;
    const r = el.getBoundingClientRect();
    const s = getComputedStyle(el);
    return r.width > 40 && r.height > 14 && s.visibility !== 'hidden' && s.display !== 'none';
  };
  const hasPwd = [...document.querySelectorAll('input[type="password"]')].some(vis);
  const candidates = [...document.querySelectorAll('[data-testid="chat_input_input"] textarea, [data-testid="chat_input_input"] [contenteditable="true"], textarea, [contenteditable="true"], div[role="textbox"]')].filter(vis);
  const body = (document.body && document.body.innerText) || '';
  const hasAvatar = !!document.querySelector('[data-testid="chat_header_avatar_button"]');
  const hasLoginBtn = [...document.querySelectorAll('button, a')].some(e => /^(登录|立即登录|Sign in|Log in)$/.test((e.innerText || '').trim()));
  const guestBlocked = location.hostname.includes('doubao.com') && hasLoginBtn && !hasAvatar;
  const gate = (!candidates.length && /登录|Sign in|Log in|Continue with|扫码登录|手机号登录/i.test(body)) || guestBlocked;
  return {
    url: location.href,
    ready: candidates.length > 0 && !hasPwd && !guestBlocked,
    loginRequired: hasPwd || gate,
    textLen: body.length
  };
})()"""

PREPARE_COMPOSER_JS = r"""(() => {
  const vis = el => {
    if (!el) return false;
    const r = el.getBoundingClientRect();
    const s = getComputedStyle(el);
    return r.width > 40 && r.height > 14 && s.visibility !== 'hidden' && s.display !== 'none';
  };
  const el = [...document.querySelectorAll('[data-testid="chat_input_input"] textarea, [data-testid="chat_input_input"] [contenteditable="true"], textarea, [contenteditable="true"], div[role="textbox"]')].find(vis);
  if (!el) return { ok: false };
  const recvNodes = document.querySelectorAll('[data-testid="receive_message"], [data-message-author-role="assistant"], .hatch-chat-groupable-bubble .prose');
  const fallbackNodes = document.querySelectorAll('[data-testid*="message"]:not([data-testid*="send"]), [class*="message-content"], [class*="markdown"], article');
  const baseline = (document.body && document.body.innerText) || '';
  window.__acPreviousReplies = new Set([...recvNodes].map(n=>(n.innerText||'').trim()));
  el.focus();
  if (el.tagName === 'TEXTAREA' || el.tagName === 'INPUT') {
    const desc = Object.getOwnPropertyDescriptor(Object.getPrototypeOf(el), 'value');
    if (desc && desc.set) desc.set.call(el, ''); else el.value = '';
    el.dispatchEvent(new Event('input', { bubbles: true }));
  } else {
    document.execCommand('selectAll', false, null);
    document.execCommand('delete', false, null);
  }
  return { ok: true, recvCount: recvNodes.length, msgCount: fallbackNodes.length, baseline: baseline };
})()"""

CLICK_SEND_JS = r"""(() => {
  const vis = el => {
    if (!el) return false;
    const r = el.getBoundingClientRect();
    return r.width > 8 && r.height > 8 && !el.disabled;
  };
  const direct = document.querySelector('#flow-end-msg-send, [data-testid="chat_input_send_button"]');
  if (direct && vis(direct)) { direct.click(); return 'clicked'; }
  const btns = [...document.querySelectorAll('button, [role="button"]')].filter(vis);
  const b = btns.find(x => {
    const label = [x.getAttribute('aria-label'), x.getAttribute('title'), x.getAttribute('data-testid'), x.innerText].join(' ');
    return /发送|提交|send|submit/i.test(label) && !/停止|取消|stop|cancel|break/i.test(label);
  });
  if (b) { b.click(); return 'clicked'; }
  return '';
})()"""

POLL_REPLY_JS = r"""((promptHead, prevRecv, prevFallback) => {
  const vis = el => {
    if (!el) return false;
    const r = el.getBoundingClientRect();
    return r.width > 6 && r.height > 6;
  };
  const loggedOut = location.href.includes('from_logout=1') ||
    (location.hostname.includes('doubao.com') && !!document.querySelector('[data-testid="to_login_button"]') && !document.querySelector('[data-testid="chat_header_avatar_button"]'));
  const busy = [...document.querySelectorAll('button, [role="button"], [data-testid*="break"], [data-testid*="stop"]')].filter(vis).some(x => {
    const label = [x.getAttribute('aria-label'), x.getAttribute('title'), x.getAttribute('data-testid'), x.innerText].join(' ');
    return /停止生成|停止回答|停止|stop generating|^stop$|break_button/i.test(label.trim());
  });
  const body = (document.body && document.body.innerText) || '';
  const uiNoise = /^(展开全部|收起|复制|重新生成|点赞|踩|分享)$/;
  const recvNodes = [...document.querySelectorAll('[data-testid="receive_message"], [data-message-author-role="assistant"], .hatch-chat-groupable-bubble .prose')];
  let latestNode = '';
  if (recvNodes.length > prevRecv) {
    for (let i = recvNodes.length - 1; i >= prevRecv; i--) {
      const inner = recvNodes[i].querySelector && recvNodes[i].querySelector('[data-testid="message_text_content"], .flow-markdown-body, .markdown, [class*="markdown"]');
      const t = ((inner || recvNodes[i]).innerText || '').trim();
      if (t && !uiNoise.test(t) && (!promptHead || !t.includes(promptHead))) { latestNode = t; break; }
    }
  } else {
    const nodes = [...document.querySelectorAll('[data-testid*="message"]:not([data-testid*="send"]), .flow-markdown-body, [class*="message-content"], [class*="markdown"], article')];
    if (nodes.length > prevFallback) {
      for (let i = nodes.length - 1; i >= prevFallback; i--) {
        if (nodes[i].closest && nodes[i].closest('[data-testid="send_message"]')) continue;
        const t = (nodes[i].innerText || '').trim();
        if (t && !uiNoise.test(t) && (!promptHead || !t.includes(promptHead))) { latestNode = t; break; }
      }
    }
  }
  if (location.hostname === 'muse.ai' || location.hostname.endsWith('.muse.ai')) {
    // Muse can recycle existing bubble elements, so a count alone misses replies.
    const previous = window.__acPreviousReplies;
    const tail = recvNodes.at(-1);
    const text = (tail?.innerText || '').trim();
    if (previous && text && !previous.has(text) && !text.includes(promptHead) && !uiNoise.test(text))
      latestNode = text;
    else if (!tail || recvNodes.length <= prevRecv) latestNode = '';
  }
  return { busy, loggedOut, body, nodeText: latestNode, nodeCount: recvNodes.length, hasReceive: recvNodes.length > prevRecv };
})"""


def extract_clean_reply(prompt, baseline, body, node_text=""):
    if node_text and node_text.strip():
        candidate = node_text.strip()
    else:
        head = prompt.strip()[:28]
        idx = body.rfind(head) if head else -1
        if idx >= 0:
            after = idx + len(prompt.strip())
            candidate = body[after:].strip() if after <= len(body) else body[idx + len(head) :].strip()
        elif len(body) > len(baseline):
            candidate = body[len(baseline) :].strip()
        else:
            candidate = ""
    lines = [
        ln
        for i, ln in enumerate(candidate.splitlines())
        if not (i == 0 and re.fullmatch(r"(今天|昨天|\d{1,2}:\d{2})", ln.strip()))
    ]
    reply = "\n".join(lines).strip()
    for cut in ("\n免费", "\n豆包是什么？", "\n更多技能", "\n内容由 AI 生成"):
        pos = reply.find(cut)
        if pos > 0:
            reply = reply[:pos].strip()
    return reply


def build_browser_args(exe, profile_dir, url, headless=True):
    is_desktop_shell = Path(exe).name.lower() in ("doubao.exe",)
    args = [
        f"--user-data-dir={profile_dir}",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-background-timer-throttling",
        "--disable-renderer-backgrounding",
        "--disable-blink-features=AutomationControlled",
    ]
    if headless and not is_desktop_shell:
        args.extend(["--headless=new", "--disable-gpu", "--window-size=1280,900"])
    args.extend(["--remote-debugging-pipe", url])
    return args


def browser_for_profile(profile_dir=None, browser_exe=None):
    if browser_exe and Path(browser_exe).is_file():
        return str(Path(browser_exe).resolve())
    if profile_dir:
        pin = Path(profile_dir) / ".agentcrew_browser"
        if pin.is_file():
            saved = pin.read_text(encoding="utf-8", errors="ignore").strip()
            if saved and Path(saved).is_file():
                return saved
    return find_browser()


def check_bound(target, profile_dir=None, browser_exe=None):
    with _target_lock(target):
        profile = Path(profile_dir) if profile_dir else default_profile_dir(target)
        profile.mkdir(parents=True, exist_ok=True, mode=0o700)
        marker = profile / ".agentcrew_bound"
        exe = browser_for_profile(profile, browser_exe)
        if not exe:
            return False
        meta = TARGETS[target]
        try:
            transport, is_attached = _open_cdp_session(exe, profile, meta["url"])
        except Exception:
            return False
        created_tid = None
        try:
            with transport as pipe:
                session_id = None
                if is_attached:
                    targets = pipe.call("Target.getTargets", timeout=6).get("targetInfos", [])
                    existing = next(
                        (
                            t
                            for t in targets
                            if t.get("type") == "page" and meta["host"] in (t.get("url") or "")
                        ),
                        None,
                    )
                    if existing:
                        session_id = pipe.call(
                            "Target.attachToTarget",
                            {"targetId": existing["targetId"], "flatten": True},
                            timeout=6,
                        ).get("sessionId")
                    else:
                        created_tid = pipe.call(
                            "Target.createTarget",
                            {"url": meta["url"], "background": True},
                            timeout=6,
                        )["targetId"]
                        session_id = pipe.call(
                            "Target.attachToTarget",
                            {"targetId": created_tid, "flatten": True},
                            timeout=6,
                        ).get("sessionId")
                else:
                    if not profile.is_dir():
                        return False
                    for _ in range(15):
                        targets = pipe.call("Target.getTargets", timeout=6).get("targetInfos", [])
                        page = next((t for t in targets if t.get("type") == "page"), None)
                        if page:
                            session_id = pipe.call(
                                "Target.attachToTarget",
                                {"targetId": page["targetId"], "flatten": True},
                                timeout=6,
                            ).get("sessionId")
                            break
                        time.sleep(0.3)
                if not session_id:
                    return False
                try:
                    pipe.call("Page.enable", session_id=session_id, timeout=6)
                    pipe.call("Runtime.enable", session_id=session_id, timeout=6)
                    if not is_attached:
                        _apply_stealth(pipe, session_id)
                        pipe.call("Page.navigate", {"url": meta["url"]}, session_id=session_id, timeout=10)
                    try:
                        pipe.call(
                            "Emulation.setFocusEmulationEnabled",
                            {"enabled": True},
                            session_id=session_id,
                            timeout=3,
                        )
                    except Exception:
                        pass
                    for attempt in range(14):
                        st = pipe.eval_js(session_id, PROBE_JS, timeout=6) or {}
                        if st.get("ready"):
                            marker.write_text(str(int(time.time())), encoding="utf-8")
                            return True
                        if st.get("loginRequired") and attempt >= 7:
                            marker.unlink(missing_ok=True)
                            return False
                        time.sleep(0.6)
                finally:
                    if is_attached and created_tid:
                        try:
                            pipe.call("Target.closeTarget", {"targetId": created_tid}, timeout=3)
                        except Exception:
                            pass
        except Exception:
            return False
        return False


def open_login_window(target, profile_dir, browser_exe=None):
    if target not in TARGETS:
        raise ValueError(f"Unsupported CDP target: {target}")
    exe = browser_for_profile(profile_dir, browser_exe)
    if not exe:
        raise ValueError("未检测到 Chrome 或 Edge 浏览器，可通过 AGENTCREW_CDP_BROWSER 指定")
    profile = Path(profile_dir).resolve()
    profile.mkdir(parents=True, exist_ok=True, mode=0o700)
    (profile / ".agentcrew_browser").write_text(str(exe), encoding="utf-8")
    url = TARGETS[target]["url"]
    label = TARGETS[target]["label"]
    active = _active_profile_devtools(profile)
    if active:
        return {
            "target": target,
            "label": label,
            "url": url,
            "profile": str(profile),
            "browser": exe,
            "pid": 0,
            "reused": True,
            "hint": f"独立{label}窗口已打开，直接在该窗口内登录即可（支持不关窗直接复用，关窗后自动切换纯后台）。",
        }
    proc = subprocess.Popen(
        [
            exe,
            f"--user-data-dir={profile}",
            "--no-first-run",
            "--no-default-browser-check",
            "--remote-debugging-port=0",
            f"--app={url}",
        ],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=os.name != "nt",
    )

    def _watch_and_verify():
        try:
            proc.wait()
            time.sleep(1.5)
            check_bound(target, profile, exe)
        except Exception:
            pass

    threading.Thread(target=_watch_and_verify, daemon=__name__ != "__main__" and "cdp-login" not in sys.argv).start()
    return {
        "target": target,
        "label": label,
        "url": url,
        "profile": str(profile),
        "browser": exe,
        "pid": proc.pid,
        "hint": f"已用默认浏览器弹出独立{label}登录窗（支持开窗期间直接复用，关窗后自动切换无界面纯后台并持久保存登录态）。",
    }


def open_remote_debug_page(browser_exe=None):
    exe = browser_exe or find_browser()
    if not exe:
        raise ValueError("未检测到 Chrome 或 Edge 浏览器")
    scheme = "edge" if "msedge" in Path(exe).name.lower() else "chrome"
    url = f"{scheme}://inspect/#remote-debugging"
    proc = subprocess.Popen(
        [exe, url],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=os.name != "nt",
    )
    return {
        "url": url,
        "browser": exe,
        "pid": proc.pid,
        "hint": "请在打开的浏览器页面勾选「Allow remote debugging for this browser instance」，即可免重登直接复用你已登录的网页。",
    }


def _open_cdp_session(exe, profile, url):
    # 1. If the independent login window for this isolated profile is open, reuse it directly via WebSocket!
    active = _active_profile_devtools(profile)
    if active:
        return WebSocketCDP(active["port"], active["ws_path"]), True
    # 2. Avoid colliding with an exiting or non-debugging Chrome instance holding the profile lockfile.
    for _ in range(6):
        if not _is_profile_locked(profile):
            break
        time.sleep(0.4)
    if _is_profile_locked(profile):
        raise ValueError("独立登录窗口正在打开或关闭中，请先完成登录并关闭该小窗后再试")
    # 3. Start headless anonymous pipe at about:blank so stealth UA/Client-Hints apply BEFORE first navigation!
    args = build_browser_args(exe, profile, "about:blank", headless=True)
    if url == TARGETS["muse"]["url"]:
        args=[x for x in args if x!="--disable-blink-features=AutomationControlled"]
    return PipeCDP(exe, args), False


DOUBAO_CHALLENGE_JS = """[...document.querySelectorAll('iframe')].some(el =>
  el.src.startsWith('https://rmc.bytedance.com/') && el.offsetWidth > 80 &&
  el.offsetHeight > 60 && getComputedStyle(el).visibility !== 'hidden')"""


def wait_verification(client, sid, progress, sent=False):
    if not client.eval_js(sid, DOUBAO_CHALLENGE_JS):
        return False
    if progress:
        progress("请在豆包窗口完成安全验证")
    until = time.monotonic() + 180
    while time.monotonic() < until:
        time.sleep(1)
        if not client.eval_js(sid, DOUBAO_CHALLENGE_JS):
            if progress:
                progress("继续等待原消息回复" if sent else "验证已完成")
            return True
    raise TimeoutError("豆包安全验证超时，未重发" if sent else "豆包安全验证超时，未发送")


def doubao_session(exe, profile):
    # Keep security prompts visible in the dedicated, signed-in window.
    active = _active_profile_devtools(profile)
    if not active:
        open_login_window("doubao", profile, exe)
        for _ in range(40):
            time.sleep(0.25)
            active = _active_profile_devtools(profile)
            if active:
                break
    if not active:
        raise ValueError("豆包独立登录窗口未就绪，未发送")
    return WebSocketCDP(active["port"], active["ws_path"]), True


# Muse's public UI starts on its persistent main chat. The official side chat
# entry is a separate conversation (provider-wide memory still belongs to Muse).
# Never select an old thread, delete chat history or send an auxiliary prompt.
MUSE_SIDE_MENU_JS = r"""(() => {
 const visible=e=>e&&e.offsetWidth>4&&e.offsetHeight>4;
 const panel=document.querySelector('[data-testid="hatch-side-chats-panel-content"]');
 if (visible(panel))return true;
 const trigger=document.querySelector('button[data-testid="hatch-chat-switcher-trigger"]');
 if(!visible(trigger))return false;
 trigger.click(); return true;
})()"""
MUSE_NEW_SIDE_JS = r"""(() => {
 const panel=document.querySelector('[data-testid="hatch-side-chats-panel-content"]');
 if(!panel||panel.offsetWidth<4)return false;
 const hits=[...panel.querySelectorAll('button')].filter(e=>e.offsetWidth>4&&e.offsetHeight>4&&
    ['新旁聊','New side chat'].includes((e.getAttribute('aria-label')||e.innerText||'').trim()));
 if(hits.length!==1||hits[0].disabled)return false;
 hits[0].click(); return true;
})()"""
MUSE_EMPTY_SIDE_JS = r"""(() => {
 const vis=e=>e.offsetWidth>40&&e.offsetHeight>14;
 const editors=[...document.querySelectorAll('textarea,[contenteditable=true],div[role=textbox]')].filter(vis);
 const msgs=document.querySelectorAll('.hatch-chat-groupable-bubble,[data-message-author-role],[data-testid="send_message"],[data-testid="receive_message"]');
 return location.hostname==='muse.ai'&&location.pathname!=='/'&&editors.length===1&&
   !((editors[0].value||editors[0].innerText||'').trim())&&msgs.length===0;
})()"""

def open_muse_side_room(client,sid,deadline,progress=None):
    if progress:progress("创建独立 Muse 旁聊")
    if not client.eval_js(sid,MUSE_SIDE_MENU_JS):
        raise ValueError("Muse 无法打开官方旁聊入口，未发送")
    clicked=False
    for _ in range(15):
        if time.monotonic()>deadline:break
        # Click the uniquely labelled new side-chat button once, not a chat row.
        if client.eval_js(sid,MUSE_NEW_SIDE_JS):
            clicked=True;break
        time.sleep(.4)
    if not clicked:raise ValueError("Muse 新旁聊按钮未确认，未发送")
    stable=0
    for _ in range(18):
        if time.monotonic()>deadline:break
        if client.eval_js(sid,MUSE_EMPTY_SIDE_JS):
            stable+=1
            if stable>=2:return
        else:stable=0
        time.sleep(.6)
    raise ValueError("Muse 新旁聊未确认为空白独立会话，未发送")


# Exact current Muse UI: the composer has a "发送" button only after
# text entry. Scope it to the textarea's composer instead of searching all
# page buttons. Do not infer actual delivery from an input insertion.
MUSE_SEND_POINT_JS = r"""((text) => {
 const inputs=[...document.querySelectorAll('textarea')].filter(e=>e.offsetWidth>40&&e.offsetHeight>14);
 if(inputs.length!==1||inputs[0].value!==text)return null;
 let root=inputs[0];for(let i=0;i<4&&root.parentElement;i++)root=root.parentElement;
 const buttons=[...root.querySelectorAll('button')].filter(e=>!e.disabled&&e.offsetWidth>4&&e.offsetHeight>4&&
     ['发送','Send','Send message'].includes(e.getAttribute('aria-label')));
 if(buttons.length!==1)return null;
 const r=buttons[0].getBoundingClientRect();
 return {x:r.x+r.width/2,y:r.y+r.height/2};
})"""
MUSE_SUBMITTED_JS = r"""((text) => {
 if(location.hostname!=='muse.ai') return false;
 const groups=[...document.querySelectorAll('[data-message-author-role="user"],[data-testid="send_message"],.hatch-chat-groupable-bubble')];
 const same=node=>node&&(node.innerText||'').trim()===text.trim();
 return groups.some(g=>g.offsetWidth>0&&!g.closest('[data-message-author-role="assistant"]')&&
   !g.querySelector('.prose,[data-message-author-role="assistant"]')&&
   (same(g)||same(g.querySelector(':scope > p.whitespace-pre-wrap'))));
})"""

def submit_muse_side_room(client,sid,text,deadline,before_send=None):
    point=client.eval_js(sid,f"{MUSE_SEND_POINT_JS}({json.dumps(text,ensure_ascii=False)})")
    if not isinstance(point,dict) or not all(isinstance(point.get(k),(int,float)) and point[k]>=0 for k in ("x","y")):
        raise ValueError("Muse 原话或发送按钮未核实，未提交")
    if before_send is not None:before_send()
    # A single public UI click, no keyboard fallback or repeat.
    for event in ("mousePressed","mouseReleased"):
        client.call("Input.dispatchMouseEvent",{"type":event,"button":"left","clickCount":1,
            "x":point["x"],"y":point["y"]},session_id=sid)
    for _ in range(12):
        if client.eval_js(sid,f"{MUSE_SUBMITTED_JS}({json.dumps(text,ensure_ascii=False)})"):
            return
        if time.monotonic()>deadline:break
        time.sleep(.25 if _<4 else 1.1)
    raise TimeoutError("Muse 已尝试单次提交，但未确认用户消息进入旁聊，未重发")

def run_prompt(target, prompt, profile_dir, browser_exe=None, timeout=300, progress=None, fresh_room=False, before_send=None):
    if target not in TARGETS:
        raise ValueError(f"Unsupported CDP target: {target}")
    text = prompt or ""
    if not text.strip():
        raise ValueError("Empty CDP prompt")
    with _target_lock(target):
        profile = Path(profile_dir).resolve()
        profile.mkdir(parents=True, exist_ok=True, mode=0o700)
        exe = browser_for_profile(profile, browser_exe)
        if not exe:
            raise ValueError("No Chromium browser (Chrome/Edge) found for CDP")
        meta = TARGETS[target]
        if progress: progress("连接网页")
        deadline = time.monotonic() + max(30, timeout)

        transport, is_attached = (doubao_session(exe,profile) if target=="doubao" else _open_cdp_session(exe, profile, meta["url"]))
        created_tid = None
        with transport as cdp:
            session_id = None
            if is_attached:
                targets = cdp.call("Target.getTargets", timeout=8).get("targetInfos", [])
                existing = next(
                    (
                        t
                        for t in targets
                        if t.get("type") == "page" and meta["host"] in (t.get("url") or "")
                    ),
                    None,
                )
                if existing and not fresh_room:
                    session_id = cdp.call(
                        "Target.attachToTarget",
                        {"targetId": existing["targetId"], "flatten": True},
                    )["sessionId"]
                else:
                    created_tid = cdp.call(
                        "Target.createTarget", {"url": meta["url"], "background": True}
                    )["targetId"]
                    session_id = cdp.call(
                        "Target.attachToTarget",
                        {"targetId": created_tid, "flatten": True},
                    )["sessionId"]
            else:
                for _ in range(25):
                    targets = cdp.call("Target.getTargets").get("targetInfos", [])
                    page = next(
                        (
                            t
                            for t in targets
                            if t.get("type") == "page"
                            and t.get("url") != "devtools://devtools"
                        ),
                        None,
                    )
                    if page:
                        session_id = cdp.call(
                            "Target.attachToTarget",
                            {"targetId": page["targetId"], "flatten": True},
                        ).get("sessionId")
                        break
                    time.sleep(0.4)
                if not session_id:
                    tid = cdp.call("Target.createTarget", {"url": "about:blank"})["targetId"]
                    session_id = cdp.call(
                        "Target.attachToTarget", {"targetId": tid, "flatten": True}
                    )["sessionId"]

            try:
                cdp.call("Page.enable", session_id=session_id)
                cdp.call("Runtime.enable", session_id=session_id)
                if not is_attached:
                    if target!="muse":_apply_stealth(cdp, session_id)
                    cdp.call("Page.navigate", {"url": meta["url"]}, session_id=session_id)
                    time.sleep(1.5)
                try:
                    cdp.call(
                        "Emulation.setFocusEmulationEnabled",
                        {"enabled": True},
                        session_id=session_id,
                        timeout=3,
                    )
                except Exception:
                    pass

                if target == "doubao" and wait_verification(cdp,session_id,progress):
                    deadline = time.monotonic() + max(30,timeout)
                state = {}
                for _ in range(30):
                    if time.monotonic() > deadline:
                        raise TimeoutError("CDP page load timeout")
                    state = cdp.eval_js(session_id, PROBE_JS) or {}
                    if meta["host"] not in (state.get("url") or ""):
                        cdp.call("Page.navigate", {"url": meta["url"]}, session_id=session_id)
                        time.sleep(1.2)
                        continue
                    if state.get("ready"):
                        break
                    time.sleep(0.8)

                if not state.get("ready"):
                    (profile / ".agentcrew_bound").unlink(missing_ok=True)
                    if is_attached and created_tid:
                        cdp.call("Target.activateTarget", {"targetId": created_tid})
                        created_tid = None
                    if state.get("loginRequired"):
                        raise ValueError(
                            f"{meta['label']} 未登录或登录已失效，请完成登录后重试"
                        )
                    raise ValueError(
                        f"{meta['label']} 聊天输入框未就绪（可能登录已失效或网络受限）"
                    )
                (profile / ".agentcrew_bound").write_text(str(int(time.time())), encoding="utf-8")

                # Wait until the single-page app finishes mounting its editor.
                if target in ("doubao","muse"):
                    previous = None
                    for _ in range(8):
                        time.sleep(0.6)
                        probe = cdp.eval_js(session_id, PROBE_JS) or {}
                        signature = (probe.get("url"),probe.get("textLen"))
                        if probe.get("ready") and signature == previous:
                            break
                        previous = signature
                if fresh_room:
                    if target=="muse":
                        open_muse_side_room(cdp,session_id,deadline,progress)
                    else:
                        from urllib.parse import urlsplit
                        actual=urlsplit(str(probe.get("url") or ""));expected=urlsplit(meta["url"])
                        if (actual.scheme,actual.hostname,actual.path.rstrip("/"))!=(expected.scheme,expected.hostname,expected.path.rstrip("/")):
                            raise ValueError("网页未停留在新的群聊入口，未发送")
                    if cdp.eval_js(session_id,"""[...document.querySelectorAll(\'textarea,[contenteditable=true]\')].some(e=>e.offsetWidth>40&&(e.value||e.innerText||\'\').trim().length>0)"""):
                        raise ValueError("新群聊页面检测到草稿，未发送")
                if target == "doubao":
                    if wait_verification(cdp,session_id,progress):
                        deadline = time.monotonic() + max(30,timeout)
                    origin = cdp.eval_js(session_id, "location.hostname")
                    if origin not in ("doubao.com","www.doubao.com"):
                        raise ValueError("豆包独立登录窗口地址异常，未发送")
                    if cdp.eval_js(session_id, """[...document.querySelectorAll('textarea,[contenteditable=true]')].some(e=>e.offsetWidth>40&&(e.value||e.innerText||'').trim().length>0)"""):
                        raise ValueError("豆包独立登录窗口有草稿，未覆盖，请先处理草稿")
                if progress: progress("正在发送")
                prep = cdp.eval_js(session_id, PREPARE_COMPOSER_JS) or {}
                if not prep.get("ok"):
                    raise ValueError(f"{meta['label']} 输入框无法聚焦")

                if fresh_room and (int(prep.get("msgCount") or 0)>0 or int(prep.get("recvCount") or 0)>0):
                    raise ValueError("新群聊页面已有会话记录，未发送")
                safe_text = text
                cdp.call("Input.insertText", {"text": safe_text}, session_id=session_id)
                time.sleep(0.6)
                if target=="muse" and fresh_room:
                    submit_muse_side_room(cdp,session_id,safe_text,deadline,before_send)
                    sent=True
                else:
                    if before_send is not None:before_send()
                    sent=cdp.eval_js(session_id,CLICK_SEND_JS)
                if not sent:
                    for ev_type in ("keyDown", "keyUp"):
                        cdp.call(
                            "Input.dispatchKeyEvent",
                            {
                                "type": ev_type,
                                "key": "Enter",
                                "code": "Enter",
                                "text": "\r" if ev_type == "keyDown" else "",
                                "unmodifiedText": "\r" if ev_type == "keyDown" else "",
                                "windowsVirtualKeyCode": 13,
                                "nativeVirtualKeyCode": 13,
                            },
                            session_id=session_id,
                        )

                if progress: progress("等待网页回复")
                baseline = prep.get("baseline") or ""
                prev_recv = int(prep.get("recvCount") or 0)
                prev_count = int(prep.get("msgCount") or 0)
                head = json.dumps(safe_text[:28], ensure_ascii=False)
                last_reply = ""
                stable = 0
                while time.monotonic() < deadline:
                    time.sleep(1.2)
                    if target == "doubao" and wait_verification(cdp,session_id,progress,sent=True):
                        deadline = max(deadline, time.monotonic()+45)
                    polled = (
                        cdp.eval_js(
                            session_id,
                            f"{POLL_REPLY_JS}({head}, {prev_recv}, {prev_count})",
                        )
                        or {}
                    )
                    if polled.get("loggedOut"):
                        (profile / ".agentcrew_bound").unlink(missing_ok=True)
                        raise ValueError(
                            f"{meta['label']} 登录态已失效，请在弹出的独立登录窗重新登录一次"
                        )
                    node_text = (polled.get("nodeText") or "").strip()
                    if not node_text:
                        continue
                    reply = extract_clean_reply(
                        safe_text, baseline, polled.get("body") or "", node_text
                    )
                    if reply in ("展开全部", "收起", "复制"):
                        reply = ""
                    if reply and reply != last_reply:
                        if not last_reply and progress: progress("正在接收回复")
                        last_reply = reply
                        stable = 0
                        sys.stderr.write(f"progress:{len(reply)}\n")
                        sys.stderr.flush()
                    elif reply and not polled.get("busy"):
                        stable += 1
                        if stable >= 3:
                            return reply
                if last_reply and not polled.get("busy"):
                    return last_reply
                raise TimeoutError(f"{meta['label']} 未在超时时间内返回有效回复")
            finally:
                if is_attached and created_tid:
                    try:
                        cdp.call("Target.closeTarget", {"targetId": created_tid}, timeout=3)
                    except Exception:
                        pass


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--target", choices=tuple(TARGETS), required=True)
    p.add_argument("--profile", type=Path, required=True)
    p.add_argument("--browser")
    p.add_argument("--timeout", type=int, default=300)
    p.add_argument("--login", action="store_true")
    p.add_argument("--fresh-room",action="store_true")
    a = p.parse_args()
    if a.login:
        print(
            json.dumps(
                open_login_window(a.target, a.profile, a.browser),
                ensure_ascii=False,
            ),
            flush=True,
        )
        return
    prompt = sys.stdin.buffer.read().decode("utf-8", "replace")
    reply = run_prompt(
        a.target,
        prompt,
        a.profile,
        browser_exe=a.browser,
        timeout=a.timeout or 300,
        fresh_room=a.fresh_room,
    )
    print(json.dumps({"status": "ok", "response": reply}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        main()
    except Exception as exc:
        print(json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False), flush=True)
        sys.exit(2)
