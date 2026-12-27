#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
adam_assert.py -- ADaM 产物语义断言集（ct-adam · B 档·本地·不联网）

对 ct-base §22.3「三层 QC」的 L5 语义断言落地（蓝本：公开文献五级评测模型与 QC Trace Tree 方法
§2「Validation Gates 12 条 ADaM-IG 派生断言」三分类框架 + GxP-Agent 浮点容差经验）。

断言清单（v1.0）：
  记录级
    A01  ADSL 每受试者恰好 1 条记录（1 rec/subject）
  变量级
    A02  必备 ADaM 变量在位（对照内置各数据集字段清单）
  业务规则级
    A03  SAFFL='Y' ⇒ TRTSDT 非缺失
    A04  BASE = ABLFL='Y' 记录的 AVAL（受试者×参数核对；ABLFL 缺失时 BASE 应缺失）
    A05  CHG = AVAL - BASE（数值，容差 _TOL；BASE 缺失时 CHG 应缺失）
    A06  PCHG = CHG / BASE * 100（BASE≠0 时；容差 _TOL）
    A07  ABLFL='Y' 每受试者×参数至多 1 条（基线时点唯一）
    A08  TRTEMFL='Y' ⇒ TRTSDT 非缺失且 TRTSDT ≤ ASTDT（治疗 emergent 窗口逻辑）
    A09  ADTTE：CNSR/EVNT ∈ {0,1}；EVNT=1 ⇒ EVNTDT 非缺失
    A10  ADAE：ASEVN ∈ {1,2,3} 且与 AESEV 映射一致（MILD=1/MODERATE=2/SEVERE=3）
  锚点值 spot-check（可选，GxP-Agent 实践：预计算锚点快速回归，浮点带容差）
    --anchor "DATASET.rows==5"  /  --anchor "DATASET.mean(AVAL)==70.5:tol=0.01"

用法：
  python adam_assert.py --dir out/adam --datasets ADSL,ADAE,ADVS [--json] [--out report.json]
退出码：任一断言 FAIL → 1；全 PASS → 0；输入缺失 → 2。

