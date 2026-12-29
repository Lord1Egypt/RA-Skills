#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""夸克 / 百度网盘直链下载器（GUI 版）：免客户端，夸克免登录，百度需一键登录；支持中 / 英双语。"""

import os
import re
import sys
import json
import time
import queue
import threading
import argparse
import requests
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import quark_dl
import baidu_dl
import baidu_login
from quark_dl import QuarkShare, GUEST_UA, human_size, safe_name
from i18n import Translator, LANGUAGES, save_lang, normalize_lang
from share_utils import normalize_share_text, free_space, remaining_bytes, RateLimiter
from crc64_utils import digest_from_headers, verify_digest
from notify_utils import SleepGuard, show_toast
from precheck import run_precheck
from verify_report import ReportRecorder
import url_guard
import variant
from variant import ENABLE_PRECHECK, ENABLE_REPORT, ENABLE_HEAL, VARIANT_TAG

# ---------------------------------------------------------------- 配色
BG = "#f4f6fa"
CARD = "#ffffff"
ACCENT = "#2563eb"
ACCENT_HOVER = "#1d4ed8"
TEXT = "#1f2937"
MUTED = "#6b7280"
BORDER = "#e5e7eb"
OK = "#16a34a"
ERR = "#dc2626"

# 未完成任务快照（只存分享链接、勾选路径与保存目录，不存 Cookie / 登录凭据）
TASK_DIR = os.path.join(os.path.expanduser("~"), ".pan_direct_downloader")
TASK_PATH = os.path.join(TASK_DIR, "tasks.json")


def _load_tasks():
    try:
        with open(TASK_PATH, encoding="utf-8") as f:
            d = json.load(f)
        return [t for t in (d.get("tasks") or []) if isinstance(t, dict) and t.get("url")]
    except Exception:
        return []


def _save_tasks(tasks):
    try:
        os.makedirs(TASK_DIR, exist_ok=True)
        tmp = TASK_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"version": 1, "tasks": list(tasks)[-10:]}, f, ensure_ascii=False, indent=2)
        os.replace(tmp, TASK_PATH)
    except Exception:
        pass


def _pending_tasks():
    """过滤出尚未全部落盘的快照任务，返回剩余待下路径。"""
    out = []
    for t in _load_tasks():
        out_dir = t.get("out_dir") or ""
        checked = t.get("checked") or []
        if not out_dir or not checked:
            continue
        remain = []
        for rel in checked:
            dest = os.path.join(out_dir, *[safe_name(p) for p in rel.split("/")])
            if os.path.exists(dest) and os.path.getsize(dest) > 0 and not os.path.exists(dest + ".part"):
                continue
            remain.append(rel)
        if remain:
            item = dict(t)
            item["checked"] = remain
            out.append(item)
    return out


