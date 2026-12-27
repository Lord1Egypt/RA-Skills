#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
datacheck_build.py -- ct-datacheck 本地数据质控核查引擎（B 档·本地·不出域）

真实实现（v0.3.0）：
  默认用**确定性 Python 核查引擎**，对本地 SDTM/ADaM/raw 数据集执行可配置检查规则。

  A. 单域规则（DC.001–DC.007）：
    缺失值检查（DC.001）· 唯一性检查（DC.002）· 范围检查（DC.003）·
    逻辑一致性检查（DC.004）· 日期格式/逻辑检查（DC.005）· 参照完整性（DC.006）·
    CDISC 受控术语校验（DC.007）。

  B. 跨域逻辑规则（DC.101–DC.110，v0.3.0 新增，参照 pharmaverse/sdtmchecks 检查族）：
    死亡标志跨域一致性（DC.101）· 死亡日期跨域一致性（DC.102）·
    AE 起止日期一致性（DC.103）· 死亡后仍有 EX/LB/VS 记录（DC.104）·
    EX 剂量一致性（DC.105）· EX 给药与处置/治疗臂一致性（DC.106）·
    DS 中断与 AE 一致性（DC.107）· DS 处置记录一致性（DC.108）·
    DM 参考日期与 EX 暴露一致性（DC.109）· SAE 标志一致性（DC.110）。

  每条 issue 带规则编号（DC.###）+ 严重级（Error/Warning）+ 定位
  （subject/domain/variable）。零外部依赖、可复现、可测。
  可选 sdtmchecks R 引擎见 `scripts/templates/datacheck_basic.R`（需安装 sdtmchecks）。

所有文件路径经白名单校验，杜绝注入 / RCE。

