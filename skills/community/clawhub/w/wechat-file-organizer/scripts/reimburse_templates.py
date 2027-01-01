# -*- coding: utf-8 -*-
"""事项模板：口径定义、本地存取与命中计算（纯标准库，无副作用计算层）。

设计口径见 docs/PRD.md §9 与 docs/SYSTEM_DESIGN.md §3.3.1：
  - 模板只存「口径定义」，不改动 invoices.json 中任何单据记录结构；
  - 命中只给建议与校验，绝不自动替用户决定业务归属；
  - 固定排除已提交/已报销/不报销/重复/已撤销，避免旧账重复报；
  - 只读写精确状态文件，不触碰微信源目录与授权归档根。
"""
import os
import re
import json
import copy
import secrets
import threading
from datetime import datetime

import invoice

TEMPLATE_VERSION = 1
MAX_TEMPLATES = 50
MAX_KEYWORDS = 20
MAX_REQUIRED_DOCS = 12
MAX_TEXT = 80
WIDE_HIT_LIMIT = 50
TEMPLATES_LOCK = threading.RLock()

# 事项模板前端词条（由 wechat_manager.V2_STRINGS 合并，避免主模块膨胀）
TPL_STRINGS = {
    "v2.tpl_title": {"zh": "事项模板", "en": "Reimbursement templates"},
    "v2.tpl_count": {"zh": "共 {n} 个模板", "en": "{n} template(s)"},
    "v2.tpl_hint": {"zh": "保存一次报销事项的筛选口径与必备单据，下次一键筛出建议候选；只给建议与校验，不自动替你决定业务归属。", "en": "Save a reusable filter and required-document checklist. Suggestions only; never auto-assigns business ownership."},
    "v2.tpl_new": {"zh": "新建模板", "en": "New template"},
    "v2.tpl_from_sel": {"zh": "从当前勾选创建", "en": "Create from selection"},
    "v2.tpl_apply": {"zh": "套用", "en": "Apply"},
    "v2.tpl_edit": {"zh": "编辑", "en": "Edit"},
    "v2.tpl_copy": {"zh": "复制", "en": "Copy"},
    "v2.tpl_del": {"zh": "删除", "en": "Delete"},
    "v2.tpl_enable": {"zh": "启用", "en": "Enable"},
    "v2.tpl_disable": {"zh": "停用", "en": "Disable"},
    "v2.tpl_name": {"zh": "事项名称", "en": "Template name"},
    "v2.tpl_months": {"zh": "月份范围", "en": "Month scope"},
    "v2.tpl_month_cur": {"zh": "当月", "en": "Current month"},
    "v2.tpl_month_any": {"zh": "不限", "en": "Any month"},
    "v2.tpl_keywords": {"zh": "关键词（逗号分隔）", "en": "Keywords (comma-separated)"},
    "v2.tpl_sellers": {"zh": "往来方（逗号分隔）", "en": "Counterparties (comma-separated)"},
    "v2.tpl_doc_types": {"zh": "单据类型", "en": "Document types"},
    "v2.tpl_amount_min": {"zh": "金额下限", "en": "Min amount"},
    "v2.tpl_amount_max": {"zh": "金额上限", "en": "Max amount"},
    "v2.tpl_required": {"zh": "必备单据（例：发票:交通票:1, 银行回单:回单:1）", "en": "Required docs (e.g. invoice:Travel ticket:1)"},
    "v2.tpl_attach_mode": {"zh": "附单关联", "en": "Attachment rule"},
    "v2.tpl_attach_auto": {"zh": "同组非发票随附", "en": "Attach non-invoice docs in group"},
    "v2.tpl_attach_manual": {"zh": "仅手动指定", "en": "Manual only"},
    "v2.tpl_buyer": {"zh": "固定抬头", "en": "Fixed buyer"},
    "v2.tpl_project": {"zh": "费用归属", "en": "Cost center"},
    "v2.tpl_save": {"zh": "保存模板", "en": "Save template"},
    "v2.tpl_cancel": {"zh": "取消", "en": "Cancel"},
    "v2.tpl_summary": {"zh": "命中 {n} 份 · 合计 ¥{m}", "en": "{n} hit(s) · total ¥{m}"},
    "v2.tpl_missing": {"zh": "缺件：{list}", "en": "Missing: {list}"},
    "v2.tpl_too_wide": {"zh": "口径过宽（命中 {n} 份），建议补充关键词或往来方", "en": "Too broad ({n} hits); add keywords or counterparties"},
    "v2.tpl_preview_done": {"zh": "已套用「{name}」：命中 {n} 份，已填入勾选表", "en": "Applied \"{name}\": {n} hit(s), loaded into selection"},
    "v2.tpl_preview_empty": {"zh": "按当前口径没有命中单据", "en": "No documents match this template"},
    "v2.tpl_del_confirm": {"zh": "确定删除模板「{name}」？已生成的清单与报销包不受影响。", "en": "Delete template \"{name}\"? Existing checklists and packs are unaffected."},
    "v2.tpl_saved": {"zh": "模板已保存", "en": "Template saved"},
    "v2.tpl_deleted": {"zh": "模板已删除", "en": "Template deleted"},
    # 第二刀：套用结果页校验条与例外放行留痕
    "v2.tpl_check_ok": {"zh": "必备单据齐备", "en": "Required documents complete"},
    "v2.tpl_check_missing": {"zh": "缺件：{list}", "en": "Missing: {list}"},
    "v2.tpl_check_dup": {"zh": "疑似重复 {n} 份", "en": "{n} suspected duplicate(s)"},
    "v2.tpl_check_review": {"zh": "需人工核对 {n} 份", "en": "{n} item(s) need review"},
    "v2.tpl_exception": {"zh": "例外放行", "en": "Exception override"},
    "v2.tpl_exception_ph": {"zh": "填写例外放行原因（必填，随清单/报销包留痕）", "en": "Reason for override (required, recorded in exports)"},
    "v2.tpl_exception_save": {"zh": "登记留痕", "en": "Record override"},
    "v2.tpl_exception_need": {"zh": "请先勾选「例外放行」并填写原因", "en": "Check override and enter a reason first"},
    "v2.tpl_exception_done": {"zh": "已登记例外放行并随交付留痕", "en": "Override recorded and will be attached to exports"},
    "v2.tpl_exception_logged": {"zh": "已留痕 {n} 条例外放行", "en": "{n} override(s) recorded"},
    "v2.tpl_exception_title": {"zh": "例外放行说明", "en": "Exception override notes"},
    # 第三刀：提交口径与输出偏好注入
    "v2.tpl_note_tpl": {"zh": "备注模板（可用 {月份} {份数} {金额} {事项} {抬头} {费用归属}）", "en": "Note template (placeholders: {month} {count} {amount} {event} {buyer} {project})"},
    "v2.tpl_title_tpl": {"zh": "打印页标题模板（同上占位符，留空自动生成）", "en": "Print page title template (same placeholders; auto when blank)"},
    "v2.tpl_output": {"zh": "输出偏好", "en": "Export preferences"},
    "v2.tpl_out_html": {"zh": "A4 打印页", "en": "A4 print page"},
    "v2.tpl_out_xlsx": {"zh": "对账表 xlsx", "en": "Reconciliation xlsx"},
    "v2.tpl_out_csv": {"zh": "台账 CSV", "en": "Ledger CSV"},
    "v2.tpl_out_enc": {"zh": "加密打包（导出时须填密码）", "en": "Encrypt pack (password required on export)"},
    "v2.tpl_submission": {"zh": "提交口径：{list}", "en": "Submission: {list}"},
    "v2.tpl_enc_need": {"zh": "该模板设为加密打包，请填写至少 6 位密码（不会明文降级）", "en": "This template requires encryption; enter a password of at least 6 characters"},
    "v2.tpl_not_found": {"zh": "未找到该模板", "en": "Template not found"},
    # 主模块体积腾挪：长说明词条集中托管，合并后 V2_STRINGS 内容不变
    "v2.share_pwd_tip": {"zh": "AES 加密包；密码不会保存，请务必牢记，收件人需用 7-Zip / WinRAR 等支持 AES 的工具解压。加密组件缺失时会直接报错，不会生成无密码包。", "en": "AES-encrypted ZIP; the password is not stored, so keep it safe. Recipients need an AES-capable tool such as 7-Zip or WinRAR. If the encryption component is missing, creation fails and never falls back to an unencrypted ZIP."},
    "v2.rule_intro": {"zh": "按发送人 / 群名、文件类型、时间条件把微信接收文件归档到指定子目录；只复制副本，不改动源文件。仅当用户手动勾选「扫描后执行」时，才会按该规则复制副本。", "en": "Archive received WeChat files into subfolders by sender/group, file type and date. Only copies are made; source files stay untouched. Optional post-scan copy rules run only when explicitly enabled by the user."},
    "v2.vault_intro": {"zh": "用密码把敏感文件加密存到本地保险箱。密码不落盘，密钥仅驻留内存；锁定后磁盘上无明文文件名。只处理归档副本，不改动源文件。", "en": "Encrypt sensitive files into a local vault with a password. The password is never stored and the key lives only in memory; when locked, no plaintext filenames remain on disk. Only archive copies are used; source files are untouched."},
    "v2.inv_hint": {"zh": "扫描归档副本，自动识别发票、银行回单、合同与对账单，提取金额、日期、业务编号与往来单位；按业务键查重、按月与往来方汇总，可一键打包成报销包。只读取副本，不动源文件。", "en": "Scan archived copies to detect invoices, bank receipts, contracts and statements, extracting amount, date, business number and parties. Deduplicate by business key, summarize by month/party, and pack a reimbursement ZIP. Read-only; source files are untouched."},
    "v2.undo_confirm": {"zh": "确定撤销选中的 {n} 条归档？\n\n归档副本将移入应用回收站（可恢复），台账状态回退并留痕；微信源文件不受影响。\n{list}", "en": "Undo {n} archive record(s)?\n\nArchived copies move to the app Recycle Bin (restorable), ledger status rolls back with an audit trail; WeChat source files are untouched.\n{list}"},
    "v2.alias_intro": {"zh": "把联系人/群名、项目及其别名保存在本地，用于解释「发送人/项目」线索；不读取微信加密数据库，置信度仅供人工核对。", "en": "Store contacts, groups, projects and their aliases locally to explain sender/project clues. We never read the encrypted WeChat database; confidence is only a hint for manual review."},
}

