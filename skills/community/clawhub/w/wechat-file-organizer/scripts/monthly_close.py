# -*- coding: utf-8 -*-
"""月度封账：月度盘点、结清冻结、解封留痕与封账汇总（纯标准库，无副作用计算层）。

设计口径见 docs/PRD.md §9.6–§9.7 与 docs/SYSTEM_DESIGN.md §3.3.2：
  - 模板管「怎么归类与校验」，月度封账管「什么时候结清与冻结」；
  - 封账只写精确状态文件，生成快照与留痕，绝不改写 invoices.json 中单据业务归属；
  - 封账后当月单据默认不进入模板候选与导出，追加须「解封 → 追加 → 重新封账」；
  - 状态文件与模板清单同目录，随沙箱 TPL_PATH 自动重定向，不触碰微信源目录与授权根。
"""
import os
import re
import json
import copy
import hashlib
import threading
from datetime import datetime

import invoice
import reimburse_templates as rt

CLOSE_VERSION = 1
MAX_HISTORY = 400
MAX_ITEMS = 500
MAX_NOTE = 200
CLOSE_LOCK = threading.RLock()
_MONTH_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
_CTRL_RE = re.compile(r"[\x00-\x1f\x7f]")

# 月度封账前端词条（由 wechat_manager.V2_STRINGS 合并，避免主模块膨胀）
CLOSE_STRINGS = {
    "v2.mc_title": {"zh": "月度封账", "en": "Monthly closing"},
    "v2.mc_hint": {"zh": "每月先用事项模板跑完报销事项，再统一盘点并封账冻结；封账后当月单据默认不进入模板候选与导出，追加须「解封 → 追加 → 重新封账」并留痕。只做结清与冻结留痕，不改写单据业务归属。", "en": "Run the reimbursement templates first, then review and seal the month. Sealed months are excluded from template candidates and exports by default; appending requires unseal → append → reseal with an audit trail. Never rewrites document ownership."},
    "v2.mc_month": {"zh": "结账月份", "en": "Closing month"},
    "v2.mc_inventory": {"zh": "盘点", "en": "Review"},
    "v2.mc_report": {"zh": "导出封账汇总", "en": "Export closing summary"},
    "v2.mc_note_ph": {"zh": "封账备注（可选，随封账记录留痕）", "en": "Closing note (optional, recorded in the audit trail)"},
    "v2.mc_force": {"zh": "带未结项封账（显式确认并留痕）", "en": "Seal with unsettled items (explicit confirmation and audit trail)"},
    "v2.mc_seal": {"zh": "一键封账", "en": "Seal month"},
    "v2.mc_seal_confirm": {"zh": "确定封账 {month}？封账后单据默认不进入模板候选与导出；追加须先解封并重新封账。", "en": "Seal {month}? Sealed documents are excluded from template candidates and exports by default; appending requires unseal and reseal."},
    "v2.mc_unseal": {"zh": "解封", "en": "Unseal"},
    "v2.mc_unseal_confirm": {"zh": "确定解封 {month}？解封原因将永久留痕，之后需重新封账。", "en": "Unseal {month}? The reason is permanently recorded and the month must be resealed."},
    "v2.mc_unreason_ph": {"zh": "解封原因（必填，留痕后可追加并重新封账）", "en": "Reason for unsealing (required; then append and reseal)"},
    "v2.mc_state_sealed": {"zh": "已封账：{at}（第 {n} 次封账）", "en": "Sealed: {at} (seal #{n})"},
    "v2.mc_state_open": {"zh": "未封账", "en": "Open"},
    "v2.mc_stat": {"zh": "{n} 份 · 主单据 {m} · 待办 {p} 份 · 重复 {d} · 需核对 {r}", "en": "{n} doc(s) · primary {m} · pending {p} · duplicates {d} · review {r}"},
    "v2.mc_block": {"zh": "仍有 {n} 份待报销单据未结清，请标记已提交/已报销/不报销，或勾选「带未结项封账」显式留痕", "en": "{n} pending document(s) remain unsettled. Mark them submitted/reimbursed/excluded, or explicitly confirm sealing with unsettled items."},
    "v2.mc_warn": {"zh": "盘点提示：{list}", "en": "Review notes: {list}"},
    "v2.mc_sealed": {"zh": "{month} 已封账，快照与留痕已保存", "en": "{month} sealed; snapshot and audit trail saved"},
    "v2.mc_unsealed": {"zh": "{month} 已解封并留痕，可追加单据后重新封账", "en": "{month} unsealed with audit trail; append documents and reseal"},
    "v2.mc_not_sealed": {"zh": "该月尚未封账", "en": "This month is not sealed"},
    "v2.mc_already_sealed": {"zh": "该月已封账，请先解封后再追加", "en": "This month is sealed; unseal before appending"},
    "v2.mc_reason_need": {"zh": "请填写解封原因", "en": "A reason for unsealing is required"},
    "v2.mc_closed_guard": {"zh": "该月已封账，请先解封后再追加单据", "en": "This month is sealed; unseal before appending documents"},
    "v2.mc_empty": {"zh": "尚无已封账月份，先选月份盘点再一键封账", "en": "No sealed months yet. Pick a month, review it, then seal."},
    "v2.mc_report_done": {"zh": "封账汇总已导出", "en": "Closing summary exported"},
    "v2.mc_pack_count": {"zh": "已交付报销包 {n} 个", "en": "{n} reimbursement pack(s) delivered"},
    "v2.mc_tpl_missing": {"zh": "模板「{name}」缺件：{list}", "en": "Template \"{name}\" missing: {list}"},
    "v2.mc_col_month": {"zh": "月份", "en": "Month"},
    "v2.mc_col_sealed": {"zh": "封账时间", "en": "Sealed at"},
    "v2.mc_col_amount": {"zh": "份数 / 金额", "en": "Docs / amount"},
    "v2.mc_col_note": {"zh": "备注 / 状态", "en": "Note / status"},
}


