# -*- coding: utf-8 -*-
"""
敏感信息打码工具 v5.6.0（治理套件）
=====================================
v5.2：正则+词典双轨识别（身份证/手机号/银行卡/邮箱）
v5.6 治理升级：
  - 规则外置：五类敏感规则移到 references/redact_rules/*.yaml，热插拔、带版本号（对齐 skill-security-checker 模式）
  - 预览清单：打码前先出 preview（命中条数+样例+覆盖位置+规则版本），确认后才执行
  - 可撤销：undo 写 .undo.json，原值本地加密存储，redact undo 可 100% 还原
  - 词典轨道保留：--dict 每行一个敏感词（兼容 v5.2）

设计目标：把「一打码就后悔」变成「先看清单再执行、随时可撤销」，敢于在正式文件上使用。

死规则合规：规则9（自研零API）规则10（轻量不拖累）规则13（undo 为运行时产物不进仓库）规则16（子进程超时由 wps.py 约束）
"""
import sys
import json
import base64
import argparse
import hashlib
from pathlib import Path
from typing import Dict, Any, List, Optional

try:
    from docx import Document
    from docx.shared import RGBColor
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement
except ImportError:
    Document = None

try:
    from redact_rules import RedactRules
except ImportError:
    RedactRules = None

try:
    from wps_error import emit_json
except ImportError:
    def emit_json(ok, error_id=None, elapsed=None, data=None, exit_code=None):
        print(json.dumps({"ok": bool(ok), "error_id": error_id,
                          "elapsed": elapsed, "data": data}, ensure_ascii=False))
        if exit_code is not None:
            sys.exit(exit_code)

# undo 加密使用的本地固定盐（非密钥，仅本地可逆混淆；不联网、不外传）
_UNDO_SALT = b"wps-office-suite-redact-undo-v5.6-local"


# ---------- undo 本地加密（可逆混淆，零外部依赖） ----------

def _undo_key() -> bytes:
    return hashlib.sha256(_UNDO_SALT).digest()


def encrypt_value(value: str) -> str:
    """本地可逆混淆：XOR + base64。目的是不在 .undo.json 里明文存原值。"""
    key = _undo_key()
    raw = value.encode("utf-8")
    enc = bytes(b ^ key[i % len(key)] for i, b in enumerate(raw))
    return base64.b64encode(enc).decode("ascii")


def decrypt_value(token: str) -> str:
    key = _undo_key()
    enc = base64.b64decode(token.encode("ascii"))
    raw = bytes(b ^ key[i % len(key)] for i, b in enumerate(enc))
    return raw.decode("utf-8")


def mask_text(text: str) -> str:
    return "█" * max(1, len(text))


def load_dict(path: Optional[str]) -> List[str]:
    if not path or not Path(path).exists():
        return []
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        return [ln.strip() for ln in f if ln.strip()]