MONTH_CURRENT = "current"
ATTACH_MODES = ("auto", "manual")
OUTPUT_KEYS = ("print_html", "xlsx", "csv", "encrypt")
EXCLUDED_STATUSES = ("submitted", "reimbursed", "excluded")
EXC_VERSION = 1
MAX_EXCEPTIONS = 200
MAX_REASON = 200
EXC_LOCK = threading.RLock()
_MONTH_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
_CTRL_RE = re.compile(r"[\x00-\x1f\x7f]")


def _now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _current_month(month_now=None):
    if month_now:
        return str(month_now)[:7]
    return datetime.now().strftime("%Y-%m")


def _clean_text(value, limit=MAX_TEXT):
    s = _CTRL_RE.sub("", str(value or "")).strip()
    return s[:limit]


def _clean_list(value, limit, item_limit=MAX_TEXT):
    if not isinstance(value, (list, tuple)):
        return []
    out, seen = [], set()
    for v in value:
        s = _clean_text(v, item_limit)
        if s and s.lower() not in seen:
            seen.add(s.lower())
            out.append(s)
            if len(out) >= limit:
                break
    return out


def _clean_number(value):
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        return None
    try:
        f = float(str(value).replace(",", "").strip())
    except (TypeError, ValueError):
        return None
    if f < 0 or f != f or f in (float("inf"), float("-inf")):
        return None
    return round(f, 2)


