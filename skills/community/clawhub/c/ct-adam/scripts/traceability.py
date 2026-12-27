#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
traceability.py -- ADaM 独立溯源汇总（ct-adam · B 档·本地·不联网）

背景（缺口 D）：
  adam_build.py:657 derive_trace() 已把 {src_vars, rule_id, rule_label} 以 JSON
  写入每个 ADaM 数据集的 TRACE 列，但：
    ① 没有一份独立、可整体调阅的溯源文件（监管审阅方要翻 5 个 CSV 逐行看 JSON）；
    ② TRACE 里只有 rule_id 编号，没有人类可读的推导表达式（DERIVATION）。
  本脚本补齐这两点，产出监管可直读的 traceability.csv + traceability.json。

  ⚠️ 本脚本为**只读消费者**：不修改任何 adam_*.csv，也不改 adam_build.py 的
  默认行为。接入点目前只有 CLI（--input-dir / --files），留待后续显式接线。

  TRACE 列语义说明（据 adam_build.py:657 实测）：
    derive_trace(src_vars, rule_id, rule_label) 中的 src_vars 在现有调用点
    （:358 / :461 / :616 / :790）记录的其实是「该条规则产出的 ADaM 变量」，
    而非 SDTM 源变量。本脚本保持原语义不臆造，按「被推导变量」呈现，
    真实来源域/序号取同行 SRCDOM / SRCSEQ 列。

输出：
  traceability.csv   扁平溯源表，一行 = 一条 ADaM 记录
  traceability.json  含 by_dataset 嵌套视图（按数据集→规则聚合）+ records 扁平明细

用法示例：
  # A) 扫描目录（adam_build.py 的默认产出命名 adam_<dataset>.csv）
  python traceability.py --input-dir out --datasets ADSL,ADAE,ADLB --out-dir out/trace

  # B) 显式指定文件映射
  python traceability.py --files ADSL=out/adam_adsl.csv ADAE=out/adam_adae.csv \
      --out-dir out/trace

  # C) 只把 CSV 打到 stdout 预览
  python traceability.py --input-dir out --datasets ADLB --stdout

