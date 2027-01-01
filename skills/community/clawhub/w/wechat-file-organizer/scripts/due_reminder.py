# -*- coding: utf-8 -*-
"""账单/合同到期提醒与项目自定义视图（P2，纯标准库、无后台常驻、本地计算）。

数据口径：只读取现有发票/单据台账（load_invoices()）中的日期字段与文本线索，
      不新增后台监听、不联网、不改写单据业务归属。
到期口径：优先读字段（到期日/有效期至/付款截止/due_date/expiry 等），
      其次从标题中「到期/截止/有效期」邻近的 YYYY-MM-DD 做保守提取；
      解析不到的一律列为「未标注」，不猜测。
项目视图：用户按项目/月份/单据类型/到期窗口保存的本地筛选集合，随状态文件原子写，
      路径落应用自有目录并纳入沙箱重定向。
"""
import json
import os
import re
import threading
from datetime import date, datetime

MAX_VIEWS = 40
MAX_NAME = 40
MAX_TERM = 40
MAX_ITEMS = 200
VIEW_LOCK = threading.Lock()
_DATE_RE = re.compile(r"(20\d\d)[-/.年](\d{1,2})[-/.月](\d{1,2})")
_DUE_HINT = ("到期", "截止", "有效期", "账期", "归还", "付款日", "due", "expiry", "valid")
_DUE_KEYS = ("到期日", "到期时间", "截止日", "付款截止", "有效期至", "有效期", "账期至",
             "due_date", "duedate", "expiry", "expire_date", "valid_until", "maturity")
_SKIP_STATUS = ("excluded", "undone")

DUE_STRINGS = {
    "v2.dr_title": {"zh": "到期提醒与项目视图", "en": "Due reminders & project views"},
    "v2.dr_hint": {"zh": "仅根据单据已有日期字段与标题线索本地计算，不常驻、不联网；解析不到的单据不猜测。", "en": "Computed locally from existing document date fields and title clues; no background daemon, no network, no guessing."},
    "v2.dr_load": {"zh": "刷新提醒", "en": "Refresh reminders"},
    "v2.dr_overdue": {"zh": "已过期 {n} 份", "en": "{n} overdue"},
    "v2.dr_soon": {"zh": "30 天内到期 {n} 份", "en": "{n} due within 30 days"},
    "v2.dr_none": {"zh": "暂无可解析的到期日期", "en": "No parseable due dates"},
    "v2.dr_days": {"zh": "剩余 {n} 天", "en": "{n} day(s) left"},
    "v2.dr_past": {"zh": "逾期 {n} 天", "en": "{n} day(s) overdue"},
    "v2.dr_level_overdue": {"zh": "已过期", "en": "Overdue"},
    "v2.dr_level_due_soon": {"zh": "即将到期", "en": "Due soon"},
    "v2.dr_level_upcoming": {"zh": "近期提醒", "en": "Upcoming"},
    "v2.dr_view_new": {"zh": "新建项目视图", "en": "New project view"},
    "v2.dr_view_name": {"zh": "视图名称", "en": "View name"},
    "v2.dr_view_projects": {"zh": "项目（逗号分隔）", "en": "Projects (comma-separated)"},
    "v2.dr_view_months": {"zh": "月份（逗号分隔 YYYY-MM）", "en": "Months (comma-separated YYYY-MM)"},
    "v2.dr_view_types": {"zh": "单据类型（逗号分隔）", "en": "Doc types (comma-separated)"},
    "v2.dr_view_window": {"zh": "到期窗口天数（0=不限）", "en": "Due window in days (0=any)"},
    "v2.dr_view_apply": {"zh": "应用视图", "en": "Apply view"},
    "v2.dr_view_save": {"zh": "保存视图", "en": "Save view"},
    "v2.dr_view_del": {"zh": "删除视图", "en": "Delete view"},
    "v2.dr_view_empty": {"zh": "暂无自定义视图", "en": "No custom views yet"},
}


def _valid_date(y, mo, d):
    try:
        return date(int(y), int(mo), int(d)).isoformat()
    except ValueError:
        return ""


def extract_due(record):
    """从单据字段与标题中保守提取到期日期（YYYY-MM-DD），提取不到返回 ''。"""
    if not isinstance(record, dict):
        return ""
    fields = record.get("fields")
    if isinstance(fields, dict):
        for k, v in fields.items():
            if any(t in str(k).lower() for t in _DUE_KEYS):
                m = _DATE_RE.search(str(v or ""))
                if m:
                    got = _valid_date(*m.groups())
                    if got:
                        return got
    for k, v in record.items():
        if any(t in str(k).lower() for t in _DUE_KEYS):
            m = _DATE_RE.search(str(v or ""))
            if m:
                got = _valid_date(*m.groups())
                if got:
                    return got
    title = str(record.get("title") or record.get("name") or "")
    for m in _DATE_RE.finditer(title):
        ctx = title[max(0, m.start() - 12):m.start()].lower()
        if any(h in ctx for h in _DUE_HINT):
            got = _valid_date(*m.groups())
            if got:
                return got
    return ""