def _default_output():
    return {"print_html": True, "xlsx": True, "csv": False, "encrypt": False}


def default_templates():
    """三个轻量示例模板，默认停用，不替用户预设业务归属。"""
    base = {
        "attach_mode": "auto",
        "buyer": "", "project": "", "note_tpl": "", "title_tpl": "",
        "required_docs": [], "output": _default_output(),
        "months": MONTH_CURRENT, "keywords": [], "sellers": [],
        "doc_types": [], "amount_min": None, "amount_max": None,
        "enabled": False,
    }
    specs = (
        ("tpl-default-travel", "差旅报销", "机票", "火车票", "住宿", "打车"),
        ("tpl-default-procure", "项目采购", "采购", "合同", "验收"),
        ("tpl-default-office", "月度办公", "办公", "耗材", "文具"),
    )
    out = []
    for tid, name, *kws in specs:
        t = copy.deepcopy(base)
        t.update({"id": tid, "name": name, "keywords": list(kws),
                  "created_at": "", "updated_at": ""})
        out.append(t)
    return out


def normalize_template(raw, existing=None):
    """白名单清洗并校验模板字段，返回 (tpl, err)。"""
    if not isinstance(raw, dict):
        return None, "模板内容必须为对象"
    src = dict(existing or {})
    name = _clean_text(raw.get("name", src.get("name", "")), 40)
    if not name:
        return None, "请填写事项名称"
    t = copy.deepcopy(src)
    t["id"] = str(src.get("id") or raw.get("id") or "") or ("tpl-" + secrets.token_hex(6))
    t["name"] = name

    months = _clean_text(raw.get("months", src.get("months", MONTH_CURRENT)), 16)
    if months and months != MONTH_CURRENT and not _MONTH_RE.match(months):
        return None, "月份范围格式应为 YYYY-MM 或 current"
    t["months"] = months or MONTH_CURRENT

    t["keywords"] = _clean_list(raw.get("keywords", src.get("keywords", [])),
                                MAX_KEYWORDS, 40)
    t["sellers"] = _clean_list(raw.get("sellers", src.get("sellers", [])),
                               MAX_KEYWORDS, 48)
    doc_types = _clean_list(raw.get("doc_types", src.get("doc_types", [])),
                            len(invoice.DOC_TYPES), 24)
    bad_types = [d for d in doc_types if d not in invoice.DOC_TYPES]
    if bad_types:
        return None, "未知单据类型：" + ", ".join(bad_types)
    t["doc_types"] = doc_types

    amin = _clean_number(raw.get("amount_min", src.get("amount_min")))
    amax = _clean_number(raw.get("amount_max", src.get("amount_max")))
    if amin is not None and amax is not None and amin > amax:
        return None, "金额下限不能大于上限"
    t["amount_min"] = amin
    t["amount_max"] = amax

    req = raw.get("required_docs", src.get("required_docs", []))
    if not isinstance(req, (list, tuple)):
        return None, "必备单据清单格式错误"
    clean_req, seen = [], set()
    for item in req[:MAX_REQUIRED_DOCS]:
        if not isinstance(item, dict):
            return None, "必备单据条目格式错误"
        dt = _clean_text(item.get("doc_type"), 24)
        if dt not in invoice.DOC_TYPES:
            return None, "必备单据类型不合法"
        label = _clean_text(item.get("label"), 24) or invoice.DOC_TYPE_ZH.get(dt, dt)
        try:
            mn = int(item.get("min", 1))
        except (TypeError, ValueError):
            return None, "必备单据份数必须为整数"
        if mn < 1 or mn > 99:
            return None, "必备单据份数须在 1–99 之间"
        key = (dt, label)
        if key not in seen:
            seen.add(key)
            clean_req.append({"doc_type": dt, "label": label, "min": mn})
    t["required_docs"] = clean_req

    mode = _clean_text(raw.get("attach_mode", src.get("attach_mode", "auto")), 12)
    if mode not in ATTACH_MODES:
        return None, "附单关联方式不合法"
    t["attach_mode"] = mode

    for key in ("buyer", "project", "note_tpl", "title_tpl"):
        t[key] = _clean_text(raw.get(key, src.get(key, "")), MAX_TEXT)

    out = raw.get("output", src.get("output", {}))
    if not isinstance(out, dict):
        return None, "输出偏好格式错误"
    t["output"] = {k: bool(out.get(k, _default_output()[k])) for k in OUTPUT_KEYS}

    t["enabled"] = bool(raw.get("enabled", src.get("enabled", False)))
    t.setdefault("created_at", _now())
    t["updated_at"] = _now()
    return t, None


