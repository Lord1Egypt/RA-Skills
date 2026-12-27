#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
rule_contract.py -- 业务规则契约验收执行器（K2，源自 PharmaSUG 2026 AI-278 §三）

定位（ct-update 升级项 K2）：
  references/adam_rule_contracts.yaml 是 ct-adam 推导结果的【业务可审验收层】。
  业务/统计人员审「契约」而非「代码」；本脚本把契约变成可执行的验收：

  1) rules        —— 声明式验收规则（value_in / implies / equals_var / unique_flag /
                     missing_link / flag_coverage），对真实派生数据集或边界派生数据集求值。
  2) boundary_cases —— 边界验收夹具：喂最小 SDTM → 跑确定性引擎(adam_build) →
                     断言期望派生值。这是「什么算正确」的可执行定义。

纯标准库 + PyYAML；不联网、零外部依赖（与 ct-adam B 档红线一致）。

用法：
  # 跑内置边界验收套件（默认）
  python scripts/rule_contract.py --contract references/adam_rule_contracts.yaml --self-test

  # 校验某研究真实派生数据集（study 级验收）
  python scripts/rule_contract.py --contract references/adam_rule_contracts.yaml --adam-dir out/adam

  # 同时导出 JSON 报告
  python scripts/rule_contract.py --contract references/adam_rule_contracts.yaml --self-test --out out/contract_report.json

