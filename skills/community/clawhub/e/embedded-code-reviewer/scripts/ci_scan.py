# -*- coding: utf-8 -*-
"""CI 门禁：对真实工程跑 `--nvic --dma`，按基线只拦新增问题。

用法：
  python scripts/ci_scan.py --dir ./Core
  python scripts/ci_scan.py --dir ./Core --baseline ci-baseline.json
  python scripts/ci_scan.py --dir ./Core --baseline ci-baseline.json --update-baseline
  python scripts/ci_scan.py --dir ./Core --fail-on high --match file --sarif out.sarif

退出码：0=没有新增达到阈值的问题；1=有新增；2=用法/内部错误；
        3=项目分析不完整（有未决 unknown / 跳过文件），不得当通过。
基线是“已知问题清单”，不是“忽略一切”：新代码新增的问题仍会拦。
--match file 时按「同规则同文件的命中条数」比对：同文件新增同规则问题会超出基线条数并被拦下，
不会因为文件已在基线里就整文件放行。
"""
import argparse
import json
from collections import Counter
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REVIEWER = os.path.join(os.path.dirname(HERE), "reviewer.py")
RANK = {"info": 0, "low": 1, "medium": 2, "high": 3}


def _rel(path, root):
    try:
        rel = os.path.relpath(path, root)
    except ValueError:
        rel = path
    return rel.replace("\\", "/")


def _key(issue, root, match):
    rel = _rel(issue.get("file", ""), root)
    if match == "file":
        return "%s|%s" % (issue.get("rule_id"), rel)
    return "%s|%s|%s" % (issue.get("rule_id"), rel, issue.get("line"))


