#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
spec_drive.py -- ADaM 规格驱动（spec-driven）变量集与参数映射（本地·不联网）

背景（缺口 E）：
  adam_build.py 的变量集硬编码于 ADSL_FIELDS / ADAE_FIELDS / _BDS_FIELDS /
  ADTTE_FIELDS，参数映射硬编码于 LB_COLMAP / VS_COLMAP / RS_COLMAP 与
  _derive_paramcd()。用户想增删 PARAMCD、改 LBTEST→PARAMCD 映射、或裁剪输出
  字段，只能改源码 —— 不可审计、不可复现、不利于跨研究复用。

  本脚本把「变量集 + 列映射 + 参数映射」外置为一份 JSON 规格文件，用户改 JSON
  即可，不改代码。

  ⚠️ 本脚本为**可选的规格解析层**，不 import adam_build、不改其任何默认行为。
  产出的 config JSON（fields / colmap / param_map）与 adam_build 现有 *_FIELDS /
  *_COLMAP 结构同构，可显式接入；接入点目前只有 CLI，未强耦合。

  v（GH 升级 · 2026-10-07）：现已支持 **YAML 规格文件**（.yaml/.yml），对应
  NovoNordisk-OpenSource/mighty.metadata（YAML 管理 ADaM 数据集规格）与
  elong0527/yamaa（YAML 声明式映射/派生）的声明式思路 —— 仅参考不照抄。优先用
  PyYAML 解析，否则回落内置零依赖 YAML 子集解析器。并新增 `--derive` 模式端到端
  驱动 adam_build 引擎派生 ADaM（变量集/列映射/参数白名单外置、可追溯 TRACE）。

规格文件格式（JSON 或 YAML；二者 schema 同构）：
  {
    "ADLB": {
      "fields": ["STUDYID", "USUBJID", "PARAM", "PARAMCD", "AVAL", "..."],
      "colmap": {"TESTCD": ["lbtestcd", "testcd"], "ORRES": ["lborres"]},
      "params": [
        {"testcd": "ALT",  "paramcd": "ALT",  "param": "Alanine Aminotransferase", "paramn": 1},
        {"testcd": "AST",  "paramcd": "AST",  "param": "Aspartate Aminotransferase", "paramn": 2}
      ]
    }
  }
  三个键均可选，但同一 dataset 下至少给一个；params 决定该域最终保留哪些
  PARAMCD（不在此列表中的参数会被 filter_by_params() 剔除），从而支持「增删
  PARAMCD」。paramn 缺省时按 params 列表顺序自动编号。

用法示例：
  # 校验规格文件
  python spec_drive.py --spec spec.json --validate

  # 导出某域的可消费配置（fields/colmap/param_map）
  python spec_drive.py --spec spec.json --dataset ADLB --emit-config out/adlb.json

  # 按 spec 的 params 白名单裁剪已生成的 ADaM CSV
  python spec_drive.py --spec spec.json --dataset ADLB \
      --filter adam_adlb.csv --out adam_adlb_slim.csv

  # 生成规格模板
  python spec_drive.py --template out/spec_template.json

