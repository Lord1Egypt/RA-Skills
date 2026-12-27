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
}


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
            self._k32.WaitForSingleObject(self._win_pi.hProcess, 800)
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
  const recvNodes = document.querySelectorAll('[data-testid="receive_message"], [data-message-author-role="assistant"]');
  const fallbackNodes = document.querySelectorAll('[data-testid*="message"]:not([data-testid*="send"]), [class*="message-content"], [class*="markdown"], article');
  const baseline = (document.body && document.body.innerText) || '';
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
  const direct = document.querySelector('[data-testid="chat_input_send_button"]');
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
  const busy = [...document.querySelectorAll('button, [role="button"], [data-testid*="break"], [data-testid*="stop"]')].filter(vis).some(x => {
    const label = [x.getAttribute('aria-label'), x.getAttribute('title'), x.getAttribute('data-testid'), x.innerText].join(' ');
    return /停止生成|停止回答|停止|stop generating|^stop$|break_button/i.test(label.trim());
  });
  const body = (document.body && document.body.innerText) || '';
  const uiNoise = /^(展开全部|收起|复制|重新生成|点赞|踩|分享)$/;
  const recvNodes = [...document.querySelectorAll('[data-testid="receive_message"], [data-message-author-role="assistant"]')];
  let latestNode = '';
  if (recvNodes.length > prevRecv) {
    for (let i = recvNodes.length - 1; i >= prevRecv; i--) {
      const inner = recvNodes[i].querySelector && recvNodes[i].querySelector('[data-testid="message_text_content"], .markdown, [class*="markdown"]');
      const t = ((inner || recvNodes[i]).innerText || '').trim();
      if (t && !uiNoise.test(t) && (!promptHead || !t.includes(promptHead))) { latestNode = t; break; }
    }
  } else {
    const nodes = [...document.querySelectorAll('[data-testid*="message"]:not([data-testid*="send"]), [class*="message-content"], [class*="markdown"], article')];
    if (nodes.length > prevFallback) {
      for (let i = nodes.length - 1; i >= prevFallback; i--) {
        if (nodes[i].closest && nodes[i].closest('[data-testid="send_message"]')) continue;
        const t = (nodes[i].innerText || '').trim();
        if (t && !uiNoise.test(t) && (!promptHead || !t.includes(promptHead))) { latestNode = t; break; }
      }
    }
  }
  return { busy, body, nodeText: latestNode, nodeCount: recvNodes.length, hasReceive: recvNodes.length > prevRecv };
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
    ]
    if headless and not is_desktop_shell:
        args.extend(["--headless=new", "--disable-gpu", "--window-size=1280,900"])
    args.extend(["--remote-debugging-pipe", url])
    return args