纯标准库、不联网、零外部依赖。
"""
import argparse
import csv
import json
import os
import re
import sys
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

# 与 ct-base r_libs._SAFE_PATH_RE 同源，避免硬依赖
_SAFE_PATH_RE = re.compile(r'^[A-Za-z0-9_./:\\$\-]+$')  # $: 放行 UNC 管理共享形态 (\\server\c$\...)

# ---------------------------------------------------------------------------
# 推导表达式表：rule_id -> 人类可读的推导表达式
# 对应 adam_build.py 中 derive_trace() 的 4 个调用点（:358 / :461 / :616 / :790）
# ---------------------------------------------------------------------------
RULE_EXPR = {
    'ADSL.001': (
        'SAFFL = (EX 域存在给药记录 ? "Y" : ""); '
        'RANDFL = (RANDDT 非空 ? "Y" : ""); '
        'COMPFL = (TRTEDT 非空且完成研究 ? "Y" : ""); '
        'ITTFL = (随机化入组 ? "Y" : ""); '
        'FASFL = (ITTFL="Y" 且 SAFFL="Y" ? "Y" : ""); '
        'PPSFL = (FASFL="Y" 且无重大方案违背 ? "Y" : "")'
    ),
    'ADAE.001': (
        'ASTDT = date(AESTDTC)（部分日期默认留空；--ae-partial-date-impute day-first 时 '
        'YYYY-MM 补当月 01 日并置 ASTDTF="D"）; AENDT = date(AEENDTC); '
        'ADY = ASTDT - TRTSDT + 1（无第 0 天）; '
        'TRTEMFL = (ASTDT >= TRTSDT [且 --ae-window-days N 时 ASTDT <= TRTEDT + N] ? '
        '"Y" : "N"；日期缺失留空); '
        'ASEVN = {MILD:1, MODERATE:2, SEVERE:3}[AESEV]; '
        'AOCCFL/AOCCSFL/AOCCPFL = 受试者内(×SOC/×PT)时序最早一条置 "Y"'
    ),
    'BDS.001': (
        'PARAMCD = upper(re.sub(r"[^A-Za-z0-9]", "", TESTCD))[:8]; '
        'AVAL = STRESN (非数值时回退 ORRES); AVALC = STRESC; '
        'ADT = date(DTC); ADY = ADT - TRTSDT + 1; '
        'ABLFL = (BLFL="Y" 且为该受试者×参数的时序首条 ? "Y" : ""); '
        'BASE = 该受试者×参数 ABLFL="Y" 记录的 AVAL; '
        'CHG = AVAL - BASE; PCHG = (BASE != 0 ? CHG / BASE * 100 : "")'
    ),
    'ADTTE.001': (
        'START = ADSL.TRTSDT; '
        'EVNT = (OST: ADAE 中 AETERM/AEDECOD 命中死亡关键词 ? 1 : 0) / '
        '(PFS|DFS: ADRS OVRLRESP="PD" 或死亡 ? 1 : 0); '
        'CNSR = 1 - EVNT; '
        'STOP = (EVNT=1 ? 事件日期 : 末次已知存活日期); '
        'TTE = STOP - START + 1'
    ),
}

# 扁平溯源表的固定列顺序（监管审阅方按此顺序直读）
TRACE_FIELDS = [
    'DATASET', 'ROW_NUM', 'USUBJID', 'VARIABLE', 'SRC_VARS',
    'RULE_ID', 'RULE_LABEL', 'DERIVATION', 'DERIVATION_KNOWN',
    'SRCDOM', 'SRCSEQ', 'TRACE_JSON',
]

# adam_build.py:915/925/933 的产出命名约定：adam_<dataset 小写>.csv
DEFAULT_DATASETS = ('ADSL', 'ADAE', 'ADLB', 'ADVS', 'ADTTE')


def _check_path(p, label):
    """路径白名单校验，杜绝路径穿越 / 注入。"""
    if p and not _SAFE_PATH_RE.match(p):
        sys.exit(f"[拒绝] {label} 路径含非法字符：{p}")
    return p


def _read_csv(path):
    with open(path, newline='', encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def _split_vars(src_vars):
    """把 TRACE.src_vars 归一为字符串列表（兼容 list / 逗号分隔字符串 / None）。"""
    if src_vars is None:
        return []
    if isinstance(src_vars, str):
        return [v.strip() for v in src_vars.split(',') if v.strip()]
    return [str(v).strip() for v in src_vars if str(v).strip()]


def parse_trace(raw):
    """解析单条 TRACE 单元格（JSON 字符串），失败时返回 (None, 错误信息)。"""
    if raw is None or not str(raw).strip():
        return None, 'TRACE 为空'
    try:
        obj = json.loads(str(raw))
    except (ValueError, TypeError) as e:
        return None, f'TRACE 非合法 JSON：{e}'
    if not isinstance(obj, dict):
        return None, 'TRACE 不是 JSON 对象'
    return obj, ''


def build_trace_rows(datasets):
    """扫描各数据集每行的 TRACE 列，展开为扁平溯源行。

    参数：
      datasets : {DATASET: rows} 或 {DATASET: (rows, fields)}，两者皆可。
                 rows 为 list[dict]（csv.DictReader 产物）。

    返回：list[dict]，字段见 TRACE_FIELDS。一条 ADaM 记录 → 一行溯源记录；
    无合法 TRACE 的记录同样产出一行（RULE_ID 为空、DERIVATION 标注原因），
    以便审阅方看到「哪些记录缺溯源」而不是被静默跳过。
    """
    out = []
    for dataset in sorted(datasets.keys()):
        item = datasets[dataset]
        if isinstance(item, tuple) and len(item) == 2:
            rows, _fields = item
        else:
            rows = item
        for i, row in enumerate(rows or [], start=1):
            trace_obj, err = parse_trace(row.get('TRACE'))
            if trace_obj is None:
                out.append({
                    'DATASET': dataset,
                    # ROW_NUM 一律存字符串：CSV 回读后全字段为 str，保持 CSV↔JSON 逐字段一致
                    'ROW_NUM': str(i),
                    'USUBJID': str(row.get('USUBJID') or '').strip(),
                    'VARIABLE': '',
                    'SRC_VARS': '[]',
                    'RULE_ID': '',
                    'RULE_LABEL': '',
                    'DERIVATION': f'[无溯源] {err}',
                    'DERIVATION_KNOWN': 'N',
                    'SRCDOM': str(row.get('SRCDOM') or '').strip(),
                    'SRCSEQ': str(row.get('SRCSEQ') or '').strip(),
                    'TRACE_JSON': str(row.get('TRACE') or '').strip(),
                })
                continue

            rule_id = str(trace_obj.get('rule_id') or '').strip()
            src_vars = _split_vars(trace_obj.get('src_vars'))
            expr = RULE_EXPR.get(rule_id, '')
            out.append({
                'DATASET': dataset,
                'ROW_NUM': str(i),
                'USUBJID': str(row.get('USUBJID') or '').strip(),
                'VARIABLE': ';'.join(src_vars),
                'SRC_VARS': json.dumps(src_vars, ensure_ascii=False),
                'RULE_ID': rule_id,
                'RULE_LABEL': str(trace_obj.get('rule_label') or '').strip(),
                'DERIVATION': expr if expr else f'[未登记] RULE_EXPR 中无 {rule_id} 的表达式',
                'DERIVATION_KNOWN': 'Y' if expr else 'N',
                'SRCDOM': str(row.get('SRCDOM') or '').strip(),
                'SRCSEQ': str(row.get('SRCSEQ') or '').strip(),
                'TRACE_JSON': str(row.get('TRACE') or '').strip(),
            })
    return out


def summarize(rows):
    """把扁平溯源行聚合为嵌套视图 {dataset: {rule_id: {...}}} + 总体摘要。"""
    by_dataset = {}
    unknown = []
    for r in rows:
        ds = by_dataset.setdefault(r['DATASET'], {})
        rid = r['RULE_ID'] or '(无)'
        slot = ds.setdefault(rid, {
            'rule_label': r['RULE_LABEL'],
            'derivation': r['DERIVATION'],
            'variables': [],
            'n_records': 0,
            'usubjids': [],
            'srcdoms': [],
        })
        slot['n_records'] += 1
        for v in _split_vars(json.loads(r['SRC_VARS']) if r['SRC_VARS'] else []):
            if v not in slot['variables']:
                slot['variables'].append(v)
        u = r['USUBJID']
        if u and u not in slot['usubjids']:
            slot['usubjids'].append(u)
        sd = r['SRCDOM']
        if sd and sd not in slot['srcdoms']:
            slot['srcdoms'].append(sd)
        if r['DERIVATION_KNOWN'] == 'N' and rid not in unknown:
            unknown.append(rid)

    # usubjids 可能很长，只保留计数 + 前 5 个样例，避免 JSON 体积失控
    for ds in by_dataset.values():
        for slot in ds.values():
            n = len(slot['usubjids'])
            slot['n_usubjids'] = n
            slot['usubjid_sample'] = slot['usubjids'][:5]
            del slot['usubjids']

    return {
        'generated_at': datetime.now().isoformat(timespec='seconds'),
        'generator': 'ct-adam scripts/traceability.py',
        'adamig_version': 'ADaMIG v1.1',
        'summary': {
            'datasets': sorted(by_dataset.keys()),
            'total_records': len(rows),
            'rules_covered': sorted({r['RULE_ID'] for r in rows if r['RULE_ID']}),
            'unknown_rule_ids': sorted(unknown),
            'n_derivation_known': sum(1 for r in rows if r['DERIVATION_KNOWN'] == 'Y'),
            'n_derivation_missing': sum(1 for r in rows if r['DERIVATION_KNOWN'] == 'N'),
        },
        'by_dataset': by_dataset,
        'records': rows,
    }


def _write_csv(path, rows, fieldnames):
    d = os.path.dirname(os.path.abspath(path))
    if d:
        os.makedirs(d, exist_ok=True)
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, extrasaction='ignore')
        w.writeheader()
        for r in rows:
            w.writerow(r)


def write_traceability(rows, out_dir):
    """写出 traceability.csv + traceability.json，返回 (csv_path, json_path)。"""
    os.makedirs(out_dir, exist_ok=True)
    csv_path = os.path.join(out_dir, 'traceability.csv')
    json_path = os.path.join(out_dir, 'traceability.json')
    _write_csv(csv_path, rows, TRACE_FIELDS)
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(summarize(rows), f, ensure_ascii=False, indent=2)
    return csv_path, json_path


def load_datasets(input_dir, datasets):
    """按 adam_<dataset 小写>.csv 命名约定从目录加载，返回 {DATASET: rows}。"""
    loaded = {}
    for ds in datasets:
        path = os.path.join(input_dir, f"adam_{ds.lower()}.csv")
        if not os.path.exists(path):
            print(f"[跳过] 未找到 {path}")
            continue
        loaded[ds] = _read_csv(path)
    return loaded


def main():
    ap = argparse.ArgumentParser(
        description="ct-adam ADaM 独立溯源汇总（扫 TRACE 列 → CSV/JSON，不联网）")
    ap.add_argument("--input-dir", help="含 adam_<dataset>.csv 的目录")
    ap.add_argument("--files", nargs='*', default=[],
                    help="显式文件映射，格式 DATASET=path（可与 --input-dir 并存）")
    ap.add_argument("--datasets", default=','.join(DEFAULT_DATASETS),
                    help=f"要扫描的数据集，逗号分隔（默认 {','.join(DEFAULT_DATASETS)}）")
    ap.add_argument("--out-dir", default="out/traceability", help="溯源产物输出目录")
    ap.add_argument("--stdout", action="store_true",
                    help="把扁平溯源表打到标准输出，不写文件")
    ap.add_argument("--list-rules", action="store_true",
                    help="列出 RULE_EXPR 已登记的推导表达式后退出")
    args = ap.parse_args()

    if args.list_rules:
        for rid in sorted(RULE_EXPR):
            print(f"{rid}\t{RULE_EXPR[rid]}")
        return

    if not args.input_dir and not args.files:
        ap.error("需指定 --input-dir 或 --files（或 --list-rules）")

    datasets = {}
    if args.input_dir:
        _check_path(args.input_dir, "input-dir")
        names = [d.strip().upper() for d in args.datasets.split(',') if d.strip()]
        datasets.update(load_datasets(args.input_dir, names))
    for item in args.files:
        if '=' not in item:
            sys.exit(f"[拒绝] --files 元素须为 DATASET=path 形式：{item}")
        ds, path = item.split('=', 1)
        path = _check_path(path, "files")
        if not os.path.exists(path):
            print(f"[跳过] 未找到 {path}")
            continue
        datasets[ds.strip().upper()] = _read_csv(path)

    if not datasets:
        sys.exit("[拒绝] 未加载到任何数据集，请检查 --input-dir / --files")

    rows = build_trace_rows(datasets)
    n_known = sum(1 for r in rows if r['DERIVATION_KNOWN'] == 'Y')
    print(f"[溯源] 扫描 {len(datasets)} 个数据集 → {len(rows)} 条溯源记录 "
          f"（DERIVATION 已登记 {n_known} / 缺失 {len(rows) - n_known}）")

    if args.stdout:
        w = csv.DictWriter(sys.stdout, fieldnames=TRACE_FIELDS, extrasaction='ignore')
        w.writeheader()
        for r in rows:
            w.writerow(r)
        return

    _check_path(args.out_dir, "out-dir")
    csv_path, json_path = write_traceability(rows, args.out_dir)
    print(f"[完成] {csv_path}")
    print(f"[完成] {json_path}")


if __name__ == "__main__":
    main()