def due_list(records, today=None, window=90, limit=MAX_ITEMS):
    """纯计算：返回按剩余天数排序的到期提醒列表与汇总。"""
    base = date.fromisoformat(today) if isinstance(today, str) else (today or date.today())
    window = max(1, min(int(window or 90), 365))
    items = []
    for r in records or []:
        if not isinstance(r, dict) or r.get("status") in _SKIP_STATUS:
            continue
        due = extract_due(r)
        if not due:
            continue
        try:
            days = (date.fromisoformat(due) - base).days
        except ValueError:
            continue
        if days > window:
            continue
        level = "overdue" if days < 0 else ("due_soon" if days <= 30 else "upcoming")
        items.append({"due": due, "days": days, "level": level,
                      "title": str(r.get("title") or r.get("name") or ""),
                      "doc_type": str(r.get("doc_type") or ""),
                      "project": str(r.get("project") or ""),
                      "amount": str(r.get("amount") or ""),
                      "path": str(r.get("path") or "")})
    items.sort(key=lambda x: x["days"])
    summary = {"overdue": sum(1 for x in items if x["level"] == "overdue"),
               "due_soon": sum(1 for x in items if x["level"] == "due_soon"),
               "upcoming": sum(1 for x in items if x["level"] == "upcoming"),
               "total": len(items)}
    return {"ok": True, "items": items[:limit], "summary": summary, "window": window}


def _split_terms(raw):
    if isinstance(raw, str):
        raw = re.split(r"[,，;；、\s]+", raw)
    return [str(x).strip()[:MAX_TERM] for x in (raw or []) if str(x).strip()][:20]


def normalize_view(raw):
    """清洗自定义视图字段；返回 None 表示非法输入。"""
    if not isinstance(raw, dict):
        return None
    name = str(raw.get("name") or "").strip()[:MAX_NAME]
    if not name:
        return None
    try:
        win = int(raw.get("due_window") or 0)
    except (TypeError, ValueError):
        return None
    win = max(0, min(win, 365))
    return {"id": str(raw.get("id") or "").strip()[:24] or
            "v" + datetime.now().strftime("%Y%m%d%H%M%S"),
            "name": name,
            "projects": _split_terms(raw.get("projects")),
            "months": [m for m in _split_terms(raw.get("months"))
                       if re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", m)],
            "doc_types": _split_terms(raw.get("doc_types")),
            "due_window": win}


def load_views(path):
    """读取视图定义；损坏 fail-safe 回退空列表。"""
    try:
        if not os.path.isfile(path):
            return []
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        items = data.get("views") if isinstance(data, dict) else None
        if not isinstance(items, list):
            return []
        out = []
        for v in items[:MAX_VIEWS]:
            nv = normalize_view(v)
            if nv:
                out.append(nv)
        return out
    except Exception:
        return []


def save_views(views, path):
    """原子写视图定义到应用自有目录（不触碰微信源目录）。"""
    clean = [normalize_view(v) for v in (views or [])[:MAX_VIEWS]]
    clean = [v for v in clean if v]
    payload = json.dumps({"version": 1, "views": clean}, ensure_ascii=False, indent=1)
    try:
        with VIEW_LOCK:
            d = os.path.dirname(path)
            os.makedirs(d, exist_ok=True)
            tmp = path + ".tmp"
            with open(tmp, "w", encoding="utf-8", newline="\n") as f:
                f.write(payload + "\n")
            os.replace(tmp, path)
        return True
    except Exception:
        return False


def match_view(records, view):
    """按视图口径筛选台账，返回 {items, total, due}。"""
    projects = set(view.get("projects") or ())
    months = set(view.get("months") or ())
    types = set(view.get("doc_types") or ())
    out = []
    for r in records or []:
        if not isinstance(r, dict) or r.get("status") in _SKIP_STATUS:
            continue
        if projects and not (set(_split_terms(r.get("project"))) & projects):
            continue
        if months and str(r.get("month") or str(r.get("date") or "")[:7]) not in months:
            continue
        if types and str(r.get("doc_type") or "") not in types:
            continue
        out.append(r)
    due = due_list(out, window=view.get("due_window") or 90) if view.get("due_window") else None
    return {"items": out[:MAX_ITEMS], "count": len(out),
            "due": due["summary"] if due else None}


def _module():
    import wechat_manager as m
    return m


def api_due(m=None, window=90):
    m = m or _module()
    return due_list(m.load_invoices(), window=window)


def api_views(method, path, data=None, m=None):
    m = m or _module()
    vp = m.P2_VIEWS_PATH
    views = load_views(vp)
    if method == "GET":
        return {"ok": True, "views": views}
    if path == "/api/p2/views/save":
        nv = normalize_view(data)
        if not nv:
            return {"ok": False, "error": "invalid_view"}
        kept = [v for v in views if v["id"] != nv["id"]]
        kept.append(nv)
        if len(kept) > MAX_VIEWS:
            return {"ok": False, "error": "too_many_views"}
        ok = save_views(kept, vp)
        return {"ok": ok, "views": load_views(vp) if ok else views}
    if path == "/api/p2/views/delete":
        vid = str((data or {}).get("id") or "")
        kept = [v for v in views if v["id"] != vid]
        ok = save_views(kept, vp) if vid else False
        return {"ok": ok, "views": load_views(vp) if ok else views}
    if path == "/api/p2/views/apply":
        vid = str((data or {}).get("id") or "")
        view = next((v for v in views if v["id"] == vid), None)
        if not view:
            return {"ok": False, "error": "view_not_found"}
        res = match_view(m.load_invoices(), view)
        return {"ok": True, "view": view, "count": res["count"],
                "items": [{"title": str(x.get("title") or ""),
                           "amount": str(x.get("amount") or ""),
                           "month": str(x.get("month") or ""),
                           "due": extract_due(x)} for x in res["items"]],
                "due": res["due"]}
    return {"ok": False, "error": "unknown_route"}
