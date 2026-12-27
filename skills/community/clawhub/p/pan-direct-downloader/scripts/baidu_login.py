#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""百度网盘一键登录：驱动系统 Edge（CDP）扫码/账密登录，自动取回 Cookie 并持久化登录态。

只依赖 Python 标准库 + requests，不再打包 Playwright 的 96MB node.exe。
登录资料只保存在本机 PROFILE_DIR，不上传、不写入下载器代码。
"""

import base64
import json
import os
import socket
import struct
import subprocess
import sys
import time
import urllib.parse

import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import baidu_dl
import url_guard

LOGIN_URL = "https://pan.baidu.com/disk/main"
BAIDU_DOMAINS = ["https://pan.baidu.com", "https://passport.baidu.com", "https://.baidu.com"]
EDGE_CANDIDATES = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]


def _base_dir() -> str:
    return (os.path.dirname(sys.executable) if getattr(sys, "frozen", False)
            else os.path.dirname(os.path.abspath(__file__)))


def _profile_dir() -> str:
    """登录态目录：优先放在程序同目录（与 exe 双击使用一致），不可写时回退用户目录。

    可写性探针使用本进程唯一的临时文件名并独占创建，只清理本次创建的文件。
    """
    base = _base_dir()
    probe = os.path.join(base, f".write_probe_{os.getpid()}_{int(time.time() * 1000)}")
    created = False
    try:
        os.makedirs(base, exist_ok=True)
        with open(probe, "x", encoding="utf-8") as f:
            created = True
            f.write("")
        os.remove(probe)
        return os.path.join(base, ".baidu_profile")
    except Exception:
        if created:
            try:
                os.remove(probe)
            except Exception:
                pass
        return os.path.join(os.path.expanduser("~"), ".pan_direct_downloader", ".baidu_profile")


PROFILE_DIR = _profile_dir()


def find_edge() -> str:
    for p in EDGE_CANDIDATES:
        if os.path.isfile(p):
            return p
    if os.name == "nt":
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                                r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\msedge.exe") as k:
                return winreg.QueryValueEx(k, None)[0]
        except Exception:
            pass
    return ""


def cookies_to_header(cookies) -> str:
    """把 CDP cookie 列表转成可直接粘贴的 Cookie 请求头（同名去重）。"""
    seen = {}
    for c in cookies:
        name = c.get("name")
        if name:
            seen[name] = c.get("value", "")
    return "; ".join(f"{k}={v}" for k, v in seen.items())


class _CDP:
    """最小 WebSocket / CDP 客户端（仅用标准库），与系统 Edge 通信。"""

    def __init__(self, url: str, timeout: float = 10):
        url_guard.check_url(url, allow_local=True)
        u = urllib.parse.urlparse(url)
        self.sock = socket.create_connection((u.hostname, u.port), timeout=timeout)
        key = base64.b64encode(os.urandom(16)).decode()
        path = u.path + (("?" + u.query) if u.query else "")
        req = (f"GET {path} HTTP/1.1\r\n"
               f"Host: {u.hostname}:{u.port}\r\n"
               "Upgrade: websocket\r\nConnection: Upgrade\r\n"
               f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n")
        self.sock.sendall(req.encode())
        buf = b""
        while b"\r\n\r\n" not in buf:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise EOFError("websocket handshake failed")
            buf += chunk
        head, self.buf = buf.split(b"\r\n\r\n", 1)
        if b"101" not in head.split(b"\r\n", 1)[0]:
            raise RuntimeError("websocket upgrade rejected")
        self.n = 0

    def _read(self, n: int) -> bytes:
        while len(self.buf) < n:
            chunk = self.sock.recv(65536)
            if not chunk:
                raise EOFError("websocket closed")
            self.buf += chunk
        out, self.buf = self.buf[:n], self.buf[n:]
        return out

    def send(self, obj: dict) -> None:
        data = json.dumps(obj).encode()
        mask = os.urandom(4)
        n = len(data)
        if n < 126:
            head = bytes([0x81, 0x80 | n])
        elif n < 65536:
            head = bytes([0x81, 0x80 | 126]) + struct.pack("!H", n)
        else:
            head = bytes([0x81, 0x80 | 127]) + struct.pack("!Q", n)
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
        self.sock.sendall(head + mask + masked)

    def recv(self) -> dict:
        while True:
            b1, b2 = self._read(2)
            op = b1 & 0x0F
            n = b2 & 0x7F
            if n == 126:
                n = struct.unpack("!H", self._read(2))[0]
            elif n == 127:
                n = struct.unpack("!Q", self._read(8))[0]
            mask = self._read(4) if b2 & 0x80 else b""
            data = self._read(n)
            if mask:
                data = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
            if op == 9:  # ping -> pong
                self.sock.sendall(bytes([0x8A, len(data)]) + data)
                continue
            if op == 8:
                raise EOFError("close frame")
            if op in (1, 2):
                return json.loads(data.decode())

    def call(self, method: str, params: dict = None) -> dict:
        self.n += 1
        cid = self.n
        self.send({"id": cid, "method": method, "params": params or {}})
        while True:
            msg = self.recv()
            if msg.get("id") == cid:
                if "error" in msg:
                    raise RuntimeError(str(msg["error"]))
                return msg.get("result", {})

    def close(self) -> None:
        try:
            self.sock.close()
        except Exception:
            pass


def _free_port() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def _launch_edge(port: int, headless: bool, open_url: bool = False):
    edge = find_edge()
    if not edge:
        raise RuntimeError("未找到系统 Microsoft Edge，无法完成百度登录")
    args = [edge,
            f"--remote-debugging-port={port}",
            f"--user-data-dir={PROFILE_DIR}",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-background-mode",
            "--disable-blink-features=AutomationControlled"]
    if headless:
        args.append("--headless=new")
    if open_url:
        args.append(LOGIN_URL)
    return subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _wait_cdp(port: int, proc, timeout: float = 20) -> str:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if proc.poll() is not None:
            raise RuntimeError("Edge 已退出")
        try:
            r = requests.get(f"http://127.0.0.1:{port}/json/version", timeout=1,
                             allow_redirects=False)
            if r.ok:
                url = r.json().get("webSocketDebuggerUrl")
                if url and url_guard.check_url(url, allow_local=True) == "127.0.0.1":
                    return url
        except Exception:
            pass
        time.sleep(0.25)
    raise RuntimeError("启动 Edge 调试接口超时")


def _stop_edge(proc) -> None:
    try:
        proc.terminate()
        proc.wait(timeout=5)
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass


def _read_baidu_cookies(ws: _CDP):
    res = ws.call("Storage.getCookies")
    return [c for c in res.get("cookies", []) if "baidu.com" in c.get("domain", "")]


def saved_cookie_header() -> str:
    """读取本机已保存的百度登录态 Cookie。

    通过无界面的系统 Edge 打开本地 PROFILE_DIR 持久化上下文并读取其 Cookie：
    会启动一个后台 Edge 进程，但不弹出可见窗口、不访问其他浏览器配置、不自动抓取新凭据。
    若没有已保存的登录态则返回空串；需要新登录时请由用户调用 launch_login() 本人扫码。
    """
    if not os.path.isdir(PROFILE_DIR) or not find_edge():
        return ""
    port = _free_port()
    proc = None
    ws = None
    try:
        proc = _launch_edge(port, headless=True)
        ws = _CDP(_wait_cdp(port, proc))
        return cookies_to_header(_read_baidu_cookies(ws))
    except Exception:
        return ""
    finally:
        if ws:
            ws.close()
        if proc:
            _stop_edge(proc)


def launch_login(timeout: float = 300, on_status=None) -> tuple:
    """弹出系统 Edge 窗口让用户扫码/账密登录百度。

    返回 (cookie_header, 用户名)；失败或取消返回 (None, 原因)。
    登录态保存在 PROFILE_DIR，下次调用一般无需重新扫码。
    """
    edge = find_edge()
    if not edge:
        return None, "未找到系统 Microsoft Edge，无法完成百度登录"

    def notify(msg):
        if on_status:
            on_status(msg)

    os.makedirs(PROFILE_DIR, exist_ok=True)
    port = _free_port()
    proc = _launch_edge(port, headless=False, open_url=True)
    ws = None
    try:
        ws = _CDP(_wait_cdp(port, proc))
        notify("已打开百度登录窗口，请扫码或输入账号密码登录…")

        deadline = time.time() + timeout
        checked = 0
        closed_streak = 0
        while time.time() < deadline:
            time.sleep(1.5)
            if proc.poll() is not None:
                return None, "已关闭登录窗口，未取得登录态"
            try:
                cookies = _read_baidu_cookies(ws)
                pages = requests.get(f"http://127.0.0.1:{port}/json/list", timeout=2,
                                     allow_redirects=False).json()
                has_page = any(p.get("type") == "page" for p in pages)
            except Exception as e:
                closed_streak += 1
                if closed_streak >= 3 or proc.poll() is not None:
                    return None, "已关闭登录窗口，未取得登录态"
                continue
            closed_streak = 0
            if not has_page:
                time.sleep(1.0)
                try:
                    pages = requests.get(f"http://127.0.0.1:{port}/json/list", timeout=2,
                                     allow_redirects=False).json()
                    has_page = any(p.get("type") == "page" for p in pages)
                except Exception:
                    has_page = False
                if not has_page:
                    return None, "已关闭登录窗口，未取得登录态"

            ck = {c["name"]: c["value"] for c in cookies}
            if ck.get("BDUSS"):
                checked += 1
                if checked == 1:
                    notify("检测到登录成功，正在校验账号…")
                header = cookies_to_header(cookies)
                ok, name = baidu_dl.BaiduShare(
                    "https://pan.baidu.com/s/1placeholder", header
                ).check_login()
                if ok:
                    notify(f"百度登录成功：{name}")
                    time.sleep(0.8)
                    return header, name
            else:
                checked = 0
                if int(time.time()) % 15 == 0:
                    notify("等待登录：请在弹出的浏览器窗口扫码或输入账号密码…")

        return None, f"等待登录超时（{int(timeout)} 秒）"
    except Exception as e:
        return None, f"启动登录窗口失败：{str(e)[:160]}"
    finally:
        if ws:
            ws.close()
        _stop_edge(proc)


def launch_verify_wizard(timeout: float = 300, on_status=None,
                         confirm_event=None, cancel_event=None, open_url: str = ""):
    """百度风控自愈向导：打开系统 Edge 到百度安全验证页，等用户本人完成验证后回读新 Cookie。

    不代过验证码、不绕过风控；仅负责「打开验证页 → 检测登录态变化 → 自动接回下载」。
    confirm_event 由 GUI 的「我已验证，继续」按钮置位，作为 Cookie 未变化时的兜底确认。
    返回 (cookie_header, 用户名)；失败或取消返回 (None, 原因)。
    """
    edge = find_edge()
    if not edge:
        return None, "未找到系统 Microsoft Edge，无法完成安全验证"

    def notify(msg):
        if on_status:
            on_status(msg)

    os.makedirs(PROFILE_DIR, exist_ok=True)
    port = _free_port()
    proc = _launch_edge(port, headless=False)
    ws = None
    try:
        ws = _CDP(_wait_cdp(port, proc))
        target = "https://pan.baidu.com/disk/main"
        if open_url:
            try:
                host = url_guard.check_url(open_url)
            except url_guard.BlockedURL as e:
                return None, f"拒绝打开非官方验证地址：{str(e)[:120]}"
            if host != "pan.baidu.com":
                return None, f"拒绝打开非百度官方验证地址：{host}"
            target = open_url
        try:
            ws.call("Target.createTarget", {"url": target})
        except Exception:
            pass
        initial = cookies_to_header(_read_baidu_cookies(ws))
        notify("已打开百度安全验证页，请由本人完成验证…")
        deadline = time.time() + timeout
        while time.time() < deadline:
            if cancel_event is not None and cancel_event.is_set():
                return None, "已取消安全验证向导"
            if proc.poll() is not None:
                return None, "已关闭验证窗口，未取得新登录态"
            ck = cookies_to_header(_read_baidu_cookies(ws))
            changed = bool(ck) and ck != initial
            confirmed = confirm_event is not None and confirm_event.is_set()
            if changed or confirmed:
                if confirmed and confirm_event is not None:
                    confirm_event.clear()
                cks = {c["name"]: c["value"] for c in _read_baidu_cookies(ws)}
                if cks.get("BDUSS"):
                    ok, name = baidu_dl.BaiduShare(
                        "https://pan.baidu.com/s/1placeholder", ck
                    ).check_login()
                    if ok:
                        notify(f"验证通过，已恢复登录态：{name}")
                        time.sleep(0.6)
                        return ck, name
                notify("仍在等待验证完成，请在 Edge 窗口中完成百度安全验证…")
            time.sleep(2.0)
        return None, f"等待安全验证超时（{int(timeout)} 秒）"
    except Exception as e:
        return None, f"安全验证向导启动失败：{str(e)[:160]}"
    finally:
        if ws:
            ws.close()
        _stop_edge(proc)


if __name__ == "__main__":
    ck, who = launch_login()
    if ck:
        print("LOGIN_OK", who, "cookie_len", len(ck))
    else:
        print("LOGIN_FAIL", who)