class App:
    def __init__(self, root: tk.Tk, lang: str = None):
        self.root = root
        self.tr = Translator(lang)
        self.t = self.tr.t
        self.root.title(self.t("app_title") + (f" · {VARIANT_TAG}" if VARIANT_TAG else ""))
        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        w = min(1180, max(900, sw - 80))
        h = min(900, max(740, sh - 80))
        self.root.geometry(f"{w}x{h}")
        self.root.minsize(900, min(740, sh - 100))
        self.root.configure(bg=BG)

        self.q = queue.Queue()
        self.entries = []          # 全部条目（含目录）
        self.checked = set()       # 选中的 path
        self.share = None
        self.mode = "quark"
        self.busy = False
        self._paused = False
        self._pause_requested = False
        self._pause_ctx = None
        self.cancel = threading.Event()
        self.logged_user = ""
        self._info_key = "initial_info"
        self._info_args = {}
        # 打包为单文件 exe 后 __file__ 指向临时解压目录，须以 exe 所在目录为基准
        base_dir = (os.path.dirname(sys.executable) if getattr(sys, "frozen", False)
                    else os.path.dirname(os.path.abspath(__file__)))
        self.out_dir = tk.StringVar(value=os.path.join(base_dir, "downloads"))
        self.url_var = tk.StringVar()
        self.cookie_var = tk.StringVar()
        self.login_state_var = tk.StringVar(value=self.t("not_logged_in"))
        self.auto_retry_var = tk.BooleanVar(value=True)
        self.parallel_var = tk.BooleanVar(value=True)
        self.notify_var = tk.BooleanVar(value=True)
        self.keep_awake_var = tk.BooleanVar(value=True)
        self.max_workers_var = tk.StringVar(value="8")
        self.speed_limit_var = tk.StringVar(value="0")
        self.sleep_guard = SleepGuard()
        self.filter_var = tk.StringVar()
        self.info_var = tk.StringVar(value=self.t("initial_info"))
        self.stat_var = tk.StringVar(value=self.t("no_selection_stat"))
        self.lang_var = tk.StringVar(value=LANGUAGES[self.tr.lang])

        self._style()
        self._build()
        self._restore_checked = None
        self._restore_out_dir = None
        self.risk_workers = 8          # 百度动态并发档位：8 / 4 / 2
        self.risk_level = 0
        self.risk_118_streak = 0
        self.risk_cooldown_until = 0.0
        self.precheck_result = None
        self.last_report_path = ""
        self._heal_done = threading.Event()
        self._heal_active = False
        self._heal_attempts = 0
        self._heal_win = None
        self.root.after(80, self._poll)
        self.root.after(160, self._prompt_restore)

    # ------------------------------------------------------------ 启动恢复
    def _prompt_restore(self):
        tasks = _pending_tasks()
        if not tasks:
            return
        preview = "\n".join(
            f"· {(t.get('title') or t['url'])[:68]}  ({len(t['checked'])} file(s))"
            for t in tasks[:3]
        )
        if messagebox.askyesno(self.t("dlg_restore_title"),
                               self.t("msg_restore_ask", count=len(tasks), preview=preview)):
            self._start_restore(tasks[0])
        else:
            self._log(self.t("msg_restore_skip"))

    def _start_restore(self, task):
        self._restore_checked = set(task.get("checked") or [])
        self._restore_out_dir = task.get("out_dir") or ""
        self.url_var.set(task["url"])
        if self._restore_out_dir:
            self.out_dir.set(self._restore_out_dir)
        self.mode = task.get("mode") or ("baidu" if "pan.baidu.com" in task["url"] else "quark")
        self._set_info("status_restoring")
        self._log(self.t("msg_restore_ready"))
        self.on_list(is_restore=True)

    def on_restore_snapshot(self):
        """一键恢复未完成任务快照：回填链接 / 目录 / 勾选，列目录后自动续传。"""
        if self.busy:
            messagebox.showwarning(self.t("dlg_tip"), self.t("msg_restore_busy"))
            return
        tasks = _pending_tasks()
        if not tasks:
            messagebox.showinfo(self.t("dlg_restore_title"), self.t("msg_restore_none"))
            self._log(self.t("msg_restore_none"))
            return
        task = tasks[0] if len(tasks) == 1 else self._pick_restore_task(tasks)
        if task:
            self._start_restore(task)

    def _pick_restore_task(self, tasks):
        """存在多个未完成快照时，弹出列表让用户选择其中一个。"""
        win = tk.Toplevel(self.root)
        win.title(self.t("dlg_restore_pick"))
        win.transient(self.root)
        win.grab_set()
        win.configure(bg=BG)
        ttk.Label(win, text=self.t("msg_restore_pick_desc", count=len(tasks)),
                  background=BG, foreground=TEXT).pack(anchor="w", padx=14, pady=(12, 6))
        lb = tk.Listbox(win, width=80, height=min(10, len(tasks) + 1),
                        bg="#ffffff", fg=TEXT, relief="flat", font=(self.tr.ui_font, 9))
        lb.pack(padx=14, pady=(0, 10), fill=tk.BOTH, expand=True)
        for task in tasks:
            mode = "Quark" if task.get("mode") == "quark" else "Baidu"
            title = (task.get("title") or task["url"])[:48]
            lb.insert(tk.END, self.t("restore_item", mode=mode, title=title,
                                     count=len(task.get("checked") or [])))
        lb.selection_set(0)
        chosen = {"task": None}

        def confirm():
            idx = lb.curselection()
            if idx:
                chosen["task"] = tasks[idx[0]]
            win.destroy()

        def close():
            win.destroy()

        btns = ttk.Frame(win, style="TFrame")
        btns.pack(fill=tk.X, padx=14, pady=(0, 12))
        ttk.Button(btns, text=self.t("dlg_ok"), style="Accent.TButton", command=confirm).pack(side=tk.RIGHT)
        ttk.Button(btns, text=self.t("cancel"), command=close).pack(side=tk.RIGHT, padx=(0, 8))
        lb.bind("<Double-1>", lambda _e: confirm())
        win.bind("<Escape>", lambda _e: close())
        win.update_idletasks()
        x = self.root.winfo_x() + (self.root.winfo_width() - win.winfo_width()) // 2
        y = self.root.winfo_y() + (self.root.winfo_height() - win.winfo_height()) // 2
        win.geometry(f"+{max(0, x)}+{max(0, y)}")
        self.root.wait_window(win)
        return chosen["task"]

    def _save_current_task(self, picked, out):
        url = self.url_var.get().strip()
        if not url:
            return
        def same(t):
            saved = t.get("out_dir") or ""
            return (t.get("url") == url and
                    os.path.normcase(os.path.abspath(saved)) ==
                    os.path.normcase(os.path.abspath(out)))
        tasks = [t for t in _load_tasks() if not same(t)]
        tasks.append({
            "url": url,
            "mode": self.mode,
            "out_dir": out,
            "checked": [e["path"] for e in picked],
            "title": getattr(self.share, "title", "") or "",
            "updated_at": int(time.time()),
        })
        _save_tasks(tasks)

    # ------------------------------------------------------------ 样式
    def _style(self):
        s = ttk.Style()
        s.theme_use("clam")
        F = self.tr.ui_font
        s.configure("TFrame", background=BG)
        s.configure("Card.TFrame", background=CARD, relief="flat")
        s.configure("TLabel", background=CARD, foreground=TEXT, font=(F, 10))
        s.configure("Header.TLabel", background=BG, foreground=TEXT, font=(F, 15, "bold"))
        s.configure("Sub.TLabel", background=BG, foreground=MUTED, font=(F, 9))
        s.configure("CardSub.TLabel", background=CARD, foreground=MUTED, font=(F, 9))
        s.configure("TEntry", fieldbackground="#ffffff", foreground=TEXT,
                    padding=(8, 6), bordercolor=BORDER)
        s.configure("TButton", font=(F, 10), padding=(10, 6))
        s.configure("Accent.TButton", background=ACCENT, foreground="#ffffff",
                    font=(F, 10, "bold"), padding=(14, 7), borderwidth=0)
        s.map("Accent.TButton", background=[("active", ACCENT_HOVER), ("disabled", "#93c5fd")])
        s.configure("Treeview", background=CARD, fieldbackground=CARD, foreground=TEXT,
                    rowheight=28, font=(F, 10), bordercolor=BORDER)
        s.configure("Treeview.Heading", background="#eef2f7", foreground=TEXT,
                    font=(F, 10, "bold"), relief="flat")
        s.map("Treeview", background=[("selected", "#dbeafe")],
              foreground=[("selected", TEXT)])
        s.configure("Horizontal.TProgressbar", background=ACCENT, troughcolor="#e5e7eb",
                    thickness=10, borderwidth=0)

    def _card(self, parent, side=tk.TOP):
        f = ttk.Frame(parent, style="Card.TFrame", padding=12)
        f.pack(side=side, fill=tk.X, padx=16, pady=(0, 10))
        return f

    # ------------------------------------------------------------ 布局
    def _build(self, initial_log: str = ""):
        head = ttk.Frame(self.root, style="TFrame")
        head.pack(fill=tk.X, padx=16, pady=(14, 8))
        head_top = ttk.Frame(head, style="TFrame")
        head_top.pack(fill=tk.X)
        ttk.Label(head_top, text=self.t("header_title"), style="Header.TLabel").pack(anchor="w", side=tk.LEFT)
        lang_row = ttk.Frame(head_top, style="TFrame")
        lang_row.pack(side=tk.RIGHT)
        if VARIANT_TAG:
            ttk.Label(lang_row, text=self.t("variant_label", tag=VARIANT_TAG),
                      style="Sub.TLabel").pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(lang_row, text=self.t("btn_about"), command=self.on_about).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Label(lang_row, text=self.t("language"), style="Sub.TLabel").pack(side=tk.LEFT, padx=(0, 6))
        self.lang_combo = ttk.Combobox(lang_row, textvariable=self.lang_var,
                                       values=[LANGUAGES["zh"], LANGUAGES["en"]],
                                       state="readonly", width=9)
        self.lang_combo.pack(side=tk.LEFT)
        self.lang_combo.bind("<<ComboboxSelected>>", self.on_lang_change)
        ttk.Label(head, text=self.t("header_sub"), style="Sub.TLabel").pack(anchor="w", pady=(2, 0))

        # 链接卡片
        c1 = self._card(self.root)
        ttk.Label(c1, text=self.t("share_link")).pack(anchor="w", pady=(0, 5))
        row = ttk.Frame(c1, style="Card.TFrame")
        row.pack(fill=tk.X)
        self.url_entry = ttk.Entry(row, textvariable=self.url_var)
        self.url_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=3)
        self.btn_list = ttk.Button(row, text=self.t("list_files"), style="Accent.TButton", command=self.on_list)
        self.btn_list.pack(side=tk.LEFT, padx=(8, 0))
        self.btn_restore = ttk.Button(row, text=self.t("btn_restore_snapshot"),
                                      command=self.on_restore_snapshot)
        self.btn_restore.pack(side=tk.LEFT, padx=(8, 0))
        self.url_entry.bind("<Return>", lambda e: self.on_list())
        self.url_entry.bind("<<Paste>>", self._on_url_paste)
        ttk.Label(c1, text=self.t("link_example"),
                  style="CardSub.TLabel").pack(anchor="w", pady=(3, 0))

        # 百度登录行（常驻显示，方便先登录再贴链接）
        self.baidu_row = ttk.Frame(c1, style="Card.TFrame")
        lhead = ttk.Frame(self.baidu_row, style="Card.TFrame")
        lhead.pack(fill=tk.X, pady=(4, 2))
        ttk.Label(lhead, text=self.t("baidu_login_section")).pack(side=tk.LEFT)
        ttk.Label(lhead, textvariable=self.login_state_var,
                  style="CardSub.TLabel").pack(side=tk.LEFT, padx=8)
        brow = ttk.Frame(self.baidu_row, style="Card.TFrame")
        brow.pack(fill=tk.X)
        self.btn_baidu_login = ttk.Button(brow, text=self.t("btn_baidu_login"), style="Accent.TButton",
                                          command=self.on_baidu_login)
        self.btn_baidu_login.pack(side=tk.LEFT, padx=(0, 8))
        ttk.Entry(brow, textvariable=self.cookie_var).pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=3)
        ttk.Button(brow, text=self.t("check_login"), command=self.on_check_cookie).pack(side=tk.LEFT, padx=(8, 0))
        ttk.Label(self.baidu_row, text=self.t("baidu_login_hint"),
                  style="CardSub.TLabel").pack(anchor="w", pady=(2, 0))
        self.baidu_row.pack(fill=tk.X, pady=(2, 0))

        # 底部固定区域先 pack（side=BOTTOM），保证「开始下载」与状态栏在任何窗口尺寸下都可见
        c3 = self._card(self.root, side=tk.BOTTOM)
        row = ttk.Frame(c3, style="Card.TFrame")
        row.pack(fill=tk.X)
        ttk.Label(row, text=self.t("save_dir")).pack(side=tk.LEFT)
        ttk.Entry(row, textvariable=self.out_dir).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(8, 8), ipady=3)
        ttk.Button(row, text=self.t("browse"), command=self.on_browse).pack(side=tk.LEFT, padx=(0, 10))
        self.btn_download = ttk.Button(row, text=self.t("start_download"), style="Accent.TButton", command=self.on_download)
        self.btn_download.pack(side=tk.LEFT)
        self.btn_pause = ttk.Button(row, text=self.t("pause"), command=self.on_pause_toggle, state="disabled")
        self.btn_pause.pack(side=tk.LEFT, padx=(6, 0))
        self.btn_cancel = ttk.Button(row, text=self.t("cancel"), command=self.on_cancel, state="disabled")
        self.btn_cancel.pack(side=tk.LEFT, padx=(6, 0))

        opt1 = ttk.Frame(c3, style="Card.TFrame")
        opt1.pack(fill=tk.X, pady=(6, 0))
        ttk.Checkbutton(opt1, text=self.t("auto_retry"),
                        variable=self.auto_retry_var).pack(side=tk.LEFT, padx=(0, 14))
        ttk.Checkbutton(opt1, text=self.t("parallel_accel"),
                        variable=self.parallel_var).pack(side=tk.LEFT)

        opt2 = ttk.Frame(c3, style="Card.TFrame")
        opt2.pack(fill=tk.X, pady=(4, 0))
        ttk.Checkbutton(opt2, text=self.t("notify_done"),
                        variable=self.notify_var).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Checkbutton(opt2, text=self.t("prevent_sleep"),
                        variable=self.keep_awake_var).pack(side=tk.LEFT, padx=(0, 14))
        ttk.Label(opt2, text=self.t("max_workers"), style="CardSub.TLabel").pack(side=tk.LEFT)
        self.workers_combo = ttk.Combobox(
            opt2, textvariable=self.max_workers_var,
            values=("1", "2", "4", "6", "8", "12", "16"), state="readonly", width=4)
        self.workers_combo.pack(side=tk.LEFT, padx=(4, 10))
        ttk.Label(opt2, text=self.t("speed_limit"), style="CardSub.TLabel").pack(side=tk.LEFT)
        ttk.Entry(opt2, textvariable=self.speed_limit_var, width=8).pack(side=tk.LEFT, padx=(4, 0))
        self.prog = ttk.Progressbar(c3, orient="horizontal", mode="determinate")
        self.prog.pack(fill=tk.X, pady=(8, 4))
        ttk.Label(c3, textvariable=self.info_var, style="CardSub.TLabel").pack(anchor="w")

        # 日志
        c4 = ttk.Frame(self.root, style="Card.TFrame", padding=10)
        c4.pack(side=tk.BOTTOM, fill=tk.BOTH, padx=16, pady=(0, 14))
        self.log = tk.Text(c4, height=4, bg="#fafbfc", fg=TEXT, relief="flat",
                           font=("Consolas", 9), state="disabled", wrap="word")
        self.log.pack(fill=tk.BOTH, expand=True)
        if initial_log:
            self._log(initial_log.rstrip("\n"))

        # 文件列表卡片（最后 pack，独占剩余空间并随窗口缩放）
        c2 = ttk.Frame(self.root, style="Card.TFrame", padding=12)
        c2.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=16, pady=(0, 10))
        bar = ttk.Frame(c2, style="Card.TFrame")
        bar.pack(fill=tk.X, pady=(0, 8))
        ttk.Label(bar, text=self.t("file_list"), style="TLabel").pack(side=tk.LEFT)
        ttk.Label(bar, textvariable=self.stat_var, style="CardSub.TLabel").pack(side=tk.LEFT, padx=12)
        self.btn_precheck = ttk.Button(bar, text=self.t("btn_precheck"), command=self.on_precheck)
        self.btn_precheck.pack(side=tk.LEFT, padx=(0, 12))
        self.btn_export = ttk.Button(bar, text=self.t("btn_export"), command=self.on_export)
        self.btn_export.pack(side=tk.LEFT, padx=(0, 12))
        if ENABLE_REPORT:
            self.btn_report = ttk.Button(bar, text=self.t("btn_report"), command=self.on_report)
            self.btn_report.pack(side=tk.LEFT, padx=(0, 12))
        ttk.Button(bar, text=self.t("select_all"), command=lambda: self.on_select_all(True)).pack(side=tk.RIGHT, padx=(5, 0))
        ttk.Button(bar, text=self.t("select_none"), command=lambda: self.on_select_all(False)).pack(side=tk.RIGHT, padx=5)
        self.filter_entry = ttk.Entry(bar, textvariable=self.filter_var, width=18)
        self.filter_entry.pack(side=tk.RIGHT, padx=5)
        self.filter_entry.bind("<KeyRelease>", lambda e: self._refresh_tree())
        ttk.Label(bar, text=self.t("filter"), style="CardSub.TLabel").pack(side=tk.RIGHT)

        wrap = ttk.Frame(c2, style="Card.TFrame")
        wrap.pack(fill=tk.BOTH, expand=True)
        self.tree = ttk.Treeview(wrap, columns=("sel", "name", "size", "kind"),
                                 show="headings", selectmode="browse")
        self.tree.heading("sel", text=self.t("col_sel"))
        self.tree.heading("name", text=self.t("col_name"))
        self.tree.heading("size", text=self.t("col_size"))
        self.tree.heading("kind", text=self.t("col_kind"))
        self.tree.column("sel", width=42, anchor=tk.CENTER, stretch=False)
        self.tree.column("name", width=620, anchor=tk.W)
        self.tree.column("size", width=100, anchor=tk.E, stretch=False)
        self.tree.column("kind", width=70, anchor=tk.CENTER, stretch=False)
        vsb = ttk.Scrollbar(wrap, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)
        self.tree.bind("<Button-1>", self.on_tree_click)
        self.tree.bind("<Double-1>", self.on_tree_click)
        self._refresh_restore_btn()

    def _refresh_restore_btn(self):
        """按钮上显示当前未完成快照数量，方便一眼看到可恢复的任务。"""
        if not hasattr(self, "btn_restore"):
            return
        n = len(_pending_tasks())
        text = self.t("btn_restore_snapshot")
        if n:
            text += f" ({n})"
        self.btn_restore.configure(text=text)

    # ------------------------------------------------------------ 关于与声明
    def on_about(self):
        """显示防骗声明与免责声明，文字随界面语言切换。"""
        win = tk.Toplevel(self.root)
        win.title(self.t("dlg_about_title"))
        win.transient(self.root)
        win.resizable(False, False)
        wrap = ttk.Frame(win)
        wrap.pack(fill=tk.BOTH, expand=True, padx=12, pady=(12, 6))
        body = tk.Text(wrap, width=88, height=28, wrap="word", bg="#fafbfc",
                       fg=TEXT, relief="flat", font=(self.tr.ui_font, 9), padx=10, pady=8)
        body.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb = ttk.Scrollbar(wrap, orient="vertical", command=body.yview)
        body.configure(yscrollcommand=vsb.set)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)
        body.insert("1.0", self.t("about_body"))
        body.configure(state="disabled")
        bar = ttk.Frame(win)
        bar.pack(fill=tk.X, padx=12, pady=(0, 12))
        ttk.Button(bar, text=self.t("dlg_ok"), command=win.destroy).pack(side=tk.RIGHT)
        win.bind("<Escape>", lambda e: win.destroy())

    # ------------------------------------------------------------ 语言切换
    def on_lang_change(self, _event=None):
        code = "en" if self.lang_var.get() == LANGUAGES["en"] else "zh"
        if code == self.tr.lang:
            return
        self.tr.set_lang(code)
        save_lang(code)
        self.root.after(40, self._rebuild_ui)

    def _rebuild_ui(self):
        """保留输入内容、勾选状态与日志，重建界面以刷新全部文案。"""
        old_log = ""
        try:
            old_log = self.log.get("1.0", tk.END)
        except Exception:
            pass
        old_info = self.info_var.get()
        key, args = self._info_key, self._info_args
        for w in self.root.winfo_children():
            w.destroy()
        self.root.title(self.t("app_title") + (f" · {VARIANT_TAG}" if VARIANT_TAG else ""))
        self._style()
        self._build(initial_log="\n".join(self.tr.backend(line) for line in old_log.splitlines()))
        self._set_busy(self.busy, self._paused)
        self._refresh_tree()
        if key:
            self.info_var.set(self.t(key, **args))
        else:
            self.info_var.set(self.tr.backend(old_info))
        self.login_state_var.set(
            self.t("logged_in_as", name=self.logged_user) if self.logged_user else self.t("not_logged_in"))

    def _set_info(self, key: str, **kwargs):
        self._info_key = key
        self._info_args = kwargs
        self.info_var.set(self.t(key, **kwargs))

    # ------------------------------------------------------------ 日志
    def _log(self, text: str):
        self.log.configure(state="normal")
        self.log.insert(tk.END, text + "\n")
        self.log.see(tk.END)
        self.log.configure(state="disabled")

    def _post(self, kind, *args):
        self.q.put((kind, args))

    def _poll(self):
        try:
            while True:
                kind, args = self.q.get_nowait()
                if kind == "log":
                    self._log(self.tr.backend(args[0]))
                elif kind == "files":
                    was_restore = self._restore_out_dir is not None
                    self._show_entries(args[0], args[1], args[2])
                    self._set_busy(False)
                    if was_restore:
                        self._restore_out_dir = None
                        if self.checked:
                            self.on_download()
                    elif ENABLE_PRECHECK and self.share and self.checked:
                        self._start_precheck(auto=True)
                elif kind in ("info", "status", "login_status"):
                    self._info_key = None
                    self.info_var.set(self.tr.backend(args[0]))
                    if kind == "login_status":
                        self._log("[i] " + self.tr.backend(args[0]))
                elif kind == "progress":
                    self._info_key = None
                    self.prog["value"] = args[0]
                    self.info_var.set(self.tr.backend(args[1]))
                elif kind == "alert":
                    self._set_busy(False)
                    messagebox.showerror(self.t("dlg_read_failed"), self.tr.backend(args[0]))
                elif kind == "cookie_result":
                    ok, name = args
                    if ok:
                        self.logged_user = name
                        self.login_state_var.set(self.t("logged_in_as", name=name))
                        messagebox.showinfo(self.t("dlg_baidu_check"), self.t("msg_cookie_valid", name=name))
                    else:
                        self.logged_user = ""
                        self.login_state_var.set(self.t("not_logged_in"))
                        messagebox.showerror(self.t("dlg_baidu_check"), self.tr.backend(name))
                elif kind == "login_state":
                    self.login_state_var.set(self.tr.backend(args[0]))
                elif kind == "login_result":
                    ok, name = args
                    self.btn_baidu_login.configure(state="normal")
                    if ok:
                        self.cookie_var.set(ok)
                        self.logged_user = name
                        self.login_state_var.set(self.t("logged_in_as", name=name))
                        self._set_info("msg_login_ok_info", name=name)
                        self._log(self.t("msg_login_ok_log", name=name))
                        messagebox.showinfo(self.t("dlg_baidu_login"), self.t("msg_login_ok_dialog", name=name))
                    else:
                        self._set_info("msg_login_not_done")
                        self._log(self.t("msg_login_error_log", reason=self.tr.backend(name)))
                        messagebox.showwarning(self.t("dlg_baidu_login"), self.tr.backend(name))
                elif kind == "cookie_autofill":
                    ck, name = args
                    if ck and not self.cookie_var.get().strip():
                        self.cookie_var.set(ck)
                        self.logged_user = name
                        self.login_state_var.set(self.t("logged_in_as", name=name))
                        self._set_info("msg_autofill_info", name=name)
                        self._log(self.t("msg_autofill_log", name=name))
                elif kind == "paused":
                    self._on_paused(*args)
                elif kind == "export_ready":
                    self._show_export_dialog(*args)
                elif kind == "precheck":
                    self._show_precheck(*args)
                elif kind == "heal_prompt":
                    self._show_heal_wizard(*args)
                elif kind == "heal_close":
                    self._close_heal_wizard()
                elif kind == "heal_cookie":
                    ck, who = args
                    self.cookie_var.set(ck)
                    self.logged_user = who
                    self.login_state_var.set(self.t("logged_in_as", name=who))
                    self._set_info("msg_login_ok_info", name=who)
                elif kind == "done":
                    self._finish(*args)
        except queue.Empty:
            pass
        self.root.after(80, self._poll)

    # ------------------------------------------------------------ 列表操作
    def _on_url_paste(self, _event=None):
        """粘贴后自动识别链接与提取码，下一帧回填。"""
        self.root.after(20, self._normalize_url_input)
        return None

    def _normalize_url_input(self):
        """把「链接 + 提取码」整段文本整理成带 ?pwd= 的标准分享链接。"""
        raw = self.url_var.get()
        url, pwd = normalize_share_text(raw)
        if not url or url == raw.strip():
            return False
        self.url_var.set(url)
        self._log(self.t("log_pwd_extracted", pwd=pwd) if pwd else self.t("log_url_extracted"))
        return True

    def on_list(self, is_restore=False):
        if not is_restore:
            # 手动列目录不沿用快照勾选，避免恢复残留导致误自动下载
            self._restore_checked = None
            self._restore_out_dir = None
        if self.busy:
            return
        self._normalize_url_input()
        url = self.url_var.get().strip()
        if not url:
            messagebox.showwarning(self.t("dlg_tip"), self.t("msg_paste_url"))
            return
        is_baidu = "pan.baidu.com" in url
        is_quark = "pan.quark.cn" in url
        if not (is_baidu or is_quark):
            messagebox.showerror(self.t("dlg_link_invalid"), self.t("msg_only_supported"))
            return
        self.mode = "baidu" if is_baidu else "quark"
        self._set_busy(True)
        self._set_info("msg_loading")
        self._log(self.t("msg_read_share", url=url))
        if is_baidu:
            threading.Thread(target=self._worker_list_baidu,
                             args=(url, self.cookie_var.get().strip()), daemon=True).start()
        else:
            threading.Thread(target=self._worker_list, args=(url,), daemon=True).start()

    def on_baidu_login(self):
        """弹出浏览器完成百度登录，自动取回 Cookie 并保存登录态。"""
        self.btn_baidu_login.configure(state="disabled")
        self._log("\n>>> " + self.t("btn_baidu_login") + "…")
        self._set_info("msg_opening_browser")
        threading.Thread(target=self._worker_baidu_login, daemon=True).start()

    def _worker_baidu_login(self):
        try:
            ck, who = baidu_login.launch_login(
                timeout=300,
                on_status=lambda msg: self._post("login_status", msg),
            )
            self._post("login_result", ck, who)
        except Exception as e:
            self._post("login_result", None, f"Login error: {str(e)[:160]}")

    def on_check_cookie(self):
        cookie = self.cookie_var.get().strip()
        if not cookie:
            messagebox.showwarning(self.t("dlg_tip"), self.t("msg_need_cookie"))
            return
        self._log("\n>>> " + self.t("check_login") + "…")
        threading.Thread(target=self._worker_check_cookie, args=(cookie,), daemon=True).start()

    def _worker_check_cookie(self, cookie):
        b = baidu_dl.BaiduShare("https://pan.baidu.com/s/1placeholder", cookie)
        ok, name = b.check_login()
        self._post("log", self.t("msg_cookie_check_log", tag="OK" if ok else "ERROR", name=name))
        self._post("cookie_result", ok, name)

    def _worker_list(self, url):
        try:
            qs = QuarkShare(url, verbose=False)
            qs.get_stoken()
            items = qs.tree()
            self.share = qs
            self._post("files", items, qs.title, qs.author)
            self._post("log", self.t("msg_share_title",
                                     title=qs.title or "(none)", author=qs.author or "(anonymous)",
                                     count=len(items)))
            self._post("info", self.t("msg_listed", count=len(items)))
        except Exception as e:
            self._post("log", f"[ERROR] {e}")
            self._post("info", self.t("msg_read_fail"))
            self._post("alert", str(e))

    def _worker_list_baidu(self, url, cookie):
        try:
            if not cookie:
                saved = baidu_login.saved_cookie_header()
                if saved:
                    ok, name = baidu_dl.BaiduShare(
                        "https://pan.baidu.com/s/1placeholder", saved
                    ).check_login()
                    if ok:
                        cookie = saved
                        self._post("cookie_autofill", cookie, name)
            items = None
            if cookie:
                b = baidu_dl.BaiduShare(url, cookie)
                ok, name = b.check_login()
                state = self.t("msg_baidu_logged_ok", name=name) if ok else name
                self._post("log", self.t("msg_baidu_state", state=state))
                if ok:
                    self._post("login_state", self.t("logged_in_as", name=name))
                    try:
                        items = b.tree()
                    except Exception as e:
                        self._post("log", self.t("msg_login_dir_fail", err=str(e)[:100]))
                else:
                    self._post("login_state", self.t("not_logged_in"))
                    self._post("log", self.t("msg_cookie_expired"))
            else:
                self._post("log", self.t("msg_guest_list"))
            if items is None:
                b = baidu_dl.BaiduShare(url, "")
                items = b.tree()
            self.share = b
            self._post("files", items, b.title, "")
            self._post("log", self.t("msg_share_title_baidu", title=b.title or "(none)", count=len(items)))
            self._post("info", self.t("msg_listed", count=len(items)))
        except Exception as e:
            self._post("log", f"[ERROR] {e}")
            self._post("info", self.t("msg_read_fail"))
            self._post("alert", str(e))

    def _show_entries(self, items, title, author):
        self.entries = items
        if self._restore_checked is not None:
            valid = {e["path"] for e in items if not e["is_dir"]}
            self.checked = set(self._restore_checked) & valid
            self._log(self.t("msg_restore_selected", count=len(self.checked)))
            self._restore_checked = None
        else:
            self.checked = {e["path"] for e in items if not e["is_dir"]}
        self._refresh_tree()

    def _refresh_tree(self):
        self.tree.delete(*self.tree.get_children())
        kw = self.filter_var.get().strip().lower()
        for e in self.entries:
            if kw and kw not in e["path"].lower():
                continue
            mark = "☑" if e["path"] in self.checked else "☐"
            size = "" if e["is_dir"] else human_size(e["size"])
            kind = self.t("kind_dir") if e["is_dir"] else self.t("kind_file")
            self.tree.insert("", tk.END, iid=e["path"],
                             values=(mark, e["path"], size, kind))
        self._update_stat()

    def _update_stat(self):
        files = [e for e in self.entries if not e["is_dir"] and e["path"] in self.checked]
        total = sum(e["size"] for e in files)
        self.stat_var.set(self.t("selected_stat", count=len(files), size=human_size(total)))

    def on_tree_click(self, event):
        if self.tree.identify_region(event.x, event.y) != "cell":
            return
        col = self.tree.identify_column(event.x)
        iid = self.tree.identify_row(event.y)
        if not iid:
            return
        if col == "#1" or event.type == "tk.DoubleClick":
            e = next((x for x in self.entries if x["path"] == iid), None)
            if not e or e["is_dir"]:
                return
            if iid in self.checked:
                self.checked.discard(iid)
                mark = "☐"
            else:
                self.checked.add(iid)
                mark = "☑"
            self.tree.set(iid, "sel", mark)
            self._update_stat()

    def on_select_all(self, selected: bool):
        kw = self.filter_var.get().strip().lower()
        for e in self.entries:
            if e["is_dir"]:
                continue
            if kw and kw not in e["path"].lower():
                continue
            if selected:
                self.checked.add(e["path"])
            else:
                self.checked.discard(e["path"])
        self._refresh_tree()

    def on_browse(self):
        d = filedialog.askdirectory(initialdir=self.out_dir.get() or None, title=self.t("dlg_choose_dir"))
        if d:
            self.out_dir.set(d)

    # ------------------------------------------------------------ 下载前体检
    @staticmethod
    def _fmt_eta(sec):
        if sec is None:
            return "?"
        s = int(sec)
        if s < 60:
            return f"{s}s"
        if s < 3600:
            return f"{s // 60}m {s % 60}s"
        return f"{s // 3600}h {(s % 3600) // 60}m"

    def on_precheck(self):
        if self.busy:
            return
        self._start_precheck(auto=False)

    def _start_precheck(self, auto=False):
        if not self.share:
            if not auto:
                messagebox.showwarning(self.t("dlg_tip"), self.t("msg_list_first"))
            return
        picked = [e for e in self.entries if not e["is_dir"] and e["path"] in self.checked]
        if not picked:
            if not auto:
                messagebox.showwarning(self.t("dlg_tip"), self.t("msg_pick_one"))
            return
        out = self.out_dir.get().strip() or os.path.dirname(os.path.abspath(__file__))
        workers, limit_kb = self._perf_opts()
        ck = self.cookie_var.get().strip()
        share = self.share
        if ck and isinstance(share, baidu_dl.BaiduShare) and ck != getattr(share, "cookie_str", ""):
            share.cookie_str = ck
            share.session.cookies.update(baidu_dl.parse_cookie(ck))
        self._set_info("status_prechecking")
        threading.Thread(target=self._worker_precheck,
                         args=(share, picked, out, workers, limit_kb, auto), daemon=True).start()

    def _worker_precheck(self, share, picked, out, workers, limit_kb, auto):
        res = run_precheck(share, picked, out, max_workers=workers,
                           limit_kb=limit_kb, cancel=self.cancel)
        self._post("precheck", res, auto)

    def _precheck_display(self, res):
        """把体检结构转成中英词条与摘要行。"""
        verdict_key = {
            "ok": "precheck_verdict_ok",
            "warn": "precheck_verdict_warn",
            "block": "precheck_verdict_block",
        }.get(res.get("verdict"), "precheck_verdict_ok")
        verdict = self.t(verdict_key)
        need, free = human_size(res.get("need", 0)), human_size(res.get("free", 0))
        lines = [
            self.t("precheck_space_low" if not res.get("space_ok") else "precheck_space",
                   need=need, free=free),
            self.t("precheck_auth_login" if res.get("auth_note") == "logged_in" else "precheck_auth_guest"),
        ]
        if res.get("direct_ok"):
            rng = self.t("precheck_range_yes" if res.get("range_ok") else "precheck_range_no")
            lines.append(self.t("precheck_direct_ok", code=res.get("status_code", 0), range=rng))
            if res.get("speed_bps", 0) > 0:
                lines.append(self.t("precheck_speed",
                                    speed=human_size(int(res["speed_bps"])) + "/s",
                                    eta=self._fmt_eta(res.get("eta_sec"))))
            else:
                lines.append(self.t("precheck_speed_unknown"))
        else:
            lines.append(self.t("precheck_direct_bad", msg=res.get("risk_msg") or "error"))
        if res.get("risk_state") == "captcha":
            lines.append(self.t("precheck_risk_captcha"))
        elif res.get("risk_state") == "degrade":
            lines.append(self.t("precheck_risk_degrade"))
        lines.append(self.t("precheck_recommend", workers=res.get("recommend_workers", 1)))
        short = (f"{need}/{free} · "
                 + (self.t("precheck_speed", speed=human_size(int(res.get("speed_bps", 0))) + "/s",
                           eta=self._fmt_eta(res.get("eta_sec")))
                    if res.get("speed_bps", 0) > 0 else self.t("precheck_speed_unknown")))
        return verdict, lines, short

    def _show_precheck(self, res, auto=False):
        self.precheck_result = res
        verdict, lines, short = self._precheck_display(res)
        self._log(self.t("log_precheck_done", verdict=verdict, detail=short))
        for line in lines:
            self._log("      " + line)
        self.info_var.set(f"{verdict} · {short}")
        self._info_key = None
        if not auto:
            win = tk.Toplevel(self.root)
            win.title(self.t("dlg_precheck_title"))
            win.transient(self.root)
            win.grab_set()
            win.configure(bg=BG)
            box = tk.Text(win, width=76, height=12, wrap="word", bg="#fafbfc",
                          fg=TEXT, relief="flat", font=(self.tr.ui_font, 9), padx=10, pady=8)
            box.pack(fill=tk.BOTH, expand=True, padx=12, pady=(12, 6))
            box.insert("1.0", verdict + "\n" + "\n".join(lines) + "\n")
            box.configure(state="disabled")
            bar = ttk.Frame(win, style="TFrame")
            bar.pack(fill=tk.X, padx=12, pady=(0, 12))
            ttk.Button(bar, text=self.t("dlg_ok"), style="Accent.TButton",
                       command=win.destroy).pack(side=tk.RIGHT)
            win.bind("<Escape>", lambda e: win.destroy())
        elif res.get("verdict") == "block":
            self._log("[!] " + verdict)

    # ------------------------------------------------------------ 验收报告
    def on_report(self):
        if not getattr(self, "last_report_path", ""):
            messagebox.showinfo(self.t("dlg_report_title"), self.t("msg_report_none"))
            return
        try:
            with open(self.last_report_path, encoding="utf-8") as f:
                content = f.read()
        except Exception as e:
            messagebox.showerror(self.t("dlg_report_title"), str(e))
            return
        win = tk.Toplevel(self.root)
        win.title(self.t("dlg_report_title"))
        win.transient(self.root)
        win.configure(bg=BG)
        win.geometry("780x460")
        box = tk.Text(win, wrap="none", bg="#fafbfc", fg=TEXT, relief="flat",
                      font=("Consolas", 9), padx=10, pady=8)
        box.pack(fill=tk.BOTH, expand=True, padx=12, pady=(12, 6))
        box.insert("1.0", content)
        box.configure(state="disabled")
        bar = ttk.Frame(win, style="TFrame")
        bar.pack(fill=tk.X, padx=12, pady=(0, 12))
        ttk.Button(bar, text=self.t("dlg_ok"), style="Accent.TButton",
                   command=win.destroy).pack(side=tk.RIGHT)
        if os.name == "nt":
            ttk.Button(bar, text=self.t("btn_save"),
                       command=lambda: os.startfile(os.path.dirname(self.last_report_path))
                       ).pack(side=tk.LEFT)
        win.bind("<Escape>", lambda e: win.destroy())

    # ------------------------------------------------------------ 下载
    def _set_busy(self, busy: bool, paused: bool = False):
        self.busy = busy
        self._paused = bool(busy and paused)
        if busy and not paused and self.keep_awake_var.get():
            self.sleep_guard.acquire()
        else:
            self.sleep_guard.release()
        self.btn_list.configure(state="disabled" if busy else "normal")
        self.btn_restore.configure(state="disabled" if busy else "normal")
        self.btn_export.configure(state="disabled" if busy else "normal")
        if hasattr(self, "btn_precheck"):
            self.btn_precheck.configure(state="disabled" if busy else "normal")
        if hasattr(self, "btn_report"):
            self.btn_report.configure(state="disabled" if busy else "normal")
        self.btn_download.configure(state="disabled" if busy else "normal")
        self.btn_pause.configure(state="normal" if busy else "disabled",
                                 text=self.t("resume") if self._paused else self.t("pause"))
        self.btn_cancel.configure(state="normal" if busy else "disabled")

    def on_pause_toggle(self):
        """暂停保留 .part 断点；再点一次则「继续」从断点接着下。"""
        if not self.busy:
            return
        if self._paused:
            self._resume_paused()
        else:
            self._pause_requested = True
            self.cancel.set()
            self._set_info("msg_pausing")

    def _resume_paused(self):
        ctx = self._pause_ctx
        if not ctx:
            self._set_busy(False)
            return
        picked = ctx["picked"]
        out = ctx["out_dir"]
        remain = [e for e in picked if not (
            os.path.exists(os.path.join(out, *[safe_name(p) for p in e["path"].split("/")]))
            and os.path.getsize(os.path.join(out, *[safe_name(p) for p in e["path"].split("/")])) == e["size"])]
        if not remain:
            self._pause_ctx = None
            self._set_busy(False)
            self._finish(0, 0, len(picked), out, [], out)
            return
        self.share = ctx["share"]
        self.url_var.set(ctx["url"])
        self.out_dir.set(out)
        self.mode = ctx["mode"]
        if ctx.get("cookie") and not self.cookie_var.get().strip():
            self.cookie_var.set(ctx["cookie"])
        self._pause_requested = False
        self.cancel.clear()
        self._set_busy(True, paused=False)
        self.prog["value"] = 0
        self._set_info("msg_resuming")
        self._log(self.t("msg_resume_download", count=len(remain)))
        workers, limit_kb = self._perf_opts()
        threading.Thread(target=self._worker_download, args=(
            remain, out, self.auto_retry_var.get(), self.parallel_var.get(),
            workers, limit_kb, ctx.get("url") or ""), daemon=True).start()

    def _perf_opts(self):
        """在主线程快照性能设置，避免后台线程读取 Tk 控件。"""
        try:
            workers = max(1, min(16, int(self.max_workers_var.get().strip())))
        except Exception:
            workers = 8
        try:
            limit_kb = max(0, min(1000000, int(float(self.speed_limit_var.get().strip() or 0))))
        except Exception:
            limit_kb = 0
        return workers, limit_kb

    def on_cancel(self):
        self._pause_requested = False
        self.cancel.set()
        if self._paused:
            # 已暂停状态下取消：释放界面，保留未完成快照供下次恢复
            self._pause_ctx = None
            self._set_busy(False)
            self._set_info("msg_cancelled")
            self._log(self.t("log_cancelled"))
            self._refresh_restore_btn()
        else:
            self._set_info("msg_cancelling")

    def _check_free_space(self, picked, out) -> bool:
        need = remaining_bytes(picked, os.path.abspath(out))
        if need <= 0:
            return True
        free = free_space(out)
        if free < need:
            msg = self.t("msg_disk_low", need=human_size(need), free=human_size(free))
            self._log("[!] " + msg)
            messagebox.showwarning(self.t("dlg_disk_low"), msg)
            return False
        return True

    def on_download(self):
        if self.busy:
            return
        if not self.share:
            messagebox.showwarning(self.t("dlg_tip"), self.t("msg_list_first"))
            return
        if self.mode == "baidu":
            ck = self.cookie_var.get().strip()
            if not ck:
                messagebox.showwarning(self.t("dlg_need_baidu_login"), self.t("msg_baidu_login_needed_body"))
                return
            if ck != getattr(self.share, "cookie_str", ""):
                self.share.cookie_str = ck
                self.share.session.cookies.update(baidu_dl.parse_cookie(ck))
        picked = [e for e in self.entries if not e["is_dir"] and e["path"] in self.checked]
        if not picked:
            messagebox.showwarning(self.t("dlg_tip"), self.t("msg_pick_one"))
            return
        out = self.out_dir.get().strip()
        if not out:
            messagebox.showwarning(self.t("dlg_tip"), self.t("msg_choose_dir"))
            return
        if not self._check_free_space(picked, out):
            return
        out_abs = os.path.abspath(out)
        self.cancel.clear()
        self._pause_requested = False
        self._pause_ctx = {
            "picked": picked, "out_dir": out_abs, "share": self.share,
            "url": self.url_var.get().strip(), "mode": self.mode,
            "cookie": self.cookie_var.get().strip(),
        }
        self._save_current_task(picked, out_abs)
        self._set_busy(True, paused=False)
        self.prog["value"] = 0
        self._log(self.t("msg_start_download", count=len(picked), out=out))
        workers, limit_kb = self._perf_opts()
        threading.Thread(target=self._worker_download, args=(
            picked, out_abs, self.auto_retry_var.get(), self.parallel_var.get(),
            workers, limit_kb, self.url_var.get().strip()), daemon=True).start()

    def _worker_download(self, picked, out_root, auto_retry=True, parallel=True,
                         max_workers=8, limit_kb=0, share_url=""):
        qs = self.share
        out_root = os.path.abspath(out_root)
        total_bytes = sum(e["size"] for e in picked)
        done_bytes = 0
        ok = fail = skip = 0
        done_map = {}
        failed = []
        limiter = RateLimiter(limit_kb * 1024)
        recorder = ReportRecorder(share_url, out_root, self.tr.lang) if ENABLE_REPORT else None
        self._post("log", self.t("log_perf", workers=max_workers,
                                 limit=self.t("limit_unlimited") if limit_kb <= 0
                                 else self.t("limit_value", limit=limit_kb)))

        for idx, e in enumerate(picked, 1):
            if self.cancel.is_set():
                self._post("log", self.t("log_cancelled"))
                break
            rel = e["path"]
            dest = os.path.join(out_root, *[safe_name(p) for p in rel.split("/")])
            pct = (done_bytes / total_bytes * 100) if total_bytes else 0
            self._post("progress", pct, f"[{idx}/{len(picked)}] {rel}")
            self._post("log", f"[{idx}/{len(picked)}] {rel}")

            if os.path.exists(dest) and os.path.getsize(dest) == e["size"]:
                dig, vok, vinfo = self._verify_existing(qs, e, dest)
                if vok is False:
                    # 已存在文件与服务端权威摘要不一致：丢弃后重新下载
                    self._post("log", self.t("log_verify_fail", info=vinfo))
                    try:
                        os.remove(dest)
                    except OSError:
                        pass
                else:
                    self._post("log", self.t("log_skip"))
                    if vok is True:
                        self._post("log", self.t("log_verify_ok", info=vinfo))
                    else:
                        self._post("log", self.t("log_verify_unver", info=vinfo))
                    done_map[e["fid"]] = dest
                    skip += 1
                    done_bytes += e["size"]
                    if recorder:
                        recorder.add(
                            rel, e["size"], e["size"], ok=True, skipped=True,
                            digest=dig, verify_ok=vok, verify_info=vinfo,
                            note=("已存在，摘要校验通过 / already present, digest verified"
                                  if vok is True else
                                  "已存在，未验证 / already present, unverified"))
                    continue

            base_done = done_bytes
            t_file = time.time()
            rec = {"digest": None, "verify_ok": None, "verify_info": ""}
            last_stat = {"t": time.time(), "bytes": 0, "speed": 0.0}

            def on_progress(written, tag=""):
                now = time.time()
                dt = now - last_stat["t"]
                if dt >= 0.8:
                    last_stat["speed"] = max(0.0, (written - last_stat["bytes"]) / dt)
                    last_stat["t"] = now
                    last_stat["bytes"] = written
                pct = min(100.0, (base_done + written) / total_bytes * 100) if total_bytes else 0
                label = (f"[{idx}/{len(picked)}] {rel}  {human_size(base_done + written)} / {human_size(total_bytes)}"
                         f"  ·  {human_size(int(last_stat['speed']))}/s")
                if tag:
                    label += f"  ·  {tag}"
                self._post("progress", pct, label)

            success = self._download_auto(qs, e, dest, e["size"], on_progress,
                                          auto_retry=auto_retry, parallel=parallel,
                                          max_workers=max_workers, limiter=limiter, record=rec)
            got = os.path.getsize(dest) if success and os.path.exists(dest) else (
                os.path.getsize(dest + ".part") if os.path.exists(dest + ".part") else 0)
            if recorder:
                recorder.add(rel, got, e["size"], ok=success, digest=rec["digest"],
                             verify_ok=rec["verify_ok"], verify_info=rec["verify_info"],
                             elapsed=time.time() - t_file)
            if success:
                done_map[e["fid"]] = dest
                ok += 1
                done_bytes += e["size"]
                self._post("log", self.t("log_ok_file", size=human_size(e["size"]), dest=dest))
            else:
                fail += 1
                failed.append(rel)
                self._post("log", self.t("log_fail_file"))

        if recorder and recorder.items:
            report_path = recorder.save()
            if report_path:
                self.last_report_path = report_path
                self._post("log", self.t("log_report_line", path=report_path))

        if self._pause_requested:
            self._post("paused", ok, fail, skip, out_root, failed, out_root)
        else:
            self._post("done", ok, fail, skip, out_root, failed, out_root)

    def _download_auto(self, qs, entry, dest, expect_size, progress_cb,
                       auto_retry=True, parallel=True, max_workers=8, limiter=None, record=None):
        """自动续连下载：每轮重新取直链，按 .part 已下字节 Range 续传；完成后校验服务端摘要。"""
        os.makedirs(os.path.dirname(os.path.abspath(dest)), exist_ok=True)
        part = dest + ".part"
        digest = [None]
        dl = requests.Session()
        dl.headers.update({"User-Agent": GUEST_UA, "Accept": "*/*"})
        # 百度登录态直链需带账号 Cookie 与 Referer，否则可能被 403 拒绝
        if isinstance(qs, baidu_dl.BaiduShare):
            dl.headers.update({"User-Agent": baidu_dl.UA, "Referer": qs.ref})
            dl.cookies.update(qs.session.cookies)
        max_attempts = 200 if auto_retry else quark_dl.MAX_RETRY
        stalled = 0
        last_have = -1

        for attempt in range(1, max_attempts + 1):
            if self.cancel.is_set():
                return False
            if isinstance(qs, baidu_dl.BaiduShare) and auto_retry:
                cd = self.risk_cooldown_until - time.time()
                if cd > 0:
                    if ENABLE_HEAL and not self._heal_active and self._heal_attempts < 2:
                        if self._heal_baidu_risk(qs):
                            dl.cookies.update(qs.session.cookies)
                            continue
                    msg = self.t("status_risk_cooldown", sec=int(cd), workers=self.risk_workers)
                    self._post("log", "    [i] " + msg)
                    self._post("status", msg)
                    if self.cancel.wait(min(cd, 30)):
                        return False
                    continue
            have = os.path.getsize(part) if os.path.exists(part) else 0
            if expect_size and have >= expect_size:
                self._on_baidu_progress(qs, full=True, max_workers=max_workers)
                return self._finalize_part(part, dest, digest, record)

            # 每轮重新取直链，解决百度/夸克直链过期问题
            try:
                url = qs.get_direct_url(entry["fid"], entry["tok"])
            except url_guard.BlockedURL as ex:
                msg = self.t("reason_blocked_host", msg=str(ex)[:120])
                self._post("log", self.t("msg_stop_direct", msg=msg))
                self._post("status", self.t("status_blocked_host", msg=msg))
                return False
            except Exception as ex:
                msg = str(ex)
                if any(k in msg for k in ("errno=-20", "验证码", "CAPTCHA")):
                    healed = self._on_baidu_risk(-20, qs)
                    if healed and ENABLE_HEAL and not self.cancel.is_set():
                        dl.cookies.update(qs.session.cookies)
                        continue
                elif isinstance(qs, baidu_dl.BaiduShare) and ("118" in msg or "违规" in msg):
                    self._on_baidu_risk(118, qs)
                if any(k in msg for k in ("41006", "分享不存在", "Share does not exist", "Cookie",
                                          "未登录", "Not logged in", "errno=-20", "验证码", "CAPTCHA")):
                    self._post("log", self.t("msg_stop_direct", msg=msg[:160]))
                    self._post("status", self.t("status_risk", msg=msg[:130]))
                    return False
                url = None
                reason = self.t("reason_get_direct", msg=msg[:100])
            else:
                reason = ""
            if isinstance(qs, baidu_dl.BaiduShare):
                dl.cookies.update(qs.session.cookies)

            if url and parallel and expect_size > 0:
                ok, reason, fatal = self._download_parallel(
                    dl, url, part, dest, have, expect_size, progress_cb,
                    workers=self._workers_for(qs, max_workers),
                    is_baidu=isinstance(qs, baidu_dl.BaiduShare),
                    limiter=limiter, digest=digest, record=record)
                if ok:
                    self._on_baidu_progress(qs, full=True, max_workers=max_workers)
                    return True
                have = os.path.getsize(part) if os.path.exists(part) else 0
                if fatal:
                    if reason.startswith(self.t("reason_blocked_host", msg="")):
                        self._post("log", self.t("msg_stop_direct", msg=reason))
                        self._post("status", self.t("status_blocked_host", msg=reason))
                    else:
                        self._post("log", self.t("msg_refused_direct", reason=reason))
                        self._post("status", self.t("status_refused_direct", reason=reason))
                    return False
                if isinstance(qs, baidu_dl.BaiduShare) and reason and any(
                        k in reason for k in ("118", "403", "违规")):
                    self._on_baidu_risk(118, qs)

            if url:
                start = have
                headers = {"Range": f"bytes={start}-"} if start > 0 else {}
                try:
                    with url_guard.guarded_get(dl, url, headers=headers,
                                               stream=True, timeout=(15, 90)) as r:
                        if digest[0] is None:
                            digest[0] = digest_from_headers(r.headers)
                        if r.status_code == 416:
                            if expect_size and have >= expect_size:
                                return self._finalize_part(part, dest, digest, record)
                            with url_guard.guarded_get(dl, url, stream=True,
                                                       timeout=(15, 90)) as r2:
                                r2.raise_for_status()
                                if digest[0] is None:
                                    digest[0] = digest_from_headers(r2.headers)
                                if self._write_stream(r2, part, dest, 0, "wb", expect_size,
                                                      progress_cb, limiter=limiter, digest=digest):
                                    self._on_baidu_progress(qs, full=True, max_workers=max_workers)
                                    return True
                            reason = self.t("reason_no_resume")
                        else:
                            if r.status_code == 403:
                                body = url_guard.read_prefix(r, 400)
                                m = re.search(r'error_code["\']?\s*[:=]\s*["\']?(\d+)', body)
                                code = m.group(1) if m else ""
                                reason = self.t("reason_http403", code=code)
                                if isinstance(qs, baidu_dl.BaiduShare) and code in ("31360", "31361", "31064"):
                                    self._post("log", self.t("msg_refused_direct", reason=reason))
                                    self._post("status", self.t("status_refused_direct", reason=reason))
                                    return False
                            r.raise_for_status()
                            cr = r.headers.get("Content-Range", "")
                            # 请求续传但服务端返回 200 或起始位置不符，必须覆盖/截断，避免损坏
                            if start > 0 and (r.status_code != 206 or
                                              (cr and not cr.strip().startswith(f"bytes {start}-"))):
                                m = re.match(r"bytes\s+(\d+)-", cr.strip())
                                start = int(m.group(1)) if m else 0
                                if start > 0 and start < have:
                                    with open(part, "r+b") as f:
                                        f.truncate(start)
                                mode = "wb" if start == 0 else "ab"
                            else:
                                mode = "ab" if start > 0 else "wb"
                            if self._write_stream(r, part, dest, start, mode, expect_size,
                                                  progress_cb, limiter=limiter, digest=digest):
                                self._on_baidu_progress(qs, full=True, max_workers=max_workers)
                                return True
                            reason = self.t("reason_stream_end")
                except url_guard.BlockedURL as e:
                    msg = self.t("reason_blocked_host", msg=str(e)[:120])
                    self._post("log", self.t("msg_stop_direct", msg=msg))
                    self._post("status", self.t("status_blocked_host", msg=msg))
                    return False
                except Exception as e:
                    reason = str(e)[:120]

            if not auto_retry or self.cancel.is_set():
                return False

            # 连续多轮毫无进展（如直链持续失效/Cookie 过期）则停止，避免无限空转
            if have == last_have:
                stalled += 1
            else:
                stalled = 0
                self._on_baidu_progress(qs)
            last_have = have
            if stalled >= 6:
                self._post("log", self.t("log_stalled", count=stalled, reason=reason))
                self._post("status", self.t("status_stalled"))
                return False

            delay = min(30, 1.5 * attempt) * (1 + 0.5 * self.risk_level)
            self._post("log", self.t("log_retry", attempt=attempt,
                                     have=human_size(have), reason=reason, delay=f"{delay:.0f}"))
            pct = min(100.0, have / expect_size * 100) if expect_size else 0
            self._post("progress", pct, self.t("status_retry", attempt=attempt,
                                               have=human_size(have), reason=reason[:110],
                                               delay=f"{delay:.0f}"))
            if self.cancel.wait(delay):
                return False
        return False

    def _workers_for(self, qs, max_workers=8):
        """按平台与风控状态选择分块并发数；用户设置的上限作为天花板。"""
        cap = max(1, min(16, int(max_workers or 8)))
        return min(self.risk_workers, cap) if isinstance(qs, baidu_dl.BaiduShare) else cap

    def _on_baidu_risk(self, kind, qs):
        """百度风控自适应：118 降级降并发，-20 冷却；自愈版额外拉起安全验证向导。"""
        if not isinstance(qs, baidu_dl.BaiduShare):
            return False
        old = self.risk_workers
        if kind == -20:
            self.risk_level = 3
            self.risk_workers = 2
            self.risk_cooldown_until = time.time() + 90
            if ENABLE_HEAL:
                return self._heal_baidu_risk(qs)
            self._post("log", self.t("log_risk_captcha", sec=90))
            return False
        self.risk_118_streak += 1
        self.risk_level = 1 if self.risk_118_streak == 1 else 2
        self.risk_workers = 4 if self.risk_level == 1 else 2
        if self.risk_workers != old:
            self._post("log", self.t("log_risk_downgrade", old=old, new=self.risk_workers))
        return False

    def _heal_baidu_risk(self, qs):
        """风控自愈向导：打开 Edge 让本人完成百度安全验证，回读新 Cookie 后接着 .part 续传。"""
        if not ENABLE_HEAL or not isinstance(qs, baidu_dl.BaiduShare):
            return False
        if self._heal_active or self._heal_attempts >= 2 or self.cancel.is_set():
            return False
        self._heal_active = True
        self._heal_attempts += 1
        self._heal_done.clear()
        try:
            self._post("log", self.t("log_heal_start"))
            self._post("status", self.t("status_heal_wait"))
            self._post("heal_prompt", self.t("msg_heal_start"))
            ck, who = baidu_login.launch_verify_wizard(
                timeout=300,
                on_status=lambda msg: self._post("login_status", msg),
                confirm_event=self._heal_done,
                cancel_event=self.cancel,
                open_url=self.url_var.get().strip() or "https://pan.baidu.com/disk/main",
            )
            if ck:
                qs.cookie_str = ck
                qs.session.cookies.update(baidu_dl.parse_cookie(ck))
                self.risk_cooldown_until = 0.0
                self.risk_workers = 8
                self.risk_level = 0
                self.risk_118_streak = 0
                self._post("heal_cookie", ck, who)
                self._post("log", "[HEAL] " + self.t("msg_heal_ok"))
                return True
            self._post("log", "[HEAL] " + self.t("msg_heal_fail", reason=self.tr.backend(who)))
            return False
        finally:
            self._heal_active = False
            self._post("heal_close")

    def _show_heal_wizard(self, msg):
        """非模态提示窗：Edge 验证页在前台，用户完成后点按钮置位 _heal_done。"""
        self._close_heal_wizard()
        win = tk.Toplevel(self.root)
        win.title(self.t("dlg_heal_title"))
        win.transient(self.root)
        win.configure(bg=BG)
        ttk.Label(win, text=msg, wraplength=440, justify=tk.LEFT,
                  background=BG, foreground=TEXT).pack(anchor="w", padx=14, pady=(14, 8))
        bar = ttk.Frame(win, style="TFrame")
        bar.pack(fill=tk.X, padx=14, pady=(0, 14))
        ttk.Button(bar, text=self.t("btn_heal_done"), style="Accent.TButton",
                   command=lambda: self._heal_done.set()).pack(side=tk.RIGHT)
        ttk.Button(bar, text=self.t("cancel"),
                   command=lambda: (self.cancel.set(), self._heal_done.set())
                   ).pack(side=tk.RIGHT, padx=(0, 8))
        win.update_idletasks()
        x = self.root.winfo_x() + (self.root.winfo_width() - win.winfo_width()) // 2
        y = self.root.winfo_y() + (self.root.winfo_height() - win.winfo_height()) // 2
        win.geometry(f"+{max(0, x)}+{max(0, y)}")
        self._heal_win = win

    def _close_heal_wizard(self):
        win = getattr(self, "_heal_win", None)
        if win is not None:
            try:
                win.destroy()
            except Exception:
                pass
            self._heal_win = None

    def _on_baidu_progress(self, qs, full=False, max_workers=8):
        """下载有进展时逐步恢复并发档位；恢复不超过用户设定的连接上限。"""
        if not isinstance(qs, baidu_dl.BaiduShare):
            return
        cap = max(1, min(16, int(max_workers or 8)))
        self.risk_118_streak = 0
        if self.risk_workers > cap:
            self.risk_workers = cap
        elif self.risk_workers < cap:
            self.risk_workers = cap if (full or self.risk_workers >= 4) else min(4, cap)
            self.risk_level = 0 if self.risk_workers >= min(8, cap) else 1
            self._post("log", self.t("log_risk_recover", workers=self.risk_workers))

    def _verify_existing(self, qs, entry, dest):
        """按服务端权威摘要复核已存在的同大小文件，返回 (digest, verify_ok, info)。

        仅发 Range: bytes=0-0 探测响应头，不重新下行文件内容；取得摘要后用
        verify_digest 与本地文件比对。无法取得摘要或无法计算时 verify_ok=None。
        """
        try:
            url = qs.get_direct_url(entry["fid"], entry["tok"])
        except url_guard.BlockedURL as ex:
            return None, None, f"blocked: {str(ex)[:80]}"
        except Exception as ex:
            return None, None, f"probe: {str(ex)[:80]}"
        if not url:
            return None, None, "no direct url"
        dig = None
        try:
            sess = requests.Session()
            if isinstance(qs, baidu_dl.BaiduShare):
                sess.headers.update({"User-Agent": baidu_dl.UA, "Referer": qs.ref})
                sess.cookies.update(qs.session.cookies)
            else:
                sess.headers.update({"User-Agent": GUEST_UA, "Accept": "*/*"})
            with url_guard.guarded_get(sess, url, headers={"Range": "bytes=0-0"},
                                       stream=True, timeout=(15, 30)) as r:
                dig = digest_from_headers(r.headers)
        except Exception as ex:
            return None, None, f"probe: {str(ex)[:80]}"
        ok, info = verify_digest(dest, dig)
        return dig, ok, info

    def _finalize_part(self, part, dest, digest, record=None):
        """校验服务端权威摘要（OSS CRC64 / 百度 MD5 / CRC32）后落盘。"""
        if record is not None:
            record["digest"] = digest[0] if digest else None
        ok, info = verify_digest(part, digest[0] if digest else None)
        if record is not None:
            record["verify_ok"] = ok
            record["verify_info"] = info
        if ok is False:
            try:
                os.remove(part)
            except OSError:
                pass
            self._post("log", self.t("log_verify_fail", info=info))
            return False
        if ok is None:
            self._post("log", self.t("log_verify_unver", info=info))
        elif info:
            self._post("log", self.t("log_verify_ok", info=info))
        os.replace(part, dest)
        return True

    def _download_parallel(self, dl, url, part, dest, have, expect_size, progress_cb,
                           workers=8, block_size=2 * 1024 * 1024, is_baidu=False,
                           limiter=None, digest=None, record=None):
        """多路 Range 分块并发写入同一 .part（夸克 / 百度通用），返回 (完成, 原因, 是否致命)。"""
        import concurrent.futures

        # 确保 .part 存在且长度正好等于续传起点 have
        with open(part, "ab"):
            pass
        if os.path.getsize(part) != have:
            with open(part, "r+b") as f:
                f.truncate(have)
        remain = expect_size - have
        if remain <= 0:
            return self._finalize_part(part, dest, digest, record), "", False
        blocks = []
        for i in range((remain + block_size - 1) // block_size):
            st = have + i * block_size
            en = min(expect_size - 1, st + block_size - 1)
            blocks.append((st, en))

        done = set()
        lock = threading.Lock()
        written = [0]
        abort = threading.Event()
        fatal = [""]
        reason = [""]
        fallback = [False]

        class Fatal(Exception):
            pass

        def fetch(idx, st, en):
            ss = requests.Session()
            ss.headers.update(dict(dl.headers))
            ss.cookies.update(dl.cookies)
            try:
                if abort.is_set() or self.cancel.is_set():
                    return
                with url_guard.guarded_get(ss, url, headers={"Range": f"bytes={st}-{en}"},
                                           stream=True, timeout=(15, 90)) as r:
                    if r.status_code == 403:
                        body = url_guard.read_prefix(r, 400)
                        m = re.search(r'error_code["\']?\s*[:=]\s*["\']?(\d+)', body)
                        code = m.group(1) if m else ""
                        if is_baidu and code in ("31360", "31361", "31064"):
                            raise Fatal(self.t("reason_http403", code=code))
                        raise RuntimeError(self.t("reason_http403", code=code))
                    if digest and digest[0] is None:
                        digest[0] = digest_from_headers(r.headers)
                    if r.status_code != 206:
                        if r.status_code == 200:
                            fallback[0] = True
                        raise RuntimeError(self.t("reason_chunk_http", code=r.status_code))
                    cr = r.headers.get("Content-Range", "").strip()
                    m = re.match(r"bytes\s+(\d+)-", cr)
                    if not m or int(m.group(1)) != st:
                        raise RuntimeError(self.t("reason_chunk_range"))
                    with open(part, "r+b") as f:
                        f.seek(st)
                        for ch in r.iter_content(quark_dl.CHUNK):
                            if abort.is_set() or self.cancel.is_set():
                                return
                            if ch:
                                if limiter is not None:
                                    limiter.consume(len(ch), self.cancel)
                                f.write(ch)
                                with lock:
                                    written[0] += len(ch)
                                    progress_cb(min(expect_size, have + written[0]))
            except url_guard.BlockedURL as e:
                fatal[0] = self.t("reason_blocked_host", msg=str(e)[:120])
                abort.set()
            except Fatal as e:
                fatal[0] = str(e)
                abort.set()
            except Exception as e:
                with lock:
                    if not reason[0]:
                        reason[0] = str(e)[:120]
                abort.set()
            else:
                with lock:
                    done.add(idx)

        with concurrent.futures.ThreadPoolExecutor(max_workers=min(workers, len(blocks))) as pool:
            futs = [pool.submit(fetch, i, st, en) for i, (st, en) in enumerate(blocks)]
            for fut in concurrent.futures.as_completed(futs):
                try:
                    fut.result()
                except Exception:
                    abort.set()

        if fatal[0] and not fallback[0]:
            return False, fatal[0], True
        if fallback[0]:
            # 服务端忽略 Range，回到单线程路径
            return False, "FALLBACK_SINGLE", False

        # 只保留从 have 开始的连续已完成前缀，截断空洞，保证续传文件完整
        k = 0
        while k < len(blocks) and k in done:
            k += 1
        keep = have + sum(en - st + 1 for st, en in blocks[:k])
        with open(part, "r+b") as f:
            f.truncate(keep)

        if k == len(blocks) and keep == expect_size:
            return self._finalize_part(part, dest, digest, record), "", False
        return False, reason[0] or self.t("reason_partial", size=human_size(keep)), False

    def _write_stream(self, resp, part, dest, start, mode, expect_size, progress_cb,
                      limiter=None, digest=None):
        written = start
        with open(part, mode) as f:
            for chunk in resp.iter_content(quark_dl.CHUNK):
                if self.cancel.is_set():
                    return False
                if chunk:
                    if limiter is not None:
                        limiter.consume(len(chunk), self.cancel)
                    f.write(chunk)
                    written += len(chunk)
                    progress_cb(written)
        got = os.path.getsize(part)
        if expect_size and got != expect_size:
            # 保留 .part 供下一轮续连；超出预期则截断
            if got > expect_size:
                with open(part, "r+b") as f:
                    f.truncate(expect_size)
            return False
        return self._finalize_part(part, dest, digest, record)

    # ------------------------------------------------------------ 导出直链 / 命令
    @staticmethod
    def _q(s):
        """把值包成安全 shell 双引号字符串：转义反斜、双引号、$、`、! 与换行，
        避免分享方控制的文件名在导出命令被运行时注入命令。"""
        t = str(s).replace("\r", " ").replace("\n", " ")
        for ch in ("\\", '"', "$", "`", "!"):
            t = t.replace(ch, "\\" + ch)
        return '"' + t + '"'

    @staticmethod
    def _safe_export_name(s):
        """导出命令中的文件名白名单：仅保留字母数字（含中文）与空格 . _ - ( ) [ ] + , @ #，
        其它 shell / PowerShell 元字符（$ ` ' " & | ; < > 等）一律替换为 _，
        防止分享方控制的文件名在导出命令被粘贴到 PowerShell / POSIX shell 时注入。"""
        out = []
        for ch in str(s):
            if ch.isalnum() or ch in " ._-()[]+,@#":
                out.append(ch)
            else:
                out.append("_")
        r = "".join(out).strip()
        return r or "file"

    def _export_headers(self):
        """导出命令所需的请求头（百度登录态必须携带 Cookie / Referer）。"""
        if isinstance(self.share, baidu_dl.BaiduShare):
            return [
                ("User-Agent", baidu_dl.UA),
                ("Referer", getattr(self.share, "ref", "")),
                ("Cookie", self.cookie_var.get().strip()),
            ]
        return [("User-Agent", GUEST_UA)]

    def _format_export(self, pairs, fmt):
        headers = [(k, v) for k, v in self._export_headers() if v]
        lines = [
            "# 仅官方域名直链（导出前已通过本器白名单校验）；导出命令已禁用自动跟随跳转"
            "（curl 不带 -L，aria2c --max-redirect=0），不会跟随白名单外的跳转目标；"
            "百度直链若需 302 跳转则无法用导出命令下载，请用本器下载。",
            "# Official-domain links only (allowlist-checked by this app); exported commands do not follow redirects "
            "(curl without -L, aria2c --max-redirect=0); Baidu links requiring a 302 cannot be fetched by exported "
            "commands - use this app instead.",
        ]
        for path, url in pairs:
            name = os.path.basename(path)
            out_name = self._safe_export_name(name)
            if fmt == "urls":
                lines.append(f"# {path}")
                lines.append(url)
            elif fmt in ("aria2", "aria2c"):
                parts = ["aria2c", "-c", "-x8", "-s8", "--max-redirect=0",
                         f"--out={self._q(out_name)}"]
                for k, v in headers:
                    parts.append(f'--header={self._q(k + ": " + v)}')
                parts.append(self._q(url))
                lines.append(" ".join(parts))
            else:
                parts = ["curl", "-C", "-", "-o", self._q(out_name)]
                for k, v in headers:
                    parts.extend(["-H", self._q(k + ": " + v)])
                parts.append(self._q(url))
                lines.append(" ".join(parts))
        return "\n".join(lines) + "\n"

    def on_export(self):
        if self.busy:
            return
        if not self.share:
            messagebox.showwarning(self.t("dlg_tip"), self.t("msg_list_first"))
            return
        picked = [e for e in self.entries if not e["is_dir"] and e["path"] in self.checked]
        if not picked:
            messagebox.showwarning(self.t("dlg_tip"), self.t("msg_pick_one"))
            return
        self._set_info("status_exporting")
        self._log(self.t("log_export_start", count=len(picked)))
        threading.Thread(target=self._worker_export, args=(picked,), daemon=True).start()

    def _worker_export(self, picked):
        pairs, errs = [], []
        for e in picked:
            try:
                url = self.share.get_direct_url(e["fid"], e["tok"])
                pairs.append((e["path"], url))
            except Exception as ex:
                errs.append(f"{e['path']}: {str(ex)[:100]}")
        self._post("export_ready", pairs, errs)

    def _show_export_dialog(self, pairs, errs):
        if not pairs:
            err = "; ".join(errs)[:220]
            self._set_info("msg_export_failed", err=err)
            messagebox.showerror(self.t("dlg_export_failed"),
                                 self.t("msg_export_failed", err=err))
            return
        self._set_info("msg_export_done", count=len(pairs))
        self._log(self.t("msg_export_done", count=len(pairs)))
        if errs:
            self._log("[!] " + "; ".join(errs)[:220])

        win = tk.Toplevel(self.root)
        win.title(self.t("dlg_export_title"))
        win.transient(self.root)
        win.grab_set()
        win.configure(bg=BG)
        win.geometry("760x440")
        F = self.tr.ui_font

        top = ttk.Frame(win, style="Card.TFrame")
        top.pack(fill=tk.X, padx=12, pady=(12, 6))
        ttk.Label(top, text=self.t("export_format"), style="TLabel").pack(side=tk.LEFT)
        fmt_var = tk.StringVar(value=self.t("export_fmt_urls"))
        fmts = [self.t("export_fmt_urls"), self.t("export_fmt_aria2"), self.t("export_fmt_curl")]
        combo = ttk.Combobox(top, textvariable=fmt_var, values=fmts, state="readonly", width=26)
        combo.pack(side=tk.LEFT, padx=(4, 0))

        box = tk.Text(win, height=14, bg="#fafbfc", fg=TEXT, relief="flat",
                      font=("Consolas", 9), wrap="none")
        box.pack(fill=tk.BOTH, expand=True, padx=12, pady=(0, 6))

        def refresh():
            label = fmt_var.get()
            fmt = ("urls" if label == fmts[0] else "aria2" if label == fmts[1] else "curl")
            box.delete("1.0", tk.END)
            box.insert("1.0", self._format_export(pairs, fmt))
        combo.bind("<<ComboboxSelected>>", lambda _e: refresh())
        refresh()

        ttk.Label(win, text=self.t("msg_export_warn"), style="CardSub.TLabel",
                  wraplength=730, justify=tk.LEFT).pack(anchor="w", padx=12, pady=(0, 6))

        btns = ttk.Frame(win, style="TFrame")
        btns.pack(fill=tk.X, padx=12, pady=(0, 12))

        def copy():
            self.root.clipboard_clear()
            self.root.clipboard_append(box.get("1.0", tk.END).rstrip("\n"))
            self._log(self.t("msg_export_copied"))

        def save():
            path = filedialog.asksaveasfilename(
                parent=win, title=self.t("dlg_export_title"),
                defaultextension=".txt", filetypes=[("Text", "*.txt"), ("All", "*.*")])
            if path:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(box.get("1.0", tk.END))
                self._log(self.t("msg_export_saved", path=path))

        ttk.Button(btns, text=self.t("btn_save"), command=save).pack(side=tk.LEFT)
        ttk.Button(btns, text=self.t("btn_copy"), command=copy).pack(side=tk.LEFT, padx=(8, 0))
        ttk.Button(btns, text=self.t("dlg_ok"), style="Accent.TButton",
                   command=win.destroy).pack(side=tk.RIGHT)
        win.bind("<Escape>", lambda _e: win.destroy())

    def _on_paused(self, ok, fail, skip, out_root, failed=None, out=None):
        """暂停：保留 .part 与快照中剩余文件，界面切到「继续」状态，不弹完成框。"""
        self._close_heal_wizard()
        self._heal_attempts = 0
        self._set_busy(True, paused=True)
        ctx = self._pause_ctx or {}
        picked = ctx.get("picked") or []
        remain = []
        for e in picked:
            dest = os.path.join(out_root, *[safe_name(p) for p in e["path"].split("/")])
            if not (os.path.exists(dest) and os.path.getsize(dest) == e["size"]):
                remain.append(e["path"])
        url = ctx.get("url") or self.url_var.get().strip()
        key = os.path.normcase(os.path.abspath(out or out_root))
        tasks = _load_tasks()
        for t in tasks:
            saved = t.get("out_dir") or ""
            if t.get("url") == url and os.path.normcase(os.path.abspath(saved)) == key:
                t["checked"] = remain
                t["updated_at"] = int(time.time())
        _save_tasks(tasks)
        self._refresh_restore_btn()
        msg = self.t("msg_download_paused", done=ok + skip, left=len(remain))
        self._info_key = None
        self.info_var.set(msg)
        self._log("[PAUSE] " + msg)

    def _finish(self, ok, fail, skip, out_root, failed=None, out=None):
        self._close_heal_wizard()
        self._heal_attempts = 0
        self._pause_ctx = None
        self._pause_requested = False
        self._set_busy(False)
        url = self.url_var.get().strip()
        key = os.path.normcase(os.path.abspath(out or out_root))
        tasks = _load_tasks()

        def same(t):
            saved = t.get("out_dir") or ""
            return (t.get("url") == url and
                    os.path.normcase(os.path.abspath(saved)) == key)

        if fail == 0:
            tasks = [t for t in tasks if not same(t)]
        elif failed:
            for t in tasks:
                if same(t):
                    t["checked"] = failed
                    t["updated_at"] = int(time.time())
        _save_tasks(tasks)
        self._refresh_restore_btn()
        msg = self.t("msg_download_done", ok=ok, fail=fail, skip=skip, out=out_root)
        self._info_key = None
        self.info_var.set(msg)
        self._log("[DONE] " + msg)
        self.prog["value"] = 100.0 if ok or skip else 0
        if self.notify_var.get():
            show_toast(self.root, self.t("dlg_download_done"),
                       self.t("msg_notify_done", ok=ok, fail=fail, skip=skip))
        else:
            messagebox.showinfo(self.t("dlg_download_done"), msg)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Quark / Baidu Netdisk Direct Downloader (GUI)")
    parser.add_argument("--lang", default=None, help="Interface language: zh or en (default: auto-detect)")
    args = parser.parse_args(argv)
    lang = normalize_lang(args.lang) or None
    root = tk.Tk()
    App(root, lang=lang)
    root.mainloop()


if __name__ == "__main__":
    main()
