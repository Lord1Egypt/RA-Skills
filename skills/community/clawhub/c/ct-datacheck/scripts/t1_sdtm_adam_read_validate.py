#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
t1_sdtm_adam_read_validate.py -- CDISC SDTM/ADaM 读取·校验·制备（纯本地·零依赖·不出域）

用途
────
为 ct-datacheck 主题（theme T1, 关联 items [ct-adam/J]、[ct-analysis/B]、
[ct-datacheck/F]、[ct-datacheck/I]「读取/校验/制备 / 对 SDTM 域运行 CDISC 校验」）
提供 **确定性、纯本地** 的统一能力骨架：
  · `read_dataset(obj)`    —— 从多种输入形态（dict/records/rows）读取并归一化数据集；
  · `validate_sdtm(dataset)` —— 结构性校验：域名命名、必需变量、USUBJID 唯一性、
                               关键变量非空、数值列类型；
  · `prepare(dataset)`     —— 制备：变量名统一大写、字符串去空白、数值字符串转数值、
                               trim 空白（确定性转换，不出域）。
本脚本是「SDTM/ADaM 读取·校验·制备」工具的**结构性占位实现**，规则以本地清单内置。

参考来源（记录日期 2026-11-03）
────────────────────────────
对标发现 [ct-adam/J]、[ct-analysis/B]、[ct-datacheck/F]、[ct-datacheck/I]：
读取/校验/制备 CDISC SDTM 与 ADaM 数据（含对 SDTM 域运行校验）。

⚠️ 范围声明 / 反幻觉（verified:False）
─────────────────────────────────────
1. 内置的「各域必需变量清单 / 域命名白名单」是**简化、非穷尽**抽样，
   **未经 CDISC 官方核实**（verified:False / 需官方核实）。完整 SDTM/ADaM 必需变量、
   键变量与受控术语须以 CDISC SDTMIG / ADaMIG 规范原文为准。
2. 本脚本**不调用** CDISC CORE / 任何在线校验服务；`validate_sdtm` 只做本地结构检查。
   凡本脚本通过 ≠ "已通过官方 CORE 校验"。
3. 制备（prepare）仅做确定性结构变换（大写化、trim、数值化），不修改语义、不补缺失值。

输入输出契约
────────────
read_dataset(obj) -> {"domain", "variables":[str], "records":[dict], "source"}
  obj 接受：
    {"domain","variables":[...],"records":[dict...]}
    {"domain","rows":[[...]],"columns":[{name,...}]}
    list[dict]（直接为记录列表，domain 缺省 UNSPECIFIED）
  返回归一化结构（变量名保持原始大小写，由 prepare 负责大写化）。

validate_sdtm(dataset) -> {"valid", "findings":[...], "by_severity":{...}}
  findings 类型：DOMAIN-INVALID / REQUIRED-VAR-MISSING / USUBJID-DUP /
                KEY-BLANK / NUMERIC-INVALID / UNKNOWN-DOMAIN（WARNING）。
  判定 valid = 无 ERROR 级 finding。

prepare(dataset) -> 同结构的新 dict（变量名大写、字符串 trim、可数值化则转数值）。

确定性：相同输入 → 相同输出（无随机、无网络、无时间依赖）。

示例
────
  python t1_sdtm_adam_read_validate.py --self-test
  python t1_sdtm_adam_read_validate.py --input dm.json --validate
  python t1_sdtm_adam_read_validate.py --input dm.json --prepare --out dm_prep.json

