#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""下载期间防休眠与完成通知（无第三方依赖）。"""

import ctypes
import os
import tkinter as tk

BG = "#ffffff"
ACCENT = "#2563eb"
TEXT = "#1f2937"
MUTED = "#6b7280"


class SleepGuard:
    """Windows 防休眠：下载期间阻止系统进入睡眠，结束后恢复默认电源策略。"""

    ES_CONTINUOUS = 0x80000000
    ES_SYSTEM_REQUIRED = 0x00000001
    ES_AWAYMODE_REQUIRED = 0x00000040

    def __init__(self):
        self._active = False

    def acquire(self):
        if os.name != "nt" or self._active:
            return
        try:
            ctypes.windll.kernel32.SetThreadExecutionState(
                self.ES_CONTINUOUS | self.ES_SYSTEM_REQUIRED | self.ES_AWAYMODE_REQUIRED)
            self._active = True
        except Exception:
            pass

    def release(self):
        if os.name != "nt" or not self._active:
            return
        try:
            ctypes.windll.kernel32.SetThreadExecutionState(self.ES_CONTINUOUS)
        except Exception:
            pass
        self._active = False


def show_toast(root, title: str, message: str, duration_ms: int = 5500):
    """右下角轻量通知浮窗，几秒后自动消失，点击可提前关闭。"""
    try:
        win = tk.Toplevel(root)
        win.overrideredirect(True)
        win.configure(bg=BG)
        win.attributes("-topmost", True)
        bar = tk.Frame(win, bg=ACCENT, height=4)
        bar.pack(fill=tk.X)
        body = tk.Frame(win, bg=BG, padx=14, pady=10)
        body.pack(fill=tk.BOTH, expand=True)
        tk.Label(body, text=title, bg=BG, fg=TEXT,
                 font=("Microsoft YaHei UI", 10, "bold"), anchor="w").pack(fill=tk.X)
        tk.Label(body, text=message, bg=BG, fg=MUTED,
                 font=("Microsoft YaHei UI", 9), anchor="w",
                 justify=tk.LEFT, wraplength=340).pack(fill=tk.X, pady=(4, 0))
        win.update_idletasks()
        sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
        w, h = win.winfo_width(), win.winfo_height()
        win.geometry(f"+{max(0, sw - w - 18)}+{max(0, sh - h - 64)}")
        win.bind("<Button-1>", lambda _e: win.destroy())
        win.after(duration_ms, win.destroy)
        try:
            root.bell()
        except Exception:
            pass
    except Exception:
        pass
