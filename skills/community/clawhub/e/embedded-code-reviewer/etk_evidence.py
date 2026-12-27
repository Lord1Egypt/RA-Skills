# -*- coding: utf-8 -*-
"""etk_evidence：嵌入式工具统一证据结构（stdlib only）。

单一来源：embedded/shared/etk_evidence.py
副本：各技能 scripts/ 或 skill 根目录下的同名文件，由
      work/lab/scripts/sync_shared_modules.py 同步。

设计目标：
  1. 每个结论都能落到「来源 + 位置 + 置信度 + 未验证项」；
  2. 文本 / JSON / Markdown / SARIF 四种渲染共用一份数据；
  3. 退出码统一：0 通过、1 有问题、2 用法错误、3 无法判定。
"""
from __future__ import annotations

import json
import os
import sys

SCHEMA = "etk-report/1.0"
SEVERITIES = ("high", "medium", "low", "info")
CONFIDENCES = ("verified", "inferred", "requires_test", "undetermined")
VERDICTS = ("pass", "warn", "fail", "undetermined")

_SEV_ORDER = {"high": 0, "medium": 1, "low": 2, "info": 3}
_SEV_LABEL = {"high": "高危", "medium": "中危", "low": "低危", "info": "提示"}
_CONF_LABEL = {
    "verified": "已验证",
    "inferred": "推断",
    "requires_test": "需实测",
    "undetermined": "无法判定",
}


def finding(fid, severity, confidence, title, detail="", file=None, line=None,
            evidence=None, next_action="", tags=None, rule=None):
    """构造一条 finding。fid 必须稳定（规则号或显式 ID）。"""
    if severity not in SEVERITIES:
        raise ValueError("severity 必须是 %s" % (SEVERITIES,))
    if confidence not in CONFIDENCES:
        raise ValueError("confidence 必须是 %s" % (CONFIDENCES,))
    loc = {}
    if file:
        loc["file"] = str(file)
    if line:
        try:
            loc["line"] = int(line)
        except (TypeError, ValueError):
            pass
    return {
        "id": str(fid),
        "rule": str(rule or fid),
        "severity": severity,
        "confidence": confidence,
        "title": str(title),
        "detail": str(detail),
        "location": loc,
        "evidence": list(evidence or []),
        "next_action": str(next_action),
        "tags": list(tags or []),
    }


def evidence(kind, ref, value=""):
    """一条证据。kind: source / svd / datasheet / formula / artifact / rule。"""
    return {"kind": kind, "ref": str(ref), "value": str(value)}


def unknown(item, reason, how_to_verify):
    return {"item": str(item), "reason": str(reason), "how_to_verify": str(how_to_verify)}


class Report(object):
    def __init__(self, tool, version="", target=None):
        self.tool = {"name": tool, "version": str(version)}
        self.target = target or {"kind": "file", "path": ""}
        self.findings = []
        self.unknowns = []
        self.meta = {}

    def add(self, item):
        self.findings.append(item)
        return item

    def add_unknown(self, item, reason, how_to_verify):
        self.unknowns.append(unknown(item, reason, how_to_verify))

    def summary(self):
        s = {"high": 0, "medium": 0, "low": 0, "info": 0, "unknown": len(self.unknowns)}
        for f in self.findings:
            s[f["severity"]] = s.get(f["severity"], 0) + 1
        return s

    def verdict(self):
        """fail (high/medium) > warn (low) > undetermined (only unknowns) > pass.

        2026-12-22 fix (ClawHub review SDI-4): an unknown-only report used to
        return "pass" although this module documents "3 = 无法判定" — incomplete
        verification must never be presented as success.
        """
        s = self.summary()
        if s["high"] or s["medium"]:
            return "fail"
        if s["low"]:
            return "warn"
        if self.unknowns:
            return "undetermined"
        return "pass"

    def exit_code(self, strict=False):
        s = self.summary()
        if s["high"] or s["medium"]:
            return 1
        if strict and s["low"]:
            return 1
        if self.unknowns:
            return 3          # scanned, but has undetermined items: not a pass
        return 0

    def to_dict(self):
        return {
            "schema": SCHEMA,
            "tool": self.tool,
            "target": self.target,
            "generated_at": _now(),
            "verdict": self.verdict(),
            "findings": sorted(
                self.findings,
                key=lambda f: (_SEV_ORDER.get(f["severity"], 9), f.get("location", {}).get("file", ""),
                               f.get("location", {}).get("line", 0), f["id"]),
            ),
            "unknowns": self.unknowns,
            "summary": self.summary(),
            "meta": self.meta,
        }

    def validate(self):
        """轻量 schema 校验，返回错误列表（空 = 通过）。"""
        errs = []
        d = self.to_dict()
        if d["schema"] != SCHEMA:
            errs.append("schema 必须是 %s" % SCHEMA)
        if not d["tool"].get("name"):
            errs.append("tool.name 不能为空")
        if d["verdict"] not in VERDICTS:
            errs.append("verdict 非法")
        for i, f in enumerate(d["findings"]):
            for k in ("id", "rule", "severity", "confidence", "title", "evidence"):
                if k not in f:
                    errs.append("findings[%d] 缺 %s" % (i, k))
            if f.get("severity") not in SEVERITIES:
                errs.append("findings[%d].severity 非法" % i)
            if f.get("confidence") not in CONFIDENCES:
                errs.append("findings[%d].confidence 非法" % i)
            if not isinstance(f.get("evidence"), list) or not f.get("evidence"):
                errs.append("findings[%d].evidence 不能为空" % i)
        for i, u in enumerate(d["unknowns"]):
            for k in ("item", "reason", "how_to_verify"):
                if not u.get(k):
                    errs.append("unknowns[%d] 缺 %s" % (i, k))
        return errs


