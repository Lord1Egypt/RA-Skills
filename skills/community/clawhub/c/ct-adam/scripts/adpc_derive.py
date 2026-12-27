#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
adpc_derive.py -- ADaM PK 浓度数据集 ADPC（NCA-ready）派生辅助（纯本地·不联网）

参考来源
--------
RConsortium/pharma-skills 于 2026-10-23 合入 PR #225，新增 `admiral-adpc` 技能：
以 {admiral} 由 SDTM PC / EX 派生 ADaM PK 浓度数据集 ADPC / ADNCA，产出
  · 名义相对时间 NFRLT 与实际相对时间 AFRLT（相对给药时刻）
  · 给药记录（剂量、给药时间），作为 NCA 剂量归一化与 PK 参数计算的锚点
  · BLQ（低于定量下限）处理：不参与 NCA 数值计算
  · NCA-ready 输出，并补相对时间单位 RRLTU
本模块把其中**确定性**的部分以纯 Python 标准库实现（stdlib `datetime`，无第三方
依赖、无网络调用），便于在没有 R / {admiral} 环境的机器上直接产出可核对的
ADPC 记录与问题清单。

派生规则
--------
1. 给药锚点：对每条 PC 记录，取其所属 USUBJID 下**不晚于 PCDTC 的最近一次**
   EX 给药（多次给药研究按最近一次给药计算相对时间）。
   PCDTC 早于该受试者所有给药时间 -> 记 `PC_BEFORE_DOSE`，相对时间留空。
2. 相对时间：AFRLT = (PCDTC - EXDTC) 换算为小时；NFRLT 优先取 PC 记录自带的
   名义时间点（键 `NOMINAL_TIME` / `NFRLT` / `PCNTPT` / `NTPT`，单位为小时），
   缺省时回退为 AFRLT。两者均保留 6 位小数。
3. BLQ：`BLQ` 显式标记为真，或结果文本以 `<` 开头、取值为 BLQ / BQL / ND / NQ
   等时判为 BLQ -> AVAL 置 None、BLQ=True、NCA_READY=False，且**不**计入 issues。
4. NCA_READY：同时满足 非 BLQ、AVAL 有值、AFRLT 有值且 >= 0、锚点给药剂量有值。
5. 问题清单 issues（每条含 row / usubjid / code / message），不改变记录条数：
    MISSING_DOSE        该受试者在 PC 时刻无可用 EX 给药记录
    MISSING_DOSE_VALUE  锚点 EX 记录缺 EXDOSE（无法做剂量归一化）
    PC_BEFORE_DOSE      PCDTC 早于该受试者最早给药时间
    BAD_PC_DTC          PC.PCDTC 缺失或无法解析
    BAD_EX_DTC          EX.EXDTC 缺失或无法解析（该条给药不参与锚点匹配）
    MISSING_AVAL        非 BLQ 记录无可用数值浓度
6. 时间解析：接受 ISO 8601 常见写法（`T` 分隔、空格分隔、紧凑式、`Z` / 数字偏移）。
   时区信息一律剥离，全部按研究本地时钟计算小时差（与字符型 DTC 常规做法一致）。
   日期仅到"日"时按当日 00:00:00 处理。

输入输出契约
------------
derive_adpc(pc_records: list[dict], ex_records: list[dict]) -> dict
  输入：PC 记录列表与 EX 记录列表，字段名按下表**首个非空值**取用：
        USUBJID  受试者 ID
        PC 侧    PCDTC / DTC            采样时间
                 PCSTRESN / PCSTRESC / AVAL / PCORRES   浓度（数值优先）
                 PARAMCD / PCTESTCD     参数代码（缺省 "CONC"）
                 BLQ                    显式 BLQ 标记（可选）
                 NOMINAL_TIME / NFRLT / PCNTPT / NTPT   名义时间（小时，可选）
        EX 侧    EXDTC / DTC            给药时间
                 EXDOSE / DOSE          剂量
  输出：{"ADPC": [ {...}, ... ], "issues": [ {...}, ... ]}
        ADPC 每行字段：
          USUBJID / PARAMCD / NOMINAL_TIME(NFRLT，小时) / ACTUAL_TIME(AFRLT，小时)
          / AVAL(浓度) / BLQ(bool) / NCA_READY(bool)
          / RRLTU(相对时间单位，恒为 "HOURS") / DOSE(锚点剂量)
          / PCDTC / EXDTC(锚点给药时间，均为 "YYYY-MM-DD HH:MM:SS")
        行序按 (USUBJID, PARAMCD, ACTUAL_TIME) 排序，相对时间缺失的行排末尾。