def _now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _clean_text(value, limit=MAX_NOTE):
    s = _CTRL_RE.sub("", str(value or "")).strip()
    return s[:limit]


def _current_month(month_now=None):
    return str(month_now)[:7] if month_now else datetime.now().strftime("%Y-%m")


def close_path_of(tpl_path):
    """封账状态文件与模板清单同目录，随沙箱 TPL_PATH 自动重定向。"""
    return os.path.join(os.path.dirname(str(tpl_path)), "monthly_closings.json")


def _empty_data():
    return {"version": CLOSE_VERSION, "closings": {}, "history": []}


def load_closings(path):
    """读取封账记录；文件缺失、损坏或结构非法则返回空账，绝不抛异常。"""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict) or data.get("version") != CLOSE_VERSION:
            return _empty_data()
        closings = data.get("closings")
        history = data.get("history")
        if not isinstance(closings, dict) or not isinstance(history, list):
            return _empty_data()
        out = _empty_data()
        for k, v in closings.items():
            if _MONTH_RE.match(str(k)) and isinstance(v, dict):
                out["closings"][str(k)] = v
        for e in history[-MAX_HISTORY:]:
            if isinstance(e, dict) and e.get("action") in ("seal", "unseal"):
                m = str(e.get("month") or "")
                if _MONTH_RE.match(m):
                    out["history"].append(e)
        return out
    except Exception:
        return _empty_data()


def save_closings(data, path):
    """原子写封账记录，返回是否成功。"""
    try:
        d = os.path.dirname(path)
        os.makedirs(d, exist_ok=True)
        if os.name != "nt":
            try:
                os.chmod(d, 0o700)
            except OSError:
                pass
        payload = {
            "version": CLOSE_VERSION,
            "closings": data.get("closings") or {},
            "history": (data.get("history") or [])[-MAX_HISTORY:],
        }
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        if os.name != "nt":
            try:
                os.chmod(tmp, 0o600)
            except OSError:
                pass
        os.replace(tmp, path)
        return True
    except Exception:
        return False


def closed_months(data):
    """已封账月份集合。"""
    return set(((data or {}).get("closings") or {}).keys())


def load_closed_months(tpl_path):
    """便捷读取已封账月份集合（供模板命中与导出守卫调用）。"""
    return closed_months(load_closings(close_path_of(tpl_path)))


def _ledger_items(records):
    return [x for x in invoice.ledger(records)["items"] if isinstance(x, dict)]


def _primary_amount(items):
    return round(sum(invoice._amount_of(x) for x in items
                     if not x.get("dup_of") and x.get("status") != "excluded"), 2)