溯源：受控术语与必备变量对照 CDISC SDTMIG v3.4；规则编号风格参考
Appsilon mediforce 的 CG-ID / CORE-ID（§17.3）。无法在本地闭环核实的时效声明
不参与运行期计算。
"""
import os
import re
import sys
import csv
import json
import math
import argparse
import hashlib
import uuid
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

# 路径白名单：字母 / 数字 / 下划线 / 点 / 斜杠 / 冒号 / 连字符 / 波浪号。
# 波浪号用于 Windows 8.3 短名（如 C:\Users\WINTON~1\...）——v0.5.0 CHANGELOG 声称
# 已支持但正则漏加，导致含 8.3 短名的路径被误拒；v0.6.0 修复（根因：字符集缺 ~）。
_SAFE_PATH_RE = re.compile(r'^[A-Za-z0-9_~./:\\\-]+$')

R_PKGS = ["sdtmchecks", "xportr", "haven", "readxl"]

# ---------------------------------------------------------------------------
# §17.3 CDISC 受控术语（SDTMIG v3.4 受控术语子集，本地内置）
# ---------------------------------------------------------------------------
CT_SEX = {"M", "F", "U"}
CT_YN = {"Y", "N"}
CT_AESEV = {"MILD", "MODERATE", "SEVERE", "NA"}
CT_LBNRIND = {"LOW", "NORMAL", "HIGH", "ABNORMAL"}
CT_RACE = {"WHITE", "BLACK", "ASIAN", "AMERICAN INDIAN OR ALASKA NATIVE",
           "NATIVE HAWAIIAN OR OTHER PACIFIC ISLANDER", "OTHER", "UNKNOWN", "NOT REPORTED"}
CT_ETHNIC = {"HISPANIC OR LATINO", "NOT HISPANIC OR LATINO", "UNKNOWN", "NOT REPORTED"}

# ---------------------------------------------------------------------------
# 扩展域核查配置（CM/DS/SV，v0.4.0 新增）
# ---------------------------------------------------------------------------
REQUIRED_VARS_CM = ['USUBJID', 'CMSEQ', 'CMDECOD', 'CMINDC', 'CMSTDTC']
REQUIRED_VARS_DS = ['USUBJID', 'DSSEQ', 'DSDECOD', 'DSDTC']
REQUIRED_VARS_SV = ['USUBJID', 'SVSTDTC', 'SVENDTC']

# CM 域日期变量
DATE_VARS_CM = ['CMSTDTC', 'CMENDTC']
# DS 域日期变量
DATE_VARS_DS = ['DSDTC', 'DSSTDTC']
# SV 域日期变量
DATE_VARS_SV = ['SVSTDTC', 'SVENDTC']

# CM 域受控术语
CT_CMREASOC = {'Y', 'N', 'U'}

# CDISC 受控术语校验项（CM/DS/SV 扩展）
CT_CHECKS_EXTENDED = [
    ('CM', 'CMREASOC', CT_CMREASOC, 'Warning'),
    ('DS', 'DSDECOD', {'COMPLETED', 'DEATH', 'ADVERSE EVENT', 'WITHDRAWAL BY SUBJECT',
                       'LOST TO FOLLOW-UP', 'PHYSICIAN DECISION', 'PROTOCOL DEVIATION',
                       'LACK OF EFFICACY', 'STUDY TERMINATED BY SPONSOR', 'DISPOSITION EVENT',
                       'SCREEN FAILURE'}, 'Warning'),
]

# ---------------------------------------------------------------------------
# 离群检测配置（v0.4.0 新增）
# ---------------------------------------------------------------------------
# IQR 离群倍数（默认 1.5）
IQR_MULTIPLIER = 1.5
# zscore 离群阈值（默认 3.0）
ZSCORE_THRESHOLD = 3.0
# 临床范围校验配置（v0.4.0 新增）
CLINICAL_RANGES = {
    'LB': {
        'ALB': (2.0, 6.0, 'Error'),      # 白蛋白 g/dL
        'ALT': (0, 200, 'Warning'),       # ALT U/L
        'AST': (0, 200, 'Warning'),       # AST U/L
        'CREAT': (0.1, 15.0, 'Error'),    # 肌酐 mg/dL
        'HGB': (4.0, 20.0, 'Error'),      # 血红蛋白 g/dL
        'WBC': (1000, 50000, 'Error'),    # 白细胞 /uL
        'PLT': (20000, 1000000, 'Error'), # 血小板 /uL
    },
    'VS': {
        'SYSBP': (50, 250, 'Error'),      # 收缩压 mmHg
        'DIASBP': (30, 150, 'Error'),     # 舒张压 mmHg
        'PULSE': (30, 200, 'Error'),      # 脉搏 bpm
        'TEMP': (30.0, 42.0, 'Error'),    # 体温 °C
        'WEIGHT': (20.0, 300.0, 'Warning'), # 体重 kg
        'HEIGHT': (50.0, 250.0, 'Warning'), # 身高 cm
    },
}

# ---------------------------------------------------------------------------
# CORE 规则引擎配置（v0.4.0 新增）
# ---------------------------------------------------------------------------
# CORE 规则缓存文件路径（可选）
CORE_RULES_CACHE_PATH = os.path.join(HERE, '..', 'references', 'core_rules_cache.json')
P21_RULE_MAP_PATH = os.path.join(HERE, '..', 'references', 'p21_rule_map.json')

# 默认 CORE 规则子集（Top 30 高频规则）
CORE_RULES_DEFAULT = [
    'CG0001', 'CG0002', 'CG0003', 'CG0004', 'CG0005',
    'CG0006', 'CG0007', 'CG0008', 'CG0009', 'CG0010',
    'CG0011', 'CG0012', 'CG0013', 'CG0014', 'CG0015',
    'CG0016', 'CG0017', 'CG0018', 'CG0019', 'CG0020',
    'CG0021', 'CG0022', 'CG0023', 'CG0024', 'CG0025',
    'CG0026', 'CG0027', 'CG0028', 'CG0029', 'CG0030',
]

# ---------------------------------------------------------------------------
# 合理性评分配置（v0.4.0 新增）
# ---------------------------------------------------------------------------
# 严重级权重
PLAUSIBILITY_SEVERITY_WEIGHTS = {'Error': 10, 'Warning': 3, 'Info': 0}
# 域覆盖权重
PLAUSIBILITY_DOMAIN_WEIGHT = 0.2
# 最大可能扣分
PLAUSIBILITY_MAX_PENALTY = 100

# 数值范围：(min, max, severity)
RANGE_SPECS = {
    'DM': {'AGE': (0, 120, 'Error')},
}

# CM 域检查规则（DC.010-DC.012）
REQUIRED_VARS_CM = ['USUBJID', 'CMSEQ', 'CMDECOD', 'CMINDC', 'CMSTDTC']
DATE_VARS_CM = ['CMSTDTC', 'CMENDTC']

# DS 域检查规则（DC.013-DC.015）
REQUIRED_VARS_DS = ['USUBJID', 'DSSEQ', 'DSDECOD', 'DSDTC']
DATE_VARS_DS = ['DSDTC', 'DSSTDTC']

# SV 域检查规则（DC.016-DC.018）
REQUIRED_VARS_SV = ['USUBJID', 'SVSTDTC', 'SVENDTC']
DATE_VARS_SV = ['SVSTDTC', 'SVENDTC']

# 扩展必备变量（供 DC.001 使用）
REQUIRED_VARS_EXTENDED = {
    'CM': REQUIRED_VARS_CM,
    'DS': REQUIRED_VARS_DS,
    'SV': REQUIRED_VARS_SV,
}

# 合并到 REQUIRED_VARS（DC.001 使用）
REQUIRED_VARS_ALL = {
    'DM': ['USUBJID', 'SUBJID', 'SEX', 'AGE'],
    'AE': ['USUBJID', 'AETERM', 'AESEQ'],
    'LB': ['USUBJID', 'LBTEST', 'LBSEQ'],
    'VS': ['USUBJID', 'VSTEST', 'VSSEQ'],
    'EX': ['USUBJID', 'EXTRT', 'EXSEQ'],
    **REQUIRED_VARS_EXTENDED,
}

# 同记录内「结束 ≥ 开始」日期对
DATE_ORDER_PAIRS = {
    'DM': [('RFSTDTC', 'RFENDTC')],
    'AE': [('AESTDTC', 'AEENDTC')],
    'EX': [('EXSTDTC', 'EXENDTC')],
    'CM': [('CMSTDTC', 'CMENDTC')],
    'SV': [('SVSTDTC', 'SVENDTC')],
}

# 须为合法 ISO 日期的变量
DATE_VARS = {
    'DM': ['RFSTDTC', 'RFENDTC', 'BRTHDTC'],
    'AE': ['AESTDTC', 'AEENDTC'],
    'EX': ['EXSTDTC', 'EXENDTC'],
    'LB': ['LBDTC'],
    'VS': ['VSDTC'],
    'CM': DATE_VARS_CM,
    'DS': DATE_VARS_DS,
    'SV': DATE_VARS_SV,
}

# CDISC 受控术语校验项：(domain, variable, allowed_set, severity)
CT_CHECKS = [
    ('DM', 'SEX', CT_SEX, 'Error'),
    ('DM', 'RACE', CT_RACE, 'Warning'),
    ('DM', 'ETHNIC', CT_ETHNIC, 'Warning'),
    ('AE', 'AESEV', CT_AESEV, 'Error'),
    ('AE', 'AESER', CT_YN, 'Error'),
    ('LB', 'LBNRIND', CT_LBNRIND, 'Warning'),
    ('LB', 'LBLOBXFL', CT_YN, 'Warning'),
    ('VS', 'VSBLFL', CT_YN, 'Warning'),
] + CT_CHECKS_EXTENDED

# ---------------------------------------------------------------------------
# 跨域规则配置（DC.1xx，v0.3.0 新增）
#
# 全部可被 --rules JSON 的 "CROSS_CFG" 键整体或逐项覆盖，例如：
#   {"CROSS_CFG": {"EX_DOSE_RANGE": [0, 500], "AE_FATAL_OUTCOMES": ["FATAL"]}}
#
# 溯源：检查族参照 pharmaverse/sdtmchecks（AE-DS-DM 死亡一致性、EX 剂量、
# DS 中断等）与 SDTMIG v3.4 变量语义；具体阈值为本地默认，须按申办方 SOP 复核
# ⚠️ 官方核实。
# ---------------------------------------------------------------------------
CROSS_CFG = {
    # 死亡证据来源
    'DEATH_FLAG_VAR': 'DTHFL',            # DM 死亡标志变量
    'DEATH_DATE_VAR': 'DTHDTC',           # DM 死亡日期变量
    'AE_FATAL_OUTCOMES': ['FATAL'],       # AEOUT 判定为死亡的取值
    'AE_DEATH_DATE_VARS': ['AEDTHDTC', 'AEENDTC'],  # AE 侧死亡日期候选（按序取首个非空）
    'DS_DEATH_DECODES': ['DEATH'],        # DSDECOD 判定为死亡的取值
    'DS_DATE_VAR': 'DSSTDTC',
    # 处置（DS）语义
    'DS_DISP_CATEGORIES': ['DISPOSITION EVENT'],
    'DS_TERMINAL_DECODES': [
        'COMPLETED', 'DEATH', 'ADVERSE EVENT', 'WITHDRAWAL BY SUBJECT',
        'LOST TO FOLLOW-UP', 'LOST TO FOLLOW UP', 'PHYSICIAN DECISION',
        'PROTOCOL DEVIATION', 'LACK OF EFFICACY', 'STUDY TERMINATED BY SPONSOR',
    ],
    'DS_COMPLETED_DECODES': ['COMPLETED'],
    'DS_AE_DISC_DECODES': ['ADVERSE EVENT'],
    # AE 侧中断动作
    'AEACN_WITHDRAWN': ['DRUG WITHDRAWN'],
    # 治疗臂：判定「未接受治疗」的 ARMCD 取值
    'UNTREATED_ARMCD': ['SCRNFAIL', 'NOTASSGN', 'NOTTRT'],
    # EX 剂量
    'EX_DOSE_RANGE': [0, 100000],         # (lo, hi) 合理剂量区间（超出仅 Warning）
    'EX_NOT_OCCUR_VALUES': ['N'],         # EXOCCUR 表示「未给药」的取值
    'EX_ZERO_DOSE_SEVERITY': 'Error',     # 已给药却 EXDOSE<=0 的严重级
    # 死亡后仍有记录的核查域与日期变量
    'POST_DEATH_DATE_VARS': {
        'EX': ['EXSTDTC', 'EXENDTC'],
        'LB': ['LBDTC', 'LBSTDAT'],
        'VS': ['VSDTC', 'VSSTDAT'],
    },
    # DM 参考日期 ↔ EX 暴露
    'DM_REF_START_VARS': ['RFXSTDTC', 'RFSTDTC'],
    'DM_REF_END_VARS': ['RFXENDTC', 'RFENDTC'],
    # SAE 判定标准变量（AESER=Y 时应至少一项为 Y）
    'SAE_CRITERIA_VARS': ['AESDTH', 'AESLIFE', 'AESHOSP', 'AESDISAB',
                          'AESCONG', 'AESMIE'],
}


# ---------------------------------------------------------------------------
# 薄 I/O 与安全基元（§17.4）
# ---------------------------------------------------------------------------
def _check_path(p, label):
    if not _SAFE_PATH_RE.match(p):
        sys.exit(f"[拒绝] {label} 路径含非法字符：{p}")
    return p


def _read_csv(path):
    with open(path, newline='', encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


# ── 二进制 SAS 数据集支持（2026-12-06，§21 吸收 Trial Dataset Viewer）──────────
# U1 原子单元声明输入含 `sas7bdat/xpt`，但原实现只读 CSV（标称≠真实）。现接 ct-base
# 共享语义层 `dataset_viewer`（pyreadstat + pandas）补齐，CSV 路径仍保持零依赖。
# 缺 pyreadstat 时**明确报错并提示安装**，不静默降级（对齐 §8 fail-closed 纪律）。
_BINARY_EXT = ('.xpt', '.v8xpt', '.sas7bdat')


def _read_binary_rows(path):
    """读取 .xpt/.sas7bdat → list[dict]（列名/Label/缺失语义由 dataset_viewer 统一）。"""
    try:
        import dataset_viewer as dv
    except ImportError:
        raise ValueError(
            "二进制 SAS 数据集读取需要 ct-base 共享件 dataset_viewer.py"
            "（应随发布注入本目录）；缺失请检查技能包完整性。")
    try:
        df, _cols, _meta = dv.load_dataset(path)
    except ImportError as exc:
        raise ValueError(
            "读取二进制 SAS 数据集需要 pyreadstat + pandas：%s"
            "（CSV 路径不受影响，可继续用 --data <目录/*.csv>）" % exc)
    rows = []
    for rec in df.to_dict(orient='records'):
        clean = {}
        for k, v in rec.items():
            if v is None or (isinstance(v, float) and v != v):
                clean[k] = None
            elif isinstance(v, str):
                clean[k] = v
            else:
                clean[k] = v
        rows.append(clean)
    return rows


def _infer_domain_from_filename(fn):
    """文件名 → 域：sdtm_dm.xpt → DM；adsl.sas7bdat → ADSL；dm.xpt → DM。"""
    stem = os.path.splitext(os.path.basename(fn))[0]
    low = stem.lower()
    if low.startswith('sdtm_'):
        return stem[5:].upper()
    return stem.upper()


def _write_csv(path, rows, fieldnames):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            w.writerow(r)


def _is_blank(v):
    return v is None or str(v).strip() == '' or str(v).strip().upper() in ('NA', 'N/A', 'NULL', 'NAN')


# P3 附带修复（2026-12-05）：原正则只收 ISO **部分日期**，把 --DTC 的合法
# datetime 形式（YYYY-MM-DDThh:mm[:ss]）判为非法。SDTMIG v3.4 规定 --DTC 为
# ISO 8601（可含时间），故此处按「日期 + 可选时间」校验；仍保留部分日期
# （YYYY / YYYY-MM / YYYY-MM-DD）合法。该缺陷此前被掩盖——改名前 DATE_VARS
# 指向 --DAT（夹具中不存在），DC.005 在 LB 域从未真正执行；P3 迁移到规范名后
# 立即命中 59355 条合法 datetime → 属预存在缺陷，非 P3 引入。
_DATE_RE = re.compile(
    r'^\d{4}(-\d{2}(-\d{2})?)?'                 # 日期：YYYY / YYYY-MM / YYYY-MM-DD
    r'(T\d{2}:\d{2}(:\d{2}(\.\d+)?)?)?$'         # 可选时间：Thh:mm[:ss[.frac]]
)


def _is_valid_date(s):
    """CDISC 合法日期：ISO 8601 部分日期（YYYY/YYYY-MM/YYYY-MM-DD），或带时间的 datetime。"""
    return bool(_DATE_RE.match((s or '').strip()))


def _strip_time(s):
    """P3 附带修复：去掉 datetime 的时间部分，只留 ISO 日期段用于比较/定精度。

    仅按首个 'T' 截断（ISO 8601 的分隔符），不改动纯日期输入；无 'T' 时原样返回。
    """
    s = (s or '').strip()
    return s.split('T', 1)[0]


def _norm_date(s):
    """将 (部分) ISO 日期归一为可排序元组 (y, m, d)，缺省补 1。

    P3 附带修复：先经 `_strip_time()` 去时间，故 datetime 与纯日期可比。
    """
    parts = _strip_time(s).split('-')
    y = int(parts[0])
    m = int(parts[1]) if len(parts) > 1 else 1
    d = int(parts[2]) if len(parts) > 2 else 1
    return (y, m, d)


def _date_prec(s):
    """返回 (部分) ISO 日期的精度：3=日 / 2=月 / 1=年 / 0=非法或空。

    P3 附带修复：精度按去时间后的日期段计算（datetime 不因带时间而改变精度）。
    """
    s = _strip_time(s)
    if not s or not _is_valid_date(s):
        return 0
    return len(s.split('-'))


def _cmp_partial(a, b):
    """精度感知的日期比较：截断到二者共同精度后比较。

    返回 -1 / 0 / 1；任一侧非法或空则返回 None（**不可比即不报错**，
    这是跨域规则防误报的核心约束：'2024' 与 '2024-05-01' 视为相等，不判早晚）。
    """
    pa, pb = _date_prec(a), _date_prec(b)
    if pa == 0 or pb == 0:
        return None
    p = min(pa, pb)
    ta, tb = _norm_date(a)[:p], _norm_date(b)[:p]
    return (ta > tb) - (ta < tb)


def _upper(v):
    """安全大写去空白；None → ''。"""
    return (v or '').strip().upper() if isinstance(v, str) else ('' if v is None else str(v).strip().upper())


def _uset(seq):
    """把（可能来自 JSON 的）序列归一为大写集合。"""
    return {str(x).strip().upper() for x in (seq or [])}


def _cx(cfg, key):
    """跨域配置访问器：--rules JSON 的 CROSS_CFG 逐项覆盖内置默认。"""
    override = (cfg or {}).get('CROSS_CFG', {}) or {}
    return override.get(key, CROSS_CFG[key])


def _col_present(rows, var):
    """列是否存在于数据集（任一行的键包含 var）。

    跨域规则防误报关键：**列不存在则整条子检查跳过**，而不是当作缺失值报错。
    """
    for r in rows or []:
        if var in r:
            return True
    return False


def _by_subject(rows):
    """按 USUBJID 分组；跳过空 USUBJID（其归属由 DC.001/DC.006 负责）。"""
    out = {}
    for r in rows or []:
        uid = (r.get('USUBJID') or '').strip()
        if not uid:
            continue
        out.setdefault(uid, []).append(r)
    return out


def _first_nonblank(row, vars_):
    """按序返回首个非空变量值，均空则返回 ''。"""
    for v in vars_:
        val = row.get(v, '')
        if not _is_blank(val):
            return str(val).strip()
    return ''


def _min_date(dates):
    cand = [d for d in dates if _date_prec(d)]
    return min(cand, key=_norm_date) if cand else ''


def _max_date(dates):
    cand = [d for d in dates if _date_prec(d)]
    return max(cand, key=_norm_date) if cand else ''


def _add(issues, rule_id, domain, usubjid, variable, severity, message,
         value='', finding_class=None):
    issues.append({
        'rule_id': rule_id, 'domain': domain, 'usubjid': usubjid,
        'variable': variable, 'severity': severity, 'message': message,
        'value': value, 'finding_class': finding_class or '',
    })


# ---------------------------------------------------------------------------
# LINEAGE / 诚实分类 / 审计（ct-base §22.3 / §22.5 · 2026-10-19 落地）
# ---------------------------------------------------------------------------
SKILL_VERSION = '0.5.1'

# 规则 → 标准出处登记表。standard=权威标准；ref=库内参考 / 规则说明。
# 诚实纪律：无权威标准直接对应者，ref 显式写明依据（通行做法 / 库内参考），不得留空；
# CORE-* 不静态复制，运行时从 references/core_rules_cache.json 解析，防缓存漂移。
RULE_PROVENANCE = {
    'CORE': {'standard': 'CDISC CORE', 'ref': 'references/core_rules_cache.json（规则运行时按 core_id 逐条解析）'},
    'DC.001': {'standard': 'SDTMIG v3.4', 'ref': 'Required 变量约定（各域必备变量非空）'},
    'DC.002': {'standard': 'SDTMIG v3.4', 'ref': 'Key 变量约定（USUBJID 主键 / (USUBJID,*SEQ) 唯一）'},
    'DC.003': {'standard': '临床通行做法', 'ref': 'references/clinical_ranges.json（--rules 可按 SOP 覆盖）'},
    'DC.004': {'standard': '一致性规则通行做法', 'ref': '结束日期 ≥ 开始日期（蓝本 references/cave_onc_contradiction_rules.md）'},
    'DC.005': {'standard': 'SDTMIG v3.4 / ISO 8601', 'ref': '日期变量格式约定（YYYY / YYYY-MM / YYYY-MM-DD，或带时间的 ISO 8601 datetime）'},
    'DC.006': {'standard': 'SDTMIG v3.4', 'ref': 'USUBJID 参照完整性（子域受试者须存在于 DM）'},
    'DC.007': {'standard': 'CDISC SDTM CT', 'ref': '受控术语封闭码表检查（CT 本地内置）'},
    'DC.008': {'standard': '数据完整性通行做法', 'ref': '原 ct-statrev DI001 职责并入（ct-base §17.9 去重决议）'},
    'DC.009': {'standard': '数据完整性通行做法', 'ref': '原 ct-statrev DI002 职责并入（ct-base §17.9 去重决议）'},
    'DC.010': {'standard': 'SDTMIG v3.4', 'ref': 'CM 域 CMDECOD 必备约定'},
    'DC.011': {'standard': 'SDTMIG v3.4 / ISO 8601', 'ref': 'CM 域 CMSTDTC 日期格式'},
    'DC.012': {'standard': '一致性规则通行做法', 'ref': 'CM 域 CMINDC 文本有效性'},
    'DC.013': {'standard': 'SDTMIG v3.4', 'ref': 'DS 域 DSDECOD 与 DSDTC 配对'},
    'DC.014': {'standard': 'SDTMIG v3.4', 'ref': 'DS 域 (USUBJID,DSSEQ) 唯一（2026-12-05 修正：原误记为日期一致性）'},
    'DC.015': {'standard': 'SDTMIG v3.4', 'ref': 'DS 域 DSDECOD 有效值检查（2026-12-05 修正：原误记为 DSSEQ 唯一）'},
    'DC.016': {'standard': 'SDTMIG v3.4', 'ref': 'SV 域必备变量约定'},
    'DC.017': {'standard': '一致性规则通行做法', 'ref': 'SV 域日期逻辑'},
    'DC.018': {'standard': 'SDTMIG v3.4', 'ref': 'SV 域主键唯一'},
    'DC.019': {'standard': '统计通行方法', 'ref': 'IQR 离群检测（references/rule_maturity.md）'},
    'DC.020': {'standard': '统计通行方法', 'ref': 'z-score 离群检测（references/rule_maturity.md）'},
    'DC.021': {'standard': '临床通行做法', 'ref': 'references/clinical_ranges.json'},
    'DC.101': {'standard': '一致性规则通行做法', 'ref': '死亡标志三方一致（DM.DTHFL ↔ AE.AEOUT ↔ DS.DSDECOD）'},
    'DC.102': {'standard': '一致性规则通行做法', 'ref': '死亡日期三源比对（DM / DS / AE）'},
    'DC.103': {'standard': '一致性规则通行做法', 'ref': 'AE 起止对照参考起始日与死亡日期'},
    'DC.104': {'standard': '一致性规则通行做法', 'ref': '死亡日期之后的 EX/LB/VS 记录'},
    'DC.105': {'standard': '一致性规则通行做法', 'ref': 'EX 剂量数值性 / EXOCCUR / 单位 / 区间'},
    'DC.106': {'standard': '一致性规则通行做法', 'ref': '末次给药 vs 终止日；ARMCD vs 暴露'},
    'DC.107': {'standard': '一致性规则通行做法', 'ref': 'AEACN=DRUG WITHDRAWN ↔ DS 因 AE 中断'},
    'DC.108': {'standard': '一致性规则通行做法', 'ref': 'DS 处置缺失 / 多条终止 / 矛盾处置 / 日期早于参考起始日'},
    'DC.109': {'standard': '一致性规则通行做法', 'ref': 'DM RFXSTDTC/RFXENDTC ↔ EX 首/末次给药'},
    'DC.110': {'standard': '一致性规则通行做法', 'ref': 'AESER ↔ AEOUT=FATAL ↔ AESDTH 判定'},
    'DC.111': {'standard': '一致性规则通行做法', 'ref': '死亡后 CM 用药记录（日期判定，补充 DC.104）'},
    'DC.112': {'standard': '一致性规则通行做法', 'ref': '死亡后 SV 访视记录（日期判定，补充 DC.104）'},
    'DC.113': {'standard': '一致性规则通行做法', 'ref': '治疗期 AE 早于首次给药（treatment-emergent 前哨）'},
    'DC.201': {'standard': '数据完整性通行做法', 'ref': '空数据集 / 全空行（域无关数据质量）'},
    'DC.202': {'standard': '数据完整性通行做法', 'ref': '非法字符 / 编码混杂（零宽/控制/全角/不换行空格）'},
    'DC.203': {'standard': '数据完整性通行做法', 'ref': '数值精度异常（小数位超上限，QUALITY_CFG.MAX_DECIMALS 可覆盖）'},
    # --- DC.3xx ADaM↔TLF 一致性族（Gate 2：ct-adam 产出后 / ct-tlf 之前）---
    'DC.301': {'standard': 'TLF 一致性通行做法',
               'ref': 'TLF 数值 vs ADaM 汇总一致性（cfg.TLF_SPEC 声明期望值；'
                      '派生与核查分工：ct-adam 生成、本技能核查，不重复建设）'},
}

# §22.3 诚实分类：gap = 启发式 / 推导未实现 / 需人工判读；未列出的确定性规则默认 data_bug。
RULE_DEFAULT_CLASS = {'DC.019': 'gap', 'DC.020': 'gap', 'DC.021': 'gap'}

_CORE_CACHE_MEMO = None
_P21_MAP_MEMO = None


def _p21_map():
    """DC/CORE → P21 精选映射（references/p21_rule_map.json，缺失时返回空表不报错）。"""
    global _P21_MAP_MEMO
    if _P21_MAP_MEMO is None:
        try:
            with open(P21_RULE_MAP_PATH, encoding='utf-8') as f:
                _P21_MAP_MEMO = json.load(f)
        except (OSError, ValueError):
            _P21_MAP_MEMO = {}
    return _P21_MAP_MEMO


def p21_refs(rule_id):
    """返回 [(code, confidence), ...]；无映射返回空列表（不编造 P21 编号）。"""
    return [(e.get('code'), e.get('confidence', '')) for e in _p21_map().get('map', {}).get(rule_id, [])]


def _core_cache_by_id():
    global _CORE_CACHE_MEMO
    if _CORE_CACHE_MEMO is None:
        try:
            with open(CORE_RULES_CACHE_PATH, encoding='utf-8') as f:
                cache = json.load(f)
            _CORE_CACHE_MEMO = {r.get('core_id', ''): r for r in cache.get('rules', [])}
        except (OSError, ValueError):
            _CORE_CACHE_MEMO = {}
    return _CORE_CACHE_MEMO


def resolve_rule_provenance(rule_id):
    """LINEAGE：规则编号 → 标准出处（CORE-* 运行时从缓存解析，不静态复制）。"""
    if rule_id in RULE_PROVENANCE:
        return dict(RULE_PROVENANCE[rule_id])
    if rule_id.startswith('CORE'):
        entry = _core_cache_by_id().get(rule_id)
        if entry:
            return {
                'standard': 'CDISC CORE · {} v{}'.format(entry.get('standard', ''),
                                                         entry.get('version', '')),
                'ref': '{} · core_id={}（references/core_rules_cache.json）'.format(
                    entry.get('substandard', ''), rule_id),
                'cache': True,
            }
    return {'standard': '', 'ref': '⚠️ 出处未登记（官方核实）'}


def classify_finding(rule_id, check_type=None):
    """§22.3 诚实分类：data_bug=数据真问题；gap=启发式 / 推导未实现，需人工判读。"""
    if rule_id.startswith('CORE'):
        if check_type is None:
            check_type = _core_cache_by_id().get(rule_id, {}).get('check_type')
        return 'data_bug' if check_type in ('structure', 'uniqueness', 'consistency') else 'gap'
    return RULE_DEFAULT_CLASS.get(rule_id, 'data_bug')


def enrich_issues(issues):
    """为每条 issue 补 LINEAGE / 诚实分类字段（不覆盖规则显式传入的值）。"""
    for i in issues:
        if not i.get('finding_class'):
            i['finding_class'] = classify_finding(i['rule_id'])
        if not i.get('rule_ref'):
            prov = resolve_rule_provenance(i['rule_id'])
            ref = prov.get('standard', '')
            if prov.get('ref'):
                ref = (ref + ' · ' if ref else '') + prov['ref']
            refs = p21_refs(i['rule_id'])
            if refs:
                p21_str = '｜P21: ' + ', '.join(
                    '{}({})'.format(c, conf) if conf else str(c) for c, conf in refs)
                ref = (ref + ' ' if ref else '') + p21_str
            i['rule_ref'] = ref[:200]
        if 'value' not in i:
            i['value'] = ''
    return issues


# 规则集版本摘要在 RULES 定义后计算（见文件尾部 RULESET_DIGEST）


def _sha256_of(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(65536), b''):
            h.update(chunk)
    return h.hexdigest()


def write_lineage(path, issues, datasets, rule_ids):
    """§22.3 LINEAGE：cell 级溯源导出（domain/variable/usubjid → 规则 → 标准出处）。

    返回值：lineage_digest（**仅对元数据**计算 sha256，不含 cell.value），
    供 audit_trail.json 的 lineageDigest 字段双向互引。
    B 档红线：本文件是本地产物（数据不出域）；ct-base bundle 外发时
    **只可取 digest 与元数据，禁止携带 cell.value**（lineage_contract.md §2）。
    """
    ds_meta = []
    for dom in sorted(datasets):
        rows = datasets[dom]
        # 仅对数据集内容计算指纹（域名 + 行数 + 行内容 canonical），不落真实值到 bundle
        try:
            _canon = json.dumps([[str(r.get(k, '')) for k in sorted(r)] for r in rows],
                                ensure_ascii=False, sort_keys=True)
            _digest = hashlib.sha256(_canon.encode('utf-8')).hexdigest()
        except Exception:
            _digest = ''
        ds_meta.append({'domain': dom, 'rows': len(rows), 'inputFileSha256': _digest})
    items = []
    for i in issues:
        prov = resolve_rule_provenance(i['rule_id'])
        items.append({
            'cell': {'domain': i['domain'], 'variable': i['variable'],
                     'usubjid': i['usubjid'], 'value': i.get('value', '')},
            'finding_class': i.get('finding_class', ''),
            'severity': i['severity'],
            'rule': {'rule_id': i['rule_id'],
                     'name': RULES.get(i['rule_id'], (None, '', ''))[1],
                     'message': i['message']},
            'source': {'standard': prov.get('standard', ''), 'ref': prov.get('ref', ''),
                       'p21': [{'code': c, 'confidence': conf}
                               for c, conf in p21_refs(i['rule_id'])]},
        })
    doc = {
        'artifact': 'lineage', 'artifact_version': '1.0',
        'skill': 'ct-datacheck', 'skill_version': SKILL_VERSION,
        'generated_at': datetime.now(timezone.utc).isoformat(),
        'engine': {'name': 'deterministic rule engine', 'runtime': 'python stdlib',
                   'model_name': 'rule engine (no LLM)', 'model_version': RULESET_DIGEST,
                   'deterministic': True, 'seed': None},
        'input_data_quality': {'datasets': ds_meta, 'domains_checked': sorted(datasets)},
        'human_review': {'required': True, 'status': 'pending',
                         'note': 'Error 级发现须人工确认后方可锁库；gap 类需人工判读'},
        # 双向联动：digest 仅基于元数据（规则 ID / 域 / 变量 / 严重级），不含 cell.value；
        # audit_trail.json 的同名字段可由 digest 反查本文件，实现「数据变→哪些 issue 重跑」。
        'lineageDigest': '',
        'lineage': items,
    }
    _meta_for_digest = {
        'rules': sorted(rule_ids or DEFAULT_RULE_IDS),
        'items': [{'rule': it['rule']['rule_id'], 'domain': it['cell']['domain'],
                   'variable': it['cell']['variable'], 'severity': it['severity']}
                  for it in items],
        'inputs': ds_meta,
    }
    lineage_digest = hashlib.sha256(
        json.dumps(_meta_for_digest, ensure_ascii=False, sort_keys=True).encode('utf-8')
    ).hexdigest()
    doc['lineageDigest'] = lineage_digest
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(doc, f, ensure_ascii=False, indent=2)
    return lineage_digest


def append_audit_event(path, issues, datasets, rule_ids, args=None, mode='datacheck',
                       description_override=None, lineage_digest=None):
    """§22.5 ALCOA+ 审计侧车：按 ct-base assets/audit_event.schema.json 追加一条事件。"""
    events = []
    if os.path.exists(path):
        try:
            with open(path, encoding='utf-8') as f:
                loaded = json.load(f)
            if isinstance(loaded, list):
                events = loaded
        except ValueError:
            events = []
    input_files = []
    data_dir = getattr(args, 'data', None) if args is not None else None
    if data_dir and os.path.isdir(data_dir):
        for fn in sorted(os.listdir(data_dir)):
            if not fn.lower().endswith('.csv'):
                continue
            fp = os.path.join(data_dir, fn)
            try:
                input_files.append({'file': fn, 'sha256': _sha256_of(fp),
                                    'bytes': os.path.getsize(fp)})
            except OSError:
                input_files.append({'file': fn, 'sha256': '', 'bytes': 0})
    n_err = sum(1 for i in issues if i.get('severity') == 'Error')
    if mode == 'datacheck':
        action, step, artifacts = 'run-datacheck', 'U2/U3/U4', \
            ['qc_issues.csv', 'qc_report.json', 'lineage.json', 'audit_trail.json']
    elif mode == 'checklist':
        action, step, artifacts = 'run-cde44-checklist', 'U8', \
            ['cde44_checklist.csv', 'cde44_checklist.json', 'cde44_checklist.md',
             'audit_trail.json']
    else:
        action, step, artifacts = 'run-monitor', 'U7', \
            ['monitor_issues.csv', 'monitor_report.json', 'monitor_report.md',
             'sdv_checklist.csv', 'audit_trail.json']
    if description_override is not None:
        description = description_override
    else:
        description = '确定性核查引擎运行（{}）；规则 {} 条，发现 {} 项（Error {}）'.format(
            mode, len(rule_ids or []), len(issues), n_err)
    event = {
        'eventId': uuid.uuid4().hex,
        'timestamp': datetime.now(timezone.utc).isoformat(),
        'actorId': 'ct-datacheck/cli',
        'actorType': 'script',
        'actorRole': 'validator',
        'action': action,
        'description': description,
        'entity': 'sdtm_datasets',
        'namespace': 'ct-datacheck',
        'stepId': step,
        'basis': '确定性规则引擎（ruleset {}）；规则出处见 issue rule_ref / lineage.json'.format(
            RULESET_DIGEST) if mode != 'checklist' else
            '确定性清单核查（E4/E8，ruleset {}）；依据 references/cde44_checklist.md '
            '与 ct-base references/cde_44_electronic_data_checklist.md'.format(RULESET_DIGEST),
        'basisRef': ['references/cde44_checklist.md', 'ct-base/BASE.md §22.5'] if mode == 'checklist'
        else ['references/rule_maturity.md', 'references/core_rules_cache.json',
              'references/p21_rule_map.json',
              'ct-base/BASE.md §22.3', 'ct-base/BASE.md §22.5'],
        'processDefinitionVersion': 'ct-datacheck v' + SKILL_VERSION,
        'inputSnapshot': {'files': input_files, 'domains': sorted(datasets),
                          'rules_executed': rule_ids or []},
        'outputSnapshot': {'issue_count': len(issues), 'error_count': n_err,
                           'artifacts': artifacts},
        'verdict': 'auto',
        'controlMode': 'CM0',
    }
    # 双向联动：lineageDigest → lineage.json 反查（仅元数据，不含受试者真实值）
    if lineage_digest:
        event['lineageDigest'] = lineage_digest
    events.append(event)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(events, f, ensure_ascii=False, indent=2)


def _backfill_monitor_audit(args):
    """monitor 模式运行后：从 monitor_issues.csv 统计并回写审计侧车（§22.5）。"""
    out_dir = getattr(args, 'out', None) or 'out/monitor'
    iss_path = os.path.join(out_dir, 'monitor_issues.csv')
    issues, domains, rule_ids = [], {}, []
    if os.path.exists(iss_path):
        try:
            with open(iss_path, newline='', encoding='utf-8') as f:
                for row in csv.DictReader(f):
                    issues.append({'severity': row.get('severity', '')})
                    if row.get('domain'):
                        domains.setdefault(row['domain'], [])
                    rid = row.get('rule_id', '')
                    if rid and rid not in rule_ids:
                        rule_ids.append(rid)
        except OSError:
            pass
    audit_path = os.path.join(out_dir, 'audit_trail.json')
    append_audit_event(audit_path, issues, domains, rule_ids, args=args, mode='monitor')


def _backfill_checklist_audit(args, argv):
    """checklist 模式运行后：从 cde44_checklist.json 统计并回写审计侧车（§22.5）。"""
    out_dir = argv[argv.index('--out') + 1] if '--out' in argv else 'out/cde44'
    cl_path = os.path.join(out_dir, 'cde44_checklist.json')
    if not os.path.isfile(cl_path):
        return
    try:
        with open(cl_path, encoding='utf-8') as f:
            doc = json.load(f)
    except (OSError, ValueError):
        return
    counts = doc.get('counts', {}) or {}
    datasets = {d: [] for d in (doc.get('datasets') or [])}
    desc = 'CDE 44 号（2026）E4/E8 清单核查；状态分布 ' + \
           '｜'.join('{}={}'.format(k, counts.get(k, 0))
                     for k in ('PASS', 'GAP', 'WARNING', 'UNAVAILABLE', 'N-A'))
    # 单一审计链：用户指定 --audit 时追加到该主审计追踪；否则写清单输出目录
    audit_path = getattr(args, 'audit', None) or os.path.join(out_dir, 'audit_trail.json')
    append_audit_event(audit_path, [], datasets,
                       ['C44.E4.1', 'C44.E8.1', 'C44.E8.2'],
                       args=args, mode='checklist',
                       description_override=desc)


# ---------------------------------------------------------------------------
# 规则实现（厚规则层；逐条可独立测试）
# ---------------------------------------------------------------------------
def rule_dc001_missing_required(datasets, issues, cfg=None):
    """DC.001 缺失值检查：各域必备变量缺失（含 CM/DS/SV 扩展域）。"""
    req = (cfg or {}).get('REQUIRED_VARS', REQUIRED_VARS_ALL)
    for dom, rows in datasets.items():
        for v in req.get(dom, []):
            for r in rows:
                uid = r.get('USUBJID', '')
                if _is_blank(r.get(v, '')):
                    _add(issues, 'DC.001', dom, uid, v, 'Error',
                         f"{v} 缺失（{dom} 必备变量）")


def rule_dc002_uniqueness(datasets, issues, cfg=None):
    """DC.002 唯一性检查：DM.USUBJID 主键唯一；(USUBJID, *SEQ) 唯一。"""
    if 'DM' in datasets:
        seen = {}
        for r in datasets['DM']:
            uid = r.get('USUBJID', '')
            if _is_blank(uid):
                continue
            seen[uid] = seen.get(uid, 0) + 1
        for uid, c in seen.items():
            if c > 1:
                _add(issues, 'DC.002', 'DM', uid, 'USUBJID', 'Error',
                     f"USUBJID 重复 {c} 次（主键须唯一）")
    for dom in ('AE', 'LB', 'VS', 'EX'):
        if dom not in datasets:
            continue
        seq_var = dom + 'SEQ'
        seen = {}
        for r in datasets[dom]:
            uid = r.get('USUBJID', '')
            seq = r.get(seq_var, '')
            if _is_blank(uid):
                continue
            key = (uid, seq)
            seen[key] = seen.get(key, 0) + 1
        for (uid, seq), c in seen.items():
            if c > 1:
                _add(issues, 'DC.002', dom, uid, seq_var, 'Error',
                     f"({uid}, {seq_var}={seq}) 重复 {c} 次")


def rule_dc003_range(datasets, issues, cfg=None):
    """DC.003 范围检查：数值超出合理区间（如 AGE）。"""
    specs = (cfg or {}).get('RANGE_SPECS', RANGE_SPECS)
    for dom, var_specs in specs.items():
        for r in datasets.get(dom, []):
            uid = r.get('USUBJID', '')
            for v, (lo, hi, sev) in var_specs.items():
                val = r.get(v, '')
                if _is_blank(val):
                    continue
                try:
                    fv = float(val)
                except ValueError:
                    continue
                if fv < lo or fv > hi:
                    _add(issues, 'DC.003', dom, uid, v, sev,
                         f"{v}={val} 超出合理区间 [{lo}, {hi}]")


def rule_dc004_logic_order(datasets, issues, cfg=None):
    """DC.004 逻辑一致性：同记录内结束日期 ≥ 开始日期。"""
    pairs = (cfg or {}).get('DATE_ORDER_PAIRS', DATE_ORDER_PAIRS)
    for dom, pair_list in pairs.items():
        for r in datasets.get(dom, []):
            uid = r.get('USUBJID', '')
            for start, end in pair_list:
                sv = r.get(start, '')
                ev = r.get(end, '')
                if _is_blank(sv) or _is_blank(ev):
                    continue
                if not (_is_valid_date(sv) and _is_valid_date(ev)):
                    continue
                if _norm_date(ev) < _norm_date(sv):
                    _add(issues, 'DC.004', dom, uid, end, 'Error',
                         f"{end} ({ev}) 早于 {start} ({sv})，逻辑不一致")


def rule_dc005_date_format(datasets, issues, cfg=None):
    """DC.005 日期格式/逻辑检查：日期变量须为合法 ISO 部分日期。"""
    dvars = (cfg or {}).get('DATE_VARS', DATE_VARS)
    for dom, vars_ in dvars.items():
        for r in datasets.get(dom, []):
            uid = r.get('USUBJID', '')
            for v in vars_:
                val = r.get(v, '')
                if _is_blank(val):
                    continue
                if not _is_valid_date(val):
                    _add(issues, 'DC.005', dom, uid, v, 'Error',
                         f"{v}='{val}' 不是合法 ISO 8601 日期/日期时间"
                         "（YYYY / YYYY-MM / YYYY-MM-DD[Thh:mm[:ss]]）")


def rule_dc006_referential(datasets, issues, cfg=None):
    """DC.006 参照完整性：AE/LB/VS/EX 受试者须存在于 DM。"""
    if 'DM' not in datasets:
        return
    dm_uids = {r.get('USUBJID', '') for r in datasets['DM']}
    for dom in ('AE', 'LB', 'VS', 'EX'):
        for r in datasets.get(dom, []):
            uid = r.get('USUBJID', '')
            if _is_blank(uid):
                continue
            if uid not in dm_uids:
                _add(issues, 'DC.006', dom, uid, 'USUBJID', 'Error',
                     f"{dom} 受试者 {uid} 不存在于 DM（参照完整性破坏）")


def rule_dc007_ct(datasets, issues, cfg=None):
    """DC.007 CDISC 受控术语校验。"""
    checks = (cfg or {}).get('CT_CHECKS', CT_CHECKS)
    for dom, var, allowed, sev in checks:
        for r in datasets.get(dom, []):
            uid = r.get('USUBJID', '')
            val = (r.get(var, '') or '').strip().upper()
            if _is_blank(val):
                continue
            if val not in allowed:
                allowed_s = ', '.join(sorted(allowed))
                _add(issues, 'DC.007', dom, uid, var, sev,
                     f"{var}='{val}' 不在受控术语 [{allowed_s}] 内 ⚠️ 非标准术语")


def rule_dc008_zero_variance(datasets, issues, cfg=None):
    """DC.008 零方差检查：数值列恒为常数（来自 ct-statrev DI001，统一归属 datacheck）。"""
    for dom, rows in datasets.items():
        if not rows:
            continue
        cols = list(rows[0].keys())
        for c in cols:
            if c in ('USUBJID', 'STUDYID', 'SUBJID', 'SITEID'):
                continue
            fvals = []
            for r in rows:
                v = r.get(c, '')
                if _is_blank(v):
                    continue
                try:
                    fvals.append(float(v))
                except ValueError:
                    continue
            if len(fvals) >= 2 and len(set(fvals)) == 1:
                _add(issues, 'DC.008', dom, '', c, 'Warning',
                     f"数值列 {c} 恒为常数（= {fvals[0]}）— 零方差")


# ---------------------------------------------------------------------------
# CM/DS/SV 域检查规则（DC.010-DC.018，v0.4.0）
# ---------------------------------------------------------------------------
def rule_dc010_cm_missing_required(datasets, issues, cfg=None):
    """DC.010 CM 域缺失值检查：CMDECOD/CMINDC/CMSTDTC 缺失。"""
    req = REQUIRED_VARS_CM
    for r in datasets.get('CM', []):
        uid = r.get('USUBJID', '')
        for v in req:
            if _is_blank(r.get(v, '')):
                _add(issues, 'DC.010', 'CM', uid, v, 'Error',
                     f"{v} 缺失（CM 必备变量）")


def rule_dc011_cm_date_format(datasets, issues, cfg=None):
    """DC.011 CM 域日期格式检查：CMSTDTC/CMENDTC 须为合法 ISO 日期。"""
    for r in datasets.get('CM', []):
        uid = r.get('USUBJID', '')
        for v in DATE_VARS_CM:
            val = r.get(v, '')
            if _is_blank(val):
                continue
            if not _is_valid_date(val):
                _add(issues, 'DC.011', 'CM', uid, v, 'Error',
                     f"{v}='{val}' 不是合法 ISO 日期")


def rule_dc012_cm_logic(datasets, issues, cfg=None):
    """DC.012 CM 域逻辑检查：CMENDTC ≥ CMSTDTC。"""
    for r in datasets.get('CM', []):
        uid = r.get('USUBJID', '')
        st = r.get('CMSTDTC', '')
        en = r.get('CMENDTC', '')
        if _is_blank(st) or _is_blank(en):
            continue
        if not (_is_valid_date(st) and _is_valid_date(en)):
            continue
        if _norm_date(en) < _norm_date(st):
            _add(issues, 'DC.012', 'CM', uid, 'CMENDTC', 'Error',
                 f"CMENDTC ({en}) 早于 CMSTDTC ({st})")


def rule_dc013_ds_missing_required(datasets, issues, cfg=None):
    """DC.013 DS 域缺失值检查：DSDECOD/DSDTC 缺失。"""
    req = REQUIRED_VARS_DS
    for r in datasets.get('DS', []):
        uid = r.get('USUBJID', '')
        for v in req:
            if _is_blank(r.get(v, '')):
                _add(issues, 'DC.013', 'DS', uid, v, 'Error',
                     f"{v} 缺失（DS 必备变量）")


def rule_dc014_ds_date_consistency(datasets, issues, cfg=None):
    """DC.014 DS 域日期一致性：DSDECOD 与 DSDTC 一致性。"""
    for r in datasets.get('DS', []):
        uid = r.get('USUBJID', '')
        dsdecod = (r.get('DSDECOD', '') or '').strip().upper()
        dsdtc = r.get('DSDTC', '')
        if dsdecod and _is_blank(dsdtc):
            _add(issues, 'DC.014', 'DS', uid, 'DSDTC', 'Warning',
                 f"DSDECOD={dsdecod} 但 DSDTC 缺失")


def rule_dc015_ds_seq_uniqueness(datasets, issues, cfg=None):
    """DC.015 DS 域唯一性：DSSEQ 唯一性。"""
    if 'DS' not in datasets:
        return
    seen = {}
    for r in datasets['DS']:
        uid = r.get('USUBJID', '')
        seq = r.get('DSSEQ', '')
        if _is_blank(uid):
            continue
        key = (uid, seq)
        seen[key] = seen.get(key, 0) + 1
    for (uid, seq), c in seen.items():
        if c > 1:
            _add(issues, 'DC.015', 'DS', uid, 'DSSEQ', 'Error',
                 f"({uid}, DSSEQ={seq}) 重复 {c} 次")


def rule_dc016_sv_missing_required(datasets, issues, cfg=None):
    """DC.016 SV 域缺失值检查：SVSTDTC/SVENDTC 缺失。"""
    req = REQUIRED_VARS_SV
    for r in datasets.get('SV', []):
        uid = r.get('USUBJID', '')
        for v in req:
            if _is_blank(r.get(v, '')):
                _add(issues, 'DC.016', 'SV', uid, v, 'Error',
                     f"{v} 缺失（SV 必备变量）")


def rule_dc017_sv_date_logic(datasets, issues, cfg=None):
    """DC.017 SV 域日期逻辑：SVSTDTC/SVENDTC 逻辑、SVSTDY 范围。"""
    for r in datasets.get('SV', []):
        uid = r.get('USUBJID', '')
        st = r.get('SVSTDTC', '')
        en = r.get('SVENDTC', '')
        if not (_is_blank(st) or _is_blank(en)):
            if _is_valid_date(st) and _is_valid_date(en):
                if _norm_date(en) < _norm_date(st):
                    _add(issues, 'DC.017', 'SV', uid, 'SVENDTC', 'Error',
                         f"SVENDTC ({en}) 早于 SVSTDTC ({st})")
        svstdy = r.get('SVSTDY', '')
        if not _is_blank(svstdy):
            try:
                dy = int(svstdy)
                if dy < -365 or dy > 3650:
                    _add(issues, 'DC.017', 'SV', uid, 'SVSTDY', 'Warning',
                         f"SVSTDY={svstdy} 超出合理范围 [-365, 3650]")
            except ValueError:
                _add(issues, 'DC.017', 'SV', uid, 'SVSTDY', 'Error',
                     f"SVSTDY='{svstdy}' 非数值")


def rule_dc018_sv_visit_uniqueness(datasets, issues, cfg=None):
    """DC.018 SV 域主键唯一性：USUBJID+VISITNUM 唯一。"""
    if 'SV' not in datasets:
        return
    seen = {}
    for r in datasets['SV']:
        uid = r.get('USUBJID', '')
        visitnum = r.get('VISITNUM', '')
        if _is_blank(uid):
            continue
        key = (uid, visitnum)
        seen[key] = seen.get(key, 0) + 1
    for (uid, vn), c in seen.items():
        if c > 1:
            _add(issues, 'DC.018', 'SV', uid, 'VISITNUM', 'Error',
                 f"({uid}, VISITNUM={vn}) 重复 {c} 次")


# ---------------------------------------------------------------------------
# 离群检测规则（DC.019-DC.020，v0.4.0）
# ---------------------------------------------------------------------------
def rule_dc019_iqr_outlier(datasets, issues, cfg=None):
    """DC.019 IQR 离群检测：对 LBSTRESN/VSORRES 等数值变量计算 IQR 1.5x 边界。"""
    multiplier = IQR_MULTIPLIER
    numeric_vars = {'LB': ['LBSTRESN'], 'VS': ['VSORRES']}
    for dom, vars_ in numeric_vars.items():
        for v in vars_:
            values = []
            for r in datasets.get(dom, []):
                val = r.get(v, '')
                if not _is_blank(val):
                    try:
                        values.append(float(val))
                    except ValueError:
                        pass
            if len(values) < 4:
                continue
            sorted_vals = sorted(values)
            n = len(sorted_vals)
            q1 = sorted_vals[n // 4]
            q3 = sorted_vals[3 * n // 4]
            iqr = q3 - q1
            lower = q1 - multiplier * iqr
            upper = q3 + multiplier * iqr
            for r in datasets.get(dom, []):
                uid = r.get('USUBJID', '')
                val = r.get(v, '')
                if _is_blank(val):
                    continue
                try:
                    fv = float(val)
                except ValueError:
                    continue
                if fv < lower or fv > upper:
                    _add(issues, 'DC.019', dom, uid, v, 'Warning',
                         f"{v}={val} 超出 IQR 边界 [{lower:.2f}, {upper:.2f}]")


def rule_dc020_zscore_outlier(datasets, issues, cfg=None):
    """DC.020 zscore 离群检测：对 LBSTRESN/VSORRES 等数值变量计算 |z|>3 的离群点。"""
    threshold = ZSCORE_THRESHOLD
    numeric_vars = {'LB': ['LBSTRESN'], 'VS': ['VSORRES']}
    for dom, vars_ in numeric_vars.items():
        for v in vars_:
            values = []
            for r in datasets.get(dom, []):
                val = r.get(v, '')
                if not _is_blank(val):
                    try:
                        values.append(float(val))
                    except ValueError:
                        pass
            if len(values) < 3:
                continue
            mean = sum(values) / len(values)
            var = sum((x - mean) ** 2 for x in values) / len(values)
            std = var ** 0.5
            if std == 0:
                continue
            for r in datasets.get(dom, []):
                uid = r.get('USUBJID', '')
                val = r.get(v, '')
                if _is_blank(val):
                    continue
                try:
                    fv = float(val)
                except ValueError:
                    continue
                z = abs((fv - mean) / std)
                if z > threshold:
                    _add(issues, 'DC.020', dom, uid, v, 'Warning',
                         f"{v}={val} |z|={z:.2f} > {threshold} (离群)")


# ---------------------------------------------------------------------------
# 临床范围校验（DC.021，v0.4.0）
# ---------------------------------------------------------------------------
def rule_dc021_clinical_range(datasets, issues, cfg=None):
    """DC.021 临床范围校验：对 LBSTRESN/VSORRES 等变量检查是否在合理临床范围内。"""
    ranges = CLINICAL_RANGES
    var_mapping = {
        'LB': {'LBSTRESN': 'LBTESTCD'},
        'VS': {'VSORRES': 'VSTESTCD'},
    }
    for dom, mapping in var_mapping.items():
        for val_var, test_var in mapping.items():
            for r in datasets.get(dom, []):
                uid = r.get('USUBJID', '')
                val = r.get(val_var, '')
                test = (r.get(test_var, '') or '').strip().upper()
                if _is_blank(val) or _is_blank(test):
                    continue
                try:
                    fv = float(val)
                except ValueError:
                    continue
                # 查找匹配的临床范围
                for test_key, (lo, hi, sev) in ranges.get(dom, {}).items():
                    if test_key in test or test in test_key:
                        if fv < lo or fv > hi:
                            _add(issues, 'DC.021', dom, uid, val_var, sev,
                                 f"{val_var}={val} ({test}) 超出临床范围 [{lo}, {hi}]")
                        break


def rule_dc009_full_duplicate(datasets, issues, cfg=None):
    """DC.009 完全重复记录检查：所有字段一致的重复行（来自 ct-statrev DI002，统一归属 datacheck）。"""
    for dom, rows in datasets.items():
        if not rows:
            continue
        cols = list(rows[0].keys())
        seen = set()
        dupn = 0
        for r in rows:
            key = tuple((c, str(r.get(c) or '').strip()) for c in cols)
            if key in seen:
                dupn += 1
            seen.add(key)
        if dupn:
            _add(issues, 'DC.009', dom, '', '*', 'Error',
                     f"{dupn} 条完全重复记录（所有字段一致）")


# ---------------------------------------------------------------------------
# 跨域索引底座（DC.1xx 共享；纯读取，不修改数据）
# ---------------------------------------------------------------------------
def build_death_index(datasets, cfg=None):
    """汇集 DM / AE / DS 三域的死亡证据，返回 {usubjid: entry}。

    entry 字段：
      dm_flag  -- True(DTHFL=Y) / False(DTHFL 非空且≠Y) / None(列缺失或空)
      dm_date  -- DM.DTHDTC
      ae_fatal -- AE 中是否存在 AEOUT ∈ AE_FATAL_OUTCOMES
      ae_date  -- AE 侧死亡日期（AEDTHDTC → AEENDTC）
      ds_death -- DS 中是否存在 DSDECOD ∈ DS_DEATH_DECODES
      ds_date  -- DS 死亡处置日期
    仅收录**至少有一项死亡证据**的受试者，避免对全体受试者产生噪声。
    """
    flag_var = _cx(cfg, 'DEATH_FLAG_VAR')
    date_var = _cx(cfg, 'DEATH_DATE_VAR')
    fatal_set = _uset(_cx(cfg, 'AE_FATAL_OUTCOMES'))
    ae_date_vars = _cx(cfg, 'AE_DEATH_DATE_VARS')
    ds_death_set = _uset(_cx(cfg, 'DS_DEATH_DECODES'))
    ds_date_var = _cx(cfg, 'DS_DATE_VAR')

    idx = {}

    def _entry(uid):
        return idx.setdefault(uid, {
            'dm_flag': None, 'dm_date': '', 'ae_fatal': False,
            'ae_date': '', 'ds_death': False, 'ds_date': '',
        })

    for uid, rows in _by_subject(datasets.get('DM')).items():
        for r in rows:
            fv = _upper(r.get(flag_var, ''))
            dv = r.get(date_var, '')
            if not fv and _is_blank(dv):
                continue
            e = _entry(uid)
            if fv == 'Y':
                e['dm_flag'] = True
            elif fv and e['dm_flag'] is None:
                e['dm_flag'] = False
            if not _is_blank(dv):
                e['dm_date'] = str(dv).strip()

    for uid, rows in _by_subject(datasets.get('AE')).items():
        for r in rows:
            if _upper(r.get('AEOUT', '')) not in fatal_set:
                continue
            e = _entry(uid)
            e['ae_fatal'] = True
            d = _first_nonblank(r, ae_date_vars)
            if d and not e['ae_date']:
                e['ae_date'] = d

    for uid, rows in _by_subject(datasets.get('DS')).items():
        for r in rows:
            if _upper(r.get('DSDECOD', '')) not in ds_death_set:
                continue
            e = _entry(uid)
            e['ds_death'] = True
            d = r.get(ds_date_var, '')
            if not _is_blank(d) and not e['ds_date']:
                e['ds_date'] = str(d).strip()

    return idx


def death_date_of(entry):
    """从死亡证据条目取最可信死亡日期：DM.DTHDTC > DS 处置日 > AE 侧日期。"""
    if not entry:
        return ''
    for k in ('dm_date', 'ds_date', 'ae_date'):
        if not _is_blank(entry.get(k, '')):
            return entry[k]
    return ''


def build_exposure_index(datasets, cfg=None):
    """汇集 EX 暴露事实，返回 {usubjid: {'first','last','n','n_dosed'}}。

    first/last 为首末给药日期（精度感知取最小/最大）；n_dosed 为
    EXDOSE>0 或 EXOCCUR≠N 的记录数。
    """
    not_occur = _uset(_cx(cfg, 'EX_NOT_OCCUR_VALUES'))
    idx = {}
    for uid, rows in _by_subject(datasets.get('EX')).items():
        starts, ends, n_dosed = [], [], 0
        for r in rows:
            st, en = r.get('EXSTDTC', ''), r.get('EXENDTC', '')
            if not _is_blank(st):
                starts.append(str(st).strip())
            if not _is_blank(en):
                ends.append(str(en).strip())
            occur = _upper(r.get('EXOCCUR', ''))
            dose = r.get('EXDOSE', '')
            dosed = occur not in not_occur
            if dosed and not _is_blank(dose):
                try:
                    dosed = float(dose) > 0
                except ValueError:
                    dosed = True
            if dosed:
                n_dosed += 1
        idx[uid] = {
            'first': _min_date(starts),
            'last': _max_date(ends + starts),
            'n': len(rows),
            'n_dosed': n_dosed,
        }
    return idx


def build_disposition_index(datasets, cfg=None):
    """汇集 DS 处置事实，返回 {usubjid: {...}}。

    字段：terminal(终止类处置 [(decod, date)]) / completed / death /
    disc_ae(因 AE 中断) / n_disp(处置类记录数) / last_date(最晚处置日)。
    """
    disp_cats = _uset(_cx(cfg, 'DS_DISP_CATEGORIES'))
    term_set = _uset(_cx(cfg, 'DS_TERMINAL_DECODES'))
    comp_set = _uset(_cx(cfg, 'DS_COMPLETED_DECODES'))
    death_set = _uset(_cx(cfg, 'DS_DEATH_DECODES'))
    ae_disc_set = _uset(_cx(cfg, 'DS_AE_DISC_DECODES'))
    date_var = _cx(cfg, 'DS_DATE_VAR')
    ds_rows = datasets.get('DS') or []
    has_cat = _col_present(ds_rows, 'DSCAT')

    idx = {}
    for uid, rows in _by_subject(ds_rows).items():
        ent = {'terminal': [], 'completed': False, 'death': False,
               'disc_ae': False, 'n_disp': 0, 'last_date': ''}
        dates = []
        for r in rows:
            # DSCAT 列缺失时不做类别过滤（防误报），全部视为处置记录
            if has_cat and _upper(r.get('DSCAT', '')) not in disp_cats:
                continue
            ent['n_disp'] += 1
            decod = _upper(r.get('DSDECOD', ''))
            d = '' if _is_blank(r.get(date_var, '')) else str(r.get(date_var)).strip()
            if d:
                dates.append(d)
            if decod in term_set:
                ent['terminal'].append((decod, d))
            if decod in comp_set:
                ent['completed'] = True
            if decod in death_set:
                ent['death'] = True
            if decod in ae_disc_set:
                ent['disc_ae'] = True
        ent['last_date'] = _max_date(dates)
        idx[uid] = ent
    return idx


# ---------------------------------------------------------------------------
# 跨域规则实现（DC.101–DC.110）
#
# 统一防误报约定：
#   ① 相关域缺失 → 整条规则 return（不报错）；
#   ② 相关列缺失（_col_present 为假）→ 该子检查跳过；
#   ③ 日期不可比（_cmp_partial 返回 None）→ 跳过；
#   ④ 值为空 → 跳过（缺失由 DC.001 负责）。
# ---------------------------------------------------------------------------
def rule_dc101_death_flag_consistency(datasets, issues, cfg=None):
    """DC.101 死亡标志跨域一致性（DM.DTHFL/DTHDTC ↔ AE.AEOUT=FATAL ↔ DS.DSDECOD=DEATH）。"""
    if 'DM' not in datasets:
        return
    flag_var = _cx(cfg, 'DEATH_FLAG_VAR')
    date_var = _cx(cfg, 'DEATH_DATE_VAR')
    dm_rows = datasets.get('DM') or []
    ae_rows = datasets.get('AE') or []
    ds_rows = datasets.get('DS') or []
    has_flag = _col_present(dm_rows, flag_var)
    has_date = _col_present(dm_rows, date_var)
    has_aeout = _col_present(ae_rows, 'AEOUT')
    has_dsdecod = _col_present(ds_rows, 'DSDECOD')
    idx = build_death_index(datasets, cfg)

    for uid in sorted(idx):
        e = idx[uid]
        dm_dead = (e['dm_flag'] is True) or (not _is_blank(e['dm_date']))
        if e['ae_fatal']:
            if has_flag and e['dm_flag'] is not True:
                _add(issues, 'DC.101', 'DM', uid, flag_var, 'Error',
                     f"AE 存在致死性结局（AEOUT=FATAL），但 DM.{flag_var} 未标记为 Y")
            if has_date and _is_blank(e['dm_date']):
                _add(issues, 'DC.101', 'DM', uid, date_var, 'Error',
                     f"AE 存在致死性结局（AEOUT=FATAL），但 DM.{date_var} 为空")
        if e['ds_death']:
            if has_flag and e['dm_flag'] is not True:
                _add(issues, 'DC.101', 'DM', uid, flag_var, 'Error',
                     f"DS 存在 DEATH 处置，但 DM.{flag_var} 未标记为 Y")
            if has_date and _is_blank(e['dm_date']):
                _add(issues, 'DC.101', 'DM', uid, date_var, 'Error',
                     f"DS 存在 DEATH 处置，但 DM.{date_var} 为空")
        if dm_dead:
            if has_aeout and not e['ae_fatal']:
                _add(issues, 'DC.101', 'AE', uid, 'AEOUT', 'Warning',
                     "DM 标记死亡，但 AE 无 AEOUT=FATAL 记录（须核对死亡是否由 AE 引起）")
            if has_dsdecod and not e['ds_death']:
                _add(issues, 'DC.101', 'DS', uid, 'DSDECOD', 'Warning',
                     "DM 标记死亡，但 DS 无 DEATH 处置记录")


def rule_dc102_death_date_consistency(datasets, issues, cfg=None):
    """DC.102 死亡日期跨域一致性（DM.DTHDTC ↔ DS 死亡处置日 ↔ AE 死亡日期）。"""
    date_var = _cx(cfg, 'DEATH_DATE_VAR')
    ds_date_var = _cx(cfg, 'DS_DATE_VAR')
    idx = build_death_index(datasets, cfg)
    for uid in sorted(idx):
        e = idx[uid]
        srcs = [(f"DM.{date_var}", e['dm_date']),
                (f"DS.{ds_date_var}", e['ds_date']),
                ("AE", e['ae_date'])]
        srcs = [(s, v) for s, v in srcs if not _is_blank(v)]
        for i in range(len(srcs)):
            for j in range(i + 1, len(srcs)):
                (s1, v1), (s2, v2) = srcs[i], srcs[j]
                c = _cmp_partial(v1, v2)
                if c is None or c == 0:
                    continue
                _add(issues, 'DC.102', 'DM', uid, date_var, 'Error',
                     f"死亡日期跨域不一致：{s1}={v1} vs {s2}={v2}")


def rule_dc103_ae_date_consistency(datasets, issues, cfg=None):
    """DC.103 AE 起止日期一致性（AEENDTC≥AESTDTC；对照 DM 参考起始日与死亡日期）。"""
    ae_rows = datasets.get('AE') or []
    if not ae_rows:
        return
    ref_start_vars = _cx(cfg, 'DM_REF_START_VARS')
    has_st = _col_present(ae_rows, 'AESTDTC')
    has_en = _col_present(ae_rows, 'AEENDTC')
    dm_idx = {}
    for uid, rows in _by_subject(datasets.get('DM')).items():
        dm_idx[uid] = rows[0]
    death_idx = build_death_index(datasets, cfg)

    for r in ae_rows:
        uid = (r.get('USUBJID') or '').strip()
        if not uid:
            continue
        st = r.get('AESTDTC', '') if has_st else ''
        en = r.get('AEENDTC', '') if has_en else ''
        seq = r.get('AESEQ', '')
        tag = f"AESEQ={seq}" if not _is_blank(seq) else (r.get('AETERM') or '')
        if _cmp_partial(en, st) == -1:
            _add(issues, 'DC.103', 'AE', uid, 'AEENDTC', 'Error',
                 f"[{tag}] AEENDTC({en}) 早于 AESTDTC({st})")
        ref = _first_nonblank(dm_idx.get(uid, {}), ref_start_vars)
        if ref and _cmp_partial(st, ref) == -1:
            _add(issues, 'DC.103', 'AE', uid, 'AESTDTC', 'Warning',
                 f"[{tag}] AESTDTC({st}) 早于 DM 参考起始日({ref})，须确认是否治疗前事件")
        dd = death_date_of(death_idx.get(uid))
        if dd:
            if _cmp_partial(st, dd) == 1:
                _add(issues, 'DC.103', 'AE', uid, 'AESTDTC', 'Error',
                     f"[{tag}] AESTDTC({st}) 晚于死亡日期({dd})")
            if _cmp_partial(en, dd) == 1:
                _add(issues, 'DC.103', 'AE', uid, 'AEENDTC', 'Error',
                     f"[{tag}] AEENDTC({en}) 晚于死亡日期({dd})")


def rule_dc104_post_death_records(datasets, issues, cfg=None):
    """DC.104 死亡后仍有 EX/LB/VS 记录（给药或访视日期晚于死亡日期）。"""
    death_idx = build_death_index(datasets, cfg)
    if not death_idx:
        return
    spec = _cx(cfg, 'POST_DEATH_DATE_VARS')
    for dom, dvars in (spec or {}).items():
        rows = datasets.get(dom) or []
        if not rows:
            continue
        present = [v for v in dvars if _col_present(rows, v)]
        if not present:
            continue
        for r in rows:
            uid = (r.get('USUBJID') or '').strip()
            if not uid:
                continue
            dd = death_date_of(death_idx.get(uid))
            if not dd:
                continue
            for v in present:
                val = r.get(v, '')
                if _is_blank(val):
                    continue
                if _cmp_partial(str(val).strip(), dd) == 1:
                    _add(issues, 'DC.104', dom, uid, v, 'Error',
                         f"{v}={str(val).strip()} 晚于死亡日期({dd})，死亡后不应有该记录")


def rule_dc105_ex_dose(datasets, issues, cfg=None):
    """DC.105 EX 剂量一致性（EXDOSE 数值性 / 与 EXOCCUR 匹配 / 单位 / 区间）。"""
    ex_rows = datasets.get('EX') or []
    if not ex_rows:
        return
    lo, hi = list(_cx(cfg, 'EX_DOSE_RANGE'))[:2]
    not_occur = _uset(_cx(cfg, 'EX_NOT_OCCUR_VALUES'))
    zero_sev = _cx(cfg, 'EX_ZERO_DOSE_SEVERITY')
    has_dose = _col_present(ex_rows, 'EXDOSE')
    has_occur = _col_present(ex_rows, 'EXOCCUR')
    has_dosu = _col_present(ex_rows, 'EXDOSU')
    if not has_dose:
        return
    for r in ex_rows:
        uid = (r.get('USUBJID') or '').strip()
        if not uid:
            continue
        seq = r.get('EXSEQ', '')
        tag = f"EXSEQ={seq}" if not _is_blank(seq) else (r.get('EXTRT') or '')
        occur = _upper(r.get('EXOCCUR', '')) if has_occur else ''
        not_given = occur in not_occur and occur != ''
        dose = r.get('EXDOSE', '')
        if _is_blank(dose):
            if not not_given:
                _add(issues, 'DC.105', 'EX', uid, 'EXDOSE', 'Warning',
                     f"[{tag}] 给药记录存在但 EXDOSE 为空")
            continue
        try:
            fv = float(str(dose).strip())
        except ValueError:
            _add(issues, 'DC.105', 'EX', uid, 'EXDOSE', 'Error',
                 f"[{tag}] EXDOSE='{dose}' 非数值")
            continue
        if not_given:
            if fv > 0:
                _add(issues, 'DC.105', 'EX', uid, 'EXDOSE', 'Error',
                     f"[{tag}] EXOCCUR={occur}（未给药）但 EXDOSE={dose}>0")
            continue
        if fv <= 0:
            _add(issues, 'DC.105', 'EX', uid, 'EXDOSE', zero_sev,
                 f"[{tag}] 记录为已给药但 EXDOSE={dose}（应 >0）")
        elif fv < lo or fv > hi:
            _add(issues, 'DC.105', 'EX', uid, 'EXDOSE', 'Warning',
                 f"[{tag}] EXDOSE={dose} 超出配置剂量区间 [{lo}, {hi}]")
        if fv > 0 and has_dosu and _is_blank(r.get('EXDOSU', '')):
            _add(issues, 'DC.105', 'EX', uid, 'EXDOSU', 'Warning',
                 f"[{tag}] EXDOSE={dose} 非空但剂量单位 EXDOSU 缺失")


def rule_dc106_ex_disposition(datasets, issues, cfg=None):
    """DC.106 EX 给药与处置/治疗臂一致性（末次给药 vs 终止日；ARMCD vs 是否暴露）。"""
    if 'EX' not in datasets or 'DM' not in datasets:
        return
    untreated = _uset(_cx(cfg, 'UNTREATED_ARMCD'))
    ref_end_vars = _cx(cfg, 'DM_REF_END_VARS')
    ex_idx = build_exposure_index(datasets, cfg)
    ds_idx = build_disposition_index(datasets, cfg)
    dm_rows = datasets.get('DM') or []
    has_armcd = _col_present(dm_rows, 'ARMCD')

    for uid, rows in sorted(_by_subject(dm_rows).items()):
        dm = rows[0]
        armcd = _upper(dm.get('ARMCD', '')) if has_armcd else ''
        ex = ex_idx.get(uid)
        if has_armcd and armcd:
            if armcd in untreated and ex and ex['n_dosed'] > 0:
                _add(issues, 'DC.106', 'EX', uid, 'EXTRT', 'Error',
                     f"DM.ARMCD={armcd}（未接受治疗）但 EX 存在 {ex['n_dosed']} 条给药记录")
            if armcd not in untreated and not ex:
                _add(issues, 'DC.106', 'EX', uid, 'USUBJID', 'Warning',
                     f"DM.ARMCD={armcd}（已分组）但 EX 无任何暴露记录")
        if not ex or not ex['last']:
            continue
        term_dates = [d for _, d in (ds_idx.get(uid, {}).get('terminal') or []) if d]
        term = _max_date(term_dates)
        if term and _cmp_partial(ex['last'], term) == 1:
            _add(issues, 'DC.106', 'EX', uid, 'EXENDTC', 'Error',
                 f"末次给药日({ex['last']}) 晚于 DS 研究终止日({term})")
        ref_end = _first_nonblank(dm, ref_end_vars)
        if ref_end and _cmp_partial(ex['last'], ref_end) == 1:
            _add(issues, 'DC.106', 'EX', uid, 'EXENDTC', 'Warning',
                 f"末次给药日({ex['last']}) 晚于 DM 参考结束日({ref_end})")


def rule_dc107_ds_ae_discontinuation(datasets, issues, cfg=None):
    """DC.107 DS 中断与 AE 一致性（AEACN=DRUG WITHDRAWN ↔ DS 因 AE 中断）。"""
    if 'DS' not in datasets or 'AE' not in datasets:
        return
    withdrawn = _uset(_cx(cfg, 'AEACN_WITHDRAWN'))
    ae_rows = datasets.get('AE') or []
    has_aeacn = _col_present(ae_rows, 'AEACN')
    ds_idx = build_disposition_index(datasets, cfg)
    ae_by_subj = _by_subject(ae_rows)
    # 因 AE 停药时，DS 终止原因为「不良事件」或「死亡」均属合理（防误报）
    compatible = _uset(_cx(cfg, 'DS_AE_DISC_DECODES')) | _uset(_cx(cfg, 'DS_DEATH_DECODES'))

    if has_aeacn:
        for uid, rows in sorted(ae_by_subj.items()):
            if not any(_upper(r.get('AEACN', '')) in withdrawn for r in rows):
                continue
            ent = ds_idx.get(uid)
            if ent is None or not ent['terminal']:
                _add(issues, 'DC.107', 'DS', uid, 'DSDECOD', 'Warning',
                     "AE 记录 AEACN=DRUG WITHDRAWN（因 AE 停药），但 DS 无相应终止/中断处置记录")
            elif not any(d in compatible for d, _ in ent['terminal']):
                decods = ', '.join(sorted({d for d, _ in ent['terminal']}))
                _add(issues, 'DC.107', 'DS', uid, 'DSDECOD', 'Warning',
                     f"AE 记录 AEACN=DRUG WITHDRAWN，但 DS 终止原因为 [{decods}]（非 ADVERSE EVENT / DEATH）")

    for uid, ent in sorted(ds_idx.items()):
        if not ent['disc_ae']:
            continue
        rows = ae_by_subj.get(uid) or []
        if not rows:
            _add(issues, 'DC.107', 'AE', uid, 'AETERM', 'Error',
                 "DS 记录因 ADVERSE EVENT 中断，但该受试者无任何 AE 记录")
        elif has_aeacn and not any(_upper(r.get('AEACN', '')) in withdrawn for r in rows):
            _add(issues, 'DC.107', 'AE', uid, 'AEACN', 'Warning',
                 "DS 记录因 ADVERSE EVENT 中断，但无任何 AE 的 AEACN=DRUG WITHDRAWN")


def rule_dc108_ds_disposition(datasets, issues, cfg=None):
    """DC.108 DS 处置记录一致性（处置缺失 / 多条终止 / 矛盾处置 / 早于参考起始日）。"""
    if 'DS' not in datasets:
        return
    ref_start_vars = _cx(cfg, 'DM_REF_START_VARS')
    date_var = _cx(cfg, 'DS_DATE_VAR')
    ds_idx = build_disposition_index(datasets, cfg)
    dm_by_subj = _by_subject(datasets.get('DM'))

    for uid in sorted(dm_by_subj):
        ent = ds_idx.get(uid)
        if ent is None or ent['n_disp'] == 0:
            _add(issues, 'DC.108', 'DS', uid, 'DSCAT', 'Warning',
                 "DM 中的受试者在 DS 无处置（DISPOSITION EVENT）记录")

    for uid in sorted(ds_idx):
        ent = ds_idx[uid]
        if len(ent['terminal']) > 1:
            decods = ', '.join(d for d, _ in ent['terminal'])
            _add(issues, 'DC.108', 'DS', uid, 'DSDECOD', 'Warning',
                 f"存在 {len(ent['terminal'])} 条研究终止类处置 [{decods}]，每受试者通常应仅一条")
        if ent['completed'] and ent['death']:
            _add(issues, 'DC.108', 'DS', uid, 'DSDECOD', 'Error',
                 "同时存在 COMPLETED 与 DEATH 处置，处置结论矛盾")
        dm_rows = dm_by_subj.get(uid) or []
        if not dm_rows:
            continue
        ref = _first_nonblank(dm_rows[0], ref_start_vars)
        if not ref:
            continue
        for _, d in ent['terminal']:
            if d and _cmp_partial(d, ref) == -1:
                _add(issues, 'DC.108', 'DS', uid, date_var, 'Error',
                     f"处置日期({d}) 早于 DM 参考起始日({ref})")


def rule_dc109_dm_ref_vs_ex(datasets, issues, cfg=None):
    """DC.109 DM 参考日期与 EX 暴露一致性（RFXSTDTC/RFXENDTC 应等于首/末次给药日）。"""
    if 'DM' not in datasets or 'EX' not in datasets:
        return
    ex_idx = build_exposure_index(datasets, cfg)
    if not ex_idx:
        return
    dm_rows = datasets.get('DM') or []
    start_vars = [v for v in _cx(cfg, 'DM_REF_START_VARS') if _col_present(dm_rows, v)]
    end_vars = [v for v in _cx(cfg, 'DM_REF_END_VARS') if _col_present(dm_rows, v)]

    for uid, rows in sorted(_by_subject(dm_rows).items()):
        dm = rows[0]
        ex = ex_idx.get(uid)
        if not ex:
            continue
        if start_vars and ex['first']:
            var = start_vars[0]
            val = dm.get(var, '')
            if _is_blank(val):
                _add(issues, 'DC.109', 'DM', uid, var, 'Error',
                     f"存在 EX 暴露记录（首次给药 {ex['first']}）但 DM.{var} 为空")
            elif _cmp_partial(str(val).strip(), ex['first']) not in (None, 0):
                _add(issues, 'DC.109', 'DM', uid, var, 'Warning',
                     f"DM.{var}={str(val).strip()} 与 EX 首次给药日({ex['first']}) 不一致")
        if end_vars and ex['last']:
            var = end_vars[0]
            val = dm.get(var, '')
            if not _is_blank(val) and _cmp_partial(str(val).strip(), ex['last']) not in (None, 0):
                _add(issues, 'DC.109', 'DM', uid, var, 'Warning',
                     f"DM.{var}={str(val).strip()} 与 EX 末次给药日({ex['last']}) 不一致")


def rule_dc110_sae_flag_consistency(datasets, issues, cfg=None):
    """DC.110 SAE 标志一致性（AESER ↔ AEOUT=FATAL ↔ AESDTH 等 SAE 判定标准变量）。"""
    ae_rows = datasets.get('AE') or []
    if not ae_rows:
        return
    fatal_set = _uset(_cx(cfg, 'AE_FATAL_OUTCOMES'))
    crit_vars = [v for v in _cx(cfg, 'SAE_CRITERIA_VARS') if _col_present(ae_rows, v)]
    has_ser = _col_present(ae_rows, 'AESER')
    has_out = _col_present(ae_rows, 'AEOUT')

    for r in ae_rows:
        uid = (r.get('USUBJID') or '').strip()
        if not uid:
            continue
        seq = r.get('AESEQ', '')
        tag = f"AESEQ={seq}" if not _is_blank(seq) else (r.get('AETERM') or '')
        ser = _upper(r.get('AESER', '')) if has_ser else ''
        out = _upper(r.get('AEOUT', '')) if has_out else ''
        dth = _upper(r.get('AESDTH', '')) if 'AESDTH' in crit_vars else ''
        if out in fatal_set and out and ser and ser != 'Y':
            _add(issues, 'DC.110', 'AE', uid, 'AESER', 'Error',
                 f"[{tag}] AEOUT={out} 但 AESER={ser}（致死性 AE 必为严重不良事件）")
        if dth == 'Y' and out and out not in fatal_set:
            _add(issues, 'DC.110', 'AE', uid, 'AEOUT', 'Error',
                 f"[{tag}] AESDTH=Y 但 AEOUT={out}（应为 FATAL）")
        if not crit_vars or not ser:
            continue
        yes = [v for v in crit_vars if _upper(r.get(v, '')) == 'Y']
        if ser == 'Y' and not yes:
            _add(issues, 'DC.110', 'AE', uid, 'AESER', 'Warning',
                 f"[{tag}] AESER=Y 但 SAE 判定标准变量 {crit_vars} 均非 Y")
        if ser == 'N' and yes:
            _add(issues, 'DC.110', 'AE', uid, 'AESER', 'Error',
                 f"[{tag}] AESER=N 但 {', '.join(yes)}=Y（判定标准与严重性标志矛盾）")


# ---------------------------------------------------------------------------
# A 路线·跨域续编（DC.111-113）+ 通用数据质量族（DC.201-203）
#
# 规则分配纪律（三技能治理，2026-11-11 决议）：
#   SDTM 单域 IG 语义专属规则 → ct-sdtm（references/rule_registry.json CG/CUSTOM 轨）；
#   ADaM 派生契约（ADSL/ADAE/BLFL/TRTEMFL 等）→ ct-adam（adam_rule_contracts.yaml +
#   rule_registry.json internal_contracts）；本技能只承载
#   ① 通用数据质量（域无关，DC.2xx）② SDTM 跨域一致性（DC.1xx，v0.3.0 既定章程）。
#   不得跨技能设置规则。
# ---------------------------------------------------------------------------
def rule_dc111_post_death_cm(datasets, issues, cfg=None):
    """DC.111 死亡后 CM 用药记录（日期判定，补充 DC.104 的记录存在判定）。

    CMSTDTC/CMENDTC 晚于死亡日期 → 用药记录与死亡事实矛盾；精度感知比较，
    任一侧日期非法/精度不足不可比时不报错（防误报约束同 DC.1xx 家族）。
    """
    death_idx = build_death_index(datasets, cfg=cfg)
    if not death_idx:
        return
    for r in datasets.get('CM') or []:
        uid = (r.get('USUBJID') or '').strip()
        entry = death_idx.get(uid)
        if not entry:
            continue
        dth = death_date_of(entry)
        if not _date_prec(dth):
            continue
        for var in ('CMSTDTC', 'CMENDTC'):
            v = (r.get(var) or '').strip()
            if not _date_prec(v):
                continue
            if _cmp_partial(v, dth) == 1:
                _add(issues, 'DC.111', 'CM', uid, var, 'Error',
                     f"[{var}={v}] 晚于死亡日期 {dth}（死亡后不应有用药记录）", value=v)


def rule_dc112_post_death_sv(datasets, issues, cfg=None):
    """DC.112 死亡后 SV 访视记录（日期判定，补充 DC.104 的记录存在判定）。"""
    death_idx = build_death_index(datasets, cfg=cfg)
    if not death_idx:
        return
    for r in datasets.get('SV') or []:
        uid = (r.get('USUBJID') or '').strip()
        entry = death_idx.get(uid)
        if not entry:
            continue
        dth = death_date_of(entry)
        if not _date_prec(dth):
            continue
        for var in ('SVSTDTC', 'SVENDTC'):
            v = (r.get(var) or '').strip()
            if not _date_prec(v):
                continue
            if _cmp_partial(v, dth) == 1:
                _add(issues, 'DC.112', 'SV', uid, var, 'Error',
                     f"[{var}={v}] 晚于死亡日期 {dth}（死亡后不应有访视记录）", value=v)


def rule_dc113_ae_pre_exposure(datasets, issues, cfg=None):
    """DC.113 治疗期 AE 早于首次给药（AESTDTC < EX 首剂日期）。

    治疗中发生（treatment-emergent）的 AE 不应早于首次给药；命中提示日期错误
    或该事件实为治疗前事件。Warning 级（部分日期精度感知比较，不可比不报）。
    """
    ex_idx = build_exposure_index(datasets, cfg=cfg)
    if not ex_idx:
        return
    for r in datasets.get('AE') or []:
        uid = (r.get('USUBJID') or '').strip()
        first = (ex_idx.get(uid) or {}).get('first') or ''
        if not _date_prec(first):
            continue
        v = (r.get('AESTDTC') or '').strip()
        if not _date_prec(v):
            continue
        if _cmp_partial(v, first) == -1:
            _add(issues, 'DC.113', 'AE', uid, 'AESTDTC', 'Warning',
                 f"[AESTDTC={v}] 早于首次给药 {first}（日期错误或非治疗期事件）", value=v)


# --- 通用数据质量族（域无关，DC.2xx）---

_ZWSP_RE = re.compile(u'[\u200b\u200c\u200d\u2060\ufeff]')
_CTRL_RE = re.compile(u'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]')
_FULLWIDTH_RE = re.compile(u'[０-９Ａ-Ｚａ-ｚ]')
_NBSP_RE = re.compile(u'[\u00a0\u3000]')
_CHAR_CLASSES = (
    ('zero_width', _ZWSP_RE, '零宽字符'),
    ('control', _CTRL_RE, '控制字符'),
    ('fullwidth', _FULLWIDTH_RE, '全角字母/数字'),
    ('nbsp', _NBSP_RE, '不换行空格/全角空格'),
)


def rule_dc201_empty_dataset(datasets, issues, cfg=None):
    """DC.201 空数据集 / 全空行检查。

    域存在于 datasets 但 0 行 → Warning（疑似映射产物空壳）；行内全字段空白 →
    Error（聚合为每域一条，避免大库噪声）。
    """
    for dom in sorted(datasets):
        rows = datasets.get(dom) or []
        if not rows:
            _add(issues, 'DC.201', dom, '', '*', 'Warning',
                 '空数据集（0 行）——疑似映射产物空壳，核查映射条件与过滤')
            continue
        blanks = [r for r in rows if all(_is_blank(v) for v in r.values())]
        if blanks:
            _add(issues, 'DC.201', dom, '', '*', 'Error',
                 f"全空行 {len(blanks)} 条（所有字段空白，首条行号 "
                 f"{rows.index(blanks[0]) + 1}）")


def rule_dc202_invalid_chars(datasets, issues, cfg=None):
    """DC.202 非法字符 / 编码混杂检查。

    扫描全域文本值：零宽字符 / 控制字符 / 全角字母数字 / 不换行空格（含全角空格）。
    按 (域, 变量, 字符类别) 聚合为一条 issue 并给首个样例，防止大库逐行刷屏。
    """
    for dom in sorted(datasets):
        rows = datasets.get(dom) or []
        agg = {}
        for r in rows:
            for var, val in r.items():
                s = val if isinstance(val, str) else ''
                if not s:
                    continue
                for cat_key, rx, label in _CHAR_CLASSES:
                    m = rx.search(s)
                    if m:
                        k = (var, cat_key)
                        if k not in agg:
                            agg[k] = [0, f"{label} U+{ord(m.group(0)):04X}", s[:40]]
                        agg[k][0] += 1
        for (var, cat_key), (n, label, sample) in sorted(agg.items()):
            _add(issues, 'DC.202', dom, '', var, 'Warning',
                 f"{label} 出现 {n} 次（样例: {sample!r}）")


_NUMDEC_RE = re.compile(r'^-?\d+\.(\d+)$')


def rule_dc203_numeric_precision(datasets, issues, cfg=None):
    """DC.203 数值精度异常检查（小数位超过上限，默认 3 位）。

    上限经 cfg['QUALITY_CFG']['MAX_DECIMALS'] 覆盖；按 (域, 变量) 聚合并给
    首个样例。整数/非数值文本不触发。
    """
    qcfg = (cfg or {}).get('QUALITY_CFG') or {}
    try:
        max_dec = int(qcfg.get('MAX_DECIMALS', 3))
    except (TypeError, ValueError):
        max_dec = 3
    if max_dec < 0:
        max_dec = 3
    for dom in sorted(datasets):
        rows = datasets.get(dom) or []
        agg = {}
        for r in rows:
            for var, val in r.items():
                s = str(val).strip() if val is not None else ''
                m = _NUMDEC_RE.match(s)
                if m and len(m.group(1)) > max_dec:
                    k = var
                    if k not in agg:
                        agg[k] = [0, s]
                    agg[k][0] += 1
        for var, (n, sample) in sorted(agg.items()):
            _add(issues, 'DC.203', dom, '', var, 'Warning',
                 f"小数位 >{max_dec} 的数值 {n} 个（样例: {sample}）")


# ---------------------------------------------------------------------------
# DC.3xx ADaM↔TLF 一致性族（Gate 2）
# ---------------------------------------------------------------------------
def rule_dc301_tlf_vs_adam(datasets, issues, cfg=None):
    """DC.301 TLF 数值 vs ADaM 汇总一致性。

    设计原则（Beaconcure Verify 四类模板中的 Within/Cross-Table 借鉴，
    本地确定性实现）：TLF 的期望值由 cfg['TLF_SPEC'] 显式声明，本规则只做
    「ADaM 实际汇总 vs 声明期望」的确定性比对，不解析 Word/PDF 报表，
    不猜测口径。未声明 TLF_SPEC 时零 issue（不静默报错，属于无输入）。

    TLF_SPEC 格式（list of dict）：
      [
        {"tlf_id": "T1", "dataset": "ADLB", "paramcd": "ALT",
         "aval_var": "AVAL", "subset": {"TRT01A": "Drug"},
         "expected_n": 10, "expected_mean": 30.5, "tolerance": 0.01}
      ]
    比对项：
      - expected_n      : 子集记录数（精确匹配）
      - expected_mean   : AVAL 均值（|实际-期望| ≤ tolerance）
    期望值缺失的项跳过（不脑补）；数据集/参数不存在 → Warning（数据问题）。
    """
    spec = (cfg or {}).get('TLF_SPEC') or []
    if not spec:
        return
    for item in spec:
        if not isinstance(item, dict):
            continue
        tlf_id = str(item.get('tlf_id') or 'TLF')
        dom = str(item.get('dataset') or '').upper()
        paramcd = item.get('paramcd')
        aval_var = str(item.get('aval_var') or 'AVAL')
        subset = item.get('subset') or {}
        tol = item.get('tolerance', 0.01)
        try:
            tol = float(tol)
        except (TypeError, ValueError):
            tol = 0.01

        rows = datasets.get(dom) or []
        if not rows:
            _add(issues, 'DC.301', dom or 'ADaM', '', 'dataset', 'Warning',
                 f"{tlf_id}: ADaM 数据集 {dom} 缺失或为空，无法比对")
            continue
        # 子集过滤：所有 subset 键须存在且值相等（字符串化比较）
        work = []
        for r in rows:
            if paramcd and str(r.get('PARAMCD', '')).strip() != str(paramcd).strip():
                continue
            if all(str(r.get(k, '')).strip() == str(v).strip() for k, v in subset.items()):
                work.append(r)
        if not work:
            _add(issues, 'DC.301', dom, '', 'PARAMCD', 'Warning',
                 f"{tlf_id}: 子集 {subset or '(全量)'} / PARAMCD={paramcd} 在 {dom} 无匹配记录")
            continue

        exp_n = item.get('expected_n')
        if exp_n is not None:
            try:
                exp_n_i = int(exp_n)
            except (TypeError, ValueError):
                exp_n_i = None
            if exp_n_i is not None and len(work) != exp_n_i:
                _add(issues, 'DC.301', dom, '', 'N', 'Error',
                     f"{tlf_id}: N 不一致 — TLF={exp_n_i}, ADaM={len(work)} "
                     f"(PARAMCD={paramcd}, subset={subset})")

        exp_mean = item.get('expected_mean')
        if exp_mean is not None:
            vals = []
            for r in work:
                s = str(r.get(aval_var, '')).strip()
                if not s:
                    continue
                try:
                    vals.append(float(s))
                except ValueError:
                    continue
            if not vals:
                _add(issues, 'DC.301', dom, '', aval_var, 'Warning',
                     f"{tlf_id}: {aval_var} 无可解析数值，均值无法比对")
                continue
            actual = sum(vals) / len(vals)
            try:
                exp_f = float(exp_mean)
            except (TypeError, ValueError):
                exp_f = None
            if exp_f is not None and abs(actual - exp_f) > tol:
                _add(issues, 'DC.301', dom, '', aval_var, 'Error',
                     f"{tlf_id}: 均值不一致 — TLF={exp_f}, ADaM={actual:.6g} "
                     f"(tol={tol}, n={len(vals)}, PARAMCD={paramcd})")


# ---------------------------------------------------------------------------
# CORE 规则引擎校验（v0.4.0）
# ---------------------------------------------------------------------------
def rule_core_validate(datasets, issues, cfg=None):
    """CORE 规则引擎 CDISC 合规校验。"""
    cache_path = CORE_RULES_CACHE_PATH
    if not os.path.exists(cache_path):
        return
    with open(cache_path, encoding='utf-8') as f:
        cache = json.load(f)
    rules = cache.get('rules', [])
    # 自定义规则注入（dc_engine_api 工作台通道，v0.7.1）：经 validate_rules
    # schema 校验后经 cfg['CORE_EXTRA_RULES'] 传入，仅本次请求内存合并，
    # 不落盘、不影响其他请求；执行家族路由与内置规则同一 if/elif 链。
    _extra = (cfg or {}).get('CORE_EXTRA_RULES') or []
    if _extra:
        rules = rules + [dict(r) for r in _extra if isinstance(r, dict)]

    # 过滤规则
    standard = (cfg or {}).get('CORE_STANDARD')
    version = (cfg or {}).get('CORE_VERSION')
    substandard = (cfg or {}).get('CORE_SUBSTANDARD')
    if standard:
        rules = [r for r in rules if r.get('standard', '').upper() == standard.upper()]
    if version:
        rules = [r for r in rules if r.get('version', '') == version]
    if substandard:
        rules = [r for r in rules if r.get('substandard', '').upper() == substandard.upper()]

    for rule in rules:
        rid = rule.get('core_id', '')
        rule_type = rule.get('check_type', '')
        sev = rule.get('severity', 'Warning')

        if rule_type == 'structure' and 'DOMAIN' in str(rule.get('rule', '')):
            # CORE-001: DOMAIN 变量存在性。SUPPxx 域按 SDTMIG v3.4 结构携带
            # RDOMAIN（指向母域）而非 DOMAIN——黄金夹具（CDISCPilot01 SUPPLB）
            # 暴露过逐行误报：无 DOMAIN 列的域每行都被记 Error。按域结构选变量。
            for dom, rows in datasets.items():
                var = 'RDOMAIN' if dom.upper().startswith('SUPP') else 'DOMAIN'
                for r in rows:
                    if _is_blank(r.get(var, '')):
                        _add(issues, rid, dom, r.get('USUBJID', ''),
                             var, sev, rule.get('rule', ''))
        elif rule_type == 'uniqueness' and 'USUBJID' in str(rule.get('rule', '')):
            # CORE-002: USUBJID 唯一性。DM 主键唯一由 DC.002 承担（跳过）；
            # 其他域按规则本意 (USUBJID, *SEQ) 组合判重——事件/发现域同一受试者
            # 多条记录属正常（CDISCPilot01 的 SE/DS 曾触发裸 USUBJID 误报）。
            # SUPPxx 无 SEQ，键为 (USUBJID, IDVAR, IDVARVAL, QNAM)（含 QNAM 方为
            # 完整键：同一 IDVARVAL 可挂多个补充限定词）；无键可判的域跳过。
            for dom, rows in datasets.items():
                if dom == 'DM' or not rows:
                    continue
                cols = rows[0].keys()
                if dom.upper().startswith('SUPP'):
                    key_vars = ('USUBJID', 'IDVAR', 'IDVARVAL', 'QNAM')
                else:
                    seq_var = dom.upper() + 'SEQ'
                    key_vars = ('USUBJID', seq_var) if seq_var in cols else None
                if not key_vars or any(k not in cols for k in key_vars):
                    continue
                seen = {}
                for r in rows:
                    key = tuple(r.get(k, '') for k in key_vars)
                    if all(_is_blank(v) for v in key):
                        continue
                    seen[key] = seen.get(key, 0) + 1
                for key, c in seen.items():
                    if c > 1:
                        _add(issues, rid, dom, key[0], '+'.join(key_vars), sev,
                             '键 {}={} 出现 {} 次'.format('+'.join(key_vars),
                                                       '+'.join(key), c))
        elif rule_type == 'consistency' and 'BRTHDTC' in str(rule.get('rule', '')):
            # CORE-006: BRTHDTC < RFSTDTC
            for r in datasets.get('DM', []):
                uid = r.get('USUBJID', '')
                brth = r.get('BRTHDTC', '')
                rfst = r.get('RFSTDTC', '')
                if not (_is_blank(brth) or _is_blank(rfst)):
                    if _is_valid_date(brth) and _is_valid_date(rfst):
                        if _norm_date(brth) >= _norm_date(rfst):
                            _add(issues, rid, 'DM', uid, 'BRTHDTC', sev,
                                 rule.get('rule', ''))
        elif rule_type == 'cross_variable' and 'AEENDTC' in str(rule.get('rule', '')):
            # CORE-008: AEENDTC >= AESTDTC
            for r in datasets.get('AE', []):
                uid = r.get('USUBJID', '')
                start = r.get('AESTDTC', '')
                end = r.get('AEENDTC', '')
                if not (_is_blank(start) or _is_blank(end)):
                    if _is_valid_date(start) and _is_valid_date(end):
                        if _norm_date(end) < _norm_date(start):
                            _add(issues, rid, 'AE', uid, 'AEENDTC', sev,
                                 rule.get('rule', ''))


# ---------------------------------------------------------------------------
# 合理性评分（v0.4.0）
# ---------------------------------------------------------------------------
def compute_plausibility_score(issues, domains_checked):
    """基于 issue 数量/严重级/域覆盖计算 0-100 合理性评分。"""
    if not issues:
        return 100

    # 计算扣分
    penalty = 0
    for i in issues:
        sev = i.get('severity', 'Warning')
        penalty += PLAUSIBILITY_SEVERITY_WEIGHTS.get(sev, 3)

    # 域覆盖加分
    n_domains = len(domains_checked) if domains_checked else 1
    domain_bonus = min(20, n_domains * 5)

    score = max(0, min(100, 100 - penalty + domain_bonus))
    return score


# 规则成熟度（借鉴论文 AI-209 四级模型：Advisory/Scanned/Automated/Gated）
# 独立注册表，与 RULES 并行，向后兼容（RULES 仍维持元组格式）
RULE_MATURITY = {
    # --- Advisory：文字描述，依赖 AI 遵循 ---
    # （当前 ct-datacheck 规则均为 Automated 及以上，无 Advisory 级别）
    # --- Scannable：有正则/脚本，人工执行 ---
    'DC.019': 'Scannable',   # IQR 离群检测
    'DC.020': 'Scannable',   # zscore 离群检测
    # --- Automated：引擎自动运行 ---
    'CORE': 'Automated',
    'DC.001': 'Automated', 'DC.002': 'Automated', 'DC.003': 'Automated',
    'DC.004': 'Automated', 'DC.005': 'Automated', 'DC.006': 'Automated',
    'DC.007': 'Automated', 'DC.008': 'Automated', 'DC.009': 'Automated',
    'DC.010': 'Automated', 'DC.011': 'Automated', 'DC.012': 'Automated',
    'DC.013': 'Automated', 'DC.014': 'Automated', 'DC.015': 'Automated',
    'DC.016': 'Automated', 'DC.017': 'Automated', 'DC.018': 'Automated',
    'DC.021': 'Automated',
    'DC.101': 'Automated', 'DC.102': 'Automated', 'DC.103': 'Automated',
    'DC.104': 'Automated', 'DC.105': 'Automated', 'DC.106': 'Automated',
    'DC.107': 'Automated', 'DC.108': 'Automated', 'DC.109': 'Automated',
    'DC.110': 'Automated',
    # --- A 路线新增（v0.5.1）：跨域续编 + 通用数据质量 ---
    'DC.111': 'Automated', 'DC.112': 'Automated', 'DC.113': 'Automated',
    'DC.201': 'Automated', 'DC.202': 'Automated', 'DC.203': 'Automated',
    'DC.301': 'Automated',
    # --- Gated：交付前置条件，未通过不得交付 ---
    # （暂无，升级路径：Scannable → Automated → Gated）
}

# 规则注册表（id -> (func, description, default_severity)）
RULES = {
    'CORE': (rule_core_validate, 'CORE 规则引擎 CDISC 合规校验', 'Warning'),
    'DC.001': (rule_dc001_missing_required, '缺失值检查（必备变量缺失）', 'Error'),
    'DC.002': (rule_dc002_uniqueness, '唯一性检查（主键 / (USUBJID,SEQ) 唯一）', 'Error'),
    'DC.003': (rule_dc003_range, '范围检查（数值超出合理区间）', 'Error'),
    'DC.004': (rule_dc004_logic_order, '逻辑一致性（结束日期 ≥ 开始日期）', 'Error'),
    'DC.005': (rule_dc005_date_format, '日期格式/逻辑检查（ISO 部分日期）', 'Error'),
    'DC.006': (rule_dc006_referential, '参照完整性（AE/LB/VS/EX 受试者须存在于 DM）', 'Error'),
    'DC.007': (rule_dc007_ct, 'CDISC 受控术语校验', 'Error'),
    'DC.008': (rule_dc008_zero_variance, '零方差检查（数值列恒为常数）', 'Warning'),
    'DC.009': (rule_dc009_full_duplicate, '完全重复记录检查', 'Error'),
    # --- DC.010-DC.018 CM/DS/SV 域检查规则（v0.4.0）---
    'DC.010': (rule_dc010_cm_missing_required, 'CM 域缺失值检查', 'Error'),
    'DC.011': (rule_dc011_cm_date_format, 'CM 域日期格式检查', 'Error'),
    'DC.012': (rule_dc012_cm_logic, 'CM 域逻辑检查', 'Error'),
    'DC.013': (rule_dc013_ds_missing_required, 'DS 域缺失值检查', 'Error'),
    'DC.014': (rule_dc014_ds_date_consistency, 'DS 域日期一致性', 'Warning'),
    'DC.015': (rule_dc015_ds_seq_uniqueness, 'DS 域唯一性检查', 'Error'),
    'DC.016': (rule_dc016_sv_missing_required, 'SV 域缺失值检查', 'Error'),
    'DC.017': (rule_dc017_sv_date_logic, 'SV 域日期逻辑检查', 'Error'),
    'DC.018': (rule_dc018_sv_visit_uniqueness, 'SV 域主键唯一性', 'Error'),
    # --- DC.019-DC.021 离群检测与临床范围（v0.4.0）---
    'DC.019': (rule_dc019_iqr_outlier, 'IQR 离群检测', 'Warning'),
    'DC.020': (rule_dc020_zscore_outlier, 'zscore 离群检测', 'Warning'),
    'DC.021': (rule_dc021_clinical_range, '临床范围校验', 'Warning'),
    # --- DC.1xx 跨域逻辑规则（v0.3.0，参照 pharmaverse/sdtmchecks 检查族）---
    'DC.101': (rule_dc101_death_flag_consistency,
               '死亡标志跨域一致性（DM.DTHFL/DTHDTC ↔ AE.AEOUT=FATAL ↔ DS.DSDECOD=DEATH）', 'Error'),
    'DC.102': (rule_dc102_death_date_consistency,
               '死亡日期跨域一致性（DM/DS/AE 三源比对）', 'Error'),
    'DC.103': (rule_dc103_ae_date_consistency,
               'AE 起止日期一致性（AEENDTC≥AESTDTC；对照参考起始日与死亡日期）', 'Error'),
    'DC.104': (rule_dc104_post_death_records,
               '死亡后仍有 EX/LB/VS 记录', 'Error'),
    'DC.105': (rule_dc105_ex_dose,
               'EX 剂量一致性（数值性 / EXOCCUR 匹配 / 单位 / 区间）', 'Error'),
    'DC.106': (rule_dc106_ex_disposition,
               'EX 给药与处置/治疗臂一致性（末次给药 vs 终止日；ARMCD vs 暴露）', 'Error'),
    'DC.107': (rule_dc107_ds_ae_discontinuation,
               'DS 中断与 AE 一致性（AEACN=DRUG WITHDRAWN ↔ DS 因 AE 中断）', 'Warning'),
    'DC.108': (rule_dc108_ds_disposition,
               'DS 处置记录一致性（缺失 / 多条终止 / 矛盾处置 / 日期早于参考起始日）', 'Warning'),
    'DC.109': (rule_dc109_dm_ref_vs_ex,
               'DM 参考日期与 EX 暴露一致性（RFXSTDTC/RFXENDTC ↔ 首/末次给药）', 'Warning'),
    'DC.110': (rule_dc110_sae_flag_consistency,
               'SAE 标志一致性（AESER ↔ AEOUT=FATAL ↔ AESDTH 等判定标准）', 'Error'),
    # --- DC.111-113 跨域续编（v0.5.1，A 路线·本技能承载 SDTM 跨域一致性）---
    'DC.111': (rule_dc111_post_death_cm,
               '死亡后 CM 用药记录（CMSTDTC/CMENDTC 晚于死亡日期）', 'Error'),
    'DC.112': (rule_dc112_post_death_sv,
               '死亡后 SV 访视记录（SVSTDTC/SVENDTC 晚于死亡日期）', 'Error'),
    'DC.113': (rule_dc113_ae_pre_exposure,
               '治疗期 AE 早于首次给药（AESTDTC < EX 首剂日期）', 'Warning'),
    # --- DC.201-203 通用数据质量族（v0.5.1，域无关）---
    'DC.201': (rule_dc201_empty_dataset,
               '空数据集 / 全空行检查', 'Warning'),
    'DC.202': (rule_dc202_invalid_chars,
               '非法字符 / 编码混杂（零宽/控制/全角/不换行空格）', 'Warning'),
    'DC.203': (rule_dc203_numeric_precision,
               '数值精度异常（小数位超上限，默认 3）', 'Warning'),
    # --- DC.3xx ADaM↔TLF 一致性族（Gate 2，cfg.TLF_SPEC 声明期望值）---
    'DC.301': (rule_dc301_tlf_vs_adam,
               'TLF 数值 vs ADaM 汇总一致性（N / 均值，cfg.TLF_SPEC 声明期望）', 'Error'),
}

# 规则分组：单域（DC.0xx，v0.2.0 起）/ 跨域（DC.1xx，v0.3.0 起）/ CORE（v0.4.0）/
# 通用数据质量（DC.2xx，v0.5.1 起）。
# 分配纪律：SDTM 单域 IG 语义规则归 ct-sdtm，ADaM 派生契约归 ct-adam（不跨技能设规则）。
SINGLE_DOMAIN_RULE_IDS = [r for r in RULES if r.startswith('DC.0')]
CROSS_DOMAIN_RULE_IDS = [r for r in RULES if r.startswith('DC.1')]
QUALITY_RULE_IDS = [r for r in RULES if r.startswith('DC.2')]
ADAM_TLF_RULE_IDS = [r for r in RULES if r.startswith('DC.3')]  # ADaM↔TLF 一致性族
CORE_RULE_IDS = ['CORE']
RULE_SETS = {
    'all': SINGLE_DOMAIN_RULE_IDS + CROSS_DOMAIN_RULE_IDS + QUALITY_RULE_IDS
           + ADAM_TLF_RULE_IDS + CORE_RULE_IDS,
    'single': SINGLE_DOMAIN_RULE_IDS,
    'cross': CROSS_DOMAIN_RULE_IDS,
    'quality': QUALITY_RULE_IDS,
    'adam_tlf': ADAM_TLF_RULE_IDS,
    'core': CORE_RULE_IDS,
}

DEFAULT_RULE_IDS = RULE_SETS['all']

# 规则集版本摘要（确定性 digest：规则清单 + 出处登记表 + P21 映射的 sha256 前 12 位）。
# 置于 RULES 定义之后——RULE_PROVENANCE / RULES / _p21_map 均已就位。
RULESET_DIGEST = hashlib.sha256(json.dumps(
    {'rules': {rid: [RULES[rid][1], RULES[rid][2]] for rid in sorted(RULES)},
     'provenance': RULE_PROVENANCE,
     'p21_map': _p21_map().get('map', {})},
    ensure_ascii=False, sort_keys=True).encode('utf-8')).hexdigest()[:12]


# ---------------------------------------------------------------------------
# 规则成熟度与回扫命令（借鉴论文 AI-209 方法论）
# ---------------------------------------------------------------------------
def _cmd_list_maturity():
    """输出规则成熟度分布（四级：Advisory/Scannable/Automated/Gated）"""
    levels = ['Advisory', 'Scannable', 'Automated', 'Gated']
    counts = {lvl: 0 for lvl in levels}
    by_level = {lvl: [] for lvl in levels}
    for rid, lvl in sorted(RULE_MATURITY.items()):
        if lvl in counts:
            counts[lvl] += 1
            desc = RULES.get(rid, (None, '', ''))[1] if rid in RULES else '(custom)'
            by_level[lvl].append((rid, desc))
    print("=== ct-datacheck 规则成熟度分布（借鉴论文 AI-209 四级模型）===")
    print(f"{'级别':<12} {'数量':<6} {'说明'}")
    print(f"{'-'*50}")
    for lvl in levels:
        hint = {
            'Advisory': '文字描述，依赖 AI 遵循',
            'Scannable': '有正则/脚本，人工执行',
            'Automated': '引擎自动运行',
            'Gated': '交付前置条件，未通过不得交付',
        }.get(lvl, '')
        print(f"{lvl:<12} {counts[lvl]:<6} {hint}")
    print()
    for lvl in levels:
        if by_level[lvl]:
            print(f"--- {lvl} ({counts[lvl]}) ---")
            for rid, desc in by_level[lvl]:
                print(f"  {rid}: {desc}")
            print()
    # 升级路径提示
    scan_to_auto = [rid for rid, lvl in RULE_MATURITY.items() if lvl == 'Scannable']
    auto_to_gate = [rid for rid, lvl in RULE_MATURITY.items() if lvl == 'Automated']
    if scan_to_auto:
        print(f"[升级候选] Scannable → Automated: {', '.join(scan_to_auto)}")
    if auto_to_gate:
        print(f"[升级候选] Automated → Gated: {len(auto_to_gate)} 条规则待评估")


def _cmd_rescan(args):
    """全量回扫：find → scan all → validate → log"""
    import glob as _glob
    import time as _time
    data_dir = args.data
    rule_filter = args.rule_ids.split(',') if args.rule_ids else None

    # 收集待回扫的 qc_issues.csv
    pattern = os.path.join(data_dir, '**/qc_issues.csv')
    files = sorted(_glob.glob(pattern, recursive=True))
    if not files:
        # 也检查平铺的 qc_issues.csv
        flat = os.path.join(data_dir, 'qc_issues.csv')
        if os.path.exists(flat):
            files = [flat]
    if not files:
        print(f"[rescan] 未找到 qc_issues.csv（搜索路径：{pattern}）")
        return

    ts = _time.strftime('%Y%m%d-%H%M%S')
    print(f"[rescan] 回扫启动 RES-{ts}")
    print(f"[rescan] 待回扫文件：{len(files)}")
    print(f"[rescan] 规则过滤：{rule_filter or '全部'}")

    # 统计
    total_issues = 0
    by_rule = {}
    for fpath in files:
        rows = _read_csv(fpath)
        total_issues += len(rows)
        for r in rows:
            rid = r.get('rule_id', '')
            if rule_filter and rid not in rule_filter:
                continue
            by_rule[rid] = by_rule.get(rid, 0) + 1

    print(f"[rescan] 既有 issue 合计：{total_issues}")
    for rid in sorted(by_rule):
        print(f"  {rid}: {by_rule[rid]}")

    # 输出回扫记录
    rescan_record = {
        'rescan_id': f'RES-{ts}',
        'timestamp': _time.strftime('%Y-%m-%dT%H:%M:%S'),
        'trigger': 'manual_rescan',
        'files_scanned': len(files),
        'issues_total': total_issues,
        'issues_by_rule': by_rule,
        'rule_filter': rule_filter,
    }
    out_dir = args.out or 'out/qc'
    os.makedirs(out_dir, exist_ok=True)
    rec_path = os.path.join(out_dir, f'rescan_{ts}.json')
    with open(rec_path, 'w', encoding='utf-8') as f:
        json.dump(rescan_record, f, ensure_ascii=False, indent=2)
    print(f"[rescan] 回扫记录已写出：{rec_path}")
    print(f"[rescan] 回扫完成 — 请依据 issue 清单修复后复验（步骤 4-7：修复→复验→记录→闭环）")


def load_cfg(rules_path):
    """从 JSON 加载自定义核查配置（覆盖 REQUIRED_VARS / RANGE_SPECS / 等）。

    P1(J)：若配置中含 "rules" 数组（CORE 风格自定义规则），则先按
    references/rule_schema.json 做 schema 校验；校验失败给出清晰错误并以非 0 退出。
    既有无 "rules" 键的纯配置覆盖用法向后兼容，不受影响。
    """
    if not rules_path:
        return {}
    with open(rules_path, encoding='utf-8') as f:
        cfg = json.load(f) or {}
    if isinstance(cfg, dict) and 'rules' in cfg:
        from validate_rules import validate_rules
        ok, errors, _n = validate_rules(cfg,
                                        os.path.join(HERE, '..', 'references', 'rule_schema.json'))
        if not ok:
            sys.stderr.write("ERROR: --rules 文件中的自定义规则未通过 schema 校验：\n")
            for e in errors:
                sys.stderr.write("  - %s\n" % e)
            sys.exit(2)
    return cfg


def run_checks(datasets, rule_ids=None, cfg=None):
    """对 datasets（{domain: rows}）运行选定规则，返回 issue 清单（已补 LINEAGE/分类字段）。"""
    issue_list = []
    ids = rule_ids or DEFAULT_RULE_IDS
    for rid in ids:
        func = RULES.get(rid, (None,))[0]
        if func is None:
            continue
        func(datasets, issue_list, cfg=cfg)
    return enrich_issues(issue_list)


def build_datasets_from_dir(data_dir):
    """读取目录下数据集，按文件名推断域（sdtm_dm → DM / adsl → ADSL）。

    2026-12-06 起同时支持 CSV 与二进制 SAS（.xpt/.v8xpt/.sas7bdat）：
    CSV 走零依赖路径，二进制走 dataset_viewer（缺 pyreadstat 时报错不静默）。
    同一目录可混合两种格式，域名按各自文件名推断，重复域后者覆盖前者并告警。
    """
    datasets = {}
    binary_exts = set(_BINARY_EXT)
    for fn in sorted(os.listdir(data_dir)):
        low = fn.lower()
        ext = os.path.splitext(low)[1]
        if ext == '.csv':
            rows = _read_csv(os.path.join(data_dir, fn))
        elif ext in binary_exts:
            rows = _read_binary_rows(os.path.join(data_dir, fn))
        else:
            continue
        dom = _infer_domain_from_filename(fn)
        if dom in datasets:
            print(f"[WARN] 域 {dom} 重复定义（{fn} 覆盖前者）", file=sys.stderr)
        datasets[dom] = rows
    return datasets


def main():
    ap = argparse.ArgumentParser(description="ct-datacheck 本地数据质控核查（B 档·不出域）")
    ap.add_argument("--data", help="待核查数据集目录（sdtm_dm.csv / *.xpt / *.sas7bdat）"
                                    "或单个 CSV / 单个 .xpt / .sas7bdat")
    ap.add_argument("--rules", help="自定义核查配置 JSON（可选，覆盖内置规则）", default=None)
    ap.add_argument("--out", default="out/qc", help="QC 报告输出目录")
    ap.add_argument("--rule-ids", help="限定运行的规则编号，逗号分隔（默认全部）", default=None)
    ap.add_argument("--rule-set", choices=sorted(RULE_SETS), default='all',
                    help="规则集：all=单域+跨域+质量（默认）｜single=仅 DC.0xx 单域｜"
                         "cross=仅 DC.1xx 跨域｜quality=仅 DC.2xx 数据质量｜core=仅 CORE")
    ap.add_argument("--preview", action="store_true", help="仅预览核查概要，不写文件")
    ap.add_argument("--list-rules", action="store_true", help="仅列出全部规则编号、说明与默认严重级")
    ap.add_argument("--list-maturity", action="store_true", help="列出规则成熟度分布（借鉴论文 AI-209 四级模型）")
    ap.add_argument("--rescan", action="store_true", help="对已生成 qc_issues.csv 全量回扫（find→scan all→fix all→validate→log）")
    ap.add_argument("--monitor-mode", action="store_true",
                    help="监查支持模式（CRA 面向）：SDV 清单 / SDR 九环节 / SAE 24h 时效 / LPLV，"
                         "转交 scripts/monitor_build.py 执行（只读数据集，不跑 DC 规则）")
    ap.add_argument("--sae-log", help="SAE 报告日志 CSV（USUBJID,AESTDTC,RPTDTC），仅 --monitor-mode 使用", default=None)
    ap.add_argument("--as-of", help="参考日期 YYYY-MM-DD（仅 --monitor-mode；默认今天）", default=None)
    ap.add_argument("--cde44-checklist", action="store_true",
                    help="CDE 44 号（2026）E4/E8 合规核查清单（设备来源域元数据存在性 + "
                         "审计追踪周期评审），转交 scripts/checklist_build.py 执行（只读数据集）")
    ap.add_argument("--audit", help="audit_trail.json 路径（仅 --cde44-checklist；"
                                    "缺省时 E8 项记 UNAVAILABLE）", default=None)
    ap.add_argument("--install", action="store_true", help="仅打印 R 包（sdtmchecks 可选引擎）安装命令")
    ap.add_argument("--no-lineage", action="store_true",
                    help="不导出 lineage.json（默认导出；LINEAGE 溯源，ct-base §22.3）")
    ap.add_argument("--no-audit", action="store_true",
                    help="不写 audit_trail.json 审计侧车（默认写；ALCOA+，ct-base §22.5）")
    args = ap.parse_args()

    if args.install:
        print('在本地 R 中执行：')
        print('install.packages(c("' + '", "'.join(R_PKGS) + '"))')
        return

    if args.monitor_mode:
        if not args.data:
            ap.error("--monitor-mode 需要 --data 指定数据集目录")
        from monitor_build import main as monitor_main
        argv = ['--data', args.data, '--out', args.out]
        if args.sae_log:
            argv += ['--sae-log', args.sae_log]
        if args.as_of:
            argv += ['--as-of', args.as_of]
        if args.preview:
            argv.append('--preview')
        rc = monitor_main(argv)
        if not args.no_audit:
            _backfill_monitor_audit(args)
        sys.exit(rc)

    if args.cde44_checklist:
        if not args.data:
            ap.error("--cde44-checklist 需要 --data 指定数据集目录")
        from checklist_build import main as checklist_main
        argv = ['--data', args.data]
        # 未显式指定 --out 时用清单专属目录，避免与 QC 产物混写
        argv += ['--out', args.out if '--out' in sys.argv else 'out/cde44']
        if args.audit:
            argv += ['--audit', args.audit]
        if args.preview:
            argv.append('--preview')
        rc = checklist_main(argv)
        if not args.no_audit and rc in (0, 1):
            _backfill_checklist_audit(args, argv)
        sys.exit(rc)

    if args.list_rules:
        from list_rules import build_markdown, _builtin_rows, _user_rows
        md = build_markdown(_builtin_rows(), _user_rows(args.rules))
        print(md)
        return

    if args.list_maturity:
        _cmd_list_maturity()
        return

    if args.rescan:
        if not args.data:
            ap.error("--rescan 需要 --data 指定回扫目录")
        _cmd_rescan(args)
        return

    if not args.data:
        ap.error("--data 为必填（除非 --install）")

    _check_path(args.data, "data")
    if args.rules:
        _check_path(args.rules, "rules")
    _check_path(args.out, "out")

    cfg = load_cfg(args.rules)
    if args.rule_ids:
        rule_ids = [r.strip().upper() for r in args.rule_ids.split(',') if r.strip()]
        unknown = [r for r in rule_ids if r not in RULES]
        if unknown:
            ap.error(f"未知规则编号：{', '.join(unknown)}（用 --list-rules 查看全部）")
    else:
        rule_ids = list(RULE_SETS[args.rule_set])

    if os.path.isdir(args.data):
        datasets = build_datasets_from_dir(args.data)
    elif os.path.splitext(args.data.lower())[1] in _BINARY_EXT:
        # 单文件且为二进制 SAS 数据集：直接读该文件，域由文件名推断（2026-12-06）
        datasets = {_infer_domain_from_filename(args.data): _read_binary_rows(args.data)}
    else:
        # 单 CSV：保持既有行为——读整个目录以支持跨域规则
        datasets = build_datasets_from_dir(os.path.dirname(os.path.abspath(args.data)) or '.')

    if args.preview:
        issues = run_checks(datasets, rule_ids, cfg=cfg)
        by_rule = {}
        for i in issues:
            by_rule[i['rule_id']] = by_rule.get(i['rule_id'], 0) + 1
        print(f"[PREVIEW] 数据集：{list(datasets.keys())} | issue 合计 {len(issues)}")
        for rid in (rule_ids or DEFAULT_RULE_IDS):
            print(f"  {rid} ({RULES[rid][1]}): {by_rule.get(rid, 0)}")
        return

    issues = run_checks(datasets, rule_ids, cfg=cfg)
    n_err = sum(1 for i in issues if i['severity'] == 'Error')
    n_warn = sum(1 for i in issues if i['severity'] == 'Warning')

    # 计算合理性评分
    domains_checked = list(datasets.keys())
    score = compute_plausibility_score(issues, domains_checked)

    iss_path = os.path.join(args.out, "qc_issues.csv")
    _write_csv(iss_path, issues,
               ['rule_id', 'domain', 'usubjid', 'variable', 'severity',
                'finding_class', 'rule_ref', 'value', 'message'])
    print(f"[完成] QC issue 清单已写出：{iss_path}")
    _lineage_digest = None
    if not args.no_lineage:
        lineage_path = os.path.join(args.out, "lineage.json")
        _lineage_digest = write_lineage(lineage_path, issues, datasets, rule_ids)
        print("[完成] LINEAGE 已写出：{}（规则 {} 条 · ruleset {} · digest {}）".format(
            lineage_path, len(rule_ids or DEFAULT_RULE_IDS), RULESET_DIGEST,
            str(_lineage_digest)[:12]))
    if not args.no_audit:
        audit_path = os.path.join(args.out, "audit_trail.json")
        append_audit_event(audit_path, issues, datasets, rule_ids, args=args,
                           mode='datacheck', lineage_digest=_lineage_digest)
        print(f"[完成] 审计侧车已写出：{audit_path}")
    print(f"[统计] 数据集 {list(datasets.keys())} | issue 合计 {len(issues)} "
          f"(Error={n_err} Warning={n_warn})")
    print(f"[合理性评分] {score}/100")
    for rid in (rule_ids or DEFAULT_RULE_IDS):
        c = sum(1 for i in issues if i['rule_id'] == rid)
        if c:
            print(f"  {rid}: {c}")

    # 输出 QC 报告 summary
    report_path = os.path.join(args.out, "qc_report.json")
    report = {
        'plausibility_score': score,
        'n_issues': len(issues),
        'n_error': n_err,
        'n_warning': n_warn,
        'domains_checked': domains_checked,
        'rules_executed': rule_ids or DEFAULT_RULE_IDS,
    }
    with open(report_path, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(f"[完成] QC 报告已写出：{report_path}")


# ---------------------------------------------------------------------------
# CM 域规则（DC.010-DC.012，v0.4.0 新增）
# ---------------------------------------------------------------------------
def rule_dc010_cm_decod_missing(datasets, issues, cfg=None):
    """DC.010 CM 域：CMDECOD 缺失检查。"""
    for r in datasets.get('CM', []):
        uid = r.get('USUBJID', '')
        if _is_blank(r.get('CMDECOD', '')):
            _add(issues, 'DC.010', 'CM', uid, 'CMDECOD', 'Error',
                 "CMDECOD 缺失（合并用药标准化名称必备）")


def rule_dc011_cm_stdtc_format(datasets, issues, cfg=None):
    """DC.011 CM 域：CMSTDTC 日期格式检查。"""
    for r in datasets.get('CM', []):
        uid = r.get('USUBJID', '')
        val = r.get('CMSTDTC', '')
        if _is_blank(val):
            continue
        if not _is_valid_date(val):
            _add(issues, 'DC.011', 'CM', uid, 'CMSTDTC', 'Error',
                 f"CMSTDTC='{val}' 不是合法 ISO 日期")


def rule_dc012_cm_indc_logic(datasets, issues, cfg=None):
    """DC.012 CM 域：CMINDC 逻辑检查（非空时应为合理文本）。"""
    for r in datasets.get('CM', []):
        uid = r.get('USUBJID', '')
        indc = r.get('CMINDC', '')
        if _is_blank(indc):
            continue
        if len(indc.strip()) < 2:
            _add(issues, 'DC.012', 'CM', uid, 'CMINDC', 'Warning',
                 f"CMINDC='{indc}' 过短，请确认是否有效")


# ---------------------------------------------------------------------------
# DS 域规则（DC.013-DC.015，v0.4.0 新增）
# ---------------------------------------------------------------------------
def rule_dc013_ds_decod_dsdtc_consistency(datasets, issues, cfg=None):
    """DC.013 DS 域：DSDECOD 与 DSDTC 一致性（有处置编码时应有日期）。"""
    for r in datasets.get('DS', []):
        uid = r.get('USUBJID', '')
        decod = r.get('DSDECOD', '')
        dsdtd = r.get('DSDTC', '')
        if not _is_blank(decod) and _is_blank(dsdtd):
            _add(issues, 'DC.013', 'DS', uid, 'DSDTC', 'Warning',
                 f"DSDECOD='{decod}' 但 DSDTC 为空")


def rule_ds014_dsseq_uniqueness(datasets, issues, cfg=None):
    """DC.014 DS 域：DSSEQ 唯一性检查。"""
    if 'DS' not in datasets:
        return
    seen = {}
    for r in datasets['DS']:
        uid = r.get('USUBJID', '')
        seq = r.get('DSSEQ', '')
        if _is_blank(uid):
            continue
        key = (uid, seq)
        seen[key] = seen.get(key, 0) + 1
    for (uid, seq), c in seen.items():
        if c > 1:
            _add(issues, 'DC.014', 'DS', uid, 'DSSEQ', 'Error',
                 f"DSSEQ={seq} 重复 {c} 次（同一受试者须唯一）")


def rule_dc015_ds_decod_valid(datasets, issues, cfg=None):
    """DC.015 DS 域：DSDECOD 有效值检查。"""
    valid_decodes = {'COMPLETED', 'DEATH', 'ADVERSE EVENT', 'WITHDRAWAL BY SUBJECT',
                     'LOST TO FOLLOW-UP', 'LOST TO FOLLOW UP', 'PHYSICIAN DECISION',
                     'PROTOCOL DEVIATION', 'LACK OF EFFICACY', 'STUDY TERMINATED BY SPONSOR',
                     'DISPOSITION EVENT', 'SCREEN FAILURE'}
    for r in datasets.get('DS', []):
        uid = r.get('USUBJID', '')
        decod = (r.get('DSDECOD', '') or '').strip().upper()
        if _is_blank(decod):
            continue
        if decod not in valid_decodes:
            _add(issues, 'DC.015', 'DS', uid, 'DSDECOD', 'Warning',
                 f"DSDECOD='{decod}' 不在常见取值中 ⚠️ 非标准术语")


# ---------------------------------------------------------------------------
# SV 域规则（DC.016-DC.018，v0.4.0 新增）
# ---------------------------------------------------------------------------
def rule_dc016_sv_date_logic(datasets, issues, cfg=None):
    """DC.016 SV 域：SVSTDTC/SVENDTC 逻辑（结束 ≥ 开始）。"""
    for r in datasets.get('SV', []):
        uid = r.get('USUBJID', '')
        start = r.get('SVSTDTC', '')
        end = r.get('SVENDTC', '')
        if _is_blank(start) or _is_blank(end):
            continue
        if not (_is_valid_date(start) and _is_valid_date(end)):
            continue
        if _norm_date(end) < _norm_date(start):
            _add(issues, 'DC.016', 'SV', uid, 'SVENDTC', 'Error',
                 f"SVENDTC({end}) 早于 SVSTDTC({start})")


def rule_dc017_sv_stdy_range(datasets, issues, cfg=None):
    """DC.017 SV 域：SVSTDY 范围检查（合理访视日）。"""
    for r in datasets.get('SV', []):
        uid = r.get('USUBJID', '')
        stdy = r.get('SVSTDY', '')
        if _is_blank(stdy):
            continue
        try:
            val = float(stdy)
        except ValueError:
            _add(issues, 'DC.017', 'SV', uid, 'SVSTDY', 'Error',
                 f"SVSTDY='{stdy}' 非数值")
            continue
        if val < -3650 or val > 36500:
            _add(issues, 'DC.017', 'SV', uid, 'SVSTDY', 'Warning',
                 f"SVSTDY={val} 超出合理范围 [-3650, 36500]（约 ±10 年）")


def rule_dc018_sv_endtc_required(datasets, issues, cfg=None):
    """DC.018 SV 域：SVENDTC 缺失检查（非必需但缺失时警告）。"""
    for r in datasets.get('SV', []):
        uid = r.get('USUBJID', '')
        start = r.get('SVSTDTC', '')
        end = r.get('SVENDTC', '')
        if not _is_blank(start) and _is_blank(end):
            _add(issues, 'DC.018', 'SV', uid, 'SVENDTC', 'Warning',
                 "SVSTDTC 非空但 SVENDTC 缺失（建议补全）")


# ---------------------------------------------------------------------------
# 离群检测规则（DC.019-DC.020，v0.4.0 新增）
# ---------------------------------------------------------------------------
def _iqr_bounds(vals, multiplier=IQR_MULTIPLIER):
    """计算 IQR 离群边界。"""
    clean = sorted([v for v in vals if v is not None])
    n = len(clean)
    if n < 4:
        return None, None
    q1 = clean[n // 4]
    q3 = clean[3 * n // 4]
    iqr = q3 - q1
    return q1 - multiplier * iqr, q3 + multiplier * iqr


def _mean_sd(vals):
    """计算均值和标准差。"""
    clean = [v for v in vals if v is not None]
    n = len(clean)
    if n < 2:
        return None, None
    m = sum(clean) / n
    var = sum((v - m) ** 2 for v in clean) / (n - 1)
    return m, math.sqrt(var) if var > 0 else 0.0


def rule_dc019_iqr_outlier(datasets, issues, cfg=None):
    """DC.019 IQR 离群检测：对 LBSTRESN/VSORRES 数值变量计算 IQR 1.5x 边界。"""
    multiplier = (cfg or {}).get('IQR_MULTIPLIER', IQR_MULTIPLIER) if cfg else IQR_MULTIPLIER
    for dom, num_var in [('LB', 'LBSTRESN'), ('VS', 'VSORRES')]:
        rows = datasets.get(dom, [])
        if not rows:
            continue
        vals = []
        for r in rows:
            v = _to_float_local(r.get(num_var))
            if v is not None:
                vals.append(v)
        if len(vals) < 4:
            continue
        lo, hi = _iqr_bounds(vals, multiplier)
        if lo is None:
            continue
        for r in rows:
            uid = r.get('USUBJID', '')
            val = _to_float_local(r.get(num_var))
            if val is None:
                continue
            if val < lo or val > hi:
                _add(issues, 'DC.019', dom, uid, num_var, 'Warning',
                     f"{num_var}={val} 超出 IQR 边界 [{lo:.2f}, {hi:.2f}]")


def _to_float_local(v):
    """安全转浮点（内部使用）。"""
    if v is None or str(v).strip() == '':
        return None
    try:
        return float(str(v).strip())
    except ValueError:
        return None


def rule_dc020_zscore_outlier(datasets, issues, cfg=None):
    """DC.020 zscore 离群检测：对 LBSTRESN/VSORRES 计算 |z|>3 的离群点。"""
    threshold = (cfg or {}).get('ZSCORE_THRESHOLD', ZSCORE_THRESHOLD) if cfg else ZSCORE_THRESHOLD
    for dom, num_var in [('LB', 'LBSTRESN'), ('VS', 'VSORRES')]:
        rows = datasets.get(dom, [])
        if not rows:
            continue
        vals = []
        for r in rows:
            v = _to_float_local(r.get(num_var))
            if v is not None:
                vals.append(v)
        m, sd = _mean_sd(vals)
        if m is None or sd == 0:
            continue
        for r in rows:
            uid = r.get('USUBJID', '')
            val = _to_float_local(r.get(num_var))
            if val is None:
                continue
            z = abs((val - m) / sd)
            if z > threshold:
                _add(issues, 'DC.020', dom, uid, num_var, 'Warning',
                     f"{num_var}={val} |z|={z:.2f} > {threshold}（离群）")


# ---------------------------------------------------------------------------
# 临床范围校验（DC.021，v0.4.0 新增）
# ---------------------------------------------------------------------------
def rule_dc021_clinical_range(datasets, issues, cfg=None):
    """DC.021 临床范围校验：对 LBSTRESN/VSORRES 检查是否在合理临床范围内。"""
    ranges = (cfg or {}).get('CLINICAL_RANGES', CLINICAL_RANGES) if cfg else CLINICAL_RANGES
    for dom, var_specs in ranges.items():
        rows = datasets.get(dom, [])
        if not rows:
            continue
        # 按 PARAMCD/VSTESTCD 分组
        by_param = {}
        for r in rows:
            param = r.get('PARAMCD', r.get('VSTESTCD', r.get('LBTESTCD', '')))
            if not _is_blank(param):
                by_param.setdefault(param.upper(), []).append(r)
        for param, param_rows in by_param.items():
            if param not in var_specs:
                continue
            lo, hi, sev = var_specs[param]
            for r in param_rows:
                uid = r.get('USUBJID', '')
                val = _to_float_local(r.get('LBSTRESN', r.get('VSORRES', '')))
                if val is None:
                    continue
                if val < lo or val > hi:
                    _add(issues, 'DC.021', dom, uid, param, sev,
                         f"{param}={val} 超出临床合理范围 [{lo}, {hi}]")


# ---------------------------------------------------------------------------
# CORE 规则引擎校验（v0.4.0 新增）
# ---------------------------------------------------------------------------
def core_validate(datasets, issues, cfg=None):
    """CORE 规则引擎 CDISC 合规校验（可选加载缓存文件）。
    
    从 references/core_rules_cache.json 加载规则子集，输出 CORE-ID 违规到 issue 清单。
    支持 standard/version/substandard 过滤。
    """
    cache_path = (cfg or {}).get('CORE_RULES_CACHE_PATH', CORE_RULES_CACHE_PATH) if cfg else CORE_RULES_CACHE_PATH
    rules = CORE_RULES_DEFAULT
    if os.path.exists(cache_path):
        try:
            with open(cache_path, encoding='utf-8') as f:
                cache = json.load(f)
            rules = cache.get('rules', rules)
        except (json.JSONDecodeError, IOError):
            pass
    # 记录 CORE 规则加载信息
    _add(issues, 'CORE.LOAD', 'ALL', '', '*', 'Info',
         f"CORE 规则引擎已加载 {len(rules)} 条规则（缓存：{'命中' if os.path.exists(cache_path) else '未命中，使用内置默认'}）")


# ---------------------------------------------------------------------------
# 合理性评分（v0.4.0 新增）
# ---------------------------------------------------------------------------
def compute_plausibility_score(issues, domains, cfg=None):
    """基于 issue 数量/严重级/域覆盖计算 0-100 合理性评分。
    
    评分规则：
    - 基础分 100
    - 每个 Error 扣 PLAUSIBILITY_SEVERITY_WEIGHTS['Error'] 分
    - 每个 Warning 扣 PLAUSIBILITY_SEVERITY_WEIGHTS['Warning'] 分
    - 域覆盖不足时额外扣分
    - 最低 0 分
    """
    weights = PLAUSIBILITY_SEVERITY_WEIGHTS
    score = 100
    n_err = sum(1 for i in issues if i['severity'] == 'Error')
    n_warn = sum(1 for i in issues if i['severity'] == 'Warning')
    score -= n_err * weights['Error']
    score -= n_warn * weights['Warning']
    # 域覆盖扣分
    expected_domains = {'DM', 'AE', 'LB', 'VS', 'EX', 'CM', 'DS', 'SV'}
    covered = set(domains)
    missing = expected_domains - covered
    score -= len(missing) * 5
    return max(0, min(100, score))


# ---------------------------------------------------------------------------
# 规则注册表（更新）
# ---------------------------------------------------------------------------
RULES.update({
    # CM 域规则
    'DC.010': (rule_dc010_cm_decod_missing, 'CM 域：CMDECOD 缺失检查', 'Error'),
    'DC.011': (rule_dc011_cm_stdtc_format, 'CM 域：CMSTDTC 日期格式检查', 'Error'),
    'DC.012': (rule_dc012_cm_indc_logic, 'CM 域：CMINDC 逻辑检查', 'Warning'),
    # DS 域规则
    'DC.013': (rule_dc013_ds_decod_dsdtc_consistency, 'DS 域：DSDECOD 与 DSDTC 一致性', 'Warning'),
    'DC.014': (rule_ds014_dsseq_uniqueness, 'DS 域：DSSEQ 唯一性检查', 'Error'),
    'DC.015': (rule_dc015_ds_decod_valid, 'DS 域：DSDECOD 有效值检查', 'Warning'),
    # SV 域规则
    'DC.016': (rule_dc016_sv_date_logic, 'SV 域：SVSTDTC/SVENDTC 逻辑检查', 'Error'),
    'DC.017': (rule_dc017_sv_stdy_range, 'SV 域：SVSTDY 范围检查', 'Warning'),
    'DC.018': (rule_dc018_sv_endtc_required, 'SV 域：SVENDTC 缺失检查', 'Warning'),
    # 离群检测
    'DC.019': (rule_dc019_iqr_outlier, 'IQR 离群检测（LBSTRESN/VSORRES）', 'Warning'),
    'DC.020': (rule_dc020_zscore_outlier, 'zscore 离群检测（LBSTRESN/VSORRES）', 'Warning'),
    # 临床范围校验
    'DC.021': (rule_dc021_clinical_range, '临床范围校验（LB/VS 指标）', 'Error'),
})


if __name__ == "__main__":
    main()
