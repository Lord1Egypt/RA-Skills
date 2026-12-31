#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""现场失效 FA / 8D 报告证据链核验与 CSV 失效聚类（纯标准库、离线）。

lint：核对 D1–D8 证据字段与「声称根因确认须有证据且复现标志为真」一致性；
      输出状态仅代表结构证据链完整性，不代表物理根因已获第三方证实或量产放行。
cluster：按 failure_mode 统计样本 Pareto（显式给分母与占比口径），并按
      (failure_mode, lot) 聚类筛出候选批次；缺出货分母时明示不能算故障率。

退出码：0 = 无 ERROR；1 = lint 规则 ERROR；2 = 用法/文件/表头/JSON 错误。
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import math
import os
import sys
from collections import Counter, defaultdict

RISK_READ = "Read-Only / Headless"
RISK_WRITE = "Local-File-Write"


# --- A7 非有限值纵深防御（2026-12-29，与 H1 同标准）---
# 拒裸 NaN/Infinity 常量、拦 1e999 指数溢出、结果不吐非标准 JSON；触发时退出码 2。
class _A7NonFinite(ValueError):
    """输入或结果含非有限数值。"""


def _a7_bad_const(tok):
    raise _A7NonFinite("[E_NONFINITE_INPUT] 输入 JSON 禁止非有限常量 %s（NaN/Infinity）" % tok)


def _a7_nonfinite(obj):
    if isinstance(obj, float):
        return not math.isfinite(obj)
    if isinstance(obj, dict):
        return any(_a7_nonfinite(v) for v in obj.values())
    if isinstance(obj, (list, tuple)):
        return any(_a7_nonfinite(v) for v in obj)
    return False


def _a7_ns_nonfinite(ns):
    for _k, _v in vars(ns).items():
        if isinstance(_v, float) and not math.isfinite(_v):
            return _k
    return None


def _a7_guard_input(data, label="输入"):
    if _a7_nonfinite(data):
        raise _A7NonFinite(
            "[E_NONFINITE_INPUT] %s含非有限数值（NaN/Infinity/1e999 溢出），请改为有限实数" % label)
    return data


def _a7_ns_guard(ns):
    """CLI 数值参数非有限检查；返回错误 dict 或 None。"""
    _k = _a7_ns_nonfinite(ns)
    if _k is None:
        return None
    return {"error": "[E_NONFINITE_INPUT] 参数 %s 含非有限数值（NaN/Infinity），请输入有限实数" % _k,
            "code": "E_NONFINITE_INPUT", "riskLabel": "Read-Only / Headless"}


def _a7_emit(obj, indent=2):
    """输出前扫描；含非有限数值时改吐错误 JSON 并返回 False。"""
    if _a7_nonfinite(obj):
        print(json.dumps({"error": "[E_NONFINITE_RESULT] 计算结果含非有限数值（NaN/Infinity），拒绝输出非标准 JSON",
                          "code": "E_NONFINITE_RESULT", "riskLabel": "Read-Only / Headless"},
                         ensure_ascii=False, allow_nan=False))
        return False
    print(json.dumps(obj, ensure_ascii=False, indent=indent, allow_nan=False))
    return True