def _fingerprint(items):
    """稳定指纹：仅覆盖该月单据业务身份，用于检测封账后单据是否被追加/改写。"""
    rows = sorted(
        (os.path.normcase(str(x.get("path") or "")), str(x.get("status") or "pending"),
         "%.2f" % invoice._amount_of(x), str(x.get("number") or ""))
        for x in items if not x.get("undone"))
    raw = json.dumps(rows, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _brief_item(x):
    return {
        "path": x.get("path", ""), "name": x.get("name", ""),
        "date": x.get("date", ""), "month": x.get("month", ""),
        "amount": invoice._amount_of(x), "doc_type": x.get("doc_type", ""),
        "seller": x.get("seller", ""), "number": x.get("number", ""),
        "status": x.get("status", "pending"), "group": x.get("group", ""),
        "dup_of": x.get("dup_of", ""), "needs_review": bool(x.get("needs_review")),
        "exception": bool(x.get("exception")),
    }


def monthly_inventory(records, month, templates=None, exceptions=None,
                      packs=None, closings=None, month_now=None):
    """月度盘点：统计、异常清零清单、模板口径校验、交付记录与可封账判定。纯计算。

    盘点本身不按封账状态过滤单据，以便封账后仍能回看当月快照与历史记录。
    """
    month = str(month or "")[:7]
    if not _MONTH_RE.match(month):
        return {"ok": False, "error": "月份格式应为 YYYY-MM"}
    led = _ledger_items(records)
    monthly = [dict(x) for x in led
               if x.get("month") == month and not x.get("undone")]
    excs = rt.matching_exceptions(exceptions or [], [x.get("path") for x in monthly])
    exc_paths = set()
    for e in excs:
        exc_paths.update(e.get("paths") or [])
    for x in monthly:
        x["exception"] = x.get("path") in exc_paths
    by_status = {k: sum(1 for x in monthly if x.get("status") == k)
                 for k in invoice.LEDGER_STATUSES}
    pending = [x for x in monthly
               if not x.get("dup_of") and x.get("status") == "pending"]
    dup_count = sum(1 for x in monthly if x.get("dup_of"))
    review_count = sum(1 for x in monthly if x.get("needs_review"))
    packs = [p for p in (packs or [])
             if isinstance(p, dict) and p.get("month") == month
             and p.get("kind") == "reimbursement"]

    tpl_checks = []
    for tpl in templates or []:
        if not isinstance(tpl, dict) or not tpl.get("enabled"):
            continue
        scoped = copy.deepcopy(tpl)
        scoped["months"] = month
        cands, meta = rt.match_candidates(records, scoped,
                                          month_now=month_now or month,
                                          closed_months=set())
        chk = rt.template_check(scoped, cands, meta)
        tpl_checks.append({
            "id": tpl.get("id", ""), "name": tpl.get("name", ""),
            "count": len(cands), "total_amount": _primary_amount(cands),
            "missing": chk["missing"], "ok": chk["ok"],
            "too_wide": meta["too_wide"],
            "duplicate_count": chk["duplicate_count"],
            "review_count": chk["review_count"],
        })

    blockers = []
    if pending:
        blockers.append("仍有 %d 份待报销单据未结清" % len(pending))
    warnings = []
    if dup_count:
        warnings.append("疑似重复 %d 份" % dup_count)
    if review_count:
        warnings.append("需人工核对 %d 份" % review_count)
    if excs:
        warnings.append("例外放行留痕 %d 条" % len(excs))
    for t in tpl_checks:
        if t["missing"]:
            miss = "、".join("%s %d/%d" % (m.get("label", ""), m.get("have", 0),
                                           m.get("need", 0)) for m in t["missing"])
            warnings.append("模板「%s」缺件：%s" % (t["name"], miss))
    if monthly and not packs:
        warnings.append("当月尚无报销包交付记录")
    closings = closings or _empty_data()
    closing = (closings.get("closings") or {}).get(month)
    return {
        "ok": True,
        "month": month,
        "sealed": bool(closing),
        "closing": closing,
        "count": len(monthly),
        "amount": _primary_amount(monthly),
        "by_status": by_status,
        "pending_count": len(pending),
        "pending_paths": [x.get("path", "") for x in pending],
        "duplicate_count": dup_count,
        "review_count": review_count,
        "exception_count": len(excs),
        "exceptions": excs,
        "template_checks": tpl_checks,
        "pack_count": len(packs),
        "packs": [{"name": p.get("name", ""), "time": p.get("time", ""),
                   "n": p.get("n", 0), "template": p.get("template", ""),
                   "encrypted": bool(p.get("encrypted"))} for p in packs],
        "blockers": blockers,
        "warnings": warnings,
        "can_seal": not blockers,
        "sha256": _fingerprint(monthly),
        "items": [_brief_item(x) for x in monthly[:MAX_ITEMS]],
        "month_now": month_now or _current_month(),
    }


def _seal_count(history, month):
    return sum(1 for e in history
               if e.get("action") == "seal" and e.get("month") == month)


def seal_month(path, month, records, templates=None, exceptions=None,
               packs=None, note="", force=False):
    """一键封账：生成当月快照与留痕并原子写，返回 (data, closing, err, code)。"""
    with CLOSE_LOCK:
        month = str(month or "")[:7]
        if not _MONTH_RE.match(month):
            return load_closings(path), None, "月份格式应为 YYYY-MM", None
        data = load_closings(path)
        if month in data["closings"]:
            return data, None, "该月已封账，请先解封后再追加", "already_sealed"
        inv = monthly_inventory(records, month, templates=templates,
                                exceptions=exceptions, packs=packs,
                                closings=data)
        if not inv.get("ok"):
            return data, None, inv.get("error") or "盘点失败", None
        if inv["blockers"] and not force:
            return data, None, inv["blockers"][0] + "；请确认后再封账", "unsettled"
        forced = bool(inv["blockers"] and force)
        seal_count = _seal_count(data["history"], month) + 1
        snapshot = {
            "count": inv["count"], "amount": inv["amount"],
            "by_status": inv["by_status"],
            "duplicate_count": inv["duplicate_count"],
            "review_count": inv["review_count"],
            "exception_count": inv["exception_count"],
            "template_checks": inv["template_checks"],
            "pack_count": inv["pack_count"],
            "packs": inv["packs"],
            "blockers": inv["blockers"], "warnings": inv["warnings"],
            "items": inv["items"],
        }
        closing = {
            "month": month,
            "sealed_at": _now(),
            "note": _clean_text(note, MAX_NOTE),
            "forced": forced,
            "seal_count": seal_count,
            "sha256": inv["sha256"],
            "snapshot": snapshot,
        }
        data["closings"][month] = closing
        data["history"].append({
            "action": "seal", "month": month, "at": closing["sealed_at"],
            "note": closing["note"], "forced": forced,
            "seal_count": seal_count, "sha256": inv["sha256"],
        })
        data["history"] = data["history"][-MAX_HISTORY:]
        if not save_closings(data, path):
            return load_closings(path), None, "封账记录保存失败", None
        return data, closing, None, None


def unseal_month(path, month, reason):
    """解封：原因必填、删封账记录并追加永久留痕，返回 (data, event, err)。"""
    with CLOSE_LOCK:
        month = str(month or "")[:7]
        if not _MONTH_RE.match(month):
            return load_closings(path), None, "月份格式应为 YYYY-MM"
        data = load_closings(path)
        closing = data["closings"].get(month)
        if not closing:
            return data, None, "该月尚未封账"
        reason = _clean_text(reason, MAX_NOTE)
        if not reason:
            return data, None, "请填写解封原因"
        event = {
            "action": "unseal", "month": month, "at": _now(),
            "reason": reason,
            "prev_sealed_at": closing.get("sealed_at", ""),
            "prev_sha256": closing.get("sha256", ""),
            "prev_seal_count": closing.get("seal_count", 1),
        }
        data["closings"].pop(month, None)
        data["history"].append(event)
        data["history"] = data["history"][-MAX_HISTORY:]
        if not save_closings(data, path):
            return load_closings(path), None, "解封留痕保存失败"
        return data, event, None


def check_closed(paths, tpl_path, records_fn):
    """显式指定单据若落在已封账月份则拒绝追加导出/状态变更；返回错误文案或 None。"""
    closed = load_closed_months(tpl_path)
    if not closed:
        return None
    if isinstance(paths, str):
        paths = [paths]
    targets = {os.path.normcase(os.path.abspath(str(p)))
               for p in (paths or []) if isinstance(p, str) and p}
    if not targets:
        return None
    for x in records_fn() or []:
        if not isinstance(x, dict):
            continue
        p = str(x.get("path") or "")
        if p and os.path.normcase(os.path.abspath(p)) in targets and not x.get("undone"):
            if invoice._month_of(x) in closed:
                return "该月已封账，请先解封后再追加单据"
    return None


def export_guard(paths, month, tpl_path, records_fn):
    """导出/状态变更统一守卫：路径命中已封账月份，或按月导出已封账月份，一律拒绝。"""
    m = str(month or "")[:7]
    if _MONTH_RE.match(m) and m in load_closed_months(tpl_path):
        return "该月已封账，请先解封后再追加单据"
    return check_closed(paths, tpl_path, records_fn)


GUARD_PATHS = ("/api/invoice/status", "/api/invoice/pack", "/api/invoice/checklist")


def invoice_route_guard(path, data, tpl_path, records_fn):
    """/api/invoice/status|pack|checklist 封账守卫；命中返回错误响应，未命中返回 None。"""
    if path == "/api/invoice/status":
        blocked = check_closed(data.get("paths") or data.get("path"),
                               tpl_path, records_fn)
        return {"ok": False, "error": blocked, "n": 0} if blocked else None
    if path in ("/api/invoice/pack", "/api/invoice/checklist"):
        blocked = export_guard(data.get("paths"), str(data.get("month", "")),
                               tpl_path, records_fn)
        return {"ok": False, "error": blocked} if blocked else None
    return None


def closing_list(data=None):
    """已封账月份列表（按月份倒序）与审计留痕。"""
    data = data or _empty_data()
    rows = []
    for m in sorted(data.get("closings") or {}, reverse=True):
        c = data["closings"][m]
        snap = c.get("snapshot") or {}
        rows.append({
            "month": m, "sealed_at": c.get("sealed_at", ""),
            "note": c.get("note", ""), "forced": bool(c.get("forced")),
            "seal_count": int(c.get("seal_count") or 1),
            "sha256": c.get("sha256", ""),
            "count": snap.get("count", 0), "amount": snap.get("amount", 0),
        })
    return {"closings": rows, "history": list(data.get("history") or [])}


def closing_html(data, month):
    """把已封账月份的固定快照生成单文件 A4 汇总页（无外链、无脚本、全转义）。"""
    esc = invoice._html_safe
    closing = ((data or {}).get("closings") or {}).get(month)
    if not closing:
        return ""
    snap = closing.get("snapshot") or {}
    parts = [
        "<!DOCTYPE html><html lang=\"zh-CN\"><head><meta charset=\"utf-8\">",
        "<title>月度封账汇总 %s</title><style>" % esc(month),
        "@page{size:A4 portrait;margin:14mm}"
        "body{font-family:'Microsoft YaHei','PingFang SC',SimSun,sans-serif;"
        "color:#1f2937;font-size:11px;line-height:1.5;margin:0}",
        "h1{font-size:18px;margin:0 0 6px;color:#16365c}"
        "h2{font-size:13px;margin:14px 0 6px;color:#16365c}",
        ".meta{color:#5b6b7c;margin-bottom:10px}",
        "table{width:100%;border-collapse:collapse;table-layout:fixed}"
        "th,td{border:1px solid #cbd5e1;padding:5px 6px;word-break:break-all;"
        "vertical-align:top;text-align:left}"
        "th{background:#d9e2f3;font-weight:600;color:#16365c}"
        "tr{page-break-inside:avoid}",
        "</style></head><body>",
        "<h1>月度封账汇总 · %s</h1>" % esc(month),
        "<div class=\"meta\">封账时间：%s　｜　第 %d 次封账　｜　"
        "单据指纹：%s　｜　%s</div>" % (
            esc(closing.get("sealed_at") or ""),
            int(closing.get("seal_count") or 1),
            esc((closing.get("sha256") or "")[:16]),
            "带未结项封账（已显式留痕）" if closing.get("forced")
            else "按盘点结果封账"),
        "<div class=\"meta\">备注：%s</div>" % esc(closing.get("note") or "（无）"),
        "<h2>统计</h2><table><tbody>",
        "<tr><th>单据总数</th><td>%d 份</td><th>主单据合计</th><td>¥%.2f</td></tr>"
        % (int(snap.get("count") or 0), float(snap.get("amount") or 0)),
        "<tr><th>待报销</th><td>%d</td><th>已提交 / 已报销 / 不报销</th><td>%d / %d / %d</td></tr>"
        % ((snap.get("by_status") or {}).get("pending", 0),
           (snap.get("by_status") or {}).get("submitted", 0),
           (snap.get("by_status") or {}).get("reimbursed", 0),
           (snap.get("by_status") or {}).get("excluded", 0)),
        "<tr><th>疑似重复</th><td>%d</td><th>需人工核对</th><td>%d</td></tr>"
        % (int(snap.get("duplicate_count") or 0), int(snap.get("review_count") or 0)),
        "<tr><th>例外放行留痕</th><td>%d 条</td><th>已交付报销包</th><td>%d 个</td></tr>"
        % (int(snap.get("exception_count") or 0), int(snap.get("pack_count") or 0)),
        "</tbody></table>",
    ]
    warnings = snap.get("warnings") or []
    if warnings:
        parts.append("<h2>盘点提示</h2><ul>")
        for w in warnings:
            parts.append("<li>%s</li>" % esc(w))
        parts.append("</ul>")
    tpls = snap.get("template_checks") or []
    if tpls:
        parts.append("<h2>事项模板月度校验</h2><table><thead><tr>"
                     "<th>模板</th><th>命中</th><th>主单据合计</th><th>缺件 / 状态</th>"
                     "</tr></thead><tbody>")
        for t in tpls:
            miss = "、".join("%s %d/%d" % (m.get("label", ""), m.get("have", 0),
                                           m.get("need", 0))
                             for m in (t.get("missing") or []))
            parts.append("<tr><td>%s</td><td>%d</td><td>¥%.2f</td><td>%s</td></tr>" % (
                esc(t.get("name") or ""), int(t.get("count") or 0),
                float(t.get("total_amount") or 0),
                esc(miss) if miss else "齐备"))
        parts.append("</tbody></table>")
    items = snap.get("items") or []
    if items:
        parts.append("<h2>封账单据清单</h2><table><thead><tr>"
                     "<th>#</th><th>文件名</th><th>日期</th><th>类型</th>"
                     "<th>金额</th><th>往来方</th><th>状态</th><th>标记</th>"
                     "</tr></thead><tbody>")
        status_zh = {"pending": "待报销", "submitted": "已提交",
                     "reimbursed": "已报销", "excluded": "不报销"}
        for i, it in enumerate(items, 1):
            flags = []
            if it.get("dup_of"):
                flags.append("重复")
            if it.get("needs_review"):
                flags.append("需核对")
            if it.get("exception"):
                flags.append("例外放行")
            parts.append(
                "<tr><td>%d</td><td>%s</td><td>%s</td><td>%s</td><td>%.2f</td>"
                "<td>%s</td><td>%s</td><td>%s</td></tr>" % (
                    i, esc(it.get("name") or ""), esc(it.get("date") or ""),
                    esc(invoice.DOC_TYPE_ZH.get(it.get("doc_type"), it.get("doc_type") or "")),
                    float(it.get("amount") or 0), esc(it.get("seller") or ""),
                    esc(status_zh.get(it.get("status"), it.get("status") or "")),
                    esc("、".join(flags))))
        parts.append("</tbody></table>")
    hist = [e for e in ((data or {}).get("history") or []) if e.get("month") == month]
    if hist:
        parts.append("<h2>封账 / 解封留痕</h2><table><thead><tr>"
                     "<th>时间</th><th>动作</th><th>说明</th></tr></thead><tbody>")
        for e in hist:
            if e.get("action") == "seal":
                desc = "封账（第 %d 次）%s%s" % (
                    int(e.get("seal_count") or 1),
                    "，带未结项" if e.get("forced") else "",
                    "，备注：" + e.get("note", "") if e.get("note") else "")
            else:
                desc = "解封，原因：%s" % e.get("reason", "")
            parts.append("<tr><td>%s</td><td>%s</td><td>%s</td></tr>" % (
                esc(e.get("at") or ""), "封账" if e.get("action") == "seal" else "解封",
                esc(desc)))
        parts.append("</tbody></table>")
    parts.append("<div class=\"meta\" style=\"margin-top:12px\">"
                 "本页为封账时点快照，不随后续单据状态变化而改写；追加须先解封并重新封账。</div>"
                 "</body></html>")
    return "\n".join(parts)


def closing_csv(data, month):
    """已封账月份单据清单 CSV（含 BOM 便于 Excel 打开，公式注入转义）。"""
    import csv
    import io
    closing = ((data or {}).get("closings") or {}).get(month)
    if not closing:
        return ""
    snap = closing.get("snapshot") or {}
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["月份", "文件名", "开票日期", "单据类型", "金额", "往来方",
                "业务编号", "报销状态", "查重", "需人工核对", "例外放行", "路径"])
    status_zh = {"pending": "待报销", "submitted": "已提交",
                 "reimbursed": "已报销", "excluded": "不报销"}
    for it in snap.get("items") or []:
        w.writerow([invoice._csv_safe(v) for v in (
            month, it.get("name", ""), it.get("date", ""),
            invoice.DOC_TYPE_ZH.get(it.get("doc_type"), it.get("doc_type", "")),
            "%.2f" % float(it.get("amount") or 0), it.get("seller", ""),
            it.get("number", ""), status_zh.get(it.get("status"), it.get("status", "")),
            "重复" if it.get("dup_of") else "", "是" if it.get("needs_review") else "",
            "是" if it.get("exception") else "", it.get("path", ""))])
    return "\ufeff" + buf.getvalue()