退出码：0=完成；--self-test 通过打印 ALL PASS。非 0 仅用于运行错误。
纯 Python 标准库，零第三方依赖、零网络调用、零外部数据源。
"""
import argparse
import json
import os
import re
import sys
import tempfile

__all__ = ["read_dataset", "validate_sdtm", "prepare", "REQUIRED_VARS", "main"]

RULE_VERSION = "1.0.0 (verified:False)"

# ── 各域必需变量（简化抽样；verified:False / 需官方核实）──────────────────────
REQUIRED_VARS = {
    # SDTM 常用域
    "DM": ["STUDYID", "USUBJID", "SUBJID", "RFSTDTC"],
    "AE": ["STUDYID", "USUBJID", "AESEQ", "AETERM", "AESTDTC", "AEENDTC"],
    "EX": ["STUDYID", "USUBJID", "EXSEQ", "EXTRT", "EXSTDAT", "EXENDAT"],
    "LB": ["STUDYID", "USUBJID", "LBSEQ", "LBTEST", "LBDAT", "LBORRES"],
    "VS": ["STUDYID", "USUBJID", "VSSEQ", "VSTEST", "VSDAT", "VSORRES"],
    "CM": ["STUDYID", "USUBJID", "CMSEQ", "CMTRT", "CMSTDAT", "CMENDAT"],
    # ADaM 常用域
    "ADSL": ["STUDYID", "USUBJID", "SITEID", "AGE", "SEX"],
    "ADAE": ["STUDYID", "USUBJID", "AESEQ", "ASTDT", "AESEV"],
    "ADLB": ["STUDYID", "USUBJID", "PARAMCD", "AVAL", "ADT"],
    "ADVS": ["STUDYID", "USUBJID", "PARAMCD", "AVAL", "ADT"],
    "ADTTE": ["STUDYID", "USUBJID", "PARAMCD", "AVALC", "ADT"],
}
DEFAULT_REQUIRED = ["STUDYID", "USUBJID"]
SDTM_DOMAIN_RE = re.compile(r"^[A-Z]{2,8}$")
ADAM_DOMAIN_RE = re.compile(r"^AD[A-Z0-9]{1,6}$")
NUMERIC_HINT_RE = re.compile(r"^(AGE|AVAL|CHG|BASE|ADT|ASTDT|AENDT|LBORRES|VSORRES|AESEQ|EXSEQ|LBSEQ|VSSEQ|CMSEQ|PARAM|STDY|TRDY|VISITNUM)$")


def _is_blank(v):
    return v is None or (isinstance(v, str) and not v.strip())


_BINARY_EXT = (".xpt", ".v8xpt", ".sas7bdat")


def _domain_from_filename(path):
    """从文件名推断 SDTM/ADaM 域名：dm.xpt -> DM；adsl.sas7bdat -> ADSL。"""
    base = os.path.basename(path)
    stem = os.path.splitext(base)[0]
    m = re.match(r"^(AD[A-Z0-9]{1,6}|[A-Z]{2,8})$", stem or "", re.I)
    return m.group(1).upper() if m else "UNSPECIFIED"


def read_binary_dataset(path, encoding="auto", row_limit=0, cols=None,
                        user_missing=False):
    """读取真实 SAS 二进制/XPORT 数据集 → 归一化结构（U1 的真实文件能力）。

    2026-12-06 新增：此前 U1 声明支持 `sas7bdat/xpt`，但实现只吃 dict/records，
    零二进制读取能力（§21 登记为真实缺口）。现接 ct-base 共享语义层
    `dataset_viewer.load_dataset()`，统一三行表头 / 缺失码 / 格式化值口径。

    返回契约与 `read_dataset()` 完全一致：
      {"domain", "variables", "records", "source",
       "metadata": {列元数据 + 缺失统计}}   # metadata 仅二进制路径携带

    依赖：pandas + pyreadstat（base 已装）。缺库时抛 ImportError，由调用方提示安装。
    """
    if not os.path.isfile(path):
        raise FileNotFoundError(path)
    import dataset_viewer as dv  # ct-base 注入副本（同目录）

    df, columns, meta = dv.load_dataset(path, encoding=encoding,
                                       row_limit=row_limit, cols=cols,
                                       user_missing=user_missing)
    records = []
    for rec in df.to_dict(orient="records"):
        clean = {}
        for k, v in rec.items():
            clean[k] = None if (v is None or (isinstance(v, float) and v != v)) else v
        records.append(clean)

    missing_stats = {}
    for c in columns:
        n_na = int(df[c["name"]].isna().sum()) if c["name"] in df.columns else 0
        if n_na:
            missing_stats[c["name"]] = n_na

    return {
        "domain": _domain_from_filename(path),
        "variables": [c["name"] for c in columns],
        "records": records,
        "source": "binary:%s" % os.path.basename(path),
        "metadata": {
            "path": os.path.abspath(path),
            "format": meta.get("format"),
            "detected_encoding": meta.get("detected_encoding"),
            "row_count": len(df),
            "column_count": len(columns),
            "missing_cells_by_column": missing_stats,
            "columns": [
                {k: c.get(k) for k in ("name", "label", "type", "format",
                                       "display_width", "storage_width")}
                for c in columns
            ],
            "value_labels": {
                c["name"]: c["value_labels"] for c in columns if c.get("value_labels")
            },
        },
    }


def read_dataset(obj, binary_search_paths=None):
    """从多种输入形态读取并归一化为 {domain, variables, records, source}。

    2026-12-06 起支持**二进制 SAS 文件路径**（str）：`read_dataset("dm.xpt")` 会检测
    扩展名并走 `read_binary_dataset()`；JSON 路径字符串仍按原 JSON 逻辑处理。
    """
    if isinstance(obj, str) and obj.lower().endswith(_BINARY_EXT):
        candidates = []
        if os.path.isabs(obj) or os.path.exists(obj):
            candidates.append(obj)
        for base in (binary_search_paths or []):
            candidates.append(os.path.join(base, obj))
        hit = next((p for p in candidates if os.path.isfile(p)), None)
        if hit is None:
            raise FileNotFoundError(
                "未找到数据集文件：%s（可在 binary_search_paths 中指定搜索目录）" % obj)
        return read_binary_dataset(hit)

    if isinstance(obj, list):
        records = [r for r in obj if isinstance(r, dict)]
        variables = []
        for r in records:
            for k in r.keys():
                if k not in variables:
                    variables.append(k)
        return {"domain": "UNSPECIFIED", "variables": variables,
                "records": records, "source": "list[dict]"}
    if not isinstance(obj, dict):
        return {"domain": "UNSPECIFIED", "variables": [], "records": [],
                "source": "invalid"}

    domain = str(obj.get("domain") or "UNSPECIFIED")
    # 优先 records（list[dict]）
    raw = obj.get("records")
    if raw is None:
        raw = obj.get("rows")
    records = []
    if isinstance(raw, list):
        if raw and isinstance(raw[0], dict):
            records = [r for r in raw if isinstance(r, dict)]
        elif raw and isinstance(raw[0], (list, tuple)):
            cols = obj.get("columns") or []
            colnames = [c.get("name") if isinstance(c, dict) else str(c)
                        for c in cols]
            if not colnames and raw[0]:
                colnames = ["COL%d" % i for i in range(len(raw[0]))]
            for row in raw:
                if isinstance(row, (list, tuple)):
                    records.append({colnames[i]: (row[i] if i < len(row) else None)
                                    for i in range(len(colnames))})
    variables = []
    if isinstance(obj.get("variables"), list):
        variables = [str(v) for v in obj["variables"]]
    for r in records:
        for k in r.keys():
            if k not in variables:
                variables.append(k)
    return {"domain": domain, "variables": variables, "records": records,
            "source": "dict"}


def validate_sdtm(dataset):
    """对归一化数据集做 SDTM/ADaM 结构性校验。契约见模块 docstring。"""
    domain = dataset.get("domain", "UNSPECIFIED")
    variables = [str(v).upper() for v in dataset.get("variables", [])]
    records = [{str(k).upper(): v for k, v in r.items()}
               for r in dataset.get("records", []) if isinstance(r, dict)]
    findings = []

    # 1) 域命名
    if ADAM_DOMAIN_RE.match(domain):
        pass
    elif SDTM_DOMAIN_RE.match(domain):
        pass
    else:
        findings.append({"severity": "WARNING", "code": "UNKNOWN-DOMAIN",
                         "message": "域名 %r 不符合 SDTM(2-8 大写)/ADaM(AD+...) 命名"
                         % domain})

    # 2) 必需变量
    required = REQUIRED_VARS.get(domain.upper(), DEFAULT_REQUIRED)
    present = set(variables)
    for rv in required:
        if rv not in present:
            findings.append({"severity": "ERROR", "code": "REQUIRED-VAR-MISSING",
                             "message": "域 %s 缺少必需变量 %s" % (domain, rv)})

    # 3) 关键变量非空（STUDYID / USUBJID）
    for key in ("STUDYID", "USUBJID"):
        if key in present:
            blanks = sum(1 for r in records if _is_blank(r.get(key)))
            if blanks:
                findings.append({"severity": "ERROR", "code": "KEY-BLANK",
                                 "message": "%s 存在空值（%d 行）" % (key, blanks)})

    # 4) USUBJID 唯一性
    if "USUBJID" in present:
        seen = set()
        dups = 0
        for r in records:
            u = r.get("USUBJID")
            if _is_blank(u):
                continue
            if u in seen:
                dups += 1
            else:
                seen.add(u)
        if dups:
            findings.append({"severity": "ERROR", "code": "USUBJID-DUP",
                             "message": "USUBJID 重复（%d 处）" % dups})

    # 5) 数值列类型（按变量名启发式）
    for var in variables:
        if NUMERIC_HINT_RE.match(str(var).upper()):
            bad = 0
            for r in records:
                v = r.get(var)
                if _is_blank(v):
                    continue
                if isinstance(v, bool) or not isinstance(v, (int, float)):
                    try:
                        float(str(v).strip())
                    except (TypeError, ValueError):
                        bad += 1
            if bad:
                findings.append({"severity": "WARNING", "code": "NUMERIC-INVALID",
                                 "message": "变量 %s 有 %d 处非数值取值" % (var, bad)})

    by_sev = {}
    for f in findings:
        by_sev[f["severity"]] = by_sev.get(f["severity"], 0) + 1
    return {"valid": by_sev.get("ERROR", 0) == 0, "findings": findings,
            "by_severity": by_sev, "domain": domain,
            "rule_version": RULE_VERSION}


def prepare(dataset):
    """制备：变量名大写、字符串 trim、可数值化则转数值（确定性）。"""
    new_vars = [str(v).upper() for v in dataset.get("variables", [])]
    new_records = []
    for r in dataset.get("records", []):
        nr = {}
        for k, v in r.items():
            nk = str(k).upper()
            if isinstance(v, str):
                v = v.strip()
                if v == "":
                    v = None
                else:
                    try:
                        if re.fullmatch(r"-?\d+(\.\d+)?", v):
                            v = float(v)
                            if v.is_integer():
                                v = int(v)
                    except (TypeError, ValueError):
                        pass
            nr[nk] = v
        new_records.append(nr)
    return {"domain": dataset.get("domain", "UNSPECIFIED"),
            "variables": new_vars, "records": new_records,
            "source": dataset.get("source", "prepared")}


# ══════════════════════════════════════════════════════════════════════════════
# 自检（simple / boundary / complex）
# ══════════════════════════════════════════════════════════════════════════════
def _assert(cond, label):
    if not cond:
        raise AssertionError("assert failed: " + label)


def _case_simple():
    """完整 DM 数据集：校验通过；制备后变量名大写、字符串 trim。"""
    obj = {"domain": "DM", "records": [
        {"studyid": "X-1", "usubjid": "01-001", "subjid": "001",
         "rfstdtc": "2026-01-01", "age": "51", "sex": " M "},
        {"studyid": "X-1", "usubjid": "01-002", "subjid": "002",
         "rfstdtc": "2026-02-01", "age": 47, "sex": "F"},
    ]}
    ds = read_dataset(obj)
    _assert(ds["domain"] == "DM" and ds["record_count"] == 2 if "record_count" in ds
            else len(ds["records"]) == 2, "simple: 读取记录数")
    v = validate_sdtm(ds)
    _assert(v["valid"] is True, "simple: 完整 DM 应 valid，findings=%s" % v["findings"])

    prep = prepare(ds)
    _assert(prep["variables"] == [s.upper() for s in ds["variables"]],
            "simple: 制备后变量名大写")
    _assert(prep["records"][0]["AGE"] == 51, "simple: 年龄字符串数值化")
    _assert(prep["records"][0]["SEX"] == "M", "simple: sex trim 去空白")
    print("PASS simple")


def _case_boundary():
    """边界：空记录、未知域、rows 形态、非 dict 输入。"""
    v = validate_sdtm({"domain": "DM", "variables": ["STUDYID"], "records": []})
    _assert(v["valid"] is False, "boundary: 空记录缺必需变量应 invalid"
            " (verified:False 规则)")
    _assert(any(f["code"] == "REQUIRED-VAR-MISSING" for f in v["findings"]),
            "boundary: 应报缺失必需变量")

    v2 = validate_sdtm({"domain": "weird", "variables": ["STUDYID", "USUBJID"],
                        "records": []})
    _assert(any(f["code"] == "UNKNOWN-DOMAIN" for f in v2["findings"]),
            "boundary: 非法域名应 WARNING")

    # rows 形态读取
    obj = {"domain": "AE", "columns": [{"name": "STUDYID"}, {"name": "USUBJID"}],
           "rows": [["X-1", "01-001"], ["X-1", "01-002"]]}
    ds = read_dataset(obj)
    _assert(len(ds["records"]) == 2 and ds["records"][0]["STUDYID"] == "X-1",
            "boundary: rows 形态应正确归一化")
    v3 = validate_sdtm(ds)
    _assert(any(f["code"] == "REQUIRED-VAR-MISSING" for f in v3["findings"]),
            "boundary: AE 缺必需变量应报")

    nv = validate_sdtm(read_dataset("not-a-dict"))
    _assert(nv["valid"] is False and nv["findings"], "boundary: 非法输入应报错")
    print("PASS boundary")


def _case_complex():
    """复合：缺变量 + USUBJID 重复 + 关键变量空 + 非数值 AGE → 多类 findings。"""
    obj = {"domain": "ADSL", "records": [
        {"STUDYID": "X-1", "USUBJID": "01-001", "SITEID": "01", "AGE": 51, "SEX": "M"},
        {"STUDYID": "X-1", "USUBJID": "01-001", "SITEID": "01", "AGE": "abc", "SEX": "F"},
        {"STUDYID": "", "USUBJID": "01-002", "SITEID": "01", "AGE": 60, "SEX": "M"},
    ]}
    ds = read_dataset(obj)
    v = validate_sdtm(ds)
    codes = {f["code"] for f in v["findings"]}
    for expect in ("USUBJID-DUP", "KEY-BLANK", "NUMERIC-INVALID"):
        _assert(expect in codes, "complex: 应命中 %s，实际 %s" % (expect, codes))
    _assert(v["valid"] is False, "complex: 含 ERROR 应 invalid"
            " (verified:False 规则)")
    # 制备对复合数据也应确定性输出（变量大写、非数值 AGE 保留原串 trim）
    prep = prepare(ds)
    _assert(prep["records"][1]["AGE"] == "abc", "complex: 非数值 AGE 制备后保留原串")
    _assert(prep["records"][2]["STUDYID"] is None, "complex: 空 STUDYID 制备后为 None")
    print("PASS complex")


def _case_binary():
    """二进制真实数据集（2026-12-06）：U1 补齐 sas7bdat/xpt 读取。缺夹具则 SKIP。"""
    base = os.path.expanduser(
        "~/.workbuddy/skills/ct-datacheck/tests/fixtures/pilot01-repo/"
        "updated-pilot-submission-package/900172/m5/datasets/cdiscpilot01"
    )
    dm = os.path.join(base, "tabulations", "sdtm", "dm.xpt")
    if not os.path.isfile(dm):
        print("SKIP binary（未找到 %s）" % dm)
        return

    ds = read_dataset(dm)
    _assert(ds["source"].startswith("binary:"), "binary: source 标记")
    _assert(ds["domain"] == "DM", "binary: 从文件名推断域名 DM，实际 %r" % ds["domain"])
    _assert(len(ds["records"]) == ds["metadata"]["row_count"], "binary: 行数一致")
    _assert(ds["variables"][:3] == ["STUDYID", "DOMAIN", "USUBJID"],
            "binary: 列顺序保真，实际 %r" % ds["variables"][:3])
    labels = {c["name"]: c["label"] for c in ds["metadata"]["columns"]}
    _assert(labels.get("USUBJID") == "Unique Subject Identifier",
            "binary: Label 保真，实际 %r" % labels.get("USUBJID"))

    v = validate_sdtm(ds)
    _assert(v["valid"] is True,
            "binary: 真实 DM 应通过结构校验，findings=%s" % v["findings"])

    # 非二进制扩展名不得误走二进制分支：str 输入且非 .xpt/.sas7bdat 时保持既有契约
    # （走 dict 分支，source='invalid'；真正的 JSON 文件由 CLI 层 json.load 处理）。
    with tempfile.TemporaryDirectory() as td:
        csv_path = os.path.join(td, "mini.csv")
        import pandas as pd
        pd.DataFrame({"STUDYID": ["X"], "USUBJID": ["S-1"], "AGE": [40]}
                   ).to_csv(csv_path, index=False)
        res = read_dataset(csv_path)
        _assert(not res["source"].startswith("binary:"),
                "非二进制扩展名不得走二进制分支，实际 %r" % res["source"])

    # 大文件投影：row_limit 生效
    lb = os.path.join(base, "tabulations", "sdtm", "lb.xpt")
    if os.path.isfile(lb):
        ds2 = read_binary_dataset(lb, row_limit=50)
        _assert(len(ds2["records"]) == 50, "binary: row_limit 投影生效")
    print("PASS binary")


def _self_test():
    _case_simple()
    _case_boundary()
    _case_complex()
    _case_binary()
    print("ALL PASS")
    return 0


# ══════════════════════════════════════════════════════════════════════════════
# CLI
# ══════════════════════════════════════════════════════════════════════════════
def main(argv=None):
    ap = argparse.ArgumentParser(
        description="CDISC SDTM/ADaM 读取·校验·制备（纯本地·零依赖）")
    ap.add_argument("--self-test", action="store_true", help="运行内置自检")
    ap.add_argument("--input", help="数据集文件（JSON 或 .xpt/.v8xpt/.sas7bdat）")
    ap.add_argument("--validate", action="store_true", help="运行结构性校验")
    ap.add_argument("--prepare", action="store_true", help="运行制备并输出")
    ap.add_argument("--out", help="--prepare 输出路径（省略打印到 stdout）")
    ap.add_argument("--encoding", default="auto",
                    help="二进制数据集编码（auto|utf-8|gb18030）")
    ap.add_argument("--row-limit", type=int, default=0, help="二进制读取行数上限")
    args = ap.parse_args(argv)

    if args.self_test:
        return _self_test()
    if not args.input:
        ap.error("需提供 --input，或使用 --self-test")

    low = args.input.lower()
    try:
        if low.endswith(_BINARY_EXT):
            ds = read_binary_dataset(args.input, encoding=args.encoding,
                                     row_limit=args.row_limit)
        else:
            with open(args.input, encoding="utf-8") as f:
                obj = json.load(f)
            ds = read_dataset(obj)
    except (OSError, json.JSONDecodeError) as exc:
        print("错误：读取 %s 失败：%s" % (args.input, exc), file=sys.stderr)
        return 2
    except ImportError as exc:
        print("错误：读取二进制 SAS 数据集需要 pandas + pyreadstat → %s" % exc,
              file=sys.stderr)
        return 2
    if args.prepare:
        out = prepare(ds)
        text = json.dumps(out, ensure_ascii=False, indent=2)
        if args.out:
            parent = os.path.dirname(os.path.abspath(args.out))
            if parent:
                os.makedirs(parent, exist_ok=True)
            with open(args.out, "w", encoding="utf-8") as f:
                f.write(text)
            print("已写出制备结果：%s" % args.out)
        else:
            sys.stdout.write(text + "\n")
        return 0

    # 默认 / --validate：校验
    result = validate_sdtm(ds)
    text = json.dumps(result, ensure_ascii=False, indent=2)
    sys.stdout.write(text + "\n")
    print("域 %s：%s（ERROR %d / WARNING %d）"
          % (ds.get("domain"),
             "VALID" if result["valid"] else "INVALID",
             result["by_severity"].get("ERROR", 0),
             result["by_severity"].get("WARNING", 0)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