def lint_report(data: dict) -> dict:
    errors = []
    unverified = []
    if not isinstance(data, dict):
        raise ValueError("8D 报告顶层必须是 JSON 对象")

    for key in ("d1", "d2", "d3", "d4", "d5", "d6", "d7", "d8"):
        if not isinstance(data.get(key), dict):
            errors.append({"code": "FA8D-SECTION-MISSING", "section": key, "message": f"缺少 {key} 对象或不是对象"})

    if isinstance(data.get("d1"), dict) and not (data["d1"].get("members") or []):
        errors.append({"code": "FA8D-D1-TEAM-EMPTY", "section": "d1", "message": "D1 小组成员 members 为空"})
    if isinstance(data.get("d2"), dict):
        d2 = data["d2"]
        for fld in ("symptom", "occurredWhen", "siteOrStage"):
            if not isinstance(d2.get(fld), str) or not d2.get(fld).strip():
                errors.append({"code": "FA8D-D2-4W2H-INCOMPLETE", "section": "d2", "message": f"D2 缺非空字段 {fld}"})
        if not d2.get("lotIds"):
            errors.append({"code": "FA8D-LOT-TRACE-MISSING", "section": "d2", "message": "D2 lotIds 为空，失效批次无法追溯"})
    if isinstance(data.get("d3"), dict):
        if data["d3"].get("containmentEffective") is not True:
            unverified.append("D3 临时遏制措施 containmentEffective 未确认为 true，现场/在制风险隔离待核实")
    if isinstance(data.get("d4"), dict):
        d4 = data["d4"]
        rc = d4.get("rootCause")
        ev = d4.get("evidence")
        if not isinstance(rc, str) or not rc.strip() or not isinstance(ev, list) or not ev:
            errors.append({"code": "FA8D-D4-NO-EVIDENCE", "section": "d4", "message": "D4 根因描述或证据清单 evidence 为空"})
        st = str(d4.get("status") or "")
        if st == "confirmed" and d4.get("reproduced") is not True:
            errors.append({"code": "FA8D-ROOT-UNPROVEN", "section": "d4",
                           "message": "status=confirmed 但 reproduced 非 true：未复现证据不得声称根因已确认"})
        if st != "confirmed":
            unverified.append(f"D4 当前状态为 {st or '未填写'}（非 confirmed），根因仍属假设/待验证")
    if isinstance(data.get("d5"), dict):
        if not (data["d5"].get("actions") or []):
            errors.append({"code": "FA8D-D5-PCA-MISSING", "section": "d5", "message": "D5 永久纠正措施 actions 为空"})
    if isinstance(data.get("d6"), dict):
        if data["d6"].get("implemented") is not True:
            unverified.append("D6 永久对策 implemented 未确认为 true，措施尚未证实已全面导入")
    if isinstance(data.get("d7"), dict):
        d7 = data["d7"]
        if not (d7.get("preventiveActions") or []) and not d7.get("residualRiskOwner"):
            errors.append({"code": "FA8D-D7-PREVENTION-MISSING", "section": "d7",
                           "message": "D7 既无 preventiveActions 也无残余风险签核人 residualRiskOwner"})
    if isinstance(data.get("d8"), dict):
        if not data["d8"].get("closureApprover"):
            unverified.append("D8 closureApprover 为空，尚未完成 8D 关闭签批")

    status = "FAIL" if errors else ("INCOMPLETE_UNVERIFIED" if unverified else "COMPLETE_STRUCTURAL_ONLY")
    return {
        "riskLabel": RISK_READ,
        "status": status,
        "scopeNote": "仅代表 8D 字段与证据链结构核验结果，不等于根因已物理证实、不构成量产放行或法定召回结论",
        "errorCount": len(errors),
        "errors": errors,
        "unverified": unverified,
    }