def api_inventory(month, tpl_path, records_fn, packs_fn):
    """月度盘点 + 封账列表（供 Web 路由调用）。"""
    month = str(month or "")[:7] or _current_month()
    sys_path = close_path_of(tpl_path)
    data = load_closings(sys_path)
    inv = monthly_inventory(records_fn(), month,
                            templates=rt.load_templates(tpl_path),
                            exceptions=rt.load_exceptions(rt.exc_path_of(tpl_path)),
                            packs=packs_fn(), closings=data)
    if not inv.get("ok"):
        return inv
    inv.update(closing_list(data))
    return inv


def api_seal(params, tpl_path, records_fn, packs_fn):
    """一键封账（供 Web 路由调用）。"""
    data, closing, err, code = seal_month(
        close_path_of(tpl_path), str(params.get("month") or ""),
        records_fn(), templates=rt.load_templates(tpl_path),
        exceptions=rt.load_exceptions(rt.exc_path_of(tpl_path)),
        packs=packs_fn(), note=str(params.get("note") or ""),
        force=bool(params.get("force")))
    res = {"ok": not err, "error": err, "closing": closing}
    if code:
        res["warning_code"] = code
    if not err:
        res.update(closing_list(data))
    return res


def api_unseal(params, tpl_path):
    """解封并留痕（供 Web 路由调用）。"""
    data, event, err = unseal_month(
        close_path_of(tpl_path), str(params.get("month") or ""),
        str(params.get("reason") or ""))
    res = {"ok": not err, "error": err, "event": event}
    if not err:
        res.update(closing_list(data))
    return res