命令行用法
----------
  python scripts/adpc_derive.py --self-test
  python scripts/adpc_derive.py --pc pc.json --ex ex.json --out adpc.json
    （--out 省略时结果 JSON 打印到 stdout；统计摘要打印到 stderr）
  --pc / --ex 文件可为记录数组，或含 "PC" / "EX" / "records" / "data" 单一键的对象。
"""
import argparse
import json
import sys
from datetime import datetime

__all__ = ["derive_adpc", "parse_dt", "is_blq"]

HOUR_DIGITS = 6
DEFAULT_PARAMCD = "CONC"

USUBJID_KEYS = ("USUBJID", "SUBJID")
PCDTC_KEYS = ("PCDTC", "PCDTM", "DTC")
EXDTC_KEYS = ("EXDTC", "EXDTM", "DTC")
DOSE_KEYS = ("EXDOSE", "DOSE")
PARAMCD_KEYS = ("PARAMCD", "PCTESTCD", "TESTCD")
AVAL_KEYS = ("PCSTRESN", "PCSTRESC", "AVAL", "PCORRES", "ORRES")
NOMINAL_KEYS = ("NOMINAL_TIME", "NFRLT", "PCNTPT", "NTPT")

BLQ_TOKENS = frozenset({"BLQ", "BQL", "ND", "NQ", "LLOQ", "NONQUANT", "BELOW LLOQ"})

_DT_FORMATS = (
    "%Y-%m-%dT%H:%M:%S",
    "%Y-%m-%dT%H:%M",
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%d %H:%M",
    "%Y-%m-%d",
    "%Y%m%dT%H%M%S",
    "%Y%m%d",
)


def parse_dt(value):
    """把 ISO 8601 字符串解析为 **naive** datetime；失败返回 None。

    时区信息（Z / +08:00 等）一律剥离，全部按研究本地时钟计算小时差。
    """
    if value is None:
        return None
    s = str(value).strip()
    if not s:
        return None
    if s[-1] in ("Z", "z"):
        s = s[:-1] + "+00:00"
    for fmt in _DT_FORMATS:
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(s).replace(tzinfo=None)
    except ValueError:
        return None


def _fmt_dt(dt):
    return dt.strftime("%Y-%m-%d %H:%M:%S") if dt is not None else None


def _as_float(value):
    if value is None:
        return None
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    s = str(value).strip()
    if not s:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _pick(record, keys):
    """按 key 顺序取首个非空值。"""
    for key in keys:
        if key in record:
            value = record[key]
            if value is not None and str(value).strip() != "":
                return value
    return None


def is_blq(record):
    """判断一条 PC 记录是否为 BLQ（低于定量下限）。"""
    flag = record.get("BLQ")
    if isinstance(flag, bool):
        return flag
    if flag is not None:
        token = str(flag).strip().upper()
        if token in ("1", "Y", "YES", "TRUE", "T"):
            return True
        if token in ("0", "N", "NO", "FALSE", "F"):
            return False
    text = _pick(record, ("PCORRES", "PCSTRESC", "ORRES"))
    if text is None:
        return False
    s = str(text).strip()
    if s.startswith("<"):
        return True
    return s.upper() in BLQ_TOKENS


def _issue(row, usubjid, code, message):
    return {"row": row, "usubjid": usubjid, "code": code, "message": message}


def _index_doses(ex_records, issues):
    """按 USUBJID 建立可用给药索引（按给药时间升序）；时间不可解析的条目标记后跳过。"""
    index = {}
    for i, ex in enumerate(ex_records or []):
        if not isinstance(ex, dict):
            continue
        usubjid = str(_pick(ex, USUBJID_KEYS) or "").strip()
        dt = parse_dt(_pick(ex, EXDTC_KEYS))
        if dt is None:
            issues.append(_issue(
                i, usubjid, "BAD_EX_DTC",
                "EX 记录给药时间缺失或无法解析：%r" % (_pick(ex, EXDTC_KEYS),),
            ))
            continue
        index.setdefault(usubjid, []).append({
            "dt": dt,
            "dose": _as_float(_pick(ex, DOSE_KEYS)),
        })
    for entries in index.values():
        entries.sort(key=lambda e: e["dt"])
    return index


def _hours(delta_seconds):
    return round(delta_seconds / 3600.0, HOUR_DIGITS)


def derive_adpc(pc_records, ex_records):
    """由 SDTM PC / EX 派生 NCA-ready 的 ADPC 记录与问题清单。

    返回 {"ADPC": [...], "issues": [...]}，契约见模块 docstring。
    """
    issues = []
    dose_index = _index_doses(ex_records, issues)

    rows = []
    for i, pc in enumerate(pc_records or []):
        if not isinstance(pc, dict):
            continue
        usubjid = str(_pick(pc, USUBJID_KEYS) or "").strip()
        paramcd = str(_pick(pc, PARAMCD_KEYS) or DEFAULT_PARAMCD).strip().upper()
        pcdt = parse_dt(_pick(pc, PCDTC_KEYS))
        if pcdt is None:
            issues.append(_issue(
                i, usubjid, "BAD_PC_DTC",
                "PC 记录采样时间缺失或无法解析：%r" % (_pick(pc, PCDTC_KEYS),),
            ))

        blq = is_blq(pc)
        aval = None if blq else _as_float(_pick(pc, AVAL_KEYS))
        if not blq and aval is None:
            issues.append(_issue(
                i, usubjid, "MISSING_AVAL",
                "非 BLQ 记录无可用数值浓度：%r" % (_pick(pc, AVAL_KEYS),),
            ))

        actual_time = None
        nominal_time = None
        dose = None
        exdtc = None
        anchor = None

        if pcdt is not None:
            candidates = dose_index.get(usubjid) or []
            if not candidates:
                issues.append(_issue(
                    i, usubjid, "MISSING_DOSE",
                    "该受试者无可用 EX 给药记录，无法计算相对时间",
                ))
            else:
                prior = [e for e in candidates if e["dt"] <= pcdt]
                if prior:
                    anchor = prior[-1]
                else:
                    issues.append(_issue(
                        i, usubjid, "PC_BEFORE_DOSE",
                        "PCDTC(%s) 早于该受试者最早给药时间(%s)"
                        % (_fmt_dt(pcdt), _fmt_dt(candidates[0]["dt"])),
                    ))

        if anchor is not None and pcdt is not None:
            actual_time = _hours((pcdt - anchor["dt"]).total_seconds())
            dose = anchor["dose"]
            exdtc = _fmt_dt(anchor["dt"])
            if dose is None:
                issues.append(_issue(
                    i, usubjid, "MISSING_DOSE_VALUE",
                    "锚点给药时间 %s 无 EXDOSE，无法做剂量归一化" % exdtc,
                ))

        nominal_raw = _as_float(_pick(pc, NOMINAL_KEYS))
        nominal_time = round(nominal_raw, HOUR_DIGITS) if nominal_raw is not None else actual_time

        nca_ready = (
            not blq
            and aval is not None
            and actual_time is not None
            and actual_time >= 0
            and dose is not None
        )

        rows.append({
            "USUBJID": usubjid,
            "PARAMCD": paramcd,
            "NOMINAL_TIME": nominal_time,
            "ACTUAL_TIME": actual_time,
            "AVAL": aval,
            "BLQ": blq,
            "NCA_READY": nca_ready,
            "RRLTU": "HOURS",
            "DOSE": dose,
            "PCDTC": _fmt_dt(pcdt),
            "EXDTC": exdtc,
        })

    rows.sort(key=lambda r: (
        r["USUBJID"],
        r["PARAMCD"],
        r["ACTUAL_TIME"] if r["ACTUAL_TIME"] is not None else float("inf"),
    ))
    return {"ADPC": rows, "issues": issues}


# ---------------------------------------------------------------- 自测（simple / boundary / complex）

def _expect(cond, label):
    if not cond:
        raise AssertionError("expect failed: " + label)


def _case_simple():
    """单受试者、单次给药：4 个时间点（含 1 条 BLQ），无 issues。"""
    ex = [{"USUBJID": "01-701", "EXDTC": "2026-01-01T08:00:00", "EXDOSE": 100}]
    pc = [
        {"USUBJID": "01-701", "PARAMCD": "DRG", "PCDTC": "2026-01-01T08:00:00", "PCORRES": "0.0"},
        {"USUBJID": "01-701", "PARAMCD": "DRG", "PCDTC": "2026-01-01T08:30:00", "PCORRES": "12.5"},
        {"USUBJID": "01-701", "PARAMCD": "DRG", "PCDTC": "2026-01-01T10:00:00", "PCORRES": "7.25"},
        {"USUBJID": "01-701", "PARAMCD": "DRG", "PCDTC": "2026-01-01T12:00:00", "PCORRES": "<LLOQ"},
    ]
    res = derive_adpc(pc, ex)
    adpc, issues = res["ADPC"], res["issues"]

    _expect(len(adpc) == 4, "simple: 4 条 ADPC 记录，实际 %d" % len(adpc))
    _expect(issues == [], "simple: 无 issues，实际 %r" % (issues,))
    _expect([r["ACTUAL_TIME"] for r in adpc] == [0.0, 0.5, 2.0, 4.0],
            "simple: AFRLT 序列应为 [0.0, 0.5, 2.0, 4.0]")
    _expect([r["NOMINAL_TIME"] for r in adpc] == [0.0, 0.5, 2.0, 4.0],
            "simple: 无名义时间点时 NFRLT 回退为 AFRLT")
    _expect([r["AVAL"] for r in adpc][:3] == [0.0, 12.5, 7.25], "simple: AVAL 解析")
    _expect(sum(1 for r in adpc if r["NCA_READY"]) == 3, "simple: 3 条 NCA-ready")
    blq_row = adpc[3]
    _expect(blq_row["BLQ"] is True and blq_row["AVAL"] is None and blq_row["NCA_READY"] is False,
            "simple: BLQ 行 AVAL=None / NCA_READY=False")
    _expect(all(r["RRLTU"] == "HOURS" for r in adpc), "simple: RRLTU 恒为 HOURS")
    _expect(all(r["DOSE"] == 100.0 and r["EXDTC"] == "2026-01-01 08:00:00" for r in adpc),
            "simple: 给药锚点剂量与时间回填")
    print("PASS simple")


def _case_boundary():
    """边界：采样=给药时刻(0h)、早于给药、锚点缺剂量、无可用给药、时间不可解析。"""
    ex = [
        {"USUBJID": "B1", "EXDTC": "2026-02-01T09:00:00", "EXDOSE": 50},
        {"USUBJID": "B2", "EXDTC": "2026-02-01T09:00:00"},
        {"USUBJID": "B3", "EXDTC": "NOT-A-DATE", "EXDOSE": 10},
    ]
    pc = [
        {"USUBJID": "B1", "PCDTC": "2026-02-01T09:00:00", "PCORRES": "3.5"},
        {"USUBJID": "B1", "PCDTC": "2026-02-01T08:30:00", "PCORRES": "1.0"},
        {"USUBJID": "B2", "PCDTC": "2026-02-01T09:30:00", "PCORRES": "2.0"},
        {"USUBJID": "B3", "PCDTC": "2026-02-01T09:30:00", "PCORRES": "2.0"},
        {"USUBJID": "B1", "PCDTC": "", "PCORRES": "4.0"},
    ]
    res = derive_adpc(pc, ex)
    adpc, issues = res["ADPC"], res["issues"]

    _expect(len(adpc) == 5, "boundary: 5 条记录，实际 %d" % len(adpc))
    codes = {i["code"] for i in issues}
    _expect(codes == {"BAD_EX_DTC", "PC_BEFORE_DOSE", "MISSING_DOSE",
                      "MISSING_DOSE_VALUE", "BAD_PC_DTC"},
            "boundary: 命中全部 5 类问题，实际 %r" % sorted(codes))
    _expect(adpc[0]["USUBJID"] == "B1" and adpc[0]["ACTUAL_TIME"] == 0.0,
            "boundary: 采样时刻=给药时刻 -> AFRLT=0.0")
    _expect(adpc[0]["NCA_READY"] is True, "boundary: AFRLT=0 仍为 NCA-ready")
    _expect(sum(1 for r in adpc if r["NCA_READY"]) == 1, "boundary: 仅 1 条 NCA-ready")
    before = [r for r in adpc if r["USUBJID"] == "B1" and r["PCDTC"] == "2026-02-01 08:30:00"][0]
    _expect(before["ACTUAL_TIME"] is None and before["NCA_READY"] is False,
            "boundary: 早于给药 -> 相对时间留空且非 NCA-ready")
    nodose = [r for r in adpc if r["USUBJID"] == "B2"][0]
    _expect(nodose["ACTUAL_TIME"] == 0.5 and nodose["DOSE"] is None
            and nodose["NCA_READY"] is False,
            "boundary: 锚点缺剂量 -> DOSE=None 且非 NCA-ready")
    _expect(all(r["RRLTU"] == "HOURS" for r in adpc), "boundary: RRLTU 恒为 HOURS")
    print("PASS boundary")


def _case_complex():
    """复合：多次给药取最近锚点、多 PARAMCD、显式名义时间、Z 时区、非数值浓度。"""
    ex = [
        {"USUBJID": "C1", "EXDTC": "2026-03-01T08:00:00", "EXDOSE": 100},
        {"USUBJID": "C1", "EXDTC": "2026-03-01T20:00:00", "EXDOSE": 100},
        {"USUBJID": "C2", "EXDTC": "2026-03-01T08:00:00", "EXDOSE": 200},
    ]
    pc = [
        {"USUBJID": "C1", "PARAMCD": "DRG", "PCDTC": "2026-03-01T21:00:00", "PCSTRESN": 9.5},
        {"USUBJID": "C1", "PARAMCD": "DRG", "PCDTC": "2026-03-01T20:30:00", "PCORRES": "ND"},
        {"USUBJID": "C1", "PARAMCD": "METAB", "PCDTC": "2026-03-01T08:45:00",
         "PCORRES": "1.25", "NOMINAL_TIME": 0.5},
        {"USUBJID": "C2", "PARAMCD": "DRG", "PCDTC": "2026-03-01T09:00:00", "PCORRES": "PENDING"},
        {"USUBJID": "C2", "PARAMCD": "DRG", "PCDTC": "2026-03-01T10:00:00Z", "PCORRES": "5.0"},
    ]
    res = derive_adpc(pc, ex)
    adpc, issues = res["ADPC"], res["issues"]

    _expect(len(adpc) == 5, "complex: 5 条记录，实际 %d" % len(adpc))
    _expect(len(issues) == 1 and issues[0]["code"] == "MISSING_AVAL",
            "complex: 仅 1 条 MISSING_AVAL，实际 %r" % (issues,))

    late = [r for r in adpc if r["USUBJID"] == "C1" and r["PCDTC"] == "2026-03-01 21:00:00"][0]
    _expect(late["ACTUAL_TIME"] == 1.0 and late["EXDTC"] == "2026-03-01 20:00:00",
            "complex: 多次给药取不晚于采样的最近一次 -> AFRLT=1.0")

    metab = [r for r in adpc if r["PARAMCD"] == "METAB"][0]
    _expect(metab["ACTUAL_TIME"] == 0.75 and metab["NOMINAL_TIME"] == 0.5,
            "complex: 显式名义时间点优先（NFRLT=0.5 / AFRLT=0.75）")

    nd = [r for r in adpc if r["USUBJID"] == "C1" and r["PCDTC"] == "2026-03-01 20:30:00"][0]
    _expect(nd["BLQ"] is True and nd["AVAL"] is None and nd["NCA_READY"] is False,
            "complex: 文本 'ND' 判为 BLQ")

    zrow = [r for r in adpc if r["PCDTC"] == "2026-03-01 10:00:00"][0]
    _expect(zrow["ACTUAL_TIME"] == 2.0 and zrow["AVAL"] == 5.0 and zrow["NCA_READY"] is True,
            "complex: 带 Z 的 ISO 时间按本地时钟解析 -> AFRLT=2.0")

    _expect(sum(1 for r in adpc if r["NCA_READY"]) == 3, "complex: 3 条 NCA-ready")
    _expect({r["PARAMCD"] for r in adpc} == {"DRG", "METAB"}, "complex: 多 PARAMCD 保留")
    _expect([r["USUBJID"] for r in adpc] == ["C1", "C1", "C1", "C2", "C2"],
            "complex: 按 USUBJID / PARAMCD / AFRLT 排序")
    print("PASS complex")


def _run_self_test():
    _case_simple()
    _case_boundary()
    _case_complex()
    print("ALL PASS")
    return 0


# ---------------------------------------------------------------- CLI

def _load_records(path):
    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in ("PC", "EX", "records", "data", "rows"):
            if isinstance(data.get(key), list):
                return data[key]
        lists = [v for v in data.values() if isinstance(v, list)]
        if len(lists) == 1:
            return lists[0]
    raise ValueError("%s: 期望记录数组（或含 PC/EX/records/data 单一键的对象）" % path)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="由 SDTM PC/EX 派生 ADaM PK 浓度数据集 ADPC（NCA-ready，纯本地）")
    parser.add_argument("--self-test", action="store_true",
                        help="运行内置自测（simple / boundary / complex）")
    parser.add_argument("--pc", help="SDTM PC 记录 JSON 文件")
    parser.add_argument("--ex", help="SDTM EX 记录 JSON 文件")
    parser.add_argument("--out", help="输出 ADPC JSON 文件；省略则打印到 stdout")
    parser.add_argument("--indent", type=int, default=2, help="JSON 缩进（默认 2）")
    args = parser.parse_args(argv)

    if args.self_test:
        return _run_self_test()
    if not args.pc or not args.ex:
        parser.error("非自测模式下需同时提供 --pc 与 --ex")

    result = derive_adpc(_load_records(args.pc), _load_records(args.ex))
    text = json.dumps(result, ensure_ascii=False, indent=args.indent)
    summary = ("ADPC rows: %d | NCA-ready: %d | BLQ: %d | issues: %d"
               % (len(result["ADPC"]),
                  sum(1 for r in result["ADPC"] if r["NCA_READY"]),
                  sum(1 for r in result["ADPC"] if r["BLQ"]),
                  len(result["issues"])))
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
        sys.stderr.write("%s -> %s\n" % (summary, args.out))
    else:
        sys.stdout.write(text + "\n")
        sys.stderr.write(summary + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