def _now():
    import datetime
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def render_text(report):
    d = report.to_dict()
    out = []
    out.append("%s %s" % (d["tool"]["name"], d["tool"].get("version", "")))
    tgt = d["target"]
    out.append("目标：%s%s" % (tgt.get("kind", ""), ("  " + tgt.get("path", "")) if tgt.get("path") else ""))
    if tgt.get("chip"):
        out.append("芯片：%s" % tgt["chip"])
    out.append("结论：%s（高危 %d / 中危 %d / 低危 %d / 未验证 %d）" % (
        d["verdict"], d["summary"]["high"], d["summary"]["medium"],
        d["summary"]["low"], d["summary"]["unknown"]))
    for f in d["findings"]:
        loc = f.get("location") or {}
        where = ""
        if loc.get("file"):
            where = " [%s%s]" % (loc["file"], (":%s" % loc["line"]) if loc.get("line") else "")
        out.append("")
        out.append("[%s/%s] %s %s%s" % (
            _SEV_LABEL.get(f["severity"], f["severity"]),
            _CONF_LABEL.get(f["confidence"], f["confidence"]),
            f["id"], f["title"], where))
        if f.get("detail"):
            out.append("  " + f["detail"])
        for e in f.get("evidence", []):
            out.append("  证据：%s %s %s" % (e.get("kind", ""), e.get("ref", ""), e.get("value", "")))
        if f.get("next_action"):
            out.append("  下一步：" + f["next_action"])
    if d["unknowns"]:
        out.append("")
        out.append("未验证项：")
        for u in d["unknowns"]:
            out.append("  - %s：%s（取证：%s）" % (u["item"], u["reason"], u["how_to_verify"]))
    return "\n".join(out)


def render_md(report):
    d = report.to_dict()
    lines = []
    lines.append("# %s 报告" % d["tool"]["name"])
    lines.append("")
    lines.append("- 目标：`%s`" % d["target"].get("path", ""))
    if d["target"].get("chip"):
        lines.append("- 芯片：%s" % d["target"]["chip"])
    lines.append("- 结论：**%s**（高危 %d / 中危 %d / 低危 %d / 未验证 %d）" % (
        d["verdict"], d["summary"]["high"], d["summary"]["medium"],
        d["summary"]["low"], d["summary"]["unknown"]))
    lines.append("")
    if d["findings"]:
        lines.append("| 级别 | 置信 | 规则 | 位置 | 问题 |")
        lines.append("|---|---|---|---|---|")
        for f in d["findings"]:
            loc = f.get("location") or {}
            where = loc.get("file", "")
            if loc.get("line"):
                where += ":%s" % loc["line"]
            title = f["title"].replace("|", "\\|")
            lines.append("| %s | %s | %s | `%s` | %s |" % (
                _SEV_LABEL.get(f["severity"], f["severity"]),
                _CONF_LABEL.get(f["confidence"], f["confidence"]),
                f["id"], where, title))
    else:
        lines.append("（无 finding）")
    lines.append("")
    if d["unknowns"]:
        lines.append("## 未验证")
        for u in d["unknowns"]:
            lines.append("- **%s**：%s（取证：%s）" % (u["item"], u["reason"], u["how_to_verify"]))
    return "\n".join(lines)


