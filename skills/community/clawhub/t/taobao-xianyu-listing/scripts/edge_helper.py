# -*- coding: utf-8 -*-
"""Edge 窗口系统级操作助手（全屏截图坐标 == 屏幕坐标）。

工作目录通过环境变量 LISTING_WORKDIR 配置，默认当前目录；截图与上传对话框路径均基于它。
关键修复：fg() 用 SW_MAXIMIZE(3) 保持最大化（SW_RESTORE 会导致坐标错乱）；
SetClipboardData 声明 argtypes/restype 防止句柄截断。

命令行：
    python edge_helper.py info
    python edge_helper.py click X Y [shot_name.png]
    python edge_helper.py shot [shot_name.png]
"""
import os
import sys
import time
import ctypes
from ctypes import wintypes

WORKDIR = os.environ.get("LISTING_WORKDIR", os.getcwd())

try:
    ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
except Exception:
    pass
U = ctypes.windll.user32
K = ctypes.windll.kernel32
K.GlobalAlloc.restype = wintypes.HGLOBAL
K.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
K.GlobalLock.restype = wintypes.LPVOID
K.GlobalLock.argtypes = [wintypes.HGLOBAL]
K.GlobalUnlock.restype = wintypes.BOOL
K.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
U.OpenClipboard.restype = wintypes.BOOL
U.OpenClipboard.argtypes = [wintypes.HWND]
U.EmptyClipboard.restype = wintypes.BOOL
U.SetClipboardData.restype = wintypes.HANDLE
U.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
U.GetClipboardData.restype = wintypes.HANDLE
U.GetClipboardData.argtypes = [wintypes.UINT]
U.CloseClipboard.restype = wintypes.BOOL


def edge():
    hits = []

    def cb(h, l):
        if not U.IsWindowVisible(h):
            return True
        cls = ctypes.create_unicode_buffer(256)
        U.GetClassNameW(h, cls, 256)
        t = ctypes.create_unicode_buffer(512)
        U.GetWindowTextW(h, t, 512)
        if cls.value == "Chrome_WidgetWin_1" and "Edge" in t.value:
            r = wintypes.RECT()
            U.GetWindowRect(h, ctypes.byref(r))
            hits.append((h, r.right - r.left))
        return True
    W = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    U.EnumWindows(W(cb), 0)
    hits.sort(key=lambda x: -x[1])
    return hits[0][0] if hits else None


def fg(h=None):
    h = h or edge()
    if not h:
        return False
    U.ShowWindow(h, 3)  # SW_MAXIMIZE：保持最大化，避免坐标错乱
    time.sleep(0.2)
    U.SetForegroundWindow(h)
    time.sleep(0.4)
    return U.GetForegroundWindow() == h


def click(x, y, wait=0.5):
    U.SetCursorPos(int(x), int(y))
    time.sleep(0.22)
    U.mouse_event(0x0002, 0, 0, 0, 0)
    time.sleep(0.08)
    U.mouse_event(0x0004, 0, 0, 0, 0)
    time.sleep(wait)


def dclick(x, y, wait=0.6):
    click(x, y, 0.05)
    U.mouse_event(0x0002, 0, 0, 0, 0)
    time.sleep(0.06)
    U.mouse_event(0x0004, 0, 0, 0, 0)
    time.sleep(wait)


def setclip(t):
    d = t.encode("utf-16le") + b"\0\0"
    U.OpenClipboard(0)
    U.EmptyClipboard()
    h = K.GlobalAlloc(2, len(d))
    p = K.GlobalLock(h)
    ctypes.memmove(p, d, len(d))
    K.GlobalUnlock(h)
    U.SetClipboardData(13, h)  # CF_UNICODETEXT
    U.CloseClipboard()


def key(vk, up=False):
    U.keybd_event(vk, 0, 2 if up else 0, 0)


def combo(*v):
    for x in v[:-1]:
        key(x)
    key(v[-1])
    key(v[-1], True)
    for x in reversed(v[:-1]):
        key(x, True)


def paste(text):
    setclip(text)
    time.sleep(0.25)
    combo(0x11, 0x56)  # Ctrl+V
    time.sleep(0.5)


def shot(name="edge_shot.png"):
    from PIL import ImageGrab
    im = ImageGrab.grab()
    path = os.path.join(WORKDIR, name) if not os.path.isabs(name) else name
    im.save(path)
    return im.size, path


def dlgwin():
    """返回带 Edit 控件的可见 #32770 对话框句柄（原生文件对话框）。"""
    hits = []

    def cb(h, l):
        cls = ctypes.create_unicode_buffer(256)
        U.GetClassNameW(h, cls, 256)
        if cls.value == "#32770" and U.IsWindowVisible(h):
            ed = []

            def cb2(ch, l2):
                c2 = ctypes.create_unicode_buffer(256)
                U.GetClassNameW(ch, c2, 256)
                if c2.value == "Edit":
                    ed.append(ch)
                return True
            W2 = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
            U.EnumChildWindows(h, W2(cb2), 0)
            if ed:
                hits.append(h)
        return True
    W = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    U.EnumWindows(W(cb), 0)
    return hits[0] if hits else None


def controls(h):
    e, b = [], []

    def cb(ch, l):
        cls = ctypes.create_unicode_buffer(256)
        U.GetClassNameW(ch, cls, 256)
        t = ctypes.create_unicode_buffer(500)
        U.GetWindowTextW(ch, t, 500)
        if cls.value == "Edit":
            e.append(ch)
        if "打开" in t.value:
            b.append(ch)
        return True
    W = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    U.EnumChildWindows(h, W(cb), 0)
    return e, b


def upload(filename, workdir=None):
    """在原生文件对话框里按文件名上传。当前目录通常为工作目录。"""
    h = dlgwin()
    if not h:
        print("  [dlg] none")
        return False
    U.SetForegroundWindow(h)
    time.sleep(0.5)
    setclip(workdir or WORKDIR)
    combo(0x11, 0x4C)  # Ctrl+L（地址栏）
    time.sleep(0.5)
    combo(0x11, 0x56)  # Ctrl+V
    time.sleep(0.6)
    key(0x0D)
    key(0x0D, True)
    time.sleep(1.8)
    e, b = controls(h)
    if not e or not b:
        print("  [dlg] controls missing")
        return False
    U.SendMessageW(e[0], 0x000C, 0, ctypes.c_wchar_p(filename))  # WM_SETTEXT
    time.sleep(0.5)
    U.PostMessageW(b[0], 0x00F5, 0, 0)  # BM_CLICK
    time.sleep(2.6)
    return True


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "info"
    if cmd == "info":
        h = edge()
        print("edge", h, "fg", fg(h), "workdir", WORKDIR)
        print(shot("edge_now.png"))
    elif cmd == "click":
        fg()
        click(int(sys.argv[2]), int(sys.argv[3]))
        print(shot(sys.argv[4] if len(sys.argv) > 4 else "edge_now.png"))
    elif cmd == "shot":
        print(shot(sys.argv[2] if len(sys.argv) > 2 else "edge_now.png"))