def run_reviewer(root, chip, sarif, report_json):
    cmd = [sys.executable, REVIEWER, "--dir", root, "--nvic", "--dma", "--json"]
    if chip:
        cmd += ["--chip", chip]
    if sarif:
        cmd += ["--sarif", sarif]
    if report_json:
        cmd += ["--report-json", report_json]
    r = subprocess.run(cmd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if r.returncode == 2:
        print("reviewer 用法/内部错误：\n" + (r.stderr or r.stdout), file=sys.stderr)
        raise SystemExit(2)
    try:
        data = json.loads(r.stdout)
    except ValueError:
        print("reviewer 输出不是 JSON：\n" + (r.stdout[:2000] + r.stderr[:2000]), file=sys.stderr)
        raise SystemExit(2)
    issues = []
    for f in data.get("files", []):
        issues.extend(f.get("issues") or [])
    return issues, data, r.returncode


def _is_project_rule(issue):
    """项目级规则：NVIC-* / DMA-*（per-file 通用规则的 rule_id 是整数）。"""
    rid = issue.get("rule_id")
    return isinstance(rid, str) and rid.startswith(("NVIC-", "DMA-"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--chip")
    ap.add_argument("--baseline")
    ap.add_argument("--update-baseline", action="store_true")
    ap.add_argument("--fail-on", choices=["high", "medium", "low"], default="medium")
    ap.add_argument("--match", choices=["line", "file"], default="line")
    ap.add_argument("--all-rules", action="store_true",
                    help="同时检查逐文件通用规则（默认只看 NVIC-*/DMA-* 项目级问题）")
    ap.add_argument("--strict-root", action="store_true",
                    help="基线 root 与本次工程名不一致时直接报错（默认只提示）")
    ap.add_argument("--sarif")
    ap.add_argument("--report-json")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    root = os.path.abspath(a.dir)
    if not os.path.isdir(root):
        print("目录不存在：%s" % a.dir, file=sys.stderr)
        return 2

    issues, data, rv_rc = run_reviewer(root, a.chip, a.sarif, a.report_json)

    # 2026-12-22 fix（AIG T09）：项目分析不完整时绝不当通过。
    # 旧实现拿到 JSON 后只看“新增条数”：reviewer 因内部失败/有文件被跳过
    # 没能真正审完工程时仍返回 0。现在 success=false、项目级扫描出错、
    # 退出码 3 或有 skipped 文件，一律退出 3 并打印原因。
    skipped = (data.get("summary") or {}).get("skipped", 0)
    if data.get("success") is False:
        print("reviewer 报告 success=false：扫描未正常完成，不得视为通过", file=sys.stderr)
        return 3
    if data.get("project_scan_error"):
        print("项目级扫描失败：%s —— 不得视为通过" % data["project_scan_error"], file=sys.stderr)
        return 3
    if rv_rc == 3 or skipped:
        print("项目分析不完整：%s 个文件被跳过（读取/解析失败未审）——不得视为通过"
              % skipped, file=sys.stderr)
        for f in data.get("files", []):
            if not f.get("success", True):
                print("  - %s：%s" % (f.get("file", "?"), f.get("error", "审查失败")),
                      file=sys.stderr)
        print("  → 请修复这些文件的读取/语法问题后重跑 CI 扫描", file=sys.stderr)
        return 3

    if not a.all_rules:
        issues = [i for i in issues if _is_project_rule(i)]
    threshold = RANK[a.fail_on]
    eligible = [i for i in issues if RANK.get(i.get("severity", "info"), 0) >= threshold]

    baseline_counts = Counter()
    if a.baseline and not a.update_baseline:
        if not os.path.isfile(a.baseline):
            print("基线文件不存在：%s（首次请先 --update-baseline）" % a.baseline,
                  file=sys.stderr)
            return 2
        try:
            b = json.load(open(a.baseline, encoding="utf-8"))
            baseline_counts = Counter(x["key"] for x in b.get("findings", []))
        except (ValueError, KeyError, OSError) as e:
            print("基线读取失败：%s" % e, file=sys.stderr)
            return 2
        if b.get("match") and b["match"] != a.match:
            print("基线用 --match %s 生成，本次是 --match %s；请重建基线"
                  % (b["match"], a.match), file=sys.stderr)
            return 2
        cur_scope = "all" if a.all_rules else "nvic+dma"
        if b.get("scope") and b["scope"] != cur_scope:
            print("提示：基线 scope=%s，本次 scope=%s；新增/消失的项目会按范围正常判定"
                  % (b["scope"], cur_scope), file=sys.stderr)
        if b.get("root") and b["root"] != os.path.basename(root):
            msg = ("基线 root=%s，本次 root=%s；确认没有拿错工程的基线"
                   % (b["root"], os.path.basename(root)))
            if a.strict_root:
                print(msg, file=sys.stderr)
                return 2
            print("提示：" + msg, file=sys.stderr)

    if a.update_baseline:
        if not a.baseline:
            print("--update-baseline 需要同时给 --baseline", file=sys.stderr)
            return 2
        findings = [{
            "key": _key(i, root, a.match),
            "rule_id": i.get("rule_id"),
            "file": _rel(i.get("file", ""), root),
            "line": i.get("line"),
            "severity": i.get("severity"),
        } for i in eligible]
        payload = {"tool": "embedded-code-reviewer", "root": os.path.basename(root),
                   "scope": "all" if a.all_rules else "nvic+dma",
                   "match": a.match, "fail_on": a.fail_on, "findings": findings}
        with open(a.baseline, "w", encoding="utf-8", newline="\n") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        print("基线已写入 %s（%d 条 %s 及以上）" % (a.baseline, len(findings), a.fail_on))
        return 0

    # 基线按「键 × 条数」抵扣：每条基线记录只能豁免 1 条命中；
    # 同文件（--match file）后来多出的同规则命中数 = 新增，必须拦。
    remaining = Counter(baseline_counts)
    new = []
    for i in eligible:
        k = _key(i, root, a.match)
        if remaining.get(k, 0) > 0:
            remaining[k] -= 1
        else:
            new.append(i)
    result = {
        "dir": root,
        "scope": "all" if a.all_rules else "nvic+dma",
        "fail_on": a.fail_on,
        "eligible": len(eligible),
        "baseline": sum(baseline_counts.values()),
        "new": len(new),
        "new_findings": [{
            "rule_id": i.get("rule_id"), "severity": i.get("severity"),
            "file": _rel(i.get("file", ""), root), "line": i.get("line"),
            "title": i.get("title"),
        } for i in new],
    }
    if a.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print("CI 扫描：%s（范围：%s）" % (root, "全部规则" if a.all_rules else "NVIC/DMA 项目级"))
        print("  %s 及以上：%d 条；基线 %d 条；新增 %d 条"
              % (a.fail_on, len(eligible), sum(baseline_counts.values()), len(new)))
        for i in new:
            print("  [%s] %s %s:%s  %s" % (i.get("severity"), i.get("rule_id"),
                  _rel(i.get("file", ""), root), i.get("line"), i.get("title")))
        if new:
            print("  → 有新增问题；确认后可用 --update-baseline 收录")
        else:
            print("  → 通过：没有新增达到阈值的问题")
    return 1 if new else 0


if __name__ == "__main__":
    sys.exit(main())
