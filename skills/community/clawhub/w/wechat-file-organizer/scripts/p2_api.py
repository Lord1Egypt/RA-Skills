# -*- coding: utf-8 -*-
"""P2 扩展统一路由（腾空间向导 / 别名 CSV / PDF 状态 / 到期提醒与项目视图）。

设计：四个领域模块各自保持纯计算与可注入依赖，本模块只做参数归一与派发；
      鉴权、CSRF、访问令牌、请求体上限仍在 wechat_manager.Handler.guard() 完成，
      新路由不绕过任何既有安全门。词条由 P2_STRINGS 合并注入 V2_STRINGS。
"""
import space_wizard
import alias_import
import pdf_status
import due_reminder

P2_STRINGS = {}
for _mod in (space_wizard, alias_import, pdf_status, due_reminder):
    for _key, _val in vars(_mod).items():
        if _key.endswith("_STRINGS") and isinstance(_val, dict):
            P2_STRINGS.update(_val)

ROUTES = (
    "/api/p2/status",
    "/api/p2/space/preview", "/api/p2/space/confirm", "/api/p2/space/recycle",
    "/api/p2/aliases/import",
    "/api/p2/pdf/status", "/api/p2/pdf/pages",
    "/api/p2/due/list", "/api/p2/views", "/api/p2/views/save",
    "/api/p2/views/delete", "/api/p2/views/apply",
)


def _q(params, key, default=""):
    if not isinstance(params, dict):
        return default
    val = params.get(key)
    if isinstance(val, (list, tuple)):
        return val[0] if val else default
    return val if val is not None else default


def _ocr_ready(m):
    """探测进程内 OCR 引擎是否可用（ocr_engine 返回 (engine, exe)）。

    注意：m.ocr_image 是识别函数而非探测器，无参调用恒返回空串，不能作为 ocr_fn 传入。
    """
    engine = getattr(m, "ocr_engine", None)
    try:
        kind = (engine() or ("", ""))[0] if callable(engine) else ""
    except Exception:
        kind = ""
    return bool(kind)


def dispatch(method, path, params=None, data=None):
    """wechat_manager.Handler 的 /api/p2/* 统一派发入口。"""
    import wechat_manager as m
    if path not in ROUTES:
        return {"ok": False, "error": "unknown_route"}
    if method == "GET":
        if path == "/api/p2/status":
            return {"ok": True,
                    "space": space_wizard.preview(m)["summary"],
                    "pdf": pdf_status.status(ocr_fn=lambda: _ocr_ready(m)),
                    "due": due_reminder.api_due(m)["summary"]}
        if path == "/api/p2/space/preview":
            return space_wizard.preview(m)
        if path == "/api/p2/pdf/status":
            return pdf_status.status(ocr_fn=lambda: _ocr_ready(m))
        if path == "/api/p2/pdf/pages":
            return pdf_status.page_review(_q(params, "path"), m)
        if path == "/api/p2/due/list":
            try:
                window = int(_q(params, "window", 90))
            except (TypeError, ValueError):
                window = 90
            return due_reminder.api_due(m, window=window)
        if path == "/api/p2/views":
            return due_reminder.api_views("GET", path, None, m)
        return {"ok": False, "error": "unknown_route"}

    if method == "POST":
        data = data if isinstance(data, dict) else {}
        if path == "/api/p2/space/confirm":
            return space_wizard.confirm(data.get("keys") or [], m)
        if path == "/api/p2/space/recycle":
            return space_wizard.recycle(data.get("keys") or [],
                                        data.get("confirm_token"), m)
        if path == "/api/p2/aliases/import":
            return alias_import.api_import(data.get("csv"),
                                           data.get("mode", "merge"), m)
        if path.startswith("/api/p2/views/"):
            return due_reminder.api_views("POST", path, data, m)
    return {"ok": False, "error": "unknown_route"}
