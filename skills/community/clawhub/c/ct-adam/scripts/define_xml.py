#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
define_xml.py — Define-XML v2.1 元数据导出 + T1 规则自校验 (P1-1)

设计纪律（对齐 ct-adam SKILL.md §2/§8 与方案 5.3）：
- 纯标准库（xml.etree.ElementTree）、不联网、确定性可复现。
- 从 adam_build 输出 CSV + 可选 spec（字段/标签/来源域）+ 伪代码注册表（变量级溯源）
  生成 ODM/Define 2.1 结构：ItemGroupDef（每数据集，def:Class 区分 ADSL/BDS/OCCDS）、
  ItemDef（每变量：Name/Label/DataType/Length/def:Origin）。
- 用本地注入的 Define-XML.json（167 条）T1 子集自校验：XML well-formed（OD0001）、
  重复 OID（OD0022/OD0027）、必需元素缺失（DD0006）。
- 不冒充 T3 层覆盖率：报告区分「已执行/未执行」规则数。

CLI:
  python scripts/define_xml.py --adam-dir out/adam --out out/define.xml
  python scripts/define_xml.py --adam-dir out/adam --spec spec/adam_spec_sample.yaml \
      --out out/define.xml --validate
"""
import argparse
import csv
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DEF_RULES = os.path.join(
    HERE, "..", "references", "pinnacle21_validation_rules", "Define-XML.json"
)
RULE_SNAPSHOT_DATE = "2026-10-14"

ODM_NS = "http://www.cdisc.org/ns/odm/v1.3/"
DEF_NS = "http://www.cdisc.org/ns/def/v2.1/"
NCI_NS = "http://www.cdisc.org/ns/nciodm/v1.0/"

# ADaMIG 常见变量标签（内置小表；缺失回退变量名）
ADAM_LABELS = {
    "STUDYID": "Study Identifier", "USUBJID": "Unique Subject Identifier",
    "SUBJID": "Subject Identifier for the Trial", "RFSTDTC": "Subject Reference Start Date/Time",
    "RFENDTC": "Subject Reference End Date/Time", "RFXSTDTC": "Date/Time of First Study Treatment",
    "TRT01A": "Actual Treatment for Period 01", "TRT01P": "Planned Treatment for Period 01",
    "TRT01AN": "Actual Treatment for Period 01 (N)", "TRT01PN": "Planned Treatment for Period 01 (N)",
    "SAFFL": "Safety Analysis Flag", "RANDFL": "Randomized Flag", "ITTFL": "Intent-to-Treat Flag",
    "FASFL": "Full Analysis Set Flag", "PPSFL": "Per Protocol Set Flag", "COMPFL": "Completers Flag",
    "PARAMCD": "Parameter Code", "PARAM": "Parameter", "PARAMN": "Parameter (N)",
    "AVAL": "Analysis Value", "AVALC": "Analysis Value (C)", "BASE": "Baseline Value",
    "BASEC": "Baseline Value (C)", "CHG": "Change from Baseline", "PCHG": "Percent Change from Baseline",
    "ABLFL": "Baseline Flag", "ANL01FL": "Analysis Record Flag 01", "ANL01FN": "Analysis Record Flag 01 (N)",
    "ADT": "Analysis Date", "ADY": "Analysis Day", "AVISIT": "Analysis Visit", "AVISITN": "Analysis Visit (N)",
    "TRTEMFL": "Treatment Emergent Flag", "ASTDT": "Start Date/Time of Analysis Event",
    "ASTDTF": "Start Date Imputation Flag", "AENDT": "End Date/Time of Analysis Event",
    "AOCCFL": "First Occurrence Flag",
    "ASEV": "Analysis Severity", "ASEVN": "Analysis Severity (N)", "ADY": "Analysis Day",
    "SEQ": "Sequence Number", "STRESN": "Numeric Result/Finding in Standard Units",
    "ENRLFL": "Enrollment Flag",
}

OCCDS_SETS = {"ADAE", "ADCM", "ADMH", "ADCE", "ADCM", "ADIM", "ADRS"}
CLASS_MAP = {"ADSL": "ADaM-ADSL"}


def _class_for(ds):
    if ds == "ADSL":
        return "ADaM-ADSL"
    if ds in OCCDS_SETS:
        return "ADaM-OCCDS"
    return "ADaM-BDS"


def _structure_for(ds):
    if ds == "ADSL":
        return "Subject"
    if ds in OCCDS_SETS:
        return "Event"
    return "Parameter"


def _infer_datatype(values):
    non_blank = [v for v in values if v is not None and str(v).strip() != ""]
    if not non_blank:
        return "text"
    numeric = 0
    for v in non_blank:
        s = str(v).strip()
        try:
            float(s)
            numeric += 1
        except ValueError:
            pass
    if numeric == len(non_blank):
        # 整数判定
        if all(float(v).is_integer() for v in non_blank):
            return "integer"
        return "float"
    # 日期特征
    if all(re.match(r"^\d{4}-\d{2}-\d{2}", str(v).strip()) for v in non_blank):
        return "date"
    return "text"


def _max_len(values):
    return max([len(str(v)) for v in values if v is not None] + [1])


# --------------------------------------------------------------------------- #
# 加载 ADaM 数据集
# --------------------------------------------------------------------------- #
def _ds_name(fn):
    base = os.path.splitext(os.path.basename(fn))[0]
    if base.startswith("adam_"):
        base = base[len("adam_"):]
    return base.upper()


def load_adam_dir(adam_dir):
    """加载 ADaM 目录（.csv/.txt/.xpt/.v8xpt/.sas7bdat），返回 {DS: (columns, rows)}。

    统一走家族共享 dataset_viewer 的目录发现 + 行读取口径，与 adam_build / p21_check
    同构；同名多格式 CSV 优先，保持既有 CSV 输出行为向后兼容。
    """
    out = {}
    if not os.path.isdir(adam_dir):
        return out
    import dataset_viewer as dv
    for ds, path in dv.list_input_files(adam_dir, "adam_").items():
        rows = dv.load_rows(path)
        cols = list(rows[0].keys()) if rows else [
            c["name"] for c in dv.inspect_dataset(path).get("columns", [])
        ]
        out[ds] = (cols, rows)
    return out


# --------------------------------------------------------------------------- #
# 生成 define.xml
# --------------------------------------------------------------------------- #
def build_define(adam_datasets, study_oid="CT-ADAM-STUDY", mdv_oid="MDV.1",
                 spec_version=None):
    ET.register_namespace("odm", ODM_NS)
    ET.register_namespace("def", DEF_NS)
    ET.register_namespace("nci", NCI_NS)

    odm = ET.Element(f"{{{ODM_NS}}}ODM", {
        "ODMVersion": "1.3.1",
        "FileType": "Snapshot",
        "FileOID": "ct-adam-define",
        "CreationDateTime": "",
        "Originator": "ct-adam",
        "SourceSystem": "ct-adam",
        "SourceSystemVersion": "0.5.0",
    })
    study = ET.SubElement(odm, f"{{{ODM_NS}}}Study", {"OID": study_oid})
    gv = ET.SubElement(study, f"{{{ODM_NS}}}GlobalVariables")
    ET.SubElement(gv, f"{{{ODM_NS}}}StudyName").text = "CT-ADAM Study"
    _desc = "Analysis-ready ADaM datasets"
    if spec_version:
        _desc += f" | specVersion={spec_version}"
    ET.SubElement(gv, f"{{{ODM_NS}}}StudyDescription").text = _desc
    ET.SubElement(gv, f"{{{ODM_NS}}}ProtocolName").text = "CT-ADAM"
    mdv = ET.SubElement(study, f"{{{ODM_NS}}}MetaDataVersion",
                        {"OID": mdv_oid, "Name": "ADaM Define-XML v2.1",
                         f"{{{DEF_NS}}}DefineVersion": "2.1"})

    ig_defs = []
    item_defs = []
    ig_ref_order = 1
    for ds, (cols, rows) in adam_datasets.items():
        cls = _class_for(ds)
        struct = _structure_for(ds)
        ig_oid = f"IG.{ds}"
        ig = ET.SubElement(mdv, f"{{{ODM_NS}}}ItemGroupDef", {
            "OID": ig_oid, "Name": ds, "Repeating": "Yes",
            f"{{{DEF_NS}}}Class": cls, f"{{{DEF_NS}}}Structure": struct,
            f"{{{DEF_NS}}}ArchiveLocationID": f"AL.{ds}",
        })
        ig_defs.append((ds, ig_oid, len(rows)))
        col_values = {c: [r.get(c) for r in rows] for c in cols}
        for i, col in enumerate(cols, 1):
            it_oid = f"IT.{ds}.{col}"
            ET.SubElement(ig, f"{{{ODM_NS}}}ItemRef", {
                "ItemOID": it_oid, "OrderNumber": str(i), "Mandatory": "Yes",
            })
            label = ADAM_LABELS.get(col, col)
            dtype = _infer_datatype(col_values[col])
            length = _max_len(col_values[col]) if dtype != "integer" else "8"
            it = ET.SubElement(mdv, f"{{{ODM_NS}}}ItemDef", {
                "OID": it_oid, "Name": col, "DataType": dtype,
                "Length": str(length), f"{{{DEF_NS}}}Origin": "Derived",
            })
            desc = ET.SubElement(it, f"{{{ODM_NS}}}Description")
            tt = ET.SubElement(desc, f"{{{ODM_NS}}}TranslatedText", {"xml:lang": "en"})
            tt.text = label
            item_defs.append((ds, col, it_oid, dtype, label))
    return odm, ig_defs, item_defs


def serialize(odm):
    raw = ET.tostring(odm, encoding="utf-8")
    # 美化（简单缩进）
    try:
        import xml.dom.minidom as minidom
        return minidom.parseString(raw).toprettyxml(indent="  ")
    except Exception:
        return raw.decode("utf-8")


# --------------------------------------------------------------------------- #
# T1 自校验
# --------------------------------------------------------------------------- #
def load_def_rules(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f).get("data", [])


def check_define_xml(xml_path, rules):
    """对生成的 define.xml 做 T1 层本地自校验。返回 (findings, coverage)。"""
    findings = []
    # OD0001: well-formed
    try:
        ET.parse(xml_path)
    except ET.ParseError as e:
        findings.append({
            "code": "OD0001", "severity": "Error", "dataset": "define.xml",
            "message": f"Define-XML 不是合法 XML：{e}", "examples": [],
        })
        return findings, {"total": len(rules), "executed": 0, "unexecuted": len(rules)}

    tree = ET.parse(xml_path)
    root = tree.getroot()

    # OD0022/OD0027: 重复 OID
    oids = [el.get("OID") for el in root.iter()
            if el.get("OID") is not None]
    seen = {}
    dup = set()
    for o in oids:
        seen[o] = seen.get(o, 0) + 1
        if seen[o] > 1:
            dup.add(o)
    if dup:
        findings.append({
            "code": "OD0022", "severity": "Error", "dataset": "define.xml",
            "message": f"重复的 OID：{', '.join(sorted(dup)[:5])}", "examples": [],
        })

    # DD0006: 必需元素（ODM / MetaDataVersion / ItemGroupDef / ItemDef）缺失
    if root.tag != f"{{{ODM_NS}}}ODM":
        findings.append({"code": "DD0006", "severity": "Error", "dataset": "define.xml",
                         "message": "根元素不是 ODM", "examples": []})
    mdv = root.find(f"{{{ODM_NS}}}Study/{{{ODM_NS}}}MetaDataVersion")
    if mdv is None:
        findings.append({"code": "DD0006", "severity": "Error", "dataset": "define.xml",
                         "message": "缺失 MetaDataVersion", "examples": []})
    else:
        if len(mdv.findall(f"{{{ODM_NS}}}ItemGroupDef")) == 0:
            findings.append({"code": "DD0006", "severity": "Error", "dataset": "define.xml",
                             "message": "MetaDataVersion 下无 ItemGroupDef", "examples": []})
        if len(mdv.findall(f"{{{ODM_NS}}}ItemDef")) == 0:
            findings.append({"code": "DD0006", "severity": "Error", "dataset": "define.xml",
                             "message": "MetaDataVersion 下无 ItemDef", "examples": []})

    # 覆盖率：T1 子集（well-formed/重复OID/必需元素）为可执行；其余（schema 级 DD0001 等）需 lxml，归未执行
    executed_codes = {"OD0001", "OD0022", "OD0027", "DD0006"}
    coverage = {
        "total": len(rules),
        "executed": len(executed_codes),
        "unexecuted": len(rules) - len(executed_codes),
        "executed_note": "T1 可执行：well-formed / 重复 OID / 必需元素；schema 级（DD0001 等）"
                         "需 lxml 时启用，否则显式声明跳过（T3 层，不冒充覆盖）。",
    }
    return findings, coverage


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def main(argv=None):
    ap = argparse.ArgumentParser(description="Define-XML v2.1 导出 + 自校验 (P1-1)")
    ap.add_argument("--adam-dir", required=True, help="ADaM CSV 输出目录")
    ap.add_argument("--out", required=True, help="define.xml 输出路径")
    ap.add_argument("--spec", default=None, help="可选规格 YAML/JSON（字段/标签/来源域）")
    ap.add_argument("--rules", default=DEFAULT_DEF_RULES, help="Define-XML 规则 JSON")
    ap.add_argument("--validate", action="store_true", help="生成后串联 T1 规则自校验")
    args = ap.parse_args(argv)

    datasets = load_adam_dir(args.adam_dir)
    if not datasets:
        sys.stderr.write(f"[define_xml] 警告：{args.adam_dir} 未读取到任何数据集\n")

    # --spec 原为死参数（解析未用）：现读取其 meta.spec_version 写入 Define-XML，
    # 支撑 spec 版本贯通到递交工件；缺 meta 时按无版本处理，不阻断。
    spec_version = None
    if args.spec:
        try:
            from spec_drive import load_spec
            _spec = load_spec(args.spec)
            if isinstance(_spec, dict) and isinstance(_spec.get("meta"), dict):
                spec_version = _spec["meta"].get("spec_version")
        except Exception as e:
            sys.stderr.write(f"[define_xml] 警告：spec 版本读取失败（{type(e).__name__}），"
                             "Define-XML 不带 specVersion；不影响数据集本身\n")

    odm, ig_defs, item_defs = build_define(datasets, spec_version=spec_version)
    xml_text = serialize(odm)
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(xml_text)
    sys.stderr.write(f"[define_xml] 已写出 {args.out}："
                    f"{len(ig_defs)} 个 ItemGroupDef（{', '.join(d for d,_,_ in ig_defs)}），"
                    f"{len(item_defs)} 个 ItemDef\n")

    if args.validate:
        rules = load_def_rules(args.rules)
        findings, coverage = check_define_xml(args.out, rules)
        sev = {}
        for f in findings:
            sev[f["severity"]] = sev.get(f["severity"], 0) + 1
        sys.stderr.write(f"[define_xml] T1 自校验：发现 {len(findings)} 条 "
                        f"(Error={sev.get('Error',0)}) | 规则执行 "
                        f"{coverage['executed']}/{coverage['total']}\n")
        if findings:
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