def load_templates(path):
    """读取模板清单；文件缺失、损坏或结构非法则回退默认模板，绝不抛异常。"""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict) or data.get("version") != TEMPLATE_VERSION:
            return default_templates()
        raw_items = data.get("templates")
        if not isinstance(raw_items, list):
            return default_templates()
        out, seen = [], set()
        for raw in raw_items[:MAX_TEMPLATES]:
            t, err = normalize_template(raw)
            if err or not isinstance(raw, dict):
                continue
            tid = str(raw.get("id") or "")
            if tid in seen:
                continue
            seen.add(tid)
            t["created_at"] = str(raw.get("created_at") or "")
            t["updated_at"] = str(raw.get("updated_at") or "")
            out.append(t)
        return out
    except Exception:
        return default_templates()


def save_templates(templates, path):
    """原子写模板清单，返回是否成功。"""
    try:
        d = os.path.dirname(path)
        os.makedirs(d, exist_ok=True)
        if os.name != "nt":
            try:
                os.chmod(d, 0o700)
            except OSError:
                pass
        payload = {"version": TEMPLATE_VERSION, "templates": templates[:MAX_TEMPLATES]}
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


def upsert_template(templates, raw, path, tid=None):
    """新建或更新模板，返回 (templates, tpl, err)。"""
    with TEMPLATES_LOCK:
        items = copy.deepcopy(templates)
        existing = None
        if tid:
            for x in items:
                if x.get("id") == tid:
                    existing = x
                    break
            if existing is None:
                return templates, None, "未找到该模板"
        else:
            if len(items) >= MAX_TEMPLATES:
                return templates, None, "模板数量已达上限 %d" % MAX_TEMPLATES
            incoming_id = str(raw.get("id") or "") if isinstance(raw, dict) else ""
            if incoming_id:
                for x in items:
                    if x.get("id") == incoming_id:
                        existing = x
                        break
        tpl, err = normalize_template(raw, existing)
        if err:
            return templates, None, err
        if existing is not None:
            existing.clear()
            existing.update(tpl)
        else:
            items.append(tpl)
        if not save_templates(items, path):
            return templates, None, "模板保存失败"
        return items, tpl, None


def delete_template(templates, tid, path):
    """删除模板，返回 (templates, err)。"""
    with TEMPLATES_LOCK:
        items = [copy.deepcopy(x) for x in templates if x.get("id") != tid]
        if len(items) == len(templates):
            return templates, "未找到该模板"
        if not save_templates(items, path):
            return templates, "模板保存失败"
        return items, None


def toggle_template(templates, tid, enabled, path):
    """启停模板，返回 (templates, err)。"""
    with TEMPLATES_LOCK:
        items = copy.deepcopy(templates)
        for x in items:
            if x.get("id") == tid:
                x["enabled"] = bool(enabled)
                x["updated_at"] = _now()
                if not save_templates(items, path):
                    return templates, "模板保存失败"
                return items, None
        return templates, "未找到该模板"


def _filters_active(tpl):
    return bool(tpl.get("keywords") or tpl.get("sellers") or tpl.get("doc_types")
                or tpl.get("amount_min") is not None or tpl.get("amount_max") is not None
                or (tpl.get("months") not in ("", MONTH_CURRENT)))


