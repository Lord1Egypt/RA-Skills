#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""core_validate.py — CDISC CORE（官方开源规则引擎）可选外置校验轨（ct-adam Q2，v0.5.0）

定位：ct-adam 校验链的第三轨（P21 自研口径 p21_check.py + define 自校验之后），
用 CDISC 官方 CORE 引擎对 ADaMIG 规则**真跑数据**，产出规则 ID（CORE-xxxxxx）级 issue。
本 wrapper 零第三方依赖（纯 stdlib），CORE 本体装在隔离 venv；不可用时优雅降级为
[TBC] + exit 3，主流程不阻断。

B 档合规：validate 走本地缓存（<core-home>/cache），**不联网**；受试者级数据不向不可控第三方外传。
联网仅发生在维护操作 update-cache（拉规则/CT 元数据，不涉密），密钥经
ct-base/config/secrets/dpapi_secret.py 解密注入环境变量，不落盘。

用法：
  python scripts/core_validate.py --adam-dir out/xpt \
      [--standard adamig --version 1-1] [--define-xml out/define.xml] \
      [--core-home <CORE仓库>] [--out out/core_report] [--format both]

  python scripts/core_validate.py --check-only        # 仅探测 CORE 可用性（供 --validate 钩子）

退出码：0 无 Reject ｜ 2 校验执行且存在 Reject ｜ 3 CORE 不可用（跳过+TBC）｜ 1 内部错误
"""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

DEFAULT_CORE_HOME = Path("C:/Users/Wintone/.workbuddy/tools/cdisc-rules-engine")
RULE_SOURCE = "CDISC CORE"
SEV_ORDER = {"Reject": 0, "Error": 1, "Warning": 2, "N/A": 3}


# --------------------------------------------------------------------------- #
# CORE 可用性探测
# --------------------------------------------------------------------------- #
def resolve_core(core_home: str, core_python: str):
    """返回 (core_py, python_exe, core_version_str) 或 (None, None, reason)。"""
    home = Path(core_home)
    core_py = home / "core.py"
    if not core_py.exists():
        return None, None, f"core.py 不存在于 {home}（CORE 引擎未安装）"
    py = Path(core_python) if core_python else home / ".venv" / "python.exe"
    if not py.exists():
        return None, None, f"CORE 隔离解释器不存在：{py}"
    try:
        r = subprocess.run(
            [str(py), str(core_py), "--help"],
            capture_output=True, text=True, timeout=60, cwd=str(home),
            env=_clean_env(),
        )
        if r.returncode != 0:
            return None, None, f"core.py --help 退出码 {r.returncode}"
    except (OSError, subprocess.TimeoutExpired) as e:
        return None, None, f"无法执行 CORE：{e}"
    return str(core_py), str(py), "available"


def _clean_env():
    """继承环境但剥离代理变量（validate 全离线，防意外回源）。"""
    env = dict(os.environ)
    for k in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"):
        env.pop(k, None)
    env["NO_PROXY"] = "*"
    return env


# --------------------------------------------------------------------------- #
# 缓存规则元数据（severity 查找表）
# --------------------------------------------------------------------------- #
def load_severity_map(core_home: str):
    """构建 rule_id -> severity 查找表；失败返回空 dict（severity 降级 N/A）。

    来源优先级：① resources/custom_adam_rules/*.yml 的 Severity 键（当前 AD 规则
    未携带，ADaM 轨 severity 恒 N/A）；② <core-home>/cache/rules.json；
    ③ resources/cache/rules.pkl（stdlib pickle，SDTM/SEND 开放规则）。
    """
    import pickle

    home = Path(core_home)
    # ① 本地 ADaM 规则 YAML（无 yaml 库则按行粗扫 Severity 键）
    out = {}
    ad_dir = home / "resources" / "custom_adam_rules"
    if ad_dir.exists():
        for p in sorted(ad_dir.glob("*.yml")):
            try:
                text = p.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            for line in text.splitlines():
                s = line.strip()
                if s.lower().startswith("severity:"):
                    val = s.split(":", 1)[1].strip().strip("'\"")
                    if val:
                        out[p.stem] = val
                    break
    if out:
        return out
    # ② cache/rules.json
    for candidate in (home / "cache" / "rules.json",):
        if candidate.exists():
            try:
                rules = json.loads(candidate.read_text(encoding="utf-8"))
                if isinstance(rules, dict):
                    rules = rules.get("rules", list(rules.values()))
                return {r["core_id"]: r.get("severity", "N/A")
                        for r in rules if isinstance(r, dict) and r.get("core_id")}
            except (json.JSONDecodeError, OSError):
                pass
    # ③ resources/cache/rules.pkl（stdlib pickle）
    pkl = home / "resources" / "cache" / "rules.pkl"
    if pkl.exists():
        try:
            rules = pickle.loads(pkl.read_bytes())
            for r in rules.values():
                cid, sev = r.get("core_id"), r.get("severity")
                if cid and sev:
                    out[cid] = sev
        except (OSError, EOFError, ValueError):
            pass
    return out


# --------------------------------------------------------------------------- #
# 校验执行 + 报告归一
# --------------------------------------------------------------------------- #
def run_core(core_py, core_python, core_home, adam_dir, standard, version,
             define_xml, out_dir, keep_raw=False, timeout=3600,
             local_rules=None):
    """跑 CORE validate，返回 (report dict, core_report_path)。抛 SystemExit 语义交上层。"""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    core_report = out_dir / "core_raw_report.json"
    cmd = [
        core_python, core_py, "validate",
        "-s", standard, "-v", version,
        "-d", str(Path(adam_dir).resolve()),
        "--output-format", "JSON",
        "--output", str(core_report.with_suffix("")),  # CORE 自动追加 .json
    ]
    if local_rules:
        cmd += ["-lr", str(Path(local_rules))]  # ADaM 开源规则包（仓库自带 605 条）
    if define_xml:
        cmd += ["--define-xml-path", str(Path(define_xml).resolve())]
    if keep_raw:
        cmd += ["--raw-report"]

    t0 = time.time()
    proc = subprocess.run(
        cmd, capture_output=True, text=True, timeout=timeout,
        cwd=str(Path(core_home)), env=_clean_env(),
    )
    elapsed = round(time.time() - t0, 1)
    if proc.returncode != 0:
        raise RuntimeError(
            f"CORE validate 退出码 {proc.returncode}\n--- stdout(tail) ---\n"
            f"{(proc.stdout or '')[-2000:]}\n--- stderr(tail) ---\n{(proc.stderr or '')[-2000:]}"
        )
    if not core_report.with_suffix(".json").exists() and not core_report.exists():
        raise RuntimeError(f"CORE 未产出报告：{core_report.with_suffix('.json')}")
    target = core_report.with_suffix(".json") if core_report.with_suffix(".json").exists() else core_report
    report = json.loads(target.read_text(encoding="utf-8"))
    report["_elapsed_seconds"] = elapsed
    return report, core_report


def normalize(report, severity_map):
    """把 CORE JSON 报告归一为 ct-adam findings 风格 + 汇总。"""
    details = report.get("Issue_Details") or []
    rules_report = report.get("Rules_Report") or []
    conf = report.get("Conformance_Details", {})

    findings = []
    for i, row in enumerate(details, 1):
        if isinstance(row, list):  # list 形态兜底（表头序）
            keys = ["core_id", "message", "executability", "dataset",
                    "USUBJID", "row", "SEQ", "variables", "values"]
            row = dict(zip(keys, row))
        cid = row.get("core_id") or f"CORE-{i:06d}"
        examples = []
        if row.get("USUBJID") or row.get("row"):
            examples.append({
                "USUBJID": row.get("USUBJID", ""),
                "row": row.get("row", ""),
                "variables": row.get("variables"),
                "values": row.get("values"),
            })
        findings.append({
            "id": cid,
            "rule_source": RULE_SOURCE,
            "severity": severity_map.get(cid, "N/A"),
            "dataset": row.get("dataset"),
            "variable": row.get("variables"),
            "message": row.get("message"),
            "executability": row.get("executability"),
            "examples": examples,
        })

    # 覆盖率（Rules_Report：逐规则执行状态）
    by_status = {}
    for r in rules_report:
        st = (r.get("status") if isinstance(r, dict) else None) \
            or (r.get("execution_status") if isinstance(r, dict) else None) \
            or (r[5] if isinstance(r, list) and len(r) > 5 else None) \
            or (r[2] if isinstance(r, list) and len(r) > 2 else None) \
            or "unknown"
        by_status[str(st).upper()] = by_status.get(str(st).upper(), 0) + 1

    by_sev = {}
    for f in findings:
        by_sev[f["severity"]] = by_sev.get(f["severity"], 0) + 1

    summary = {
        "total_issues": len(findings),
        "by_severity": by_sev,
        "rules_reported": len(rules_report),
        "rules_by_status": by_status,
        "reject_count": by_sev.get("Reject", 0),
    }
    meta = {
        "engine": "CDISC CORE (cdisc-rules-engine)",
        "core_engine_version": conf.get("CORE_Engine_Version"),
        "standard": conf.get("Standard"),
        "standard_version": conf.get("Version"),
        "ct_version": conf.get("CT_Version"),
        "define_xml_version": conf.get("Define_XML_Version"),
        "elapsed_seconds": report.get("_elapsed_seconds"),
        "core_report": "core_raw_report.json",
        "note": "官方开源规则引擎真跑数据；severity 取自 CORE 缓存规则元数据，缺失降级 N/A。",
    }
    return meta, summary, findings


# --------------------------------------------------------------------------- #
# 渲染（对齐 p21_check.py 风格）
# --------------------------------------------------------------------------- #
def render_json(meta, summary, findings):
    return json.dumps({"meta": meta, "summary": summary, "findings": findings},
                      ensure_ascii=False, indent=2)


def render_markdown(meta, summary, findings):
    L = ["# CDISC CORE ADaM 校验报告", ""]
    L.append(f"- 引擎：{meta.get('engine')} v{meta.get('core_engine_version')}  ")
    L.append(f"- 标准：{meta.get('standard')} {meta.get('standard_version')}"
             f"（CT：{meta.get('ct_version') or 'N/A'}）  ")
    L.append(f"- 运行：{meta.get('elapsed_seconds')}s ｜ 退出码语义同 p21_check 双轨闸门  ")
    L.append(f"- 汇总：**{summary['total_issues']} 条 issue**"
             f"（Reject {summary['by_severity'].get('Reject', 0)} /"
             f" Error {summary['by_severity'].get('Error', 0)} /"
             f" Warning {summary['by_severity'].get('Warning', 0)} /"
             f" N/A {summary['by_severity'].get('N/A', 0)}）  ")
    L.append(f"- 规则覆盖：{summary['rules_reported']} 条入报告"
             f"（{summary['rules_by_status']}）")
    L.append("")
    order = {"Reject": 0, "Error": 1, "Warning": 2, "N/A": 3}
    for f in sorted(findings, key=lambda x: (order.get(x["severity"], 3), x["id"])):
        L.append(f"### [{f['severity']}] {f['id']} · {f.get('dataset') or '-'}")
        L.append(f"- {f.get('message') or ''}")
        if f.get("variable"):
            L.append(f"- 变量：{f['variable']}")
        for ex in f.get("examples", [])[:3]:
            L.append(f"- 样例：{json.dumps(ex, ensure_ascii=False)}")
        L.append("")
    return "\n".join(L)


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def main(argv=None):
    ap = argparse.ArgumentParser(description="CDISC CORE 可选外置 ADaM 校验轨（ct-adam Q2）")
    ap.add_argument("--adam-dir", help="ADaM .xpt 数据目录（validate 输入）")
    ap.add_argument("--standard", default="adamig", help="CDISC 标准名（默认 adamig）")
    ap.add_argument("--version", default="1-1", help="标准版本（默认 1-1）")
    ap.add_argument("--define-xml", help="Define-XML 路径（可选，联动元数据一致性检查）")
    ap.add_argument("--core-home", default=str(DEFAULT_CORE_HOME), help="CORE 仓库目录")
    ap.add_argument("--core-python", default=None, help="CORE 隔离解释器（默认 <core-home>/.venv/python.exe）")
    ap.add_argument("--local-rules", default=None,
                    help="本地规则目录（ADaM 轨默认 <core-home>/resources/custom_adam_rules，605 条开源 ADaMIG 规则；传空字符串禁用）")
    ap.add_argument("--out", default="out/core_report", help="输出目录")
    ap.add_argument("--format", default="both", choices=["json", "md", "both"])
    ap.add_argument("--keep-raw", action="store_true", help="保留 CORE 原生 raw-report 标记")
    ap.add_argument("--check-only", action="store_true", help="仅探测 CORE 可用性")
    args = ap.parse_args(argv)

    core_py, py_exe, reason = resolve_core(args.core_home, args.core_python)

    if args.check_only:
        print(json.dumps({"available": core_py is not None,
                          "core_home": args.core_home,
                          "reason": reason}, ensure_ascii=False))
        return 0 if core_py else 3
    if core_py is None:
        print(f"[TBC] CORE 引擎不可用，本轨跳过：{reason}", file=sys.stderr)
        return 3
    if not args.adam_dir:
        ap.error("--adam-dir 必填（除非 --check-only）")

    local_rules = args.local_rules
    if local_rules is None and args.standard.lower().startswith("adam"):
        local_rules = str(Path(args.core_home) / "resources" / "custom_adam_rules")

    try:
        report, raw_path = run_core(
            core_py, py_exe, args.core_home, args.adam_dir,
            args.standard, args.version, args.define_xml,
            args.out, keep_raw=args.keep_raw, local_rules=local_rules,
        )
    except (RuntimeError, json.JSONDecodeError, subprocess.TimeoutExpired) as e:
        print(f"[TBC] CORE 校验执行失败，本轨跳过：{e}", file=sys.stderr)
        return 3

    severity_map = load_severity_map(args.core_home)
    meta, summary, findings = normalize(report, severity_map)

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    rc = 2 if summary["total_issues"] > 0 else 0
    if args.format in ("json", "both"):
        (out_dir / "CORE_report.json").write_text(
            render_json(meta, summary, findings), encoding="utf-8")
    if args.format in ("md", "both"):
        (out_dir / "CORE_report.md").write_text(
            render_markdown(meta, summary, findings), encoding="utf-8")

    print(json.dumps({"summary": summary, "exit_code": rc,
                      "report_dir": str(out_dir)}, ensure_ascii=False))
    return rc


if __name__ == "__main__":
    sys.exit(main())
