# -*- coding: utf-8 -*-
"""微信文档管理器 —— 零依赖单文件本地 Web 应用

功能：
  1. 管理已整理文件：浏览、搜索、按类型/月份筛选、打开、复制路径
  2. 扫描归类新文件：自动探测微信源目录，按 sha256 找出未归类的新文件，一键归类

设计：Python 标准库 HTTP 服务器 + 内嵌单文件 HTML，无第三方依赖，无外部资源。
安全：仅绑定 127.0.0.1；归类为复制，不删除源文件；删除走系统回收站。
"""
import os
import sys
import json
import hashlib
import shutil
import ctypes
import threading
import webbrowser
import subprocess
from ctypes import wintypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs, unquote
from datetime import datetime

import i18n  # 与 GUI 共用同一套语言包（zh / en）

# ---------------- 配置 ----------------
CONFIG_PATH = os.path.join(os.path.expanduser("~"), ".wechat_file_organizer_config.json")
HOST = "127.0.0.1"
PORT = 8765

CATEGORIES = {
    "documents": ["pdf", "doc", "docx", "xls", "xlsx", "ppt", "pptx", "txt",
                  "md", "csv", "rtf", "wps", "ofd", "pages", "key", "numbers",
                  "epub", "mobi"],
    "images":    ["png", "jpg", "jpeg", "gif", "bmp", "webp", "heic", "tiff",
                  "tif", "svg"],
    "archives":  ["zip", "rar", "7z", "tar", "gz", "tgz", "bz2", "xz", "zst"],
    "videos":    ["mp4", "mov", "avi", "mkv", "wmv", "flv", "webm", "m4v"],
    "audio":     ["mp3", "wav", "m4a", "aac", "flac", "ogg", "wma"],
    "others":    [],
}
CAT_ZH = {"documents": "文档", "images": "图片", "archives": "压缩包",
          "videos": "视频", "audio": "音频", "others": "其他"}
EXT_TO_CAT = {e: c for c, exts in CATEGORIES.items() for e in exts}
SKIP_EXT = {"dat", "tmp", "temp", "bak", "ini", "db", "log"}
SYSTEM_DIRS = {"all_users", "db_storage", "apm_record", "business", "resource",
               "cache", "backup", "temp", "tmp", "logs", "log", "config",
               "mmkv", "thumb", "thumbs", ".thumbnails", "favorite", "emoticon",
               "sns", "xweb", "xeditor", "migrate", "InputTemp", "MsgAttach"}


def load_config():
    cfg = {"dest_dir": os.path.join(os.path.expanduser("~"), "Desktop", "微信文件整理"),
           "scheme": "type"}
    try:
        if os.path.exists(CONFIG_PATH):
            with open(CONFIG_PATH, encoding="utf-8") as f:
                cfg.update(json.load(f))
    except Exception:
        pass
    return cfg


CFG = load_config()

# 语言偏好与 GUI 共用 config 的 lang 字段；未设置时按系统语言自动探测
i18n.set_lang(i18n.normalize(CFG.get("lang") or "") or i18n.detect_lang())


def dest_dir():
    d = CFG.get("dest_dir")
    if d and os.path.isabs(d):
        return d
    return os.path.join(os.path.expanduser("~"), "Desktop", "微信文件整理")


def save_config():
    """把当前 CFG 原子写回配置文件。"""
    tmp = CONFIG_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(CFG, f, ensure_ascii=False, indent=2)
    os.replace(tmp, CONFIG_PATH)


def validate_new_dest(raw):
    """校验用户输入的新归类目录，返回 (规范路径, 错误串)。"""
    if not isinstance(raw, str) or not raw.strip():
        return None, i18n.t("web.err_empty_path")
    p = os.path.abspath(os.path.expanduser(os.path.expandvars(raw.strip())))
    old = os.path.abspath(dest_dir())
    if p == old:
        return None, i18n.t("web.err_same_path")
    # 绝对路径 + 非根目录
    if os.path.dirname(p) == p:
        return None, i18n.t("web.err_root")
    # 不能是旧目录的子目录或父目录（避免迁移时自我嵌套/覆盖）
    try:
        common = os.path.commonpath([old, p])
        if common == p or common == old:
            return None, i18n.t("web.err_nested")
    except ValueError:
        return None, i18n.t("web.err_cross_drive")
    # 系统敏感目录
    low = p.lower()
    banned = [os.path.expanduser("~").lower(),
              os.path.join(os.environ.get("SystemRoot", "C:\\Windows"), "").lower()]
    for b in banned:
        if low.rstrip("\\") == b.rstrip("\\"):
            return None, i18n.t("web.err_home")
    # 不能设为微信源目录本身
    for root in detect_sources():
        if low.rstrip("\\") == os.path.abspath(root).lower().rstrip("\\"):
            return None, i18n.t("web.err_source")
    return p, None


def migrate_dest(new_dir):
    """把旧归类目录的文件迁移到新目录，返回统计。失败时尽量回滚。"""
    old = os.path.abspath(dest_dir())
    new = os.path.abspath(new_dir)
    files = []
    for dp, ds, fs in os.walk(old) if os.path.isdir(old) else []:
        for fn in fs:
            full = os.path.join(dp, fn)
            files.append((os.path.relpath(full, old), full))
    moved = skipped = 0
    errors = []
    done = []  # (src, dst) 已移动的，用于回滚
    try:
        os.makedirs(new, exist_ok=True)
        for rel, src in files:
            dst = os.path.join(new, rel)
            try:
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                if os.path.exists(dst):
                    if sha256(dst) == sha256(src):
                        skipped += 1
                        continue
                    base, ext = os.path.splitext(dst)
                    i = 1
                    while os.path.exists(f"{base} ({i}){ext}"):
                        i += 1
                    dst = f"{base} ({i}){ext}"
                shutil.move(src, dst)
                done.append((src, dst))
                moved += 1
            except Exception as e:
                errors.append(f"{rel}: {e}")
        if errors:
            raise RuntimeError(i18n.t("web.err_migrate_rolled_back"))
        # 提交新配置（最后一步，配置只在迁移成功后才改变）
        CFG["dest_dir"] = new
        save_config()
    except Exception as e:
        # 回滚已移动的文件
        rb_err = []
        for src, dst in reversed(done):
            try:
                os.makedirs(os.path.dirname(src), exist_ok=True)
                shutil.move(dst, src)
            except Exception as re:
                rb_err.append(str(re))
        if not errors:
            errors.append(str(e))
        if rb_err:
            errors.append(i18n.t("web.err_rollback_incomplete").format(err="; ".join(rb_err[:3])))
        return {"ok": False, "moved": 0, "skipped": 0, "errors": errors}
    return {"ok": True, "moved": moved, "skipped": skipped, "errors": [],
            "old": old, "new": new, "files": len(files)}


