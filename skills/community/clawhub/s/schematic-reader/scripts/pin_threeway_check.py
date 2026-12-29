#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""引脚三方核对、物理属性检查与网络标签连线提示（schematic-reader 增补工具）。

风险标签：Read-Only / Headless（只读本地 JSON，不修改原理图，不执行第三方代码）。

三个子命令：
  audit     符号引脚号 ↔ 封装焊盘号 ↔ 手册脚位三方核对（强制显式 --refdes 或 --all，A6）
  physical  物理属性检查（封装/位号/pins 字段完整性），单列输出，绝不混入 ERC
  labels    网络标签连线告警：同名网络标签在电气上相连，图面看不到导线不等于没连

退出码：0=无 ERROR（可能有 WARN 或 unverified）/ 1=存在 ERROR 或核对未通过 / 2=用法或输入文件错误。
"""
import argparse
import json
import re
import sys

for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        try:
            _s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

RISK_LABEL = "Read-Only / Headless"
LETTER_FUNC_RE = re.compile(r"^[A-Za-z]{1,3}[0-9]{0,2}$")
BJT_MOS_LETTERS = {"B", "C", "E", "G", "D", "S", "B1", "B2", "E1", "E2"}


class InputError(Exception):
    pass


def norm_func(v):
    return re.sub(r"[\s_\-./()]+", "", str(v or "")).upper()


def is_letter_keyed(refdes, comp):
    if comp.get("letterKeyed") is not None:
        return bool(comp["letterKeyed"])
    if str(refdes).upper().startswith("Q"):
        return True
    names = {str(v).strip().upper() for v in (comp.get("symbolPins") or {}).values()}
    return bool(names) and names.issubset(BJT_MOS_LETTERS)


def load_json_strict(path, no_dup_keys=True):
    try:
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
    except OSError as exc:
        raise InputError("读不到文件 %s：%s" % (path, exc))

    duplicates = []

    def hook(pairs):
        seen = {}
        for k, v in pairs:
            if k in seen:
                duplicates.append(k)
            seen[k] = v
        return seen

    try:
        doc = json.loads(text, object_pairs_hook=hook if no_dup_keys else None)
    except json.JSONDecodeError as exc:
        raise InputError("不是合法 JSON（%s）" % exc)
    if not isinstance(doc, dict):
        raise InputError("JSON 顶层必须是对象")
    return doc, duplicates


def load_components_any(doc):
    comps = doc.get("components")
    if not isinstance(comps, dict):
        raise InputError("缺少 components 对象")
    return comps


# ---------------------------------------------------------------- audit

def audit_spec(spec_path, refdes=None, all_flag=False):
    if not refdes and not all_flag:
        raise InputError("A6 显式目标要求：必须显式传 --refdes <位号...> 或显式传 --all，禁止默认作用于全表/隐式选中集")
    doc, _ = load_json_strict(spec_path)
    comps = load_components_any(doc)
    targets = sorted(comps) if all_flag else list(dict.fromkeys(refdes))
    issues = []
    unverified = []
    results = []
    pkg_pinouts = {}

    for ref in targets:
        comp = comps.get(ref)
        if comp is None:
            issues.append({"code": "PT-REFDES-NOT-FOUND", "severity": "ERROR", "refdes": ref,
                           "detail": "规格文件中不存在该位号；禁止猜测相近位号顶替"})
            continue
        if not isinstance(comp, dict):
            issues.append({"code": "PT-COMP-NOT-OBJECT", "severity": "ERROR", "refdes": ref,
                           "detail": "器件条目不是对象"})
            continue

        sym = {str(k): str(v) for k, v in (comp.get("symbolPins") or {}).items()}
        pads_raw = comp.get("footprintPads")
        if isinstance(pads_raw, dict):
            pads = {str(k) for k in pads_raw}
        elif isinstance(pads_raw, list):
            pads = {str(x) for x in pads_raw}
        else:
            pads = set()
        ds = {str(k): str(v) for k, v in (comp.get("datasheetPins") or {}).items()}
        fp_map = {str(k): str(v) for k, v in (comp.get("footprintPinMap") or {}).items()}
        letter_keyed = is_letter_keyed(ref, comp)

        sym_nums, pad_nums = set(sym), pads
        if sym_nums != pad_nums:
            issues.append({
                "code": "PT-PAD-SET-MISMATCH", "severity": "ERROR", "refdes": ref,
                "symbolOnly": sorted(sym_nums - pad_nums),
                "footprintOnly": sorted(pad_nums - sym_nums),
                "detail": "符号引脚号集合与封装焊盘号集合不一致（核对封装选型或符号建库）",
            })

        if not ds:
            unverified.append({
                "code": "PT-DATASHEET-MISSING", "refdes": ref, "status": "UNVERIFIED",
                "detail": "未提供 datasheetPins（手册脚号→功能），手册侧一致性未判定，不得当作核对通过",
            })
        else:
            for num in sorted(sym_nums & set(ds)):
                a, b = norm_func(sym[num]), norm_func(ds[num])
                if a and b and a != b:
                    code = "PT-LETTER-MAP-CONFLICT" if letter_keyed else "PT-SYMBOL-DS-FUNC-MISMATCH"
                    issues.append({
                        "code": code, "severity": "ERROR", "refdes": ref, "pin": num,
                        "symbolFunc": sym[num], "datasheetFunc": ds[num],
                        "detail": "符号该脚号功能与手册不一致；脚序错位（如 SOT-23 C/B/E 排列差异）会导致焊上即不工作",
                    })

        for num, fval in sorted(fp_map.items()):
            if num in sym and norm_func(sym[num]) != norm_func(fval):
                issues.append({
                    "code": "PT-FOOTPRINT-MAP-MISMATCH", "severity": "ERROR", "refdes": ref, "pin": num,
                    "symbolFunc": sym[num], "footprintFunc": fval,
                    "detail": "符号与封装对同一脚号的功能映射不同，须核封装焊盘编号方向与顶/底视图",
                })

        pin_map_for_pkg = ds or sym
        pkg = comp.get("package")
        if pkg:
            pkg_pinouts.setdefault(str(pkg), []).append((ref, dict(pin_map_for_pkg)))

        results.append({
            "refdes": ref,
            "part": comp.get("part") or comp.get("mpn") or "",
            "package": pkg or "",
            "letterKeyed": letter_keyed,
            "symbolPinCount": len(sym),
            "footprintPadCount": len(pads),
            "datasheetChecked": bool(ds),
        })

    conflicts = []
    for pkg, items in sorted(pkg_pinouts.items()):
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                r1, m1 = items[i]
                r2, m2 = items[j]
                shared = set(m1) & set(m2)
                diffs = {p: {"a": m1[p], "b": m2[p]} for p in sorted(shared)
                         if norm_func(m1[p]) != norm_func(m2[p])}
                if diffs:
                    conflicts.append({
                        "code": "PT-SAME-PKG-PINOUT-DIFF", "severity": "WARN",
                        "package": pkg, "refdesA": r1, "refdesB": r2, "diffPins": diffs,
                        "detail": "同封装不同器件/符号的脚号→功能映射不同；必须按字母功能名映射并逐个回手册确认，严禁按数字脚号照搬",
                    })
    issues.extend(conflicts)

    letter_notes = []
    for item in results:
        if item["letterKeyed"]:
            letter_notes.append("%s：检测到字母功能键控器件（三极管/MOS 等），映射按字母功能名（如 B→B、C→C、E→E 或 G/D/S）而非默认 1→1 数字顺序" % item["refdes"])

    error_count = sum(1 for x in issues if x["severity"] == "ERROR")
    return {
        "mode": "audit",
        "riskLabel": RISK_LABEL,
        "status": "FAIL" if error_count else ("CONDITIONAL_UNVERIFIED" if unverified else "PASS_CHECKED_ITEMS"),
        "requestedRefdes": targets,
        "selectionMode": "explicit_refdes" if refdes else "explicit_all",
        "checkedComponents": results,
        "issues": issues,
        "unverified": unverified,
        "letterMappingAdvice": letter_notes,
        "errorCount": error_count,
        "limitations": ["三方核对只证明脚号与功能映射一致，不证明外围电气参数正确；未给 datasheetPins 的器件一律记 UNVERIFIED。"],
    }


# ---------------------------------------------------------------- physical

def physical_check(netlist_path):
    doc, dup_keys = load_json_strict(netlist_path)
    comps = load_components_any(doc)
    findings = []
    for k in sorted(set(dup_keys)):
        findings.append({"code": "PHY-DUP-KEY-IN-JSON", "severity": "WARN", "field": k,
                         "detail": "JSON 文本中出现重复键 %s（解析后后者覆盖前者），原始导出可能存在重复位号或重复网络" % k})
    empty_pins_nonfid = []
    for ref, comp in sorted(comps.items()):
        if not ref or not str(ref).strip():
            findings.append({"code": "PHY-REFDES-EMPTY", "severity": "ERROR", "refdes": ref,
                             "detail": "位号为空字符串"})
            continue
        if not isinstance(comp, dict):
            findings.append({"code": "PHY-COMP-INVALID", "severity": "ERROR", "refdes": ref,
                             "detail": "器件条目不是对象"})
            continue
        fp = comp.get("footprint", comp.get("package"))
        if fp is None or not str(fp).strip() or str(fp).strip().upper() in ("N.A.", "NA", "NONE", "TBD"):
            findings.append({"code": "PHY-FOOTPRINT-EMPTY", "severity": "WARN", "refdes": ref,
                             "value": fp,
                             "detail": "物理封装字段为空或未填写（原理图 ERC 通常不报此项）"})
        pins = comp.get("pins")
        if not isinstance(pins, dict):
            findings.append({"code": "PHY-PINS-NOT-DICT", "severity": "WARN", "refdes": ref,
                             "detail": "pins 字段缺失或不是对象"})
        elif not pins and not str(ref).startswith(("Fid", "TP", "MH", "FID")):
            empty_pins_nonfid.append(ref)

    if empty_pins_nonfid:
        findings.append({"code": "PHY-PINS-EMPTY-LIST", "severity": "WARN",
                         "refdesList": empty_pins_nonfid,
                         "detail": "以下非基准点器件在网表中没有任何引脚（可能被跳过导出或符号异常）"})
    errors = sum(1 for x in findings if x["severity"] == "ERROR")
    block = {
        "scope": "物理属性检查（封装字段、位号键、引脚字段完整性）",
        "note": "物理属性检查 ≠ ERC（电气规则检查）。ERC 查驱动冲突/单脚网络/电源短路等电气规则；封装字段为空、物理封装名不规范不在 ERC 范围，本区块单列不混入 ERC 结果。",
        "componentCount": len(comps),
        "findings": findings,
        "errorCount": errors,
    }
    return {
        "mode": "physical",
        "riskLabel": RISK_LABEL,
        "physicalPropertyCheck": block,
        "ercIncluded": False,
        "ercResult": None,
    }


# ---------------------------------------------------------------- labels

def _pin_net(entry):
    if isinstance(entry, dict):
        return entry.get("net") or ""
    return str(entry or "")


def label_check(netlist_path, net_filter=None):
    doc, _ = load_json_strict(netlist_path)
    comps = load_components_any(doc)
    nets_index = doc.get("nets") if isinstance(doc.get("nets"), dict) else {}
    pin_members = {}
    for ref, comp in comps.items():
        if not isinstance(comp, dict):
            continue
        pins = comp.get("pins") or {}
        if isinstance(pins, dict):
            for pnum, entry in pins.items():
                net = _pin_net(entry)
                if net:
                    pin_members.setdefault(net, []).append("%s.%s" % (ref, pnum))

    all_nets = sorted(set(pin_members) | {str(k) for k in nets_index})
    if net_filter:
        all_nets = [n for n in all_nets if n in net_filter]

    groups = []
    warnings = []
    for net in all_nets:
        members = sorted(set(pin_members.get(net, [])))
        # 补充只在 nets 索引里出现的成员
        idx_entry = nets_index.get(net)
        if isinstance(idx_entry, dict):
            for ref, plist in idx_entry.items():
                for p in (plist if isinstance(plist, list) else [plist]):
                    members.append("%s.%s" % (ref, p))
        elif isinstance(idx_entry, list):
            members.extend(str(x) for x in idx_entry)
        members = sorted(set(members))

        if len(members) >= 2:
            groups.append({
                "netLabel": net,
                "memberCount": len(members),
                "members": members,
                "warning": "LBL-NET-LABEL-NOT-WIRE",
            })
        pin_count = len(pin_members.get(net, []))
        if pin_count > 0 and net not in nets_index and isinstance(doc.get("nets"), dict):
            warnings.append({"code": "LBL-NET-INDEX-MISSING", "netLabel": net, "pinCount": pin_count,
                             "detail": "引脚带该网络标签，但顶层 nets 索引未收录（网名不一致或导出裁剪）"})

    cross_sheet = []
    for net in all_nets:
        pages = set()
        for ref, comp in comps.items():
            if not isinstance(comp, dict):
                continue
            pins = comp.get("pins") or {}
            if not isinstance(pins, dict):
                continue
            sheet = comp.get("sheet") or comp.get("page") or ""
            for pnum, entry in pins.items():
                if _pin_net(entry) == net and isinstance(entry, dict) and entry.get("sheet"):
                    sheet = entry["sheet"]
                if _pin_net(entry) == net and sheet:
                    pages.add(str(sheet))
        if len(pages) > 1:
            cross_sheet.append({"netLabel": net, "sheets": sorted(pages), "warning": "LBL-CROSS-SHEET-SAME-NAME"})

    return {
        "mode": "labels",
        "riskLabel": RISK_LABEL,
        "status": "WARN_LABEL_CONNECTIVITY" if groups or warnings else "NO_SHARED_LABEL",
        "labelConnectionGroups": groups,
        "crossSheetLabelNets": cross_sheet,
        "labelWarnings": warnings,
        "note": "网络标签连线告警：同名网络标签在电气上是连通的，即使原理图图面上看不到导线连接。审图或 AI 只沿可见走线/导线追踪会漏掉标签连接；连通性结论必须按网络名展开全部成员引脚核对。",
        "ercIncluded": False,
    }


# ---------------------------------------------------------------- selftest

def run_selftest():
    import os
    import tempfile

    tmp = tempfile.mkdtemp(prefix="ptc_selftest_")
    try:
        def dump(name, obj):
            p = os.path.join(tmp, name)
            with open(p, "w", encoding="utf-8") as fh:
                json.dump(obj, fh, ensure_ascii=False)
            return p

        clean_spec = dump("clean.json", {"components": {
            "Q1": {"package": "SOT-23", "symbolPins": {"1": "B", "2": "E", "3": "C"},
                   "footprintPads": ["1", "2", "3"], "datasheetPins": {"1": "B", "2": "E", "3": "C"}}
        }})
        bad_spec = dump("bad.json", {"components": {
            "Q2": {"package": "SOT-23", "symbolPins": {"1": "C", "2": "B", "3": "E"},
                   "footprintPads": ["1", "2", "3"], "datasheetPins": {"1": "B", "2": "E", "3": "C"}}
        }})
        nl = dump("nl.netlist.json", {
            "universalNetlistSchemaVersion": 1,
            "components": {
                "R1": {"pins": {"1": "VCC", "2": "SIG_A"}, "footprint": "0603"},
                "R2": {"pins": {"1": "VCC", "2": "SIG_B"}, "footprint": ""},
            },
            "nets": {"VCC": {"R1": ["1"], "R2": ["1"]}, "SIG_A": {"R1": ["2"]}, "SIG_B": {"R2": ["2"]}},
        })
        r_clean = audit_spec(clean_spec, refdes=["Q1"])
        assert r_clean["status"] == "PASS_CHECKED_ITEMS" and r_clean["errorCount"] == 0
        r_bad = audit_spec(bad_spec, refdes=["Q2"])
        assert r_bad["status"] == "FAIL" and any(i["code"] == "PT-LETTER-MAP-CONFLICT" for i in r_bad["issues"])
        try:
            audit_spec(clean_spec)
        except InputError:
            pass
        else:
            raise AssertionError("未传 --refdes 且未传 --all 必须拒绝（A6）")
        ph = physical_check(nl)
        codes = {f["code"] for f in ph["physicalPropertyCheck"]["findings"]}
        assert "PHY-FOOTPRINT-EMPTY" in codes and ph["ercIncluded"] is False
        lb = label_check(nl)
        nets = {g["netLabel"] for g in lb["labelConnectionGroups"]}
        assert nets == {"VCC"}, nets
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)
    print("pin_threeway_check selftest OK (4 groups)")
    return 0


def main(argv=None):
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--format", choices=("text", "json"), default=argparse.SUPPRESS,
                        help="输出格式 text/json（子命令前后均可放）")
    ap = argparse.ArgumentParser(description="引脚三方核对 / 物理属性检查 / 网络标签连线提示（只读）", parents=[common])
    ap.add_argument("--selftest", action="store_true", help="离线自检（纯标准库）")
    sub = ap.add_subparsers(dest="cmd")

    p = sub.add_parser("audit", help="三方引脚核对（强制显式 --refdes 或 --all）", parents=[common])
    p.add_argument("--spec", required=True, help="三方核对规格 JSON")
    p.add_argument("--refdes", nargs="+", default=None, help="显式指定位号列表")
    p.add_argument("--all", action="store_true", help="显式声明对规格文件全部位号核对")
    p.add_argument("--strict", action="store_true", help="严格门禁模式（P0-1）：除 ERROR 外，WARN 或未判定项（unverified 非空）也返回退出码 1")

    p = sub.add_parser("physical", help="物理属性检查（单列，不等于 ERC）", parents=[common])
    p.add_argument("--netlist", required=True, help=".netlist.json 或含 components 的 JSON")

    p = sub.add_parser("labels", help="网络标签连线告警", parents=[common])
    p.add_argument("--netlist", required=True, help=".netlist.json 或含 components 的 JSON")
    p.add_argument("--net", nargs="+", default=None, help="只看指定网络标签")

    args = ap.parse_args(argv)
    if args.selftest or args.cmd is None:
        if args.selftest:
            return run_selftest()
        ap.print_help()
        return 0
    try:
        if args.cmd == "audit":
            out = audit_spec(args.spec, refdes=args.refdes, all_flag=args.all)
            rc = 1 if out["errorCount"] else 0
            if getattr(args, "strict", False) and (
                    out.get("unverified") or any(i.get("severity") == "WARN" for i in out.get("issues", []))):
                rc = 1
        elif args.cmd == "physical":
            out = physical_check(args.netlist)
            rc = 1 if out["physicalPropertyCheck"]["errorCount"] else 0
        else:
            out = label_check(args.netlist, net_filter=args.net)
            rc = 0
    except InputError as exc:
        msg = {"error": str(exc), "code": "INPUT_OR_USAGE_ERROR"}
        print(json.dumps(msg, ensure_ascii=False, indent=2) if (getattr(args, "format", None) or "text") == "json" else "错误：%s" % exc)
        return 2

    fmt = getattr(args, "format", None) or "text"
    if fmt == "json":
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        if args.cmd == "audit":
            print("三方核对 status=%s errorCount=%d selection=%s" % (out["status"], out["errorCount"], out["selectionMode"]))
            for i in out["issues"]:
                print("- [%s] %s %s %s" % (i["severity"], i["code"], i.get("refdes", i.get("package", "")), i.get("detail", "")))
            for u in out["unverified"]:
                print("- [UNVERIFIED] %s %s" % (u["refdes"], u["detail"]))
            for n in out["letterMappingAdvice"]:
                print("- [字母映射] " + n)
        elif args.cmd == "physical":
            print(out["physicalPropertyCheck"]["note"])
            for f in out["physicalPropertyCheck"]["findings"]:
                print("- [%s] %s %s %s" % (f["severity"], f["code"], f.get("refdes", ""), f.get("detail", "")))
        else:
            print(out["note"])
            for g in out["labelConnectionGroups"]:
                print("- 网络标签 %s 共 %d 脚：%s" % (g["netLabel"], g["memberCount"], ", ".join(g["members"][:12])))
    return rc


if __name__ == "__main__":
    sys.exit(main())