def check_bound(target, profile_dir=None, browser_exe=None):
    profile = Path(profile_dir) if profile_dir else default_profile_dir(target)
    profile.mkdir(parents=True, exist_ok=True, mode=0o700)
    marker = profile / ".agentcrew_bound"
    exe = browser_exe or find_browser()
    if not exe:
        return False
    meta = TARGETS[target]
    transport, is_attached = _open_cdp_session(exe, profile, meta["url"])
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
                pipe.call("Runtime.enable", session_id=session_id, timeout=6)
                try:
                    pipe.call(
                        "Emulation.setFocusEmulationEnabled",
                        {"enabled": True},
                        session_id=session_id,
                        timeout=3,
                    )
                except Exception:
                    pass
                for _ in range(12):
                    st = pipe.eval_js(session_id, PROBE_JS, timeout=6) or {}
                    if st.get("ready"):
                        marker.write_text(str(int(time.time())), encoding="utf-8")
                        return True
                    if st.get("loginRequired"):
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
    exe = browser_exe or find_browser()
    if not exe:
        raise ValueError("未检测到 Chrome 或 Edge 浏览器，可通过 AGENTCREW_CDP_BROWSER 指定")
    profile = Path(profile_dir).resolve()
    profile.mkdir(parents=True, exist_ok=True, mode=0o700)
    (profile / ".agentcrew_bound").unlink(missing_ok=True)
    url = TARGETS[target]["url"]
    label = TARGETS[target]["label"]
    proc = subprocess.Popen(
        [
            exe,
            f"--user-data-dir={profile}",
            "--no-first-run",
            "--no-default-browser-check",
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
            time.sleep(1.0)
            check_bound(target, profile, exe)
        except Exception:
            pass

    threading.Thread(target=_watch_and_verify, daemon=True).start()
    return {
        "target": target,
        "label": label,
        "url": url,
        "profile": str(profile),
        "browser": exe,
        "pid": proc.pid,
        "hint": f"已用默认浏览器弹出独立{label}登录窗（零弹窗、不干扰主浏览器），登完关闭窗口后几秒内自动变绿，以后全在纯后台无界面运行。",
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
    # Always use zero-popup, zero-visible-window headless anonymous pipe by default.
    args = build_browser_args(exe, profile, url, headless=True)
    return PipeCDP(exe, args), False


def run_prompt(target, prompt, profile_dir, browser_exe=None, timeout=300):
    if target not in TARGETS:
        raise ValueError(f"Unsupported CDP target: {target}")
    text = (prompt or "").strip()
    if not text:
        raise ValueError("Empty CDP prompt")
    exe = browser_exe or find_browser()
    if not exe:
        raise ValueError("No Chromium browser (Chrome/Edge) found for CDP")
    profile = Path(profile_dir).resolve()
    profile.mkdir(parents=True, exist_ok=True, mode=0o700)
    meta = TARGETS[target]
    deadline = time.monotonic() + max(30, timeout)

    transport, is_attached = _open_cdp_session(exe, profile, meta["url"])
    created_tid = None
    with transport as cdp:
        session_id = None
        if is_attached:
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
                        and (meta["host"] in (t.get("url") or "") or t.get("url") != "devtools://devtools")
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
                tid = cdp.call("Target.createTarget", {"url": meta["url"]})["targetId"]
                session_id = cdp.call(
                    "Target.attachToTarget", {"targetId": tid, "flatten": True}
                )["sessionId"]

        try:
            cdp.call("Page.enable", session_id=session_id)
            cdp.call("Runtime.enable", session_id=session_id)
            try:
                cdp.call(
                    "Emulation.setFocusEmulationEnabled",
                    {"enabled": True},
                    session_id=session_id,
                    timeout=3,
                )
            except Exception:
                pass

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

            prep = cdp.eval_js(session_id, PREPARE_COMPOSER_JS) or {}
            if not prep.get("ok"):
                raise ValueError(f"{meta['label']} 输入框无法聚焦")

            safe_text = re.sub(r"\s*\r?\n\s*", "  ", text).strip()
            cdp.call("Input.insertText", {"text": safe_text}, session_id=session_id)
            time.sleep(0.5)
            sent = cdp.eval_js(session_id, CLICK_SEND_JS)
            if not sent:
                for ev_type in ("keyDown", "keyUp"):
                    cdp.call(
                        "Input.dispatchKeyEvent",
                        {
                            "type": ev_type,
                            "key": "Enter",
                            "code": "Enter",
                            "windowsVirtualKeyCode": 13,
                            "nativeVirtualKeyCode": 13,
                        },
                        session_id=session_id,
                    )

            baseline = prep.get("baseline") or ""
            prev_recv = int(prep.get("recvCount") or 0)
            prev_count = int(prep.get("msgCount") or 0)
            head = json.dumps(safe_text[:28], ensure_ascii=False)
            last_reply = ""
            stable = 0
            while time.monotonic() < deadline:
                time.sleep(1.2)
                polled = (
                    cdp.eval_js(
                        session_id,
                        f"{POLL_REPLY_JS}({head}, {prev_recv}, {prev_count})",
                    )
                    or {}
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
                    last_reply = reply
                    stable = 0
                    sys.stderr.write(f"progress:{len(reply)}\n")
                    sys.stderr.flush()
                elif reply and not polled.get("busy"):
                    stable += 1
                    if stable >= 3:
                        return reply
            if last_reply:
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
    )
    print(json.dumps({"status": "ok", "response": reply}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        main()
    except Exception as exc:
        print(json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False), flush=True)
        sys.exit(2)