def match_candidates(records, tpl, month_now=None, closed_months=None):
    """按模板口径筛出建议候选，返回 (candidates, meta)。纯计算、不猜测归属。

    closed_months 为已封账月份集合（默认 None 不排除任何月份）；命中已封账月份
    的单据不进入候选，仅计入 meta["closed_excluded"]，追加须先解封。
    """
    led = invoice.ledger(records)
    active = [x for x in led["items"]
              if not x["undone"] and x["status"] not in EXCLUDED_STATUSES]
    months = tpl.get("months") or MONTH_CURRENT
    target_month = _current_month(month_now) if months == MONTH_CURRENT else months
    kws = [k.lower() for k in (tpl.get("keywords") or [])]
    sellers = [s.lower() for s in (tpl.get("sellers") or [])]
    doc_types = set(tpl.get("doc_types") or [])
    amin, amax = tpl.get("amount_min"), tpl.get("amount_max")
    closed_set = set(closed_months or [])
    out, dup_count, closed_excluded = [], 0, 0
    for x in active:
        if target_month and x.get("month") != target_month:
            continue
        if x.get("month") in closed_set:
            closed_excluded += 1
            continue
        if doc_types and x.get("doc_type") not in doc_types:
            continue
        if sellers and str(x.get("seller") or "").strip().lower() not in sellers:
            continue
        if kws:
            hay = " ".join(str(x.get(k) or "") for k in ("name", "seller", "note", "path")).lower()
            if not any(k in hay for k in kws):
                continue
        amt = invoice._amount_of(x)
        if amin is not None and amt < amin:
            continue
        if amax is not None and amt > amax:
            continue
        if x.get("dup_of"):
            dup_count += 1
            continue
        out.append(x)
    return out, {
        "month_now": target_month,
        "filters_active": _filters_active(tpl),
        "too_wide": (not _filters_active(tpl)) and len(out) > WIDE_HIT_LIMIT,
        "duplicate_count": dup_count,
        "review_count": sum(1 for x in out if x.get("needs_review")),
        "closed_excluded": closed_excluded,
    }


def template_check(tpl, candidates, meta=None):
    """必备单据计数校验与异常提示，只提示不阻断。"""
    need_by_type = {}
    for item in tpl.get("required_docs") or []:
        dt = item.get("doc_type")
        need_by_type[dt] = max(need_by_type.get(dt, 0), int(item.get("min", 1)))
    have_by_type = {}
    for x in candidates:
        dt = x.get("doc_type")
        have_by_type[dt] = have_by_type.get(dt, 0) + 1
    rows, missing = [], []
    for item in tpl.get("required_docs") or []:
        dt = item.get("doc_type")
        need = need_by_type.get(dt, 1)
        have = have_by_type.get(dt, 0)
        row = {"label": item.get("label", invoice.DOC_TYPE_ZH.get(dt, dt)),
               "doc_type": dt, "need": need, "have": have, "ok": have >= need}
        rows.append(row)
        if not row["ok"]:
            missing.append(row)
    meta = meta or {}
    duplicate_count = int(meta.get("duplicate_count") or 0)
    review_count = int(meta.get("review_count") or sum(
        1 for x in candidates if x.get("needs_review")))
    return {
        "ok": not missing,
        "items": rows,
        "missing": missing,
        "duplicate_count": duplicate_count,
        "review_count": review_count,
        "need_attention": bool(missing or duplicate_count or review_count),
    }


def _brief(rec):
    return {
        "path": rec.get("path", ""), "name": rec.get("name", ""),
        "amount": invoice._amount_of(rec), "date": rec.get("date", ""),
        "month": rec.get("month", ""), "doc_type": rec.get("doc_type", ""),
        "seller": rec.get("seller", ""), "number": rec.get("number", ""),
        "status": rec.get("status", "pending"), "group": rec.get("group", ""),
    }


def preview_template(templates, tid, records, month_now=None, exceptions=None,
                     closed_months=None):
    """生成单模板套用预览（命中候选 + 校验条 + 例外留痕 + 合计）。"""
    tpl = None
    for x in templates:
        if x.get("id") == tid:
            tpl = x
            break
    if tpl is None:
        return {"ok": False, "error": "未找到该模板"}
    cands, meta = match_candidates(records, tpl, month_now=month_now,
                                   closed_months=closed_months)
    check = template_check(tpl, cands, meta)
    paths = {x.get("path") for x in cands}
    excs = matching_exceptions(exceptions or [], paths)
    total = round(sum(invoice._amount_of(x) for x in cands), 2)
    return {
        "ok": True,
        "template": tpl,
        "candidates": [_brief(x) for x in cands],
        "count": len(cands),
        "total_amount": total,
        "check": check,
        "exceptions": excs,
        "too_wide": meta["too_wide"],
        "closed_excluded": meta.get("closed_excluded", 0),
        "month_now": meta["month_now"],
    }


def template_summaries(templates, records, month_now=None, closed_months=None):
    """模板列表视图：每项带本月命中数、主单据合计、缺件与口径过宽提示。"""
    out = []
    for tpl in templates:
        cands, meta = match_candidates(records, tpl, month_now=month_now,
                                       closed_months=closed_months)
        check = template_check(tpl, cands, meta)
        out.append({
            "id": tpl.get("id"), "name": tpl.get("name"),
            "enabled": bool(tpl.get("enabled")),
            "hit_count": len(cands),
            "total_amount": round(sum(invoice._amount_of(x) for x in cands), 2),
            "missing": check["missing"],
            "too_wide": meta["too_wide"],
            "closed_excluded": meta.get("closed_excluded", 0),
            "updated_at": tpl.get("updated_at", ""),
        })
    return out


