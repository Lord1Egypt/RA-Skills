# -*- coding: utf-8 -*-
"""官方导出发送人映射 CSV 导入（P2，纯标准库、零副作用解析层）。

边界：只接受用户自行从微信官方渠道导出、再在浏览器里选择上传的 CSV 文本；
      绝不读取/解密微信本地数据库，绝不抓内存密钥，绝不联网。
产出：alias.normalize_groups 口径的别名组，合并进用户本地 ALIASES，
      作为可解释归属线索（置信度与逐条依据）参与保守推断，手动标注始终优先。
"""
import csv
import io
import os

import alias

MAX_BYTES = 1 << 20      # 1 MiB 文本上限
MAX_ROWS = 2000

# 前端词条
ALIAS_IMPORT_STRINGS = {
    "v2.ai_import": {"zh": "导入官方 CSV", "en": "Import official CSV"},
    "v2.ai_hint": {"zh": "只接受你从微信官方自行导出的联系人/群名映射 CSV；仅作可解释归属线索，不解密聊天数据库。", "en": "Only accepts a contact/group mapping CSV you exported from WeChat officially; used as an explainable clue only, never decrypts the chat database."},
    "v2.ai_done": {"zh": "CSV 导入完成：新增 {a} 组，合并 {m} 组，跳过 {s} 行", "en": "CSV imported: {a} new, {m} merged, {s} skipped"},
    "v2.ai_error": {"zh": "CSV 导入失败：{e}", "en": "CSV import failed: {e}"},
}

_CANON = ("canonical", "sender", "contact", "group", "nickname", "display_name",
          "name", "规范名称", "发送人", "联系人", "群名", "昵称", "姓名")
_ALIASES = ("aliases", "alias", "别名", "备注", "remark", "wechat_id", "微信号", "账号")
_KIND = ("kind", "类型", "category")
_PROJECT = ("project", "项目", "所属项目")
_SPLIT = alias._SPLIT


def _decode(raw):
    """兼容 UTF-8 / UTF-8 BOM / GB18030 文本，拒绝二进制内容。"""
    if isinstance(raw, bytes):
        if len(raw) > MAX_BYTES:
            raise ValueError("csv_too_large")
        if b"\x00" in raw:
            raise ValueError("binary_not_csv")
        for enc in ("utf-8-sig", "gb18030"):
            try:
                return raw.decode(enc)
            except UnicodeDecodeError:
                continue
        raise ValueError("bad_encoding")
    text = str(raw or "")
    if len(text.encode("utf-8")) > MAX_BYTES or "\x00" in text:
        raise ValueError("csv_too_large")
    return text.lstrip("\ufeff")


def _columns(header):
    """识别表头列位；识别不到则返回 None（按无表头两列处理）。"""
    low = [str(x or "").strip().lower() for x in header]
    def find(names):
        for i, h in enumerate(low):
            if h in names:
                return i
        return -1
    c, a, k, p = find(_CANON), find(_ALIASES), find(_KIND), find(_PROJECT)
    if c < 0 and a < 0:
        return None
    return {"canonical": c, "aliases": a, "kind": k, "project": p}


def _kind_of(val):
    v = str(val or "").strip().lower()
    if v in ("project", "项目", "proj"):
        return "project"
    return "contact"


def parse_csv(raw):
    """解析 CSV 文本 → (可合并的别名组列表, 统计 dict)。"""
    text = _decode(raw)
    rows = list(csv.reader(io.StringIO(text)))
    if not rows:
        raise ValueError("empty_csv")
    cols = _columns(rows[0])
    body = rows[1:] if cols is not None else rows
    groups, skipped = [], 0
    for row in body[:MAX_ROWS]:
        if not row or not any(str(x or "").strip() for x in row):
            continue
        if cols is None:
            canonical = str(row[0] or "").strip()
            aliases = [s for x in row[1:] for s in _SPLIT.split(str(x or "")) if s.strip()]
            kind, project = "contact", ""
        else:
            def cell(key):
                i = cols[key]
                return str(row[i] or "").strip() if 0 <= i < len(row) else ""
            canonical = cell("canonical")
            aliases = [x.strip() for x in _SPLIT.split(cell("aliases")) if x.strip()]
            kind = _kind_of(cell("kind"))
            project = cell("project")
        if not canonical:
            skipped += 1
            continue
        groups.append({"kind": kind, "canonical": canonical,
                       "aliases": aliases, "project": project,
                       "note": "官方导出 CSV 导入"})
    clean = alias.normalize_groups(groups)
    return clean, {"parsed": len(groups), "normalized": len(clean),
                   "skipped": skipped, "truncated": len(body) > MAX_ROWS}


def merge_groups(existing, imported):
    """按 (kind, canonical) 合并别名表，保留既有手动标注与顺序。"""
    base = alias.normalize_groups(existing or [])
    index = {}
    for g in base:
        index[(g["kind"], g["canonical"])] = g
    added = merged = 0
    for g in imported:
        if len(base) >= alias.MAX_GROUPS:
            break
        key = (g["kind"], g["canonical"])
        cur = index.get(key)
        if cur is None:
            base.append(g)
            index[key] = g
            added += 1
        else:
            old = list(cur.get("aliases") or [])
            new = [x for x in (g.get("aliases") or []) if x not in old]
            if new:
                cur["aliases"] = (old + new)[:alias.MAX_ALIASES]
                if g.get("project") and not cur.get("project"):
                    cur["project"] = g["project"]
                merged += 1
    return base, {"added": added, "merged": merged}


def _module():
    import wechat_manager as m
    return m


def api_import(raw, mode="merge", m=None):
    """Web 接口：解析、合并/替换并原子写入本地别名表。"""
    m = m or _module()
    try:
        groups, stat = parse_csv(raw)
    except (ValueError, csv.Error) as e:
        return {"ok": False, "error": str(e)}
    if mode == "replace":
        merged = alias.normalize_groups(groups)[:alias.MAX_GROUPS]
        counts = {"added": len(merged), "merged": 0}
    else:
        merged, counts = merge_groups(m.ALIASES, groups)
    ok = m.save_aliases(merged)
    if ok:
        try:
            m.track_event("alias_csv_import", n=counts["added"], m=counts["merged"])
        except Exception:
            pass
    return {"ok": bool(ok), "groups": merged,
            "added": counts["added"], "merged": counts["merged"],
            "skipped": stat["skipped"], "truncated": stat["truncated"]}