def _merge_matches(matches: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    matches.sort(key=lambda x: (x["start"], -(x["end"] - x["start"]),
                                x.get("priority", 50)))
    merged, last_end = [], -1
    for m in matches:
        if m["start"] >= last_end:
            merged.append(m)
            last_end = m["end"]
    return merged


def find_matches(text: str, dictionary: List[str], engine=None) -> List[Dict[str, Any]]:
    """规则包轨道 + 词典轨道，合并重叠（保留最长）。"""
    if engine is None and RedactRules is not None:
        engine = RedactRules()
    matches = engine.find_matches(text) if engine else []
    for term in dictionary:
        start = 0
        while True:
            idx = text.find(term, start)
            if idx == -1:
                break
            matches.append({"category": "dictionary", "label": "词典命中",
                            "value": term, "start": idx, "end": idx + len(term),
                            "track": "dictionary"})
            start = idx + len(term)
    return _merge_matches(matches)


def _masked_sample(value: str) -> str:
    if len(value) > 4:
        return value[:2] + "*" * max(1, len(value) - 4) + value[-2:]
    return "*" * len(value)


def build_preview(text: str, dictionary: List[str], engine=None,
                  para_offset: Optional[int] = None) -> Dict[str, Any]:
    """预览清单：命中条数 + 按类别统计 + 脱敏样例 + 覆盖位置。"""
    matches = find_matches(text, dictionary, engine)
    by_category: Dict[str, int] = {}
    samples: List[Dict[str, Any]] = []
    for m in matches:
        by_category[m["label"]] = by_category.get(m["label"], 0) + 1
        if len(samples) < 10:
            pos = f"char@{m['start']}"
            if para_offset is not None:
                pos = f"段落{para_offset}@{m['start']}"
            samples.append({"category": m["category"], "label": m["label"],
                            "sample": _masked_sample(m["value"]), "position": pos})
    return {
        "count": len(matches),
        "by_category": by_category,
        "samples": samples,
        "coverage": [{"label": m["label"], "start": m["start"], "end": m["end"]}
                     for m in matches[:100]],
        "matches": matches,
    }


def _rules_version() -> Dict[str, Any]:
    if RedactRules is None:
        return {"engine": "5.6.0", "rule_pack_count": 0}
    info = RedactRules().rules_check()
    return {"rule_pack_count": info.get("rule_pack_count", 0),
            "total_patterns": info.get("total_patterns", 0),
            "engine_version": info.get("engine_version", "5.6.0")}


def build_docx_preview(path: str, dictionary: List[str]) -> Dict[str, Any]:
    if Document is None:
        return {"success": False, "error": "需要 python-docx：pip install python-docx"}
    doc = Document(path)
    engine = RedactRules() if RedactRules else None
    all_matches: List[Dict[str, Any]] = []
    for pi, p in enumerate(doc.paragraphs):
        if not p.text:
            continue
        for m in find_matches(p.text, dictionary, engine):
            m["para"] = pi
            all_matches.append(m)
    by_category: Dict[str, int] = {}
    samples: List[Dict[str, Any]] = []
    for m in all_matches:
        by_category[m["label"]] = by_category.get(m["label"], 0) + 1
        if len(samples) < 10:
            samples.append({"category": m["category"], "label": m["label"],
                            "sample": _masked_sample(m["value"]),
                            "position": f"段落{m.get('para', 0)}@{m['start']}"})
    return {
        "success": True, "file": path, "count": len(all_matches),
        "by_category": by_category, "samples": samples,
        "coverage": [{"label": m["label"], "para": m.get("para", 0),
                      "start": m["start"], "end": m["end"]} for m in all_matches[:100]],
        "rules_version": _rules_version(),
        "_matches": all_matches,
    }


def apply_redaction_docx(path: str, dictionary: List[str], preview: Dict[str, Any] = None) -> Dict[str, Any]:
    if Document is None:
        return {"success": False, "error": "需要 python-docx：pip install python-docx"}
    doc = Document(path)
    by_para: Dict[int, List[Dict[str, Any]]] = {}
    for m in (preview or {}).get("_matches", []):
        by_para.setdefault(m.get("para", 0), []).append(m)
    if not by_para:
        engine = RedactRules() if RedactRules else None
        for pi, p in enumerate(doc.paragraphs):
            if p.text:
                ms = find_matches(p.text, dictionary, engine)
                if ms:
                    by_para[pi] = ms

    total = 0
    manifest: List[Dict[str, Any]] = []
    undo_entries: List[Dict[str, Any]] = []
    for pi, raw in by_para.items():
        if pi >= len(doc.paragraphs):
            continue
        p = doc.paragraphs[pi]
        text = p.text
        matches = _merge_matches(raw)
        base_run = p.runs[0] if p.runs else None
        font_name = base_run.font.name if base_run else None
        for r in list(p.runs):
            r._element.getparent().remove(r._element)
        cursor = 0
        for m in matches:
            if m["start"] > cursor:
                keep = text[cursor:m["start"]]
                run = p.add_run(keep)
                if font_name:
                    run.font.name = font_name
            original = text[m["start"]:m["end"]]
            run = p.add_run(mask_text(original))
            run.font.color.rgb = RGBColor(0, 0, 0)
            rPr = run._element.get_or_add_rPr()
            shd = OxmlElement("w:shd")
            shd.set(qn("w:val"), "clear")
            shd.set(qn("w:color"), "auto")
            shd.set(qn("w:fill"), "000000")
            rPr.append(shd)
            manifest.append({"category": m["category"], "label": m["label"],
                             "track": m["track"], "value": original,
                             "position": f"paragraph{pi}@{m['start']}"})
            undo_entries.append({"para": pi, "start": m["start"], "end": m["end"],
                                 "enc": encrypt_value(original)})
            cursor = m["end"]
            total += 1
        if cursor < len(text):
            run = p.add_run(text[cursor:])
            if font_name:
                run.font.name = font_name

    out = str(Path(path).parent / f"{Path(path).stem}_打码版{Path(path).suffix}")
    doc.save(out)
    return {"success": True, "output": out, "count": total, "manifest": manifest,
            "undo_entries": undo_entries, "kind": "docx"}


def apply_redaction_txt(path: str, dictionary: List[str], preview: Dict[str, Any] = None) -> Dict[str, Any]:
    text = Path(path).read_text(encoding="utf-8", errors="ignore")
    matches = (preview or {}).get("matches") or find_matches(text, dictionary)
    out_text = text
    manifest: List[Dict[str, Any]] = []
    undo_entries: List[Dict[str, Any]] = []
    for m in sorted(matches, key=lambda x: x["start"], reverse=True):
        original = m["value"]
        out_text = out_text[:m["start"]] + mask_text(original) + out_text[m["end"]:]
        manifest.append({"category": m["category"], "label": m["label"],
                         "track": m["track"], "value": original, "position": m["start"]})
        undo_entries.append({"para": -1, "start": m["start"], "end": m["end"],
                             "enc": encrypt_value(original)})
    out = str(Path(path).parent / f"{Path(path).stem}_打码版.txt")
    Path(out).write_text(out_text, encoding="utf-8")
    return {"success": True, "output": out, "count": len(matches), "manifest": manifest,
            "undo_entries": undo_entries, "kind": "txt"}


def write_undo(res: Dict[str, Any], source: str, rules_version: Dict[str, Any]) -> str:
    undo = {
        "version": "5.6.0", "source": str(source), "output": res["output"],
        "kind": res["kind"], "count": res["count"],
        "rules_version": rules_version, "entries": res["undo_entries"],
        "note": "原值以本地混淆加密存储；删除本文件将无法撤销",
    }
    undo_path = res["output"] + ".undo.json"
    Path(undo_path).write_text(json.dumps(undo, ensure_ascii=False, indent=2), encoding="utf-8")
    return undo_path


def cmd_preview(args):
    dictionary = load_dict(args.dict)
    path = Path(args.file)
    if not path.exists():
        emit_json(False, "E003", None, {"error": f"文件不存在：{args.file}"})
        return 1
    suffix = path.suffix.lower()
    if suffix == ".docx":
        result = build_docx_preview(str(path), dictionary)
    elif suffix in (".txt", ".md"):
        result = build_preview(path.read_text(encoding="utf-8", errors="ignore"), dictionary)
        result.update({"success": True, "file": str(path), "rules_version": _rules_version()})
    else:
        emit_json(False, "E015", None, {"error": "仅支持 .docx / .txt / .md"})
        return 1
    result.pop("_matches", None)
    emit_json(result.get("success", False),
              None if result.get("success") else "E014", None, result)
    return 0 if result.get("success") else 1


def cmd_run(args):
    dictionary = load_dict(args.dict)
    path = Path(args.file)
    if not path.exists():
        emit_json(False, "E003", None, {"error": f"文件不存在：{args.file}"})
        return 1
    suffix = path.suffix.lower()
    if suffix == ".docx":
        pv = build_docx_preview(str(path), dictionary)
    elif suffix in (".txt", ".md"):
        pv = build_preview(path.read_text(encoding="utf-8", errors="ignore"), dictionary)
        pv.update({"success": True, "rules_version": _rules_version()})
    else:
        emit_json(False, "E015", None, {"error": "仅支持 .docx / .txt / .md"})
        return 1

    if not args.confirm:
        pv.pop("_matches", None)
        pv["hint"] = "这是预览清单，未执行打码。确认无误后加 --confirm 重跑；撤销信息写 .undo.json"
        emit_json(True, None, None, pv)
        return 0

    res = (apply_redaction_docx(str(path), dictionary, pv) if suffix == ".docx"
           else apply_redaction_txt(str(path), dictionary, pv))
    if not res.get("success"):
        emit_json(False, "E014", None, {"error": res.get("error")})
        return 1

    undo_path = write_undo(res, str(path), pv.get("rules_version", {}))
    if args.manifest:
        Path(args.manifest).write_text(json.dumps(res["manifest"], ensure_ascii=False, indent=2), encoding="utf-8")
    emit_json(True, None, None, {
        "ok": True, "output": res["output"], "count": res["count"],
        "undo_file": undo_path, "by_category": pv.get("by_category", {}),
        "message": f"打码完成，命中 {res['count']} 处；原值已加密存入 {undo_path}",
    })
    return 0


def cmd_undo(args):
    undo_path = Path(args.undo)
    if not undo_path.exists():
        emit_json(False, "E003", None, {"error": f"撤销文件不存在：{args.undo}"})
        return 1
    try:
        undo = json.loads(undo_path.read_text(encoding="utf-8"))
    except Exception as e:
        emit_json(False, "E014", None, {"error": f"撤销文件解析失败：{e}"})
        return 1
    output = Path(undo["output"])
    if not output.exists():
        emit_json(False, "E003", None, {"error": f"打码文件不存在：{output}"})
        return 1
    kind = undo.get("kind", "")
    entries = undo.get("entries", [])
    restored = 0
    if kind == "txt":
        text = output.read_text(encoding="utf-8")
        for e in sorted(entries, key=lambda x: x["start"], reverse=True):
            text = text[:e["start"]] + decrypt_value(e["enc"]) + text[e["end"]:]
            restored += 1
        restore_path = str(output.parent / f"{output.stem.replace('_打码版', '')}_还原版.txt")
        Path(restore_path).write_text(text, encoding="utf-8")
    elif kind == "docx":
        if Document is None:
            emit_json(False, "E002", None, {"error": "需要 python-docx"})
            return 1
        doc = Document(str(output))
        by_para: Dict[int, List[Dict]] = {}
        for e in entries:
            by_para.setdefault(e["para"], []).append(e)
        for pi, es in by_para.items():
            if pi >= len(doc.paragraphs):
                continue
            p = doc.paragraphs[pi]
            text = p.text
            for e in sorted(es, key=lambda x: x["start"], reverse=True):
                text = text[:e["start"]] + decrypt_value(e["enc"]) + text[e["end"]:]
                restored += 1
            for r in list(p.runs):
                r._element.getparent().remove(r._element)
            p.add_run(text)
        restore_path = str(output.parent / f"{output.stem.replace('_打码版', '')}_还原版.docx")
        doc.save(restore_path)
    else:
        emit_json(False, "E014", None, {"error": f"未知打码类型：{kind}"})
        return 1
    emit_json(True, None, None, {
        "ok": True, "restored": restored, "total": len(entries), "output": restore_path,
        "message": f"已还原 {restored}/{len(entries)} 处原值",
    })
    return 0


def main():
    parser = argparse.ArgumentParser(description="敏感信息打码工具 v5.6.0（治理套件）")
    sub = parser.add_subparsers(dest="command", required=True)
    p_prev = sub.add_parser("preview", help="打码前预览清单（不落盘）")
    p_prev.add_argument("--file", required=True)
    p_prev.add_argument("--dict", default="")
    p_prev.set_defaults(func=cmd_preview)
    p_run = sub.add_parser("run", help="执行打码（默认先预览，--confirm 才落盘）")
    p_run.add_argument("--file", required=True)
    p_run.add_argument("--dict", default="")
    p_run.add_argument("--manifest", default="")
    p_run.add_argument("--confirm", action="store_true", help="确认执行（撤销信息写 .undo.json）")
    p_run.set_defaults(func=cmd_run)
    p_undo = sub.add_parser("undo", help="撤销打码，100% 还原原值")
    p_undo.add_argument("--undo", required=True, help=".undo.json 路径")
    p_undo.set_defaults(func=cmd_undo)
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
