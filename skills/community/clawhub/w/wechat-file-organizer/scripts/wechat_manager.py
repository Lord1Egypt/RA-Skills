# -*- coding: utf-8 -*-
"""微信文档管理器 —— 零依赖单文件本地 Web 应用

功能：
  1. 管理已整理文件：浏览、搜索、按类型/月份筛选、打开、复制路径
  2. 扫描归类新文件：自动探测微信源目录，按 sha256 找出未归类的新文件，一键归类

设计：Python 标准库 HTTP 服务器 + 内嵌单文件 HTML，无第三方依赖，无外部资源。
安全：仅绑定 127.0.0.1；归类为复制，不删除源文件；删除走系统回收站。

v2 增强：扫描任务化（进度/暂停/取消）、空间分析、应用内回收站、内嵌预览。
"""
import os
import sys
import re
import json
import hashlib
import hmac
import shutil
import zlib
import zipfile
import ctypes
import threading
import webbrowser
import subprocess
import time
import secrets
import mimetypes
import xml.etree.ElementTree as ET
from ctypes import wintypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs, unquote, urlencode
from datetime import datetime

import i18n  # 与 GUI 共用同一套语言包（zh / en）
import vault  # v2.6 加密保险箱：PBKDF2 + ChaCha20 + HMAC（零依赖）
import invoice  # v2.7 发票识别与金额提取（纯标准库）
import share  # v2.8 打包分享：标准库 zipfile，可选 pyzipper AES 增强

# ---------------- 配置 ----------------
CONFIG_PATH = os.path.join(os.path.expanduser("~"), ".wechat_file_organizer_config.json")
HOST = "127.0.0.1"
PORT = 8765
# 仅接受本机回环 Host（防 DNS rebinding）；写操作还需同源 CSRF 令牌。
LOCAL_HOSTS = ("127.0.0.1", "localhost", "::1", "[::1]")
# 每次启动随机生成，注入首页后由前端在请求头回传；测试可用环境变量固定。
CSRF_TOKEN = os.environ.get("WFOM_CSRF_TOKEN") or secrets.token_urlsafe(24)
# v2.9.1 访问令牌：回环端口在部分系统（如 Windows）对本机其他账号同样可达，
# 因此除 Host/Origin/CSRF 外，所有接口（健康检查除外）还要求本次会话的随机令牌。
# 首次用 ?token=... 引导并写入 HttpOnly+SameSite=Strict Cookie；令牌文件仅当前用户可读写，
# 供桌面桥接在服务已运行时再次打开浏览器。
ACCESS_TOKEN = os.environ.get("WFOM_ACCESS_TOKEN") or secrets.token_urlsafe(32)
TOKEN_PATH = os.path.join(os.path.expanduser("~"), ".wechat_file_organizer", "web.token")
TRASH_DIR = os.path.join(os.path.expanduser("~"), ".wechat_file_organizer", "trash")
REPORT_DIR = os.path.join(os.path.expanduser("~"), ".wechat_file_organizer", "reports")
# 手动选择性备份（P2）：每个任务一个子目录 + manifest.json，复制副本，不动源文件
BACKUP_DIR = os.path.join(os.path.expanduser("~"), ".wechat_file_organizer", "backups")
BACKUP_INDEX = os.path.join(os.path.expanduser("~"), ".wechat_file_organizer", "backup_dirs.json")
BACKUP_INDEX_LOCK = threading.Lock()
# v2.8 打包分享：生成的 ZIP 默认落此目录，便于发送；不动源文件
SHARE_DIR = os.path.join(os.path.expanduser("~"), ".wechat_file_organizer", "shares")
# 分享历史：记录生成过的 ZIP（含自定义保存位置），供「分享记录」列表展示与清理
SHARE_HISTORY = os.path.join(os.path.expanduser("~"), ".wechat_file_organizer",
                             "share_history.json")
SHARE_HISTORY_LOCK = threading.RLock()
# 自动归档规则（P2）：规则配置本地持久化，命中后复制源文件到归档子目录
RULES_PATH = os.path.join(os.path.expanduser("~"), ".wechat_file_organizer", "rules.json")
# v2.6 加密保险箱：清单与密文存此目录；密钥仅内存驻留，不落盘
VAULT_DIR = os.path.join(os.path.expanduser("~"), ".wechat_file_organizer", "vault")
_VAULT_SESSION = {"root": None, "obj": None}   # 按 VAULT_DIR 缓存会话，沙箱改路径后自动重建
# v2.7 发票识别结果持久化（只读扫描归档副本，不动源文件）
INVOICE_PATH = os.path.join(os.path.expanduser("~"), ".wechat_file_organizer", "invoices.json")
INVOICE_LOCK = threading.Lock()
INVOICE_FILE_LOCK = threading.Lock()


def save_access_token(token=None):
    """把本次会话令牌写入仅当前用户可读写的文件（供桌面桥接复用）。"""
    token = token or ACCESS_TOKEN
    try:
        d = os.path.dirname(TOKEN_PATH)
        os.makedirs(d, mode=0o700, exist_ok=True)
        if os.name != "nt":
            try:
                os.chmod(d, 0o700)
            except OSError:
                pass
        fd = os.open(TOKEN_PATH, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(token)
        if os.name != "nt":
            try:
                os.chmod(TOKEN_PATH, 0o600)
            except OSError:
                pass
    except Exception:
        pass


def clear_access_token(token=None):
    """服务退出时只清理属于自己的令牌文件（避免误删新实例的令牌）。"""
    token = token or ACCESS_TOKEN
    try:
        with open(TOKEN_PATH, encoding="utf-8") as f:
            if f.read().strip() != token:
                return
        os.remove(TOKEN_PATH)
    except Exception:
        pass


def _cookie_token(header):
    for part in (header or "").split(";"):
        k, _, v = part.strip().partition("=")
        if k == "wfom_session":
            return v.strip()
    return ""


def _vault():
    """返回与当前 VAULT_DIR 绑定的 Vault 会话（解锁密钥仅存内存）。"""
    if _VAULT_SESSION["obj"] is None or _VAULT_SESSION["root"] != VAULT_DIR:
        _VAULT_SESSION["root"] = VAULT_DIR
        _VAULT_SESSION["obj"] = vault.Vault(VAULT_DIR)
    return _VAULT_SESSION["obj"]

# 扫描任务：后台线程写，UI 轮询读。所有字段访问持 SCAN_LOCK。
SCAN = {"running": False, "paused": False, "cancelled": False,
        "phase": "idle", "done": 0, "total": 0, "message": "",
        "files": [], "roots": 0, "source_files": 0, "errors": 0,
        "opts": {}}
SCAN_LOCK = threading.Lock()
SCAN_PAUSE_EV = threading.Event()   # set=运行, clear=暂停

# 内容索引任务（P2）：后台线程写，UI 轮询读，与扫描任务共用暂停/取消风格。
INDEX_PATH = os.path.join(os.path.expanduser("~"), ".wechat_file_organizer", "content_index.json")
INDEX = {"running": False, "paused": False, "cancelled": False,
         "phase": "idle", "done": 0, "total": 0, "message": "",
         "added": 0, "updated": 0, "skipped": 0, "errors": 0,
         "ocr": 0, "ocr_fail": 0, "ocr_err": "", "engine": "", "opts": {}}
INDEX_LOCK = threading.Lock()
INDEX_FILE_LOCK = threading.Lock()
INDEX_PAUSE_EV = threading.Event()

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
CONFIG_FILE_LOCK = threading.Lock()

# ---------------- v3: 发送人 / 群名（手动标注 + 文件名保守推断，不读加密 DB）----------------
SENDERS_PATH = os.path.join(os.path.expanduser("~"),
                            ".wechat_file_organizer", "senders.json")
# 结构：{绝对路径: 发送人/群名}。键为绝对路径；仅存用户手动确认的标注，推断值不落盘。
SENDERS = {}
SENDERS_LOCK = threading.Lock()
SENDERS_FILE_LOCK = threading.Lock()


def load_senders():
    global SENDERS
    try:
        if os.path.exists(SENDERS_PATH):
            with open(SENDERS_PATH, encoding="utf-8") as f:
                d = json.load(f)
            if isinstance(d, dict):
                SENDERS = {str(k): str(v) for k, v in d.items()
                           if isinstance(k, str) and isinstance(v, str) and v.strip()}
                return
    except Exception:
        pass
    SENDERS = {}


def save_senders():
    try:
        os.makedirs(os.path.dirname(SENDERS_PATH), exist_ok=True)
        tmp = SENDERS_PATH + ".tmp"
        with SENDERS_FILE_LOCK:
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(SENDERS, f, ensure_ascii=False, indent=2)
            os.replace(tmp, SENDERS_PATH)
        return True
    except Exception:
        return False


# ---------------- v4: 自定义标签 / 本地埋点（均本地文件，不联网上报）----------------
TAGS_PATH = os.path.join(os.path.expanduser("~"), ".wechat_file_organizer", "tags.json")
# 结构：{绝对路径: [标签, ...]}
TAGS = {}
TAGS_LOCK = threading.Lock()
TAGS_FILE_LOCK = threading.Lock()
EVENTS_PATH = os.path.join(os.path.expanduser("~"), ".wechat_file_organizer", "events.jsonl")
EVENTS_LOCK = threading.Lock()


def load_tags():
    global TAGS
    try:
        if os.path.exists(TAGS_PATH):
            with open(TAGS_PATH, encoding="utf-8") as f:
                d = json.load(f)
            if isinstance(d, dict):
                TAGS = {str(k): [str(t) for t in v if str(t).strip()]
                        for k, v in d.items() if isinstance(k, str) and isinstance(v, list)}
                return
    except Exception:
        pass
    TAGS = {}


def save_tags():
    _ensure_dirs()
    with TAGS_LOCK:
        data = dict(TAGS)
    with TAGS_FILE_LOCK:
        with open(TAGS_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)


def tags_of(path):
    with TAGS_LOCK:
        return list(TAGS.get(os.path.abspath(path), []))


def set_tags(path, tags):
    key = os.path.abspath(path)
    tags = [t for t in tags if t][:8]
    with TAGS_LOCK:
        if tags:
            TAGS[key] = tags
        else:
            TAGS.pop(key, None)
    save_tags()


def all_tag_values():
    vals = {}
    with TAGS_LOCK:
        for ts in TAGS.values():
            for t in ts:
                vals[t] = vals.get(t, 0) + 1
    return sorted(vals, key=lambda t: (-vals[t], t))


def track_event(name, **props):
    """本地埋点：只记事件名与数值，不记任何文件路径/文件名，不出网。"""
    rec = {"time": datetime.now().isoformat(timespec="seconds"), "event": str(name)}
    for k, v in props.items():
        if isinstance(v, (int, float, bool)):
            rec[str(k)] = v
    try:
        _ensure_dirs()
        with EVENTS_LOCK:
            with open(EVENTS_PATH, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    except Exception:
        pass


def event_stats():
    counts = {}
    try:
        if os.path.exists(EVENTS_PATH):
            with open(EVENTS_PATH, encoding="utf-8") as f:
                for line in f:
                    try:
                        e = json.loads(line).get("event")
                        if e:
                            counts[e] = counts.get(e, 0) + 1
                    except Exception:
                        continue
    except Exception:
        pass
    return counts


def render_export_name(template, src_name, mtime, sender):
    """按命名模板生成导出文件名。占位符：[日期] [发送人] [原名] [原名去扩展]。"""
    date = datetime.fromtimestamp(mtime).strftime("%Y%m%d")
    name = os.path.basename(src_name)
    stem, ext = os.path.splitext(name)
    s = (template or "[日期]-[发送人]-[原名]").strip()
    s = s.replace("[日期]", date).replace("[原名去扩展]", stem)
    s = s.replace("[原名]", name).replace("[发送人]", re.sub(r'[\\/:*?"<>|]', "", sender or ""))
    s = re.sub(r"[-_—]{2,}", "-", s).strip(" -_—.")
    s = re.sub(r'[\\/:*?"<>|]', "", s)
    if not s:
        s = name
    if ext and not s.lower().endswith(ext.lower()):
        s += ext
    return s


load_tags()

# 文件名里可安全推断的发送人/群名前缀：明确分隔符，避免把普通文件名误判成人名
_SENDER_PATTERNS = [
    # 中文人名(2-4字) + 分隔符：张三-文件.pdf / 李四_合同.pdf
    # 只认纯中文短前缀，避免把「6A英语U1-4」「Unit1-学情」等文件名片段误判成人名
    re.compile(r"^([\u4e00-\u9fff]{2,4})[-—_]\s*\S"),
    re.compile(r"^[【\[]\s*([^】\]]{2,24})\s*[】\]]"),          # 【群名】文件 / [群名]文件
    re.compile(r"^[（(]\s*([^）)]{2,24})\s*[）)]"),             # （发送人）文件
]


def infer_sender(name):
    """从文件名保守推断发送人/群名；拿不到返回空串。
    只认明确的前缀分隔符，宁可漏判不误判（微信元数据在加密 DB，不强行读取）。"""
    if not name:
        return ""
    stem = os.path.splitext(os.path.basename(name))[0]
    for pat in _SENDER_PATTERNS:
        m = pat.match(stem)
        if m:
            s = m.group(1).strip(" ·-—_")
            # 排除纯数字/日期/常见非人名片段
            if s and not re.fullmatch(r"[\d\-\.]+", s) and len(s) >= 2:
                return s
    return ""


def sender_of(path, name):
    """发送人：优先用户手动标注，其次文件名推断。"""
    with SENDERS_LOCK:
        v = SENDERS.get(os.path.abspath(path))
    if v:
        return v
    return infer_sender(name)


load_senders()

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
    with CONFIG_FILE_LOCK:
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
            if (parent == "msg" and base.lower() == "file") or \
               (parent == "filestorage" and base.lower() == "file"):
                file_dirs.append(dp)
                dirs[:] = []
        # 每个文件目录对应自己的账号（不再把多账号合并成一个串）
        fdir_account = {}
        for d in file_dirs:
            # 账号名：向上找 msg / FileStorage 的父目录
            p = os.path.dirname(os.path.dirname(d))
            fdir_account[d] = os.path.basename(p) or os.path.basename(root)

        for fdir in file_dirs:
            account = fdir_account.get(fdir, os.path.basename(root))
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
                                "account": account, "cat": category_of(fn), "root": root,
                                "sender": sender_of(full, fn), "tags": tags_of(full)})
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
                        "rel": rel, "sender": sender_of(full, fn), "tags": tags_of(full)})
    return out


def dest_hashes():
    h = set()
    for f in dest_files():
        try:
            h.add(sha256(f["path"]))
        except Exception:
            pass
    return h


# ---------------- P2: 文件内容 / OCR 文字检索 ----------------
# 保守策略：索引只读取归档副本（可选只读源目录），不改动任何微信源文件。
TEXT_EXTS = {"txt", "md", "csv", "json", "xml", "log", "html", "htm", "rtf", "yaml", "yml"}
OOXML_EXTS = {"docx", "xlsx", "pptx"}
PDF_EXTS = {"pdf"}
IMAGE_EXTS = {"png", "jpg", "jpeg", "bmp", "webp", "tif", "tiff", "gif"}
SVG_EXTS = {"svg"}
INDEXABLE_EXTS = TEXT_EXTS | OOXML_EXTS | PDF_EXTS | IMAGE_EXTS | SVG_EXTS

_OCR_ENGINE = None
_OCR_LOCK = threading.Lock()
_OCR_LAST_ERR = ""

# Windows 内置 OCR（零安装）：PowerShell 调用 Windows.Media.Ocr，输出识别文本。
WIN_OCR_PS = r'''param([string]$ImagePath)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
function Wait-Op($op, [type]$ResultType) {
  $m = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.IsGenericMethodDefinition -and $_.GetParameters().Count -eq 1
  } | Select-Object -First 1
  if ($null -eq $m) { throw 'AsTask generic method not found' }
  $g = $m.MakeGenericMethod($ResultType)
  $task = $g.Invoke($null, @($op))
  $task.GetAwaiter().GetResult()
}
$null = [Windows.Storage.StorageFile, Windows.Foundation, ContentType=WindowsRuntime]
$null = [Windows.Storage.Streams.IRandomAccessStream, Windows.Foundation, ContentType=WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Foundation, ContentType=WindowsRuntime]
$null = [Windows.Graphics.Imaging.SoftwareBitmap, Windows.Foundation, ContentType=WindowsRuntime]
$null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType=WindowsRuntime]
$null = [Windows.Media.Ocr.OcrResult, Windows.Foundation, ContentType=WindowsRuntime]
$file = Wait-Op ([Windows.Storage.StorageFile]::GetFileFromPathAsync($ImagePath)) ([Windows.Storage.StorageFile])
$stream = Wait-Op ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
$decoder = Wait-Op ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
$bmp = Wait-Op ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
$engine = $null
foreach ($l in [Windows.Media.Ocr.OcrEngine]::AvailableRecognizerLanguages) {
  if ($l.LanguageTag -like 'zh*') {
    $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage($l)
    if ($null -ne $engine) { break }
  }
}
if ($null -eq $engine) { $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages() }
if ($null -eq $engine) { throw 'No OCR language available' }
$result = Wait-Op ($engine.RecognizeAsync($bmp)) ([Windows.Media.Ocr.OcrResult])
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$result.Text
'''


def _find_tesseract():
    try:
        exe = shutil.which("tesseract")
        if exe:
            return exe
    except Exception:
        pass
    cands = [r"C:\Program Files\Tesseract-OCR\tesseract.exe",
             r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
             os.path.join(os.environ.get("LOCALAPPDATA", ""), "Tesseract-OCR", "tesseract.exe")]
    for p in cands:
        if p and os.path.isfile(p):
            return p
    return ""


def ocr_engine():
    """返回 (engine, exe)：tesseract 或 windows。只探测一次，进程内缓存。"""
    global _OCR_ENGINE
    with _OCR_LOCK:
        if _OCR_ENGINE is None:
            exe = _find_tesseract()
            _OCR_ENGINE = ("tesseract", exe) if exe else ("windows", "")
        return _OCR_ENGINE


