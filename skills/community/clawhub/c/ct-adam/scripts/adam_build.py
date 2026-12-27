#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
adam_build.py -- ct-adam 本地 ADaM 推导引擎（B 档·本地·不向不可控第三方外传）

真实实现（v0.2.0）：
  默认用确定性 Python 引擎推导标准 ADSL 变量（筛选/随机/完成/分析集划分/
  基线/时间线），零外部依赖、可复现、可测。
  可选 admiral R 引擎见 scripts/templates/adam_basic.R（需安装 admiral，
  提供更规范的 derive_* 工厂方法）。

v0.3.0 新增：
  build_bds() —— 事件级分析数据集的确定性 Python 推导（U3 落地）：
  OCCDS 的 ADAE + BDS 的 ADLB / ADVS，派生 PARAM / PARAMCD / AVAL / AVISIT /
  ABLFL / BASE / CHG / PCHG / ADY / TRTEMFL 等 ADaMIG v1.1 核心变量，
  直接供 ct-tlf / ct-analysis 消费。同样零外部依赖、可复现、可测。

v0.5.0 新增（SAP 口径开关，默认值保持向后兼容）：
  --adsl-population       ADSL 受试者集合口径（ALL/SAFFL/ITT/FAS/PPS）
  --ae-window-days        TRTEMFL 上限窗口（末次给药 + N 天）
  --ae-partial-date-impute AE 起始日部分日期口径（none / day-first，后者置 ASTDTF='D'）
  三个开关均写入 build_manifest.json 的 buildOptions，repro-check 同步透传。