退出码：无 error 级失败 → 0；任一 error 级规则/边界失败 → 1（warn 级不失败）。
"""

import os
import sys
import json
import argparse
import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

try:
    import yaml
except ImportError:  # pragma: no cover
    sys.exit("[拒绝] 需要 PyYAML 解析契约 YAML；请先安装（pip install pyyaml）或改用 JSON 契约。")

import adam_build as A


# ---------------------------------------------------------------------------
# 单元归一化
# ---------------------------------------------------------------------------

def _norm(v):
    """单元格归一：None / 空 / NA 类 → ''；其余 str.strip()。"""
    if v is None:
        return ''
    s = str(v).strip()
    if s.upper() in ('NA', 'N/A', 'NULL', 'NAN', 'NONE'):
        return ''
    return s


def _num_equal(a, b, tol=1e-6):
    """数值容差比较；任一侧非数值则退回字符串比较。"""
    try:
        fa, fb = float(_norm(a)), float(_norm(b))
    except (TypeError, ValueError):
        return _norm(a) == _norm(b)
    return abs(fa - fb) <= tol


# ---------------------------------------------------------------------------
# 声明式规则求值
# ---------------------------------------------------------------------------

def _check_value_in(rows, chk):
    var = chk['var']
    allowed = set(chk.get('allowed', []))
    viol = [i for i, r in enumerate(rows) if _norm(r.get(var)) not in allowed]
    return not viol, f"{len(viol)} 行越界（允许={sorted(allowed)}）", viol


def _check_implies(rows, chk):
    ifv, itv = chk['if_var'], chk['if_val']
    thv, thin = chk['then_var'], set(chk.get('then_in', []))
    viol = [i for i, r in enumerate(rows)
            if _norm(r.get(ifv)) == _norm(itv) and _norm(r.get(thv)) not in thin]
    return not viol, f"{len(viol)} 行不满足 {ifv}={itv}⇒{thv}∈{sorted(thin)}", viol


def _check_equals_var(rows, chk):
    var, other = chk['var'], chk['other']
    viol = [i for i, r in enumerate(rows) if _norm(r.get(var)) != _norm(r.get(other))]
    return not viol, f"{len(viol)} 行 {var}≠{other}", viol


def _check_unique_flag(rows, chk):
    var, val = chk['var'], chk.get('value', 'Y')
    by = chk.get('by', [])
    groups = {}
    for i, r in enumerate(rows):
        if _norm(r.get(var)) == _norm(val):
            key = tuple(_norm(r.get(k)) for k in by)
            groups.setdefault(key, []).append(i)
    viol = []
    for key, idxs in groups.items():
        if len(idxs) != 1:
            viol.extend(idxs)
    return not viol, f"{len(viol)} 行破坏唯一性（by={by}）", viol


def _check_missing_link(rows, chk):
    src, dst = chk['src'], chk['dst']
    viol = [i for i, r in enumerate(rows)
            if _norm(r.get(src)) == '' and _norm(r.get(dst)) != '']
    return not viol, f"{len(viol)} 行 {src} 空但 {dst} 非空（缺失未传播）", viol


def _check_flag_coverage(rows, chk):
    var, val = chk['var'], chk.get('value', 'Y')
    mn = chk.get('min', 1)
    cnt = sum(1 for r in rows if _norm(r.get(var)) == _norm(val))
    ok = cnt >= mn
    return ok, f"命中 {cnt} 行（要求≥{mn}）", [] if ok else list(range(len(rows)))


_CHECKERS = {
    'value_in': _check_value_in,
    'implies': _check_implies,
    'equals_var': _check_equals_var,
    'unique_flag': _check_unique_flag,
    'missing_link': _check_missing_link,
    'flag_coverage': _check_flag_coverage,
}


def evaluate_rule(rows, rule):
    chk = rule.get('check', {})
    fn = _CHECKERS.get(chk.get('type'))
    if fn is None:
        return {'id': rule['id'], 'ok': False, 'severity': rule.get('severity', 'error'),
                'detail': f"未知 check 类型: {chk.get('type')}"}
    ok, detail, viol = fn(rows, chk)
    return {
        'id': rule['id'], 'title': rule.get('title', ''),
        'severity': rule.get('severity', 'error'),
        'ok': ok, 'detail': detail, 'violations': viol,
    }


# ---------------------------------------------------------------------------
# 边界夹具：跑引擎并断言
# ---------------------------------------------------------------------------

def _run_boundary(dataset, inp):
    """把边界夹具输入喂给确定性引擎，返回派生行列表。"""
    dm = inp.get('dm', []) or []
    ex = inp.get('ex', []) or []
    if dataset == 'ADSL':
        rows, _ = A.build_adsl(dm, ex)
    elif dataset == 'ADAE':
        adsl, _ = A.build_adsl(dm, ex)
        rows, _ = A.build_adae(inp.get('ae', []) or [], A._adsl_index(adsl))
    elif dataset in ('ADLB', 'ADRS'):
        adsl, _ = A.build_adsl(dm, ex)
        res = A.build_bds(adsl, lb=inp.get('lb', []) or [],
                          adrs=(inp.get('lb', []) or []) if dataset == 'ADRS' else None)
        rows, _ = res[dataset]
    elif dataset == 'ADVS':
        adsl, _ = A.build_adsl(dm, ex)
        rows, _ = A.build_bds(adsl, vs=inp.get('vs', []) or [])['ADVS']
    else:
        rows = []
    return rows


def _match_rows(rows, expect, match_keys):
    mk = match_keys or ['USUBJID']
    idx = {}
    for r in rows:
        idx[tuple(_norm(r.get(k)) for k in mk)] = r
    out = []
    for e in expect:
        key = tuple(_norm(e.get(k)) for k in mk)
        out.append((e, idx.get(key)))
    return out


def evaluate_boundary(dataset, case):
    rows = _run_boundary(dataset, case.get('input', {}))
    mk = case.get('match_keys', ['USUBJID'])
    matched = _match_rows(rows, case.get('expect', []), mk)
    results = []
    for e, row in matched:
        if row is None:
            results.append({'expected': e, 'actual': None, 'ok': False,
                            'detail': '未匹配到派生行'})
            continue
        diffs = []
        for k, v in e.items():
            if k in mk:
                continue
            if not _num_equal(v, row.get(k)):
                diffs.append((k, v, row.get(k)))
        results.append({'expected': e, 'actual': {k: row.get(k) for k in e if k not in mk},
                        'ok': not diffs, 'diffs': diffs})
    ok = all(r['ok'] for r in results)
    return {'id': case['id'], 'title': case.get('title', ''), 'ok': ok,
            'rows_checked': len(results), 'results': results}


# ---------------------------------------------------------------------------
# 报告
# ---------------------------------------------------------------------------

def _load_contract(path):
    with open(path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)


def run_self_test(contract):
    ds_blocks = contract.get('datasets', {})
    report = {'schema': contract.get('schema'), 'mode': 'self-test',
              'generated_at': datetime.date.today().isoformat(), 'datasets': {}}
    any_err = False
    for ds, block in ds_blocks.items():
        rules = block.get('rules', [])
        cases = block.get('boundary_cases', [])
        # 先跑全部边界用例（断言期望派生值）；再将该数据集所有派生行合并，
        # 对该合并集统一跑一次规则（避免逐用例重复告警，也更贴近整库验收）。
        all_rows = []
        case_res = []
        for c in cases:
            derived = _run_boundary(ds, c.get('input', {}))
            all_rows.extend(derived)
            case_res.append(evaluate_boundary(ds, c))
        ds_rule_res = [evaluate_rule(all_rows, r) for r in rules]
        report['datasets'][ds] = {
            'rules_checked': len(ds_rule_res),
            'rule_results': ds_rule_res,
            'boundary_cases': case_res,
        }
        if any(not r['ok'] and r['severity'] == 'error' for r in ds_rule_res):
            any_err = True
        if any(not c['ok'] for c in case_res):
            any_err = True
    report['passed'] = not any_err
    return report, any_err


def run_study_verify(contract, adam_dir):
    ds_blocks = contract.get('datasets', {})
    report = {'schema': contract.get('schema'), 'mode': 'study-verify',
              'adam_dir': adam_dir, 'generated_at': datetime.date.today().isoformat(),
              'datasets': {}}
    any_err = False
    import dataset_viewer as dv
    for ds, block in ds_blocks.items():
        path = dv.resolve_input_file(adam_dir, f"adam_{ds.lower()}")
        if not path:
            continue
        rows = dv.load_rows(path)
        res = [evaluate_rule(rows, r) for r in block.get('rules', [])]
        report['datasets'][ds] = {'rules_checked': len(res), 'rule_results': res}
        if any(not r['ok'] and r['severity'] == 'error' for r in res):
            any_err = True
    report['passed'] = not any_err
    return report, any_err


def render_markdown(report):
    lines = []
    lines.append("# ADaM 业务规则契约验收报告（K2）")
    lines.append("")
    lines.append(f"- **模式**: `{report['mode']}`")
    lines.append(f"- **schema**: `{report.get('schema')}`")
    lines.append(f"- **结论**: {'✅ 通过' if report.get('passed') else '❌ 存在 error 级失败'}")
    lines.append("")
    for ds, info in report.get('datasets', {}).items():
        lines.append(f"## {ds}")
        lines.append("")
        if 'boundary_cases' in info:
            lines.append(f"**边界验收**（{len(info['boundary_cases'])} 例）:")
            for c in info['boundary_cases']:
                tag = '✅' if c['ok'] else '❌'
                lines.append(f"- {tag} `{c['id']}` — {c['title']}（验 {c['rows_checked']} 行）")
                if not c['ok']:
                    for r in c['results']:
                        if not r['ok']:
                            lines.append(f"    - 期望 {r['expected']} ≠ 实际 {r['actual']}")
            lines.append("")
            lines.append(f"**规则验收**（{info['rules_checked']} 条，含边界派生数据交叉校验）:")
        else:
            lines.append(f"**规则验收**（{info['rules_checked']} 条）:")
        fails = [r for r in info['rule_results'] if not r['ok']]
        if not fails:
            lines.append("- ✅ 全部规则通过")
        else:
            for r in fails:
                tag = '❌' if r['severity'] == 'error' else '⚠️'
                lines.append(f"- {tag} `{r['id']}` [{r['severity']}] {r.get('title','')} — {r['detail']}")
        lines.append("")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description="ADaM 业务规则契约验收执行器（K2）")
    here = os.path.dirname(os.path.abspath(__file__))
    default_contract = os.path.join(here, '..', 'references', 'adam_rule_contracts.yaml')
    ap.add_argument('--contract', default=default_contract, help="契约 YAML 路径")
    ap.add_argument('--self-test', action='store_true', help="跑内置边界验收套件")
    ap.add_argument('--adam-dir', help="研究真实派生数据集目录（adam_*.csv）")
    ap.add_argument('--out', help="导出 JSON 报告路径")
    args = ap.parse_args()

    contract = _load_contract(args.contract)

    if args.adam_dir:
        report, any_err = run_study_verify(contract, args.adam_dir)
    else:
        # 默认 self-test
        report, any_err = run_self_test(contract)

    if args.out:
        with open(args.out, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        print(f"[报告] JSON 已写入 {args.out}")

    print(render_markdown(report))
    sys.exit(1 if any_err else 0)


if __name__ == '__main__':
    main()