纯标准库、不联网、零外部依赖。合成/真实数据一视同仁（断言只看结构语义）。
"""
import argparse
import csv
import json
import os
import sys
from collections import defaultdict

_TOL = 1e-9          # CHG/PCHG 浮点容差（GxP-Agent：锚点/派生断言须带容差）
_ASEV_N = {'MILD': 1, 'MODERATE': 2, 'SEVERE': 3}

# 与 adam_build.py DATASET_FIELDS 同源的必备变量清单（断言只要求「在位」，
# 不要求「恰好」——下游可合法追加变量）
_REQUIRED = {
    'ADSL': ['USUBJID', 'AGE', 'SEX', 'TRT01P', 'SAFFL', 'ITTFL'],
    'ADAE': ['USUBJID', 'PARAMCD', 'AVAL', 'AESEV', 'ASEVN', 'TRTEMFL',
             'ASTDT', 'SRCDOM', 'SRCSEQ'],
    'ADLB': ['USUBJID', 'PARAMCD', 'AVAL', 'ABLFL', 'BASE', 'CHG', 'PCHG',
             'SRCDOM', 'SRCSEQ'],
    'ADVS': ['USUBJID', 'PARAMCD', 'AVAL', 'ABLFL', 'BASE', 'CHG', 'PCHG',
             'SRCDOM', 'SRCSEQ'],
    'ADTTE': ['USUBJID', 'PARAMCD', 'CNSR', 'EVNT', 'START', 'STOP'],
}


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _load(path):
    if not os.path.exists(path):
        return None
    with open(path, encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def run_assertions(dir_path, datasets):
    """跑全部结构/语义断言，返回 envelope：
    {passCount, failCount, warnCount, assertions: [{id, dataset, status, detail}]}
    status ∈ PASS / FAIL / WARN / SKIP（缺文件或列时 SKIP 并说明，不静默）。
    """
    A = []

    def add(aid, ds, status, detail):
        A.append({'id': aid, 'dataset': ds, 'status': status, 'detail': detail})

    loaded = {}
    for ds in datasets:
        rows = _load(os.path.join(dir_path, f"adam_{ds.lower()}.csv"))
        if rows is None:
            add('A00', ds, 'SKIP', f'文件缺失：adam_{ds.lower()}.csv')
            loaded[ds] = None
        else:
            loaded[ds] = rows

    # ---- A01 记录级：ADSL 1 rec/subject ----
    adsl = loaded.get('ADSL')
    if adsl is not None:
        seen, dup = set(), []
        for i, r in enumerate(adsl, 1):
            u = (r.get('USUBJID') or '').strip()
            if u in seen:
                dup.append(f'row{i}:{u}')
            seen.add(u)
        add('A01', 'ADSL', 'FAIL' if dup else 'PASS',
            f'{len(adsl)} 条记录 / {len(seen)} 受试者' +
            (f'；重复 {dup[:5]}' if dup else '（1 rec/subject）'))
    elif any(a['dataset'] == 'ADSL' for a in A):
        pass  # A00 SKIP 已记录

    # ---- A02 变量级：必备变量在位 ----
    for ds, rows in loaded.items():
        if rows is None:
            continue
        cols = set(rows[0].keys()) if rows else set()
        missing = [v for v in _REQUIRED.get(ds, []) if v not in cols]
        add('A02', ds, 'FAIL' if missing else 'PASS',
            f'缺 {missing}' if missing else f'必备 {len(_REQUIRED.get(ds, []))} 变量全部在位')

    # ---- BDS 语义断言（A03–A07 依赖 BASE/CHG/PCHG 的数据集）----
    bds_ds = [ds for ds in ('ADLB', 'ADVS') if loaded.get(ds)]
    for ds in bds_ds:
        rows = loaded[ds]
        cols = set(rows[0].keys())
        if not {'USUBJID', 'PARAMCD', 'AVAL', 'ABLFL', 'BASE'} <= cols:
            add('A04', ds, 'SKIP', '必备列不全，无法核对 BASE')
            continue

        # A07 + 预建基线索引
        base_idx = defaultdict(list)   # (uid, paramcd) -> [aval_of_ablfl]
        ablfl_cnt = defaultdict(int)
        for r in rows:
            if str(r.get('ABLFL') or '').strip().upper() == 'Y':
                key = ((r.get('USUBJID') or '').strip(),
                       (r.get('PARAMCD') or '').strip())
                ablfl_cnt[key] += 1
                base_idx[key].append(_num(r.get('AVAL')))
        multi = [k for k, n in ablfl_cnt.items() if n > 1]
        add('A07', ds, 'FAIL' if multi else 'PASS',
            f'ABLFL 重复 {len(multi)} 组' if multi else 'ABLFL 每受试者×参数 ≤1 条')

        # A04 BASE 一致性 + A05/A06 CHG/PCHG
        a04_fail, a05_fail, a05_warn, a06_fail = [], [], [], []
        for i, r in enumerate(rows, 1):
            uid = (r.get('USUBJID') or '').strip()
            key = (uid, (r.get('PARAMCD') or '').strip())
            aval = _num(r.get('AVAL'))
            base = _num(r.get('BASE'))
            is_baseline = str(r.get('ABLFL') or '').strip().upper() == 'Y'
            bl_vals = base_idx.get(key, [])
            expect_base = bl_vals[0] if bl_vals else None
            # BASE 应等于 ABLFL='Y' 的 AVAL（双侧缺失视为一致）
            if (base is None) != (expect_base is None) or \
                    (base is not None and expect_base is not None
                     and abs(base - expect_base) > _TOL):
                a04_fail.append(f'row{i}:{uid}:{key[1]} BASE={base} vs ABLFL.AVAL={expect_base}')
            if 'CHG' in cols:
                chg = _num(r.get('CHG'))
                if base is None or aval is None:
                    if chg is not None:
                        a05_fail.append(f'row{i}:{uid}:{key[1]} BASE 缺失但 CHG={chg}')
                elif chg is None:
                    # ADaMIG 惯例：基线记录（ABLFL=Y）CHG 可缺失（约定问题→WARN）；
                    # 非基线记录 BASE 非缺失而 CHG 缺失属推导缺陷（→FAIL）
                    if is_baseline:
                        a05_warn.append(f'row{i}:{uid}:{key[1]} 基线记录 CHG 缺失（约定允许）')
                    else:
                        a05_fail.append(f'row{i}:{uid}:{key[1]} 非基线 CHG 缺失 ≠ AVAL-BASE={aval - base}')
                elif abs(chg - (aval - base)) > _TOL:
                    a05_fail.append(f'row{i}:{uid}:{key[1]} CHG={chg} ≠ AVAL-BASE={aval - base}')
                if 'PCHG' in cols and chg is not None and base not in (None, 0):
                    pchg = _num(r.get('PCHG'))
                    expect = (aval - base) / base * 100
                    if pchg is None or abs(pchg - expect) > 1e-6:
                        a06_fail.append(f'row{i}:{uid}:{key[1]} PCHG={pchg} ≠ {expect:.6f}')
        add('A04', ds, 'FAIL' if a04_fail else 'PASS',
            f'BASE 不一致 {len(a04_fail)} 处：{a04_fail[:3]}' if a04_fail
            else 'BASE 全部与 ABLFL=A 记录的 AVAL 一致')
        if 'CHG' in cols:
            status = 'FAIL' if a05_fail else ('WARN' if a05_warn else 'PASS')
            add('A05', ds, status,
                (f'CHG 违例 {len(a05_fail)} 处：{a05_fail[:3]}' if a05_fail
                 else f'基线记录 CHG 缺失 {len(a05_warn)} 处（ADaMIG 约定允许，非缺陷）' if a05_warn
                 else 'CHG = AVAL − BASE 全一致（容差 1e-9）'))
        if 'PCHG' in cols:
            add('A06', ds, 'FAIL' if a06_fail else 'PASS',
                f'PCHG 违例 {len(a06_fail)} 处：{a06_fail[:3]}' if a06_fail
                else 'PCHG = CHG/BASE×100 全一致（容差 1e-6）')
        # CL-002（§22.20）：CHG 非空 => BASE 非空（CHG 必须晚于 BASE 派生；CRIT）
        cl02 = [f'row{i}:{uid}:{key[1]}' for i, r in enumerate(rows, 1)
                if str(r.get('CHG') or '').strip()
                and not str(r.get('BASE') or '').strip()]
        add('CL-002', ds, 'FAIL' if cl02 else 'PASS',
            f'CHG 先于 BASE（{len(cl02)} 处 CHG 非空但 BASE 缺失）' if cl02
            else 'CHG 非空 => BASE 非空（CL-002 CRIT）')

    # ---- A03 SAFFL ⇒ TRTSDT（ADSL）----
    if adsl is not None and {'SAFFL', 'TRTSDT'} <= set(adsl[0].keys()):
        bad = [f"row{i}:{r.get('USUBJID')}" for i, r in enumerate(adsl, 1)
               if str(r.get('SAFFL') or '').strip().upper() == 'Y'
               and not str(r.get('TRTSDT') or '').strip()]
        add('A03', 'ADSL', 'FAIL' if bad else 'PASS',
            f'SAFFL=Y 但 TRTSDT 缺失 {len(bad)} 例：{bad[:3]}' if bad
            else 'SAFFL=Y ⇒ TRTSDT 非缺失 全满足')

    # ---- A08 TRTEMFL 窗口逻辑（ADAE）----
    adae = loaded.get('ADAE')
    if adae is not None:
        cols = set(adae[0].keys())
        if {'TRTEMFL', 'TRTSDT', 'ASTDT'} <= cols:
            bad = []
            for i, r in enumerate(adae, 1):
                if str(r.get('TRTEMFL') or '').strip().upper() != 'Y':
                    continue
                trtsdt, astdt = str(r.get('TRTSDT') or '').strip(), str(r.get('ASTDT') or '').strip()
                if not trtsdt or not astdt or trtsdt > astdt:
                    bad.append(f"row{i}:{r.get('USUBJID')} TRTSDT={trtsdt!r} ASTDT={astdt!r}")
            add('A08', 'ADAE', 'FAIL' if bad else 'PASS',
                f'TRTEMFL=Y 但 TRTSDT>ASTDT 或缺失 {len(bad)} 处：{bad[:3]}' if bad
                else 'TRTEMFL=Y ⇒ TRTSDT ≤ ASTDT 全满足（字典序 ISO 日期）')
        else:
            add('A08', 'ADAE', 'SKIP', 'TRTEMFL/TRTSDT/ASTDT 列不全')

        # ---- A10 ASEVN 映射 ----
        if {'ASEVN', 'AESEV'} <= cols:
            bad = []
            for i, r in enumerate(adae, 1):
                sev = str(r.get('AESEV') or '').strip().upper()
                n = str(r.get('ASEVN') or '').strip()
                expect = _ASEV_N.get(sev)
                if sev and expect is not None and n != str(expect):
                    bad.append(f"row{i}:{r.get('USUBJID')} AESEV={sev} ASEVN={n}≠{expect}")
                elif sev and expect is None and n not in ('', 'None'):
                    bad.append(f"row{i}:{r.get('USUBJID')} 未知 AESEV={sev} ASEVN={n}")
            add('A10', 'ADAE', 'FAIL' if bad else 'PASS',
                f'ASEVN 映射违例 {len(bad)} 处：{bad[:3]}' if bad
                else 'ASEVN 与 AESEV 映射一致')
        # CL-003（§22.20）：AOCCFL='Y' => TRTEMFL='Y'（发生须晚于治疗 emergent；CRIT）
        if {'AOCCFL', 'TRTEMFL'} <= cols:
            bad3 = [f'row{i}:{r.get("USUBJID")}' for i, r in enumerate(adae, 1)
                    if str(r.get('AOCCFL') or '').strip().upper() == 'Y'
                    and str(r.get('TRTEMFL') or '').strip().upper() != 'Y']
            add('CL-003', 'ADAE', 'FAIL' if bad3 else 'PASS',
                f'AOCCFL=Y 但 TRTEMFL≠Y {len(bad3)} 处' if bad3
                else 'AOCCFL=Y => TRTEMFL=Y 全满足（CL-003 CRIT）')
        else:
            add('CL-003', 'ADAE', 'SKIP', 'AOCCFL/TRTEMFL 列不全')

    # ---- A09 ADTTE 结构 ----
    adtte = loaded.get('ADTTE')
    if adtte is not None:
        cols = set(adtte[0].keys())
        if {'CNSR', 'EVNT'} <= cols:
            bad = []
            for i, r in enumerate(adtte, 1):
                cnsr, evnt = str(r.get('CNSR') or '').strip(), str(r.get('EVNT') or '').strip()
                if cnsr not in ('0', '1'):
                    bad.append(f"row{i}:{r.get('USUBJID')} CNSR={cnsr!r}∉{{0,1}}")
                if evnt not in ('0', '1'):
                    bad.append(f"row{i}:{r.get('USUBJID')} EVNT={evnt!r}∉{{0,1}}")
                elif evnt == '1' and not str(r.get('EVNTDT') or '').strip():
                    bad.append(f"row{i}:{r.get('USUBJID')} EVNT=1 但 EVNTDT 缺失")
            add('A09', 'ADTTE', 'FAIL' if bad else 'PASS',
                f'TTE 违例 {len(bad)} 处：{bad[:3]}' if bad
                else 'CNSR/EVNT∈{0,1} 且 EVNT=1 ⇒ EVNTDT 非缺失')

    npass = sum(1 for a in A if a['status'] == 'PASS')
    nfail = sum(1 for a in A if a['status'] == 'FAIL')
    nwarn = sum(1 for a in A if a['status'] == 'WARN')
    return {'passCount': npass, 'failCount': nfail, 'warnCount': nwarn,
            'assertions': A}


def run_anchors(dir_path, anchors):
    """锚点值 spot-check（GxP-Agent 实践）。语法：
      DATASET.rows==N
      DATASET.mean(VAR)==V:tol=T
      DATASET.count(VAR,val)==N
    返回 [{expr, status, actual, expect}]。
    """
    out = []
    cache = {}
    for expr in anchors:
        expr = expr.strip()
        try:
            body, tol_s = (expr.split(':tol=', 1) + [None])[:2]
            tol = float(tol_s) if tol_s else _TOL
            lhs, rhs = body.split('==', 1)
            ds, spec = lhs.split('.', 1)
            rows = cache.get(ds)
            if rows is None:
                rows = cache[ds] = _load(os.path.join(dir_path, f"adam_{ds.lower()}.csv")) or []
            if spec.startswith('rows'):
                actual = len(rows)
            elif spec.startswith('mean('):
                var = spec[5:-1]
                vals = [_num(r.get(var)) for r in rows]
                vals = [v for v in vals if v is not None]
                actual = (sum(vals) / len(vals)) if vals else None
            elif spec.startswith('count('):
                var, val = spec[6:-1].split(',', 1)
                actual = sum(1 for r in rows
                             if str(r.get(var) or '').strip() == val.strip())
            else:
                raise ValueError(f'未知锚点语法：{spec}')
            expect = float(rhs)
            ok = actual is not None and abs(actual - expect) <= tol
            out.append({'expr': expr, 'status': 'PASS' if ok else 'FAIL',
                        'actual': actual, 'expect': expect, 'tol': tol})
        except Exception as e:
            out.append({'expr': expr, 'status': 'FAIL', 'error': repr(e)})
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description="ADaM 产物语义断言集（§22.3 L5 落地，不联网）")
    ap.add_argument("--dir", default="out/adam", help="ADaM 产物目录（adam_<ds>.csv 所在）")
    ap.add_argument("--datasets", default="ADSL,ADAE,ADLB,ADVS,ADTTE",
                    help="逗号分隔数据集清单（缺省全量，缺文件自动 SKIP）")
    ap.add_argument("--anchor", action="append", default=[],
                    help="锚点断言（可多次）：DATASET.rows==N / DATASET.mean(VAR)==V:tol=T / DATASET.count(VAR,val)==N")
    ap.add_argument("--json", action="store_true", help="输出 JSON envelope 到 stdout")
    ap.add_argument("--out", help="断言报告输出路径（JSON）")
    args = ap.parse_args(argv)

    if not os.path.isdir(args.dir):
        print(f"[错误] 目录不存在：{args.dir}", file=sys.stderr)
        return 2

    datasets = [d.strip().upper() for d in args.datasets.split(',') if d.strip()]
    env = run_assertions(args.dir, datasets)
    if args.anchor:
        env['anchors'] = run_anchors(args.dir, args.anchor)
        env['failCount'] += sum(1 for a in env['anchors'] if a['status'] == 'FAIL')
    env['_provenance'] = {
        'script': 'adam_assert.py v1.0.0',
        'assertions': 'A01–A10（蓝本：公开文献五级评测三分类 + 浮点容差经验）',
        'tolerance': {'chg': _TOL, 'pchg': 1e-6, 'anchor_default': _TOL},
    }

    if args.out:
        with open(args.out, 'w', encoding='utf-8') as f:
            json.dump(env, f, ensure_ascii=False, indent=2)
        print(f"[报告] {args.out}")
    if args.json:
        print(json.dumps(env, ensure_ascii=False, indent=2))
    else:
        for a in env['assertions']:
            mark = {'PASS': '✔', 'FAIL': '✘', 'WARN': '⚠', 'SKIP': '○'}[a['status']]
            print(f"{mark} [{a['id']}] {a['dataset']}: {a['detail']}")
        for a in env.get('anchors', []):
            mark = '✔' if a['status'] == 'PASS' else '✘'
            print(f"{mark} [anchor] {a['expr']} → actual={a.get('actual')} expect={a.get('expect')}")
        print(f"[汇总] PASS={env['passCount']} FAIL={env['failCount']} "
              f"WARN={env['warnCount']} / 断言 {len(env['assertions'])}"
              + (f" + 锚点 {len(env['anchors'])}" if env.get('anchors') else ''))

    return 1 if env['failCount'] > 0 else 0


if __name__ == '__main__':
    sys.exit(main())