所有文件路径经白名单校验，杜绝注入 / RCE。
"""
import os
import sys
import csv
import argparse
import datetime
import re

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

# 精简安全基元（与 ct-base r_libs._SAFE_PATH_RE 同源，避免硬依赖）
_SAFE_PATH_RE = re.compile(r'^[A-Za-z0-9_./:\\$\-]+$')  # $: 放行 UNC 管理共享形态 (\\server\c$\...)

R_PKGS = ["admiral", "metacore", "metatools", "xportr", "haven"]

# 引擎版本（§22.5 ALCOA+ / §22.3 可复现性 manifest 用；变更推导逻辑时必须递增）
_ENGINE_VERSION = '0.5.0'

# 标准工件版本 pin（ct-base §22.4；清单见 references/adam_version_pin.json）
_VERSION_PIN_PATH = os.path.join(HERE, '..', 'references', 'adam_version_pin.json')


def load_version_pin():
    """加载标准工件版本 pin 清单（ct-base §22.4）。

    返回 {pinDate, standards:[{name,version,type,...}]}；清单缺失时返回
    {'pinDate': None, 'standards': []} 并在 manifest 中如实标注 unPinned。
    """
    import json
    try:
        with open(_VERSION_PIN_PATH, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {'pinDate': None, 'standards': [], '_unPinned': True}


def _process_definition_version():
    """processDefinitionVersion 组合指纹（ct-base §22.5 ALCOA+）。

    引擎版本 + 版本 pin 日期 + ADaMIG 版本组合；同一指纹 + 同输入 ⇒ 产物逐字节一致。
    """
    pin = load_version_pin()
    adamig = next((s['version'] for s in pin.get('standards', [])
                   if s.get('name') == 'ADaMIG'), 'unknown')
    pin_date = pin.get('pinDate') or 'unPinned'
    return f'ct-adam@{_ENGINE_VERSION}|adamig@{adamig}|pin@{pin_date}'

# ADSL 标准输出字段（ADaMIG v1.1 核心变量）
ADSL_FIELDS = [
    'USUBJID', 'SUBJID', 'SITEID', 'ARM', 'ARMCD',
    'AGE', 'AGEGR1', 'SEX', 'RACE', 'ETHNIC',
    'TRT01P', 'TRT01A', 'RANDDT', 'TRTSDT', 'TRTEDT',
    'SAFFL', 'RANDFL', 'COMPFL', 'ITTFL', 'FASFL', 'PPSFL',
    'TRACE',
]

# ---------------------------------------------------------------------------
# OCCDS / BDS 标准输出字段（ADaMIG v1.1 §4 OCCDS、§3 BDS 核心变量）
# ---------------------------------------------------------------------------
# ADAE = OCCDS（事件发生记录，非参数化重复测量）。
# ⚠️ 官方核实：PARAM / PARAMCD / AVAL 在 ADaMIG v1.1 中属 BDS 变量类，OCCDS 并不
#    强制。此处按「AE 发生数」把每条事件参数化（PARAMCD=AEOCCUR、AVAL=1），是为让
#    下游 ct-tlf / ct-analysis 用同一套 PARAM/AVAL 接口统一计数；若申报包要求严格
#    OCCDS 结构，请对照 ADaMIG v1.1 §4 与 Define-XML v2.1 def:Subclass 核实后裁剪。
ADAE_FIELDS = [
    'STUDYID', 'USUBJID', 'TRTA', 'TRTP', 'SAFFL',
    'PARAM', 'PARAMCD', 'AVAL', 'AVALC',
    'AETERM', 'AEDECOD', 'AEBODSYS',
    'AESEV', 'ASEV', 'ASEVN', 'AESER', 'AEREL', 'AEACN',
    # AESTDTC / AEENDTC 为 SDTM 源值原样保留（ADaMIG 可追溯性要求：分析用 ASTDT/AENDT
    # 与其来源并存，便于审阅方回溯）；ASTDT/AENDT 为解析后的分析日期。
    # ASTDTF 为分析起始日插补标志：仅当启用 --ae-partial-date-impute day-first
    # 并对 YYYY-MM 补当月 01 日时置 'D'（ADaMIG v1.1 §4：插补须可追溯）。
    'AESTDTC', 'AEENDTC', 'ASTDT', 'ASTDTF', 'AENDT', 'ADY', 'TRTEMFL',
    'AOCCFL', 'AOCCSFL', 'AOCCPFL', 'ANL01FL',
    'SRCDOM', 'SRCSEQ', 'TRACE',
]

# ADLB / ADVS = BDS（Basic Data Structure，参数化重复测量）。
_BDS_FIELDS = [
    'STUDYID', 'USUBJID', 'TRTA', 'TRTP', 'SAFFL',
    'PARAM', 'PARAMCD', 'PARAMN', 'AVAL', 'AVALC',
    'AVISIT', 'AVISITN', 'ADT', 'ADY',
    'ABLFL', 'BASE', 'BASEC', 'BASETYPE', 'CHG', 'PCHG',
    'ANRIND', 'ANL01FL', 'SRCDOM', 'SRCSEQ', 'TRACE',
]
ADLB_FIELDS = list(_BDS_FIELDS)
ADVS_FIELDS = list(_BDS_FIELDS)

# ---------------------------------------------------------------------------
# ADTTE 时间-事件数据集输出字段（ADaMIG v1.1 §6）
# ---------------------------------------------------------------------------
ADTTE_FIELDS = [
    'STUDYID', 'USUBJID', 'TRTA', 'TRTP', 'SAFFL',
    'PARAM', 'PARAMCD', 'START', 'STOP', 'TTE',
    'CNSR', 'EVNT', 'CNSDT', 'EVNTDT',
    'SRCDOM', 'SRCSEQ', 'TRACE',
]

BDS_DATASETS = ('ADAE', 'ADLB', 'ADVS')
DATASET_FIELDS = {
    'ADSL': ADSL_FIELDS, 'ADAE': ADAE_FIELDS,
    'ADLB': ADLB_FIELDS, 'ADVS': ADVS_FIELDS, 'ADTTE': ADTTE_FIELDS,
}

ADTTE_PARAMS = (
    ('OST', 'Overall Survival'),
    ('PFS', 'Progression-Free Survival'),
    ('DFS', 'Disease-Free Survival'),
)

# 死亡事件关键词（用于从 AE 中识别死亡事件）
_DEATH_TERMS = ('DEATH', 'DEAD', 'DIED', 'FATAL', 'EXITUS')

# ADaMIG v1.1 §4：ASEVN 为 AESEV 的分析用数值化（供严重程度排序 / 取最重事件）。
_ASEV_N = {'MILD': 1, 'MODERATE': 2, 'SEVERE': 3}

# 源域列别名（大小写不敏感）。首项为 SDTM 变量名自身，故 ct-sdtm 产物可直接透传；
# 兼容 SDTMIG 的 --DTC 与 ct-sdtm 现用的 --STDAT 两种日期命名。
AE_COLMAP = {
    'USUBJID': ['usubjid', 'subjid'],
    'STUDYID': ['studyid', 'study'],
    'AETERM': ['aeterm', 'term', 'event'],
    'AEDECOD': ['aedecod', 'decod', 'pt', 'aellt', 'llt'],
    'AEBODSYS': ['aebodsys', 'bodsys', 'soc', 'aecat'],
    'AESEV': ['aesev', 'severity', 'sev'],
    'AESER': ['aeser', 'serious'],
    'AEREL': ['aerel', 'related', 'relation', 'causality'],
    'AEACN': ['aeacn', 'action'],
    'ASTDT': ['astdt', 'aestdtc', 'aestdat', 'ae_start', 'startdt', 'onset'],
    'AENDT': ['aendt', 'aeendtc', 'aeendat', 'ae_end', 'enddt'],
    'SEQ': ['aeseq', 'seq'],
}
LB_COLMAP = {
    'USUBJID': ['usubjid', 'subjid'],
    'STUDYID': ['studyid', 'study'],
    'TEST': ['lbtest', 'test', 'analyte'],
    'TESTCD': ['lbtestcd', 'testcd'],
    'ORRES': ['lborres', 'result', 'value'],
    'STRESN': ['lbstresn', 'stresn'],
    'STRESC': ['lbstresc', 'stresc'],
    'UNIT': ['lbstresu', 'lborresu', 'unit'],
    'DTC': ['lbdtc', 'lbstdat', 'lb_date', 'collectdt', 'drawdt', 'dtc'],
    'BLFL': ['lblobxfl', 'lbblfl', 'baseline_fl'],
    'NRIND': ['lbnrind', 'nrind'],
    'VISIT': ['avisit', 'visit'],
    'VISITNUM': ['avisitn', 'visitnum'],
    'SEQ': ['lbseq', 'seq'],
}
VS_COLMAP = {
    'USUBJID': ['usubjid', 'subjid'],
    'STUDYID': ['studyid', 'study'],
    'TEST': ['vstest', 'test', 'vital'],
    'TESTCD': ['vstestcd', 'testcd'],
    'ORRES': ['vsorres', 'result', 'value'],
    'STRESN': ['vsstresn', 'stresn'],
    'STRESC': ['vsstresc', 'stresc'],
    'UNIT': ['vsstresu', 'vsunit', 'unit'],
    'DTC': ['vsdtc', 'vsstdat', 'vs_date', 'measure_dt', 'dtc'],
    'BLFL': ['vsblfl', 'baseline_fl'],
    'NRIND': ['vsnrind', 'nrind'],
    'VISIT': ['avisit', 'visit'],
    'VISITNUM': ['avisitn', 'visitnum'],
    'SEQ': ['vsseq', 'seq'],
}

# ADRS（肿瘤反应）源域列别名（RS/TR 域）
RS_COLMAP = {
    'USUBJID': ['usubjid', 'subjid'],
    'STUDYID': ['studyid', 'study'],
    'TEST': ['rstest', 'trtest', 'test', 'response'],
    'TESTCD': ['rstestcd', 'trtestcd', 'testcd'],
    'ORRES': ['rsorres', 'trorres', 'result', 'value'],
    'STRESN': ['rsstresn', 'trstresn', 'stresn'],
    'STRESC': ['rsstresc', 'trstresc', 'stresc', 'rsdecod', 'trdecod'],
    'DTC': ['rsdtc', 'trdtc', 'rsstdat', 'tr_date', 'eval_dt'],
    'VISIT': ['avisit', 'visit'],
    'VISITNUM': ['avisitn', 'visitnum'],
    'SEQ': ['rsseq', 'trseq', 'seq'],
}

# ADRS 标准输出字段（肿瘤反应 BDS）
ADRS_FIELDS = list(_BDS_FIELDS)


def _check_path(p, label):
    if not _SAFE_PATH_RE.match(p):
        sys.exit(f"[拒绝] {label} 路径含非法字符：{p}")
    return p


def _read_csv(path):
    with open(path, newline='', encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


#: CLI 输入格式优先级（CSV 优先，保持既有行为；二进制走家族共享 dataset_viewer）
_INPUT_EXT = ('.csv', '.txt', '.tsv', '.xpt', '.v8xpt', '.sas7bdat')


def _resolve_input(directory, stem):
    """在目录下按优先级找域文件（stem 如 `sdtm_dm`）；找不到返回 None。"""
    for ext in _INPUT_EXT:
        p = os.path.join(directory, stem + ext)
        if os.path.isfile(p):
            return p
    return None


def _read_dataset(path):
    """读 CLI 输入数据集：CSV 走零依赖基元；XPT/SAS7BDAT 走家族共享语义层。

    二进制分支依赖 dataset_viewer（pandas/pyreadstat）；缺依赖时明确报错退出，
    不静默降级为「跳过该域」——缺域会导致推导结果静默错误，属 fail-closed 红线。
    """
    ext = os.path.splitext(str(path))[1].lower()
    if ext in ('.csv', '.txt', '.tsv'):
        return _read_csv(path)
    try:
        import dataset_viewer as dv
    except ImportError as exc:
        sys.exit(f"[错误] 读取二进制数据集 {path} 需要 dataset_viewer（pandas/pyreadstat）：{exc}；"
                 f"请安装依赖或改用 CSV 输入。")
    try:
        return dv.load_rows(path)
    except Exception as exc:  # noqa: BLE001
        sys.exit(f"[错误] 读取二进制数据集 {path} 失败：{type(exc).__name__}: {exc}")


def _write_csv(path, rows, fieldnames):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            w.writerow(r)


def _is_blank(v):
    return v is None or str(v).strip() == '' or str(v).strip().upper() in ('NA', 'N/A', 'NULL', 'NAN')


def _is_number(v):
    """与 ct-sdtm sdtm_build._is_number 同源，避免跨技能硬依赖。"""
    try:
        float(str(v).strip())
        return True
    except (TypeError, ValueError):
        return False


def _num(v):
    """转为 float；非数值 / 空白返回 None（ADaM 缺失以 None 表达，写出为空串）。"""
    if _is_blank(v) or not _is_number(v):
        return None
    return float(str(v).strip())


def _round(v, nd=6):
    """收敛二进制浮点噪声（如 0.1+0.2）。None 透传。"""
    return None if v is None else round(v, nd)


def _out(v):
    """数值/None → CSV 友好值：None 写空串，其余原样（DictWriter 自行 str 化）。"""
    return '' if v is None else v


def _resolve(row, colmap):
    """将源域行按列别名映射解析为 {规范名: value}。

    与 ct-sdtm sdtm_build._resolve 同源：大小写不敏感、跳过空白值、命中首个别名即止。
    """
    low = {k.lower(): v for k, v in row.items()}
    out = {}
    for var, aliases in colmap.items():
        for a in aliases:
            key = a.lower()
            if key in low and not _is_blank(low[key]):
                out[var] = low[key]
                break
    return out


def _derive_paramcd(param):
    """ADaMIG v1.1：PARAMCD 须唯一、≤8 字符字母数字（与 SDTM --TESTCD 同构）。"""
    t = re.sub(r'[^A-Za-z0-9]', '', (param or '').strip().upper())
    return t[:8]


_DATE_RE = re.compile(r'^(\d{4})[-/]?(\d{2})[-/]?(\d{2})')


def _parse_date(v):
    """解析 ISO 8601 日期（YYYY-MM-DD / YYYY/MM/DD / YYYYMMDD，含带时间部分）。

    ⚠️ 官方核实：部分日期（仅年 / 年月）一律返回 None —— ADaMIG 要求日期填补
    （imputation）必须有 SAP 明文规则，本引擎拒绝隐式填补，宁缺勿造。
    """
    if _is_blank(v):
        return None
    m = _DATE_RE.match(str(v).strip())
    if not m:
        return None
    try:
        return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def _fmt_date(d):
    return d.isoformat() if d else ''


def _ady(adt, trtsdt):
    """ADaMIG v1.1：相对研究日 ADY，以首次给药日为第 1 天，无第 0 天。

    ADT >= TRTSDT → (ADT - TRTSDT) + 1；ADT < TRTSDT → (ADT - TRTSDT)。
    任一日期缺失返回 None。
    """
    if adt is None or trtsdt is None:
        return None
    delta = (adt - trtsdt).days
    return delta + 1 if delta >= 0 else delta


def _ord_key(adt, seq):
    """记录时序排序键：有日期者在前按日期，缺日期者殿后按 --SEQ（确定性、可复现）。"""
    if adt is None:
        return (1, 0, seq)
    return (0, adt.toordinal(), seq)


def _age_bucket(age):
    """ADaMIG v1.1 推荐年龄分组：<18 / 18-64 / 65-74 / >=75。"""
    try:
        a = int(float(age))
    except (TypeError, ValueError):
        return ''
    if a < 18:
        return '<18'
    if a < 65:
        return '18-64'
    if a < 75:
        return '65-74'
    return '>=75'


# ---------------------------------------------------------------------------
# ADSL 受试者集合口径（ADaMIG v1.1 §2：ADSL 装载进入分析人群的受试者）
# 口径本身由 SAP 规定，引擎不预设：'ALL' 为不过滤（向后兼容）。
# ---------------------------------------------------------------------------
ADSL_POPULATIONS = ('ALL', 'SAFFL', 'ITT', 'FAS', 'PPS')
_ADSL_POP_FLAG = {'ALL': None, 'SAFFL': 'SAFFL', 'ITT': 'ITTFL',
                  'FAS': 'FASFL', 'PPS': 'PPSFL'}

# ADAE 分析起始日部分日期插补口径（ADaMIG v1.1 §4；口径由 SAP 规定）：
#   'none'      —— 部分日期留空、TRTEMFL 留空（默认，不猜测）
#   'day-first' —— 仅对 YYYY-MM 补当月 01 日并置 ASTDTF='D'；YYYY 不补（不猜测月份）
AE_PARTIAL_DATE_IMPUTE = ('none', 'day-first')


def build_adsl(dm_rows, ex_rows=None, ae_rows=None, population='ALL'):
    """从 SDTM DM/EX/AE 推导标准 ADSL（受试者水平分析数据集）。

    推导规则（对照 admiral::derive_vars_* 家族语义）：
      - SAFFL   : 安全人群 = 接受过研究的受试者（EX 有给药记录）→ 'Y'/'N'
      - RANDFL  : 随机化标志 = RANDDT 非空 → 'Y'/'N'
      - COMPFL  : 完成标志 = TRTEDT 非空（近似"完成治疗"）→ 'Y'/'N'
      - ITTFL   : 意向治疗人群 = SAFFL（ITT 通常以安全人群为基）
      - FASFL   : 全分析集 = SAFFL（FAS 通常等同安全人群）
      - PPSFL   : 符合方案集 = COMPFL=='Y' & SAFFL=='Y'
      - TRT01P/A: 计划/实际治疗组，优先取 EX，回退 DM.ARM
      - AGEGR1  : 年龄分组（见 _age_bucket）
      - 时间线  : RANDDT / TRTSDT / TRTEDT 透传（优先 DM，EX 回退）

    参数：
      population : ADSL 受试者集合口径（见 ADSL_POPULATIONS）。ADaM ADSL 应只装载
                   进入分析人群的受试者；具体口径由 SAP 规定。'ALL'（默认）= 不过滤，
                   保留源 DM 全量（向后兼容，适用于 DM 本身仅含入组受试者或 SDTM 缺 EX 的
                   场景）；'SAFFL'/'ITT'/'FAS'/'PPS' = 仅保留对应人群标志为 'Y' 的受试者。
                   若过滤后为空，回退全量并在 stderr 告警（避免产出空 ADSL 而静默失败）。
    """
    ex_subj = {r.get('USUBJID'): r for r in (ex_rows or [])}

    rows = []
    for d in dm_rows:
        uid = d.get('USUBJID', '')
        ex = ex_subj.get(uid, {})

        saffl = 'Y' if uid in ex_subj else 'N'
        randdt = d.get('RANDDT', '')
        randfl = 'Y' if not _is_blank(randdt) else 'N'
        trtedt = d.get('TRTEDT', ex.get('TRTEDT', ''))
        compfl = 'Y' if not _is_blank(trtedt) else 'N'
        ittfl = saffl
        fasfl = saffl
        ppsfl = 'Y' if (compfl == 'Y' and saffl == 'Y') else 'N'

        trt01p = ex.get('TRT01P', d.get('ARM', ''))
        trt01a = ex.get('TRT01A', d.get('ARM', ''))

        age = d.get('AGE', '')
        row = {
            'USUBJID': uid,
            'SUBJID': d.get('SUBJID', ''),
            'SITEID': d.get('SITEID', ''),
            'ARM': d.get('ARM', ''),
            'ARMCD': d.get('ARMCD', ''),
            'AGE': age,
            'AGEGR1': _age_bucket(age),
            'SEX': d.get('SEX', ''),
            'RACE': d.get('RACE', ''),
            'ETHNIC': d.get('ETHNIC', ''),
            'TRT01P': trt01p,
            'TRT01A': trt01a,
            'RANDDT': randdt,
            'TRTSDT': d.get('TRTSDT', ex.get('TRTSDT', '')),
            'TRTEDT': trtedt,
            'SAFFL': saffl,
            'RANDFL': randfl,
            'COMPFL': compfl,
            'ITTFL': ittfl,
            'FASFL': fasfl,
            'PPSFL': ppsfl,
            'TRACE': derive_trace(['SAFFL', 'RANDFL', 'COMPFL', 'ITTFL', 'FASFL', 'PPSFL'],
                                  'ADSL.001', 'ADSL population flags derivation'),
        }
        rows.append(row)

    # ---- 受试者集合过滤（口径见 ADSL_POPULATIONS）----
    pop = str(population or 'ALL').strip().upper()
    if pop not in _ADSL_POP_FLAG:
        raise ValueError(f"未知 ADSL 人群口径：{population!r}"
                         f"（可选 {'/'.join(ADSL_POPULATIONS)}）")
    pop_flag = _ADSL_POP_FLAG[pop]
    if pop_flag:
        kept = [r for r in rows if str(r.get(pop_flag, '')).strip().upper() == 'Y']
        if not kept and rows:
            print(f"[警告] ADSL 人群口径 {pop}（{pop_flag}='Y'）过滤后无受试者，"
                  f"已回退源 DM 全量 {len(rows)} 条；请核对 DM/EX 是否缺失给药记录",
                  file=sys.stderr)
        else:
            rows = kept
    return rows, ADSL_FIELDS


# ===========================================================================
# U3 —— BDS / OCCDS 事件级分析数据集（ADaMIG v1.1 §3 / §4）
#
# §17.4 Thin/Thick 分层：以下为「厚」领域规则层（纯函数、无 I/O、可单测）；
# 读写仍走上方「薄」I/O 基元（_read_csv / _write_csv）。
# 基线判定规则的规范来源：references/baseline-extraction.md PART A §1–§4。
# ===========================================================================
def _adsl_index(adsl_rows):
    """ADSL → {USUBJID: {trtsdt, trtedt, trta, trtp, saffl}}，供事件级数据集回挂受试者属性。"""
    idx = {}
    for r in (adsl_rows or []):
        uid = (r.get('USUBJID') or '').strip()
        if not uid:
            continue
        idx[uid] = {
            'trtsdt': _parse_date(r.get('TRTSDT', '')),
            'trtedt': _parse_date(r.get('TRTEDT', '')),
            'trta': r.get('TRT01A', '') or r.get('ARM', ''),
            'trtp': r.get('TRT01P', '') or r.get('ARM', ''),
            'saffl': r.get('SAFFL', ''),
        }
    return idx


def _subj_attrs(adsl_idx, uid):
    return adsl_idx.get(uid, {'trtsdt': None, 'trtedt': None,
                              'trta': '', 'trtp': '', 'saffl': ''})


def _parse_astdt(value, partial_date_impute='none'):
    """解析 AD AE 分析起始日 → (date|None, 是否经过插补)。

    完整日期直接解析；部分日期按口径处理：
      'none'      —— 返回 (None, False)，下游 TRTEMFL/ADY 留空（不猜测）；
      'day-first' —— 仅 YYYY-MM 补当月 01 日（返回插补标记 True）；
                     YYYY 不补（月份未知，补 1 月属于猜测）。
    插补口径须由 SAP 规定，引擎只提供开关、不预设默认。
    """
    d = _parse_date(value)
    if d is not None:
        return d, False
    if str(partial_date_impute or 'none').strip().lower() == 'day-first':
        m = re.match(r'^(\d{4})-(\d{1,2})$', str(value or '').strip())
        if m:
            year, month = int(m.group(1)), int(m.group(2))
            if 1 <= month <= 12:
                try:
                    return datetime.date(year, month, 1), True
                except ValueError:      # 年份越界等非法值
                    return None, False
    return None, False


def build_adae(ae_rows, adsl_idx, ae_window_days=None,
               partial_date_impute='none'):
    """SDTM AE → ADAE（OCCDS，ADaMIG v1.1 §4）。

    派生规则：
      - ASTDT/AENDT : 分析用起止日期（源 AESTDTC/AENDAT，不做隐式日期填补）；
                      部分日期仅在 partial_date_impute='day-first' 时把 YYYY-MM 补当月
                      01 日，并置 ASTDTF='D' 标识插补（否则留空、ASTDTF 留空）。
      - ASTDTF      : 分析起始日插补标志（'D'=日被插补；空=未插补）
      - ADY         : 相对研究日（见 _ady，无第 0 天）
      - TRTEMFL     : 治疗期发生事件 = ASTDT ≥ TRTSDT → 'Y'/'N'。
                      默认不设上限（GT/多数 SAP 口径）；若 SAP 规定「末次给药 + X 天」
                      随访窗，用 ae_window_days=X 启用上限（ASTDT ≤ TRTEDT + X）；
                      TRTEDT 缺失时不做上限判定（不猜测）。任一日期缺失时留空。
      - ASEV/ASEVN  : 分析用严重程度及其数值化（MILD/MODERATE/SEVERE → 1/2/3）
      - AOCCFL      : 受试者内首次发生标志
      - AOCCSFL     : 受试者 × SOC(AEBODSYS) 内首次发生标志
      - AOCCPFL     : 受试者 × PT(AEDECOD) 内首次发生标志
      - PARAM/PARAMCD/AVAL : 见 ADAE_FIELDS 处的「⚠️ 官方核实」说明（发生数参数化）
      - ANL01FL     : 主分析记录标志 = 治疗期发生事件（TRTEMFL=='Y'）
    """
    recs = []
    for i, r in enumerate(ae_rows or [], start=1):
        src = _resolve(r, AE_COLMAP)
        uid = (src.get('USUBJID', '') or '').strip()
        att = _subj_attrs(adsl_idx, uid)
        astdt, astdt_imputed = _parse_astdt(src.get('ASTDT', ''), partial_date_impute)
        aendt = _parse_date(src.get('AENDT', ''))
        aesev = (src.get('AESEV', '') or '').strip().upper()
        # AEDECOD 优先取已编码 PT；ct-sdtm 产物无 MedDRA 编码时回退 AELLT / AETERM。
        # ⚠️ 官方核实：MedDRA 编码（PT/SOC）须由医学编码流程产出，本引擎不做自动编码。
        aeterm = (src.get('AETERM', '') or '').strip()
        aedecod = (src.get('AEDECOD', '') or '').strip() or aeterm
        aebodsys = (src.get('AEBODSYS', '') or '').strip()
        # 数值列常以 '1.0' 形态出现（XPT→CSV 转换/浮点序号），先 float 再 int，
        # 否则 int('1.0') 直接抛 ValueError
        seq = int(float(src.get('SEQ'))) if _is_number(src.get('SEQ')) else i

        trtsdt = att['trtsdt']
        trtedt = att.get('trtedt')
        if astdt is None or trtsdt is None:
            trtemfl = ''
        else:
            window_end = None
            if ae_window_days is not None and trtedt is not None:
                window_end = trtedt + datetime.timedelta(days=int(ae_window_days))
            trtemfl = 'Y' if (astdt >= trtsdt and
                              (window_end is None or astdt <= window_end)) else 'N'

        recs.append({
            'STUDYID': (src.get('STUDYID', '') or '').strip(),
            'USUBJID': uid,
            'TRTA': att['trta'],
            'TRTP': att['trtp'],
            'SAFFL': att['saffl'],
            'PARAM': 'Adverse Event Occurrence',
            'PARAMCD': 'AEOCCUR',
            'AVAL': 1,
            'AVALC': aedecod,
            'AETERM': aeterm,
            'AEDECOD': aedecod,
            'AEBODSYS': aebodsys,
            'AESEV': aesev,
            'ASEV': aesev,
            'ASEVN': _out(_ASEV_N.get(aesev)),
            'AESER': (src.get('AESER', '') or '').strip().upper(),
            'AEREL': (src.get('AEREL', '') or '').strip(),
            'AEACN': (src.get('AEACN', '') or '').strip(),
            'AESTDTC': (src.get('ASTDT', '') or '').strip(),
            'AEENDTC': (src.get('AENDT', '') or '').strip(),
            'ASTDT': _fmt_date(astdt),
            'ASTDTF': 'D' if astdt_imputed else '',
            'AENDT': _fmt_date(aendt),
            'ADY': _out(_ady(astdt, trtsdt)),
            'TRTEMFL': trtemfl,
            'AOCCFL': '',
            'AOCCSFL': '',
            'AOCCPFL': '',
            'ANL01FL': 'Y' if trtemfl == 'Y' else '',
            'SRCDOM': 'AE',
            'SRCSEQ': seq,
            'TRACE': derive_trace(
                ['AETERM', 'AEDECOD', 'ASTDT', 'AENDT', 'TRTEMFL'],
                'ADAE.001', 'ADAE occurrence derivation'
            ),
            '_ord': _ord_key(astdt, seq),
        })

    # 首次发生标志：受试者内 / ×SOC / ×PT 各取时序最早一条（ADaMIG v1.1 §4）
    for key_fields, flag in ((('USUBJID',), 'AOCCFL'),
                             (('USUBJID', 'AEBODSYS'), 'AOCCSFL'),
                             (('USUBJID', 'AEDECOD'), 'AOCCPFL')):
        first = {}
        for rec in recs:
            k = tuple(rec[f] for f in key_fields)
            if k not in first or rec['_ord'] < first[k]['_ord']:
                first[k] = rec
        for rec in first.values():
            rec[flag] = 'Y'

    for rec in recs:
        rec.pop('_ord', None)
    recs.sort(key=lambda x: (x['USUBJID'], x['SRCSEQ']))
    return recs, ADAE_FIELDS


def _select_baseline(group):
    """按 references/baseline-extraction.md PART A §1 的优先级选基线记录。

    1) 上游显式基线标志（SDTM --BLFL/--LOBXFL == 'Y'）—— 视同 SAP 已指定，最高优先；
    2) 默认规则：首次给药日当天或之前的最后一个非缺失值（同日视为给药前，见 §2）；
    3) 两者皆无 → 基线缺失。⚠️ 严禁以给药后值替代（§1 规则 4）。
    返回选中记录或 None。
    """
    valued = [g for g in group if g['_aval'] is not None]
    flagged = [g for g in valued if g['_blfl'] == 'Y']
    if flagged:
        return max(flagged, key=lambda g: g['_ord'])
    trtsdt = group[0]['_trtsdt']
    if trtsdt is None:
        return None
    predose = [g for g in valued if g['_adt'] is not None and g['_adt'] <= trtsdt]
    if predose:
        return max(predose, key=lambda g: g['_ord'])
    return None


def _build_bds_domain(rows, adsl_idx, colmap, srcdom, fields):
    """SDTM LB / VS → BDS（ADaMIG v1.1 §3）。LB 与 VS 结构同构，共用本实现。

    派生规则：
      - PARAM/PARAMCD : PARAM = TEST（带单位后缀）；PARAMCD 取 --TESTCD，缺失时由
                        PARAM 派生（≤8 位字母数字）；PARAMN 按 PARAMCD 字典序编号
      - AVAL/AVALC    : AVAL 取 --STRESN（回退数值型 --ORRES）；AVALC 取 --STRESC
      - ADT/ADY       : 分析日期与相对研究日
      - ABLFL/BASE    : 见 _select_baseline；BASE 复制到该受试者 × PARAMCD 的每条记录
      - CHG/PCHG      : CHG = AVAL − BASE，仅后基线记录填充（基线记录本身留空）；
                        PCHG = 100 × CHG / BASE，BASE 为 0 或缺失时留空（除零保护）
      - BASETYPE      : 单一基线定义时留空（ADaMIG：仅当多种基线定义并存才填充）
      - AVISIT/AVISITN: 源含 VISIT 时透传；否则按时序派生
                        Baseline=0 / Visit k=k / Screening=−1。
                        ⚠️ 官方核实：真实 AVISIT 须按 SAP 访视窗（visit windowing）
                        归窗，本派生仅为无访视列时的确定性兜底，不可直接用于申报。
      - ANL01FL       : 主分析记录标志 = AVAL 非缺失
    """
    staged = []
    for i, r in enumerate(rows or [], start=1):
        src = _resolve(r, colmap)
        uid = (src.get('USUBJID', '') or '').strip()
        att = _subj_attrs(adsl_idx, uid)
        test = (src.get('TEST', '') or '').strip()
        unit = (src.get('UNIT', '') or '').strip()
        orres = src.get('ORRES', '')
        aval = _num(src.get('STRESN')) if not _is_blank(src.get('STRESN')) else _num(orres)
        avalc = (src.get('STRESC', '') or str(orres or '')).strip()
        paramcd = (src.get('TESTCD', '') or '').strip().upper() or _derive_paramcd(test)
        # 数值列常以 '1.0' 形态出现（XPT→CSV 转换/浮点序号），先 float 再 int，
        # 否则 int('1.0') 直接抛 ValueError
        seq = int(float(src.get('SEQ'))) if _is_number(src.get('SEQ')) else i
        adt = _parse_date(src.get('DTC', ''))

        staged.append({
            'STUDYID': (src.get('STUDYID', '') or '').strip(),
            'USUBJID': uid,
            'TRTA': att['trta'],
            'TRTP': att['trtp'],
            'SAFFL': att['saffl'],
            'PARAM': f"{test} ({unit})" if (test and unit) else test,
            'PARAMCD': paramcd,
            'AVAL': aval,
            'AVALC': avalc,
            'ANRIND': (src.get('NRIND', '') or '').strip().upper(),
            'SRCDOM': srcdom,
            'SRCSEQ': seq,
            '_aval': aval,
            '_adt': adt,
            '_ord': _ord_key(adt, seq),
            '_blfl': (src.get('BLFL', '') or '').strip().upper(),
            '_visit': (src.get('VISIT', '') or '').strip(),
            '_visitnum': _num(src.get('VISITNUM')),
            '_trtsdt': att['trtsdt'],
        })

    # PARAMN：按 PARAMCD 字典序稳定编号（确定性、跨运行可复现）
    paramn = {cd: n for n, cd in
              enumerate(sorted({s['PARAMCD'] for s in staged if s['PARAMCD']}), start=1)}

    groups = {}
    for s in staged:
        groups.setdefault((s['USUBJID'], s['PARAMCD']), []).append(s)

    out = []
    for (_uid, _cd), group in groups.items():
        group.sort(key=lambda g: g['_ord'])
        base_rec = _select_baseline(group)
        base = base_rec['_aval'] if base_rec else None
        basec = base_rec['AVALC'] if base_rec else ''
        visit_n = 0
        for s in group:
            is_base = base_rec is not None and s is base_rec
            post = base_rec is not None and s['_ord'] > base_rec['_ord']
            aval = s['_aval']

            chg = pchg = None
            if post and aval is not None and base is not None:
                chg = _round(aval - base)
                # 除零保护：BASE == 0 时 PCHG 无定义（baseline-extraction.md §4）
                if base != 0:
                    pchg = _round(100.0 * (aval - base) / base)

            if s['_visit']:
                avisit, avisitn = s['_visit'], _out(s['_visitnum'])
            elif is_base:
                avisit, avisitn = 'Baseline', 0
            elif post:
                visit_n += 1
                avisit, avisitn = f'Visit {visit_n}', visit_n
            elif base_rec is not None:
                avisit, avisitn = 'Screening', -1
            else:
                visit_n += 1
                avisit, avisitn = f'Visit {visit_n}', visit_n

            row = {k: v for k, v in s.items() if not k.startswith('_')}
            row.update({
                'PARAMN': _out(paramn.get(s['PARAMCD'])),
                'AVAL': _out(aval),
                'AVISIT': avisit,
                'AVISITN': avisitn,
                'ADT': _fmt_date(s['_adt']),
                'ADY': _out(_ady(s['_adt'], s['_trtsdt'])),
                'ABLFL': 'Y' if is_base else '',
                'BASE': _out(base),
                'BASEC': basec,
                'BASETYPE': '',
                'CHG': _out(chg),
                'PCHG': _out(pchg),
                'ANL01FL': 'Y' if aval is not None else '',
                'TRACE': derive_trace(
                    ['PARAMCD', 'AVAL', 'AVISIT', 'ABLFL', 'BASE', 'CHG'],
                    'BDS.001', 'BDS parameter derivation'
                ),
            })
            out.append(row)

    out.sort(key=lambda x: (x['USUBJID'], x['PARAMCD'], x['SRCSEQ']))
    return out, fields


def build_bds(adsl, ae=None, lb=None, vs=None, adrs=None,
              ae_window_days=None, partial_date_impute='none'):
    """从 ADSL + SDTM 事件级源域推导 ADAE / ADLB / ADVS / ADRS（U3）。

    参数：
      adsl : ADSL 行（build_adsl 的产物），提供 TRTSDT / TRTEDT / TRT01A / TRT01P / SAFFL。
      ae   : SDTM AE 行 → ADAE（OCCDS）。传 None 表示不构建该数据集。
      lb   : SDTM LB 行 → ADLB（BDS）。
      vs   : SDTM VS 行 → ADVS（BDS）。
      adrs : SDTM RS / TR 行 → ADRS（肿瘤反应 BDS）。期望含域中
             PARAMCD ∈ ('OVRLRESP', 'BDIRRESP')，AVALC ∈ ('CR','PR','SD','PD','NE')。
      ae_window_days       : TRTEMFL 上限窗口（末次给药 + N 天），默认 None = 不设上限。
      partial_date_impute  : AE 部分日期插补口径（见 AE_PARTIAL_DATE_IMPUTE）。

    返回：{数据集名: (rows, fieldnames)}，仅含实参非 None 的数据集，
          与 build_adsl 的 (rows, fields) 返回约定同构，可直接喂给 _write_csv。
    """
    adsl_idx = _adsl_index(adsl)
    out = {}
    if ae is not None:
        out['ADAE'] = build_adae(ae, adsl_idx, ae_window_days=ae_window_days,
                                 partial_date_impute=partial_date_impute)
    if lb is not None:
        out['ADLB'] = _build_bds_domain(lb, adsl_idx, LB_COLMAP, 'LB', ADLB_FIELDS)
    if vs is not None:
        out['ADVS'] = _build_bds_domain(vs, adsl_idx, VS_COLMAP, 'VS', ADVS_FIELDS)
    if adrs is not None:
        out['ADRS'] = _build_bds_domain(adrs, adsl_idx, RS_COLMAP, 'RS', ADRS_FIELDS)
    return out


# ---------------------------------------------------------------------------
# U5 TRACE/DERIVATION 元数据
# ---------------------------------------------------------------------------
def derive_trace(src_vars, rule_id, rule_label=""):
    """生成 JSON 格式的推导路径元数据（TRACE 列）。

    每条记录标注来源变量 + 推导规则编号，供审阅方回溯推导链。
    返回 JSON 字符串，可直接写入 TRACE 列。
    """
    import json
    return json.dumps({
        "src_vars": src_vars if isinstance(src_vars, list) else [src_vars],
        "rule_id": rule_id,
        "rule_label": rule_label,
    }, ensure_ascii=False, sort_keys=True)


# ---------------------------------------------------------------------------
# U4 ADTTE 时间-事件终点推导（ADaMIG v1.1 §6）
# ---------------------------------------------------------------------------
def build_adtte(adsl, adae=None, adrs=None):
    """从 ADSL + ADAE / ADRS 推导 ADTTE 时间-事件分析数据集（U4）。

    参数：
      adsl : ADSL 行（build_adsl 产物），提供 TRTSDT / TRT01A / TRT01P / SAFFL。
      adae : ADAE 行（build_adae 产物）。用于识别死亡事件（OST）与末次接触日期。
      adrs : ADRS 行（肿瘤反应数据集，可选）。用于识别疾病进展事件（PFS）。
            期望含 PARAMCD='OVRLRESP' 且 AVALC ∈ ('CR','PR','SD','PD','NE')。

    返回：(rows, ADTTE_FIELDS)。

    推导规则（ADaMIG v1.1 §6）：
      - START  : 基线日期，来自 ADSL.TRTSDT（首次给药日）。
      - TTE    : 事件/删失时间（天数），= STOP − START + 1。
      - STOP   : 事件日期（EVNT=1）或末次已知存活日期（CNSR=1）。
      - EVNT   : 事件发生标志（1=事件，0=删失）。
      - CNSR   : 删失标志（1=删失，0=事件）；与 EVNT 互补：CNSR = 1 − EVNT。
      - PARAMCD: OST / PFS / DFS。
      - OST    : 事件 = 任何死亡（AE 含死亡关键词）；删失 = 末次接触日期。
      - PFS    : 事件 = 疾病进展（ADRS OVRLRESP=PD）或死亡；删失 = 末次接触。
      - DFS    : 同 PFS（肿瘤试验中通常等同；本引擎与 PFS 一致处理）。
    """
    adsl_idx = _adsl_index(adsl)

    # 构建受试者级事件/删失信息
    subj_info = {}
    for uid, att in adsl_idx.items():
        subj_info[uid] = {
            'trtsdt': att['trtsdt'],
            'trta': att['trta'],
            'trtp': att['trtp'],
            'saffl': att['saffl'],
            'death_dt': None,
            'progress_dt': None,
            'last_contact_dt': att['trtsdt'],  # 至少为基线日期
        }

    # 从 ADAE 提取死亡事件日期与末次接触日期
    for r in (adae or []):
        uid = (r.get('USUBJID') or '').strip()
        if uid not in subj_info:
            continue
        info = subj_info[uid]
        term = (r.get('AEDECOD') or r.get('AETERM') or '').upper()
        ev_dt = _parse_date(r.get('ASTDT', ''))
        aendt = _parse_date(r.get('AENDT', ''))
        # 末次接触：取 AE 起止日期中最晚者（已知存活的最后日期）
        for dt in (ev_dt, aendt):
            if dt is not None:
                if info['last_contact_dt'] is None or dt > info['last_contact_dt']:
                    info['last_contact_dt'] = dt
        # 死亡事件：AE 描述含死亡关键词
        if any(d in term for d in _DEATH_TERMS):
            if ev_dt is not None:
                if info['death_dt'] is None or ev_dt < info['death_dt']:
                    info['death_dt'] = ev_dt

    # 从 ADRS 提取疾病进展日期
    for r in (adrs or []):
        uid = (r.get('USUBJID') or '').strip()
        if uid not in subj_info:
            continue
        info = subj_info[uid]
        paramcd = (r.get('PARAMCD') or '').upper()
        avalc = (r.get('AVALC') or '').upper()
        adt = _parse_date(r.get('ADT', ''))
        if paramcd in ('OVRLRESP', 'BDIRRESP') and avalc == 'PD' and adt is not None:
            if info['progress_dt'] is None or adt < info['progress_dt']:
                info['progress_dt'] = adt

    recs = []
    for uid, info in subj_info.items():
        trtsdt = info['trtsdt']
        if trtsdt is None:
            continue
        for paramcd, param_label in ADTTE_PARAMS:
            # 确定事件日期与删失日期
            evntdt = None
            cnsrdt = info['last_contact_dt']
            if paramcd == 'OST':
                evntdt = info['death_dt']
            else:  # PFS / DFS
                # 事件 = 进展或死亡，取最早者
                candidates = [d for d in (info['progress_dt'], info['death_dt']) if d is not None]
                evntdt = min(candidates) if candidates else None

            # 计算 TTE / STOP / EVNT / CNSR
            if evntdt is not None:
                stop = evntdt
                evnt = 1
                cnsr = 0
            elif cnsrdt is not None and cnsrdt >= trtsdt:
                stop = cnsrdt
                evnt = 0
                cnsr = 1
            else:
                continue  # 无法确定删失日期，跳过

            tte = (stop - trtsdt).days + 1
            recs.append({
                'STUDYID': '',
                'USUBJID': uid,
                'TRTA': info['trta'],
                'TRTP': info['trtp'],
                'SAFFL': info['saffl'],
                'PARAM': param_label,
                'PARAMCD': paramcd,
                'START': _fmt_date(trtsdt),
                'STOP': _fmt_date(stop),
                'TTE': tte,
                'CNSR': cnsr,
                'EVNT': evnt,
                'CNSDT': _fmt_date(cnsrdt) if cnsr == 1 else '',
                'EVNTDT': _fmt_date(evntdt) if evnt == 1 else '',
                'SRCDOM': 'ADAE' if adae else ('ADRS' if adrs else ''),
                'SRCSEQ': 0,
                'TRACE': derive_trace(
                    ['START', 'STOP', 'TTE', 'CNSR', 'EVNT'],
                    'ADTTE.001', 'ADTTE time-to-event derivation'
                ),
            })

    recs.sort(key=lambda x: (x['USUBJID'], x['PARAMCD']))
    return recs, ADTTE_FIELDS


def main():
    ap = argparse.ArgumentParser(description="ct-adam 本地 ADaM 推导（B 档·不向不可控第三方外传）")
    ap.add_argument("--sdtm", help="合规 SDTM 目录（含 sdtm_dm / sdtm_ex / sdtm_ae / sdtm_lb / "
                                   "sdtm_vs，支持 .csv/.txt/.xpt/.v8xpt/.sas7bdat；同名多格式 CSV 优先）")
    ap.add_argument("--out", default="out/adam", help="ADaM 输出目录")
    ap.add_argument("--datasets", default="ADSL",
                    help="限定数据集，逗号分隔：ADSL / ADAE / ADLB / ADVS / ADTTE（默认 ADSL）")
    ap.add_argument("--preview", action="store_true", help="仅预览推导概要，不写文件")
    ap.add_argument("--install", action="store_true", help="仅打印 R 包（admiral 可选引擎）安装命令")
    ap.add_argument("--validate", action="store_true",
                    help="构建后自动跑 Pinnacle 21 ADaM 机构级校验 + Data Fitness Score（默认关，向后兼容）")
    ap.add_argument("--validation-report", action="store_true",
                    help="在 --validate 基础上串联研究级验收报告（define_xml 自校验 + study_report），"
                         "写出 validation_report.md/json；默认关，向后兼容")
    ap.add_argument("--market", default="all", choices=["fda", "pmda", "nmpa", "all"],
                    help="--validate 时的目标监管市场严重度口径（默认 all=三机构最严）")
    ap.add_argument("--no-traceability", action="store_true",
                    help="构建后不产出独立溯源汇总（默认产出 traceability.csv/json，§22.3）")
    ap.add_argument("--repro-check", action="store_true",
                    help="重跑推导并与 out 目录现存 adam_*.csv 逐 cell 比对（§22.3 可复现性自检；检出差异退出码 1）")
    ap.add_argument("--repro-report", help="--repro-check 用：diff envelope 输出路径（JSON）")
    ap.add_argument("--adsl-population", default="ALL", type=lambda s: s.strip().upper(),
                    choices=list(ADSL_POPULATIONS),
                    help="ADSL 受试者集合口径（SAP 规定）：ALL=源 DM 全量（默认）；"
                         "SAFFL/ITT/FAS/PPS=仅保留该人群标志为 'Y' 的受试者")
    ap.add_argument("--ae-window-days", type=int, default=None, metavar="N",
                    help="治疗期发生窗口上限：AESTDT ≤ 末次给药日 + N 天（默认不设上限；"
                         "N 须由 SAP 规定，引擎不预设）")
    ap.add_argument("--ae-partial-date-impute", default="none",
                    choices=list(AE_PARTIAL_DATE_IMPUTE),
                    help="AE 起始日部分日期口径（SAP 规定）：none=留空（默认）；"
                         "day-first=YYYY-MM 补当月 01 日并置 ASTDTF='D'")
    ap.add_argument("--rerun", action="store_true",
                    help="从 --out 的 build_manifest.json 还原上轮构建口径（buildOptions / "
                         "specConfig）后重跑；只需改 --sdtm 输入，不须重传口径开关。"
                         "manifest 缺失时报错退出，不静默使用默认值（防止口径漂移）")
    args = ap.parse_args()

    # ---- --rerun：从 manifest 还原上轮口径，免重输设置（配置复用）----
    if getattr(args, "rerun", False):
        mf_path = os.path.join(args.out, "build_manifest.json")
        if not os.path.isfile(mf_path):
            sys.exit(f"[rerun] 未找到 {mf_path}；无法还原上轮口径。"
                     "请先做一次带 manifest 的构建，或去掉 --rerun 显式传参。")
        try:
            import json as _json
            with open(mf_path, encoding="utf-8") as _f:
                _mf = _json.load(_f)
            _bo = _mf.get("buildOptions", {})
            # 仅还原口径开关；数据集清单 / 输出目录仍由本次 CLI 显式指定
            _pop = str(_bo.get("adslPopulation", "ALL")).upper()
            if _pop not in ADSL_POPULATIONS:
                raise ValueError(f"manifest buildOptions.adslPopulation 非法：{_pop}")
            if _pop != args.adsl_population.upper():
                print(f"[rerun] 还原 adslPopulation={_pop}（CLI 默认 {args.adsl_population}）")
                args.adsl_population = _pop
            if args.ae_window_days is None and _bo.get("aeWindowDays") is not None:
                args.ae_window_days = _bo["aeWindowDays"]
                print(f"[rerun] 还原 aeWindowDays={args.ae_window_days}")
            if _bo.get("aePartialDateImpute", "none") != "none" and \
                    args.ae_partial_date_impute == "none":
                args.ae_partial_date_impute = _bo["aePartialDateImpute"]
                print(f"[rerun] 还原 aePartialDateImpute={args.ae_partial_date_impute}")
            _sc = _mf.get("specConfig")
            if _sc:
                print(f"[rerun] 上轮 specConfig：{_sc.get('path') or '(未记路径)'} "
                      f"study_type={_sc.get('study_type') or '-'} "
                      f"customer={_sc.get('customer') or '-'}")
        except (ValueError, KeyError, OSError) as e:
            sys.exit(f"[rerun] manifest 解析失败：{e!r}")
        if not args.sdtm:
            ap.error("--rerun 仍需 --sdtm 指定本轮输入目录")

    if args.install:
        print('install.packages(c("' + '", "'.join(R_PKGS) + '"))')
        return

    if not args.sdtm:
        ap.error("--sdtm 为必填（除非 --install）")

    _check_path(args.sdtm, "sdtm")
    _check_path(args.out, "out")

    requested = [d.strip().upper() for d in (args.datasets or '').split(',') if d.strip()]
    if not requested:
        requested = ['ADSL']
    for d in requested:
        if d not in DATASET_FIELDS:
            print(f"[跳过] 数据集 {d} 暂无 Python 推导实现（当前支持 "
                  f"{'/'.join(DATASET_FIELDS)}）")

    # ---- §22.3 可复现性自检（--repro-check）：与 ct-sdtm repro_check 同构 ----
    if getattr(args, "repro_check", False):
        import json as _json
        env = repro_check(args.sdtm, args.out, args.datasets or 'ADSL',
                          population=args.adsl_population,
                          ae_window_days=args.ae_window_days,
                          partial_date_impute=args.ae_partial_date_impute)
        if args.repro_report:
            with open(args.repro_report, "w", encoding="utf-8") as f:
                _json.dump(env, f, ensure_ascii=False, indent=2)
        verdict = ("PASS 同输入同输出（逐 cell 一致）" if env.get("reproducible")
                   else "FAIL 检出不可复现差异")
        print(f"[repro-check] {verdict} | compared={env.get('comparedFiles', 0)} "
              f"identical={env.get('identical', 0)} mismatched={env.get('mismatched', 0)} "
              f"added={env.get('added', 0)}")
        if not env.get("reproducible"):
            return 1
        return 0

    # ---- 推导（main / preview / 写出共用路径）----
    _, datasets_dict = _run_build(
        args.sdtm, args.out, requested,
        write_files=not args.preview,
        write_traceability_=not args.preview and not getattr(args, "no_traceability", False),
        write_manifest_=not args.preview,
        population=args.adsl_population,
        ae_window_days=args.ae_window_days,
        partial_date_impute=args.ae_partial_date_impute,
    )

    if args.preview:
        import json
        preview_data = {}
        if 'ADSL' in datasets_dict:
            adsl_rows, _ = datasets_dict['ADSL']
            preview_data['ADSL'] = {
                'subjects': len(adsl_rows),
                'records': len(adsl_rows),
                'flags': {
                    'SAFFL': sum(1 for r in adsl_rows if r['SAFFL'] == 'Y'),
                    'RANDFL': sum(1 for r in adsl_rows if r['RANDFL'] == 'Y'),
                    'ITTFL': sum(1 for r in adsl_rows if r['ITTFL'] == 'Y'),
                    'PPSFL': sum(1 for r in adsl_rows if r['PPSFL'] == 'Y'),
                },
            }
        for name in BDS_DATASETS:
            if name not in datasets_dict:
                continue
            rows, _ = datasets_dict[name]
            n_param = len({r['PARAMCD'] for r in rows})
            n_subj = len({r['USUBJID'] for r in rows})
            paramcds = sorted({r['PARAMCD'] for r in rows})
            param_summary = {}
            for cd in paramcds:
                cd_rows = [r for r in rows if r['PARAMCD'] == cd]
                param_summary[cd] = {
                    'subjects': len({r['USUBJID'] for r in cd_rows}),
                    'records': len(cd_rows),
                    'missing': sum(1 for r in cd_rows if r.get('AVAL') is None or r.get('AVAL') == ''),
                }
            preview_data[name] = {
                'records': len(rows),
                'subjects': n_subj,
                'paramcd_count': n_param,
                'paramcd_summary': param_summary,
            }
        if 'ADTTE' in datasets_dict:
            adtte_rows, _ = datasets_dict['ADTTE']
            adtte_subjs = len({r['USUBJID'] for r in adtte_rows})
            adtte_paramcds = sorted({r['PARAMCD'] for r in adtte_rows})
            preview_data['ADTTE'] = {
                'records': len(adtte_rows),
                'subjects': adtte_subjs,
                'paramcd_count': len(adtte_paramcds),
                'paramcd_summary': {
                    cd: {
                        'subjects': len({r['USUBJID'] for r in adtte_rows if r['PARAMCD'] == cd}),
                        'records': sum(1 for r in adtte_rows if r['PARAMCD'] == cd),
                        'events': sum(1 for r in adtte_rows if r['PARAMCD'] == cd and r['EVNT'] == 1),
                        'censored': sum(1 for r in adtte_rows if r['PARAMCD'] == cd and r['CNSR'] == 1),
                    } for cd in adtte_paramcds
                },
            }
        print(json.dumps(preview_data, ensure_ascii=False, indent=2))
        return 0

    # ---- 统计摘要（写出到 stdout，与历史行为一致）----
    if 'ADSL' in datasets_dict:
        adsl_rows, _ = datasets_dict['ADSL']
        print(f"[统计] 受试者 {len(adsl_rows)} | "
              f"SAFFL={sum(1 for r in adsl_rows if r['SAFFL'] == 'Y')} "
              f"RANDFL={sum(1 for r in adsl_rows if r['RANDFL'] == 'Y')} "
              f"ITTFL={sum(1 for r in adsl_rows if r['ITTFL'] == 'Y')} "
              f"PPSFL={sum(1 for r in adsl_rows if r['PPSFL'] == 'Y')}")
    for name in ('ADAE', 'ADLB', 'ADVS', 'ADTTE'):
        if name in datasets_dict:
            rows, _ = datasets_dict[name]
            print(f"[统计] {name} 记录 {len(rows)} | 受试者 "
                  f"{len({r['USUBJID'] for r in rows})} | "
                  f"PARAMCD {len({r['PARAMCD'] for r in rows})} 个")

    # ---- P0-1 机构级校验 + 就绪度评分（--validate，默认关，向后兼容）----
    if getattr(args, "validate", False):
        _p21_validate(args.out, getattr(args, "market", "all"))
        # 研究级验收报告串联（--validation-report，默认关）：
        # 在 p21 校验产物基础上补齐 define.xml 自校验 + 四/五段式验收报告。
        if getattr(args, "validation_report", False):
            _validation_report(args.out, getattr(args, "market", "all"))
    return 0


def build_manifest(out_dir, datasets_written, sdtm_dir=None, build_options=None,
                   spec_config=None):
    """构建产物 manifest（ct-base §22.4 / §22.5）。

    内容：版本 pin 清单快照 + processDefinitionVersion 组合指纹 + 引擎版本 +
    生成时间 + 本次写出数据集清单 + SDTM 输入目录 + SAP 口径开关（buildOptions）。
    写出 build_manifest.json，供 §22.3 repro-check 与监管稽查直接消费。
    build_options 记录 ADSL 人群口径 / AE 窗口 / 部分日期插补口径——三者都会改变输出，
    不记录则 repro-check 无法判定「同过程定义」。
    spec_config（可选）：配置身份化信息 {path, sha256, study_type, customer, spec_version}，
    支撑「一次配置跨 study 重跑」（--rerun 从 manifest 读回），不参与推导。
    """
    import json
    pin = load_version_pin()
    meta = {
        'processDefinitionVersion': _process_definition_version(),
        'engineVersion': _ENGINE_VERSION,
        'generatedAt': datetime.datetime.now().isoformat(timespec='seconds'),
        'sdtmInput': os.path.abspath(sdtm_dir) if sdtm_dir else None,
        'datasetsWritten': datasets_written,
        'buildOptions': build_options or {'adslPopulation': 'ALL',
                                          'aeWindowDays': None,
                                          'aePartialDateImpute': 'none'},
        'versionPin': {
            'pinDate': pin.get('pinDate'),
            'unPinned': bool(pin.get('_unPinned')),
            'standards': pin.get('standards', []),
        },
        'specConfig': spec_config,  # None=未用 spec 配置（向后兼容）
        'note': '同 processDefinitionVersion + 同 SDTM 输入 ⇒ adam_*.csv 逐字节一致（§22.3）；'
                'repro-check 由 adam_build.py --repro-check 执行',
    }
    path = os.path.join(out_dir, 'build_manifest.json')
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    print(f"[manifest] 版本 pin + 过程定义指纹已写出：{path}")
    return meta


# 对标 ct-sdtm sdtm_validate.repro_check（ct-base §22.3 可复现性校验）：
# 同输入（SDTM 目录 + 数据集清单）重跑推导，与 out_dir 现存 adam_*.csv 逐 cell 比对。
def repro_check(sdtm_dir, out_dir, datasets, max_diffs_per_file=20,
                population='ALL', ae_window_days=None, partial_date_impute='none'):
    # §22.19 (CL-005)「读答案即泄漏」一票否决：推导输入只能来自 SDTM 目录，
    # 绝不以 out_dir 现存 adam_*.csv 作为推导口径来源（out_dir 仅作只读基线比对）。
    sdtm_dir = os.path.abspath(sdtm_dir)
    out_dir = os.path.abspath(out_dir)
    if sdtm_dir == out_dir:
        return {"reproducible": False,
                "error": "§22.19 CL-005：推导输入目录不可等同答案目录（禁止读答案反推）",
                "meta": {"sdtmDir": sdtm_dir, "outDir": out_dir}}
    """重跑 ADaM 推导并与 out_dir 现存 adam_*.csv 逐 cell 比对。

    返回 envelope：
      {reproducible, comparedFiles, identical, mismatched, missing, added,
       details: {file: {status, diffCount, diffs: [{row, variable, before, after}]}},
       meta: {sdtmDir, datasets, processDefinitionVersion}}
    """
    import tempfile
    import shutil

    _DATA_FILES = {'adam_adsl.csv', 'adam_adae.csv', 'adam_adlb.csv',
                   'adam_advs.csv', 'adam_adtte.csv'}

    def _snapshot(d):
        snap = {}
        if not os.path.isdir(d):
            return snap
        for fn in sorted(os.listdir(d)):
            if fn in _DATA_FILES:
                with open(os.path.join(d, fn), encoding='utf-8-sig', newline='') as f:
                    snap[fn] = list(csv.reader(f))
        return snap

    baseline = _snapshot(out_dir)
    if not baseline:
        return {'reproducible': False, 'error': 'out_dir 无现存 adam_*.csv 可比对',
                'meta': {'outDir': out_dir}}

    tmp = tempfile.mkdtemp(prefix='ct_adam_repro_')
    try:
        # §22.19 CL-005：仅以 sdtm_dir 重推导（不读 out_dir 任何 adam 输出作为口径来源）
        # 复用 main 的推导路径：build → 临时目录（不走 preview / validate / traceability）
        requested = [d.strip().upper() for d in datasets.split(',') if d.strip()] \
            if isinstance(datasets, str) else list(datasets)
        _run_build(sdtm_dir, tmp, requested, write_traceability_=False,
                   write_manifest_=False, population=population,
                   ae_window_days=ae_window_days,
                   partial_date_impute=partial_date_impute)
        rebuilt = _snapshot(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    details = {}
    identical, mismatched, added = 0, 0, 0
    for fn, base_rows in sorted(baseline.items()):
        if fn not in rebuilt:
            mismatched += 1
            details[fn] = {'status': 'missing_in_rebuild', 'diffCount': 0, 'diffs': []}
            continue
        new_rows = rebuilt[fn]
        diffs = []
        if len(base_rows) != len(new_rows):
            diffs.append({'row': '-', 'variable': '<rowcount>',
                          'before': len(base_rows), 'after': len(new_rows)})
        for ri, (brow, nrow) in enumerate(zip(base_rows, new_rows)):
            if brow == nrow:
                continue
            for ci, (bv, nv) in enumerate(zip(brow, nrow)):
                if bv != nv:
                    var = base_rows[0][ci] if ri > 0 and ci < len(base_rows[0]) else f'col{ci}'
                    diffs.append({'row': ri, 'variable': var,
                                  'before': bv, 'after': nv})
                    if len(diffs) >= max_diffs_per_file:
                        break
            if len(diffs) >= max_diffs_per_file:
                break
        if diffs:
            mismatched += 1
            details[fn] = {'status': 'mismatched', 'diffCount': len(diffs), 'diffs': diffs}
        else:
            identical += 1
            details[fn] = {'status': 'identical', 'diffCount': 0, 'diffs': []}
    for fn in rebuilt:
        if fn not in baseline:
            added += 1
            details[fn] = {'status': 'added_in_rebuild', 'diffCount': 0, 'diffs': []}

    return {
        'reproducible': (mismatched == 0 and added == 0),
        'comparedFiles': len(baseline),
        'identical': identical,
        'mismatched': mismatched,
        'missing': sum(1 for v in details.values() if v['status'] == 'missing_in_rebuild'),
        'added': added,
        'details': details,
        'meta': {'sdtmDir': os.path.abspath(sdtm_dir),
                 'datasets': datasets,
                 'processDefinitionVersion': _process_definition_version()},
    }


def _run_build(sdtm_dir, out_dir, requested, write_files=True,
               write_traceability_=True, write_manifest_=True,
               population='ALL', ae_window_days=None, partial_date_impute='none'):
    """推导核心路径（main / preview / repro_check 共用）。

    write_files=False 时只推导不落盘（preview 用）。
    population / ae_window_days / partial_date_impute 为 SAP 口径开关（见 build_adsl /
    build_adae），须与 manifest 一并记录，否则 repro-check 无法复现同一口径。
    返回 (datasets_written, datasets_dict)：前者是实际写出/构建成功的数据集名清单，
    后者是 {DATASET: (rows, fields)} 供 traceability 消费。
    """
    dm_path = _resolve_input(sdtm_dir, "sdtm_dm")
    ex_path = _resolve_input(sdtm_dir, "sdtm_ex")
    ae_path = _resolve_input(sdtm_dir, "sdtm_ae")
    lb_path = _resolve_input(sdtm_dir, "sdtm_lb")
    vs_path = _resolve_input(sdtm_dir, "sdtm_vs")
    if not dm_path:
        sys.exit(f"[错误] 未找到 SDTM DM 文件（支持 .csv/.txt/.xpt/.v8xpt/.sas7bdat）："
                 f"{os.path.join(sdtm_dir, 'sdtm_dm')}")

    dm_rows = _read_dataset(dm_path)
    ex_rows = _read_dataset(ex_path) if ex_path else []
    ae_rows = _read_dataset(ae_path) if ae_path else []

    adsl_rows, fields = build_adsl(dm_rows, ex_rows, ae_rows, population=population)

    bds = build_bds(
        adsl_rows,
        ae=(ae_rows if 'ADAE' in requested and ae_path else None),
        lb=(_read_dataset(lb_path) if 'ADLB' in requested and lb_path else None),
        vs=(_read_dataset(vs_path) if 'ADVS' in requested and vs_path else None),
        ae_window_days=ae_window_days,
        partial_date_impute=partial_date_impute,
    )

    adtte_rows, adtte_fields = None, None
    if 'ADTTE' in requested:
        adae_for_adtte = bds.get('ADAE', (None, None))[0] if 'ADAE' in bds else None
        adtte_rows, adtte_fields = build_adtte(adsl_rows, adae_for_adtte)

    datasets_written, datasets_dict = [], {}
    if write_files:
        os.makedirs(out_dir, exist_ok=True)

    if 'ADSL' in requested:
        if write_files:
            out_path = os.path.join(out_dir, "adam_adsl.csv")
            _write_csv(out_path, adsl_rows, fields)
            print(f"[完成] ADSL 已写出：{out_path}")
        datasets_written.append('ADSL')
        datasets_dict['ADSL'] = (adsl_rows, fields)

    for name in BDS_DATASETS:
        if name not in bds:
            continue
        rows, flds = bds[name]
        if write_files:
            out_path = os.path.join(out_dir, f"adam_{name.lower()}.csv")
            _write_csv(out_path, rows, flds)
            print(f"[完成] {name} 已写出：{out_path}")
        datasets_written.append(name)
        datasets_dict[name] = (rows, flds)

    if adtte_rows is not None:
        if write_files:
            out_path = os.path.join(out_dir, "adam_adtte.csv")
            _write_csv(out_path, adtte_rows, adtte_fields)
            print(f"[完成] ADTTE 已写出：{out_path}")
        datasets_written.append('ADTTE')
        datasets_dict['ADTTE'] = (adtte_rows, adtte_fields)

    # §22.3 溯源接线（P0-3）：构建完成即产出独立溯源汇总（--no-traceability 可关）
    if write_traceability_ and datasets_dict:
        try:
            import traceability as _trace
            csv_path, json_path = _trace.write_traceability(
                _trace.build_trace_rows(datasets_dict), out_dir)
            print(f"[溯源] traceability 已写出：{csv_path}")
        except Exception as e:  # 溯源失败不阻断数据集产出，但必须显式暴露
            print(f"[溯源][警告] traceability 产出失败：{e!r}")

    if write_manifest_:
        build_manifest(out_dir, datasets_written, sdtm_dir=sdtm_dir,
                       build_options={'adslPopulation': str(population or 'ALL').upper(),
                                      'aeWindowDays': ae_window_days,
                                      'aePartialDateImpute': partial_date_impute})

    return datasets_written, datasets_dict


def _p21_validate(out_dir, market):
    """构建后串联 Pinnacle 21 机构级校验 + 就绪度评分（P0-1 / P0-2）。

    不引入任何新依赖：复用 p21_check 的纯标准库实现。Reject 级未清零时
    以退出码 2 阻断（构建成功但质量门控失败），与 P0-2 阻断语义联动。
    """
    import p21_check
    rules = p21_check.load_rules(p21_check.DEFAULT_RULES)
    datasets = p21_check.load_datasets_dir(out_dir)
    findings, coverage = p21_check.run_checks(datasets, rules, market)
    si = p21_check.fitness_score(findings)
    score, grade, grade_label, by_sev, _ = si
    from datetime import datetime
    meta = {
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "market": market,
        "rule_source": p21_check.RULE_SOURCE,
        "rule_snapshot_date": p21_check.RULE_SNAPSHOT_DATE,
        "datasets_checked": sorted(datasets.keys()),
    }
    md_path = os.path.join(out_dir, "p21_report.md")
    json_path = os.path.join(out_dir, "p21_report.json")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(p21_check.render_markdown(findings, coverage, si, meta))
    with open(json_path, "w", encoding="utf-8") as f:
        f.write(p21_check.render_json(findings, coverage, si, meta))
    print(f"[P21 校验] fitness score={score}/100 ({grade}) | "
          f"Reject={by_sev.get('Reject', 0)} Error={by_sev.get('Error', 0)} "
          f"Warning={by_sev.get('Warning', 0)} | 报告：{md_path}")
    if by_sev.get("Reject", 0) > 0:
        sys.exit(2)


def _validation_report(out_dir, market):
    """构建后串联研究级验收报告（--validation-report）。

    在 _p21_validate 已产出的 p21_report.* 基础上，补齐：
      1. Define-XML 自校验（define_xml.check_define_xml，若 define.xml 存在）
      2. 四/五段式研究级验收报告（study_report.render）
    产物：validation_report.md / validation_report.json。

    纯本地、零新依赖、向后兼容（默认不调用）。报告显式分「自动判定」与
    「人工判读」两栏：算法可判定的写入自动栏；finding_class=gap 类启发式
    发现一律写入人工栏，不自动放行。
    """
    import json
    import study_report
    import p21_check
    import rule_contract

    datasets = p21_check.load_datasets_dir(out_dir)
    rules = p21_check.load_rules(p21_check.DEFAULT_RULES)
    findings, coverage = p21_check.run_checks(datasets, rules, market)
    score_info = p21_check.fitness_score(findings)
    ds_stats = study_report.compute_ds_stats(datasets)

    var_md = ""
    try:
        res = rule_contract.run_study_verify(study_report.CONTRACT, out_dir)
        var_md = res if isinstance(res, str) else rule_contract.render_markdown(res)
    except Exception as e:
        var_md = f"_(契约校验未执行：{e})_"

    # Define-XML 自校验：若 define.xml 存在则执行，否则显式标注未执行
    define_status = "未执行（无 define.xml，需先单独生成）"
    try:
        import define_xml
        define_path = os.path.join(out_dir, "define.xml")
        if os.path.isfile(define_path):
            dfindings = define_xml.check_define_xml(define_path, rules)
            define_status = f"已执行，检出 {len(dfindings)} 项" if dfindings else "已执行，零检出"
    except Exception as e:
        define_status = f"未执行（{type(e).__name__}）"

    meta = {
        "generated_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "market": market,
        "define_xml_check": define_status,
        "p21_report": "p21_report.md / p21_report.json（由 --validate 产出）",
    }
    # 段落级人审（B4）：若 out_dir 存在 ai_suggestions.json，按裁决清单构造 review_map。
    # 仅作标记与门控，不改报告正文事实；未裁决段阻断定稿。
    review_map = {}
    adj_path = os.path.join(out_dir, "ai_suggestions.json")
    if os.path.isfile(adj_path):
        try:
            with open(adj_path, encoding="utf-8") as f:
                _adj = json.load(f)
            for s in _adj.get("suggestions", []):
                sec = str(s.get("target") or "")
                if not sec:
                    continue
                review_map[sec] = {
                    "origin": {"generator": "ai_suggestion", "model": "user-provided"},
                    "review": {"status": s.get("decision", "PENDING"),
                               "reviewer": s.get("decidedBy") or "",
                               "decidedAt": s.get("decidedAt") or ""},
                }
        except (OSError, ValueError):
            review_map = {}  # 清单损坏不阻断报告主体，但显式留痕于 note
            print("[验收报告][警告] ai_suggestions.json 解析失败，段落级人审标记未生效")

    text = study_report.render(datasets, ds_stats, var_md, findings, coverage, score_info,
                               meta, review_map=review_map)

    # 人工判读栏：finding_class=gap 或 message 含判定留痕关键词的发现
    auto_items, manual_items = [], []
    for f in findings:
        msg = str(f.get("message", ""))
        if "需人工" in msg or "manual" in msg.lower() or f.get("finding_class") == "gap":
            manual_items.append(f)
        else:
            auto_items.append(f)
    appendix = [
        "", "---", "", "## ⑥ 判定归属（自动判定 / 人工判读）", "",
        f"- **自动判定**：{len(auto_items)} 项（确定性规则命中，机器可判）",
        f"- **人工判读**：{len(manual_items)} 项（启发式/需人工归因，不自动放行）",
        "",
    ]
    if manual_items:
        for f in manual_items:
            appendix.append(f"- `[人工判读]` {f.get('primary_code') or f.get('category')} "
                            f"@ {f.get('dataset') or ''}.{f.get('variable') or ''}：{f.get('message')}")
    else:
        appendix.append("_无人工判读项。_")
    appendix.append("")
    text += "\n".join(appendix)

    md_path = os.path.join(out_dir, "validation_report.md")
    json_path = os.path.join(out_dir, "validation_report.json")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(text)
    score, grade, grade_label, by_sev, _ = score_info
    envelope = {
        "artifact": "validation_report",
        "artifactVersion": "1.0",
        "generatedBy": "adam_build._validation_report",
        "generatedAt": meta["generated_at"],
        "market": market,
        "defineXmlCheck": define_status,
        "fitnessScore": {"score": score, "grade": grade, "label": grade_label,
                         "bySeverity": by_sev},
        "autoDetermined": len(auto_items),
        "manualReview": len(manual_items),
        "pendingSections": [sec for sec, rv in review_map.items()
                            if (rv.get("review") or {}).get("status") != "APPROVED"],
        "findings": findings,
        "coverage": coverage,
        "note": "人工判读项不自动放行；finding_class=gap 须人工归因后闭环。",
    }
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(envelope, f, ensure_ascii=False, indent=2)
    print(f"[验收报告] 已写出：{md_path} / {json_path} | "
          f"自动判定={len(auto_items)} 人工判读={len(manual_items)}")


if __name__ == "__main__":
    sys.exit(main())