# ---------------- 工具函数 ----------------
def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def human(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} TB"


def category_of(path):
    ext = os.path.splitext(path)[1].lstrip(".").lower()
    return EXT_TO_CAT.get(ext, "others")


def detect_sources():
    """探测本机所有微信文件根目录（新版 + 旧版）。"""
    home = os.path.expanduser("~")
    cands = []
    env = os.environ.get("WECHAT_FILES_DIR")
    if env and os.path.isdir(env):
        cands.append(env)
    for p in [os.path.join(home, "Documents", "xwechat_files"),
              os.path.join(home, "Documents", "WeChat Files"),
              os.path.join(home, "Documents", "Weixin Files")]:
        if os.path.isdir(p):
            cands.append(p)
    # Documents 下有限深度扫描特征目录
    doc = os.path.join(home, "Documents")
    if os.path.isdir(doc):
        try:
            for name in os.listdir(doc):
                p = os.path.join(doc, name)
                if p in cands or not os.path.isdir(p):
                    continue
                try:
                    subs = os.listdir(p)
                    if any(s.lower() in ("filestorage", "msg") for s in subs):
                        cands.append(p)
                except Exception:
                    pass
        except Exception:
            pass
    return cands


def source_files(roots):
    """只扫描微信「用户接收文件」目录：新版 msg/file、旧版 FileStorage/File。

    跳过 msg/attach（会话附件缓存）、msg/video 缩略图、录音/头像等内部数据，
    与 wechat-file-organizer 技能的口径保持一致。
    """
    out = []
    for root in roots:
        # 找出该根下所有账号的用户文件目录
        file_dirs = []
        for dp, dirs, files in os.walk(root):
            dirs[:] = [d for d in dirs if not d.startswith(".")]
            norm = dp.replace("\\", "/")
            base = os.path.basename(dp)
            parent = os.path.basename(os.path.dirname(dp)).lower()
            # 新版：.../<账号>/msg/file   旧版：.../<账号>/FileStorage/File
            if (parent == "msg" and base == "file") or \
               (parent == "filestorage" and base == "file"):
                file_dirs.append(dp)
                dirs[:] = []
        accounts = set()
        for d in file_dirs:
            # 账号名：向上找 msg / FileStorage 的父目录
            p = os.path.dirname(os.path.dirname(d))
            accounts.add(os.path.basename(p) or os.path.basename(root))
        if not accounts:
            accounts.add(os.path.basename(root))
        account = "/".join(sorted(accounts))

        for fdir in file_dirs:
            for dp, dirs, files in os.walk(fdir):
                dirs[:] = [d for d in dirs if d not in SYSTEM_DIRS and not d.startswith(".")]
                rel = os.path.relpath(dp, root).replace("\\", "/")
                for fn in files:
                    ext = os.path.splitext(fn)[1].lstrip(".").lower()
                    if ext in SKIP_EXT or fn.endswith("_thumb.jpg"):
                        continue
                    full = os.path.join(dp, fn)
                    try:
                        st = os.stat(full)
                    except Exception:
                        continue
                    # 月份：路径中的 YYYY-MM
                    month = ""
                    for part in rel.split("/"):
                        if len(part) == 7 and part[4] == "-" and part[:4].isdigit():
                            month = part
                            break
                    out.append({"path": full, "name": fn, "size": st.st_size,
                                "mtime": st.st_mtime, "month": month,
                                "account": account, "cat": category_of(fn), "root": root})
    return out


def dest_files():
    out = []
    root = dest_dir()
    if not os.path.isdir(root):
        return out
    for dp, dirs, files in os.walk(root):
        for fn in files:
            full = os.path.join(dp, fn)
            try:
                st = os.stat(full)
            except Exception:
                continue
            rel = os.path.relpath(full, root).replace("\\", "/")
            parts = rel.split("/")
            cat_zh = parts[0] if len(parts) > 1 else ""
            cat = next((k for k, v in CAT_ZH.items() if v == cat_zh), "others")
            out.append({"path": full, "name": fn, "size": st.st_size,
                        "mtime": st.st_mtime, "cat": cat, "cat_zh": CAT_ZH[cat],
                        "rel": rel})
    return out


def dest_hashes():
    h = set()
    for f in dest_files():
        try:
            h.add(sha256(f["path"]))
        except Exception:
            pass
    return h


def to_recycle_bin(paths):
    """Windows 回收站（FOF_ALLOWUNDO）。返回 (成功数, 失败列表)。"""
    paths = [p for p in paths if p and os.path.exists(p)]
    if not paths:
        return 0, []
    try:
        shell32 = ctypes.windll.shell32
    except Exception:
        return 0, [(p, i18n.t("web.err_recycle_unavailable")) for p in paths]

    class SHFILEOPSTRUCT(ctypes.Structure):
        _fields_ = [("hwnd", wintypes.HWND), ("wFunc", wintypes.UINT),
                    ("pFrom", wintypes.LPCWSTR), ("pTo", wintypes.LPCWSTR),
                    ("fFlags", wintypes.UINT), ("fAnyOperationsAborted", wintypes.BOOL),
                    ("hNameMappings", ctypes.c_void_p), ("lpszProgressTitle", wintypes.LPCWSTR)]

    op = SHFILEOPSTRUCT()
    op.hwnd = None
    op.wFunc = 3  # FO_DELETE
    op.pFrom = "\0".join(paths) + "\0\0"
    op.pTo = None
    op.fFlags = 0x40 | 0x10 | 0x0400 | 0x0004
    rc = shell32.SHFileOperationW(ctypes.byref(op))
    if rc == 0 and not op.fAnyOperationsAborted:
        return len(paths), []
    fails = [(p, i18n.t("web.err_code").format(rc=rc))
             for p in paths if os.path.exists(p)]
    return len(paths) - len(fails), fails