def api_report(params, tpl_path):
    """导出封账汇总附件：月结 HTML 或单据清单 CSV（内存生成，不落临时文件）。"""
    month = str(params.get("month") or "")[:7]
    fmt = str(params.get("format") or "html").strip().lower()
    if fmt not in ("html", "csv"):
        return {"ok": False, "error": "导出格式仅支持 html 或 csv"}
    data = load_closings(close_path_of(tpl_path))
    closing = data["closings"].get(month)
    if not closing:
        return {"ok": False, "error": "该月尚未封账"}
    if fmt == "csv":
        content, ctype, ext = closing_csv(data, month), "text/csv; charset=utf-8", "csv"
    else:
        content, ctype, ext = closing_html(data, month), "text/html; charset=utf-8", "html"
    return {
        "ok": True, "attachment": True, "content": content,
        "content_type": ctype,
        "filename": "monthly-closing-%s.%s" % (month, ext),
    }


ROUTES = (
    "/api/monthly/close",
    "/api/monthly/close/seal",
    "/api/monthly/close/unseal",
    "/api/monthly/close/report",
)


def api_dispatch(method, path, params, tpl_path, records_fn, packs_fn):
    """月度封账统一路由派发（供 wechat_manager.Handler 调用）。"""
    if path not in ROUTES:
        return {"ok": False, "error": "未知接口"}
    if method == "GET":
        if path == "/api/monthly/close":
            month = (params.get("month") or [""])[0] if isinstance(params, dict) else ""
            return api_inventory(month, tpl_path, records_fn, packs_fn)
        return {"ok": False, "error": "未知接口"}
    if path == "/api/monthly/close/seal":
        return api_seal(params, tpl_path, records_fn, packs_fn)
    if path == "/api/monthly/close/unseal":
        return api_unseal(params, tpl_path)
    if path == "/api/monthly/close/report":
        return api_report(params, tpl_path)
    return {"ok": False, "error": "未知接口"}