def _run_cmd(args, timeout=90):
    """静默运行外部命令并取 stdout（UTF-8 优先，GBK 回退）。失败返回空串。"""
    global _OCR_LAST_ERR
    try:
        kw = {}
        if os.name == "nt":
            kw["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
        p = subprocess.run(args, capture_output=True, timeout=timeout, **kw)
        raw = p.stdout or b""
        out = raw.decode("utf-8", "replace").strip()
        if "\ufffd" in out:
            out = raw.decode("gbk", "replace").strip()
        if p.returncode == 0:
            return out
        _OCR_LAST_ERR = (p.stderr or b"").decode("utf-8", "replace")[:400]
        return ""
    except Exception as e:
        _OCR_LAST_ERR = str(e)[:400]
        return ""


def ocr_image(path):
    """图片文字识别：优先 Tesseract（若安装），否则 Windows 内置 OCR。"""
    kind, exe = ocr_engine()
    if kind == "tesseract":
        for langs in ("chi_sim+eng", "eng"):
            text = _run_cmd([exe, path, "stdout", "-l", langs])
            if text:
                return text
        return ""
    script = os.path.join(os.environ.get("TEMP") or os.path.expanduser("~"), "wdm_win_ocr.ps1")
    try:
        with open(script, "w", encoding="ascii", newline="\n") as f:
            f.write(WIN_OCR_PS)
    except Exception:
        return ""
    return _run_cmd(["powershell.exe", "-NoProfile", "-STA", "-ExecutionPolicy", "Bypass",
                     "-File", script, "-ImagePath", path])


def _decode_bytes(raw):
    for enc in ("utf-8-sig", "utf-8", "gbk", "latin-1"):
        try:
            return raw.decode(enc)
        except Exception:
            continue
    return raw.decode("utf-8", "replace")


def _read_text_file(path, limit=2000000):
    try:
        with open(path, "rb") as f:
            return _decode_bytes(f.read(limit))
    except Exception:
        return ""


def _xml_plain(data):
    """从 XML/HTML 片段中取可见文字，解析失败则退化为去标签。"""
    try:
        root = ET.fromstring(data if isinstance(data, str) else data.decode("utf-8", "replace"))
        parts = []
        for el in root.iter():
            if el.text and el.text.strip():
                parts.append(el.text.strip())
            if el.tail and el.tail.strip():
                parts.append(el.tail.strip())
        return "\n".join(parts)
    except Exception:
        s = data if isinstance(data, str) else data.decode("utf-8", "replace")
        return re.sub(r"<[^>]+>", " ", s)


def _zip_read_capped(z, name, limit):
    """读取 ZIP 成员但最多 limit 字节，防压缩炸弹耗尽内存。"""
    if limit <= 0:
        return b""
    try:
        with z.open(name) as f:
            return f.read(limit)
    except Exception:
        return b""


MAX_OOXML_PART = 8 * 1024 * 1024     # 单个 OOXML 成员解压上限 8 MiB
MAX_OOXML_TOTAL = 32 * 1024 * 1024   # 整份 OOXML 解压总上限 32 MiB
MAX_PDF_INFLATE = 8 * 1024 * 1024    # 单个 PDF 流解压上限 8 MiB


def _inflate_capped(data, limit=MAX_PDF_INFLATE):
    """有界解压（zlib），最多返回 limit 字节；失败时原样返回输入。"""
    try:
        return zlib.decompressobj().decompress(data, limit)
    except Exception:
        return data


def _ooxml_text(path, ext):
    """从 docx/xlsx/pptx 的 OOXML 包里提取文字，纯标准库；解压大小有上限。"""
    parts = []
    try:
        with zipfile.ZipFile(path) as z:
            names = z.namelist()
            budget = MAX_OOXML_TOTAL

            def _read(name):
                nonlocal budget
                if budget <= 0:
                    return b""
                data = _zip_read_capped(z, name, min(MAX_OOXML_PART, budget))
                budget -= len(data)
                return data

            if ext == "docx":
                for n in names:
                    if n == "word/document.xml" or n.startswith("word/header") or \
                       n.startswith("word/footer") or n == "word/footnotes.xml":
                        raw_part = _read(n)
                        if raw_part:
                            parts.append(_xml_plain(raw_part))
            elif ext == "xlsx":
                shared = []
                if "xl/sharedStrings.xml" in names:
                    raw_part = _read("xl/sharedStrings.xml")
                    if raw_part:
                        root = ET.fromstring(raw_part)
                        for si in root:
                            shared.append("".join(t.text or "" for t in si.iter()
                                                  if t.tag.endswith("}t")))
                for n in names:
                    if not (n.startswith("xl/worksheets/sheet") and n.endswith(".xml")):
                        continue
                    raw_part = _read(n)
                    if not raw_part:
                        continue
                    root = ET.fromstring(raw_part)
                    for c in root.iter():
                        if not c.tag.endswith("}c"):
                            continue
                        t = c.attrib.get("t")
                        v = next((x.text for x in c if x.tag.endswith("}v")), None)
                        if t == "s" and v and v.isdigit() and int(v) < len(shared):
                            parts.append(shared[int(v)])
                        elif t == "inlineStr":
                            parts.append("".join(x.text or "" for x in c.iter()
                                                 if x.tag.endswith("}t")))
                        elif v:
                            parts.append(v)
            elif ext == "pptx":
                for n in sorted(names):
                    if n.startswith("ppt/slides/slide") and n.endswith(".xml"):
                        raw_part = _read(n)
                        if raw_part:
                            parts.append(_xml_plain(raw_part))
    except Exception:
        pass
    return "\n".join(p for p in parts if p)


def _pdf_text(path):
    """尽力提取 PDF 文本层（FlateDecode + Tj/TJ）；扫描版 PDF 无文本层时返回空。"""
    try:
        if os.path.getsize(path) > 30 * 1024 * 1024:
            return ""
        with open(path, "rb") as f:
            raw = f.read()
    except Exception:
        return ""
    chunks = []
    for m in re.finditer(rb"stream\r?\n?(.*?)endstream", raw, re.S):
        data = m.group(1)
        if len(data) > 8 * 1024 * 1024:
            continue
        data = _inflate_capped(data)
        if b"BT" not in data and b"Tj" not in data and b"TJ" not in data:
            continue
        s = data.decode("latin-1", "replace")
        for token in re.findall(r"\((?:\\.|[^\\()])*\)", s):
            txt = token[1:-1]
            txt = re.sub(r"\\([0-7]{1,3})", lambda mm: chr(int(mm.group(1), 8)), txt)
            txt = txt.replace("\\n", "\n").replace("\\r", "").replace("\\t", " ")
            if txt.strip():
                chunks.append(txt)
    return "\n".join(chunks)


def extract_content(path):
    """返回 (文字, 来源)：text / ooxml / pdf / ocr / svg。"""
    ext = os.path.splitext(path)[1].lstrip(".").lower()
    if ext in TEXT_EXTS:
        return _read_text_file(path), "text"
    if ext == "svg":
        return _xml_plain(_read_text_file(path)), "svg"
    if ext in OOXML_EXTS:
        return _ooxml_text(path, ext), "ooxml"
    if ext in PDF_EXTS:
        return _pdf_text(path), "pdf"
    if ext in IMAGE_EXTS:
        text = ocr_image(path)
        # Windows OCR 常把中文逐字用空格分开，归一化后检索更自然
        text = re.sub(r"(?<=[\u4e00-\u9fff])\s+(?=[\u4e00-\u9fff])", "", text)
        return text, "ocr"
    return "", ""


def load_index():
    try:
        if os.path.exists(INDEX_PATH):
            with open(INDEX_PATH, encoding="utf-8") as f:
                d = json.load(f)
            if isinstance(d, dict):
                return d
    except Exception:
        pass
    return {}


def save_index(idx):
    _ensure_dirs()
    tmp = INDEX_PATH + ".tmp"
    with INDEX_FILE_LOCK:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(idx, f, ensure_ascii=False)
        os.replace(tmp, INDEX_PATH)


def _index_set(**kw):
    with INDEX_LOCK:
        INDEX.update(kw)


def _index_wait():
    while True:
        with INDEX_LOCK:
            if INDEX["cancelled"]:
                return False
        if INDEX_PAUSE_EV.is_set():
            return True
        time.sleep(0.2)


def index_worker(opts):
    """后台索引：只读取文件内容（可选只读源目录），全程可暂停/取消。"""
    _index_set(running=True, paused=False, cancelled=False, phase="collect",
               done=0, total=0, message="", added=0, updated=0, skipped=0,
               errors=0, ocr=0, ocr_fail=0, ocr_err="", engine="", opts=opts)
    INDEX_PAUSE_EV.set()
    try:
        files = list(dest_files())
        if opts.get("include_sources"):
            files += source_files(all_source_roots())
        seen, uniq = set(), []
        for f in files:
            ap = os.path.abspath(f["path"])
            if ap in seen:
                continue
            seen.add(ap)
            ext = os.path.splitext(ap)[1].lstrip(".").lower()
            if ext in SKIP_EXT or ext not in INDEXABLE_EXTS:
                continue
            uniq.append(f)
        _index_set(total=len(uniq), phase="index")
        kind, _ = ocr_engine()
        _index_set(engine="Tesseract" if kind == "tesseract" else "Windows OCR")
        idx = load_index()
        for i, f in enumerate(uniq, 1):
            if not _index_wait():
                _index_set(phase="cancelled", message="索引已取消", done=i)
                save_index(idx)
                return
            ap = os.path.abspath(f["path"])
            old = idx.get(ap)
            try:
                st = os.stat(ap)
                if old and old.get("mtime") == st.st_mtime and old.get("size") == st.st_size:
                    with INDEX_LOCK:
                        INDEX["skipped"] += 1
                    continue
                text, source = extract_content(ap)
                with INDEX_LOCK:
                    if source == "ocr":
                        INDEX["ocr"] += 1
                        if not text:
                            INDEX["ocr_fail"] += 1
                            INDEX["ocr_err"] = _OCR_LAST_ERR[:200]
                if text:
                    idx[ap] = {"mtime": st.st_mtime, "size": st.st_size,
                               "name": f["name"], "cat": f.get("cat", "others"),
                               "text": text[:200000], "source": source, "ts": time.time()}
                    with INDEX_LOCK:
                        INDEX["updated" if old else "added"] += 1
                elif old:
                    idx.pop(ap, None)
            except Exception:
                with INDEX_LOCK:
                    INDEX["errors"] += 1
            with INDEX_LOCK:
                INDEX["done"] = i
        for ap in [k for k in idx if not os.path.exists(k)]:
            idx.pop(ap, None)
        save_index(idx)
        with INDEX_LOCK:
            snap = {k: INDEX.get(k, 0) for k in ("added", "updated", "skipped", "errors", "total")}
        track_event("index", total=snap["total"], added=snap["added"], errors=snap["errors"])
        _index_set(phase="done", message="索引完成：新增 {added}，更新 {updated}，跳过 {skipped}".format(**snap))
    except Exception as e:
        _index_set(phase="error", message=str(e))
    finally:
        _index_set(running=False)


def start_index(opts):
    """启动索引：同样先占位，避免并发请求重复建索引。"""
    with INDEX_LOCK:
        if INDEX["running"]:
            return False
        INDEX["running"] = True
    try:
        t = threading.Thread(target=index_worker, args=(opts or {},), daemon=True)
        t.start()
    except Exception:
        with INDEX_LOCK:
            INDEX["running"] = False
        raise
    return True


def index_status():
    with INDEX_LOCK:
        snap = {k: v for k, v in INDEX.items()}
    if not snap.get("engine"):
        kind, _ = ocr_engine()
        snap["engine"] = "Tesseract" if kind == "tesseract" else "Windows OCR"
    try:
        snap["indexed"] = len(load_index())
    except Exception:
        snap["indexed"] = 0
    return snap


def search_content(q, limit=200):
    """多关键词 AND 搜索索引文字；返回带摘要的结果。"""
    terms = [t.lower() for t in re.split(r"\s+", (q or "").strip()) if t]
    if not terms:
        return []
    idx = load_index()
    out = []
    for ap, rec in idx.items():
        if not os.path.exists(ap):
            continue
        text = rec.get("text", "") or ""
        low = text.lower()
        if not all(t in low for t in terms):
            continue
        pos = low.find(terms[0])
        start, end = max(0, pos - 40), min(len(text), pos + 120)
        snippet = re.sub(r"\s+", " ", text[start:end]).strip()
        name = rec.get("name") or os.path.basename(ap)
        out.append({"path": ap, "name": name, "size": rec.get("size", 0),
                    "mtime": rec.get("mtime", 0), "cat": rec.get("cat", "others"),
                    "source": rec.get("source", "text"), "snippet": snippet,
                    "sender": sender_of(ap, name)})
    out.sort(key=lambda x: -x["mtime"])
    return out[:limit]


# ---------------- v2.7: 发票识别与金额提取 ----------------
def load_invoices():
    """读取已识别的发票结果。"""
    try:
        if os.path.isfile(INVOICE_PATH):
            with open(INVOICE_PATH, encoding="utf-8") as f:
                d = json.load(f)
            if isinstance(d, list):
                return d
    except Exception:
        pass
    return []


def save_invoices(items):
    try:
        os.makedirs(os.path.dirname(INVOICE_PATH), exist_ok=True)
        tmp = INVOICE_PATH + ".tmp"
        with INVOICE_FILE_LOCK:
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(items, f, ensure_ascii=False, indent=2)
            os.replace(tmp, INVOICE_PATH)
        return True
    except Exception:
        return False


def invoice_scan(limit=2000):
    """扫描归档副本，识别发票并结构化金额，结果增量合并（按 path）。

    归档里已删除/移走的文件对应旧记录会被剔除，避免列表残留失效路径。
    """
    files = dest_files()
    paths = [f["path"] for f in files]
    stats = {}
    records = invoice.scan_files(paths, extract_content, limit=limit, stats=stats)
    with INVOICE_LOCK:
        old = load_invoices()
        by_path = {}
        for x in old:
            if not isinstance(x, dict) or not x.get("path"):
                continue
            p = x["path"]
            if os.path.isfile(p) and _in_archive(p):
                by_path[p] = x
        for r in records:
            r["scanned_at"] = time.time()
            by_path[r["path"]] = r
        items = sorted(by_path.values(),
                       key=lambda x: (-(x.get("amount") or 0), x.get("name") or ""))
        save_invoices(items)
    processed = stats.get("processed", len(paths))
    total = stats.get("total", len(paths))
    truncated = bool(stats.get("truncated"))
    track_event("invoice_scan", files=processed, found=len(records), truncated=truncated)
    return {"scanned": processed, "total": total, "truncated": truncated,
            "found": len(records), "items": items}


def invoice_report_csv():
    return invoice.to_csv(load_invoices())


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


# ---------------- v2: 源目录 / 扫描任务 ----------------
def all_source_roots():
    """自动探测 + 用户手动指定的源目录（去重）。"""
    roots = list(detect_sources())
    for d in (CFG.get("source_dirs") or []):
        if isinstance(d, str) and os.path.isdir(d):
            ap = os.path.abspath(d)
            if ap not in [os.path.abspath(r) for r in roots]:
                roots.append(d)
    return roots


def enumerate_accounts():
    """从源目录结构实时枚举账号，供扫描前选择。返回 account 名去重排序。"""
    accs = set()
    for root in all_source_roots():
        for fdir in _find_file_dirs(root):
            accs.add(_account_of(fdir, root))
    return sorted(accs)


def _find_file_dirs(root):
    """找出一个源根下所有账号的用户文件目录（新版 msg/file、旧版 FileStorage/File）。"""
    found = []
    for dp, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        base = os.path.basename(dp)
        parent = os.path.basename(os.path.dirname(dp)).lower()
        if (parent == "msg" and base.lower() == "file") or \
           (parent == "filestorage" and base.lower() == "file"):
            found.append(dp)
            dirs[:] = []
    return found


def _account_of(fdir, root):
    """从文件目录向上两层取账号名。"""
    p = os.path.dirname(os.path.dirname(fdir))
    return os.path.basename(p) or os.path.basename(root)


def _scan_set(**kw):
    with SCAN_LOCK:
        SCAN.update(kw)


def _scan_wait():
    """暂停点：返回 False 表示任务已被取消。"""
    while True:
        with SCAN_LOCK:
            if SCAN["cancelled"]:
                return False
        if SCAN_PAUSE_EV.is_set():
            return True
        time.sleep(0.2)


def scan_worker(opts):
    """后台扫描：收集 → 过滤 → 哈希比对，全程可暂停/取消。"""
    _scan_set(running=True, paused=False, cancelled=False, phase="collect",
              done=0, total=0, message="", files=[], roots=0,
              source_files=0, errors=0, opts=opts)
    SCAN_PAUSE_EV.set()
    try:
        roots = all_source_roots()
        _scan_set(roots=len(roots))
        if not roots:
            _scan_set(phase="error", message=_msg("web.err_no_source"))
            return
        if not _scan_wait():
            _scan_set(phase="cancelled", message=_msg("web.scan_cancelled"))
            return
        srcs = source_files(roots)
        _scan_set(source_files=len(srcs))

        accounts = set(opts.get("accounts") or [])
        cats = set(opts.get("cats") or [])
        mfrom = (opts.get("month_from") or "").strip()
        mto = (opts.get("month_to") or "").strip()
        smin = opts.get("size_min") or 0
        smax = opts.get("size_max") or 0
        filtered = []
        for f in srcs:
            if accounts and f["account"] not in accounts:
                continue
            if cats and f["cat"] not in cats:
                continue
            if mfrom and (not f["month"] or f["month"] < mfrom):
                continue
            if mto and (not f["month"] or f["month"] > mto):
                continue
            if smin and f["size"] < smin:
                continue
            if smax and f["size"] > smax:
                continue
            filtered.append(f)
        _scan_set(total=len(filtered), phase="hash")

        have = dest_hashes()
        new, seen, errors = [], set(), 0
        for i, f in enumerate(filtered, 1):
            if not _scan_wait():
                _scan_set(phase="cancelled", message=_msg("web.scan_cancelled"), done=i)
                return
            try:
                h = sha256(f["path"])
            except Exception:
                errors += 1
                with SCAN_LOCK:
                    SCAN["done"] = i
                    SCAN["errors"] = errors
                continue
            key = (h, f["name"])
            if h not in have and key not in seen:
                seen.add(key)
                item = dict(f)
                item["exists"] = os.path.exists(f["path"])
                item["local"] = True
                new.append(item)
            with SCAN_LOCK:
                SCAN["done"] = i
                SCAN["errors"] = errors
        track_event("scan", found=len(new), scanned=len(filtered), errors=errors)
        # 自动归档规则：仅对本次新发现的文件执行勾选了「扫描后自动」的规则
        auto_n = 0
        try:
            if new and any(x.get("auto") and x.get("enabled") for x in rules_list()):
                auto_n = rules_apply(files=new, auto=True).get("n", 0)
        except Exception:
            auto_n = 0
        _scan_set(files=new, phase="done", auto_archived=auto_n,
                  message=_msg("web.scan_done_short", n=len(new)))
    except Exception as e:
        _scan_set(phase="error", message=str(e))
    finally:
        _scan_set(running=False)


def start_scan(opts):
    """启动扫描：先原子占位，避免并发请求同时起多个扫描线程。"""
    with SCAN_LOCK:
        if SCAN["running"]:
            return False
        SCAN["running"] = True
    try:
        t = threading.Thread(target=scan_worker, args=(opts or {},), daemon=True)
        t.start()
    except Exception:
        with SCAN_LOCK:
            SCAN["running"] = False
        raise
    return True


def scan_status():
    with SCAN_LOCK:
        snap = {k: v for k, v in SCAN.items()}
        snap["files"] = list(snap["files"])
    return snap


# ---------------- v2: 空间分析 ----------------
CACHE_HINTS = ("cache", "thumb", "temp", "tmp", "缩略图")
RISK_EXT = ("apk", "exe", "msi", "dmg", "scr", "bat")


def clean_level(f):
    """清理分级：safe=缓存/临时/缩略图（可安全清理），risk=可执行/安装包（谨慎），normal=普通。
    注意：这里只是标注，实际删除只作用于归档副本，不碰微信源目录。"""
    rel = f.get("rel", f.get("name", "")).lower()
    ext = os.path.splitext(f["name"])[1].lstrip(".").lower()
    if ext in RISK_EXT:
        return "risk"
    if any(k in rel for k in CACHE_HINTS) or f["name"].endswith("_thumb.jpg"):
        return "safe"
    return "normal"


def _stat_by_cat(fs):
    by_cat = {}
    for f in fs:
        c = f["cat"]
        d = by_cat.setdefault(c, {"count": 0, "bytes": 0})
        d["count"] += 1
        d["bytes"] += f["size"]
    return by_cat


def _brief(f):
    x = {k: f.get(k) for k in ("path", "name", "size", "mtime", "cat", "rel")}
    x["account"] = f.get("account", "")
    x["level"] = clean_level(f)
    return x


def dashboard_data():
    """双口径大盘：微信源目录（只读） + 归档目录（可清理/去重）。"""
    # --- 源目录口径（只读，不提供删除）---
    srcs = source_files(all_source_roots())
    src_big = sorted(srcs, key=lambda x: -x["size"])[:40]
    src_safe = [f for f in srcs if clean_level(f) == "safe"][:40]
    # --- 归档口径（可清理）---
    fs = dest_files()
    big = sorted(fs, key=lambda x: -x["size"])[:40]
    risk = [f for f in fs if clean_level(f) != "normal"][:40]
    groups = {}
    for f in fs:
        if f["size"] < 1024:
            continue
        try:
            h = sha256(f["path"])
        except Exception:
            continue
        groups.setdefault(h, []).append(f)
    dups = [g for g in groups.values() if len(g) > 1]
    dups.sort(key=lambda g: -(len(g) - 1) * g[0]["size"])
    return {
        "by_cat": _stat_by_cat(fs), "total_bytes": sum(f["size"] for f in fs),
        "total_count": len(fs),
        "big": [_brief(x) for x in big],
        "risk": [_brief(x) for x in risk],
        "dups": [[_brief(x) for x in g] for g in dups[:20]],
        "dup_waste": sum((len(g) - 1) * g[0]["size"] for g in dups),
        # 源目录（只读）
        "src_by_cat": _stat_by_cat(srcs),
        "src_total_bytes": sum(f["size"] for f in srcs),
        "src_total_count": len(srcs),
        "src_accounts": sorted({f["account"] for f in srcs}),
        "src_big": [_brief(x) for x in src_big],
        "src_safe": [_brief(x) for x in src_safe],
    }


# ---------------- v2: 应用内回收站 + 报告 ----------------
REPORT_LOCK = threading.Lock()


def _ensure_dirs():
    os.makedirs(TRASH_DIR, exist_ok=True)
    os.makedirs(REPORT_DIR, exist_ok=True)


def write_report(action, moved, failed, extra=None):
    _ensure_dirs()
    rec = {"time": datetime.now().isoformat(timespec="seconds"),
           "action": action, "moved": moved, "failed": failed,
           "bytes": sum(x.get("size", 0) for x in moved)}
    if extra:
        rec.update(extra)
    p = os.path.join(REPORT_DIR, "report.jsonl")
    # Windows 下并发 append 同一文件会抛 PermissionError，必须串行写
    with REPORT_LOCK:
        with open(p, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec


def list_reports():
    p = os.path.join(REPORT_DIR, "report.jsonl")
    out = []
    if os.path.isfile(p):
        try:
            with REPORT_LOCK:
                with open(p, encoding="utf-8") as f:
                    out = [json.loads(line) for line in f if line.strip()]
        except Exception:
            pass
    return list(reversed(out[-30:]))


def app_trash_add(paths, reason=""):
    """移入应用内回收站：每个任务一个子目录 + meta.json，支持恢复。"""
    _ensure_dirs()
    tid = datetime.now().strftime("%Y%m%d-%H%M%S-") + os.urandom(3).hex()
    box = os.path.join(TRASH_DIR, tid)
    os.makedirs(box, exist_ok=True)
    moved, failed = [], []
    for p in paths:
        if not isinstance(p, str) or not os.path.isfile(p):
            continue
        try:
            size = os.path.getsize(p)
            dst = os.path.join(box, os.path.basename(p))
            i = 1
            while os.path.exists(dst):
                base, ext = os.path.splitext(os.path.basename(p))
                dst = os.path.join(box, f"{base} ({i}){ext}")
                i += 1
            shutil.move(p, dst)
            moved.append({"orig": p, "stored": dst,
                          "name": os.path.basename(p), "size": size})
        except Exception as e:
            failed.append({"path": p, "error": str(e)})
    meta = {"id": tid, "time": datetime.now().isoformat(timespec="seconds"),
            "reason": reason, "files": moved, "failed": failed}
    with open(os.path.join(box, "meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    write_report("trash", moved, failed, {"reason": reason, "id": tid})
    return {"ok": not failed, "n": len(moved), "failed": failed, "id": tid}


def app_trash_list():
    _ensure_dirs()
    out = []
    for name in sorted(os.listdir(TRASH_DIR), reverse=True):
        meta = os.path.join(TRASH_DIR, name, "meta.json")
        if not os.path.isfile(meta):
            continue
        try:
            with open(meta, encoding="utf-8") as f:
                out.append(json.load(f))
        except Exception:
            pass
    return out


def _load_trash_meta(tid):
    p = os.path.join(TRASH_DIR, os.path.basename(tid), "meta.json")
    if not os.path.isfile(p):
        return None, None
    with open(p, encoding="utf-8") as f:
        return json.load(f), os.path.dirname(p)


def app_trash_restore(tids):
    restored, failed = [], []
    for tid in tids:
        meta, box = _load_trash_meta(tid)
        if not meta:
            continue
        ok_items = []
        for x in meta.get("files", []):
            src, dst = x.get("stored", ""), x.get("orig", "")
            if not os.path.isfile(src):
                continue
            try:
                target = dst
                if os.path.exists(target):
                    base, ext = os.path.splitext(dst)
                    i = 1
                    while os.path.exists(f"{base} ({i}){ext}"):
                        i += 1
                    target = f"{base} ({i}){ext}"
                os.makedirs(os.path.dirname(target), exist_ok=True)
                shutil.move(src, target)
                ok_items.append({"orig": dst, "restored_to": target,
                                 "name": x.get("name", ""), "size": x.get("size", 0)})
            except Exception as e:
                failed.append({"path": dst, "error": str(e)})
        os.remove(os.path.join(box, "meta.json"))
        write_report("restore", ok_items, failed, {"id": tid})
        restored.extend(ok_items)
    return {"ok": not failed, "n": len(restored), "failed": failed}


def app_trash_purge(tids):
    removed, failed = [], []
    for tid in tids:
        meta, box = _load_trash_meta(tid)
        if not meta:
            continue
        for x in meta.get("files", []):
            p = x.get("stored", "")
            try:
                if os.path.isfile(p):
                    os.remove(p)
                removed.append({"name": x.get("name", ""), "size": x.get("size", 0),
                                "orig": x.get("orig", "")})
            except Exception as e:
                failed.append({"path": p, "error": str(e)})
        try:
            shutil.rmtree(box, ignore_errors=True)
        except Exception:
            pass
    write_report("purge", removed, failed)
    return {"ok": not failed, "n": len(removed), "failed": failed}


# ---------------- P2: 手动选择性备份 ----------------
def _backup_root():
    os.makedirs(BACKUP_DIR, exist_ok=True)
    return BACKUP_DIR


def _load_backup_dirs():
    """读取所有用过的备份根目录（含默认目录），用于跨目录列出/恢复备份。"""
    dirs = [BACKUP_DIR]
    try:
        if os.path.isfile(BACKUP_INDEX):
            with open(BACKUP_INDEX, encoding="utf-8") as f:
                d = json.load(f)
            if isinstance(d, list):
                for x in d:
                    if isinstance(x, str) and x and x not in dirs:
                        dirs.append(x)
    except Exception:
        pass
    return dirs


def _remember_backup_dir(dest):
    """把自定义备份根目录记入索引，便于之后列出与恢复。"""
    dest = os.path.abspath(dest)
    try:
        os.makedirs(os.path.dirname(BACKUP_INDEX), exist_ok=True)
        with BACKUP_INDEX_LOCK:
            # 读改写必须整体持锁，否则并发登记会丢目录
            dirs = _load_backup_dirs()
            if dest not in dirs:
                dirs.append(dest)
                with open(BACKUP_INDEX, "w", encoding="utf-8") as f:
                    json.dump(dirs, f, ensure_ascii=False)
    except Exception:
        pass


def _find_file_meta(path):
    """在归档/源目录里找文件的元信息（sender/mtime/cat），找不到就用文件系统兜底。"""
    ap = os.path.abspath(path)
    try:
        for f in dest_files() + source_files(all_source_roots()):
            if os.path.abspath(f.get("path", "")) == ap:
                return f
    except Exception:
        pass
    return None


def backup_create(paths, dest="", template="", keep_rel=False):
    """手动备份：把勾选文件复制到独立任务目录，写 manifest.json 支持恢复。
    只复制不移动，微信源文件与归档源文件都不受影响。"""
    _backup_root()
    dest = os.path.abspath(dest) if dest else BACKUP_DIR
    try:
        os.makedirs(dest, exist_ok=True)
    except Exception as e:
        return {"ok": False, "error": str(e)}
    _remember_backup_dir(dest)
    tid = datetime.now().strftime("%Y%m%d-%H%M%S-") + os.urandom(3).hex()
    task_dir = os.path.join(dest, "bk-" + tid)
    try:
        os.makedirs(task_dir, exist_ok=True)
    except Exception as e:
        return {"ok": False, "error": str(e)}
    saved, failed = [], []
    seen = {}
    for p in paths:
        if not isinstance(p, str) or not os.path.isfile(p):
            continue
        try:
            meta = _find_file_meta(p)
            name = os.path.basename(p)
            sender = (meta or {}).get("sender") or sender_of(p, name)
            mtime = (meta or {}).get("mtime") or os.path.getmtime(p)
            out_name = render_export_name(template, name, mtime, sender)
            # keep_rel：在归档目录内时保留“分类/子目录”相对结构
            rel_out = ""
            if keep_rel:
                try:
                    root = os.path.abspath(dest_dir())
                    ap = os.path.abspath(p)
                    if ap.lower().startswith(root.lower() + os.sep):
                        rel_out = os.path.dirname(os.path.relpath(ap, root))
                except Exception:
                    rel_out = ""
            sub = os.path.join(task_dir, rel_out) if rel_out else task_dir
            os.makedirs(sub, exist_ok=True)
            target = os.path.join(sub, out_name)
            if os.path.abspath(target) in seen or os.path.exists(target):
                base, ext = os.path.splitext(out_name)
                i = seen.get(os.path.abspath(target), 1)
                while os.path.exists(os.path.join(sub, f"{base} ({i}){ext}")):
                    i += 1
                target = os.path.join(sub, f"{base} ({i}){ext}")
                seen[os.path.abspath(target)] = i + 1
            shutil.copy2(p, target)
            saved.append({"orig": os.path.abspath(p), "name": os.path.basename(target),
                          "rel": os.path.relpath(target, task_dir).replace("\\", "/"),
                          "size": os.path.getsize(target), "sender": sender or "",
                          "sha256": sha256(target)})
        except Exception as e:
            failed.append({"path": p, "error": str(e)})
    manifest = {"id": tid, "time": datetime.now().isoformat(timespec="seconds"),
                "dest": dest, "template": template or "", "keep_rel": bool(keep_rel),
                "count": len(saved), "bytes": sum(x["size"] for x in saved),
                "files": saved, "failed": failed}
    with open(os.path.join(task_dir, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    write_report("backup", [{"path": x["orig"], "size": x["size"]} for x in saved],
                 failed, {"id": tid, "dest": dest})
    track_event("backup", n=len(saved), failed=len(failed), bytes=manifest["bytes"])
    return {"ok": not failed and bool(saved), "id": tid, "n": len(saved),
            "failed": failed, "dest": dest, "bytes": manifest["bytes"]}


# ---------------- v2.8: 分享历史 / 清理 ----------------
def _share_history_load():
    """读取分享历史；容错返回列表。调用方需持 SHARE_HISTORY_LOCK。"""
    try:
        if os.path.isfile(SHARE_HISTORY):
            with open(SHARE_HISTORY, encoding="utf-8") as f:
                d = json.load(f)
            if isinstance(d, list):
                return [x for x in d if isinstance(x, dict)]
    except Exception:
        pass
    return []


def _share_history_save(items):
    try:
        d = os.path.dirname(SHARE_HISTORY)
        if d:
            os.makedirs(d, exist_ok=True)
        tmp = SHARE_HISTORY + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(items, f, ensure_ascii=False, indent=2)
        os.replace(tmp, SHARE_HISTORY)
        return True
    except Exception:
        return False


def _share_history_add(entry):
    """追加一条分享历史（同一路径覆盖旧记录），只保留最近 500 条。"""
    try:
        ap = os.path.abspath(str(entry.get("path", "")))
        if not ap:
            return
        entry = dict(entry, path=ap)
        with SHARE_HISTORY_LOCK:
            items = [x for x in _share_history_load()
                     if os.path.abspath(str(x.get("path", ""))) != ap]
            items.append(entry)
            _share_history_save(items[-500:])
    except Exception:
        pass


def _share_history_remove(path):
    try:
        ap = os.path.abspath(str(path))
        with SHARE_HISTORY_LOCK:
            items = _share_history_load()
            keep = [x for x in items
                    if os.path.abspath(str(x.get("path", ""))) != ap]
            if len(keep) != len(items):
                _share_history_save(keep)
    except Exception:
        pass


def _zip_meta(path, fallback=None):
    """读取 ZIP 的文件数与是否加密；读不了时退回历史记录里的值。"""
    fb = fallback if isinstance(fallback, dict) else {}
    n = fb.get("n")
    enc = fb.get("encrypted")
    try:
        with zipfile.ZipFile(path) as z:
            infos = z.infolist()
            n = len(infos)
            enc = any(bool(i.flag_bits & 0x1) for i in infos)
    except Exception:
        pass
    return n, (None if enc is None else bool(enc))


def share_list():
    """列出可管理的分享包：默认分享目录内的 ZIP + 分享历史中仍存在的 ZIP。

    时间/大小取文件当前状态，文件数/是否加密直接读 ZIP 判断；按时间倒序。
    """
    by_path = {}
    with SHARE_HISTORY_LOCK:
        hist = _share_history_load()
    for x in hist:
        p = x.get("path")
        if isinstance(p, str) and p:
            ap = os.path.abspath(p)
            if os.path.isfile(ap):
                by_path[ap] = x
    try:
        if os.path.isdir(SHARE_DIR):
            for fn in os.listdir(SHARE_DIR):
                if not fn.lower().endswith(".zip"):
                    continue
                ap = os.path.abspath(os.path.join(SHARE_DIR, fn))
                if os.path.isfile(ap) and ap not in by_path:
                    by_path[ap] = {}
    except Exception:
        pass
    items = []
    for ap, meta in by_path.items():
        try:
            st = os.stat(ap)
        except Exception:
            continue
        n, enc = _zip_meta(ap, meta)
        items.append({
            "path": ap, "name": os.path.basename(ap),
            "n": n, "bytes": st.st_size,
            "mtime": st.st_mtime,
            "time": datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
            "encrypted": enc,
            "dest": os.path.dirname(ap),
            "recorded": bool(meta),
        })
    items.sort(key=lambda x: (x.get("mtime") or 0), reverse=True)
    return {"ok": True, "items": items}


def _share_in_scope(path):
    """只允许管理默认分享目录内或分享历史里的 ZIP，避免成为任意文件删除接口。"""
    ap = os.path.abspath(path)
    try:
        real = os.path.realpath(ap)
        base = os.path.realpath(SHARE_DIR)
        if real.lower().startswith(base.lower() + os.sep):
            return True
    except Exception:
        pass
    with SHARE_HISTORY_LOCK:
        hist = _share_history_load()
    for x in hist:
        p = x.get("path")
        if not isinstance(p, str) or not p:
            continue
        try:
            if os.path.realpath(os.path.abspath(p)) == os.path.realpath(ap):
                return True
        except Exception:
            continue
    return False


def share_delete(path):
    """删除分享包：移入系统回收站（可恢复），并同步清理分享历史。"""
    if not isinstance(path, str) or not path.strip():
        return {"ok": False, "error": _v2t("v2.share_bad_path")}
    ap = os.path.abspath(path)
    if not ap.lower().endswith(".zip") or not os.path.isfile(ap) \
            or not _share_in_scope(ap):
        return {"ok": False, "error": _v2t("v2.share_bad_path")}
    ok, fails = to_recycle_bin([ap])
    if not fails:
        _share_history_remove(ap)
    write_report("share_delete", [], fails, {"path": ap})
    track_event("share_delete", n=1 if not fails else 0, failed=len(fails))
    res = {"ok": not fails, "n": 1 if not fails else 0, "failed": fails}
    if fails:
        res["error"] = str(fails[0][1]) if len(fails[0]) > 1 else _v2t("web.err_fail")
    return res


def share_zip(paths, dest="", name="", template="", keep_rel=False, password=""):
    """v2.8 打包分享：把勾选的已整理副本打成一个 ZIP，便于发送。

    安全门与保险箱一致：只接受归档目录内的文件，绝不打包微信源文件。
    与 backup_create 的区别：产出单个可发送的 ZIP，不生成可恢复的 manifest。
    所有校验均在触碰磁盘之前完成：缺加密组件、密码过短、无有效文件时不会
    创建保存目录或留下任何文件。打包本身由 share.build_zip 原子写入。
    """
    valid = [p for p in (paths or []) if isinstance(p, str) and _in_archive(p)]
    if not valid:
        return {"ok": False, "error": _v2t("v2.share_no_valid"), "n": 0}
    if password and not share.can_encrypt():
        msg = share.NEED_PYZIPPER_MSG
        return {"ok": False, "error": msg, "n": 0,
                "warning": msg, "warning_code": "need_pyzipper"}
    if password and len(password) < 6:
        return {"ok": False, "error": _v2t("v2.share_pwd_weak"), "n": 0}

    dest = os.path.abspath(dest) if dest else SHARE_DIR
    base = str(name or "").strip()
    if base:
        base = re.sub(r'[\\/:*?"<>|]', "", base).strip(" .")
        if base.lower().endswith(".zip"):
            base = base[:-4]
        base = base or "share"
    else:
        base = "分享-" + datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + os.urandom(3).hex()
    out_path = os.path.join(dest, base + ".zip")
    i = 1
    while os.path.exists(out_path):
        out_path = os.path.join(dest, "%s (%d).zip" % (base, i))
        i += 1

    names, rels = [], []
    root = os.path.realpath(dest_dir())
    try:
        for p in valid:
            nm = os.path.basename(p)
            mtime = os.path.getmtime(p)
            names.append(render_export_name(template, nm, mtime, sender_of(p, nm)))
            rel = ""
            if keep_rel:
                ap = os.path.realpath(p)
                if ap.lower().startswith(root.lower() + os.sep):
                    rel = os.path.dirname(os.path.relpath(ap, root))
            rels.append(rel)
    except Exception as e:
        failed = {"path": str(p), "error": str(e)}
        return {"ok": False, "n": 0,
                "error": _v2t("v2.share_err_read") + " (%s)" % os.path.basename(str(p)),
                "failed": [failed]}

    res = share.build_zip(valid, out_path, names=names, rels=rels, password=password)
    res.setdefault("dest", dest)
    if res.get("ok"):
        _share_history_add({
            "path": res.get("path") or out_path,
            "name": os.path.basename(res.get("path") or out_path),
            "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "n": res.get("n", 0), "bytes": res.get("bytes", 0),
            "encrypted": bool(res.get("encrypted")),
            "dest": dest,
        })
        write_report("share", [{"path": x["path"], "size": x["size"]} for x in res["files"]],
                     res.get("failed", []), {"zip": out_path, "encrypted": res["encrypted"]})
        track_event("share", n=res["n"], failed=len(res.get("failed", [])),
                    bytes=res["bytes"], encrypted=bool(res["encrypted"]))
    return res


def backup_list():
    """列出备份任务（按时间倒序），扫描所有已知备份根目录。"""
    out = []
    for root in _load_backup_dirs():
        try:
            for name in sorted(os.listdir(root), reverse=True):
                meta = os.path.join(root, name, "manifest.json")
                if not os.path.isfile(meta):
                    continue
                try:
                    with open(meta, encoding="utf-8") as f:
                        d = json.load(f)
                    d["task_dir"] = os.path.dirname(meta)
                    out.append(d)
                except Exception:
                    continue
        except Exception:
            continue
    out.sort(key=lambda x: x.get("time", ""), reverse=True)
    return out


def _backup_meta(bid):
    tid = os.path.basename(str(bid))
    for root in _load_backup_dirs():
        meta = os.path.join(root, "bk-" + tid, "manifest.json")
        if os.path.isfile(meta):
            with open(meta, encoding="utf-8") as f:
                return json.load(f), os.path.dirname(meta)
    return None, None


def backup_restore(bid):
    """恢复到原路径：文件已存在则不覆盖，另存为 (1)。复制而非移动，备份保留。"""
    meta, task_dir = _backup_meta(bid)
    if not meta:
        return {"ok": False, "error": "backup not found"}
    restored, failed = [], []
    for x in meta.get("files", []):
        src = os.path.join(task_dir, x.get("rel", "").replace("/", os.sep))
        orig = x.get("orig", "")
        if not os.path.isfile(src) or not orig:
            continue
        try:
            target = orig
            if os.path.exists(target):
                base, ext = os.path.splitext(orig)
                i = 1
                while os.path.exists(f"{base} ({i}){ext}"):
                    i += 1
                target = f"{base} ({i}){ext}"
            os.makedirs(os.path.dirname(target), exist_ok=True)
            shutil.copy2(src, target)
            restored.append({"orig": orig, "restored_to": target,
                             "name": os.path.basename(target), "size": x.get("size", 0)})
        except Exception as e:
            failed.append({"path": orig, "error": str(e)})
    write_report("backup_restore", restored, failed, {"id": bid})
    track_event("backup_restore", n=len(restored), failed=len(failed))
    return {"ok": not failed and bool(restored), "n": len(restored), "failed": failed}


def backup_delete(bid):
    """删除备份任务：整目录移入系统回收站，防误删。"""
    meta, task_dir = _backup_meta(bid)
    if not meta:
        return {"ok": False, "error": "backup not found"}
    ok, fails = to_recycle_bin([task_dir])
    write_report("backup_delete", [], fails, {"id": bid})
    track_event("backup_delete", n=1)
    return {"ok": not fails, "n": 1, "failed": fails}


def backup_file_detail(bid):
    meta, task_dir = _backup_meta(bid)
    if not meta:
        return None
    files = []
    for x in meta.get("files", []):
        p = os.path.join(task_dir, x.get("rel", "").replace("/", os.sep))
        files.append({"name": x.get("name", ""), "rel": x.get("rel", ""),
                      "size": x.get("size", 0), "sender": x.get("sender", ""),
                      "exists": os.path.isfile(p)})
    return {"id": meta.get("id"), "time": meta.get("time"), "files": files}


# ---------------- P2: 自动归档规则（按人/群、类型、时间）----------------
RULES = []
RULES_LOCK = threading.Lock()
RULES_FILE_LOCK = threading.Lock()


def _safe_subdir(s):
    """目标子目录：相对路径，去掉非法字符与 ..，防止写到归档根目录之外。"""
    parts = []
    for part in str(s or "").strip().replace("\\", "/").split("/"):
        part = re.sub(r'[\\/:*?"<>|]', "", part).strip(" .")
        if part in ("", ".", ".."):
            continue
        parts.append(part[:40])
    return "/".join(parts[:6])


def _normalize_rule(r):
    cats = r.get("cats") or []
    if isinstance(cats, str):
        cats = [x.strip() for x in re.split(r"[,，;；]", cats) if x.strip()]
    cats = [c for c in cats if c in CAT_ZH][:6]

    def _month(v):
        v = str(v or "").strip()
        m = re.fullmatch(r"(\d{4})-(\d{2})", v)
        # 只接受真实月份（01-12），避免 2026-13 这类永远匹配不到的值
        return v if m and 1 <= int(m.group(2)) <= 12 else ""

    try:
        days = max(0, min(3650, int(r.get("days") or 0)))
    except Exception:
        days = 0
    try:
        enabled = bool(r.get("enabled", True))
    except Exception:
        enabled = True
    try:
        auto = bool(r.get("auto", False))
    except Exception:
        auto = False
    return {
        "id": str(r.get("id") or "").strip() or ("r-" + os.urandom(4).hex()),
        "name": str(r.get("name") or "").strip()[:60] or "未命名规则",
        "enabled": enabled, "auto": auto,
        "sender": str(r.get("sender") or "").strip()[:60],
        "keyword": str(r.get("keyword") or "").strip()[:80],
        "cats": cats,
        "month_from": _month(r.get("month_from")),
        "month_to": _month(r.get("month_to")),
        "days": days,
        "subdir": _safe_subdir(r.get("subdir")),
        "template": str(r.get("template") or "").strip()[:100],
        "tag": str(r.get("tag") or "").strip()[:24],
        "created": str(r.get("created") or datetime.now().isoformat(timespec="seconds")),
    }


def load_rules():
    global RULES
    try:
        if os.path.isfile(RULES_PATH):
            with open(RULES_PATH, encoding="utf-8") as f:
                d = json.load(f)
            if isinstance(d, list):
                RULES = [_normalize_rule(x) for x in d if isinstance(x, dict)]
                return
    except Exception:
        pass
    RULES = []


def save_rules():
    try:
        os.makedirs(os.path.dirname(RULES_PATH), exist_ok=True)
        tmp = RULES_PATH + ".tmp"
        with RULES_FILE_LOCK:
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(RULES, f, ensure_ascii=False, indent=2)
            os.replace(tmp, RULES_PATH)
        return True
    except Exception:
        return False


def rule_match(f, r):
    """规则条件按 AND 匹配；留空的条件表示不限。"""
    if not r.get("enabled", True):
        return False
    sender = str(r.get("sender") or "").strip().lower()
    if sender and sender not in str(f.get("sender") or "").lower():
        return False
    kw = str(r.get("keyword") or "").strip().lower()
    if kw and kw not in str(f.get("name") or "").lower():
        return False
    cats = r.get("cats") or []
    if cats and f.get("cat") not in cats:
        return False
    month = str(f.get("month") or "")
    if not month and f.get("mtime"):
        try:
            month = datetime.fromtimestamp(float(f["mtime"])).strftime("%Y-%m")
        except Exception:
            month = ""
    if r.get("month_from") and (not month or month < r["month_from"]):
        return False
    if r.get("month_to") and (not month or month > r["month_to"]):
        return False
    if r.get("days"):
        try:
            age = time.time() - float(f.get("mtime") or 0)
            if age < 0 or age > int(r["days"]) * 86400:
                return False
        except Exception:
            return False
    return True


def rule_preview(rid="", limit=200, rule=None):
    """预览规则命中（只读，不复制）。rule 字段用于预览尚未保存的规则。"""
    if rule is not None:
        rules = [_normalize_rule(rule)]
    else:
        with RULES_LOCK:
            rules = [dict(x) for x in RULES]
        rules = [r for r in rules if r["id"] == rid] if rid else [r for r in rules if r["enabled"]]
    if not rules:
        return {"items": [], "rules": [], "truncated": False}
    items = []
    try:
        for f in source_files(all_source_roots()):
            for r in rules:
                if not rule_match(f, r):
                    continue
                items.append({"path": f["path"], "name": f["name"], "size": f["size"],
                              "mtime": f["mtime"], "sender": f.get("sender") or "",
                              "cat": f.get("cat") or "", "rule_id": r["id"],
                              "rule_name": r["name"], "subdir": r["subdir"]})
                break
            if len(items) >= limit:
                break
    except Exception:
        pass
    return {"items": items, "truncated": len(items) >= limit,
            "rules": [{"id": r["id"], "name": r["name"]} for r in rules]}


def rules_apply(ids=None, files=None, auto=False):
    """执行规则：命中源文件复制到归档子目录（去重、不删源），可选打标签。
    auto=True 只跑勾选了「扫描后自动执行」的规则；手动执行跑指定规则或全部启用规则。"""
    with RULES_LOCK:
        rules = [dict(x) for x in RULES]
    if auto:
        rules = [r for r in rules if r["enabled"] and r.get("auto")]
    elif ids:
        idset = set(ids)
        rules = [r for r in rules if r["enabled"] and r["id"] in idset]
    else:
        rules = [r for r in rules if r["enabled"]]
    if not rules:
        return {"ok": True, "n": 0, "skipped": 0, "failed": [], "rules": 0}
    if files is None:
        try:
            files = source_files(all_source_roots())
        except Exception:
            files = []
    have = dest_hashes()
    root = os.path.abspath(dest_dir())
    saved, skipped, failed, used = [], 0, [], set()
    for f in files:
        p = os.path.abspath(str(f.get("path") or ""))
        if not os.path.isfile(p):
            continue
        for r in rules:
            if not rule_match(f, r):
                continue
            try:
                h = sha256(p)
                if h in have:
                    skipped += 1
                    break
                sub = r["subdir"].replace("/", os.sep)
                outdir = os.path.join(root, sub) if sub else root
                os.makedirs(outdir, exist_ok=True)
                name = render_export_name(r.get("template") or "[原名]", f["name"],
                                          f["mtime"], f.get("sender") or "")
                target = os.path.join(outdir, name)
                if os.path.abspath(target).lower() in used or os.path.exists(target):
                    base, ext = os.path.splitext(name)
                    i = 1
                    while (os.path.exists(os.path.join(outdir, f"{base} ({i}){ext}"))
                           or os.path.join(outdir, f"{base} ({i}){ext}").lower() in used):
                        i += 1
                    target = os.path.join(outdir, f"{base} ({i}){ext}")
                shutil.copy2(p, target)
                used.add(os.path.abspath(target).lower())
                have.add(h)
                saved.append({"path": p, "target": target, "rule": r["id"],
                              "size": os.path.getsize(target), "rule_name": r["name"]})
                if r.get("tag"):
                    try:
                        ts = tags_of(target)
                        if r["tag"] not in ts:
                            set_tags(target, ts + [r["tag"]])
                    except Exception:
                        pass
            except Exception as e:
                failed.append({"path": p, "error": str(e)})
            break
    write_report("rule_apply", [{"path": x["path"], "target": x["target"],
                                 "rule": x["rule"], "size": x["size"]} for x in saved],
                 failed, {"rules": len(rules), "skipped": skipped, "auto": bool(auto)})
    track_event("rule_apply", n=len(saved), skipped=skipped, failed=len(failed), rules=len(rules))
    return {"ok": not failed, "n": len(saved), "skipped": skipped,
            "failed": failed, "rules": len(rules)}


def rule_save(rule):
    global RULES
    r = _normalize_rule(rule or {})
    with RULES_LOCK:
        replaced = False
        for i, old in enumerate(RULES):
            if old.get("id") == r["id"]:
                r["created"] = old.get("created") or r["created"]
                RULES[i] = r
                replaced = True
                break
        if not replaced:
            RULES.append(r)
        snap = [dict(x) for x in RULES]
    save_rules()
    track_event("rule_save", n=1)
    return r


def rule_delete(rid):
    global RULES
    with RULES_LOCK:
        before = len(RULES)
        RULES = [x for x in RULES if x.get("id") != rid]
        removed = before != len(RULES)
        snap = [dict(x) for x in RULES]
    if removed:
        save_rules()
        track_event("rule_delete", n=1)
    return removed


def rule_toggle(rid, enabled):
    global RULES
    with RULES_LOCK:
        found = False
        for x in RULES:
            if x.get("id") == rid:
                x["enabled"] = bool(enabled)
                found = True
                break
        snap = [dict(x) for x in RULES]
    if found:
        save_rules()
        track_event("rule_toggle", n=1)
    return found


def rules_list():
    with RULES_LOCK:
        return [dict(x) for x in RULES]


load_rules()


def is_safe_preview(path):
    """仅允许预览归档目录或已配置源目录内的文件，防目录穿越。"""
    if not isinstance(path, str) or not os.path.isfile(path):
        return False
    ap = os.path.abspath(path)
    bases = [os.path.abspath(dest_dir())] + [os.path.abspath(r) for r in all_source_roots()]
    return any(ap.lower().startswith(b.lower() + os.sep) for b in bases)


def _in_archive(path):
    """保险箱 / 打包分享只接受归档目录内的副本：源目录文件不加密、不打包、不移动。
    用 realpath 比较，归档目录内指向外部的符号链接也会被拒绝。"""
    if not isinstance(path, str) or not os.path.isfile(path):
        return False
    ap = os.path.realpath(path)
    base = os.path.realpath(dest_dir())
    return ap.lower().startswith(base.lower() + os.sep)


def open_folder(path):
    """用系统文件管理器打开目录（跨平台：Windows / macOS / Linux）。"""
    p = os.path.abspath(path)
    if sys.platform.startswith("win"):
        os.startfile(p)
    elif sys.platform == "darwin":
        subprocess.Popen(["open", p])
    else:
        subprocess.Popen(["xdg-open", p])


def open_in_os(path):
    """用系统默认程序打开文件（跨平台：Windows / macOS / Linux）。"""
    p = os.path.abspath(path)
    if sys.platform.startswith("win"):
        os.startfile(p)
    elif sys.platform == "darwin":
        subprocess.Popen(["open", p])
    else:
        subprocess.Popen(["xdg-open", p])


def reveal_in_os(path):
    """在系统文件管理器中定位指定文件（跨平台）。"""
    p = os.path.normpath(os.path.abspath(path))
    if sys.platform.startswith("win"):
        subprocess.Popen(["explorer", "/select,", p])
    elif sys.platform == "darwin":
        subprocess.Popen(["open", "-R", p])
    else:
        subprocess.Popen(["xdg-open", os.path.dirname(p)])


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
/* 左侧红色区块折叠（大屏） */
.sym-toggle{position:absolute;top:14px;right:14px;width:26px;height:26px;border:1px solid rgba(255,255,255,.7);background:rgba(255,255,255,.12);color:#fff;border-radius:5px;cursor:pointer;font:700 15px/1 Arial,sans-serif;display:flex;align-items:center;justify-content:center;z-index:2}
.sym-expand{display:none;background:#e60012;color:#fff;border:0;cursor:pointer;writing-mode:vertical-rl;text-orientation:mixed;font:700 13px "Microsoft YaHei",sans-serif;letter-spacing:.25em;padding:16px 0;width:100%;height:100%;align-items:center;justify-content:flex-start}
body.aside-collapsed .symbol{width:46px;max-width:48px;padding:0;align-items:center;justify-content:flex-start}
body.aside-collapsed .symbol>*:not(.sym-expand){display:none}
body.aside-collapsed .sym-expand{display:flex}
body.aside-collapsed main{padding-left:26px}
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
.mr-wrap{position:relative;display:inline-block}
.mr-trigger{min-width:118px;max-width:none;text-align:left;display:inline-flex;align-items:center;gap:8px;white-space:nowrap;padding:6px 9px;font-size:11px;line-height:1.2}
.mr-caret{margin-left:auto;color:#999;font-size:10px}
.mr-pop{display:none;position:absolute;z-index:50;top:calc(100% + 4px);left:0;width:342px;background:#fff;border:1px solid #ddd;box-shadow:0 8px 24px rgba(0,0,0,.16);padding:12px;font-size:11px}
.mr-pop.open{display:block}
.mr-quick{display:flex;flex-wrap:wrap;gap:5px;margin-bottom:10px}
.mr-quick button{padding:5px 8px;font-size:11px}
.mr-quick button.on{background:#e60012;color:#fff;border-color:#e60012}
.mr-sep{border-top:1px solid #eee;margin:4px 0 10px;padding-top:9px;color:#999}
.mr-row{display:flex;align-items:center;gap:6px;margin:6px 0}
.mr-row>span{width:20px;flex:none;color:#666}
.mr-row select{min-width:0;max-width:none;flex:1;padding:5px 6px;font-size:11px}
.mr-foot{display:flex;justify-content:flex-end;gap:6px;margin-top:10px}
.mr-foot button{padding:5px 12px;font-size:11px}
.mr-err{color:#c00;min-height:14px;margin-top:6px}
input,select,button{font:inherit;padding:8px 11px;border:1px solid #ddd;background:#fff;color:#111;border-radius:0}
input{min-width:200px;max-width:320px}
#qa{min-width:280px;max-width:460px;flex:0 1 360px}
button{cursor:pointer;font-weight:700;font-size:11px}
button:not(.qbox):hover:not(:disabled){background:#f5f5f5}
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
.tools button{padding:7px 9px;font-size:11px}
th:nth-child(3),td:nth-child(3){min-width:62px}th:nth-child(4),td:nth-child(4){min-width:74px}th:nth-child(5),td:nth-child(5){min-width:92px}
.pager{display:flex;gap:8px;align-items:center;justify-content:center;padding:14px;font-size:12px;color:#767676;flex-wrap:wrap}
.pager button{padding:3px 9px;font-size:11px}
.pager select{font-size:12px;padding:3px 6px;min-width:auto;max-width:none;width:auto;flex:none}
.pinfo{min-width:150px;text-align:center}
.msg{background:#fff5f5;border-left:4px solid #e60012;padding:10px 14px;margin-bottom:14px;font-size:13px;display:none}
.nosrc{background:#fffbe6;border-left:4px solid #e6a700;padding:12px 14px;margin-bottom:14px;font-size:13px;display:flex;align-items:center;gap:12px;flex-wrap:wrap}
.nosrc button{cursor:pointer;border:1px solid #e6a700;background:#fff;color:#8a5d00;padding:5px 12px;border-radius:6px;font-size:11px}
.lv{display:inline-block;padding:1px 7px;border-radius:10px;font-size:11px;white-space:nowrap}
.lv-safe{background:#e7f5ec;color:#1a7a3a}
.lv-risk{background:#fdeaea;color:#b3261e}
.lv-normal{background:#eef0f2;color:#555}
.star-cell{font-size:17px;line-height:1;user-select:none}
.star-cell:hover{transform:scale(1.15)}
#fstar.on{background:#e6a700;color:#fff;border-color:#e6a700}
.tags-cell,.sender-cell{max-width:150px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.tags-edit,.export-row{align-items:center}
.stats-cards .card .v{font-size:18px}
.sech.mt2{margin-top:22px}
.chk{display:inline-flex;align-items:center;gap:5px;white-space:nowrap;font-size:12px;color:#555;font-weight:700}
.chk input{min-width:auto;max-width:none;width:auto}
.snippet{max-width:360px;color:#444;font-size:12px;word-break:break-all}
.snippet mark{background:#ffe08a;padding:0 2px}
#tc .tag{font-size:10px;min-width:38px}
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
.cfg{background:#fafafa;border:1px solid #eee;padding:10px 12px;margin-bottom:12px}
.cfg-row{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-bottom:8px}
.cfg-row:last-child{margin-bottom:0}
.cfg label{font-size:11px;color:#555;white-space:nowrap;font-weight:700}
.cfg select,.cfg input.mini{min-width:auto;max-width:none;width:auto;padding:5px 7px;font-size:12px}
input.mini.invalid{border-color:#e60012;background:#fff5f5}
.srclist{display:flex;gap:4px;flex-wrap:wrap;flex:1;min-width:120px}
.srcchip{background:#fff;border:1px solid #ddd;padding:3px 6px 3px 9px;font-size:11px;display:inline-flex;align-items:center;gap:5px;max-width:260px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.srcchip b{cursor:pointer;color:#e60012;font-size:13px}
.scanbar{display:flex;gap:8px;align-items:center;border-top:1px solid #eee;padding-top:8px;flex-wrap:wrap}
.scanbar button{padding:6px 12px;font-size:11px}
.prog{flex:1;min-width:120px;height:8px;background:#eee;overflow:hidden}
.prog-in{height:100%;width:0;background:#e60012;transition:width .2s}
.prog-txt{font-size:11px;color:#767676;white-space:nowrap}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:10px;margin:12px 0}
.card{background:#fafafa;border:1px solid #eee;padding:12px 14px}
.card .k{font-size:11px;color:#767676}.card .v{font:900 24px Arial,sans-serif;margin-top:4px}
.card .s{font-size:11px;color:#999;margin-top:2px}
.sech{font-size:13px;margin:20px 0 8px;border-left:4px solid #e60012;padding-left:8px}
.dupgrp{border:1px solid #eee;padding:8px 10px;margin-bottom:8px;font-size:12px;background:#fafafa}
.dupgrp label{display:flex;gap:8px;align-items:center;padding:3px 0}
.reports{max-height:180px;overflow:auto;font-size:12px;background:#fafafa;border:1px solid #eee;padding:8px 10px}
.reports div{padding:3px 0;border-bottom:1px solid #eee;color:#555}
.trashitem{border:1px solid #ddd;padding:10px 12px;margin-bottom:8px;font-size:12px;background:#fff}
.trashitem .tt{font-weight:700;font-size:13px}
.trashitem .tm{color:#999;font-size:11px}
.trashitem label{display:block;padding:2px 0;word-break:break-all}
.detaildlg{max-width:680px}
.det-head{display:flex;justify-content:space-between;align-items:center;border-bottom:2px solid #111;margin-bottom:12px}
.det-head h2{font-size:16px;margin:0;word-break:break-all}
.det-head button{border:0;background:none;font-size:14px;padding:2px 8px}
#det-body .kv{display:grid;grid-template-columns:70px 1fr;gap:8px;font-size:12px;margin-bottom:8px}
#det-body .kv b{color:#767676;font-weight:400}
#det-body .pvbox{background:#f5f5f5;border:1px solid #ddd;min-height:120px;max-height:420px;display:flex;align-items:center;justify-content:center;overflow:auto;margin-top:10px}
#det-body .pvbox img{max-width:100%;max-height:400px}
#det-body .pvbox video{max-width:100%;max-height:400px}
#det-body .pvbox embed{width:100%;height:400px}
#det-body .hint{color:#999;font-size:12px;text-align:center;padding:20px}
@media(max-width:1100px){.symbol{width:32%;max-width:340px;padding:26px 22px}.giant{font-size:clamp(84px,13vw,140px)}main{padding:24px 22px}#qa{min-width:240px;flex:1 1 280px}}
@media(max-width:900px){
  body{display:block}
  .sym-toggle,.sym-expand{display:none!important}
  body.aside-collapsed .symbol{width:100%;max-width:none;padding:16px 18px}
  body.aside-collapsed .symbol>*:not(.sym-toggle):not(.sym-expand){display:revert}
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
.rule-cats{display:flex;flex-wrap:wrap;gap:8px;margin:4px 0 10px}
.rule-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}
.rule-grid input{width:100%}
</style></head><body>
<aside class="symbol" id="sym">
  <button class="sym-toggle" id="symcollapse" title="折叠统计区" data-i18n-title="v2.collapse_panel">‹</button>
  <button class="sym-expand" data-i18n-title="v2.expand_panel" title="展开统计区">展开</button>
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
    <div class="tab" data-t="c" data-i18n="v2.tab_clean">空间分析</div>
    <div class="tab" data-t="d" data-i18n="v2.tab_trash">回收站</div>
    <div class="tab" data-t="e" data-i18n="v2.tab_content">内容检索</div>
    <div class="tab" data-t="f" data-i18n="v2.tab_backup">备份</div>
    <div class="tab" data-t="g" data-i18n="v2.tab_rules">归档规则</div>
    <div class="tab" data-t="h" data-i18n="v2.tab_vault">加密保险箱</div>
  </div>
<div class="pane on" id="pa">
<div class="tools">
<input id="qa" data-i18n-ph="web.search_ph" placeholder="搜索文件名 / 路径（按 / 聚焦）">
<select id="fa"><option value="" data-i18n="web.cat_all">全部分类</option><option value="documents" data-i18n="cat.documents">文档</option><option value="images" data-i18n="cat.images">图片</option><option value="archives" data-i18n="cat.archives">压缩包</option><option value="videos" data-i18n="cat.videos">视频</option><option value="audio" data-i18n="cat.audio">音频</option><option value="others" data-i18n="cat.others">其他</option></select>
<select id="fsender" data-i18n-title="v2.sender_filter" title="按发送人 / 群名筛选"><option value="" data-i18n="v2.all_senders">全部发送人</option></select>
<select id="ftag" data-i18n-title="v2.tag_filter" title="按标签筛选"><option value="" data-i18n="v2.all_tags">全部标签</option></select>
<button id="fstar" data-i18n="v2.only_star" title="">★ 星标</button>
<input type="number" id="fsmin" class="mini" min="0" data-i18n-ph="v2.size_min_ph" data-i18n-title="v2.size_min" placeholder="≥ MB" title="文件大小下限（MB）" style="width:96px;min-width:88px">
<input type="number" id="fsmax" class="mini" min="0" data-i18n-ph="v2.size_max_ph" data-i18n-title="v2.size_max" placeholder="≤ MB" title="文件大小上限（MB）" style="width:96px;min-width:88px">
<div class="mr-wrap"><button type="button" id="fmonth" class="mini mr-trigger" data-i18n-title="v2.month_range" title="月份范围"><span id="fmonth-label" data-i18n="v2.month_all">全部月份</span><span class="mr-caret">▾</span></button><div class="mr-pop" id="mr-pop-a"></div></div>
<button id="fclear" data-i18n="v2.clear_filter">清除筛选</button>
<button id="aall" data-i18n="web.select_all">全选</button>
<button id="anone" data-i18n="web.select_none">全不选</button>
<button id="aopen" disabled data-i18n="web.open_sel">打开选中</button>
<button id="abak" disabled data-i18n="v2.backup_sel">备份选中</button>
<button id="ashare" disabled data-i18n="v2.share_sel">打包分享</button>
<button id="adel" disabled data-i18n="web.del_sel">删除选中</button>
<span class="count" id="ca"></span>
</div>
<div class="tw"><table><thead><tr><th style="width:30px"><input type="checkbox" id="ahdr" data-i18n-title="web.select_all_filtered" title="全选当前筛选结果"></th><th style="width:30px" title="星标"></th><th data-s="a" data-k="name" class="sortable"><span data-i18n="col.name">文件名</span><span class="arrow"></span></th><th data-s="a" data-k="cat" class="sortable"><span data-i18n="col.cat">分类</span><span class="arrow"></span></th><th data-s="a" data-k="sender" class="sortable"><span data-i18n="v2.sender">发送人</span><span class="arrow"></span></th><th data-i18n="v2.tags">标签</th><th data-s="a" data-k="size" class="sortable"><span data-i18n="col.size">大小</span><span class="arrow"></span></th><th data-s="a" data-k="mtime" class="sortable"><span data-i18n="web.col_mtime">修改时间</span><span class="arrow"></span></th><th data-i18n="web.col_act">操作</th></tr></thead><tbody id="ta"></tbody></table></div>
<div class="pager" id="pga"></div>
</div>
<div class="pane" id="pb">
<div class="msg" id="scanmsg"></div>
<div class="nosrc" id="nosrc" style="display:none">
  <div id="nosrc-hint" data-i18n="v2.no_source_hint">未探测到微信目录，请手动添加源目录后扫描</div>
  <button id="nosrc-go" data-i18n="v2.goto_add_source">去添加目录</button>
</div>
<div class="cfg">
  <div class="cfg-row">
    <label data-i18n="v2.account">账号</label>
    <select id="sel-account"><option value="" data-i18n="v2.all_accounts">全部账号</option></select>
    <label data-i18n="v2.type">类型</label>
    <select id="sel-cat"><option value="" data-i18n="v2.all_types">全部类型</option><option value="documents" data-i18n="cat.documents">文档</option><option value="images" data-i18n="cat.images">图片</option><option value="videos" data-i18n="cat.videos">视频</option><option value="audio" data-i18n="cat.audio">音频</option><option value="archives" data-i18n="cat.archives">压缩包</option><option value="others" data-i18n="cat.others">其他</option></select>
    <label data-i18n="v2.month_range">月份范围</label><div class="mr-wrap"><button type="button" id="sel-month" class="mini mr-trigger" data-i18n-title="v2.month_range" title="月份范围"><span id="sel-month-label" data-i18n="v2.month_all">全部月份</span><span class="mr-caret">▾</span></button><div class="mr-pop" id="mr-pop-b"></div></div>
    <label data-i18n="v2.size_min">文件大小下限（MB）</label><input type="number" id="sel-smin" class="mini" min="0" placeholder="0">
    <label data-i18n="v2.size_max">文件大小上限（MB）</label><input type="number" id="sel-smax" class="mini" min="0" placeholder="∞">
  </div>
  <div class="cfg-row">
    <label data-i18n="v2.source_dirs">源目录</label>
    <span id="srclist" class="srclist"></span>
    <input id="newsrc" class="mini" placeholder="D:\WeChat Files" style="min-width:170px">
    <button id="srcadd" data-i18n="v2.add_source">添加目录</button>
  </div>
  <div class="scanbar">
    <button class="primary" id="scan" data-i18n="v2.scan_start">开始扫描</button>
    <button id="scanpause" disabled data-i18n="v2.scan_pause">暂停</button>
    <button id="scancancel" disabled data-i18n="v2.scan_cancel">取消</button>
    <div class="prog"><div class="prog-in" id="prog-in"></div></div>
    <span class="prog-txt" id="prog-txt"></span>
  </div>
</div>
<div class="tools">
<button id="all" data-i18n="web.select_all">全选</button>
<button id="none" data-i18n="web.select_none">全不选</button>
<button class="primary" id="apply" disabled data-i18n="web.apply">归类选中</button>
<span class="count" id="cb"></span>
</div>
<div class="tw"><table><thead><tr><th style="width:30px"><input type="checkbox" id="hdr" data-i18n-title="web.select_all" title="全选"></th><th style="width:30px" title="星标"></th><th data-s="b" data-k="name" class="sortable"><span data-i18n="col.name">文件名</span><span class="arrow"></span></th><th data-s="b" data-k="account" class="sortable"><span data-i18n="web.col_account">账号</span><span class="arrow"></span></th><th data-s="b" data-k="month" class="sortable"><span data-i18n="web.col_month">月份</span><span class="arrow"></span></th><th data-s="b" data-k="size" class="sortable"><span data-i18n="col.size">大小</span><span class="arrow"></span></th><th data-s="b" data-k="cat" class="sortable"><span data-i18n="col.cat">分类</span><span class="arrow"></span></th><th data-s="b" data-k="sender" class="sortable"><span data-i18n="v2.sender">发送人</span><span class="arrow"></span></th><th data-i18n="v2.tags">标签</th><th data-i18n="v2.local_status">本地状态</th></tr></thead><tbody id="tb"></tbody></table></div>
<div class="pager" id="pgb"></div>
<div class="empty" id="eb" data-i18n="web.empty_b">点击「扫描微信源目录」查找尚未归类的新文件</div>
</div>

<div class="pane" id="pc">
  <div class="tools"><button id="dashload" data-i18n="v2.dash_types">刷新统计</button><span class="count" id="dashstat"></span></div>

  <h3 class="sech" data-i18n="v2.src_scope">微信源目录（只读）</h3>
  <div class="hint" id="srchint"></div>
  <div id="srccards" class="cards"></div>
  <h3 class="sech" data-i18n="v2.src_big">源文件大文件 Top 40</h3>
  <div class="tw"><table><thead><tr><th data-i18n="col.name">文件名</th><th data-i18n="v2.account">账号</th><th data-i18n="col.cat">分类</th><th data-i18n="col.size">大小</th><th data-i18n="v2.clean_level">清理分级</th></tr></thead><tbody id="srcbig"></tbody></table></div>
  <h3 class="sech" data-i18n="v2.src_safe">源目录缓存 / 临时文件</h3>
  <div class="tw"><table><thead><tr><th data-i18n="col.name">文件名</th><th data-i18n="col.size">大小</th><th data-i18n="v2.path">路径</th></tr></thead><tbody id="srcsafe"></tbody></table></div>
  <div class="hint" data-i18n="v2.src_readonly">源目录仅做占用展示，不在 App 内删除微信源文件。</div>

  <h3 class="sech" data-i18n="v2.dash_scope">归档目录（可清理）</h3>
  <div id="dashcards" class="cards"></div>
  <h3 class="sech" data-i18n="v2.dash_big">大文件 Top 40</h3>
  <div class="tw"><table><thead><tr><th style="width:30px"></th><th data-i18n="col.name">文件名</th><th data-i18n="col.cat">分类</th><th data-i18n="v2.clean_level">清理分级</th><th data-i18n="col.size">大小</th><th data-i18n="web.col_mtime">修改时间</th><th data-i18n="web.col_act">操作</th></tr></thead><tbody id="dashbig"></tbody></table></div>
  <div class="tools" style="margin-top:10px"><button id="bigclean" disabled data-i18n="v2.clean_selected">移入回收站</button></div>
  <h3 class="sech" data-i18n="v2.dash_risk">缓存 / 风险文件</h3>
  <div class="tw"><table><thead><tr><th style="width:30px"></th><th data-i18n="col.name">文件名</th><th data-i18n="v2.clean_level">清理分级</th><th data-i18n="col.size">大小</th><th data-i18n="v2.path">路径</th></tr></thead><tbody id="dashrisk"></tbody></table></div>
  <div class="tools" style="margin-top:10px"><button id="riskclean" disabled data-i18n="v2.clean_selected">移入回收站</button></div>
  <h3 class="sech" data-i18n="v2.dash_dups">重复文件（哈希）</h3>
  <div id="dashdups"></div>
  <div class="tools" style="margin-top:10px"><button id="dupclean" disabled data-i18n="v2.clean_dups">清理重复项（保留每组第一个）</button></div>
  <h3 class="sech" data-i18n="v2.reports">清理报告</h3>
  <div id="dashreports" class="reports"></div>
  <h3 class="sech" data-i18n="v2.op_log">操作日志（本地）</h3>
  <div class="tools"><select id="logfilter" data-i18n-title="v2.log_filter" title="按操作类型筛选"><option value="" data-i18n="v2.log_all">全部操作</option><option value="trash">移入回收站</option><option value="restore">恢复</option><option value="purge">永久删除</option><option value="apply">归类</option><option value="export">另存导出</option></select></div>
  <div id="dashoplog" class="reports"></div>
  <h3 class="sech" data-i18n="v2.stats_title">使用统计（本地）</h3>
  <div id="dashstats" class="cards stats-cards"></div>
  <div class="hint" data-i18n="v2.stats_hint">仅在本机记录操作次数，不上传任何数据。</div>
</div>

<div class="pane" id="pd">
  <div class="tools"><button id="trashload" data-i18n="v2.trash_reload">刷新列表</button><button id="trashrestore" disabled data-i18n="v2.trash_restore">恢复选中</button><button id="trashpurge" disabled data-i18n="v2.trash_purge">永久删除</button><span class="count" id="trashstat"></span></div>
  <div id="trashlist"></div>
</div>

<div class="pane" id="pe">
  <div class="hint" id="indexhint"></div>
  <div class="cfg">
    <div class="cfg-row">
      <label data-i18n="v2.content_scope">索引范围</label>
      <label class="chk"><input type="checkbox" id="idxsrc"> <span data-i18n="v2.content_inc_src">包含微信源目录（只读）</span></label>
      <button class="primary" id="idxstart" data-i18n="v2.index_build">建立 / 更新索引</button>
      <button id="idxpause" disabled data-i18n="v2.scan_pause">暂停</button>
      <button id="idxcancel" disabled data-i18n="v2.scan_cancel">取消</button>
      <div class="prog"><div class="prog-in" id="idxprog-in"></div></div>
      <span class="prog-txt" id="idxprog-txt"></span>
    </div>
    <div class="cfg-row"><span class="count" id="idxstat"></span></div>
  </div>
  <div class="tools">
    <input id="qc" data-i18n-ph="v2.content_search_ph" placeholder="搜索文件内容 / 图片文字（空格分隔多关键词）" style="min-width:360px">
    <button class="primary" id="qcsearch" data-i18n="v2.content_search">搜索</button>
    <button id="qcclear" data-i18n="v2.clear_filter">清除</button>
    <span class="count" id="ccount"></span>
  </div>
  <div class="tw"><table><thead><tr><th data-i18n="col.name">文件名</th><th data-i18n="v2.content_match">匹配片段</th><th data-i18n="v2.content_source">来源</th><th data-i18n="col.cat">分类</th><th data-i18n="col.size">大小</th><th data-i18n="web.col_mtime">修改时间</th><th data-i18n="web.col_act">操作</th></tr></thead><tbody id="tc"></tbody></table></div>
  <div class="empty" id="ec" data-i18n="v2.content_empty">尚未建立索引，或没有匹配结果</div>
  <h3 class="sech" data-i18n="v2.inv_title">发票识别（金额提取）</h3>
  <div class="hint" data-i18n="v2.inv_hint">扫描归档副本，自动识别发票并提取金额、日期、发票号与购销方；只读取副本，不改动源文件。低置信度结果请人工核对。</div>
  <div class="tools">
    <button class="primary" id="invscan" data-i18n="v2.inv_scan">扫描发票</button>
    <button id="invreport" data-i18n="v2.inv_report">导出 CSV</button>
    <button id="invclear" data-i18n="v2.inv_clear">清空结果</button>
    <span class="count" id="invcount"></span>
  </div>
  <div class="tw"><table><thead><tr><th data-i18n="col.name">文件名</th><th data-i18n="v2.inv_amount">金额</th><th data-i18n="v2.inv_date">开票日期</th><th data-i18n="v2.inv_number">发票号码</th><th data-i18n="v2.inv_seller">销售方</th><th data-i18n="v2.inv_type">类型</th><th data-i18n="v2.inv_conf">置信度</th><th data-i18n="v2.inv_suggest">建议归档</th><th data-i18n="web.col_act">操作</th></tr></thead><tbody id="invtb"></tbody></table></div>
  <div class="empty" id="invempty" data-i18n="v2.inv_empty">尚无识别结果，点「扫描发票」开始</div>
</div>

<div class="pane" id="pf">
  <div class="hint" data-i18n="v2.backup_intro">从「已整理文件」勾选文件后点「备份选中」，或在此按分类快速备份。备份只复制副本，不改动源文件。</div>
  <div class="cfg">
    <div class="cfg-row">
      <label data-i18n="v2.backup_dest">备份位置</label>
      <span id="bakdest" class="mut"></span>
    </div>
    <div class="cfg-row">
      <label data-i18n="v2.backup_quickcat">按分类备份</label>
      <select id="bakcat"><option value="" data-i18n="web.cat_all">全部分类</option><option value="documents" data-i18n="cat.documents">文档</option><option value="images" data-i18n="cat.images">图片</option><option value="archives" data-i18n="cat.archives">压缩包</option><option value="videos" data-i18n="cat.videos">视频</option><option value="audio" data-i18n="cat.audio">音频</option><option value="others" data-i18n="cat.others">其他</option></select>
      <button id="bakcatgo" data-i18n="v2.backup_go">备份该类</button>
      <span class="count" id="bakcatstat"></span>
    </div>
    <div class="cfg-row">
      <label data-i18n="v2.share_quickcat">按分类打包</label>
      <button id="sharecatgo" data-i18n="v2.share_go">打包该类</button>
      <span class="hint" data-i18n="v2.share_cat_hint">使用上方选中的分类，打成单个 ZIP 便于发送</span>
      <button id="shareopendir" data-i18n="v2.share_open_dir">打开分享目录</button>
    </div>
  </div>
  <h3 class="sech" data-i18n="v2.backup_history">备份记录</h3>
  <div class="tools"><button id="bakload" data-i18n="v2.backup_reload">刷新列表</button><span class="count" id="bakstat"></span></div>
  <div class="tw"><table><thead><tr><th data-i18n="v2.backup_time">备份时间</th><th data-i18n="v2.backup_files">文件</th><th data-i18n="col.size">大小</th><th data-i18n="v2.backup_tpl">命名模板</th><th data-i18n="v2.path">位置</th><th data-i18n="web.col_act">操作</th></tr></thead><tbody id="baklist"></tbody></table></div>
  <div class="empty" id="bakempty" data-i18n="v2.backup_empty">暂无备份记录</div>
  <h3 class="sech" data-i18n="v2.share_history">分享记录</h3>
  <div class="tools"><button id="sharehistload" data-i18n="v2.share_reload">刷新列表</button><span class="count" id="sharestat"></span></div>
  <div class="tw"><table><thead><tr><th data-i18n="v2.share_col_time">打包时间</th><th data-i18n="col.name">文件名</th><th data-i18n="v2.share_col_files">文件数</th><th data-i18n="col.size">大小</th><th data-i18n="v2.share_col_enc">加密</th><th data-i18n="v2.path">位置</th><th data-i18n="web.col_act">操作</th></tr></thead><tbody id="sharelist"></tbody></table></div>
  <div class="empty" id="shareempty" data-i18n="v2.share_history_empty">暂无分享包，打包后会显示在这里</div>
</div>

<div class="pane" id="pg">
  <div class="hint" data-i18n="v2.rule_intro">按发送人 / 群名、文件类型、时间条件把微信接收文件自动归档到指定子目录；只复制副本，不改动源文件。</div>
  <div class="cfg">
    <div class="cfg-row">
      <label data-i18n="v2.rule_dest">归档位置</label>
      <span id="ruledest" class="mut"></span>
    </div>
    <div class="cfg-row">
      <button class="primary" id="ruleadd" data-i18n="v2.rule_new">新建规则</button>
      <button id="ruleapplyall" data-i18n="v2.rule_apply_all">执行全部启用规则</button>
      <button id="ruleload" data-i18n="v2.rule_reload">刷新</button>
      <span class="count" id="rulestat"></span>
    </div>
  </div>
  <div class="tw"><table><thead><tr><th data-i18n="v2.rule_name">规则名称</th><th data-i18n="v2.rule_cond">条件</th><th data-i18n="v2.rule_target">目标子目录</th><th data-i18n="v2.rule_auto">扫描后自动</th><th data-i18n="web.col_act">操作</th></tr></thead><tbody id="rulelist"></tbody></table></div>
  <div class="empty" id="ruleempty" data-i18n="v2.rule_empty">暂无规则，点「新建规则」开始配置</div>
</div>

<div class="pane" id="ph">
  <div class="hint" data-i18n="v2.vault_intro">用密码把敏感文件加密存到本地保险箱。</div>
  <div class="cfg">
    <div class="cfg-row">
      <label data-i18n="v2.vault_status">状态</label>
      <span id="vstat" class="mut">—</span>
    </div>
    <div class="cfg-row" id="vaultauth">
      <input id="vpwd" type="password" data-i18n-ph="v2.vault_pwd_ph" placeholder="至少 6 个字符" autocomplete="off" style="width:200px">
      <input id="vpwd2" type="password" data-i18n-ph="v2.vault_pwd2_ph" placeholder="再次输入密码确认" autocomplete="off" style="width:200px;display:none">
      <button class="primary" id="vinit" data-i18n="v2.vault_init">创建保险箱</button>
      <button class="primary" id="vunlock" data-i18n="v2.vault_unlock" style="display:none">解锁</button>
      <button id="vlock" data-i18n="v2.vault_lock" style="display:none">锁定</button>
    </div>
    <div class="hint" data-i18n="v2.vault_init_warn">密码不会保存，忘记后无法恢复；创建时需输入两次确认。</div>
    <div class="cfg-row" id="vaultaddrow" style="display:none">
      <button id="vaddsel" data-i18n="v2.vault_add_sel">加入选中文件</button>
      <span class="mut" data-i18n="v2.vault_add">在「已整理文件」页选择后加入</span>
    </div>
  </div>
  <div class="tw"><table><thead><tr><th data-i18n="v2.vault_added">加入时间</th><th data-i18n="col.name">文件名</th><th data-i18n="col.size">大小</th><th data-i18n="web.col_act">操作</th></tr></thead><tbody id="vlist"></tbody></table></div>
  <div class="empty" id="vempty" data-i18n="v2.vault_empty">保险箱为空，或尚未解锁</div>
</div>
</main>

<div class="mask" id="detailmask">
<div class="dlg detaildlg">
  <div class="det-head"><h2 id="det-name"></h2><button id="detclose">✕</button></div>
  <div id="det-body"></div>
  <div class="row"><button id="detopen">打开</button><button id="detlocate">打开所在文件夹</button><button id="detstar">星标</button><button id="dettrash">移入回收站</button></div>
</div>
</div>
<div class="mask" id="exportmask">
<div class="dlg">
  <h2 data-i18n="v2.export_title">另存到本地</h2>
  <div class="hint" data-i18n="v2.export_hint">将文件复制到指定目录，可自定义命名。源文件与微信目录不受影响。</div>
  <label for="expdest" data-i18n="v2.export_dest">目标目录</label>
  <input id="expdest" data-i18n-ph="v2.export_dest_ph" placeholder="留空则使用归类目录" autocomplete="off">
  <label for="exptpl" data-i18n="v2.export_tpl">命名模板</label>
  <select id="exptpl">
    <option value="[日期]-[发送人]-[原名]" data-i18n="v2.tpl_ds">日期-发送人-原名</option>
    <option value="[日期]-[原名]" data-i18n="v2.tpl_d">日期-原名</option>
    <option value="[发送人]-[原名]" data-i18n="v2.tpl_s">发送人-原名</option>
    <option value="[原名]" data-i18n="v2.tpl_o">原名</option>
  </select>
  <div class="pv" id="exppv" data-i18n="v2.export_pv_ph">预览文件名</div>
  <div class="row">
    <button id="expcancel" data-i18n="web.cancel">取消</button>
    <button class="primary" id="expgo" data-i18n="v2.export_btn">另存</button>
  </div>
</div>
</div>
<div class="mask" id="bakmask">
<div class="dlg">
  <h2 data-i18n="v2.backup_title">备份选中文件</h2>
  <div class="hint" id="bakhint"></div>
  <label for="bakdestinput" data-i18n="v2.backup_dest">备份位置</label>
  <input id="bakdestinput" data-i18n-ph="v2.backup_dest_ph" placeholder="留空使用默认备份目录" autocomplete="off">
  <label for="baktpl" data-i18n="v2.export_tpl">命名模板</label>
  <select id="baktpl">
    <option value="[日期]-[发送人]-[原名]" data-i18n="v2.tpl_ds">日期-发送人-原名</option>
    <option value="[日期]-[原名]" data-i18n="v2.tpl_d">日期-原名</option>
    <option value="[发送人]-[原名]" data-i18n="v2.tpl_s">发送人-原名</option>
    <option value="[原名]" data-i18n="v2.tpl_o">原名</option>
  </select>
  <label class="chk" style="margin-top:12px"><input type="checkbox" id="bakrel"> <span data-i18n="v2.backup_keeprel">保留归档分类子目录</span></label>
  <div class="pv" id="bakpv" data-i18n="v2.backup_pv">将复制 N 个文件</div>
  <div class="row">
    <button id="bakcancel" data-i18n="web.cancel">取消</button>
    <button class="primary" id="bakgo" data-i18n="v2.backup_start">开始备份</button>
  </div>
</div>
</div>
<div class="mask" id="sharemask">
<div class="dlg">
  <h2 data-i18n="v2.share_title">打包分享</h2>
  <div class="hint" id="sharehint"></div>
  <label for="sharedestinput" data-i18n="v2.share_dest">保存位置</label>
  <input id="sharedestinput" data-i18n-ph="v2.share_dest_ph" placeholder="留空使用默认分享目录" autocomplete="off">
  <label for="sharenameinput" data-i18n="v2.share_name">压缩包文件名</label>
  <input id="sharenameinput" data-i18n-ph="v2.share_name_ph" placeholder="留空自动生成" autocomplete="off">
  <label for="sharetpl" data-i18n="v2.export_tpl">命名模板</label>
  <select id="sharetpl">
    <option value="[日期]-[发送人]-[原名]" data-i18n="v2.tpl_ds">日期-发送人-原名</option>
    <option value="[日期]-[原名]" data-i18n="v2.tpl_d">日期-原名</option>
    <option value="[发送人]-[原名]" data-i18n="v2.tpl_s">发送人-原名</option>
    <option value="[原名]" data-i18n="v2.tpl_o">原名</option>
  </select>
  <label for="sharepwd" data-i18n="v2.share_pwd">解压密码（可选）</label>
  <input id="sharepwd" type="password" data-i18n-ph="v2.share_pwd_ph" placeholder="留空不加密，至少 6 位" autocomplete="off">
  <label for="sharepwd2" data-i18n="v2.share_pwd2">确认密码</label>
  <input id="sharepwd2" type="password" data-i18n-ph="v2.share_pwd2_ph" placeholder="再输入一次密码" autocomplete="off">
  <div class="hint" data-i18n="v2.share_pwd_tip">AES 加密包；密码不会保存，请务必牢记，收件人需用 7-Zip / WinRAR 等支持 AES 的工具解压。加密组件缺失时会直接报错，不会生成无密码包。</div>
  <label class="chk" style="margin-top:12px"><input type="checkbox" id="sharerel"> <span data-i18n="v2.backup_keeprel">保留归档分类子目录</span></label>
  <div class="pv" id="sharepv" data-i18n="v2.share_pv">将打包 N 个文件</div>
  <div class="row">
    <button id="sharecancel" data-i18n="web.cancel">取消</button>
    <button class="primary" id="sharego" data-i18n="v2.share_start">开始打包</button>
  </div>
</div>
</div>
<div class="mask" id="bakdetailmask">
<div class="dlg detaildlg">
  <div class="det-head"><h2 id="bakdet-name"></h2><button id="bakdetclose">✕</button></div>
  <div id="bakdet-body"></div>
  <div class="row"><button id="bakdetrestore" class="primary" data-i18n="v2.backup_restore">恢复到原位置</button></div>
</div>
</div>
<div class="mask" id="rulemask">
<div class="dlg">
  <h2 id="rulemtitle" data-i18n="v2.rule_new">新建规则</h2>
  <label for="rulename" data-i18n="v2.rule_name">规则名称</label>
  <input id="rulename" autocomplete="off">
  <label for="rulesender" data-i18n="v2.rule_sender">发送人 / 群名（包含）</label>
  <input id="rulesender" data-i18n-ph="v2.rule_sender_ph" placeholder="如：张三 或 家长群" autocomplete="off">
  <label for="rulekw" data-i18n="v2.rule_kw">文件名关键词</label>
  <input id="rulekw" data-i18n-ph="v2.rule_kw_ph" placeholder="留空不限" autocomplete="off">
  <label data-i18n="v2.rule_cats">文件类型</label>
  <div class="rule-cats" id="rulecats"></div>
  <div class="rule-grid">
    <div><label for="rulemf" data-i18n="v2.rule_month_from">起始月份</label><input id="rulemf" placeholder="YYYY-MM"></div>
    <div><label for="rulemt" data-i18n="v2.rule_month_to">结束月份</label><input id="rulemt" placeholder="YYYY-MM"></div>
    <div><label for="ruledays" data-i18n="v2.rule_days">最近 N 天</label><input id="ruledays" type="number" min="0" value="0"></div>
  </div>
  <label for="rulesub" data-i18n="v2.rule_sub">目标子目录（相对归档目录）</label>
  <input id="rulesub" data-i18n-ph="v2.rule_sub_ph" placeholder="如：张三/合同" autocomplete="off">
  <label for="ruletpl" data-i18n="v2.export_tpl">命名模板</label>
  <select id="ruletpl">
    <option value="[日期]-[原名]" data-i18n="v2.tpl_d">日期-原名</option>
    <option value="[日期]-[发送人]-[原名]" data-i18n="v2.tpl_ds">日期-发送人-原名</option>
    <option value="[发送人]-[原名]" data-i18n="v2.tpl_s">发送人-原名</option>
    <option value="[原名]" data-i18n="v2.tpl_o">原名</option>
  </select>
  <label for="ruletag" data-i18n="v2.rule_tag">命中后加标签</label>
  <input id="ruletag" data-i18n-ph="v2.rule_tag_ph" placeholder="留空不加" autocomplete="off">
  <label class="chk" style="margin-top:12px"><input type="checkbox" id="ruleenabled" checked> <span data-i18n="v2.rule_enabled">启用此规则</span></label>
  <label class="chk" style="margin-left:14px"><input type="checkbox" id="ruleauto"> <span data-i18n="v2.rule_auto_hint">扫描后自动执行</span></label>
  <div class="pv" id="rulepv"></div>
  <div class="row">
    <button id="rulecancel" data-i18n="web.cancel">取消</button>
    <button id="rulepreview" data-i18n="v2.rule_preview">预览命中</button>
    <button class="primary" id="rulesave" data-i18n="v2.rule_save">保存规则</button>
  </div>
</div>
</div>
<div class="mask" id="ruleprevmask">
<div class="dlg detaildlg">
  <div class="det-head"><h2 id="ruleprev-name"></h2><button id="ruleprevclose">✕</button></div>
  <div id="ruleprev-body"></div>
  <div class="row"><button class="primary" id="ruleprevgo" data-i18n="v2.rule_apply_sel">执行此规则</button></div>
</div>
</div>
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
var I18N=__I18NJS__,LANG=__LANGJS__,CSRF=__CSRFJS__;
var AF=[],BF=[],DEST=__DESTJS__,BACKUPROOT=__BACKUPROOTJS__,SEL=new Set(),BSEL=new Set(),SORT={a:{k:'',d:1},b:{k:'',d:1}},PAGE={a:1,b:1},PS=30;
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
// ---- 月份范围：快捷预设 + 自定义年月面板 ----
var MR={a:{from:'',to:''},b:{from:'',to:''}},MRPOPEN='';
var MRMON=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
function mrYM(y,m){return y+'-'+(m<10?'0':'')+m}
function mrShift(y,m,d){var t=y*12+(m-1)+d;return [Math.floor(t/12),t%12+1]}
function mrText(v){var y=v.slice(0,4),m=parseInt(v.slice(5,7),10);return LANG==='zh'?(y+'年'+m+'月'):(MRMON[m-1]+' '+y)}
function mrLabel(from,to){
  if(!from&&!to)return T('v2.month_all');
  if(from&&to&&from===to)return mrText(from);
  if(from&&to){
    var fy=from.slice(0,4),ty=to.slice(0,4),fm=parseInt(from.slice(5),10),tm=parseInt(to.slice(5),10);
    if(fy===ty)return LANG==='zh'?(fy+'年'+fm+'–'+tm+'月'):(MRMON[fm-1]+'–'+MRMON[tm-1]+' '+fy);
    return mrText(from)+' – '+mrText(to);
  }
  return (from?'≥ ':'≤ ')+mrText(from||to);
}
function mrYears(){
  var set={},cur=new Date().getFullYear();set[cur]=1;
  AF.forEach(function(x){var m=(x.rel||'').match(/20\d{2}-\d{2}/);if(m)set[parseInt(m[0].slice(0,4),10)]=1});
  BF.forEach(function(x){if(x.month)set[parseInt((''+x.month).slice(0,4),10)]=1});
  return Object.keys(set).map(function(x){return parseInt(x,10)}).sort(function(a,b){return b-a});
}
function mrPresets(){
  var d=new Date(),y=d.getFullYear(),m=d.getMonth()+1,lm=mrShift(y,m,-1),r3=mrShift(y,m,-2);
  return [
    {k:'all',t:T('v2.month_all'),f:'',o:''},
    {k:'this',t:T('v2.month_this'),f:mrYM(y,m),o:mrYM(y,m)},
    {k:'last',t:T('v2.month_last'),f:mrYM(lm[0],lm[1]),o:mrYM(lm[0],lm[1])},
    {k:'r3',t:T('v2.month_recent3'),f:mrYM(r3[0],r3[1]),o:mrYM(y,m)},
    {k:'year',t:T('v2.month_this_year'),f:mrYM(y,1),o:mrYM(y,12)},
    {k:'lyear',t:T('v2.month_last_year'),f:mrYM(y-1,1),o:mrYM(y-1,12)}
  ];
}
function mrRefreshLabels(){
  [['a','fmonth-label'],['b','sel-month-label']].forEach(function(p){
    var el=document.getElementById(p[1]);if(el)el.textContent=mrLabel(MR[p[0]].from,MR[p[0]].to);
  });
  if(MRPOPEN)mrBuild(MRPOPEN);
}
function mrBuild(which){
  var pop=document.getElementById(which==='a'?'mr-pop-a':'mr-pop-b');if(!pop)return;
  var st=MR[which],presets=mrPresets(),years=mrYears();
  var quick=presets.map(function(p){var on=(st.from===p.f&&st.to===p.o)?' on':'';return '<button type="button" data-k="'+p.k+'"'+on+'>'+esc(p.t)+'</button>'}).join('');
  var yopt='<option value="">'+esc(T('v2.month_any'))+'</option>'+years.map(function(y){return '<option value="'+y+'">'+y+(LANG==='zh'?'年':'')+'</option>'}).join('');
  var mopt='<option value="">'+esc(T('v2.month_any'))+'</option>';
  for(var i=1;i<=12;i++)mopt+='<option value="'+mrYM(2000,i).slice(5)+'">'+(LANG==='zh'?(i+'月'):MRMON[i-1])+'</option>';
  var fy=st.from?st.from.slice(0,4):'',fm=st.from?st.from.slice(5):'';
  var ty=st.to?st.to.slice(0,4):'',tm=st.to?st.to.slice(5):'';
  pop.innerHTML='<div class="mr-quick">'+quick+'</div><div class="mr-sep">'+esc(T('v2.month_custom'))+'</div>'+
    '<div class="mr-row"><span>'+esc(T('v2.month_from'))+'</span><select data-r="fy">'+yopt+'</select><select data-r="fm">'+mopt+'</select></div>'+
    '<div class="mr-row"><span>'+esc(T('v2.month_to'))+'</span><select data-r="ty">'+yopt+'</select><select data-r="tm">'+mopt+'</select></div>'+
    '<div class="mr-err"></div>'+
    '<div class="mr-foot"><button type="button" data-k="cancel">'+esc(T('web.cancel'))+'</button><button type="button" class="primary" data-k="apply">'+esc(T('v2.month_apply'))+'</button></div>';
  function sel(r,v){var el=pop.querySelector('[data-r="'+r+'"]');if(el)el.value=v}
  sel('fy',fy);sel('fm',fm);sel('ty',ty);sel('tm',tm);
}
function mrClose(){if(MRPOPEN){var p=document.getElementById(MRPOPEN==='a'?'mr-pop-a':'mr-pop-b');if(p)p.classList.remove('open')}MRPOPEN=''}
function mrSet(which,from,to){MR[which]={from:from||'',to:to||''};mrRefreshLabels();mrClose();if(which==='a'){PAGE.a=1;renderA()}}
function mrInit(){
  [['a','fmonth','mr-pop-a'],['b','sel-month','mr-pop-b']].forEach(function(p){
    var btn=document.getElementById(p[1]),pop=document.getElementById(p[2]);
    btn.onclick=function(e){
      e.stopPropagation();
      if(MRPOPEN===p[0]){mrClose();return}
      mrClose();MRPOPEN=p[0];mrBuild(p[0]);pop.classList.add('open');
    };
    pop.addEventListener('click',function(e){
      e.stopPropagation();
      var b=e.target.closest('button');
      if(!b)return;
      var k=b.dataset.k;
      if(k==='cancel'){mrClose();return}
      if(k==='apply'){
        function val(r){var el=pop.querySelector('[data-r="'+r+'"]');return el?el.value:''}
        var fy=val('fy'),fm=val('fm'),ty=val('ty'),tm=val('tm');
        var from=fy?mrYM(+fy,fm?+fm:1):'',to=ty?mrYM(+ty,tm?+tm:12):'';
        if(!fy&&fm){pop.querySelector('.mr-err').textContent=T('v2.month_need_year');return}
        if(!ty&&tm){pop.querySelector('.mr-err').textContent=T('v2.month_need_year');return}
        if(from&&to&&from>to){pop.querySelector('.mr-err').textContent=T('v2.month_invalid');return}
        mrSet(p[0],from,to);return;
      }
      if(k){var ps=mrPresets().filter(function(x){return x.k===k})[0];if(ps)mrSet(p[0],ps.f,ps.o)}
    });
  });
  document.addEventListener('click',function(e){if(MRPOPEN&&!e.target.closest('.mr-wrap'))mrClose()});
}
function applyI18n(){
  document.documentElement.lang=LANG==='zh'?'zh-CN':'en';
  document.title=T('web.title');
  document.querySelectorAll('[data-i18n]').forEach(function(el){el.textContent=T(el.dataset.i18n)});
  document.querySelectorAll('[data-i18n-ph]').forEach(function(el){el.placeholder=T(el.dataset.i18nPh)});
  document.querySelectorAll('[data-i18n-title]').forEach(function(el){el.title=T(el.dataset.i18nTitle)});
  updatePathLabel();mrRefreshLabels();renderA();renderB();renderC();if(IDX)setIndexUI(IDX);
  if(typeof BAKLIST!=='undefined'&&BAKLIST)renderBackup();
  if(typeof RULELIST!=='undefined')renderRules();
  if(typeof RULELIST!=='undefined')renderRules();
  var bd=document.getElementById('bakdest');if(bd)bd.textContent=BACKUPROOT;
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
    var rows=which==='a'?afRows():BF;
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
function esc(s){return String(s==null?'':s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;').replace(/'/g,'&#39;')}
function api(u,cb){fetch(u,{headers:{'X-CSRF-Token':CSRF}}).then(function(r){return r.json()}).then(cb).catch(function(){toast(T('web.err_request'))})}
function post(u,data,cb,fail){fetch(u,{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':CSRF},body:JSON.stringify(data||{})}).then(function(r){return r.json()}).then(cb).catch(function(){if(fail)fail();toast(T('web.err_request'))})}
function track(ev,props){var d=props||{};d.event=ev;post('/api/track',d,function(){})}
function fmtTime(ts){var d=new Date(ts*1000);return d.getFullYear()+'-'+('0'+(d.getMonth()+1)).slice(-2)+'-'+('0'+d.getDate()).slice(-2)+' '+('0'+d.getHours()).slice(-2)+':'+('0'+d.getMinutes()).slice(-2)}
function afRows(){var q=document.getElementById('qa').value.trim().toLowerCase(),f=document.getElementById('fa').value;return AF.filter(function(x){return (!q||x.rel.toLowerCase().indexOf(q)>=0)&&(!f||x.cat===f)})}
function renderA(){
  var rows=applySort(afRows(),'a');
  var pi=pageInfo(rows,'a');
  document.getElementById('ta').innerHTML=pi.slice.map(function(x){var on=SEL.has(x.path)?' checked':'';return '<tr><td class="cbox"><input type="checkbox" class="ca-box" data-p="'+esc(x.path)+'"'+on+'></td><td class="cbox"><span class="star-cell" data-p="'+esc(x.path)+'" style="cursor:pointer;color:'+(isStar(x.path)?'#e6a700':'#ccc')+'" title="'+esc(T('v2.star_toggle'))+'">'+(isStar(x.path)?'★':'☆')+'</span></td><td class="name" data-d="'+esc(x.path)+'" style="cursor:pointer;color:#1a5fd6" title="'+esc(x.rel)+'">'+esc(x.name)+'</td><td><span class="tag t-'+x.cat+'">'+esc(T('cat.'+x.cat))+'</span></td><td class="mut sender-cell" data-d="'+esc(x.path)+'" title="'+esc(T('v2.sender_hint'))+'" style="cursor:pointer">'+esc(x.sender||'—')+'</td><td class="mut tags-cell" data-d="'+esc(x.path)+'" title="'+esc(T('v2.tag_hint'))+'" style="cursor:pointer">'+esc((x.tags||[]).join(', ')||'—')+'</td><td class="mut num">'+fmt(x.size)+'</td><td class="mut num">'+fmtTime(x.mtime)+'</td><td class="act"><button data-d="'+esc(x.path)+'">'+esc(T('v2.detail'))+'</button><button data-o="'+esc(x.path)+'">'+esc(T('web.act_open'))+'</button><button data-r="'+esc(x.path)+'">'+esc(T('web.act_locate'))+'</button><button data-c="'+esc(x.path)+'">'+esc(T('web.act_copy'))+'</button><button data-x="'+esc(x.path)+'">'+esc(T('web.act_del'))+'</button></td></tr>'}).join('');
  pageBar(pi,'a');
  document.getElementById('ca').textContent=T('web.count_a',{n:rows.length,total:AF.length})+(SEL.size?' '+T('web.count_a_sel',{sel:SEL.size}):'');
  var allRows=afRows(),selCount=allRows.filter(function(x){return SEL.has(x.path)}).length;
  var hdr=document.getElementById('ahdr');hdr.checked=allRows.length>0&&selCount===allRows.length;hdr.indeterminate=selCount>0&&selCount<allRows.length;
  document.getElementById('aopen').disabled=!SEL.size;
  document.getElementById('abak').disabled=!SEL.size;
  document.getElementById('ashare').disabled=!SEL.size;
  document.getElementById('adel').disabled=!SEL.size;
}
function openMany(paths){
  var btn=document.getElementById('aopen');btn.disabled=true;
  post('/api/open',{paths:paths},function(d){btn.disabled=false;if(!d.ok)toast(d.error||T('web.err_open'));else toast(T('web.toast_opened',{n:d.n}))});
}
function trashMany(paths){
  var list=paths.slice(0,5).map(function(p){return p.split(/[\\/]/).pop()}).join('\n')+(paths.length>5?'\n…':'');
  if(!confirm(T('web.confirm_trash',{n:paths.length,list:list})+'\n'+T('v2.risk_body')))return;
  post('/api/trash/app',{paths:paths,reason:'list'},function(d){if(d.ok){toast(T('web.toast_trashed',{n:d.n}));SEL.clear();loadA()}else toast(d.error||T('web.err_fail'))});
}
function renderB(){
  var rows=applySort(BF,'b');
  var pi=pageInfo(rows,'b');
  document.getElementById('tb').innerHTML=pi.slice.map(function(x){var i=BF.indexOf(x),on=BSEL.has(x.path)?' checked':'';return '<tr><td class="cbox"><input type="checkbox" data-i="'+i+'"'+on+'></td><td class="cbox"><span class="star-cell" data-p="'+esc(x.path)+'" style="cursor:pointer;color:'+(isStar(x.path)?'#e6a700':'#ccc')+'" title="'+esc(T('v2.star_toggle'))+'">'+(isStar(x.path)?'★':'☆')+'</span></td><td class="name" title="'+esc(x.path)+'">'+esc(x.name)+'</td><td class="mut">'+esc(x.account)+'</td><td class="mut">'+(x.month||'—')+'</td><td class="mut num">'+fmt(x.size)+'</td><td><span class="tag t-'+x.cat+'">'+esc(T('cat.'+x.cat))+'</span></td><td class="mut sender-cell" data-d="'+esc(x.path)+'" title="'+esc(T('v2.sender_hint'))+'" style="cursor:pointer">'+esc(x.sender||'—')+'</td><td class="mut tags-cell" data-d="'+esc(x.path)+'" title="'+esc(T('v2.tag_hint'))+'" style="cursor:pointer">'+esc((x.tags||[]).join(', ')||'—')+'</td><td class="mut">'+esc(T(x.exists===false?'v2.src_missing':'v2.src_present'))+'</td></tr>'}).join('');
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
document.querySelectorAll('.tab').forEach(function(t){t.onclick=function(){
  document.querySelectorAll('.tab').forEach(function(x){x.classList.remove('on')});
  document.querySelectorAll('.pane').forEach(function(x){x.classList.remove('on')});
  t.classList.add('on');
  document.getElementById('p'+t.dataset.t).classList.add('on');
  // 切换 Tab 时按需加载数据，避免进入回收站/空间分析时还是空白
  if(t.dataset.t==='c'&&typeof loadDash==='function')loadDash();
  if(t.dataset.t==='d'&&typeof loadTrash==='function')loadTrash();
  if(t.dataset.t==='e'&&typeof loadInvoices==='function')loadInvoices();
  if(t.dataset.t==='h'&&typeof loadVault==='function')loadVault();
}});
document.querySelectorAll('.qbox').forEach(function(b){b.onclick=function(){
  document.querySelectorAll('.qbox').forEach(function(x){x.classList.remove('active')});b.classList.add('active');
  document.getElementById('fa').value=b.dataset.cat||'';
  document.querySelector('.tab[data-t=a]').click();
  renderA();
}});
var _searchTimer=null;
document.getElementById('qa').addEventListener('input',function(){renderA();clearTimeout(_searchTimer);_searchTimer=setTimeout(function(){if(document.getElementById('qa').value.trim())track('search',{n:1})},800)});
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
  var s=e.target.closest('.star-cell');
  if(s){toggleStar(s.dataset.p,this);return}
  var d=e.target.closest('[data-d]');
  if(d&&!e.target.closest('button')){var x=AF.filter(function(y){return y.path===d.dataset.d})[0];if(x){x.local=true;openDetail(x)}return}
  var b=e.target.closest('button');if(!b)return;
  if(b.dataset.d){var x2=AF.filter(function(y){return y.path===b.dataset.d})[0];if(x2){x2.local=true;openDetail(x2)}}
  if(b.dataset.o)post('/api/open',{path:b.dataset.o},function(d){if(!d.ok)toast(d.error||T('web.err_open'))});
  if(b.dataset.r)post('/api/reveal',{path:b.dataset.r},function(d){if(!d.ok)toast(d.error||T('web.err_locate'))});
  if(b.dataset.c){var ta=document.createElement('textarea');ta.value=b.dataset.c;document.body.appendChild(ta);ta.select();document.execCommand('copy');document.body.removeChild(ta);toast(T('web.toast_copied'))}
  if(b.dataset.x){if(confirm(T('v2.risk_body')))post('/api/trash/app',{paths:[b.dataset.x],reason:'single'},function(d){if(d.ok){toast(T('web.toast_trashed',{n:d.n}));SEL.delete(b.dataset.x);loadA()}else toast(d.error||T('web.err_fail'))})}
});
var SCANTIMER=null;
function scanOpts(){
  var mr=MR.b;
  return {accounts:[document.getElementById('sel-account').value].filter(Boolean),
    cats:[document.getElementById('sel-cat').value].filter(Boolean),
    month_from:mr.from,
    month_to:mr.to,
    size_min:parseFloat(document.getElementById('sel-smin').value)||0,
    size_max:parseFloat(document.getElementById('sel-smax').value)||0};
}
function setScanUI(st){
  var running=st.running,paused=st.paused;
  document.getElementById('scan').disabled=running;
  document.getElementById('scanpause').disabled=!running;
  document.getElementById('scancancel').disabled=!running;
  document.getElementById('scanpause').textContent=T(paused?'v2.scan_resume':'v2.scan_pause');
  var phase=T('v2.phase_'+(st.phase||'idle'));
  var pct=st.total?Math.round(st.done*100/st.total):0;
  document.getElementById('prog-in').style.width=pct+'%';
  document.getElementById('prog-txt').textContent=phase+' '+st.done+'/'+st.total+(st.errors?' · '+st.errors+' err':'');
  if(!running&&SCANTIMER){clearInterval(SCANTIMER);SCANTIMER=null;
    document.getElementById('scan').textContent=T('v2.scan_start');
    if(st.phase==='done'&&st.files){
      BF=st.files;BSEL=new Set(BF.map(function(x){return x.path}));
      document.getElementById('n3').textContent=BF.length;
      document.getElementById('nbadge').textContent=BF.length;
      renderB();
    }
  }
}
function pollScan(){
  api('/api/scan/status',function(st){
    setScanUI(st);
    if(st.phase==='error'&&st.message){
      toast(st.message);
      if(st.message.indexOf('源目录')>=0||st.message.indexOf('source')>=0){
        document.getElementById('nosrc').style.display='flex';
      }
    }
  });
}
document.getElementById('scan').onclick=function(){
  var btn=this;btn.disabled=true;btn.textContent=T('v2.scan_running');
  post('/api/scan/start',{opts:scanOpts()},function(d){
    if(d.already){toast(T('web.scanning'));return}
    document.getElementById('scanpause').disabled=false;
    document.getElementById('scancancel').disabled=false;
    if(SCANTIMER)clearInterval(SCANTIMER);
    SCANTIMER=setInterval(pollScan,500);pollScan();
  });
};
document.getElementById('scanpause').onclick=function(){
  var paused=this.textContent===T('v2.scan_pause');
  post('/api/scan/pause',{paused:paused},function(){pollScan()});
};
document.getElementById('scancancel').onclick=function(){
  post('/api/scan/cancel',{},function(){pollScan()});
};
function loadSources(){
  api('/api/config',function(d){
    var det=d.detected_sources||[],man=d.source_dirs||[];
    document.getElementById('srclist').innerHTML=man.map(function(p){
      return '<span class="srcchip" title="'+esc(p)+'">'+esc(p)+' <b data-rm="'+esc(p)+'">×</b></span>'}).join('')||'<span class="prog-txt">'+(det.length?esc(det[0]):'—')+'</span>';
  });
  // 账号列表从源目录结构实时枚举，扫描前即可选择
  api('/api/accounts',function(d){
    var sel=document.getElementById('sel-account'),cur=sel.value;
    sel.innerHTML='<option value="">'+esc(T('v2.all_accounts'))+'</option>';
    (d.accounts||[]).forEach(function(a){sel.innerHTML+='<option value="'+esc(a)+'">'+esc(a)+'</option>'});
    sel.value=cur;
  });
}
function loadSenders(){
  api('/api/senders',function(d){
    var sel=document.getElementById('fsender'),cur=sel.value;
    sel.innerHTML='<option value="">'+esc(T('v2.all_senders'))+'</option>';
    (d.values||[]).forEach(function(v){sel.innerHTML+='<option value="'+esc(v)+'">'+esc(v)+'</option>'});
    sel.value=cur;
  });
}
function loadTags(){
  api('/api/tags',function(d){
    var sel=document.getElementById('ftag'),cur=sel.value;
    sel.innerHTML='<option value="">'+esc(T('v2.all_tags'))+'</option>';
    (d.values||[]).forEach(function(v){sel.innerHTML+='<option value="'+esc(v)+'">'+esc(v)+'</option>'});
    sel.value=cur;
  });
}
document.getElementById('nosrc-go').onclick=function(){
  var inp=document.getElementById('newsrc');inp.scrollIntoView({block:'center'});inp.focus();
};
document.getElementById('srcadd').onclick=function(){
  var p=document.getElementById('newsrc').value.trim();if(!p)return;
  post('/api/sources/add',{path:p},function(d){if(d.ok){document.getElementById('newsrc').value='';loadSources()}else toast(d.error||T('web.err_invalid_path'))});
};
document.getElementById('srclist').onclick=function(e){
  var b=e.target.closest('b[data-rm]');if(!b)return;
  post('/api/sources/remove',{path:b.dataset.rm},function(){loadSources()});
};
document.getElementById('tb').addEventListener('change',function(e){
  if(e.target.type==='checkbox'){var x=BF[parseInt(e.target.dataset.i)];if(e.target.checked)BSEL.add(x.path);else BSEL.delete(x.path);document.getElementById('hdr').checked=BF.length>0&&BSEL.size===BF.length;document.getElementById('hdr').indeterminate=BSEL.size>0&&BSEL.size<BF.length}
});
document.getElementById('tb').addEventListener('click',function(e){
  var s=e.target.closest('.star-cell');
  if(s){toggleStar(s.dataset.p,this);return}
  var d=e.target.closest('[data-d]');
  if(d){var x=BF.filter(function(y){return y.path===d.dataset.d})[0];if(x){x.local=false;openDetail(x)}}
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
// ---- 已整理：大小/月份筛选 ----
function afRows(){var q=document.getElementById('qa').value.trim().toLowerCase(),f=document.getElementById('fa').value,
  snd=document.getElementById('fsender').value,tag=document.getElementById('ftag').value,
  onlyStar=document.getElementById('fstar').classList.contains('on'),
  smin=parseFloat(document.getElementById('fsmin').value)||0,smax=parseFloat(document.getElementById('fsmax').value)||0,
  mfrom=MR.a.from,mto=MR.a.to;
  return AF.filter(function(x){
    if(q&&x.rel.toLowerCase().indexOf(q)<0)return false;
    if(f&&x.cat!==f)return false;
    if(snd&&(x.sender||'')!==snd)return false;
    if(tag&&(x.tags||[]).indexOf(tag)<0)return false;
    if(onlyStar&&!isStar(x.path))return false;
    if(smin&&x.size<smin*1048576)return false;
    if(smax&&x.size>smax*1048576)return false;
    var m='';var mm=x.rel.match(/20\d{2}-\d{2}/);if(mm)m=mm[0];
    if(mfrom&&(!m||m<mfrom))return false;
    if(mto&&(!m||m>mto))return false;
    return true;
  });
}
document.getElementById('fsender').addEventListener('change',renderA);
document.getElementById('ftag').addEventListener('change',renderA);
document.getElementById('fstar').onclick=function(){this.classList.toggle('on');PAGE.a=1;renderA()};
document.getElementById('fsmin').addEventListener('input',renderA);
document.getElementById('fsmax').addEventListener('input',renderA);
document.getElementById('fclear').onclick=function(){
  ['qa','fa','fsender','ftag','fsmin','fsmax'].forEach(function(id){document.getElementById(id).value=''});
  document.getElementById('fstar').classList.remove('on');
  MR.a={from:'',to:''};mrRefreshLabels();
  PAGE.a=1;renderA();
};

// ---- 详情 / 预览 ----
var DETPATH=null,STARRED=JSON.parse(localStorage.getItem('wdm_stars')||'[]');
function saveStars(){localStorage.setItem('wdm_stars',JSON.stringify(STARRED))}
function isStar(p){return STARRED.indexOf(p)>=0}
function toggleStar(p){
  var i=STARRED.indexOf(p);if(i>=0)STARRED.splice(i,1);else STARRED.push(p);
  saveStars();track('star',{n:1});renderA();renderB();
  if(DETPATH===p)document.getElementById('detstar').textContent=T(isStar(p)?'v2.unstar':'v2.star');
}
function previewHTML(p,name){
  var ext=(name.split('.').pop()||'').toLowerCase(),u='/api/preview?path='+encodeURIComponent(p);
  if(['png','jpg','jpeg','gif','bmp','webp','svg'].indexOf(ext)>=0)return '<img src="'+u+'" alt="preview">';
  if(ext==='pdf')return '<embed src="'+u+'" type="application/pdf">';
  if(['mp4','webm','ogg','mov','m4v'].indexOf(ext)>=0)return '<video src="'+u+'" controls></video>';
  return '<div class="hint">'+esc(T('v2.preview_none'))+'</div>';
}
function openDetail(x){
  DETPATH=x.path;
  document.getElementById('det-name').textContent=x.name;
  var m='';var mm=(x.rel||x.path||'').match(/20\d{2}-\d{2}/);if(mm)m=mm[0];
  document.getElementById('det-body').innerHTML=
    '<div class="kv"><b>'+esc(T('v2.path'))+'</b><span style="word-break:break-all">'+esc(x.path)+'</span></div>'+
    '<div class="kv"><b>'+esc(T('v2.size'))+'</b><span>'+fmt(x.size)+'</span></div>'+
    '<div class="kv"><b>'+esc(T('v2.mtime'))+'</b><span>'+fmtTime(x.mtime)+'</span></div>'+
    '<div class="kv"><b>'+esc(T('v2.local_exists'))+'</b><span>'+esc(T(x.local?'v2.local_exists':'v2.local_new'))+'</span></div>'+
    '<div class="kv sender-edit"><b>'+esc(T('v2.sender'))+'</b><span><input id="detsender" class="mini" maxlength="60" value="'+esc(x.sender||'')+'" placeholder="'+esc(T('v2.sender_ph'))+'" style="width:180px"><button id="detsendsave">'+esc(T('v2.sender_save'))+'</button> <span class="hint" id="detsendhint">'+esc(T('v2.sender_hint'))+'</span></span></div>'+
    '<div class="kv tags-edit"><b>'+esc(T('v2.tags'))+'</b><span><input id="dettags" class="mini" maxlength="120" value="'+esc((x.tags||[]).join(', '))+'" placeholder="'+esc(T('v2.tags_ph'))+'" style="width:220px"><button id="dettagssave">'+esc(T('v2.tags_save'))+'</button> <span class="hint">'+esc(T('v2.tags_hint'))+'</span></span></div>'+
    '<div class="kv export-row"><b>'+esc(T('v2.export'))+'</b><span>'+esc(T('v2.export_hint'))+' <button id="detexport">'+esc(T('v2.export_btn'))+'</button></span></div>'+
    '<div class="pvbox">'+previewHTML(x.path,x.name)+'</div>';
  document.getElementById('detstar').textContent=T(isStar(x.path)?'v2.unstar':'v2.star');
  document.getElementById('detailmask').classList.add('on');
}
function closeDetail(){document.getElementById('detailmask').classList.remove('on');DETPATH=null}
document.getElementById('detclose').onclick=closeDetail;
document.getElementById('detailmask').onclick=function(e){if(e.target===this)closeDetail()};
document.getElementById('detopen').onclick=function(){if(DETPATH)post('/api/open',{path:DETPATH},function(d){if(!d.ok)toast(d.error||T('web.err_open'))})};
document.getElementById('detlocate').onclick=function(){if(DETPATH)post('/api/reveal',{path:DETPATH},function(d){if(!d.ok)toast(d.error||T('web.err_locate'))})};
document.getElementById('detailmask').addEventListener('click',function(e){
  if(!DETPATH)return;
  if(e.target.closest('#detsendsave')){
    var v=document.getElementById('detsender').value.trim();
    post('/api/sender/set',{path:DETPATH,sender:v},function(d){
      if(!d.ok){toast(d.error||T('web.err_fail'));return}
      var shown=v||(d.auto||'');
      AF.forEach(function(x){if(x.path===DETPATH)x.sender=shown});
      BF.forEach(function(x){if(x.path===DETPATH)x.sender=shown});
      toast(T('v2.sender_saved'));
      renderA();renderB();loadSenders();
      if(!v)document.getElementById('detsender').value=d.auto||'';
    });
  }
  if(e.target.closest('#dettagssave')){
    var tv=document.getElementById('dettags').value;
    post('/api/tag/set',{path:DETPATH,tags:tv},function(d){
      if(!d.ok){toast(d.error||T('web.err_fail'));return}
      var tags=d.tags||[];
      AF.forEach(function(x){if(x.path===DETPATH)x.tags=tags});
      BF.forEach(function(x){if(x.path===DETPATH)x.tags=tags});
      toast(T('v2.tags_saved'));renderA();renderB();loadTags();
    });
  }
  if(e.target.closest('#detexport'))openExport(DETPATH);
});
document.getElementById('detstar').onclick=function(){if(DETPATH)toggleStar(DETPATH)};
document.getElementById('dettrash').onclick=function(){if(!DETPATH)return;var p=DETPATH;closeDetail();trashMany([p])};
// 详情按钮注入 renderA
function detailButtons(x){return '<button data-d="'+esc(x.path)+'">'+esc(T('v2.detail'))+'</button>'}

// ---- 另存到本地（MVP 单文件）----
var EXPPATH=null;
function expPreview(){
  if(!EXPPATH)return;
  var tpl=document.getElementById('exptpl').value;
  var f=AF.concat(BF).filter(function(x){return x.path===EXPPATH})[0];
  var name=EXPPATH.split(/[\\/]/).pop();
  var sender=(f&&f.sender)||'';
  var mt=f&&f.mtime?f.mtime:(Date.now()/1000);
  var d=new Date(mt*1000),ds=''+d.getFullYear()+('0'+(d.getMonth()+1)).slice(-2)+('0'+d.getDate()).slice(-2);
  var stem=name.replace(/\.[^.]+$/,''),ext=(name.match(/\.[^.]+$/)||[''])[0];
  var out=tpl.replace('[日期]',ds).replace('[发送人]',sender).replace('[原名去扩展]',stem).replace('[原名]',name);
  out=out.replace(/[-_—]{2,}/g,'-').replace(/^[-_—]+|[-_—]+$/g,'');
  if(ext&&out.toLowerCase().slice(-ext.length)!==ext.toLowerCase())out+=ext;
  document.getElementById('exppv').textContent=T('v2.export_preview')+' '+out;
}
function openExport(p){
  EXPPATH=p;
  document.getElementById('expdest').value='';
  document.getElementById('exptpl').value='[日期]-[发送人]-[原名]';
  expPreview();
  document.getElementById('exportmask').classList.add('on');
}
function closeExport(){document.getElementById('exportmask').classList.remove('on');EXPPATH=null}
document.getElementById('expcancel').onclick=closeExport;
document.getElementById('exportmask').onclick=function(e){if(e.target===this)closeExport()};
document.getElementById('exptpl').addEventListener('change',expPreview);
document.getElementById('expgo').onclick=function(){
  if(!EXPPATH)return;
  var btn=this;btn.disabled=true;
  post('/api/export',{paths:[EXPPATH],dest:document.getElementById('expdest').value.trim(),template:document.getElementById('exptpl').value},function(d){
    btn.disabled=false;
    if(!d.ok){toast(d.error||T('web.err_fail'));return}
    toast(T('v2.export_done',{n:d.exported.length}));
    closeExport();loadA();loadDash();
  });
};

// ---- 手动选择性备份（P2）----
var BAKLIST=null,BAKPATHS=[],BAKDETAIL=null;
function renderBackup(){
  var tb=document.getElementById('baklist'),empty=document.getElementById('bakempty');
  if(!tb)return;
  var items=(BAKLIST&&BAKLIST.items)||[];
  tb.innerHTML=items.map(function(x){
    var stat=esc(T('v2.backup_fcount',{n:x.count||0}))+' · '+(x.failed&&x.failed.length?'<span class="lv lv-risk">'+esc(T('v2.backup_partial',{n:x.failed.length}))+'</span>':'');
    var loc=(x.task_dir||x.dest||'').split(/[\\/]/).pop();
    return '<tr><td class="mut">'+esc(x.time||'')+'</td><td>'+stat+'</td><td class="mut num">'+fmt(x.bytes||0)+'</td><td class="mut">'+esc(x.template||T('v2.tpl_o'))+'</td>'+
      '<td class="mut" title="'+esc(x.dest||'')+'">'+esc(loc)+'</td>'+
      '<td class="act"><button data-bd="'+esc(x.id)+'">'+esc(T('v2.backup_detail'))+'</button><button data-br="'+esc(x.id)+'">'+esc(T('v2.backup_restore'))+'</button><button data-bx="'+esc(x.id)+'">'+esc(T('v2.backup_delete'))+'</button></td></tr>';
  }).join('');
  empty.style.display=items.length?'none':'block';
  document.getElementById('bakstat').textContent=T('v2.backup_count',{n:items.length});
}
function loadBackup(){api('/api/backup/list',function(d){BAKLIST=d;renderBackup()})}
function openBakModal(paths){
  BAKPATHS=paths.slice(0,500);
  if(!BAKPATHS.length){toast(T('web.toast_no_sel'));return}
  document.getElementById('bakdestinput').value='';
  document.getElementById('baktpl').value='[日期]-[原名]';
  document.getElementById('bakrel').checked=false;
  document.getElementById('bakhint').textContent=T('v2.backup_hint',{n:BAKPATHS.length});
  document.getElementById('bakpv').textContent=T('v2.backup_pv',{n:BAKPATHS.length});
  document.getElementById('bakmask').classList.add('on');
}
function closeBakModal(){document.getElementById('bakmask').classList.remove('on');BAKPATHS=[]}
document.getElementById('bakcancel').onclick=closeBakModal;
document.getElementById('bakmask').onclick=function(e){if(e.target===this)closeBakModal()};
document.getElementById('abak').onclick=function(){openBakModal(Array.from(SEL))};
document.getElementById('bakcatgo').onclick=function(){
  var cat=document.getElementById('bakcat').value;
  var rows=cat?AF.filter(function(x){return x.cat===cat}):AF;
  openBakModal(rows.map(function(x){return x.path}));
};
document.getElementById('bakgo').onclick=function(){
  if(!BAKPATHS.length)return;
  var btn=this;btn.disabled=true;
  post('/api/backup/create',{paths:BAKPATHS,dest:document.getElementById('bakdestinput').value.trim(),
    template:document.getElementById('baktpl').value,keep_rel:document.getElementById('bakrel').checked},function(d){
    btn.disabled=false;
    if(!d.ok){toast(d.error||T('web.err_fail'));return}
    toast(T('v2.backup_done',{n:d.n}));
    closeBakModal();loadBackup();loadA();loadDash();
  });
};
document.getElementById('bakload').onclick=loadBackup;
function openBakDetail(bid){
  api('/api/backup/detail?id='+encodeURIComponent(bid),function(d){
    var files=d.files||[];
    BAKDETAIL=bid;
    document.getElementById('bakdet-name').textContent=T('v2.backup_detail')+' · '+(d.time||'');
    document.getElementById('bakdet-body').innerHTML=files.map(function(f){
      return '<div class="kv"><b>'+esc(f.name)+'</b><span class="mut">'+fmt(f.size)+(f.sender?' · '+esc(f.sender):'')+(f.exists?'':' · '+esc(T('v2.src_missing')))+'</span></div>';
    }).join('')||'<div class="hint">'+esc(T('v2.backup_empty'))+'</div>';
    document.getElementById('bakdetailmask').classList.add('on');
  });
}
function closeBakDetail(){document.getElementById('bakdetailmask').classList.remove('on');BAKDETAIL=null}
document.getElementById('bakdetclose').onclick=closeBakDetail;
document.getElementById('bakdetailmask').onclick=function(e){if(e.target===this)closeBakDetail()};
document.getElementById('bakdetrestore').onclick=function(){
  if(!BAKDETAIL)return;
  if(!confirm(T('v2.backup_restore_confirm')))return;
  var btn=this;btn.disabled=true;
  post('/api/backup/restore',{id:BAKDETAIL},function(d){
    btn.disabled=false;
    if(!d.ok){toast(d.error||T('web.err_fail'));return}
    toast(T('v2.backup_restored',{n:d.n}));closeBakDetail();loadBackup();
  });
};
document.getElementById('baklist').addEventListener('click',function(e){
  var d=e.target.closest('[data-bd]'),r=e.target.closest('[data-br]'),x=e.target.closest('[data-bx]');
  if(d){openBakDetail(d.dataset.bd);return}
  if(r){
    if(!confirm(T('v2.backup_restore_confirm')))return;
    post('/api/backup/restore',{id:r.dataset.br},function(d2){
      if(!d2.ok){toast(d2.error||T('web.err_fail'));return}
      toast(T('v2.backup_restored',{n:d2.n}));loadBackup();
    });
    return;
  }
  if(x){
    if(!confirm(T('v2.backup_delete_confirm')))return;
    post('/api/backup/delete',{id:x.dataset.bx},function(d2){
      if(!d2.ok){toast(d2.error||T('web.err_fail'));return}
      toast(T('v2.backup_deleted'));loadBackup();
    });
  }
});

// ---- v2.8 打包分享（ZIP，便于发送）----
var SHAREPATHS=[];
function openShareModal(paths){
  var total=paths.length;
  SHAREPATHS=paths.slice(0,500);
  if(!SHAREPATHS.length){toast(T('web.toast_no_sel'));return}
  document.getElementById('sharedestinput').value='';
  document.getElementById('sharenameinput').value='';
  document.getElementById('sharetpl').value='[日期]-[原名]';
  document.getElementById('sharepwd').value='';
  document.getElementById('sharepwd2').value='';
  document.getElementById('sharerel').checked=false;
  var hint=T('v2.share_hint',{n:SHAREPATHS.length});
  if(total>SHAREPATHS.length)hint+=' '+T('v2.share_truncated',{total:total,n:SHAREPATHS.length});
  document.getElementById('sharehint').textContent=hint;
  document.getElementById('sharepv').textContent=T('v2.share_pv',{n:SHAREPATHS.length});
  document.getElementById('sharemask').classList.add('on');
}
function closeShareModal(){document.getElementById('sharemask').classList.remove('on');SHAREPATHS=[]}
document.getElementById('sharecancel').onclick=closeShareModal;
document.getElementById('sharemask').onclick=function(e){if(e.target===this)closeShareModal()};
document.getElementById('ashare').onclick=function(){openShareModal(Array.from(SEL))};
document.getElementById('sharecatgo').onclick=function(){
  var cat=document.getElementById('bakcat').value;
  var rows=cat?AF.filter(function(x){return x.cat===cat}):AF;
  if(!rows.length){toast(T('v2.share_empty_cat'));return}
  openShareModal(rows.map(function(x){return x.path}));
};
document.getElementById('shareopendir').onclick=function(){
  post('/api/share/opendir',{},function(d){if(!d.ok)toast(d.error||T('web.err_fail'))});
};
document.getElementById('sharego').onclick=function(){
  if(!SHAREPATHS.length)return;
  var pwd=document.getElementById('sharepwd').value;
  var pwd2=document.getElementById('sharepwd2').value;
  if(pwd&&pwd.length<6){toast(T('v2.share_pwd_weak'));return}
  if(pwd!==pwd2){toast(T('v2.share_pwd_mismatch'));return}
  var btn=this,label=btn.textContent;
  btn.disabled=true;btn.textContent=T('v2.share_working');
  function done(){btn.disabled=false;btn.textContent=label}
  post('/api/share/zip',{paths:SHAREPATHS,dest:document.getElementById('sharedestinput').value.trim(),
    name:document.getElementById('sharenameinput').value.trim(),
    template:document.getElementById('sharetpl').value,
    keep_rel:document.getElementById('sharerel').checked,
    password:pwd},function(d){
    done();
    if(!d.ok){toast(d.warning_code==='need_pyzipper'?T('v2.share_nopwd'):(d.error||T('web.err_fail')));return}
    closeShareModal();
    toast(T('v2.share_done',{n:d.n}));
    loadShareHist();
    if(confirm(T('v2.share_locate_q')))post('/api/reveal',{path:d.path},function(z){
      if(!z.ok)toast(z.error||T('web.err_locate'));
    });
  },done);
};
// 分享记录 / 清理：列出默认分享目录与历史中的 ZIP，支持定位与删除（移入回收站）
var SHARELIST=[];
function renderShareHist(){
  var tb=document.getElementById('sharelist'),empty=document.getElementById('shareempty');
  if(!tb)return;
  var items=SHARELIST||[];
  tb.innerHTML=items.map(function(x,i){
    var enc=x.encrypted===true?T('v2.share_enc_yes'):(x.encrypted===false?T('v2.share_enc_no'):'—');
    var n=(typeof x.n==='number')?x.n:'—';
    var loc=(x.dest||'').split(/[\\/]/).pop()||x.dest||'';
    return '<tr><td class="mut">'+esc(x.time||'')+'</td><td class="name" title="'+esc(x.path)+'">'+esc(x.name)+'</td>'+
      '<td class="mut num">'+esc(String(n))+'</td><td class="mut num">'+fmt(x.bytes||0)+'</td><td class="mut">'+esc(enc)+'</td>'+
      '<td class="mut" title="'+esc(x.dest||'')+'">'+esc(loc)+'</td>'+
      '<td class="act"><button data-so="'+i+'">'+esc(T('v2.share_locate'))+'</button> <button data-sx="'+i+'">'+esc(T('v2.share_delete'))+'</button></td></tr>';
  }).join('');
  empty.style.display=items.length?'none':'block';
  document.getElementById('sharestat').textContent=items.length?T('v2.share_count',{n:items.length}):'';
}
function loadShareHist(){api('/api/share/list',function(d){SHARELIST=d.items||[];renderShareHist()})}
document.getElementById('sharehistload').onclick=loadShareHist;
document.getElementById('sharelist').addEventListener('click',function(e){
  var items=SHARELIST||[];
  var o=e.target.closest('[data-so]'),x=e.target.closest('[data-sx]');
  if(o){var it=items[+o.dataset.so];if(it)post('/api/reveal',{path:it.path},function(z){if(!z.ok)toast(z.error||T('web.err_locate'))});return}
  if(x){
    var it2=items[+x.dataset.sx];if(!it2)return;
    if(!confirm(T('v2.share_delete_confirm',{name:it2.name})))return;
    post('/api/share/delete',{path:it2.path},function(d){
      if(!d.ok){toast(d.error||T('web.err_fail'));return}
      toast(T('v2.share_deleted'));loadShareHist();
    });
  }
});

// ---- 自动归档规则（按人/群、类型、时间）----
var RULELIST=[],RULEEDIT=null,RULEPREVID='';
function ruleCatsBox(sel){
  var keys=['documents','images','archives','videos','audio','others'],sels=Array.isArray(sel)?sel:[];
  document.getElementById('rulecats').innerHTML=keys.map(function(k){
    return '<label class="chk"><input type="checkbox" data-cat="'+k+'"'+(sels.indexOf(k)>=0?' checked':'')+'> <span>'+esc(T('cat.'+k))+'</span></label>';
  }).join('');
}
function openRuleModal(r){
  RULEEDIT=r?r.id:null;
  document.getElementById('rulemtitle').textContent=T(r?'v2.rule_edit':'v2.rule_new');
  document.getElementById('rulename').value=r?(r.name||''):'';
  document.getElementById('rulesender').value=r?(r.sender||''):'';
  document.getElementById('rulekw').value=r?(r.keyword||''):'';
  ruleCatsBox(r?(r.cats||[]):[]);
  document.getElementById('rulemf').value=r?(r.month_from||''):'';
  document.getElementById('rulemt').value=r?(r.month_to||''):'';
  document.getElementById('ruledays').value=r?(r.days||0):0;
  document.getElementById('rulesub').value=r?(r.subdir||''):'';
  document.getElementById('ruletpl').value=(r&&r.template)?r.template:'[日期]-[原名]';
  document.getElementById('ruletag').value=r?(r.tag||''):'';
  document.getElementById('ruleenabled').checked=r?!!r.enabled:true;
  document.getElementById('ruleauto').checked=r?!!r.auto:false;
  document.getElementById('rulepv').textContent='';
  document.getElementById('rulemask').classList.add('on');
}
function closeRuleModal(){document.getElementById('rulemask').classList.remove('on');RULEEDIT=null}
function ruleForm(){
  var cats=[];
  document.querySelectorAll('#rulecats input[data-cat]').forEach(function(el){if(el.checked)cats.push(el.dataset.cat)});
  return {id:RULEEDIT||'',name:document.getElementById('rulename').value.trim(),
    sender:document.getElementById('rulesender').value.trim(),
    keyword:document.getElementById('rulekw').value.trim(),cats:cats,
    month_from:document.getElementById('rulemf').value.trim(),
    month_to:document.getElementById('rulemt').value.trim(),
    days:parseInt(document.getElementById('ruledays').value,10)||0,
    subdir:document.getElementById('rulesub').value.trim(),
    template:document.getElementById('ruletpl').value,
    tag:document.getElementById('ruletag').value.trim(),
    enabled:document.getElementById('ruleenabled').checked,
    auto:document.getElementById('ruleauto').checked};
}
function ruleCond(r){
  var a=[];
  if(r.sender)a.push(T('v2.rule_sender')+':'+r.sender);
  if(r.keyword)a.push(T('v2.rule_kw')+':'+r.keyword);
  if(r.cats&&r.cats.length)a.push(r.cats.map(function(c){return T('cat.'+c)}).join('/'));
  if(r.month_from||r.month_to)a.push((r.month_from||'…')+'~'+(r.month_to||'…'));
  if(r.days)a.push(T('v2.rule_days')+':'+r.days);
  return a.length?a.join(' · '):T('v2.rule_cond_any');
}
function renderRules(){
  var tb=document.getElementById('rulelist'),empty=document.getElementById('ruleempty');
  if(!tb)return;
  var items=RULELIST||[];
  tb.innerHTML=items.map(function(r){
    return '<tr><td><b>'+esc(r.name)+'</b><br><span class="mut">'+esc(T(r.enabled?'v2.rule_on':'v2.rule_off'))+'</span></td>'
      +'<td class="mut">'+esc(ruleCond(r))+'</td>'
      +'<td class="mut" title="'+esc(r.subdir||DEST)+'">'+esc(r.subdir||T('v2.rule_root'))+'</td>'
      +'<td>'+esc(T(r.auto?'v2.rule_yes':'v2.rule_no'))+'</td>'
      +'<td class="act"><button data-re="'+esc(r.id)+'">'+esc(T('v2.rule_preview'))+'</button>'
      +'<button data-rr="'+esc(r.id)+'">'+esc(T('v2.rule_run'))+'</button>'
      +'<button data-ro="'+esc(r.id)+'">'+esc(T('v2.rule_edit'))+'</button>'
      +'<button data-rd="'+esc(r.id)+'">'+esc(T('v2.backup_delete'))+'</button></td></tr>';
  }).join('');
  empty.style.display=items.length?'none':'block';
  document.getElementById('rulestat').textContent=T('v2.rule_count',{n:items.length});
  var rd=document.getElementById('ruledest');if(rd)rd.textContent=DEST;
}
function loadRules(){api('/api/rules/list',function(d){RULELIST=d.items||[];renderRules()})}
function showRulePreview(d,name){
  RULEPREVID=(d.rules&&d.rules[0]&&d.rules[0].id)||'';
  document.getElementById('ruleprev-name').textContent=name+' · '+T('v2.rule_preview');
  var items=d.items||[];
  document.getElementById('ruleprev-body').innerHTML=items.map(function(x){
    return '<div class="kv"><b>'+esc(x.name)+'</b><span class="mut">'+fmt(x.size)
      +(x.sender?' · '+esc(x.sender):'')+' · '+esc(x.subdir||T('v2.rule_root'))+'</span></div>';
  }).join('')||'<div class="hint">'+esc(T('v2.rule_no_match'))+'</div>';
  if(d.truncated)document.getElementById('ruleprev-body').innerHTML+='<div class="hint">'+esc(T('v2.rule_truncated'))+'</div>';
  document.getElementById('ruleprevgo').style.display=RULEPREVID?'':'none';
  document.getElementById('ruleprevmask').classList.add('on');
}
function runRules(ids,btn){
  if(btn)btn.disabled=true;
  post('/api/rules/apply',{ids:ids||[]},function(d){
    if(btn)btn.disabled=false;
    if(!d.ok){toast((d.failed&&d.failed.length)?T('v2.rule_partial',{n:d.n,f:d.failed.length}):T('web.err_fail'));loadRules();return}
    toast(T('v2.rule_done',{n:d.n,skip:d.skipped}));loadRules();loadA();loadDash();
  });
}
document.getElementById('ruleadd').onclick=function(){openRuleModal(null)};
document.getElementById('rulecancel').onclick=closeRuleModal;
document.getElementById('rulemask').onclick=function(e){if(e.target===this)closeRuleModal()};
document.getElementById('ruleload').onclick=loadRules;
document.getElementById('rulesave').onclick=function(){
  var btn=this;btn.disabled=true;
  post('/api/rules/save',ruleForm(),function(d){
    btn.disabled=false;
    if(!d.ok){toast(T('web.err_fail'));return}
    toast(T('v2.rule_saved'));closeRuleModal();loadRules();
  });
};
document.getElementById('rulepreview').onclick=function(){
  var btn=this;btn.disabled=true;
  post('/api/rules/preview',ruleForm(),function(d){
    btn.disabled=false;
    showRulePreview(d,document.getElementById('rulename').value.trim()||T('v2.rule_new'));
  });
};
document.getElementById('ruleprevclose').onclick=function(){document.getElementById('ruleprevmask').classList.remove('on')};
document.getElementById('ruleprevmask').onclick=function(e){if(e.target===this)this.classList.remove('on')};
document.getElementById('ruleprevgo').onclick=function(){
  if(!RULEPREVID)return;
  var id=RULEPREVID;document.getElementById('ruleprevmask').classList.remove('on');runRules([id],this);
};
document.getElementById('ruleapplyall').onclick=function(){runRules(null,this)};
document.getElementById('rulelist').addEventListener('click',function(e){
  var p=e.target.closest('[data-re]'),r=e.target.closest('[data-rr]'),o=e.target.closest('[data-ro]'),d=e.target.closest('[data-rd]');
  if(p){
    var id=p.dataset.re;
    api('/api/rules/preview?id='+encodeURIComponent(id),function(d2){
      var r0=(RULELIST||[]).filter(function(x){return x.id===id})[0];
      showRulePreview(d2,r0?r0.name:T('v2.rule_new'));
    });return;
  }
  if(r){runRules([r.dataset.rr],r);return}
  if(o){
    var r0=(RULELIST||[]).filter(function(x){return x.id===o.dataset.ro})[0];
    if(r0)openRuleModal(r0);return;
  }
  if(d){
    if(!confirm(T('v2.rule_delete_confirm')))return;
    post('/api/rules/delete',{id:d.dataset.rd},function(x){
      if(!x.ok){toast(T('web.err_fail'));return}
      toast(T('v2.rule_deleted'));loadRules();
    });
  }
});

// ---- 空间分析 ----
var DASH=null;
function lvBadge(x){
  var lv=x.level||'normal';
  return '<span class="lv lv-'+lv+'">'+esc(T('v2.lv_'+lv))+'</span>';
}
function cardsHTML(byCat){
  return Object.keys(byCat).map(function(c){
    var v=byCat[c];return '<div class="card"><div class="k">'+esc(T('cat.'+c))+'</div><div class="v">'+v.count+'</div><div class="s">'+fmt(v.bytes)+'</div></div>'}).join('');
}
function loadDash(){
  api('/api/dashboard',function(d){
    DASH=d;
    document.getElementById('dashstat').textContent=T('v2.src_total')+' '+d.src_total_count+' · '+fmt(d.src_total_bytes)+' ｜ '+T('v2.dash_total')+' '+d.total_count+' · '+fmt(d.total_bytes);
    // 源目录（只读）
    document.getElementById('srchint').textContent=T('v2.src_accounts')+': '+(d.src_accounts||[]).join(', ');
    document.getElementById('srccards').innerHTML=cardsHTML(d.src_by_cat);
    document.getElementById('srcbig').innerHTML=(d.src_big||[]).map(function(x){
      return '<tr><td class="name" title="'+esc(x.rel||x.path)+'">'+esc(x.name)+'</td><td class="mut">'+esc(x.account||'')+'</td><td><span class="tag t-'+x.cat+'">'+esc(T('cat.'+x.cat))+'</span></td><td class="num mut">'+fmt(x.size)+'</td><td>'+lvBadge(x)+'</td></tr>'}).join('')||'<tr><td colspan="5" class="mut">—</td></tr>';
    document.getElementById('srcsafe').innerHTML=(d.src_safe||[]).map(function(x){
      return '<tr><td class="name" title="'+esc(x.rel||x.path)+'">'+esc(x.name)+'</td><td class="num mut">'+fmt(x.size)+'</td><td class="mut" style="word-break:break-all">'+esc(x.rel||x.path)+'</td></tr>'}).join('')||'<tr><td colspan="3" class="mut">—</td></tr>';
    // 归档目录（可清理）
    document.getElementById('dashcards').innerHTML=cardsHTML(d.by_cat);
    document.getElementById('dashbig').innerHTML=d.big.map(function(x,i){
      return '<tr><td><input type="checkbox" class="big-cb" data-i="'+i+'"></td><td class="name" title="'+esc(x.rel)+'">'+esc(x.name)+'</td><td><span class="tag t-'+x.cat+'">'+esc(T('cat.'+x.cat))+'</span></td><td>'+lvBadge(x)+'</td><td class="num mut">'+fmt(x.size)+'</td><td class="mut">'+fmtTime(x.mtime)+'</td><td><button data-d="'+esc(x.path)+'">'+esc(T('v2.detail'))+'</button></td></tr>'}).join('');
    document.getElementById('dashrisk').innerHTML=d.risk.map(function(x,i){
      return '<tr><td><input type="checkbox" class="risk-cb" data-i="'+i+'"></td><td class="name" title="'+esc(x.rel)+'">'+esc(x.name)+'</td><td>'+lvBadge(x)+'</td><td class="num mut">'+fmt(x.size)+'</td><td class="mut" style="word-break:break-all">'+esc(x.rel)+'</td></tr>'}).join('');
    document.getElementById('dashdups').innerHTML=d.dups.map(function(g,gi){
      return '<div class="dupgrp"><b>'+esc(T('v2.dash_dups'))+' · '+g.length+' × '+fmt(g[0].size)+'</b>'+g.map(function(x,i){
        return '<label><input type="checkbox" class="dup-cb" data-g="'+gi+'" data-i="'+i+'"'+(i?' checked':'')+'> '+esc(x.name)+' <span class="mut">'+esc(x.rel)+'</span></label>'}).join('')+'</div>'}).join('')||'<div class="hint">—</div>';
    document.getElementById('dashstat').textContent+=' · '+T('v2.dash_dup_waste')+' '+fmt(d.dup_waste);
    api('/api/trash/list',function(t){
      OPLOGS=t.reports||[];
      renderOpLog();
      document.getElementById('dashreports').innerHTML=(OPLOGS.filter(function(r){return ['trash','restore','purge'].indexOf(r.action)>=0})).map(function(r){
        return '<div>'+esc(r.time)+' · '+esc(T('v2.act_'+(r.action||'other')))+' · '+(r.moved||[]).length+' · '+fmt(r.bytes)+'</div>'
      }).join('')||'<div>—</div>';
    });
    api('/api/stats',function(s){
      var order=['scan','export','apply','trash','restore','purge','search','star','tag'];
      var ev=s.events||{};
      document.getElementById('dashstats').innerHTML=order.filter(function(k){return ev[k]}).map(function(k){
        return '<div class="card"><div class="k">'+esc(T('v2.ev_'+k))+'</div><div class="v">'+ev[k]+'</div></div>'
      }).join('')||'<div class="hint">—</div>';
    });
  });
}
var OPLOGS=[];
function renderOpLog(){
  var f=document.getElementById('logfilter').value;
  var rs=OPLOGS.filter(function(r){return !f||r.action===f});
  document.getElementById('dashoplog').innerHTML=rs.map(function(r){
    var act=T('v2.act_'+(r.action||'other'));
    return '<div>'+esc(r.time)+' · '+esc(act)+' · '+(r.moved||[]).length+' · '+fmt(r.bytes)+'</div>'
  }).join('')||'<div>—</div>';
}
document.getElementById('logfilter').addEventListener('change',renderOpLog);
document.getElementById('dashload').onclick=loadDash;
function cleanFromDash(paths){
  if(!paths.length){toast(T('web.toast_no_sel'));return}
  if(!confirm(T('v2.risk_body')))return;
  post('/api/trash/app',{paths:paths,reason:'dashboard'},function(d){if(d.ok){toast(T('web.toast_trashed',{n:d.n}));loadDash();loadA()}else toast(d.error||T('web.err_fail'))});
}
document.getElementById('bigclean').onclick=function(){var p=[];document.querySelectorAll('.big-cb:checked').forEach(function(c){p.push(DASH.big[+c.dataset.i].path)});cleanFromDash(p)};
document.getElementById('riskclean').onclick=function(){var p=[];document.querySelectorAll('.risk-cb:checked').forEach(function(c){p.push(DASH.risk[+c.dataset.i].path)});cleanFromDash(p)};
document.getElementById('dupclean').onclick=function(){
  var p=[];document.querySelectorAll('.dup-cb:checked').forEach(function(c){p.push(DASH.dups[+c.dataset.g][+c.dataset.i].path)});cleanFromDash(p);
};
document.getElementById('dashbig').addEventListener('click',function(e){var b=e.target.closest('button[data-d]');if(b){var x=DASH.big.filter(function(y){return y.path===b.dataset.d})[0];if(x){x.local=true;openDetail(x)}}});
document.getElementById('dashrisk').addEventListener('click',function(e){var b=e.target.closest('button[data-d]');if(b){var x=DASH.risk.filter(function(y){return y.path===b.dataset.d})[0];if(x){x.local=true;openDetail(x)}}});
['big-cb','risk-cb','dup-cb'].forEach(function(cls){
  document.addEventListener('change',function(e){
    if(e.target.classList.contains(cls)){
      document.getElementById('bigclean').disabled=!document.querySelector('.big-cb:checked');
      document.getElementById('riskclean').disabled=!document.querySelector('.risk-cb:checked');
      document.getElementById('dupclean').disabled=!document.querySelector('.dup-cb:checked');
    }
  });
});

// ---- 回收站 ----
var TRASH=null;
function loadTrash(){
  api('/api/trash/list',function(d){
    TRASH=d.items||[];
    var sel=new Set();
    document.getElementById('trashlist').innerHTML=TRASH.map(function(t,i){
      return '<div class="trashitem"><div class="tt"><input type="checkbox" class="tr-cb" data-i="'+i+'"> '+esc(t.id)+' <span class="tm">'+esc(t.time)+' · '+t.files.length+' 个 · '+fmt(t.files.reduce(function(a,x){return a+x.size},0))+'</span></div>'+
        t.files.map(function(x){return '<label>· '+esc(x.name)+' <span class="tm">← '+esc(x.orig)+'</span></label>'}).join('')+'</div>'}).join('')||'<div class="empty" data-i18n="v2.trash_empty">'+esc(T('v2.trash_empty'))+'</div>';
    document.getElementById('trashstat').textContent=TRASH.length+' 组';
    document.getElementById('trashrestore').disabled=true;
    document.getElementById('trashpurge').disabled=true;
  });
}
document.getElementById('trashload').onclick=loadTrash;
document.addEventListener('change',function(e){
  if(e.target.classList.contains('tr-cb')){
    var any=!!document.querySelector('.tr-cb:checked');
    document.getElementById('trashrestore').disabled=!any;
    document.getElementById('trashpurge').disabled=!any;
  }
});
document.getElementById('trashrestore').onclick=function(){
  var ids=[];document.querySelectorAll('.tr-cb:checked').forEach(function(c){ids.push(TRASH[+c.dataset.i].id)});
  if(!ids.length)return;
  post('/api/trash/restore',{ids:ids},function(d){if(d.ok){toast(T('v2.restore_ok',{n:d.n}));loadTrash();loadA()}else toast(d.error||T('web.err_fail'))});
};
document.getElementById('trashpurge').onclick=function(){
  var ids=[];document.querySelectorAll('.tr-cb:checked').forEach(function(c){ids.push(TRASH[+c.dataset.i].id)});
  if(!ids.length)return;
  if(!confirm(T('v2.confirm_purge')))return;
  post('/api/trash/purge',{ids:ids},function(d){toast(T('web.toast_trashed',{n:d.n}));loadTrash()});
};

// ---- P2: 内容检索 / OCR 索引 ----
var IDX=null,CRES=[],CQUERY='';
function setIndexUI(st){
  IDX=st||{};
  var running=!!IDX.running;
  var pb=document.getElementById('idxpause'),cb=document.getElementById('idxcancel');
  pb.disabled=!running;cb.disabled=!running;
  pb.textContent=T(IDX.paused?'v2.scan_resume':'v2.scan_pause');
  var pct=IDX.total?Math.round(IDX.done*100/IDX.total):0;
  document.getElementById('idxprog-in').style.width=((running||IDX.phase==='done')?pct:0)+'%';
  document.getElementById('idxprog-txt').textContent=IDX.total?(IDX.done+'/'+IDX.total+' · '+pct+'%'):(IDX.message||'');
  var hint=T('v2.index_hint',{indexed:IDX.indexed||0,engine:IDX.engine||'-'});
  if(IDX.ocr_fail)hint+=' · '+T('v2.ocr_fail_hint',{n:IDX.ocr_fail});
  document.getElementById('indexhint').textContent=hint;
  document.getElementById('idxstat').textContent=IDX.message||'';
}
function loadIndexStatus(){api('/api/index/status',setIndexUI)}
function pollIndex(){
  api('/api/index/status',function(d){
    setIndexUI(d);
    if(d.running){setTimeout(pollIndex,700)}
    else if(d.phase==='done'){toast(d.message||T('v2.index_done'));searchContent()}
    else if(d.phase==='error'){toast(d.message||T('web.err_fail'))}
  });
}
function highlight(s){
  var out=esc(s||'');
  CQUERY.split(/\s+/).filter(Boolean).forEach(function(t){
    try{out=out.replace(new RegExp('('+t.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')+')','gi'),'<mark>$1</mark>')}catch(e){}
  });
  return out;
}
function renderC(){
  var tb=document.getElementById('tc');
  document.getElementById('ec').style.display=CRES.length?'none':'';
  tb.innerHTML=CRES.map(function(x){
    var cls=x.source==='ocr'?'t-videos':(x.source==='pdf'?'t-documents':'t-images');
    return '<tr><td class="name" title="'+esc(x.path)+'">'+esc(x.name)+'</td>'+
      '<td class="snippet">'+highlight(x.snippet)+'</td>'+
      '<td><span class="tag '+cls+'">'+esc(T('v2.src_'+x.source))+'</span></td>'+
      '<td><span class="tag t-'+esc(x.cat)+'">'+esc(T('cat.'+x.cat))+'</span></td>'+
      '<td class="num">'+fmt(x.size)+'</td><td class="mut">'+fmtTime(x.mtime)+'</td>'+
      '<td class="act"><button data-cd="'+esc(x.path)+'">'+esc(T('v2.detail'))+'</button><button data-co="'+esc(x.path)+'">'+esc(T('v2.open_one'))+'</button><button data-cr="'+esc(x.path)+'">'+esc(T('v2.locate'))+'</button></td></tr>';
  }).join('');
}
document.getElementById('tc').onclick=function(e){
  var d=e.target.closest('[data-cd]'),o=e.target.closest('[data-co]'),r=e.target.closest('[data-cr]');
  if(d){
    var x=CRES.filter(function(y){return y.path===d.dataset.cd})[0];
    if(x)openDetail({path:x.path,name:x.name,size:x.size,mtime:x.mtime,sender:x.sender,tags:[],local:true,cat:x.cat});
  }else if(o){post('/api/open',{path:o.dataset.co},function(z){if(!z.ok)toast(z.error||T('web.err_open'))})}
  else if(r){post('/api/reveal',{path:r.dataset.cr},function(z){if(!z.ok)toast(z.error||T('web.err_locate'))})}
};
document.getElementById('idxstart').onclick=function(){
  post('/api/index/start',{include_sources:document.getElementById('idxsrc').checked},function(d){
    toast(d.started?T('v2.index_started'):T('v2.index_running'));
    pollIndex();
  });
};
document.getElementById('idxpause').onclick=function(){
  var paused=!(IDX&&IDX.paused);
  post('/api/index/pause',{paused:paused},function(){pollIndex()});
};
document.getElementById('idxcancel').onclick=function(){post('/api/index/cancel',{},function(){pollIndex()})};
document.getElementById('qcsearch').onclick=function(){searchContent()};
document.getElementById('qc').onkeydown=function(e){if(e.key==='Enter')searchContent()};
document.getElementById('qcclear').onclick=function(){document.getElementById('qc').value='';CRES=[];CQUERY='';renderC();document.getElementById('ccount').textContent=''};
function searchContent(){
  CQUERY=document.getElementById('qc').value.trim();
  if(!CQUERY){CRES=[];renderC();document.getElementById('ccount').textContent='';return}
  track('content_search',{n:1});
  api('/api/content/search?q='+encodeURIComponent(CQUERY),function(d){
    CRES=d.results||[];
    document.getElementById('ccount').textContent=T('v2.content_count',{n:d.count||0});
    renderC();
  });
}
var ls=document.getElementById('langsel');ls.value=LANG;
ls.onchange=function(){post('/api/lang',{lang:this.value},function(d){if(!d.ok){toast(T('web.err_request'));return}LANG=d.lang;applyI18n()})};
setupSort();
pageCtl('a');pageCtl('b');
// ---- 大屏左侧统计区块折叠 ----
function setAsideCollapsed(v){
  document.body.classList.toggle('aside-collapsed',!!v);
  try{localStorage.setItem('wdm_aside_collapsed',v?'1':'0')}catch(e){}
}
(function(){
  var saved=false;try{saved=localStorage.getItem('wdm_aside_collapsed')==='1'}catch(e){}
  setAsideCollapsed(saved);
  document.getElementById('symcollapse').onclick=function(){setAsideCollapsed(true)};
  document.querySelector('.sym-expand').onclick=function(){setAsideCollapsed(false)};
})();
mrInit();
// ---- v2.6 加密保险箱 ----
var VAULT=null;
function renderVault(){
  var unlocked=VAULT&&VAULT.unlocked;
  var init=document.getElementById('vinit'),unlock=document.getElementById('vunlock'),
      lock=document.getElementById('vlock'),addrow=document.getElementById('vaultaddrow'),
      pwd=document.getElementById('vpwd'),pwd2=document.getElementById('vpwd2');
  var st=document.getElementById('vstat');
  if(!VAULT||!VAULT.exists){st.textContent=T('v2.vault_uninitialized');init.style.display='';unlock.style.display='none';lock.style.display='none';addrow.style.display='none';pwd2.style.display='';pwd2.value=''}
  else if(unlocked){st.textContent=T('v2.vault_unlocked')+' · '+T('v2.vault_count',{n:VAULT.count});init.style.display='none';unlock.style.display='none';lock.style.display='';addrow.style.display='';pwd.value='';pwd2.value='';pwd2.style.display='none'}
  else{st.textContent=T('v2.vault_locked');init.style.display='none';unlock.style.display='';lock.style.display='none';addrow.style.display='none';pwd2.value='';pwd2.style.display='none'}
  var items=(VAULT&&VAULT.items)||[];
  document.getElementById('vlist').innerHTML=items.map(function(x,i){
    return '<tr><td class="mut">'+esc(x.added)+'</td><td class="name" title="'+esc(x.origin||'')+'">'+esc(x.name)+'</td><td class="mut num">'+fmt(x.size)+'</td><td>'+
      '<button data-vo="'+i+'">'+esc(T('v2.vault_open'))+'</button> '+
      '<button data-ve="'+i+'">'+esc(T('v2.vault_export'))+'</button> '+
      '<button data-vd="'+i+'">'+esc(T('v2.vault_delete'))+'</button></td></tr>'
  }).join('');
  document.getElementById('vempty').style.display=items.length?'none':'block';
}
function loadVault(){api('/api/vault/status',function(s){
  VAULT=s;
  if(s.unlocked){api('/api/vault/list',function(d){VAULT.items=d.items||[];renderVault()})}
  else{VAULT.items=[];renderVault()}
})}
document.getElementById('vinit').onclick=function(){
  var p=document.getElementById('vpwd').value;
  var p2=document.getElementById('vpwd2').value;
  if(p.length<6){toast(T('v2.vault_weak'));return}
  if(p!==p2){toast(T('v2.vault_pwd_mismatch'));return}
  post('/api/vault/init',{password:p},function(d){if(d.ok){toast(T('v2.vault_init_ok'));loadVault()}else toast(d.error||T('web.err_fail'))});
};
document.getElementById('vunlock').onclick=function(){
  var p=document.getElementById('vpwd').value;
  post('/api/vault/unlock',{password:p},function(d){if(d.ok){toast(T('v2.vault_unlock_ok',{n:d.count}));loadVault()}else toast(d.error||T('web.err_fail'))});
};
document.getElementById('vlock').onclick=function(){
  post('/api/vault/lock',{},function(d){if(d.ok){toast(T('v2.vault_lock_ok'));loadVault()}});
};
document.getElementById('vaddsel').onclick=function(){
  var paths=Array.from(SEL);
  if(!paths.length){toast(T('web.toast_no_sel'));return}
  post('/api/vault/add',{paths:paths},function(d){
    if(d.ok){toast(T('v2.vault_added_n',{n:d.n}));SEL.clear();loadVault();renderA()}
    else toast(d.error||T('web.err_fail'));
  });
};
document.getElementById('vlist').addEventListener('click',function(e){
  var items=(VAULT&&VAULT.items)||[];
  var o=e.target.getAttribute('data-vo'),x=e.target.getAttribute('data-ve'),dl=e.target.getAttribute('data-vd');
  if(o!==null&&o!==undefined){post('/api/vault/open',{id:items[+o].id},function(d){if(!d.ok)toast(d.error||T('web.err_open'))});return}
  if(x!==null&&x!==undefined){
    var dest=prompt(T('v2.vault_select_dest'),'');
    if(!dest)return;
    post('/api/vault/export',{id:items[+x].id,dest:dest},function(d){if(d.ok)toast(d.path);else toast(d.error||T('web.err_fail'))});
    return;
  }
  if(dl!==null&&dl!==undefined){
    var it=items[+dl];
    if(!confirm(T('v2.vault_delete_confirm',{name:it.name})))return;
    post('/api/vault/delete',{id:it.id},function(d){if(d.ok)loadVault();else toast(d.error||T('web.err_fail'))});
  }
});
// ---- v2.7 发票识别（金额提取） ----
var INVLIST=[];
function renderInvoices(){
  var tb=document.getElementById('invtb');
  document.getElementById('invempty').style.display=INVLIST.length?'none':'';
  document.getElementById('invcount').textContent=INVLIST.length?T('v2.inv_count',{n:INVLIST.length}):'';
  tb.innerHTML=INVLIST.map(function(x){
    var amt=(typeof x.amount==='number')?('¥'+x.amount.toFixed(2)):'';
    var conf=(x.confidence||0);
    var cc=conf>=80?'t-documents':(conf>=60?'t-images':'t-videos');
    var review=x.needs_review?' <span class="tag t-videos">'+esc(T('v2.inv_review'))+'</span>':'';
    return '<tr><td class="name" title="'+esc(x.path)+'">'+esc(x.name)+'</td>'+
      '<td class="num">'+esc(amt)+'</td>'+
      '<td>'+esc(x.date||'')+'</td><td>'+esc(x.number||'')+'</td>'+
      '<td title="'+esc(x.seller||'')+'">'+esc(x.seller||'')+'</td>'+
      '<td>'+esc(x.type||'')+'</td>'+
      '<td><span class="tag '+cc+'">'+conf+'</span>'+review+'</td>'+
      '<td>'+esc(x.suggest_dir||'')+'</td>'+
      '<td class="act"><button data-il="'+esc(x.path)+'">'+esc(T('v2.inv_located'))+'</button></td></tr>';
  }).join('');
}
function loadInvoices(){api('/api/invoice/list',function(d){INVLIST=d.items||[];renderInvoices()})}
document.getElementById('invscan').onclick=function(){
  var b=this;b.disabled=true;b.textContent=T('v2.inv_scanning');
  function done(){b.disabled=false;b.textContent=T('v2.inv_scan')}
  post('/api/invoice/scan',{},function(d){
    done();
    if(!d.ok){toast(d.error||T('web.err_request'));return}
    INVLIST=d.items||[];renderInvoices();
    toast(d.truncated?T('v2.inv_scanned_trunc',{n:d.scanned,t:d.total,m:d.found}):T('v2.inv_scanned',{n:d.scanned,m:d.found}));
    track('invoice_scan',{n:d.found});
  },done);
};
document.getElementById('invreport').onclick=function(){window.location.href='/api/invoice/report'};
document.getElementById('invclear').onclick=function(){
  if(!confirm(T('v2.inv_clear_confirm')))return;
  post('/api/invoice/clear',{},function(d){if(d.ok){INVLIST=[];renderInvoices()}});
};
document.getElementById('invtb').onclick=function(e){
  var l=e.target.closest('[data-il]');
  if(l)post('/api/reveal',{path:l.dataset.il},function(z){if(!z.ok)toast(z.error||T('web.err_locate'))});
};
applyI18n();
loadA();
loadSources();
loadSenders();
loadTags();
loadIndexStatus();
loadBackup();
loadShareHist();
loadRules();
loadVault();
loadInvoices();
document.getElementById('bakdest').textContent=BACKUPROOT;
// 支持 #a~#h 直接打开对应标签页
(function(){var h=location.hash.replace('#','');if(h){var t=document.querySelector('.tab[data-t='+h+']');if(t)t.click()}})();
</script></body></html>"""


# 后端消息文案（不进共享语言包，避免改动 i18n.py）
def _msg(key, **kw):
    table = {
        "web.err_no_source": "未找到微信源目录，请在扫描范围里手动添加",
        "web.scan_cancelled": "扫描已取消",
        "web.scan_done_short": "扫描完成，发现 {n} 个未归档文件",
    }
    s = table.get(key, key)
    for k, v in kw.items():
        s = s.replace("{" + k + "}", str(v))
    return s


# v2 新增文案：与 i18n.STRINGS 结构一致，合并后一起注入前端，避免改动共享语言包。
V2_STRINGS = {
    "v2.tab_clean": {"zh": "空间分析", "en": "Storage analysis"},
    "v2.tab_trash": {"zh": "回收站", "en": "Recycle bin"},
    "v2.tab_content": {"zh": "内容检索", "en": "Content search"},
    "v2.scan_cfg": {"zh": "扫描范围", "en": "Scan scope"},
    "v2.account": {"zh": "账号", "en": "Account"},
    "v2.all_accounts": {"zh": "全部账号", "en": "All accounts"},
    "v2.type": {"zh": "类型", "en": "Type"},
    "v2.all_types": {"zh": "全部类型", "en": "All types"},
    "v2.month_range": {"zh": "月份范围", "en": "Month range"},
    "v2.month_all": {"zh": "全部月份", "en": "All months"},
    "v2.month_this": {"zh": "本月", "en": "This month"},
    "v2.month_last": {"zh": "上月", "en": "Last month"},
    "v2.month_recent3": {"zh": "最近3个月", "en": "Last 3 months"},
    "v2.month_this_year": {"zh": "今年", "en": "This year"},
    "v2.month_last_year": {"zh": "去年", "en": "Last year"},
    "v2.month_custom": {"zh": "自定义月份范围", "en": "Custom month range"},
    "v2.month_from": {"zh": "从", "en": "From"},
    "v2.month_to": {"zh": "到", "en": "To"},
    "v2.month_any": {"zh": "不限", "en": "Any"},
    "v2.month_apply": {"zh": "应用", "en": "Apply"},
    "v2.month_invalid": {"zh": "起始月份不能晚于结束月份", "en": "Start month cannot be after end month"},
    "v2.month_need_year": {"zh": "请先选择年份", "en": "Please select a year first"},
    "v2.size_min": {"zh": "文件大小下限（MB）", "en": "Min file size (MB)"},
    "v2.size_max": {"zh": "文件大小上限（MB）", "en": "Max file size (MB)"},
    "v2.size_min_ph": {"zh": "≥ MB", "en": "≥ MB"},
    "v2.size_max_ph": {"zh": "≤ MB", "en": "≤ MB"},
    "v2.source_dirs": {"zh": "源目录", "en": "Source folders"},
    "v2.add_source": {"zh": "添加目录", "en": "Add folder"},
    "v2.remove_source": {"zh": "移除", "en": "Remove"},
    "v2.no_source_hint": {"zh": "未探测到微信目录，请在下方手动添加源目录后扫描", "en": "No WeChat folder detected. Add a source folder below, then scan."},
    "v2.goto_add_source": {"zh": "去添加目录", "en": "Add a folder"},
    "v2.scan_start": {"zh": "开始扫描", "en": "Start scan"},
    "v2.scan_pause": {"zh": "暂停", "en": "Pause"},
    "v2.scan_resume": {"zh": "继续", "en": "Resume"},
    "v2.scan_cancel": {"zh": "取消", "en": "Cancel"},
    "v2.scan_running": {"zh": "扫描中", "en": "Scanning"},
    "v2.phase_collect": {"zh": "收集文件", "en": "Collecting files"},
    "v2.phase_hash": {"zh": "比对哈希", "en": "Comparing hashes"},
    "v2.phase_done": {"zh": "扫描完成", "en": "Scan complete"},
    "v2.phase_cancelled": {"zh": "已取消", "en": "Cancelled"},
    "v2.phase_error": {"zh": "出错", "en": "Error"},
    "v2.progress": {"zh": "进度", "en": "Progress"},
    "v2.local_exists": {"zh": "本地已归档", "en": "Archived locally"},
    "v2.local_new": {"zh": "未归档", "en": "Not archived"},
    "v2.local_status": {"zh": "本地状态", "en": "Local status"},
    "v2.sender": {"zh": "发送人 / 群名", "en": "Sender / Group"},
    "v2.all_senders": {"zh": "全部发送人", "en": "All senders"},
    "v2.sender_filter": {"zh": "按发送人 / 群名筛选", "en": "Filter by sender / group"},
    "v2.sender_ph": {"zh": "输入发送人或群名", "en": "Sender or group name"},
    "v2.sender_save": {"zh": "保存", "en": "Save"},
    "v2.sender_saved": {"zh": "发送人已保存", "en": "Sender saved"},
    "v2.sender_hint": {"zh": "点击发送人单元格可标注；留空保存则恢复文件名推断值", "en": "Click the sender cell to label; save empty to restore filename inference"},
    "v2.collapse_panel": {"zh": "折叠统计区", "en": "Collapse stats panel"},
    "v2.expand_panel": {"zh": "展开统计区", "en": "Expand stats panel"},
    "v2.src_present": {"zh": "源文件在", "en": "Source present"},
    "v2.src_missing": {"zh": "源文件已失效", "en": "Source missing"},
    "v2.detail": {"zh": "详情", "en": "Details"},
    "v2.preview": {"zh": "预览", "en": "Preview"},
    "v2.preview_none": {"zh": "此类型不支持内嵌预览，点「打开」用系统程序查看", "en": "No inline preview for this type. Use Open."},
    "v2.path": {"zh": "路径", "en": "Path"},
    "v2.size": {"zh": "大小", "en": "Size"},
    "v2.mtime": {"zh": "修改时间", "en": "Modified"},
    "v2.star": {"zh": "星标", "en": "Star"},
    "v2.unstar": {"zh": "取消星标", "en": "Unstar"},
    "v2.filter_size": {"zh": "大小筛选", "en": "Size filter"},
    "v2.filter_month": {"zh": "月份筛选", "en": "Month filter"},
    "v2.clear_filter": {"zh": "清除筛选", "en": "Clear filters"},
    "v2.dash_total": {"zh": "归档占用", "en": "Archived"},
    "v2.dash_types": {"zh": "刷新统计", "en": "Refresh stats"},
    "v2.src_scope": {"zh": "微信源目录（只读）", "en": "WeChat source folders (read-only)"},
    "v2.src_big": {"zh": "源文件大文件 Top 40", "en": "Largest source files Top 40"},
    "v2.src_safe": {"zh": "源目录缓存 / 临时文件", "en": "Source cache / temp files"},
    "v2.src_readonly": {"zh": "源目录仅做占用展示，不在 App 内删除微信源文件。", "en": "Source folders are display-only; WeChat source files are never deleted in this app."},
    "v2.src_total": {"zh": "微信源目录", "en": "WeChat source"},
    "v2.src_accounts": {"zh": "账号", "en": "Accounts"},
    "v2.dash_scope": {"zh": "归档目录（可清理）", "en": "Archive folders (cleanable)"},
    "v2.clean_level": {"zh": "清理分级", "en": "Clean level"},
    "v2.lv_safe": {"zh": "可安全清理", "en": "Safe to clean"},
    "v2.lv_risk": {"zh": "谨慎", "en": "Caution"},
    "v2.lv_normal": {"zh": "普通", "en": "Normal"},
    "v2.dash_big": {"zh": "大文件 Top 40", "en": "Largest files Top 40"},
    "v2.dash_risk": {"zh": "缓存 / 风险文件", "en": "Cache / risky files"},
    "v2.dash_dups": {"zh": "重复文件（哈希）", "en": "Duplicate files (hash)"},
    "v2.dash_dup_waste": {"zh": "去重可释放", "en": "Reclaimable by dedup"},
    "v2.clean_selected": {"zh": "移入回收站", "en": "Move to recycle bin"},
    "v2.clean_dups": {"zh": "清理重复项（保留每组第一个）", "en": "Clean duplicates (keep first per group)"},
    "v2.risk_title": {"zh": "清理风险提示", "en": "Cleanup risk warning"},
    "v2.risk_body": {"zh": "本次仅删除已归档的副本文件，不会改动微信源目录，聊天记录不受影响。移入回收站的文件可在「回收站」随时恢复。是否继续？", "en": "This only removes archived copies. Your WeChat source files and chat history are untouched. Items can be restored from the Recycle Bin. Continue?"},
    "v2.trash_empty": {"zh": "回收站为空", "en": "Recycle bin is empty"},
    "v2.trash_from": {"zh": "原位置", "en": "Original location"},
    "v2.trash_reload": {"zh": "刷新列表", "en": "Refresh list"},
    "v2.trash_restore": {"zh": "恢复选中", "en": "Restore selected"},
    "v2.trash_purge": {"zh": "永久删除", "en": "Delete permanently"},
    "v2.confirm_purge": {"zh": "永久删除不可恢复，确定继续？", "en": "Permanent delete cannot be undone. Continue?"},
    "v2.reports": {"zh": "清理报告", "en": "Cleanup reports"},
    "v2.restore_ok": {"zh": "已恢复 {n} 个文件", "en": "Restored {n} files"},
    # v5: 星标 / 标签 / 另存 / 日志 / 埋点
    "v2.tags": {"zh": "标签", "en": "Tags"},
    "v2.tag_filter": {"zh": "按标签筛选", "en": "Filter by tag"},
    "v2.all_tags": {"zh": "全部标签", "en": "All tags"},
    "v2.only_star": {"zh": "★ 星标", "en": "★ Starred"},
    "v2.star_toggle": {"zh": "点击切换星标", "en": "Click to toggle star"},
    "v2.tag_hint": {"zh": "点击标注标签（逗号分隔）", "en": "Click to label tags (comma-separated)"},
    "v2.tags_hint": {"zh": "多个标签用逗号分隔，最多 8 个", "en": "Separate multiple tags with commas, up to 8"},
    "v2.tags_ph": {"zh": "如：重要, 合同, 待处理", "en": "e.g. Important, Contract, To-do"},
    "v2.tags_save": {"zh": "保存标签", "en": "Save tags"},
    "v2.tags_saved": {"zh": "标签已保存", "en": "Tags saved"},
    "v2.export": {"zh": "另存", "en": "Save as"},
    "v2.export_hint": {"zh": "复制到指定目录并自定义命名，不影响源文件。", "en": "Copy to a folder with a custom name; source files are untouched."},
    "v2.export_btn": {"zh": "另存到本地", "en": "Save to folder"},
    "v2.export_title": {"zh": "另存到本地", "en": "Save a copy locally"},
    "v2.export_dest": {"zh": "目标目录", "en": "Destination folder"},
    "v2.export_dest_ph": {"zh": "留空则使用归类目录", "en": "Leave empty to use the archive folder"},
    "v2.export_tpl": {"zh": "命名模板", "en": "Naming template"},
    "v2.export_pv_ph": {"zh": "预览文件名", "en": "File name preview"},
    "v2.export_preview": {"zh": "将另存为：", "en": "Will be saved as:"},
    "v2.export_done": {"zh": "已另存 {n} 个文件", "en": "Saved {n} file(s)"},
    "v2.tpl_ds": {"zh": "日期-发送人-原名", "en": "Date-Sender-Original"},
    "v2.tpl_d": {"zh": "日期-原名", "en": "Date-Original"},
    "v2.tpl_s": {"zh": "发送人-原名", "en": "Sender-Original"},
    "v2.tpl_o": {"zh": "原名", "en": "Original name"},
    "v2.op_log": {"zh": "操作日志（本地）", "en": "Operation log (local)"},
    "v2.log_filter": {"zh": "按操作类型筛选", "en": "Filter by action"},
    "v2.log_all": {"zh": "全部操作", "en": "All actions"},
    "v2.act_trash": {"zh": "移入回收站", "en": "Moved to trash"},
    "v2.act_restore": {"zh": "恢复", "en": "Restored"},
    "v2.act_purge": {"zh": "永久删除", "en": "Permanently deleted"},
    "v2.act_apply": {"zh": "归类", "en": "Archived"},
    "v2.act_export": {"zh": "另存导出", "en": "Exported copy"},
    "v2.act_other": {"zh": "操作", "en": "Action"},
    "v2.stats_title": {"zh": "使用统计（本地）", "en": "Usage stats (local)"},
    "v2.stats_hint": {"zh": "仅在本机记录操作次数，不上传任何数据。", "en": "Operation counts are stored locally only; nothing is uploaded."},
    "v2.ev_scan": {"zh": "扫描次数", "en": "Scans"},
    "v2.ev_export": {"zh": "另存次数", "en": "Exports"},
    "v2.ev_apply": {"zh": "归类次数", "en": "Archives"},
    "v2.ev_trash": {"zh": "清理次数", "en": "Cleanups"},
    "v2.ev_restore": {"zh": "恢复次数", "en": "Restores"},
    "v2.ev_purge": {"zh": "永久删除次数", "en": "Purges"},
    "v2.ev_search": {"zh": "搜索次数", "en": "Searches"},
    "v2.ev_star": {"zh": "星标操作", "en": "Star actions"},
    "v2.ev_tag": {"zh": "标签操作", "en": "Tag actions"},
    # v6: P2 内容检索 / OCR
    "v2.content_scope": {"zh": "索引范围", "en": "Index scope"},
    "v2.content_inc_src": {"zh": "包含微信源目录（只读）", "en": "Include WeChat source folders (read-only)"},
    "v2.index_build": {"zh": "建立 / 更新索引", "en": "Build / update index"},
    "v2.index_hint": {"zh": "已索引 {indexed} 个文件 · OCR 引擎：{engine}（图片无结果时可安装 Tesseract OCR）", "en": "{indexed} files indexed · OCR engine: {engine} (install Tesseract OCR if image search finds nothing)"},
    "v2.ocr_fail_hint": {"zh": "{n} 张图片未识别出文字", "en": "No text recognized in {n} image(s)"},
    "v2.index_started": {"zh": "已开始在后台建立索引", "en": "Indexing started in background"},
    "v2.index_running": {"zh": "索引任务正在进行", "en": "An index task is already running"},
    "v2.index_done": {"zh": "内容索引已更新", "en": "Content index updated"},
    "v2.content_search_ph": {"zh": "搜索文件内容 / 图片文字（空格分隔多关键词）", "en": "Search file content / image text (space-separated keywords)"},
    "v2.content_search": {"zh": "搜索内容", "en": "Search content"},
    "v2.content_match": {"zh": "匹配片段", "en": "Matched snippet"},
    "v2.content_source": {"zh": "来源", "en": "Source"},
    "v2.content_empty": {"zh": "尚未建立索引，或没有匹配结果", "en": "No index yet, or no matching results"},
    "v2.content_count": {"zh": "找到 {n} 个结果", "en": "{n} result(s) found"},
    "v2.open_one": {"zh": "打开", "en": "Open"},
    "v2.locate": {"zh": "定位", "en": "Locate"},
    "v2.src_text": {"zh": "文本", "en": "Text"},
    "v2.src_ooxml": {"zh": "Office", "en": "Office"},
    "v2.src_pdf": {"zh": "PDF", "en": "PDF"},
    "v2.src_ocr": {"zh": "OCR", "en": "OCR"},
    "v2.src_svg": {"zh": "SVG", "en": "SVG"},
    "v2.tab_backup": {"zh": "备份", "en": "Backup"},
    "v2.backup_sel": {"zh": "备份选中", "en": "Backup selected"},
    "v2.backup_intro": {"zh": "从「已整理文件」勾选文件后点「备份选中」，或在此按分类快速备份。备份只复制副本，不改动源文件。", "en": "Select files in the Organized tab and click Backup selected, or back up by category here. Backup only copies files; source files are untouched."},
    "v2.backup_dest": {"zh": "备份位置", "en": "Backup location"},
    "v2.backup_dest_ph": {"zh": "留空使用默认备份目录", "en": "Leave empty to use the default folder"},
    "v2.backup_quickcat": {"zh": "按分类备份", "en": "Backup by category"},
    "v2.backup_go": {"zh": "备份该类", "en": "Backup category"},
    "v2.backup_start": {"zh": "开始备份", "en": "Start backup"},
    "v2.backup_history": {"zh": "备份记录", "en": "Backup history"},
    "v2.backup_reload": {"zh": "刷新列表", "en": "Refresh list"},
    "v2.backup_time": {"zh": "备份时间", "en": "Backup time"},
    "v2.backup_files": {"zh": "文件", "en": "Files"},
    "v2.backup_tpl": {"zh": "命名模板", "en": "Name template"},
    "v2.backup_empty": {"zh": "暂无备份记录", "en": "No backups yet"},
    "v2.backup_title": {"zh": "备份选中文件", "en": "Backup selected files"},
    "v2.backup_hint": {"zh": "将复制 {n} 个文件到备份目录，可自定义位置与命名。", "en": "Will copy {n} file(s) to the backup folder. You can change the location and naming."},
    "v2.backup_pv": {"zh": "将复制 {n} 个文件", "en": "Will copy {n} file(s)"},
    "v2.backup_keeprel": {"zh": "保留归档分类子目录", "en": "Keep archive category subfolders"},
    "v2.backup_fcount": {"zh": "{n} 个文件", "en": "{n} file(s)"},
    "v2.backup_partial": {"zh": "{n} 项失败", "en": "{n} failed"},
    "v2.backup_count": {"zh": "共 {n} 次备份", "en": "{n} backup(s) total"},
    "v2.backup_detail": {"zh": "详情", "en": "Details"},
    "v2.backup_restore": {"zh": "恢复", "en": "Restore"},
    "v2.backup_delete": {"zh": "删除", "en": "Delete"},
    "v2.backup_restore_confirm": {"zh": "恢复到原位置？同名文件会另存为「(1)」，不会覆盖现有文件。", "en": "Restore to the original location? Existing files will not be overwritten; a \"(1)\" copy will be created."},
    "v2.backup_delete_confirm": {"zh": "删除这份备份？备份目录会移入系统回收站。", "en": "Delete this backup? The folder will be moved to the system Recycle Bin."},
    "v2.backup_restored": {"zh": "已恢复 {n} 个文件", "en": "Restored {n} file(s)"},
    "v2.backup_done": {"zh": "已备份 {n} 个文件", "en": "Backed up {n} file(s)"},
    "v2.backup_deleted": {"zh": "备份已移入回收站", "en": "Backup moved to Recycle Bin"},
    "v2.share_sel": {"zh": "打包分享", "en": "Share as ZIP"},
    "v2.share_quickcat": {"zh": "按分类打包", "en": "Share by category"},
    "v2.share_go": {"zh": "打包该类", "en": "Share category"},
    "v2.share_cat_hint": {"zh": "使用上方选中的分类，打成单个 ZIP 便于发送", "en": "Uses the category selected above and packs it into one ZIP for sharing"},
    "v2.share_title": {"zh": "打包分享", "en": "Pack files into a ZIP"},
    "v2.share_hint": {"zh": "将把 {n} 个已整理文件打成一个 ZIP，便于发送。只读取归档副本，不改动源文件。", "en": "Will pack {n} organized file(s) into one ZIP for sharing. Only archive copies are read; source files are untouched."},
    "v2.share_dest": {"zh": "保存位置", "en": "Save location"},
    "v2.share_dest_ph": {"zh": "留空使用默认目录（用户主目录下 .wechat_file_organizer/shares）", "en": "Leave empty for the default folder (~/.wechat_file_organizer/shares)"},
    "v2.share_name": {"zh": "压缩包文件名", "en": "ZIP file name"},
    "v2.share_name_ph": {"zh": "留空自动生成", "en": "Leave empty to auto-generate"},
    "v2.share_pwd": {"zh": "解压密码（可选）", "en": "Password (optional)"},
    "v2.share_pwd_ph": {"zh": "留空不加密，至少 6 位", "en": "Leave empty for no encryption (min 6 chars)"},
    "v2.share_pwd2": {"zh": "确认密码", "en": "Confirm password"},
    "v2.share_pwd2_ph": {"zh": "再输入一次密码", "en": "Re-enter the password"},
    "v2.share_pwd_mismatch": {"zh": "两次输入的密码不一致", "en": "Passwords do not match"},
    "v2.share_pwd_weak": {"zh": "密码至少 6 个字符", "en": "Password must be at least 6 characters"},
    "v2.share_working": {"zh": "正在打包…", "en": "Packing…"},
    "v2.share_truncated": {"zh": "已选 {total} 个，单次最多打包 500 个，将只打包前 {n} 个。", "en": "{total} selected; a single ZIP holds at most 500 files, so only the first {n} will be packed."},
    "v2.share_open_dir": {"zh": "打开分享目录", "en": "Open share folder"},
    "v2.share_history": {"zh": "分享记录", "en": "Share history"},
    "v2.share_history_empty": {"zh": "暂无分享包，打包后会显示在这里", "en": "No share ZIPs yet; created ZIPs will appear here"},
    "v2.share_reload": {"zh": "刷新列表", "en": "Refresh list"},
    "v2.share_col_time": {"zh": "打包时间", "en": "Created"},
    "v2.share_col_files": {"zh": "文件数", "en": "Files"},
    "v2.share_col_enc": {"zh": "加密", "en": "Encrypted"},
    "v2.share_enc_yes": {"zh": "AES 加密", "en": "AES encrypted"},
    "v2.share_enc_no": {"zh": "未加密", "en": "Not encrypted"},
    "v2.share_locate": {"zh": "打开所在文件夹", "en": "Show in folder"},
    "v2.share_delete": {"zh": "删除", "en": "Delete"},
    "v2.share_delete_confirm": {"zh": "删除分享包「{name}」？将移入回收站。", "en": "Delete share ZIP \"{name}\"? It will be moved to the Recycle Bin."},
    "v2.share_deleted": {"zh": "分享包已移入回收站", "en": "Share ZIP moved to the Recycle Bin"},
    "v2.share_count": {"zh": "共 {n} 个分享包", "en": "{n} share ZIP(s)"},
    "v2.share_bad_path": {"zh": "只能删除分享目录或分享历史中的 ZIP 文件", "en": "Only ZIP files in the share folder or share history can be deleted"},
    "v2.share_no_valid": {"zh": "没有可打包的已整理文件", "en": "No organized files available to pack"},
    "v2.share_err_read": {"zh": "读取文件信息失败", "en": "Failed to read file information"},
    "v2.share_pwd_tip": {"zh": "AES 加密包；密码不会保存，请务必牢记，收件人需用 7-Zip / WinRAR 等支持 AES 的工具解压。加密组件缺失时会直接报错，不会生成无密码包。", "en": "AES-encrypted ZIP; the password is not stored, so keep it safe. Recipients need an AES-capable tool such as 7-Zip or WinRAR. If the encryption component is missing, creation fails and never falls back to an unencrypted ZIP."},
    "v2.share_pv": {"zh": "将打包 {n} 个文件", "en": "Will pack {n} file(s)"},
    "v2.share_start": {"zh": "开始打包", "en": "Create ZIP"},
    "v2.share_done": {"zh": "已打包 {n} 个文件", "en": "Packed {n} file(s)"},
    "v2.share_nopwd": {"zh": "未安装加密组件，无法生成加密包，请先安装 pyzipper", "en": "pyzipper is not installed; encrypted ZIP cannot be created"},
    "v2.share_locate_q": {"zh": "打包完成，是否打开所在文件夹？", "en": "ZIP created. Open its folder?"},
    "v2.share_empty_cat": {"zh": "该分类没有可打包的已整理文件", "en": "No organized files in this category to pack"},
    "v2.tab_rules": {"zh": "归档规则", "en": "Rules"},
    "v2.rule_intro": {"zh": "按发送人 / 群名、文件类型、时间条件把微信接收文件归档到指定子目录；只复制副本，不改动源文件。勾选「扫描后自动执行」的规则会在扫描完成后自动运行。", "en": "Archive received WeChat files into subfolders by sender/group, file type and date. Only copies are made; source files stay untouched. Rules marked Auto run after each scan."},
    "v2.rule_dest": {"zh": "归档位置", "en": "Archive location"},
    "v2.rule_new": {"zh": "新建规则", "en": "New rule"},
    "v2.rule_edit": {"zh": "编辑规则", "en": "Edit rule"},
    "v2.rule_apply_all": {"zh": "执行全部启用规则", "en": "Run all enabled rules"},
    "v2.rule_reload": {"zh": "刷新", "en": "Refresh"},
    "v2.rule_name": {"zh": "规则名称", "en": "Rule name"},
    "v2.rule_cond": {"zh": "条件", "en": "Conditions"},
    "v2.rule_cond_any": {"zh": "全部文件", "en": "All files"},
    "v2.rule_target": {"zh": "目标子目录", "en": "Target subfolder"},
    "v2.rule_auto": {"zh": "扫描后自动", "en": "Auto after scan"},
    "v2.rule_auto_hint": {"zh": "扫描后自动执行", "en": "Run automatically after scan"},
    "v2.rule_on": {"zh": "已启用", "en": "Enabled"},
    "v2.rule_off": {"zh": "已停用", "en": "Disabled"},
    "v2.rule_yes": {"zh": "是", "en": "Yes"},
    "v2.rule_no": {"zh": "否", "en": "No"},
    "v2.rule_root": {"zh": "归档根目录", "en": "Archive root"},
    "v2.rule_empty": {"zh": "暂无规则，点「新建规则」开始配置", "en": "No rules yet. Click New rule to create one."},
    "v2.rule_count": {"zh": "共 {n} 条规则", "en": "{n} rule(s) total"},
    "v2.rule_sender": {"zh": "发送人 / 群名（包含）", "en": "Sender / group (contains)"},
    "v2.rule_sender_ph": {"zh": "如：张三 或 家长群", "en": "e.g. Zhang San or Parents group"},
    "v2.rule_kw": {"zh": "文件名关键词", "en": "Filename keyword"},
    "v2.rule_kw_ph": {"zh": "留空不限", "en": "Blank = no limit"},
    "v2.rule_cats": {"zh": "文件类型", "en": "File types"},
    "v2.rule_month_from": {"zh": "起始月份", "en": "Month from"},
    "v2.rule_month_to": {"zh": "结束月份", "en": "Month to"},
    "v2.rule_days": {"zh": "最近 N 天", "en": "Last N days"},
    "v2.rule_sub": {"zh": "目标子目录（相对归档目录）", "en": "Target subfolder (relative to archive root)"},
    "v2.rule_sub_ph": {"zh": "如：张三/合同", "en": "e.g. Zhang San/Contracts"},
    "v2.rule_tag": {"zh": "命中后加标签", "en": "Tag matched files"},
    "v2.rule_tag_ph": {"zh": "留空不加", "en": "Blank = no tag"},
    "v2.rule_enabled": {"zh": "启用此规则", "en": "Enable this rule"},
    "v2.rule_save": {"zh": "保存规则", "en": "Save rule"},
    "v2.rule_saved": {"zh": "规则已保存", "en": "Rule saved"},
    "v2.rule_preview": {"zh": "预览命中", "en": "Preview matches"},
    "v2.rule_no_match": {"zh": "没有匹配的文件", "en": "No matching files"},
    "v2.rule_truncated": {"zh": "仅显示前 200 条匹配", "en": "Showing first 200 matches only"},
    "v2.rule_run": {"zh": "执行", "en": "Run"},
    "v2.rule_apply_sel": {"zh": "执行此规则", "en": "Run this rule"},
    "v2.rule_done": {"zh": "已归档 {n} 个文件，跳过 {skip} 个已存在", "en": "Archived {n} file(s), skipped {skip} duplicate(s)"},
    "v2.rule_partial": {"zh": "已归档 {n} 个文件，{f} 个失败", "en": "Archived {n} file(s), {f} failed"},
    "v2.rule_delete_confirm": {"zh": "删除这条规则？已归档的文件不受影响。", "en": "Delete this rule? Already archived files are not affected."},
    "v2.rule_deleted": {"zh": "规则已删除", "en": "Rule deleted"},
    # ---- v2.6 加密保险箱 ----
    "v2.tab_vault": {"zh": "加密保险箱", "en": "Secure Vault"},
    "v2.vault_intro": {"zh": "用密码把敏感文件加密存到本地保险箱。密码不落盘，密钥仅驻留内存；锁定后磁盘上无明文文件名。只处理归档副本，不改动源文件。", "en": "Encrypt sensitive files into a local vault with a password. The password is never stored and the key lives only in memory; when locked, no plaintext filenames remain on disk. Only archive copies are used; source files are untouched."},
    "v2.vault_status": {"zh": "状态", "en": "Status"},
    "v2.vault_uninitialized": {"zh": "未创建 · 请设置密码", "en": "Not created · set a password"},
    "v2.vault_locked": {"zh": "已锁定", "en": "Locked"},
    "v2.vault_unlocked": {"zh": "已解锁", "en": "Unlocked"},
    "v2.vault_count": {"zh": "共 {n} 个文件", "en": "{n} file(s)"},
    "v2.vault_pwd": {"zh": "密码", "en": "Password"},
    "v2.vault_pwd_ph": {"zh": "至少 6 个字符", "en": "At least 6 characters"},
    "v2.vault_init": {"zh": "创建保险箱", "en": "Create vault"},
    "v2.vault_unlock": {"zh": "解锁", "en": "Unlock"},
    "v2.vault_lock": {"zh": "锁定", "en": "Lock"},
    "v2.vault_add": {"zh": "从已整理文件勾选后加入保险箱（在「已整理文件」页选择）", "en": "Select files on the Organized tab, then add them to the vault"},
    "v2.vault_add_sel": {"zh": "加入选中文件", "en": "Add selected files"},
    "v2.vault_only_archive": {"zh": "只能把归档目录内的文件加入保险箱，源目录文件不可加密", "en": "Only files inside the archive folder can be added; source files cannot be encrypted"},
    "v2.vault_empty": {"zh": "保险箱为空，或尚未解锁", "en": "Vault is empty or still locked"},
    "v2.vault_open": {"zh": "打开", "en": "Open"},
    "v2.vault_export": {"zh": "导出到…", "en": "Export to…"},
    "v2.vault_delete": {"zh": "删除", "en": "Delete"},
    "v2.vault_added": {"zh": "加入时间", "en": "Added"},
    "v2.vault_init_ok": {"zh": "保险箱已创建并解锁", "en": "Vault created and unlocked"},
    "v2.vault_unlock_ok": {"zh": "已解锁，共 {n} 个文件", "en": "Unlocked, {n} file(s)"},
    "v2.vault_lock_ok": {"zh": "已锁定，密钥已从内存清除", "en": "Locked, key cleared from memory"},
    "v2.vault_added_n": {"zh": "已加密加入 {n} 个文件", "en": "Encrypted and added {n} file(s)"},
    "v2.vault_delete_confirm": {"zh": "从保险箱永久删除「{name}」？此操作不可恢复。", "en": "Permanently delete \"{name}\" from the vault? This cannot be undone."},
    "v2.vault_select_dest": {"zh": "请选择导出目录（保险箱不会自动创建目录）", "en": "Choose an export folder (the vault will not create one)"},
    "v2.vault_weak": {"zh": "密码至少 6 个字符", "en": "Password must be at least 6 characters"},
    "v2.vault_pwd2_ph": {"zh": "再次输入密码确认", "en": "Confirm password"},
    "v2.vault_pwd_mismatch": {"zh": "两次输入的密码不一致", "en": "The two passwords do not match"},
    "v2.vault_init_warn": {"zh": "密码不会保存，忘记后无法恢复；创建时需输入两次确认。", "en": "The password is never stored and cannot be recovered if forgotten; enter it twice when creating the vault."},
    # v2.7 发票识别
    "v2.inv_title": {"zh": "发票识别（金额提取）", "en": "Invoice recognition (amount extraction)"},
    "v2.inv_hint": {"zh": "扫描归档副本，自动识别发票并提取金额、日期、发票号与购销方；只读副本不动源文件。低置信度请人工核对。", "en": "Scan archived copies to detect invoices and extract amount, date, number and parties. Read-only; review low-confidence results."},
    "v2.inv_scan": {"zh": "扫描发票", "en": "Scan invoices"},
    "v2.inv_report": {"zh": "导出 CSV", "en": "Export CSV"},
    "v2.inv_clear": {"zh": "清空结果", "en": "Clear results"},
    "v2.inv_amount": {"zh": "金额", "en": "Amount"},
    "v2.inv_date": {"zh": "开票日期", "en": "Date"},
    "v2.inv_number": {"zh": "发票号码", "en": "Invoice no."},
    "v2.inv_seller": {"zh": "销售方", "en": "Seller"},
    "v2.inv_type": {"zh": "类型", "en": "Type"},
    "v2.inv_conf": {"zh": "置信度", "en": "Confidence"},
    "v2.inv_suggest": {"zh": "建议归档", "en": "Suggested folder"},
    "v2.inv_empty": {"zh": "尚无识别结果，点「扫描发票」开始", "en": "No results yet. Click Scan invoices to start."},
    "v2.inv_count": {"zh": "共 {n} 张发票", "en": "{n} invoice(s)"},
    "v2.inv_review": {"zh": "需核对", "en": "Review"},
    "v2.inv_located": {"zh": "定位", "en": "Locate"},
    "v2.inv_scanning": {"zh": "正在扫描…", "en": "Scanning…"},
    "v2.inv_scanned": {"zh": "已扫描 {n} 个文件，识别 {m} 张发票", "en": "Scanned {n} files, found {m} invoices"},
    "v2.inv_scanned_trunc": {"zh": "共 {t} 个文件，本次仅扫描前 {n} 个，识别 {m} 张发票", "en": "Scanned the first {n} of {t} files, found {m} invoices"},
    "v2.inv_clear_confirm": {"zh": "清空全部发票识别结果？", "en": "Clear all invoice recognition results?"},
}


def _v2t(key, **kwargs):
    """后端取 V2_STRINGS 文案（与前端 T() 同源），支持 {name} 占位符。"""
    entry = V2_STRINGS.get(key) or {}
    text = entry.get(i18n.get_lang()) or entry.get("zh") or key
    for k, v in (kwargs or {}).items():
        text = text.replace("{%s}" % k, str(v))
    return text


def _i18n_script():
    """注入前端扁平词典 {lang: {key: text}}，并转义 < 防止提前闭合 script。"""
    merged = dict(i18n.STRINGS)
    merged.update(V2_STRINGS)
    payload = {
        code: {key: (entry.get(code) or entry.get("zh") or key)
               for key, entry in merged.items()}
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
        # 页面内容只允许同源资源与内联样式/脚本，禁止被嵌入
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; script-src 'self' 'unsafe-inline'; "
                         "style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; "
                         "media-src 'self' blob:; connect-src 'self'; "
                         "frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(data)

    def send_plain(self, status, text):
        data = text.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _session_ok(self):
        """Cookie 中的会话令牌是否匹配（常量时间比较）。"""
        got = _cookie_token(self.headers.get("Cookie"))
        return bool(got) and hmac.compare_digest(got, ACCESS_TOKEN)

    def _access_ok(self):
        """Cookie 或引导用 ?token= 是否匹配；健康检查端点不需要。"""
        if self._session_ok():
            return True
        qs = parse_qs(urlparse(self.path).query)
        supplied = (qs.get("token") or [""])[0]
        return bool(supplied) and hmac.compare_digest(supplied, ACCESS_TOKEN)

    def guard(self, need_token=False):
        """访问与同源防护：仅回环 Host、同源 Origin、有效会话令牌，写操作另需 CSRF 令牌。"""
        host = (self.headers.get("Host") or "").strip().lower()
        if host.startswith("["):
            host = host.split("]")[0] + "]"
        elif host.count(":") == 1:
            host = host.rsplit(":", 1)[0]
        if host not in LOCAL_HOSTS:
            self.send_plain(403, "forbidden host")
            return False
        origin = (self.headers.get("Origin") or "").strip()
        if origin:
            o = urlparse(origin)
            port = self.server.server_address[1] if self.server else PORT
            try:
                ok_origin = (o.scheme == "http"
                             and (o.hostname or "") in ("127.0.0.1", "localhost", "::1")
                             and o.port in (None, port))
            except ValueError:
                ok_origin = False
            if not ok_origin:
                self.send_plain(403, "forbidden origin")
                return False
        if urlparse(self.path).path == "/api/health":
            return True
        if not self._access_ok():
            self.send_plain(401, "access token required")
            return False
        if need_token:
            if "application/json" not in (self.headers.get("Content-Type") or "").lower():
                self.send_plain(415, "json body required")
                return False
            if self.headers.get("X-CSRF-Token") != CSRF_TOKEN:
                self.send_plain(403, "forbidden csrf token")
                return False
        return True

    def body(self):
        try:
            n = int(self.headers.get("Content-Length", 0))
            return json.loads(self.rfile.read(n) or b"{}")
        except Exception:
            return {}

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)
        supplied = (qs.get("token") or [""])[0]
        # 首次访问：?token=... → 写入 HttpOnly Cookie 并 302 去掉地址栏中的令牌
        if (supplied and not self._session_ok()
                and hmac.compare_digest(supplied, ACCESS_TOKEN)):
            if not self.guard():
                return
            loc = path
            rest = [(k, v) for k, vs in qs.items() if k != "token" for v in vs]
            if rest:
                loc += "?" + urlencode(rest)
            self.send_response(302)
            self.send_header("Set-Cookie",
                             "wfom_session=%s; HttpOnly; SameSite=Strict; Path=/" % ACCESS_TOKEN)
            self.send_header("Location", loc)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if not self.guard():
            return
        if path == "/api/health":
            return self.send_json({"ok": True, "service": "wechat-file-organizer"})
        if path == "/" or path == "/index.html":
            html = HTML.replace("__DESTJS__", json.dumps(dest_dir(), ensure_ascii=False))
            html = html.replace("__BACKUPROOTJS__", json.dumps(BACKUP_DIR, ensure_ascii=False))
            html = html.replace("__CSRFJS__", json.dumps(CSRF_TOKEN))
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
                                   "total_bytes": sum(f["size"] for f in fs),
                                   "source_dirs": CFG.get("source_dirs") or [],
                                   "detected_sources": detect_sources()})
        if path == "/api/scan/status":
            return self.send_json(scan_status())
        if path == "/api/index/status":
            return self.send_json(index_status())
        if path == "/api/content/search":
            qs = parse_qs(urlparse(self.path).query)
            q = qs.get("q", [""])[0]
            results = search_content(q)
            return self.send_json({"query": q, "results": results, "count": len(results)})
        if path == "/api/accounts":
            return self.send_json({"accounts": enumerate_accounts()})
        if path == "/api/senders":
            with SENDERS_LOCK:
                marks = dict(SENDERS)
            # 汇总：手动标注 + 所有文件（源+归档）的推断值，去重排序供筛选
            values = set(marks.values())
            for f in source_files(all_source_roots()) + dest_files():
                s = f.get("sender")
                if s:
                    values.add(s)
            return self.send_json({"marks": marks, "values": sorted(values)})
        if path == "/api/tags":
            with TAGS_LOCK:
                marks = {k: list(v) for k, v in TAGS.items()}
            return self.send_json({"marks": marks, "values": all_tag_values()})
        if path == "/api/stats":
            return self.send_json({"events": event_stats(), "reports": len(list_reports())})
        if path == "/api/dashboard":
            return self.send_json(dashboard_data())
        if path == "/api/trash/list":
            return self.send_json({"items": app_trash_list(),
                                   "reports": list_reports()})
        if path == "/api/backup/list":
            return self.send_json({"items": backup_list()})
        if path == "/api/share/list":
            return self.send_json(share_list())
        if path == "/api/vault/status":
            return self.send_json(_vault().status())
        if path == "/api/vault/list":
            return self.send_json(_vault().list())
        if path == "/api/invoice/list":
            return self.send_json({"items": load_invoices()})
        if path == "/api/invoice/report":
            data = invoice_report_csv().encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/csv; charset=utf-8")
            self.send_header("Content-Disposition",
                             "attachment; filename*=UTF-8''invoices.csv")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(data)
            return
        if path == "/api/rules/list":
            return self.send_json({"items": rules_list(), "dest": dest_dir()})
        if path == "/api/rules/preview":
            qs = parse_qs(urlparse(self.path).query)
            return self.send_json(rule_preview(qs.get("id", [""])[0]))
        if path == "/api/backup/detail":
            qs = parse_qs(urlparse(self.path).query)
            return self.send_json(backup_file_detail(qs.get("id", [""])[0]) or {})
        if path == "/api/preview":
            qs = parse_qs(urlparse(self.path).query)
            p = qs.get("path", [""])[0]
            if not is_safe_preview(p):
                return self.send_json({"error": "forbidden or missing"})
            return self.send_file(p)
        return self.send_json({"error": "not found"})

    def send_file(self, path, content_type=None):
        """内嵌预览：支持 Range 请求（视频拖动）。"""
        if not content_type:
            content_type = mimetypes.guess_type(path)[0] or "application/octet-stream"
        try:
            size = os.path.getsize(path)
            f = open(path, "rb")
        except Exception:
            return self.send_json({"error": "open failed"})
        start, end = 0, size - 1
        rng = self.headers.get("Range", "")
        status = 200
        if rng.startswith("bytes="):
            try:
                part = rng[6:].split("-")
                if part[0]:
                    start = int(part[0])
                if len(part) > 1 and part[1]:
                    end = min(int(part[1]), size - 1)
                status = 206
            except Exception:
                start, end, status = 0, size - 1, 200
        length = max(0, end - start + 1)
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(length))
        self.send_header("Accept-Ranges", "bytes")
        # 预览的是「微信收到的不可信文件」：禁止其脚本在本服务源下执行
        # （CSP sandbox 让文档进入不透明源，读不到首页令牌、调不动特权接口）
        self.send_header("Content-Security-Policy",
                         "sandbox; default-src 'none'; img-src data: blob:; "
                         "media-src data: blob:; style-src 'unsafe-inline'")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Disposition", "inline")
        if status == 206:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.end_headers()
        try:
            f.seek(start)
            remain = length
            while remain > 0:
                chunk = f.read(min(1 << 20, remain))
                if not chunk:
                    break
                self.wfile.write(chunk)
                remain -= len(chunk)
        except Exception:
            pass
        finally:
            f.close()

    def do_POST(self):
        # 兜底：任何未预期异常都回 JSON，避免连接直接断开、前端按钮卡死
        try:
            self._do_post()
        except Exception as e:
            try:
                self.send_json({"ok": False, "error": str(e)})
            except Exception:
                pass

    def _do_post(self):
        if not self.guard(need_token=True):
            return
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
            if not isinstance(p, str) or not os.path.exists(p):
                return self.send_json({"ok": False,
                                       "error": i18n.t("web.err_file_missing")})
            try:
                reveal_in_os(os.path.normpath(p))
                return self.send_json({"ok": True})
            except Exception as e:
                return self.send_json({"ok": False, "error": str(e)})
        if path == "/api/trash":
            paths = [p for p in data.get("paths", []) if isinstance(p, str)]
            n, fails = to_recycle_bin(paths)
            return self.send_json({"ok": not fails, "n": n, "fails": fails})
        if path == "/api/scan":
            # 兼容旧调用：启动后台任务，UI 用 /api/scan/status 轮询
            started = start_scan(data.get("opts") or {})
            return self.send_json({"started": started, "already": not started})
        if path == "/api/scan/start":
            started = start_scan(data.get("opts") or {})
            return self.send_json({"started": started, "already": not started})
        if path == "/api/scan/pause":
            with SCAN_LOCK:
                if not SCAN["running"]:
                    return self.send_json({"ok": False})
            if data.get("paused"):
                SCAN_PAUSE_EV.clear()
                _scan_set(paused=True)
            else:
                SCAN_PAUSE_EV.set()
                _scan_set(paused=False)
            return self.send_json({"ok": True, "paused": bool(data.get("paused"))})
        if path == "/api/scan/cancel":
            _scan_set(cancelled=True)
            SCAN_PAUSE_EV.set()
            return self.send_json({"ok": True})
        if path == "/api/index/start":
            started = start_index({"include_sources": bool(data.get("include_sources"))})
            return self.send_json({"started": started, "already": not started})
        if path == "/api/index/pause":
            with INDEX_LOCK:
                if not INDEX["running"]:
                    return self.send_json({"ok": False})
            if data.get("paused"):
                INDEX_PAUSE_EV.clear()
                _index_set(paused=True)
            else:
                INDEX_PAUSE_EV.set()
                _index_set(paused=False)
            return self.send_json({"ok": True, "paused": bool(data.get("paused"))})
        if path == "/api/index/cancel":
            _index_set(cancelled=True)
            INDEX_PAUSE_EV.set()
            return self.send_json({"ok": True})
        if path == "/api/sender/set":
            p = data.get("path", "")
            val = str(data.get("sender", "")).strip()
            if not isinstance(p, str) or not p or not os.path.exists(p):
                return self.send_json({"ok": False, "error": "invalid path"})
            ap = os.path.abspath(p)
            with SENDERS_LOCK:
                if val:
                    SENDERS[ap] = val[:60]
                else:
                    SENDERS.pop(ap, None)
                ok = save_senders()
            return self.send_json({"ok": ok, "sender": val,
                                   "auto": infer_sender(os.path.basename(p)) if not val else ""})
        if path == "/api/tag/set":
            p = data.get("path", "")
            if not isinstance(p, str) or not p or not os.path.exists(p):
                return self.send_json({"ok": False, "error": "invalid path"})
            raw = data.get("tags", [])
            if isinstance(raw, str):
                raw = [x for x in re.split(r"[,，;；]", raw) if x]
            tags = [str(x).strip()[:24] for x in raw if str(x).strip()][:8]
            set_tags(p, tags)
            track_event("tag", n=len(tags))
            return self.send_json({"ok": True, "tags": tags})
        if path == "/api/track":
            ev = data.get("event")
            if isinstance(ev, str) and ev:
                props = {k: v for k, v in data.items()
                         if k != "event" and isinstance(v, (int, float, bool))}
                track_event(ev[:40], **props)
            return self.send_json({"ok": True})
        if path == "/api/export":
            paths = [p for p in data.get("paths", []) if isinstance(p, str) and os.path.isfile(p)][:200]
            template = str(data.get("template", "") or "")
            dest = str(data.get("dest", "") or "").strip()
            if not paths:
                return self.send_json({"ok": False, "error": "no valid files"})
            if not dest:
                dest = dest_dir()
            try:
                os.makedirs(dest, exist_ok=True)
            except Exception as e:
                return self.send_json({"ok": False, "error": str(e)})
            exported, failed = [], []
            for p in paths:
                try:
                    f = next((x for x in dest_files() + source_files(all_source_roots())
                              if os.path.abspath(x["path"]) == os.path.abspath(p)), None)
                    name = os.path.basename(p)
                    mtime = os.path.getmtime(p)
                    sender = (f or {}).get("sender") or sender_of(p, name)
                    out_name = render_export_name(template, name, mtime, sender)
                    target = os.path.join(dest, out_name)
                    if os.path.exists(target) and sha256(target) == sha256(p):
                        continue
                    if os.path.exists(target):
                        base, ext = os.path.splitext(out_name)
                        i = 1
                        while os.path.exists(os.path.join(dest, f"{base} ({i}){ext}")):
                            i += 1
                        target = os.path.join(dest, f"{base} ({i}){ext}")
                    shutil.copy2(p, target)
                    exported.append(os.path.basename(target))
                except Exception as e:
                    failed.append(f"{os.path.basename(p)}: {e}")
            write_report("export", [{"path": x} for x in exported], failed,
                         {"dest": dest, "template": template})
            track_event("export", n=len(exported), failed=len(failed))
            return self.send_json({"ok": not failed, "exported": exported,
                                   "failed": failed, "dest": dest})
        if path == "/api/backup/create":
            paths = [p for p in data.get("paths", []) if isinstance(p, str) and os.path.isfile(p)][:500]
            if not paths:
                return self.send_json({"ok": False, "error": "no valid files"})
            return self.send_json(backup_create(
                paths, dest=str(data.get("dest", "") or ""),
                template=str(data.get("template", "") or ""),
                keep_rel=bool(data.get("keep_rel", False))))
        if path == "/api/share/zip":
            paths = [p for p in (data.get("paths") or []) if isinstance(p, str)][:500]
            return self.send_json(share_zip(
                paths, dest=str(data.get("dest", "") or ""),
                name=str(data.get("name", "") or ""),
                template=str(data.get("template", "") or ""),
                keep_rel=bool(data.get("keep_rel", False)),
                password=str(data.get("password", "") or "")))
        if path == "/api/share/opendir":
            try:
                os.makedirs(SHARE_DIR, exist_ok=True)
                open_folder(SHARE_DIR)
                return self.send_json({"ok": True, "path": SHARE_DIR})
            except Exception as e:
                return self.send_json({"ok": False, "error": str(e)})
        if path == "/api/share/delete":
            return self.send_json(share_delete(str(data.get("path", "") or "")))
        if path == "/api/rules/preview":
            return self.send_json(rule_preview(rule=data))
        if path == "/api/rules/save":
            return self.send_json({"ok": True, "rule": rule_save(data)})
        if path == "/api/rules/delete":
            return self.send_json({"ok": rule_delete(str(data.get("id", "") or ""))})
        if path == "/api/rules/toggle":
            return self.send_json({"ok": rule_toggle(str(data.get("id", "") or ""),
                                                    bool(data.get("enabled", True)))})
        if path == "/api/rules/apply":
            ids = [str(x) for x in (data.get("ids") or []) if isinstance(x, str)]
            return self.send_json(rules_apply(ids=ids or None))
        if path == "/api/backup/restore":
            return self.send_json(backup_restore(str(data.get("id", "") or "")))
        if path == "/api/backup/delete":
            return self.send_json(backup_delete(str(data.get("id", "") or "")))
        if path == "/api/sources/add":
            p = data.get("path", "")
            if not isinstance(p, str) or not os.path.isdir(p):
                return self.send_json({"ok": False, "error": i18n.t("web.err_invalid_path")})
            ap = os.path.abspath(p)
            cur = [x for x in (CFG.get("source_dirs") or []) if os.path.abspath(x) != ap]
            cur.append(ap)
            CFG["source_dirs"] = cur
            save_config()
            return self.send_json({"ok": True, "source_dirs": cur})
        if path == "/api/sources/remove":
            raw = data.get("path", "")
            if not isinstance(raw, str) or not raw.strip():
                return self.send_json({"ok": False,
                                       "error": i18n.t("web.err_invalid_path")})
            p = os.path.abspath(raw)
            cur = [x for x in (CFG.get("source_dirs") or []) if os.path.abspath(x) != p]
            CFG["source_dirs"] = cur
            save_config()
            return self.send_json({"ok": True, "source_dirs": cur})
        if path == "/api/trash/app":
            paths = [p for p in data.get("paths", []) if isinstance(p, str)]
            res = app_trash_add(paths, data.get("reason", ""))
            return self.send_json(res)
        if path == "/api/trash/restore":
            tids = [x for x in data.get("ids", []) if isinstance(x, str)]
            return self.send_json(app_trash_restore(tids))
        if path == "/api/trash/purge":
            tids = [x for x in data.get("ids", []) if isinstance(x, str)]
            return self.send_json(app_trash_purge(tids))
        # ---- v2.6 加密保险箱 ----
        if path == "/api/vault/init":
            return self.send_json(_vault().init(str(data.get("password", ""))))
        if path == "/api/vault/unlock":
            return self.send_json(_vault().unlock(str(data.get("password", ""))))
        if path == "/api/vault/lock":
            return self.send_json(_vault().lock())
        if path == "/api/vault/add":
            # 只允许归档目录内的副本进入保险箱，绝不碰微信源目录
            paths = [p for p in data.get("paths", []) if isinstance(p, str)]
            for p in paths:
                if not _in_archive(p):
                    return self.send_json({"ok": False,
                                           "error": _v2t("v2.vault_only_archive")})
            return self.send_json(_vault().add(paths))
        if path == "/api/vault/open":
            res = _vault().open(str(data.get("id", "")))
            if res.get("ok") and os.path.isfile(res.get("path", "")):
                try:
                    open_in_os(res["path"])
                except Exception as e:
                    _vault().cleanup_temp(path=res["path"])
                    return self.send_json({"ok": False, "error": str(e)})
            return self.send_json(res)
        if path == "/api/vault/export":
            return self.send_json(_vault().export(str(data.get("id", "")),
                                                  str(data.get("dest", ""))))
        if path == "/api/vault/delete":
            return self.send_json(_vault().delete(str(data.get("id", ""))))
        if path == "/api/invoice/scan":
            res = invoice_scan()
            return self.send_json({"ok": True, "scanned": res["scanned"],
                                   "total": res["total"], "truncated": res["truncated"],
                                   "found": res["found"], "items": res["items"]})
        if path == "/api/invoice/clear":
            with INVOICE_LOCK:
                ok = save_invoices([])
            return self.send_json({"ok": ok})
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
            write_report("apply", [{"path": p} for p in paths[:copied]], errors,
                         {"skipped": skipped})
            track_event("apply", n=copied, skipped=skipped)
            return self.send_json({"ok": not errors, "copied": copied,
                                   "skipped": skipped, "errors": errors})
        return self.send_json({"error": "not found"})


def main():
    save_access_token()
    srv = ThreadingHTTPServer((HOST, PORT), Handler)
    url = f"http://{HOST}:{PORT}/?token={ACCESS_TOKEN}"
    print(i18n.t("web.start_title"), f"http://{HOST}:{PORT}/")
    print(i18n.t("web.start_dest"), dest_dir())
    print(i18n.t("web.start_hint"))
    threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
        clear_access_token()


if __name__ == "__main__":
    main()