def api_list(path, records, closed_months=None):
    """模板列表视图（供 Web 路由调用）。"""
    tpls = load_templates(path)
    return {"ok": True, "templates": tpls,
            "summaries": template_summaries(tpls, records,
                                            closed_months=closed_months)}


def api_preview(tid, path, records):
    """单模板套用预览（供 Web 路由调用）。"""
    return preview_template(load_templates(path), tid, records)


def api_save(data, path, tid=None):
    """新建/更新模板（供 Web 路由调用）。"""
    items, tpl, err = upsert_template(load_templates(path), data, path, tid=tid)
    return {"ok": not err, "error": err,
            "template": tpl, "templates": items if not err else None}


def api_delete(tid, path):
    """删除模板（供 Web 路由调用）。"""
    items, err = delete_template(load_templates(path), tid, path)
    return {"ok": not err, "error": err, "templates": items if not err else None}


def api_toggle(tid, enabled, path):
    """启停模板（供 Web 路由调用）。"""
    items, err = toggle_template(load_templates(path), tid, enabled, path)
    return {"ok": not err, "error": err, "templates": items if not err else None}


# ---------------- 第二刀：例外放行登记与留痕 ----------------

def exc_path_of(tpl_path):
    """例外放行状态文件与模板清单同目录，随沙箱 TPL_PATH 自动重定向。"""
    return os.path.join(os.path.dirname(str(tpl_path)), "reimburse_exceptions.json")


def _clean_exc(raw):
    if not isinstance(raw, dict):
        return None
    reason = _clean_text(raw.get("reason"), MAX_REASON)
    paths = _clean_list(raw.get("paths"), 100, 600)
    if not reason or not paths:
        return None
    return {
        "id": _clean_text(raw.get("id"), 40) or ("exc-" + secrets.token_hex(6)),
        "template_id": _clean_text(raw.get("template_id"), 60),
        "template_name": _clean_text(raw.get("template_name"), 40),
        "missing": _clean_list(raw.get("missing"), 12, 60),
        "reason": reason,
        "paths": paths,
        "created_at": _clean_text(raw.get("created_at"), 24) or _now(),
    }


def load_exceptions(path):
    """读取例外放行留痕；文件缺失、损坏或结构非法则返回空列表，绝不抛异常。"""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict) or data.get("version") != EXC_VERSION:
            return []
        raw_items = data.get("exceptions")
        if not isinstance(raw_items, list):
            return []
        out, seen = [], set()
        for raw in raw_items[:MAX_EXCEPTIONS]:
            exc = _clean_exc(raw)
            if exc and exc["id"] not in seen:
                seen.add(exc["id"])
                out.append(exc)
        return out
    except Exception:
        return []


def save_exceptions(items, path):
    """原子写例外放行留痕，返回是否成功。"""
    try:
        d = os.path.dirname(path)
        os.makedirs(d, exist_ok=True)
        if os.name != "nt":
            try:
                os.chmod(d, 0o700)
            except OSError:
                pass
        payload = {"version": EXC_VERSION, "exceptions": items[:MAX_EXCEPTIONS]}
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


def normalize_exception(raw, allowed_paths=None, template=None):
    """校验并清洗单条例外放行登记，返回 (exc, err)。"""
    if not isinstance(raw, dict):
        return None, "例外放行内容格式错误"
    reason = _clean_text(raw.get("reason"), MAX_REASON)
    if not reason:
        return None, "请填写例外放行原因"
    paths = _clean_list(raw.get("paths"), 100, 600)
    if not paths:
        return None, "请选择涉及的单据"
    if allowed_paths is not None and not set(paths).issubset(set(allowed_paths)):
        return None, "涉及单据不属于当前模板命中候选"
    tpl = template or {}
    return {
        "id": "exc-" + secrets.token_hex(6),
        "template_id": _clean_text(raw.get("template_id"), 60),
        "template_name": _clean_text(tpl.get("name") or raw.get("template_name"), 40),
        "missing": _clean_list(raw.get("missing"), 12, 60),
        "reason": reason,
        "paths": paths,
        "created_at": _now(),
    }, None


def add_exception(raw, path, templates, records, month_now=None, closed_months=None):
    """登记例外放行：原因必填、路径须属于当前模板命中候选，返回 (items, exc, err)。"""
    with EXC_LOCK:
        tid = str((raw or {}).get("template_id") or "") if isinstance(raw, dict) else ""
        tpl = next((x for x in templates if x.get("id") == tid), None)
        if tpl is None:
            return load_exceptions(path), None, "未找到该模板"
        cands, _ = match_candidates(records, tpl, month_now=month_now,
                                    closed_months=closed_months)
        allowed = {x.get("path") for x in cands}
        exc, err = normalize_exception(raw, allowed_paths=allowed, template=tpl)
        if err:
            return load_exceptions(path), None, err
        items = load_exceptions(path) + [exc]
        if len(items) > MAX_EXCEPTIONS:
            items = items[-MAX_EXCEPTIONS:]
        if not save_exceptions(items, path):
            return load_exceptions(path), None, "例外放行保存失败"
        return items, exc, None