纯标准库、不联网、零外部依赖。
"""
import argparse
import csv
import json
import os
import re
import sys

# YAML 解析与 SpecError 统一来自 spec_yaml（零依赖；PyYAML 不可用时回落内置解析器）
from spec_yaml import parse_yaml, load_yaml_spec, SpecError

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

# 与 ct-base r_libs._SAFE_PATH_RE 同源，避免硬依赖
_SAFE_PATH_RE = re.compile(r'^[A-Za-z0-9_./:\\$\-]+$')  # $: 放行 UNC 管理共享形态 (\\server\c$\...)
# SDTM/ADaM 变量名：大写字母开头，后接大写字母/数字/下划线
_VAR_RE = re.compile(r'^[A-Z][A-Z0-9_]*$')
# ADaMIG v1.1：PARAMCD 须 ≤8 字符、纯字母数字（与 adam_build._derive_paramcd 同款规则）
_PARAMCD_RE = re.compile(r'^[A-Za-z0-9]{1,8}$')

# 已知 ADaM 数据集（镜像 adam_build.DATASET_FIELDS 的键；此处不 import adam_build，
# 保持本脚本为零依赖的独立解析层）
KNOWN_DATASETS = ('ADSL', 'ADAE', 'ADLB', 'ADVS', 'ADRS', 'ADTTE')

# 各数据集的默认字段集（仅在 spec 未给 fields 时作为回填基线；此处内联一份最小集，
# 与 adam_build 的 *_FIELDS 语义一致但不构成运行时依赖）
_DEFAULT_FIELDS = {
    'ADSL': ['STUDYID', 'USUBJID', 'SUBJID', 'SITEID', 'ARM', 'ARMCD', 'AGE',
             'SEX', 'TRT01P', 'TRT01A', 'TRTSDT', 'TRTEDT', 'SAFFL', 'RANDFL',
             'COMPFL', 'ITTFL', 'FASFL', 'PPSFL', 'TRACE'],
    'ADAE': ['STUDYID', 'USUBJID', 'TRTA', 'TRTP', 'SAFFL', 'PARAM', 'PARAMCD',
             'AVAL', 'AVALC', 'AETERM', 'AEDECOD', 'AEBODSYS', 'AESEV', 'ASEV',
             'ASEVN', 'AESER', 'AEREL', 'AEACN', 'AESTDTC', 'AEENDTC', 'ASTDT',
             'ASTDTF', 'AENDT', 'ADY', 'TRTEMFL', 'AOCCFL', 'AOCCSFL', 'AOCCPFL',
             'ANL01FL', 'SRCDOM', 'SRCSEQ', 'TRACE'],
    'ADLB': ['STUDYID', 'USUBJID', 'TRTA', 'TRTP', 'SAFFL', 'PARAM', 'PARAMCD',
             'PARAMN', 'AVAL', 'AVALC', 'AVISIT', 'AVISITN', 'ADT', 'ADY',
             'ABLFL', 'BASE', 'BASEC', 'BASETYPE', 'CHG', 'PCHG', 'ANRIND',
             'ANL01FL', 'SRCDOM', 'SRCSEQ', 'TRACE'],
    'ADVS': ['STUDYID', 'USUBJID', 'TRTA', 'TRTP', 'SAFFL', 'PARAM', 'PARAMCD',
             'PARAMN', 'AVAL', 'AVALC', 'AVISIT', 'AVISITN', 'ADT', 'ADY',
             'ABLFL', 'BASE', 'BASEC', 'BASETYPE', 'CHG', 'PCHG', 'ANRIND',
             'ANL01FL', 'SRCDOM', 'SRCSEQ', 'TRACE'],
    'ADRS': ['STUDYID', 'USUBJID', 'TRTA', 'TRTP', 'SAFFL', 'PARAM', 'PARAMCD',
             'PARAMN', 'AVAL', 'AVALC', 'AVISIT', 'AVISITN', 'ADT', 'ADY',
             'ABLFL', 'BASE', 'BASEC', 'BASETYPE', 'CHG', 'PCHG', 'ANRIND',
             'ANL01FL', 'SRCDOM', 'SRCSEQ', 'TRACE'],
    'ADTTE': ['STUDYID', 'USUBJID', 'TRTA', 'TRTP', 'SAFFL', 'PARAM', 'PARAMCD',
              'START', 'STOP', 'TTE', 'CNSR', 'EVNT', 'CNSDT', 'EVNTDT',
              'SRCDOM', 'SRCSEQ', 'TRACE'],
}

_SPEC_KEYS = ('fields', 'colmap', 'params')


def _check_path(p, label):
    """路径白名单校验，杜绝路径穿越 / 注入。"""
    if p and not _SAFE_PATH_RE.match(p):
        sys.exit(f"[拒绝] {label} 路径含非法字符：{p}")
    return p


def _looks_like_yaml(text):
    """粗判文本内容是否像 YAML（用于给出可操作的报错，而非真去解析）。"""
    head = text.lstrip()
    if head.startswith('{'):
        return False
    return bool(re.search(r'^\s*[\w\-]+\s*:\s*(\S|$)', head, re.M)) or \
        bool(re.search(r'^\s*-\s+\S', head, re.M))


def load_spec(path):
    """读取并解析规格文件：`.json` 走 JSON，`.yaml`/`.yml` 走 YAML（对应升级项 G/H）。

    YAML 解析优先用 PyYAML（若本机已装），否则回落 spec_yaml 内置零依赖解析器；
    非 .json 扩展名但内容像 YAML 时也会尝试 YAML，避免误拒。
    """
    _check_path(path, "spec")
    if not os.path.exists(path):
        raise SpecError(f"规格文件不存在：{path}")
    ext = os.path.splitext(path)[1].lower()
    with open(path, encoding='utf-8-sig') as f:
        text = f.read()
    if not text.strip():
        raise SpecError(f"规格文件为空：{path}")
    if ext in ('.yaml', '.yml'):
        return load_yaml_spec(path)
    try:
        spec = json.loads(text)
    except ValueError as e:
        if _looks_like_yaml(text):
            try:
                return load_yaml_spec(path)
            except SpecError as ye:
                raise SpecError(
                    f"{path} 不是合法 JSON，且 YAML 解析也失败：{ye}") from e
        raise SpecError(f"{path} 不是合法 JSON：{e}") from e
    if not isinstance(spec, dict):
        raise SpecError(f"规格文件顶层须为 JSON 对象（{{dataset: {{...}}}}），实际为 "
                        f"{type(spec).__name__}")
    return spec


def validate_spec(spec):
    """校验规格文件结构与取值。返回问题列表（空列表 = 合法）。

    校验项：
      ① 顶层键必须是已知 ADaM 数据集名（未知数据集报错，不静默通过）；
      ② 每个 dataset 至少含 fields / colmap / params 之一；
      ③ fields 元素须符合 SDTM/ADaM 变量名规范；
      ④ colmap 键须为合法变量名，值为非空字符串列表；
      ⑤ params 元素须含 testcd 与 paramcd；paramcd ≤8 字符字母数字；
         paramn 若给须为整数；paramcd 在同一 dataset 内不得重复。
    """
    errors = []
    if not isinstance(spec, dict):
        return [f"规格顶层须为对象，实际为 {type(spec).__name__}"]

    # meta（可选）：配置身份化字段（study_type / customer / spec_version）。
    # 不参与数据集派生，仅用于 build_manifest.specConfig 与跨 study 重跑辨识。
    if 'meta' in spec:
        meta = spec['meta']
        if not isinstance(meta, dict):
            errors.append("meta 须为对象（{study_type, customer, spec_version}）")
        else:
            for k in ('study_type', 'customer'):
                if k in meta and not isinstance(meta[k], str):
                    errors.append(f"meta.{k} 须为字符串")
            if 'spec_version' in meta and not isinstance(meta['spec_version'], str):
                errors.append("meta.spec_version 须为字符串（建议语义化版本）")

    for ds, body in spec.items():
        if str(ds).strip().upper() == 'META':
            continue  # meta 非数据集，跳过数据集校验
        ds_u = str(ds).strip().upper()
        if ds_u not in KNOWN_DATASETS:
            errors.append(
                f"未知数据集 '{ds}'（已知：{', '.join(KNOWN_DATASETS)}）。"
                f"请核对拼写；自定义数据集暂不支持，以免静默产出非标 ADaM。")
            continue
        if not isinstance(body, dict):
            errors.append(f"{ds_u}: 数据集定义须为 JSON 对象，实际为 "
                          f"{type(body).__name__}")
            continue
        unknown_keys = [k for k in body if k not in _SPEC_KEYS]
        if unknown_keys:
            errors.append(f"{ds_u}: 出现未知配置项 {unknown_keys}"
                          f"（允许：{list(_SPEC_KEYS)}）")
        if not any(k in body for k in _SPEC_KEYS):
            errors.append(f"{ds_u}: 至少须给出 {list(_SPEC_KEYS)} 中的一项，"
                          f"否则该数据集条目无实际作用")

        # ③ fields
        if 'fields' in body:
            flds = body['fields']
            if not isinstance(flds, list) or not flds:
                errors.append(f"{ds_u}.fields 须为非空数组")
            else:
                for v in flds:
                    if not isinstance(v, str) or not _VAR_RE.match(v.strip()):
                        errors.append(f"{ds_u}.fields 含非法变量名 {v!r}"
                                      f"（须为大写字母开头的字母/数字/下划线）")

        # ④ colmap
        if 'colmap' in body:
            cm = body['colmap']
            if not isinstance(cm, dict):
                errors.append(f"{ds_u}.colmap 须为 JSON 对象")
            else:
                for k, v in cm.items():
                    if not _VAR_RE.match(str(k).strip()):
                        errors.append(f"{ds_u}.colmap 含非法变量键 {k!r}")
                    if not isinstance(v, list) or not v or \
                            not all(isinstance(x, str) and x.strip() for x in v):
                        errors.append(f"{ds_u}.colmap['{k}'] 须为非空字符串数组")

        # ⑤ params
        if 'params' in body:
            prms = body['params']
            if not isinstance(prms, list):
                errors.append(f"{ds_u}.params 须为数组")
                continue
            seen = {}
            for i, p in enumerate(prms):
                if not isinstance(p, dict):
                    errors.append(f"{ds_u}.params[{i}] 须为 JSON 对象")
                    continue
                testcd = str(p.get('testcd', '')).strip()
                paramcd = str(p.get('paramcd', '')).strip()
                if not testcd:
                    errors.append(f"{ds_u}.params[{i}] 缺少必填字段 'testcd'"
                                  f"（源检验编码，用于匹配 SDTM --TESTCD）")
                if not paramcd:
                    errors.append(f"{ds_u}.params[{i}] 缺少必填字段 'paramcd'"
                                  f"（ADaM 参数编码）")
                    continue
                if not _PARAMCD_RE.match(paramcd):
                    errors.append(
                        f"{ds_u}.params[{i}].paramcd='{paramcd}' 不合规："
                        f"ADaMIG v1.1 要求 PARAMCD ≤8 字符且仅含字母数字"
                        f"（与 adam_build._derive_paramcd 同款规则）")
                key = paramcd.upper()
                if key in seen:
                    errors.append(f"{ds_u}.params: PARAMCD '{paramcd}' 重复"
                                  f"（第 {seen[key]} 与第 {i} 项）")
                seen[key] = i
                if 'paramn' in p and not isinstance(p['paramn'], int):
                    errors.append(f"{ds_u}.params[{i}].paramn 须为整数，"
                                  f"实际为 {type(p['paramn']).__name__}")
    return errors


def apply_spec(spec, dataset_name):
    """把规格应用到指定数据集，返回 (fields, colmap, param_map)。

      fields    : list[str]，输出变量集（spec 未给则回填该域默认集）
      colmap    : dict[str, list[str]]，源列别名映射（spec 未给则为空 dict，
                  表示沿用 adam_build 内置映射）
      param_map : dict[str, dict]，{TESTCD.upper(): {PARAMCD, PARAM, PARAMN}}
                  —— 决定最终保留哪些 PARAMCD，是「增删 PARAMCD」的落点

    返回的三个对象与 adam_build 现有 *_FIELDS / *_COLMAP 结构同构，可直接作为
    build_bds / _build_bds_domain 的入参替换，无需改动其实现。
    """
    ds = str(dataset_name).strip().upper()
    if ds not in KNOWN_DATASETS:
        raise SpecError(f"未知数据集 '{dataset_name}'"
                        f"（已知：{', '.join(KNOWN_DATASETS)}）")
    body = spec.get(ds) or spec.get(ds.lower()) or {}
    if not isinstance(body, dict):
        raise SpecError(f"{ds}: 数据集定义须为 JSON 对象")

    fields = list(body.get('fields') or _DEFAULT_FIELDS.get(ds, []))
    colmap = {str(k).strip().upper(): [str(x).strip() for x in v]
              for k, v in (body.get('colmap') or {}).items()}

    param_map = {}
    for i, p in enumerate(body.get('params') or [], start=1):
        testcd = str(p.get('testcd', '')).strip().upper()
        paramcd = str(p.get('paramcd', '')).strip().upper()
        if not testcd or not paramcd:
            continue
        param_map[testcd] = {
            'PARAMCD': paramcd,
            'PARAM': str(p.get('param', paramcd)).strip(),
            'PARAMN': p['paramn'] if isinstance(p.get('paramn'), int) else i,
        }
    return fields, colmap, param_map


def filter_by_params(rows, param_map, colmap=None):
    """按 param_map 白名单裁剪已生成的 ADaM 行。

    匹配顺序：先取行内 PARAMCD；若为空白，再按 colmap 的 TESTCD 别名解析出源
    --TESTCD 并经 param_map 翻译。命中白名单则保留。
    param_map 为空时原样返回（不裁剪），避免误删全表。
    """
    if not param_map:
        return list(rows or [])
    allowed = {v['PARAMCD'].upper() for v in param_map.values() if v.get('PARAMCD')}
    test_aliases = [a.lower() for a in (colmap or {}).get('TESTCD', [])] or \
        ['testcd', 'lbtestcd', 'vstestcd', 'rstestcd']

    kept = []
    for r in rows or []:
        pc = str(r.get('PARAMCD') or '').strip().upper()
        if not pc:
            low = {str(k).strip().lower(): v for k, v in r.items()}
            testcd = ''
            for a in test_aliases:
                if a in low and str(low[a]).strip():
                    testcd = str(low[a]).strip().upper()
                    break
            if testcd and testcd in param_map:
                pc = param_map[testcd]['PARAMCD'].upper()
        if pc in allowed:
            kept.append(r)
    return kept


def write_spec_template(out_path):
    """写出一份可直接改写的规格模板 JSON。"""
    tpl = {
        "ADLB": {
            "fields": ["STUDYID", "USUBJID", "PARAM", "PARAMCD", "AVAL",
                       "AVALC", "AVISIT", "ADT", "ADY", "ABLFL", "BASE",
                       "CHG", "PCHG", "SRCDOM", "SRCSEQ", "TRACE"],
            "colmap": {
                "TESTCD": ["lbtestcd", "testcd"],
                "ORRES": ["lborres", "result"],
                "DTC": ["lbdtc", "collectdt"]
            },
            "params": [
                {"testcd": "ALT", "paramcd": "ALT",
                 "param": "Alanine Aminotransferase (U/L)", "paramn": 1},
                {"testcd": "AST", "paramcd": "AST",
                 "param": "Aspartate Aminotransferase (U/L)", "paramn": 2}
            ]
        }
    }
    d = os.path.dirname(os.path.abspath(out_path))
    if d:
        os.makedirs(d, exist_ok=True)
    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump(tpl, f, ensure_ascii=False, indent=2)
    return out_path


def _read_csv(path):
    with open(path, newline='', encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def _write_csv(path, rows, fieldnames):
    d = os.path.dirname(os.path.abspath(path))
    if d:
        os.makedirs(d, exist_ok=True)
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, extrasaction='ignore')
        w.writeheader()
        for r in rows:
            w.writerow(r)


_READINESS_ITEMS = [
    "派生规则显式", "SDTM 源变量指明", "边界情况有文档",
    "变量元数据", "人群 flag 逻辑", "访视 / 时间定义",
]


def readiness_gate(spec):
    """ct-base §22.18 规格 AI 就绪度 Gate：六项评分 + 退回机制。
    返回 (score, missing_items)。任一项缺失 -> 拒绝生成并退回规格作者。"""
    missing = []
    if not spec:
        missing.append("派生规则显式（spec 为空）")
    else:
        fields_ok = all(
            isinstance(v, dict) and ("fields" in v or "colmap" in v or "params" in v)
            for v in spec.values())
        if not fields_ok:
            missing.append("派生规则显式（部分数据集缺 fields/colmap/params）")
        src_ref = any(
            ("colmap" in v) or any(
                str(x).lower().startswith(("sdtm", "src", "lb", "vs", "ae", "ex", "dm"))
                for x in v.get("fields", []))
            for v in spec.values())
        if not src_ref:
            missing.append("SDTM 源变量指明（未检出源列引用）")
        for label, key in (("边界情况有文档", "notes"), ("变量元数据", "metadata"),
                           ("人群 flag 逻辑", "flags"), ("访视 / 时间定义", "visits")):
            if not any(key in v for v in spec.values()):
                missing.append("%s（spec 未含 %s 键）" % (label, key))
    score = 6 - len(missing)
    return score, missing


def derive_from_spec(spec, sdtm_dir, out_dir=None):
    """用规格（JSON/YAML 均可）驱动 adam_build 引擎端到端派生 ADaM（对应 G/H）。

    与 adam_build 主流程的区别：变量集 / 源列别名 / 参数白名单由规格外置，不改
    引擎源码即可增删 PARAMCD、改 LBTEST→PARAMCD 映射、裁剪输出字段，并输出
    可追溯的 TRACE 列。默认 colmap / fields 与引擎内置合并（spec 仅覆盖所需项）。

    参数：
      spec      : {dataset: {fields, colmap, params}}，同 apply_spec 语义
      sdtm_dir  : 含 sdtm_dm（+ 可选 sdtm_ex/ae/lb/vs/rs）的目录，
                  支持 .csv/.txt/.xpt/.v8xpt/.sas7bdat（同名多格式 CSV 优先）
      out_dir   : 输出目录；None 时不写文件，仅返回结果 dict

    返回：{DATASET: (rows, fields)}，与 build_adsl / build_bds 的同构约定一致。
    """
    from adam_build import (
        build_adsl, build_adae, _build_bds_domain, _adsl_index,
        ADSL_FIELDS, ADAE_FIELDS, ADLB_FIELDS, ADVS_FIELDS, ADRS_FIELDS,
        LB_COLMAP, VS_COLMAP, RS_COLMAP, _read_dataset, _resolve_input, _write_csv,
    )

    def _load(stem):
        p = _resolve_input(sdtm_dir, stem)
        return _read_dataset(p) if p else []

    dm = _load('sdtm_dm')
    if not dm:
        raise SpecError(f"未找到 SDTM DM 文件（支持 .csv/.txt/.xpt/.v8xpt/.sas7bdat）："
                        f"{os.path.join(sdtm_dir, 'sdtm_dm')}")
    ex = _load('sdtm_ex')
    ae = _load('sdtm_ae')
    lb = _load('sdtm_lb')
    vs = _load('sdtm_vs')
    rs = _load('sdtm_rs')

    adsl_rows, adsl_fields = build_adsl(dm, ex, ae)
    adsl_idx = _adsl_index(adsl_rows)
    results = {}

    # ADSL：始终作为基底构建；若规格给出字段则按白名单裁剪/重排
    if 'ADSL' in spec:
        f_adsl, _, _ = apply_spec(spec, 'ADSL')
    else:
        f_adsl = list(ADSL_FIELDS)
    results['ADSL'] = (
        [{k: r.get(k, '') for k in f_adsl} for r in adsl_rows], f_adsl)

    # ADAE（OCCDS）
    if 'ADAE' in spec and ae:
        rows, _f = build_adae(ae, adsl_idx)
        f_ae, _, _ = apply_spec(spec, 'ADAE')
        results['ADAE'] = ([{k: r.get(k, '') for k in f_ae} for r in rows], f_ae)

    # BDS / OCCDS 域：colmap 与引擎默认合并（spec 优先），fields/param 按规格
    bds_cfg = {
        'ADLB': (lb, ADLB_FIELDS, LB_COLMAP, 'LB'),
        'ADVS': (vs, ADVS_FIELDS, VS_COLMAP, 'VS'),
        'ADRS': (rs, ADRS_FIELDS, RS_COLMAP, 'RS'),
    }
    for ds, (src, def_fields, def_colmap, srcdom) in bds_cfg.items():
        if ds in spec and src:
            fields, colmap, param_map = apply_spec(spec, ds)
            out_fields = fields or def_fields
            merged_colmap = dict(def_colmap)
            merged_colmap.update(colmap or {})
            rows, _f = _build_bds_domain(
                src, adsl_idx, merged_colmap, srcdom, out_fields)
            rows = filter_by_params(rows, param_map, merged_colmap)
            # 按规格字段白名单投影（引擎恒产出完整默认字段集，spec 决定最终输出列）
            rows = [{k: r.get(k, '') for k in out_fields} for r in rows]
            results[ds] = (rows, out_fields)

    if out_dir:
        for ds, (rows, fields) in results.items():
            _write_csv(os.path.join(out_dir, f"adam_{ds.lower()}.csv"),
                       rows, fields)
    return results


def main():
    ap = argparse.ArgumentParser(
        description="ct-adam 规格驱动（JSON/YAML spec → 变量集/列映射/参数映射，不联网）")
    ap.add_argument("--spec", help="规格文件（JSON 或 YAML）路径")
    ap.add_argument("--dataset", help="目标数据集，如 ADLB")
    ap.add_argument("--validate", action="store_true", help="校验规格文件后退出")
    ap.add_argument("--emit-pseudocode", action="store_true",
                    help="导出结构化推导伪代码中间表示（K1，源自 PharmaSUG 2026 AI-278）："
                         "把引擎推导逻辑编译为可审核 JSON；配合 --out 落盘（.md 结尾则输出人读 Markdown）")
    ap.add_argument("--emit-config", help="导出该域可消费配置 JSON（fields/colmap/param_map）")
    ap.add_argument("--filter", dest="filter_csv",
                    help="按 spec 的 params 白名单裁剪指定 ADaM CSV")
    ap.add_argument("--out", help="--filter / --derive 的输出目录或文件")
    ap.add_argument("--template", help="生成规格模板 JSON 到指定路径")
    ap.add_argument("--derive", action="store_true",
                    help="用规格驱动引擎端到端派生 ADaM（需 --sdtm；支持 JSON/YAML 规格）")
    ap.add_argument("--sdtm", help="SDTM 目录（--derive 模式：含 sdtm_dm 等；"
                                   "支持 .csv/.txt/.xpt/.v8xpt/.sas7bdat）")
    ap.add_argument("--rerun", action="store_true",
                    help="从 --out 的 build_manifest.json 读回 specConfig.path 作为规格文件，"
                         "免重传 --spec；manifest/specConfig 缺失即报错退出，不静默回退")
    args = ap.parse_args()

    if args.template:
        _check_path(args.template, "template")
        print(f"[完成] 规格模板已写出：{write_spec_template(args.template)}")
        return

    # --rerun：从 manifest.specConfig.path 还原规格路径（配置复用）
    if getattr(args, "rerun", False):
        mf_path = os.path.join(args.out or "out/adam", "build_manifest.json")
        if not os.path.isfile(mf_path):
            sys.exit(f"[rerun] 未找到 {mf_path}；无法还原规格路径。"
                     "请先构建带 specConfig 的 manifest，或显式传 --spec。")
        try:
            with open(mf_path, encoding="utf-8") as _f:
                _sc = json.load(_f).get("specConfig") or {}
            _p = _sc.get("path")
            if not _p:
                raise ValueError("manifest.specConfig.path 缺失（上轮未用 spec 配置）")
            args.spec = _p
            print(f"[rerun] 从 manifest 还原 spec={_p} "
                  f"study_type={_sc.get('study_type') or '-'} "
                  f"customer={_sc.get('customer') or '-'}")
        except (ValueError, KeyError, OSError) as e:
            sys.exit(f"[rerun] manifest.specConfig 解析失败：{e!r}")

    if not args.spec:
        ap.error("--spec 为必填（除非 --template / --rerun）")

    try:
        spec = load_spec(args.spec)
    except SpecError as e:
        sys.exit(f"[规格错误] {e}")

    errors = validate_spec(spec)
    if args.validate:
        if errors:
            print(f"[校验失败] {len(errors)} 处问题：")
            for e in errors:
                print(f"  - {e}")
            if not args.emit_pseudocode:
                sys.exit(1)
        else:
            print(f"[校验通过] 数据集 {sorted(str(k).upper() for k in spec)}")
        if not args.emit_pseudocode:
            return

    # --emit-pseudocode：导出结构化推导伪代码中间表示（K1）
    if args.emit_pseudocode:
        from pseudocode import emit_pseudocode, render_markdown
        pc = emit_pseudocode(spec, args.spec)
        if args.out:
            _check_path(args.out, "out")
            if args.out.lower().endswith('.md'):
                with open(args.out, 'w', encoding='utf-8') as f:
                    f.write(render_markdown(pc))
            else:
                with open(args.out, 'w', encoding='utf-8') as f:
                    json.dump(pc, f, ensure_ascii=False, indent=2)
            print(f"[完成] 推导伪代码中间表示已写出：{args.out}")
        else:
            print(json.dumps(pc, ensure_ascii=False, indent=2))
        nvar = sum(len(d['variables']) for d in pc['datasets'].values())
        print(f"[伪代码] 数据集 {len(pc['datasets'])} 个 / 变量 {nvar} 个 "
              f"(schema={pc['schema']})")
        return

    # --derive：端到端 spec 驱动派生（G/H）
    if args.derive:
        if errors:
            print(f"[校验失败] 规格存在问题，终止派生：")
            for e in errors:
                print(f"  - {e}")
            sys.exit(1)
        # §22.18 规格 AI 就绪度 Gate：六项未满分即退回规格作者
        gate_score, gate_missing = readiness_gate(spec)
        if gate_score < 6:
            print(f"[§22.18 就绪度 Gate 未过] 得分 {gate_score}/6，缺项：")
            for m in gate_missing:
                print(f"  - {m}")
            print("[退回规格作者] 补齐上述缺项后重过 Gate 再派生。")
            sys.exit(2)
        if not args.sdtm:
            ap.error("--derive 需配合 --sdtm 指定 SDTM 目录")
        if not args.out:
            args.out = "out/adam"
        _check_path(args.sdtm, "sdtm")
        _check_path(args.out, "out")
        try:
            res = derive_from_spec(spec, args.sdtm, args.out)
        except SpecError as e:
            sys.exit(f"[派生失败] {e}")
        for ds, (rows, fields) in res.items():
            out_path = os.path.join(args.out, f"adam_{ds.lower()}.csv")
            print(f"[派生] {ds}: {len(rows)} 行 / {len(fields)} 变量 -> {out_path}")
        return

    if errors:
        print(f"[警告] 规格存在 {len(errors)} 处问题（仍尝试继续）：")
        for e in errors:
            print(f"  - {e}")

    if not args.dataset:
        ap.error("--dataset 为必填（--emit-config / --filter 需要）")

    try:
        fields, colmap, param_map = apply_spec(spec, args.dataset)
    except SpecError as e:
        sys.exit(f"[规格错误] {e}")

    print(f"[规格] {args.dataset}: fields={len(fields)} 个变量，"
          f"colmap={len(colmap)} 项，params={len(param_map)} 个 PARAMCD "
          f"({', '.join(sorted(v['PARAMCD'] for v in param_map.values())) or '无'})")

    if args.emit_config:
        _check_path(args.emit_config, "emit-config")
        d = os.path.dirname(os.path.abspath(args.emit_config))
        if d:
            os.makedirs(d, exist_ok=True)
        with open(args.emit_config, 'w', encoding='utf-8') as f:
            json.dump({'dataset': args.dataset.strip().upper(),
                       'fields': fields, 'colmap': colmap,
                       'param_map': param_map}, f, ensure_ascii=False, indent=2)
        print(f"[完成] 配置已写出：{args.emit_config}")

    if args.filter_csv:
        _check_path(args.filter_csv, "filter")
        if not args.out:
            ap.error("--filter 需配合 --out 指定输出路径")
        _check_path(args.out, "out")
        rows = _read_csv(args.filter_csv)
        kept = filter_by_params(rows, param_map, colmap)
        fieldnames = fields or list(rows[0].keys()) if rows else list(fields)
        _write_csv(args.out, kept, fieldnames)
        print(f"[完成] 裁剪 {len(rows)} → {len(kept)} 行：{args.out}")


if __name__ == "__main__":
    main()