# ---------------- HTML ----------------
HTML = r"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title data-i18n="web.title">文档管理</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#fff;color:#111;font:14px/1.6 "Microsoft YaHei","Segoe UI",sans-serif;display:flex;min-height:100vh}
.symbol{width:33%;max-width:430px;flex:none;background:#e60012;color:#fff;padding:36px 34px;display:flex;flex-direction:column;position:sticky;top:0;height:100vh}
.sym-top{font:700 12px "Microsoft YaHei",sans-serif;letter-spacing:.3em}
.giant{font:900 clamp(100px,14vw,180px)/.82 Arial,"Microsoft YaHei",sans-serif;letter-spacing:-.05em;margin:auto 0 0}
.giant-lbl{font:700 20px "Microsoft YaHei",sans-serif;border-top:4px solid #fff;padding-top:16px;margin-top:18px}
.giant-lbl small{display:block;font:12px "Microsoft YaHei",sans-serif;opacity:.85;margin-top:6px;font-weight:400;word-break:break-all}
.quad{display:grid;grid-template-columns:repeat(4,1fr);gap:6px;margin-top:30px}
.qbox{aspect-ratio:1;background:#fff;color:#e60012;display:flex;flex-direction:column;align-items:center;justify-content:center;font:700 12px "Microsoft YaHei",sans-serif;cursor:pointer;border:0;white-space:nowrap;padding:2px}
.qbox:nth-child(2){background:#111;color:#fff}
.qbox:nth-child(3){background:#1a5fd6;color:#fff}
.qbox:nth-child(4){background:#fff;color:#111}
.qbox b{font:900 24px Arial,sans-serif;line-height:1}
.qbox:hover{outline:3px solid #111;outline-offset:2px}
.qbox.active{outline:3px solid #111;outline-offset:2px}
.sym-foot{margin-top:auto;font-size:11px;opacity:.9;letter-spacing:.08em}
main{flex:1;min-width:0;padding:30px 36px 60px}
.top{display:flex;align-items:flex-start;justify-content:space-between;gap:20px}
h1{font:900 26px "Microsoft YaHei",sans-serif;margin:0}
.sub{color:#767676;font-size:12px;margin-top:4px;word-break:break-all}
.swatches{display:flex;gap:4px;flex:none}.swatches i{display:block;width:16px;height:16px;border:1px solid #ddd}
.toplinks{display:flex;align-items:center;gap:14px;flex:none}
.langbox{display:flex;align-items:center;gap:6px;flex:none;font-size:12px;color:#767676;white-space:nowrap}
.langbox select{min-width:auto;max-width:none;width:auto;padding:4px 6px;font-size:12px;cursor:pointer}
.tabs{display:flex;gap:24px;border-bottom:2px solid #111;margin:20px 0 14px}
.tab{padding:9px 0;color:#999;cursor:pointer;border-bottom:3px solid transparent;margin-bottom:-2px;font-weight:700}
.tab.on{color:#111;border-bottom-color:#e60012}
.badge{font:11px Arial;background:#eee;color:#111;padding:1px 7px;margin-left:4px}
.pane{display:none}.pane.on{display:block}
.tools{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-bottom:12px}
input,select,button{font:inherit;padding:8px 11px;border:1px solid #ddd;background:#fff;color:#111;border-radius:0}
input{min-width:200px;max-width:320px}
#qa{min-width:280px;max-width:460px;flex:0 1 360px}
button{cursor:pointer;font-weight:700;font-size:13px}
button:hover:not(:disabled){background:#f5f5f5}
button.primary{background:#e60012;color:#fff;border-color:#e60012}
button.primary:hover:not(:disabled){background:#c50010}
button:disabled{opacity:.4;cursor:not-allowed}
.count{margin-left:auto;color:#767676;font-size:12px}
table{width:100%;border-collapse:collapse;font-size:13px}
th{text-align:left;padding:9px;border-bottom:2px solid #111;font-size:11px;letter-spacing:.05em;position:sticky;top:0;background:#fff;white-space:nowrap}
th.sortable{cursor:pointer;user-select:none}th.sorted{background:#fff5f5}
.arrow{font-size:10px}
td{padding:7px 9px;border-bottom:1px solid #eaeaea;vertical-align:middle}
tr:hover td{background:#fff8f8}
.cbox{width:30px}.name{max-width:260px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-weight:600}
.num{font-variant-numeric:tabular-nums;white-space:nowrap}.mut{color:#767676;white-space:nowrap}
.tag{font-size:11px;padding:2px 9px;font-weight:700;display:inline-block;white-space:nowrap;min-width:48px;text-align:center}
.tag.t-documents{background:#e60012;color:#fff}.tag.t-audio{background:#1a5fd6;color:#fff}.tag.t-archives{background:#111;color:#fff}.tag.t-images{background:#1a5fd6;color:#fff}.tag.t-videos{background:#e60012;color:#fff}.tag.t-others{background:#999;color:#fff}
.act{white-space:nowrap}.act button{padding:2px 4px;font-size:10px;margin-right:2px;background:none;border-color:#ddd}
#pa th:nth-child(2){width:240px}#pa td.name{max-width:240px}
#pa th:nth-child(6),#pa td:nth-child(6){min-width:200px}
.tools button{padding:7px 9px;font-size:12px}
th:nth-child(3),td:nth-child(3){min-width:62px}th:nth-child(4),td:nth-child(4){min-width:74px}th:nth-child(5),td:nth-child(5){min-width:92px}
.pager{display:flex;gap:8px;align-items:center;justify-content:center;padding:14px;font-size:12px;color:#767676;flex-wrap:wrap}
.pager button{padding:3px 9px;font-size:12px}
.pager select{font-size:12px;padding:3px 6px;min-width:auto;max-width:none;width:auto;flex:none}
.pinfo{min-width:150px;text-align:center}
.msg{background:#fff5f5;border-left:4px solid #e60012;padding:10px 14px;margin-bottom:14px;font-size:13px;display:none}
.empty{text-align:center;color:#999;padding:40px 0;border:1px dashed #ddd}
#toast{position:fixed;bottom:24px;left:50%;transform:translateX(-50%);background:#111;color:#fff;padding:10px 20px;font-size:13px;opacity:0;transition:opacity .2s;pointer-events:none;z-index:99}
#toast.show{opacity:1}
.sub.pathbtn{cursor:pointer;text-decoration:underline dotted;text-underline-offset:3px;display:inline-block}
.sub.pathbtn:hover{color:#e60012}
.mask{position:fixed;inset:0;background:rgba(0,0,0,.45);z-index:80;display:none;align-items:center;justify-content:center;padding:16px}
.mask.on{display:flex}
.dlg{background:#fff;border:2px solid #111;max-width:520px;width:100%;padding:22px 24px;box-shadow:8px 8px 0 #e60012}
.dlg h2{font:900 18px "Microsoft YaHei",sans-serif;margin:0 0 4px}
.dlg .hint{font-size:12px;color:#767676;margin-bottom:16px}
.dlg label{display:block;font-size:12px;font-weight:700;margin-bottom:6px}
.dlg input{width:100%;max-width:none;min-width:0;display:block;padding:10px;font-size:14px}
.dlg .pv{background:#fafafa;border:1px solid #eee;padding:10px 12px;font-size:12px;color:#444;margin:12px 0;min-height:20px}
.dlg .row{display:flex;gap:8px;justify-content:flex-end;flex-wrap:wrap;margin-top:14px}
.dlg button{min-width:88px}
.tw{overflow-x:auto;-webkit-overflow-scrolling:touch}
.tw table{min-width:640px}
@media(max-width:1100px){.symbol{width:32%;max-width:340px;padding:26px 22px}.giant{font-size:clamp(84px,13vw,140px)}main{padding:24px 22px}#qa{min-width:240px;flex:1 1 280px}}
@media(max-width:900px){
  body{display:block}
  .symbol{width:100%;max-width:none;position:static;height:auto;padding:16px 18px;display:block}
  .sym-top{font-size:11px}
  .giant{display:inline-block;vertical-align:middle;font-size:60px;line-height:1;margin:2px 0 0}
  .giant-lbl{display:inline-block;vertical-align:middle;border-top:0;border-left:3px solid #fff;padding:0 0 0 12px;margin:0 0 0 12px;font-size:15px}
  .giant-lbl small{font-size:11px;margin-top:2px}
  .quad{grid-template-columns:repeat(4,1fr);gap:8px;margin-top:14px;max-width:460px}
  .qbox{aspect-ratio:auto;padding:8px 2px}
  .qbox b{font-size:20px}
  .sym-foot{margin-top:12px;font-size:10px}
  main{padding:20px 16px 48px}
  .top{flex-wrap:wrap}
  h1{font-size:22px}
  .swatches{display:none}
  .tabs{gap:20px;margin:16px 0 12px}
  #qa{width:100%;min-width:0;max-width:none;flex:1 1 100%}
  .count{margin-left:0;width:100%}
}
@media(max-width:420px){
  .giant{font-size:48px}
  .giant-lbl{font-size:13px}
  .quad{max-width:none;gap:6px}
  main{padding:16px 10px 40px}
  .tabs{gap:14px}
  .tab{font-size:13px}
}
</style></head><body>
<aside class="symbol">
  <div class="sym-top" data-i18n="web.sym_top">微信文件 / 已归档</div>
  <div class="giant" id="n1">—</div>
  <div class="giant-lbl"><span data-i18n="web.archived_unit">份文件已归档</span><small id="n2">—</small></div>
  <div class="quad">
    <button class="qbox active" data-cat=""><b data-i18n="web.all_char">全</b><span data-i18n="web.all_short">全部</span></button>
    <button class="qbox" data-cat="documents"><b id="qc-doc">0</b><span data-i18n="cat.documents">文档</span></button>
    <button class="qbox" data-cat="audio"><b id="qc-audio">0</b><span data-i18n="cat.audio">音频</span></button>
    <button class="qbox" data-cat="archives"><b id="qc-arch">0</b><span data-i18n="cat.archives">压缩包</span></button>
  </div>
  <div class="sym-foot"><span data-i18n="web.pending_short">待归类</span> <span id="n3">0</span> <span data-i18n="web.pending_unit">份</span> · 127.0.0.1</div>
</aside>
<main>
  <div class="top"><div><h1 data-i18n="web.title">文档管理</h1><div class="sub pathbtn" id="pathbtn" title="点击更改归类目录">__DEST__ · 点击更改</div></div><div class="toplinks"><div class="swatches"><i style="background:#e60012"></i><i style="background:#111"></i><i style="background:#fff"></i><i style="background:#1a5fd6"></i></div><div class="langbox"><select id="langsel"><option value="zh">简体中文</option><option value="en">English</option></select></div></div></div>
  <div class="tabs">
    <div class="tab on" data-t="a" data-i18n="web.tab_a">已整理文件</div>
    <div class="tab" data-t="b"><span data-i18n="web.tab_b">待归类新文件</span> <span class="badge" id="nbadge">0</span></div>
  </div>
<div class="pane on" id="pa">
<div class="tools">
<input id="qa" data-i18n-ph="web.search_ph" placeholder="搜索文件名 / 路径（按 / 聚焦）">
<select id="fa"><option value="" data-i18n="web.cat_all">全部分类</option><option value="documents" data-i18n="cat.documents">文档</option><option value="images" data-i18n="cat.images">图片</option><option value="archives" data-i18n="cat.archives">压缩包</option><option value="videos" data-i18n="cat.videos">视频</option><option value="audio" data-i18n="cat.audio">音频</option><option value="others" data-i18n="cat.others">其他</option></select>
<button id="aall" data-i18n="web.select_all">全选</button>
<button id="anone" data-i18n="web.select_none">全不选</button>
<button id="aopen" disabled data-i18n="web.open_sel">打开选中</button>
<button id="adel" disabled data-i18n="web.del_sel">删除选中</button>
<span class="count" id="ca"></span>
</div>
<div class="tw"><table><thead><tr><th style="width:30px"><input type="checkbox" id="ahdr" data-i18n-title="web.select_all_filtered" title="全选当前筛选结果"></th><th data-s="a" data-k="name" class="sortable"><span data-i18n="col.name">文件名</span><span class="arrow"></span></th><th data-s="a" data-k="cat" class="sortable"><span data-i18n="col.cat">分类</span><span class="arrow"></span></th><th data-s="a" data-k="size" class="sortable"><span data-i18n="col.size">大小</span><span class="arrow"></span></th><th data-s="a" data-k="mtime" class="sortable"><span data-i18n="web.col_mtime">修改时间</span><span class="arrow"></span></th><th data-i18n="web.col_act">操作</th></tr></thead><tbody id="ta"></tbody></table></div>
<div class="pager" id="pga"></div>
</div>
<div class="pane" id="pb">
<div class="msg" id="scanmsg"></div>
<div class="tools">
<button class="primary" id="scan" data-i18n="web.scan">扫描微信源目录</button>
<button id="all" data-i18n="web.select_all">全选</button>
<button id="none" data-i18n="web.select_none">全不选</button>
<button class="primary" id="apply" disabled data-i18n="web.apply">归类选中</button>
<span class="count" id="cb"></span>
</div>
<div class="tw"><table><thead><tr><th style="width:30px"><input type="checkbox" id="hdr" data-i18n-title="web.select_all" title="全选"></th><th data-s="b" data-k="name" class="sortable"><span data-i18n="col.name">文件名</span><span class="arrow"></span></th><th data-s="b" data-k="account" class="sortable"><span data-i18n="web.col_account">账号</span><span class="arrow"></span></th><th data-s="b" data-k="month" class="sortable"><span data-i18n="web.col_month">月份</span><span class="arrow"></span></th><th data-s="b" data-k="size" class="sortable"><span data-i18n="col.size">大小</span><span class="arrow"></span></th><th data-s="b" data-k="cat" class="sortable"><span data-i18n="col.cat">分类</span><span class="arrow"></span></th></tr></thead><tbody id="tb"></tbody></table></div>
<div class="pager" id="pgb"></div>
<div class="empty" id="eb" data-i18n="web.empty_b">点击「扫描微信源目录」查找尚未归类的新文件</div>
</div>
</main>
<div class="mask" id="setmask">
<div class="dlg">
  <h2 data-i18n="web.dlg_title">更改归类目录</h2>
  <div class="hint" data-i18n="web.dlg_hint">修改后，当前归类目录里的所有文件会自动迁移到新目录。源文件（微信接收目录）不受影响。</div>
  <label for="newdest" data-i18n="web.newdest">新目录路径</label>
  <input id="newdest" data-i18n-ph="web.newdest_ph" placeholder="例如 D:\我的微信文件" autocomplete="off">
  <div class="pv" id="setpv" data-i18n="web.preview_ph">输入路径后点「预览」查看将迁移的文件</div>
  <div class="row">
    <button id="setcancel" data-i18n="web.cancel">取消</button>
    <button id="setpreview" data-i18n="web.preview">预览</button>
    <button class="primary" id="setapply" disabled data-i18n="web.migrate_apply">迁移并应用</button>
  </div>
</div>
</div>
<div id="toast"></div>
<script>
var I18N=__I18NJS__,LANG=__LANGJS__;
var AF=[],BF=[],DEST=__DESTJS__,SEL=new Set(),BSEL=new Set(),SORT={a:{k:'',d:1},b:{k:'',d:1}},PAGE={a:1,b:1},PS=30;
function T(key,vars){
  var s=(I18N[LANG]&&I18N[LANG][key])||(I18N.zh&&I18N.zh[key])||key;
  if(vars)s=s.replace(/\{(\w+)\}/g,function(m,k){return vars[k]!==undefined?vars[k]:m});
  return s;
}
function updatePathLabel(){
  var el=document.getElementById('pathbtn');
  el.textContent=DEST+' · '+T('web.path_change');
  el.title=T('web.path_tip');
}
function applyI18n(){
  document.documentElement.lang=LANG==='zh'?'zh-CN':'en';
  document.title=T('web.title');
  document.querySelectorAll('[data-i18n]').forEach(function(el){el.textContent=T(el.dataset.i18n)});
  document.querySelectorAll('[data-i18n-ph]').forEach(function(el){el.placeholder=T(el.dataset.i18nPh)});
  document.querySelectorAll('[data-i18n-title]').forEach(function(el){el.title=T(el.dataset.i18nTitle)});
  updatePathLabel();renderA();renderB();
}
function pageInfo(rows,which){
  var total=rows.length,pages=Math.max(1,Math.ceil(total/PS));
  if(PAGE[which]>pages)PAGE[which]=pages;if(PAGE[which]<1)PAGE[which]=1;
  var start=(PAGE[which]-1)*PS;
  return {slice:rows.slice(start,start+PS),total:total,pages:pages,start:start};
}
function pageBar(pi,which){
  var el=document.getElementById(which==='a'?'pga':'pgb');
  if(!pi.total){el.innerHTML='';return}
  var opts=[30,50,100,1000000].map(function(n){return '<option value="'+n+'"'+(PS===n?' selected':'')+'>'+(n>100000?esc(T('web.page_all')):n+' '+esc(T('web.per_page')))+'</option>'}).join('');
  el.innerHTML='<button data-pg="first"'+(PAGE[which]<=1?' disabled':'')+'>'+esc(T('web.first'))+'</button>'
   +'<button data-pg="prev"'+(PAGE[which]<=1?' disabled':'')+'>'+esc(T('web.prev'))+'</button>'
   +'<span class="pinfo">'+esc(T('web.page_info',{p:PAGE[which],pages:pi.pages,total:pi.total}))+'</span>'
   +'<button data-pg="next"'+(PAGE[which]>=pi.pages?' disabled':'')+'>'+esc(T('web.next'))+'</button>'
   +'<button data-pg="last"'+(PAGE[which]>=pi.pages?' disabled':'')+'>'+esc(T('web.last'))+'</button>'
   +'<select data-ps="'+which+'" title="'+esc(T('web.ps_title'))+'">'+opts+'</select>';
}
function pageCtl(which){
  var el=document.getElementById(which==='a'?'pga':'pgb');
  el.onclick=function(e){var b=e.target.closest('button[data-pg]');if(!b||b.disabled)return;
    var rows=which==='a'?AF.filter(function(x){var q=document.getElementById('qa').value.trim().toLowerCase(),f=document.getElementById('fa').value;return (!q||x.rel.toLowerCase().indexOf(q)>=0)&&(!f||x.cat===f)}):BF;
    var pages=Math.max(1,Math.ceil(rows.length/PS)),act=b.dataset.pg;
    if(act==='first')PAGE[which]=1;else if(act==='prev')PAGE[which]--;else if(act==='next')PAGE[which]++;else if(act==='last')PAGE[which]=pages;
    PAGE[which]=Math.max(1,Math.min(pages,PAGE[which]));
    if(which==='a')renderA();else renderB();
  };
  el.onchange=function(e){if(e.target.dataset.ps){PS=parseInt(e.target.value);PAGE.a=1;PAGE.b=1;renderA();renderB()}};
}
function applySort(rows,which){
  var s=SORT[which];if(!s.k)return rows;
  return rows.slice().sort(function(a,b){
    var x=a[s.k],y=b[s.k];
    if(s.k==='cat'){x=T('cat.'+x);y=T('cat.'+y)}
    var r;
    if(typeof x==='number'&&typeof y==='number')r=x-y;
    else if(s.k==='mtime')r=(a.mtime||0)-(b.mtime||0);
    else r=String(x||'').localeCompare(String(y||''),LANG==='zh'?'zh-CN':'en');
    return r*s.d;
  });
}
function setupSort(){
  document.querySelectorAll('th.sortable').forEach(function(th){
    th.onclick=function(){
      var w=th.dataset.s,k=th.dataset.k,s=SORT[w];
      if(s.k===k)s.d*=-1;else{s.k=k;s.d=1}
      document.querySelectorAll('th.sortable').forEach(function(t){
        var q=SORT[t.dataset.s];
        t.classList.toggle('sorted',q.k===t.dataset.k);
        t.querySelector('.arrow').textContent=q.k===t.dataset.k?(q.d===1?'▲':'▼'):'';
      });
      if(w==='a')renderA();else renderB();
    };
  });
}
function toast(s){var t=document.getElementById('toast');t.textContent=s;t.className='show';clearTimeout(t._t);t._t=setTimeout(function(){t.className=''},2200)}
function fmt(n){if(n<1024)return n+' B';if(n<1048576)return (n/1024).toFixed(1)+' KB';if(n<1073741824)return (n/1048576).toFixed(1)+' MB';return (n/1073741824).toFixed(2)+' GB'}
function esc(s){var d=document.createElement('div');d.textContent=s;return d.innerHTML}
function api(u,cb){fetch(u).then(function(r){return r.json()}).then(cb).catch(function(){toast(T('web.err_request'))})}
function post(u,data,cb){fetch(u,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data||{})}).then(function(r){return r.json()}).then(cb).catch(function(){toast(T('web.err_request'))})}
function fmtTime(ts){var d=new Date(ts*1000);return d.getFullYear()+'-'+('0'+(d.getMonth()+1)).slice(-2)+'-'+('0'+d.getDate()).slice(-2)+' '+('0'+d.getHours()).slice(-2)+':'+('0'+d.getMinutes()).slice(-2)}
function afRows(){var q=document.getElementById('qa').value.trim().toLowerCase(),f=document.getElementById('fa').value;return AF.filter(function(x){return (!q||x.rel.toLowerCase().indexOf(q)>=0)&&(!f||x.cat===f)})}
function renderA(){
  var rows=applySort(afRows(),'a');
  var pi=pageInfo(rows,'a');
  document.getElementById('ta').innerHTML=pi.slice.map(function(x){var on=SEL.has(x.path)?' checked':'';return '<tr><td class="cbox"><input type="checkbox" class="ca-box" data-p="'+esc(x.path)+'"'+on+'></td><td class="name" title="'+esc(x.rel)+'">'+esc(x.name)+'</td><td><span class="tag t-'+x.cat+'">'+esc(T('cat.'+x.cat))+'</span></td><td class="mut num">'+fmt(x.size)+'</td><td class="mut num">'+fmtTime(x.mtime)+'</td><td class="act"><button data-o="'+esc(x.path)+'">'+esc(T('web.act_open'))+'</button><button data-r="'+esc(x.path)+'">'+esc(T('web.act_locate'))+'</button><button data-c="'+esc(x.path)+'">'+esc(T('web.act_copy'))+'</button><button data-x="'+esc(x.path)+'">'+esc(T('web.act_del'))+'</button></td></tr>'}).join('');
  pageBar(pi,'a');
  document.getElementById('ca').textContent=T('web.count_a',{n:rows.length,total:AF.length})+(SEL.size?' '+T('web.count_a_sel',{sel:SEL.size}):'');
  var allRows=afRows(),selCount=allRows.filter(function(x){return SEL.has(x.path)}).length;
  var hdr=document.getElementById('ahdr');hdr.checked=allRows.length>0&&selCount===allRows.length;hdr.indeterminate=selCount>0&&selCount<allRows.length;
  document.getElementById('aopen').disabled=!SEL.size;
  document.getElementById('adel').disabled=!SEL.size;
}
function openMany(paths){
  var btn=document.getElementById('aopen');btn.disabled=true;
  post('/api/open',{paths:paths},function(d){btn.disabled=false;if(!d.ok)toast(d.error||T('web.err_open'));else toast(T('web.toast_opened',{n:d.n}))});
}
function trashMany(paths){
  var list=paths.slice(0,5).map(function(p){return p.split(/[\\/]/).pop()}).join('\n')+(paths.length>5?'\n…':'');
  if(!confirm(T('web.confirm_trash',{n:paths.length,list:list})))return;
  post('/api/trash',{paths:paths},function(d){if(d.ok){toast(T('web.toast_trashed',{n:d.n}));SEL.clear();loadA()}else toast(d.error||T('web.err_fail'))});
}
function renderB(){
  var rows=applySort(BF,'b');
  var pi=pageInfo(rows,'b');
  document.getElementById('tb').innerHTML=pi.slice.map(function(x){var i=BF.indexOf(x),on=BSEL.has(x.path)?' checked':'';return '<tr><td class="cbox"><input type="checkbox" data-i="'+i+'"'+on+'></td><td class="name" title="'+esc(x.path)+'">'+esc(x.name)+'</td><td class="mut">'+esc(x.account)+'</td><td class="mut">'+(x.month||'—')+'</td><td class="mut num">'+fmt(x.size)+'</td><td><span class="tag t-'+x.cat+'">'+esc(T('cat.'+x.cat))+'</span></td></tr>'}).join('');
  pageBar(pi,'b');
  var bh=document.getElementById('hdr');bh.checked=BF.length>0&&BSEL.size===BF.length;bh.indeterminate=BSEL.size>0&&BSEL.size<BF.length;
  document.getElementById('eb').style.display=rows.length?'none':'block';
  document.getElementById('cb').textContent=T('web.count_b',{n:rows.length})+(BSEL.size&&BSEL.size!==BF.length?' '+T('web.count_b_sel',{sel:BSEL.size}):'');
  document.getElementById('apply').disabled=!BSEL.size;
}
function loadA(){api('/api/files',function(d){
  AF=d.files;
  document.getElementById('n1').textContent=AF.length;
  var tot=d.total_bytes,unit=' B';if(tot>=1073741824){unit=' GB';tot=tot/1073741824}else if(tot>=1048576){unit=' MB';tot=tot/1048576}else if(tot>=1024){unit=' KB';tot=tot/1024}
  document.getElementById('n2').textContent=tot.toFixed(1)+unit+' · '+DEST.split(/[\\/]/).pop();
  var cc={documents:0,audio:0,archives:0};
  AF.forEach(function(x){if(cc[x.cat]!==undefined)cc[x.cat]++});
  document.getElementById('qc-doc').textContent=cc.documents;
  document.getElementById('qc-audio').textContent=cc.audio;
  document.getElementById('qc-arch').textContent=cc.archives;
  renderA();
})}
document.querySelectorAll('.tab').forEach(function(t){t.onclick=function(){document.querySelectorAll('.tab').forEach(function(x){x.classList.remove('on')});document.querySelectorAll('.pane').forEach(function(x){x.classList.remove('on')});t.classList.add('on');document.getElementById('p'+t.dataset.t).classList.add('on')}});
document.querySelectorAll('.qbox').forEach(function(b){b.onclick=function(){
  document.querySelectorAll('.qbox').forEach(function(x){x.classList.remove('active')});b.classList.add('active');
  document.getElementById('fa').value=b.dataset.cat||'';
  document.querySelector('.tab[data-t=a]').click();
  renderA();
}});
document.getElementById('qa').addEventListener('input',renderA);
document.getElementById('fa').addEventListener('change',renderA);
document.getElementById('ta').addEventListener('change',function(e){
  if(e.target.classList.contains('ca-box')){if(e.target.checked)SEL.add(e.target.dataset.p);else SEL.delete(e.target.dataset.p);renderA()}
});
document.getElementById('ahdr').onchange=function(){
  var v=this.checked;afRows().forEach(function(x){if(v)SEL.add(x.path);else SEL.delete(x.path)});renderA();
};
document.getElementById('aall').onclick=function(){afRows().forEach(function(x){SEL.add(x.path)});renderA()};
document.getElementById('anone').onclick=function(){SEL.clear();renderA()};
document.getElementById('aopen').onclick=function(){var p=Array.from(SEL);if(!p.length){toast(T('web.toast_no_sel'));return}if(p.length>12&&!confirm(T('web.confirm_open_many',{n:p.length})))return;openMany(p)};
document.getElementById('adel').onclick=function(){var p=Array.from(SEL);if(!p.length){toast(T('web.toast_no_sel'));return}trashMany(p)};
document.getElementById('ta').addEventListener('click',function(e){
  var b=e.target.closest('button');if(!b)return;
  if(b.dataset.o)post('/api/open',{path:b.dataset.o},function(d){if(!d.ok)toast(d.error||T('web.err_open'))});
  if(b.dataset.r)post('/api/reveal',{path:b.dataset.r},function(d){if(!d.ok)toast(d.error||T('web.err_locate'))});
  if(b.dataset.c){var ta=document.createElement('textarea');ta.value=b.dataset.c;document.body.appendChild(ta);ta.select();document.execCommand('copy');document.body.removeChild(ta);toast(T('web.toast_copied'))}
  if(b.dataset.x){if(confirm(T('web.confirm_del_one',{path:b.dataset.x})))post('/api/trash',{paths:[b.dataset.x]},function(d){if(d.ok){toast(T('web.toast_trashed',{n:d.n}));SEL.delete(b.dataset.x);loadA()}else toast(d.error||T('web.err_fail'))})}
});
document.getElementById('scan').onclick=function(){
  var btn=this;btn.disabled=true;btn.textContent=T('web.scanning');
  post('/api/scan',{},function(d){
    btn.disabled=false;btn.textContent=T('web.scan');BF=d.files||[];BSEL=new Set(BF.map(function(x){return x.path}));
    document.getElementById('n3').textContent=BF.length;
    var nb=document.getElementById('nbadge');if(nb)nb.textContent=BF.length;
    var m=document.getElementById('scanmsg');
    m.style.display='block';m.textContent=T('web.scan_msg',{roots:d.source_count,src:d.source_files,n:BF.length,h:d.dest_hashes});
    renderB();toast(T('web.toast_scan_done'));
  });
};
document.getElementById('tb').addEventListener('change',function(e){
  if(e.target.type==='checkbox'){var x=BF[parseInt(e.target.dataset.i)];if(e.target.checked)BSEL.add(x.path);else BSEL.delete(x.path);document.getElementById('hdr').checked=BF.length>0&&BSEL.size===BF.length;document.getElementById('hdr').indeterminate=BSEL.size>0&&BSEL.size<BF.length}
});
document.getElementById('all').onclick=function(){BF.forEach(function(x){BSEL.add(x.path)});renderB()};
document.getElementById('none').onclick=function(){BSEL.clear();renderB()};
document.getElementById('hdr').onchange=function(){var v=this.checked;BF.forEach(function(x){if(v)BSEL.add(x.path);else BSEL.delete(x.path)});renderB()};
document.getElementById('apply').onclick=function(){
  var sel=BF.filter(function(x){return BSEL.has(x.path)});
  if(!sel.length){toast(T('web.toast_no_sel'));return}
  if(!confirm(T('web.confirm_apply',{n:sel.length})))return;
  var btn=this;btn.disabled=true;btn.textContent=T('web.applying');
  post('/api/apply',{paths:sel.map(function(x){return x.path})},function(d){btn.disabled=false;btn.textContent=T('web.apply');toast(T('web.toast_apply',{copied:d.copied,skipped:d.skipped}));loadA();document.getElementById('scan').click()});
};
document.addEventListener('keydown',function(e){if(e.key==='/'&&document.activeElement.tagName!=='INPUT'){e.preventDefault();document.getElementById('qa').focus();document.querySelector('.tab[data-t=a]').click()}else if(e.key==='Escape'){document.getElementById('qa').value='';renderA();document.activeElement.blur()}});
// ---- 归类目录设置与迁移 ----
var SETDEST=null;
function openSet(){var m=document.getElementById('setmask');m.classList.add('on');document.getElementById('newdest').value=DEST;document.getElementById('setpv').textContent=T('web.preview_ph');document.getElementById('setapply').disabled=true;SETDEST=null;document.getElementById('newdest').focus()}
function closeSet(){document.getElementById('setmask').classList.remove('on')}
document.getElementById('pathbtn').onclick=openSet;
document.getElementById('setcancel').onclick=closeSet;
document.getElementById('setmask').onclick=function(e){if(e.target===this)closeSet()};
document.getElementById('newdest').addEventListener('input',function(){document.getElementById('setapply').disabled=true;SETDEST=null});
document.getElementById('setpreview').onclick=function(){
  var v=document.getElementById('newdest').value;
  post('/api/config',{dest:v,preview:true},function(d){
    if(!d.ok){document.getElementById('setpv').textContent=d.error||T('web.err_invalid_path');document.getElementById('setapply').disabled=true;SETDEST=null;return}
    SETDEST=d.dest;
    document.getElementById('setpv').innerHTML=esc(T('web.preview_to'))+'<b>'+esc(d.dest)+'</b><br>'+T('web.preview_count',{n:d.files,size:fmt(d.total_bytes)})+(d.target_exists?'<br><span style="color:#e60012">'+esc(T('web.preview_exists'))+'</span>':'');
    document.getElementById('setapply').disabled=!d.files&&!d.target_exists;
  });
};
document.getElementById('setapply').onclick=function(){
  if(!SETDEST)return;
  if(!confirm(T('web.confirm_migrate',{dest:SETDEST})))return;
  var btn=this;btn.disabled=true;btn.textContent=T('web.migrating');
  post('/api/config',{dest:SETDEST},function(d){
    btn.disabled=false;btn.textContent=T('web.migrate_apply');
    if(!d.ok){toast(T('web.migrate_fail',{err:d.errors&&d.errors[0]||T('web.err_unknown')}));return}
    toast(T('web.toast_migrated',{moved:d.moved,skipped:d.skipped}));
    closeSet();
    location.reload();
  });
};
var ls=document.getElementById('langsel');ls.value=LANG;
ls.onchange=function(){post('/api/lang',{lang:this.value},function(d){if(!d.ok){toast(T('web.err_request'));return}LANG=d.lang;applyI18n()})};
setupSort();
pageCtl('a');pageCtl('b');
applyI18n();
loadA();
document.getElementById('scan').click();
</script></body></html>"""


def _i18n_script():
    """注入前端扁平词典 {lang: {key: text}}，并转义 < 防止提前闭合 script。"""
    payload = {
        code: {key: (entry.get(code) or entry.get("zh") or key)
               for key, entry in i18n.STRINGS.items()}
        for code in i18n.LANGS
    }
    return json.dumps(payload, ensure_ascii=False).replace("<", "\\u003c")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def send_json(self, obj):
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def send_html(self, html):
        data = html.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def body(self):
        try:
            n = int(self.headers.get("Content-Length", 0))
            return json.loads(self.rfile.read(n) or b"{}")
        except Exception:
            return {}

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/" or path == "/index.html":
            html = HTML.replace("__DESTJS__", json.dumps(dest_dir(), ensure_ascii=False))
            html = html.replace("__DEST__", dest_dir().replace("&", "&amp;").replace("<", "&lt;"))
            html = html.replace("__I18NJS__", _i18n_script())
            html = html.replace("__LANGJS__", json.dumps(i18n.get_lang()))
            return self.send_html(html)
        if path == "/api/lang":
            return self.send_json({"lang": i18n.get_lang(),
                                   "langs": i18n.LANG_NAMES})
        if path == "/api/files":
            fs = dest_files()
            return self.send_json({"files": fs, "total_bytes": sum(f["size"] for f in fs)})
        if path == "/api/config":
            fs = dest_files()
            return self.send_json({"dest": dest_dir(), "files": len(fs),
                                   "total_bytes": sum(f["size"] for f in fs)})
        return self.send_json({"error": "not found"})

    def do_POST(self):
        path = urlparse(self.path).path
        data = self.body()
        if path == "/api/lang":
            code = i18n.normalize(data.get("lang", ""))
            if not code:
                return self.send_json({"ok": False})
            i18n.set_lang(code)
            CFG["lang"] = i18n.get_lang()
            save_config()
            return self.send_json({"ok": True, "lang": i18n.get_lang()})
        if path == "/api/config":
            new_dir, err = validate_new_dest(data.get("dest", ""))
            if err:
                return self.send_json({"ok": False, "error": err})
            if data.get("preview"):
                fs = dest_files()
                exists = os.path.exists(new_dir)
                return self.send_json({"ok": True, "preview": True, "dest": new_dir,
                                       "files": len(fs),
                                       "total_bytes": sum(f["size"] for f in fs),
                                       "target_exists": exists})
            res = migrate_dest(new_dir)
            return self.send_json(res)
        if path == "/api/open":
            paths = data.get("paths")
            if paths is None:
                paths = [data.get("path", "")]
            paths = [p for p in paths if isinstance(p, str) and os.path.exists(p)]
            if not paths:
                return self.send_json({"ok": False,
                                       "error": i18n.t("web.err_file_missing")})
            ok = 0
            errs = []
            for p in paths:
                try:
                    os.startfile(p)
                    ok += 1
                except Exception as e:
                    errs.append(str(e))
            return self.send_json({"ok": not errs, "n": ok, "error": "; ".join(errs)})
        if path == "/api/reveal":
            p = data.get("path", "")
            if not os.path.exists(p):
                return self.send_json({"ok": False,
                                       "error": i18n.t("web.err_file_missing")})
            try:
                subprocess.Popen(["explorer", "/select,", os.path.normpath(p)])
                return self.send_json({"ok": True})
            except Exception as e:
                return self.send_json({"ok": False, "error": str(e)})
        if path == "/api/trash":
            paths = [p for p in data.get("paths", []) if isinstance(p, str)]
            n, fails = to_recycle_bin(paths)
            return self.send_json({"ok": not fails, "n": n, "fails": fails})
        if path == "/api/scan":
            roots = detect_sources()
            srcs = source_files(roots)
            have = dest_hashes()
            new = []
            seen = set()
            for f in srcs:
                try:
                    h = sha256(f["path"])
                except Exception:
                    continue
                key = (h, f["name"])
                if h in have or key in seen:
                    continue
                seen.add(key)
                new.append(f)
            return self.send_json({"files": new, "source_count": len(roots),
                                   "source_files": len(srcs), "dest_hashes": len(have)})
        if path == "/api/apply":
            paths = [p for p in data.get("paths", []) if isinstance(p, str) and os.path.exists(p)]
            root = dest_dir()
            copied = skipped = 0
            errors = []
            for p in paths:
                cat = CAT_ZH[category_of(p)]
                outdir = os.path.join(root, cat)
                try:
                    os.makedirs(outdir, exist_ok=True)
                    target = os.path.join(outdir, os.path.basename(p))
                    if os.path.exists(target) and sha256(target) == sha256(p):
                        skipped += 1
                        continue
                    if os.path.exists(target):
                        base, ext = os.path.splitext(os.path.basename(p))
                        i = 1
                        while os.path.exists(os.path.join(outdir, f"{base} ({i}){ext}")):
                            i += 1
                        target = os.path.join(outdir, f"{base} ({i}){ext}")
                    shutil.copy2(p, target)
                    copied += 1
                except Exception as e:
                    errors.append(f"{os.path.basename(p)}: {e}")
            return self.send_json({"ok": not errors, "copied": copied,
                                   "skipped": skipped, "errors": errors})
        return self.send_json({"error": "not found"})


def main():
    srv = ThreadingHTTPServer((HOST, PORT), Handler)
    url = f"http://{HOST}:{PORT}/"
    print(i18n.t("web.start_title"), url)
    print(i18n.t("web.start_dest"), dest_dir())
    print(i18n.t("web.start_hint"))
    threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()


if __name__ == "__main__":
    main()