def matching_exceptions(excs, paths):
    """筛出与本次勾选/候选路径有交集的例外放行记录，供交付物留痕。"""
    targets = {str(p) for p in (paths or []) if p}
    if not targets:
        return []
    out = []
    for e in excs or []:
        hit = [p for p in (e.get("paths") or []) if p in targets]
        if hit:
            out.append({
                "id": e.get("id", ""), "template_id": e.get("template_id", ""),
                "template_name": e.get("template_name", ""),
                "missing": e.get("missing") or [], "reason": e.get("reason", ""),
                "created_at": e.get("created_at", ""), "paths": hit,
                "count": len(hit),
            })
    return out


def exception_html(excs):
    """生成独立的 A4 例外放行说明页（无外链、无脚本、全转义）。"""
    esc = invoice._html_safe
    parts = [
        "<!DOCTYPE html><html lang=\"zh-CN\"><head><meta charset=\"utf-8\">",
        "<title>例外放行说明</title><style>",
        "@page{size:A4 portrait;margin:14mm}"
        "body{font-family:'Microsoft YaHei','PingFang SC',SimSun,sans-serif;"
        "color:#1f2937;font-size:11px;line-height:1.5;margin:0}",
        "h1{font-size:18px;margin:0 0 6px;color:#16365c}",
        ".meta{color:#5b6b7c;margin-bottom:12px}",
        "table{width:100%;border-collapse:collapse;table-layout:fixed}"
        "th,td{border:1px solid #cbd5e1;padding:5px 6px;word-break:break-all;"
        "vertical-align:top;text-align:left}"
        "th{background:#d9e2f3;font-weight:600;color:#16365c}"
        "tr{page-break-inside:avoid}",
        "</style></head><body><h1>例外放行说明</h1>",
        "<div class=\"meta\">登记时间：%s　｜　共 %d 条留痕；"
        "缺件或异常仅作提示，由用户显式登记原因后随交付附带，不改写单据状态。</div>"
        % (esc(_now()), len(excs or [])),
        "<table><thead><tr><th>#</th><th>事项模板</th><th>缺件 / 异常</th>"
        "<th>放行原因</th><th>登记时间</th><th>涉及份数</th></tr></thead><tbody>",
    ]
    for i, e in enumerate(excs or [], 1):
        missing = e.get("missing") or []
        miss = "、".join(str(x) for x in missing) if isinstance(missing, list) else str(missing)
        parts.append("<tr><td>%d</td><td>%s</td><td>%s</td><td>%s</td>"
                     "<td>%s</td><td>%d</td></tr>" % (
                         i, esc(e.get("template_name") or ""), esc(miss),
                         esc(e.get("reason") or ""), esc(e.get("created_at") or ""),
                         len(e.get("paths") or [])))
    parts.append("</tbody></table></body></html>")
    return "\n".join(parts)


def api_preview(tid, path, records, exc_path=None, closed_months=None):
    """单模板套用预览（供 Web 路由调用）。"""
    excs = load_exceptions(exc_path) if exc_path else []
    d = preview_template(load_templates(path), tid, records, exceptions=excs,
                         closed_months=closed_months)
    if d.get("ok"):
        d["submission"] = submission_of(d["template"], records)
    return d


def api_exception(data, tpl_path, exc_path, records, closed_months=None):
    """登记例外放行（供 Web 路由调用）。"""
    items, exc, err = add_exception(data, exc_path, load_templates(tpl_path),
                                    records, closed_months=closed_months)
    return {"ok": not err, "error": err, "exception": exc,
            "exceptions": items if not err else None}


ROUTES = (
    "/api/reimburse/templates",
    "/api/reimburse/templates/preview",
    "/api/reimburse/templates/exceptions",
    "/api/reimburse/templates/save",
    "/api/reimburse/templates/delete",
    "/api/reimburse/templates/toggle",
    "/api/reimburse/templates/exception",
)


def _closed_months_of(tpl_path):
    """延迟读取已封账月份集合（避免 monthly_close 与模板模块的循环导入）。"""
    try:
        import monthly_close
        return monthly_close.load_closed_months(tpl_path)
    except Exception:
        return set()