def cluster_csv(csv_path: str, min_lot_count: int = 2, min_cluster: int = 1) -> dict:
    if min_lot_count < 1 or min_cluster < 1:
        raise ValueError("min_lot_count / min_cluster 必须 >= 1")
    with io.open(csv_path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        headers = reader.fieldnames or []
        if "lot" not in headers or "failure_mode" not in headers:
            raise ValueError("CSV 表头至少须含 lot 与 failure_mode 两列")
        has_shipped = "shipped" in headers
        rows = list(reader)

    mode_counter = Counter()
    lot_groups = defaultdict(list)
    total_shipped = 0
    unverified_shipped = []
    for r in rows:
        mode = (r.get("failure_mode") or "").strip() or "(未填写)"
        lot = (r.get("lot") or "").strip() or "(未填写)"
        ref = (r.get("component_ref") or "").strip() or "?"
        rev = (r.get("revision") or "").strip() or "?"
        mode_counter[mode] += 1
        lot_groups[(mode, lot)].append({"componentRef": ref, "revision": rev})
        if has_shipped:
            try:
                _sv = float(r.get("shipped") or 0)
            except ValueError:
                _sv = None
            if _sv is not None:
                if math.isfinite(_sv):
                    total_shipped += int(_sv)
                else:
                    unverified_shipped.append(
                        "shipped 列含非有限数值（NaN/Infinity），该行未计入出货分母，请核对原始记录")

    n = len(rows)
    pareto = []
    for mode, cnt in sorted(mode_counter.items(), key=lambda kv: (-kv[1], kv[0])):
        pareto.append({"mode": mode, "count": cnt, "share": round(cnt / n, 4) if n else 0.0})

    lot_clusters = []
    candidates = []
    seen_candidate_lots = set()
    for (mode, lot), items in sorted(lot_groups.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        if len(items) < min_cluster:
            continue
        refs = sorted({x["componentRef"] for x in items})
        revs = sorted({x["revision"] for x in items})
        entry = {"failureMode": mode, "lot": lot, "count": len(items), "componentRefs": refs, "revisions": revs}
        lot_clusters.append(entry)
        if len(items) >= min_lot_count:
            candidates.append(entry)
            seen_candidate_lots.add(lot)

    unverified = []
    unverified.extend(unverified_shipped)
    if not has_shipped:
        unverified.append("CSV 无 shipped 出货分母列：share 仅为本次导入失效样本内的相对占比，禁止当作现场故障率或良率损失率")
    elif total_shipped <= 0:
        unverified.append("shipped 合计为 0 或不可解析，无法计算故障率")
        total_shipped = None
    if n == 0:
        unverified.append("CSV 数据行数为 0，聚类结果为空")

    return {
        "riskLabel": RISK_READ,
        "totalRecords": n,
        "totalShippedIfProvided": total_shipped if has_shipped else None,
        "denominatorNote": "Pareto share = 该模式条数 / 本 CSV 总条数；非全量出货母体故障率",
        "failureModePareto": pareto,
        "lotClusters": lot_clusters,
        "candidateLotClusters": candidates,
        "candidateScopeNote": "candidateLotClusters 仅为满足聚类条数阈值的统计候选，召回范围须由 FA 结论、安全评估与法规程序共同决定",
        "unverified": unverified,
    }


def run_selftest() -> int:
    import tempfile
    base = {
        "d1": {"members": ["FA-A", "质量-B"]},
        "d2": {"symptom": "高温满载掉电", "occurredWhen": "运行 2h 后", "siteOrStage": "客户现场", "lotIds": ["L20261101"]},
        "d3": {"containmentEffective": True},
        "d4": {"rootCause": "焊点热疲劳", "evidence": ["切片 SEM 图 S-01", "温循复现曲线"], "reproduced": True, "status": "confirmed"},
        "d5": {"actions": ["增大焊盘间距铜平衡"]},
        "d6": {"implemented": True},
        "d7": {"preventiveActions": ["纳入 DFMEA 设计检查项"]},
        "d8": {"closureApprover": "质量负责人"},
    }
    ok = lint_report(base)
    assert ok["status"] == "COMPLETE_STRUCTURAL_ONLY" and ok["errorCount"] == 0, ok
    bad = json.loads(json.dumps(base))
    bad["d4"]["reproduced"] = False
    rb = lint_report(bad)
    assert rb["status"] == "FAIL" and any(e["code"] == "FA8D-ROOT-UNPROVEN" for e in rb["errors"]), rb

    with tempfile.TemporaryDirectory() as td:
        cp = os.path.join(td, "ret.csv")
        with io.open(cp, "w", encoding="utf-8", newline="") as f:
            f.write("lot,failure_mode,component_ref,revision\nL1,开路,R1,A\nL1,开路,R1,A\nL2,短路,C2,B\n")
        c = cluster_csv(cp, min_lot_count=2)
        assert c["totalRecords"] == 3 and c["failureModePareto"][0]["mode"] == "开路"
        assert len(c["candidateLotClusters"]) == 1 and c["candidateLotClusters"][0]["lot"] == "L1"
        assert c["unverified"], "无 shipped 列应给出未验证提示"
    print("SELFTEST PASS hw-fa-8d fa8d_check (lint 正/负 + cluster 阈值与分母检查)")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="现场 FA/8D 证据链核验与失效聚类（只读输入）")
    ap.add_argument("--selftest", action="store_true", help="运行内置离线自测")
    ap.add_argument("--strict", action="store_true",
                    help="严格模式：存在 unverified 未判定项也使退出码为 1（默认不阻断）")
    sub = ap.add_subparsers(dest="cmd")
    p_l = sub.add_parser("lint", help="核验 8D JSON 证据链")
    p_l.add_argument("--report", required=True, help="8D JSON 路径")
    p_l.add_argument("--out", default="", help="可选：另存核验报告 JSON 路径（默认拒绝覆盖已有文件，需 --force）")
    p_l.add_argument("--force", action="store_true", help="允许覆盖 --out 指定的已有文件（覆盖前建议确认路径）")
    p_c = sub.add_parser("cluster", help="对失效 CSV 做 Pareto 与批次聚类")
    p_c.add_argument("--csv", required=True, help="失效记录 CSV 路径")
    p_c.add_argument("--min-lot-count", type=int, default=2, help="候选批次簇最少条数（默认 2）")
    p_c.add_argument("--min-cluster", type=int, default=1, help="进入 lotClusters 的最少条数（默认 1）")
    p_c.add_argument("--out", default="", help="可选：另存聚类报告 JSON 路径（默认拒绝覆盖已有文件，需 --force）")
    p_c.add_argument("--force", action="store_true", help="允许覆盖 --out 指定的已有文件（覆盖前建议确认路径）")
    argv_list = list(sys.argv[1:] if argv is None else argv)
    strict_flag = "--strict" in argv_list
    if strict_flag:
        argv_list = [a for a in argv_list if a != "--strict"]
    args = ap.parse_args(argv_list)
    _a7_ns_err = _a7_ns_guard(args)
    if _a7_ns_err is not None:
        print(json.dumps(_a7_ns_err, ensure_ascii=False, allow_nan=False))
        return 2

    if args.selftest:
        return run_selftest()
    if args.cmd not in ("lint", "cluster"):
        ap.print_help(sys.stderr)
        return 2

    path = args.report if args.cmd == "lint" else args.csv
    try:
        if args.cmd == "lint":
            with io.open(path, encoding="utf-8-sig") as f:
                data = json.load(f, parse_constant=_a7_bad_const)
            _a7_guard_input(data, "8D 报告 JSON ")
            res = lint_report(data)
        else:
            res = cluster_csv(path, args.min_lot_count, args.min_cluster)
    except json.JSONDecodeError as e:
        print(json.dumps({"riskLabel": RISK_READ, "status": "INPUT_ERROR", "message": f"JSON 解析失败: {e}"}, ensure_ascii=False))
        return 2
    except ValueError as e:
        print(json.dumps({"riskLabel": RISK_READ, "status": "INPUT_ERROR", "message": str(e)}, ensure_ascii=False))
        return 2 if str(e).startswith(("顶层", "CSV 表头")) else 2
    except OSError as e:
        print(json.dumps({"riskLabel": RISK_READ, "status": "INPUT_ERROR", "message": f"读取失败: {e}"}, ensure_ascii=False))
        return 2

    if args.out:
        if os.path.exists(args.out) and not getattr(args, "force", False):
            res["riskLabel"] = RISK_READ
            res["status"] = "INPUT_ERROR"
            res["message"] = "输出路径已存在，拒绝覆盖（如确需覆盖请显式加 --force）: %s" % args.out
            print(json.dumps(res, ensure_ascii=False, indent=2))
            return 2
        res["riskLabel"] = RISK_WRITE
        try:
            with io.open(args.out, "w", encoding="utf-8", newline="\n") as f:
                json.dump(res, f, ensure_ascii=False, indent=2, allow_nan=False)
                f.write("\n")
        except OSError as e:
            res["status"] = "INPUT_ERROR"
            res["message"] = f"报告写出失败: {e}"
            print(json.dumps(res, ensure_ascii=False, indent=2))
            return 2
    if not _a7_emit(res):
        return 2
    if res.get("errors"):
        return 1
    if strict_flag and res.get("unverified"):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