def render_sarif(report):
    d = report.to_dict()
    rules = {}
    results = []
    for f in d["findings"]:
        rid = f.get("rule", f["id"])
        if rid not in rules:
            rules[rid] = {
                "id": rid,
                "shortDescription": {"text": f["title"]},
                "properties": {"tags": f.get("tags", [])},
            }
        loc = f.get("location") or {}
        phys = {}
        if loc.get("file"):
            phys = {"artifactLocation": {"uri": loc["file"]}}
            if loc.get("line"):
                phys["region"] = {"startLine": loc["line"]}
        level = {"high": "error", "medium": "warning", "low": "note", "info": "note"}.get(f["severity"], "note")
        results.append({
            "ruleId": rid,
            "level": level,
            "message": {"text": f["title"] + (("：" + f["detail"]) if f.get("detail") else "")},
            "locations": [{"physicalLocation": phys}] if phys else [],
            "properties": {"confidence": f["confidence"]},
        })
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {
                "name": d["tool"]["name"],
                "version": d["tool"].get("version", ""),
                "rules": list(rules.values()),
            }},
            "results": results,
        }],
    }


def merge(reports, tool=None, version=""):
    """合并多份 Report（project_doctor 用）。"""
    if not reports:
        return Report(tool or "etk-merge", version)
    out = Report(tool or "etk-merge", version, target=reports[0].target)
    seen = set()
    for r in reports:
        for f in r.findings:
            key = (f["id"], f.get("location", {}).get("file"), f.get("location", {}).get("line"))
            if key in seen:
                continue
            seen.add(key)
            out.findings.append(f)
        for u in r.unknowns:
            out.unknowns.append(u)
    return out


def add_common_args(parser):
    parser.add_argument("--json", action="store_true", help="stdout 只输出 JSON")
    parser.add_argument("--json-out", help="把 JSON 写入文件，stdout 仍输出摘要")
    parser.add_argument("--format", choices=("text", "json", "md", "sarif"), default="text",
                        help="输出格式（默认 text）")
    parser.add_argument("--md-out", help="把 Markdown 报告写入文件")
    parser.add_argument("--strict", action="store_true", help="把低危也视为失败（CI 用）")
    parser.add_argument("--quiet", action="store_true", help="只输出结论行")


def emit(report, args):
    """按 args 渲染并写文件，返回退出码。"""
    fmt = "json" if getattr(args, "json", False) else getattr(args, "format", "text")
    if getattr(args, "json_out", None):
        with open(args.json_out, "w", encoding="utf-8") as f:
            json.dump(report.to_dict(), f, ensure_ascii=False, indent=2)
    if getattr(args, "md_out", None):
        with open(args.md_out, "w", encoding="utf-8") as f:
            f.write(render_md(report))
    if fmt == "json":
        print(json.dumps(report.to_dict(), ensure_ascii=False, indent=2))
    elif fmt == "md":
        print(render_md(report))
    elif fmt == "sarif":
        print(json.dumps(render_sarif(report), ensure_ascii=False, indent=2))
    else:
        if getattr(args, "quiet", False):
            d = report.to_dict()
            print("%s：%s（high=%d medium=%d low=%d unknown=%d）" % (
                d["tool"]["name"], d["verdict"], d["summary"]["high"],
                d["summary"]["medium"], d["summary"]["low"], d["summary"]["unknown"]))
        else:
            print(render_text(report))
    return report.exit_code(strict=getattr(args, "strict", False))


if __name__ == "__main__":
    # 自检：schema 正反用例 + 三种渲染
    r = Report("demo", "1.0", {"kind": "file", "path": "demo.c"})
    r.add(finding("X-001", "high", "verified", "示例问题", "这是说明",
                  file="demo.c", line=10,
                  evidence=[evidence("source", "demo.c:10", "x = 1")],
                  next_action="改成 2"))
    r.add_unknown("运行期状态", "静态不可知", "上板读寄存器")
    errs = r.validate()
    assert not errs, errs
    assert r.exit_code() == 1
    assert "X-001" in render_text(r)
    assert "X-001" in render_md(r)
    assert render_sarif(r)["runs"][0]["results"][0]["ruleId"] == "X-001"
    print("etk_evidence self-test OK")