def api_dispatch(method, path, params, tpl_path, exc_path, records_fn):
    """事项模板与例外放行统一路由派发（供 wechat_manager.Handler 调用）。"""
    if path not in ROUTES:
        return {"ok": False, "error": "未知接口"}
    if path == "/api/reimburse/templates/exceptions":
        return {"ok": True, "exceptions": load_exceptions(exc_path)}
    closed = _closed_months_of(tpl_path)
    if method == "GET":
        if path == "/api/reimburse/templates":
            return api_list(tpl_path, records_fn(), closed_months=closed)
        if path == "/api/reimburse/templates/preview":
            return api_preview((params.get("id") or [""])[0], tpl_path,
                               records_fn(), exc_path, closed_months=closed)
    else:
        if path == "/api/reimburse/templates/save":
            return api_save(params, tpl_path, tid=str(params.get("id") or "") or None)
        if path == "/api/reimburse/templates/delete":
            return api_delete(str(params.get("id") or ""), tpl_path)
        if path == "/api/reimburse/templates/toggle":
            return api_toggle(str(params.get("id") or ""), bool(params.get("enabled")), tpl_path)
        if path == "/api/reimburse/templates/exception":
            return api_exception(params, tpl_path, exc_path, records_fn(),
                                 closed_months=closed)
    return {"ok": False, "error": "未知接口"}


# ---------------- 第三刀：提交口径与输出偏好注入 ----------------

_PLACEHOLDER_RE = re.compile(r"\{([^{}]{1,12})\}")
_PLACEHOLDER_ALIASES = {"month": "月份", "count": "份数", "amount": "金额",
                        "event": "事项", "buyer": "抬头", "project": "费用归属"}
_OUTPUT_LABELS = (("print_html", "A4打印页"), ("xlsx", "对账表"),
                  ("csv", "台账CSV"), ("encrypt", "加密包"))


def render_placeholders(text, ctx):
    """仅替换白名单占位符（中英别名），未知占位符原样保留，全量清洗控制字符。"""
    s = _clean_text(text, MAX_TEXT)
    if not s:
        return ""
    return _clean_text(_PLACEHOLDER_RE.sub(
        lambda m: str(ctx.get(_PLACEHOLDER_ALIASES.get(m.group(1), m.group(1)),
                              m.group(0))), s), MAX_TEXT)


def submission_of(tpl, records=None, month_now=None):
    """由模板生成提交口径；只做文本渲染，不改写单据也不扩大授权。"""
    if not isinstance(tpl, dict):
        return None
    recs = records or []
    months = str(tpl.get("months") or MONTH_CURRENT)
    month = months if _MONTH_RE.match(months) else _current_month(month_now)
    amount = round(sum(invoice._amount_of(x) for x in recs), 2)
    ctx = {
        "月份": month,
        "份数": str(len(recs)),
        "金额": "%.2f" % amount,
        "事项": _clean_text(tpl.get("name"), 40),
        "抬头": _clean_text(tpl.get("buyer"), MAX_TEXT),
        "费用归属": _clean_text(tpl.get("project"), MAX_TEXT),
    }
    title_tpl = _clean_text(tpl.get("title_tpl"), MAX_TEXT)
    title = render_placeholders(title_tpl, ctx) if title_tpl else (
        (ctx["月份"] + " " if ctx["月份"] else "") + ctx["事项"] + "报销汇总")
    out = tpl.get("output") if isinstance(tpl.get("output"), dict) else {}
    mode = tpl.get("attach_mode")
    return {
        "template_id": _clean_text(tpl.get("id"), 60),
        "template_name": ctx["事项"],
        "event": ctx["事项"],
        "buyer": ctx["抬头"],
        "project": ctx["费用归属"],
        "note": render_placeholders(tpl.get("note_tpl"), ctx),
        "title": title,
        "output": {k: bool(out.get(k, _default_output()[k])) for k in OUTPUT_KEYS},
        "attach_mode": mode if mode in ATTACH_MODES else "auto",
        "month": month,
        "count": len(recs),
    }


def submission_from_id(tid, tpl_path, records=None, month_now=None):
    """按模板 ID 重算提交口径：None=未指定，{}=模板不存在。"""
    tid = _clean_text(tid, 60)
    if not tid:
        return None
    for t in load_templates(tpl_path):
        if t.get("id") == tid:
            return submission_of(t, records, month_now=month_now)
    return {}


def submission_text(submission):
    """生成随包留存的纯文本提交口径说明（无外链、控制字符清洗）。"""
    if not submission:
        return ""
    lines = ["提交口径", "=" * 20]
    for label, key in (("事项模板", "template_name"), ("报销事项", "event"),
                       ("固定抬头", "buyer"), ("费用归属", "project"),
                       ("备注口径", "note"), ("附单关联", "attach_mode"),
                       ("月份", "month")):
        val = _clean_text(submission.get(key), MAX_TEXT)
        if val:
            lines.append("%s：%s" % (label, val))
    out = submission.get("output") if isinstance(submission.get("output"), dict) else {}
    prefs = [label for key, label in _OUTPUT_LABELS if out.get(key)]
    lines.append("输出偏好：%s" % ("、".join(prefs) if prefs else "无"))
    lines.append("说明：提交口径由事项模板注入，仅作交付说明，不改写单据状态。")
    return "\n".join(lines) + "\n"


def encrypt_pref_error(submission, password):
    """模板偏好加密时必须提供强密码，绝不静默降级为明文包。"""
    if not submission or not (submission.get("output") or {}).get("encrypt"):
        return None
    if len(str(password or "")) < 6:
        return "该模板设为加密打包，请填写至少 6 位密码（不会明文降级）"
    return None
