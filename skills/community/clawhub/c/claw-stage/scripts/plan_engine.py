#!/usr/bin/env python3
"""工期计划引擎：按开工日、合同工期、工程量生成 WBS 与四级计划。

用法：
    python3 plan_engine.py 项目配置.json -o 计划输出.xlsx
    python3 plan_engine.py 项目配置.json --asof 2027-06-15
    python3 plan_engine.py 项目配置.json --level master

设计依据：
    公司手册 施工管理手册 2024 版 3.4.3（四级计划编制深度、五类节点、三级节点）
    references/横道图与网络图.md（CPM 六参数、关键线路）
    references/四级计划规范.md（各层级输出口径）

输出工作表：
    总进度计划 / 年度计划 / 月度计划 / 周计划 / 日报 / 里程碑节点 / 节点分级 / 校核
"""

import argparse
import json
import math
import os
import re
import sys
from datetime import date, datetime, timedelta

try:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
except ImportError:
    sys.exit("需要 openpyxl：pip install openpyxl")

# ---------------------------------------------------------------- 基础工具

CATS = ["设计", "招采", "施工准备", "实体", "验收", "移交"]
CAT_FILL = {
    "设计": "FFF2CC",
    "招采": "E2EFDA",
    "施工准备": "DDEBF7",
    "实体": "FFFFFF",
    "验收": "FCE4D6",
    "移交": "EDEDED",
}
THIN = Side(style="thin", color="9E9E9E")
BD = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
HEAD_FILL = PatternFill("solid", fgColor="D9E2F3")
CRIT_FILL = PatternFill("solid", fgColor="C00000")
BAR_FILL = PatternFill("solid", fgColor="4472C4")
DONE_FILL = PatternFill("solid", fgColor="A6A6A6")
LATE_FILL = PatternFill("solid", fgColor="ED7D31")
WARN_FILL = PatternFill("solid", fgColor="FFC7CE")

# ---------------------------------------------------------------- 节点分级样式
# 手册 3.4.3.1 原文："月进度计划……需体现一、二、三级节点（一级节点加粗）"。
# 所以「加粗」这个视觉通道只用来表达节点级别，不再拿去表达关键线路——
# 以前一版把加粗给了关键线路，导致一级节点和关键工作在表里长得一样，无法区分。
LEVEL_STYLE = {
    1: {"bold": True,  "color": "C00000", "fill": None,     "txt": "一级"},
    2: {"bold": True,  "color": "1F4E79", "fill": None,     "txt": "二级"},
    3: {"bold": False, "color": "595959", "fill": None,     "txt": "三级"},
    0: {"bold": False, "color": "000000", "fill": None,     "txt": ""},
}
LEVEL_BAR = {1: "C00000", 2: "2E75B6", 3: "9DC3E6", 0: "4472C4"}


def level_font(level, size=9):
    s = LEVEL_STYLE.get(level or 0, LEVEL_STYLE[0])
    return Font(size=size, bold=s["bold"], color=s["color"])


def level_fill(level):
    f = LEVEL_STYLE.get(level or 0, LEVEL_STYLE[0])["fill"]
    return PatternFill("solid", fgColor=f) if f else None


class CfgError(ValueError):
    """配置错误。消息面向项目人员，不暴露 Python 堆栈。

    以前配置写错（日期写成 2026-13-45、忘了 buildings）会直接抛
    ValueError / 静默按一栋生成废数据，用户看到的是 traceback 或一张
    楼栋全空的表。编制计划的人不该读堆栈。
    """


class PlanInfeasible(SystemExit):
    """算出的计划已突破要求工期（负总时差），拒绝交付。

    这种计划不能交付：它的竣工日期本身就是违约的。以前只往 issues 里
    追加一句提示，退出码仍为 0、文件照常生成，拿去报审就是拿违约计划报审。
    继承 SystemExit 是为了让 19 个入口脚本零改动地一起拦住，退出码 2。
    """

    def __init__(self, msg, code=2):
        print(msg, file=sys.stderr)
        super().__init__(code)


def _bad(msg):
    raise CfgError(msg)


def tpl_has_multi(tpl):
    """模板里有没有"必须知道有几栋/几层"的工作。

    判据取显式标记：expand=floor（按层展开）或 per_building=true（按栋复制）。
    不拿 cat=实体 兜底——单栋时它不影响结果，却会把"道路、管网"这类
    只有一个实体的骨架也拦下来，逼用户编一个楼栋名。
    """
    for t in (tpl or {}).get("tasks", []):
        if t.get("expand") == "floor" or t.get("per_building") is True:
            return True
    return False


def validate_cfg(cfg, tpl=None):
    """开工前把配置查一遍。缺项就停，不猜、不降级。

    tpl 传进来后才敢对 buildings/floors 放行：
    自带骨架里没有按栋、按层的工作时，默认成"全场 1 层"是事实，不是降级；
    住宅骨架缺楼栋清单仍然报错——那会静默少算几栋楼。
    """
    if not isinstance(cfg, dict):
        _bad("配置必须是 JSON 对象（顶层是 { }）")

    for k, cn in (("start_date", "开工日期"), ("contract_days", "合同工期")):
        if cfg.get(k) in (None, ""):
            _bad(f"缺少必填项【{cn}】（字段 {k}）")

    raw = cfg["start_date"]
    try:
        parse_date(raw)
    except Exception:
        _bad(f"开工日期不合法：{raw!r}，应为 YYYY-MM-DD（例 2026-12-01）")

    try:
        cd = float(cfg["contract_days"])
        if cd <= 0:
            raise ValueError
    except Exception:
        _bad(f"合同工期不合法：{cfg['contract_days']!r}，应为正整数天数")

    bs = cfg.get("buildings")
    if not bs:
        if tpl is not None and not tpl_has_multi(tpl):
            # 线性/单体工程：模板里没有按栋或按层的工作，"全场"就是全部，不是猜的
            cfg["buildings"] = [{"name": "全场", "floors": 1}]
            cfg["_buildings_auto"] = ("未提供，按「全场」单实体编制；"
                                      "若实际是多栋/多标段，请在配置里写 buildings，"
                                      "否则各栋工作只排一遍")
            bs = cfg["buildings"]
        else:
            # 关键：不能默认按一栋算。以前缺这个字段会静默生成一份
            # "楼栋"列全空的计划，看起来正常，实际少了几栋楼的全部工作。
            _bad("缺少楼栋清单（buildings）。请写成 "
                 '[{"name":"1#楼","floors":26},{"name":"2#楼","floors":26}]；'
                 "不会默认按一栋算。"
                 "若这份骨架本来就没有按栋/按层的工作（如市政道路、管网），"
                 "在模板任务上不要写 expand=floor / per_building=true，"
                 "或显式写 [{\"name\":\"全线\",\"floors\":1}]")
    if not isinstance(bs, list):
        _bad("楼栋清单（buildings）必须是数组")

    names = set()
    for i, b in enumerate(bs, 1):
        if not isinstance(b, dict):
            _bad(f"楼栋清单第 {i} 项应为对象，如 {{\"name\":\"1#楼\",\"floors\":26}}")
        nm = (b.get("name") or "").strip()
        if not nm:
            _bad(f"楼栋清单第 {i} 项缺名称（name）")
        if nm in names:
            _bad(f"楼栋名称重复：{nm}。重名会让台账无法按栋筛选")
        names.add(nm)
        fl = b.get("floors") or cfg.get("floors")
        if not isinstance(fl, (int, float)) or fl <= 0:
            if tpl is not None and not any(t.get("expand") == "floor"
                                           for t in tpl.get("tasks", [])):
                b["floors"] = 1          # 骨架不按层展开，层数只是台账里的一列
                fl = 1
            else:
                _bad(f"楼栋「{nm}」缺层数（floors），或在配置顶层给默认层数")

    qty = cfg.get("quantities")
    if qty is not None and not isinstance(qty, dict):
        _bad("工程量（quantities）必须是对象，键为量项名、值为数字")
    for k, v in (qty or {}).items():
        if v is not None and not isinstance(v, (int, float)):
            _bad(f"工程量「{k}」应为数字，当前是 {v!r}")

    return cfg


def parse_date(s):
    """宽松解析日期。空值返回 None（调用方自己判断），其余格式错照旧抛错——
    不能让"空单元格"和"写错的日期"混成同一类错误。"""
    if s is None or (isinstance(s, str) and not s.strip()):
        return None
    if isinstance(s, datetime):
        return s.date()
    if isinstance(s, date):
        return s
    if isinstance(s, (int, float)) and 20000 <= int(s) <= 80000:
        return date(1899, 12, 30) + timedelta(days=int(s))
    txt = str(s).strip().replace("/", "-").replace(".", "-").replace("年", "-").replace("月", "-").replace("日", "")
    if re.fullmatch(r"\d{8}", txt):
        return date(int(txt[:4]), int(txt[4:6]), int(txt[6:]))
    y, m, d = (int(x) for x in txt.split("-")[:3])
    return date(y, m, d)


def fmt(d):
    return d.strftime("%Y-%m-%d") if d else ""


CAL_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "..", "assets", "calendar-cn.json")


# 节假日使用策略
#   spring_festival_only  只把春节整段当停工日（默认）——工地除春节外基本连续施工
#   all_national          全部法定节假日都停
#   none                  一天都不扣，只按项目自定停工区间与周末
HOLIDAY_POLICIES = ("spring_festival_only", "all_national", "none")
POLICY_LABEL = {
    "spring_festival_only": "只扣春节",
    "all_national": "扣全部法定节假日",
    "none": "不扣国家节假日",
}


def load_cn_calendar(start, end, path=None, policy="spring_festival_only"):
    """取区间内的停工节假日与调休补班日。

    返回 (holidays, workdays, missing_years)：
      holidays      形如 [["2027-02-05","2027-02-13"], ...]，已按 policy 过滤
      workdays      调休上班的周末，形如 ["2027-01-31", ...]；policy=none 时为空
      missing_years 区间覆盖但库里没有的年份，调用方须在输出里标注"按纯周末估算"

    policy 决定哪些节日算停工：默认只认春节，其余节日按项目照常施工处理。
    调休补班的周末在 spring_festival_only 与 all_national 下都算工作日。

    缺年份不报错、不猜数：把缺口交回调用方标注，比编一份假安排安全。
    """
    if policy not in HOLIDAY_POLICIES:
        raise ValueError("holiday_policy 只能是 %s，收到 %r"
                         % ("、".join(HOLIDAY_POLICIES), policy))
    p = path or CAL_PATH
    years = {}
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            years = (json.load(f) or {}).get("years") or {}
    hol, wrk, missing = [], [], []
    if policy == "none":
        return hol, wrk, missing
    for y in range(start.year, end.year + 1):
        node = years.get(str(y))
        if not node:
            missing.append(y)
            continue
        for item in node.get("holidays") or []:
            if isinstance(item, dict):
                a, b, nm = item.get("start"), item.get("end"), item.get("name") or ""
            else:                                   # 兼容旧格式 [[a, b]]
                a, b, nm = item[0], item[1], ""
            if policy == "spring_festival_only" and nm and nm != "春节":
                continue
            # 裁到查询区间，免得"计入停工 N 天"把整年的假日都算进来
            a2 = max(parse_date(a), start)
            b2 = min(parse_date(b), end)
            if a2 <= b2:
                hol.append([fmt(a2), fmt(b2)])
        for x in node.get("workdays") or []:
            d = parse_date(x)
            if start <= d <= end:
                wrk.append(x)
    return hol, wrk, missing


class Cal:
    """工程日历：把"工作日偏移"映射为自然日期，自动跳过停工期与法定节假日。"""

    def __init__(self, start, holidays=None, rest_weekdays=None, span=3650,
                 workdays=None):
        self.start = start
        hol = set()
        for a, b in (holidays or []):
            d0, d1 = parse_date(a), parse_date(b)
            cur = d0
            while cur <= d1:
                hol.add(cur)
                cur += timedelta(days=1)
        # 调休补班：本应休息的周末要上班。落在放假期内的仍按放假处理。
        extra = set()
        for x in (workdays or []):
            try:
                extra.add(parse_date(x))
            except (TypeError, ValueError):
                continue
        rest = set(rest_weekdays or [])
        self.days = [
            d
            for d in (start + timedelta(days=i) for i in range(span))
            if d not in hol and (d.weekday() not in rest or d in extra)
        ]

    def date(self, off):
        # 纯向下取整，不加容差：ef 是"排外"终点，调用方传 t["ef"]-1e-9 时正好落到
        # 前一个工作日；若加正容差会把 59.999999999 顶成 60，完成日又晚一天。
        i = int(math.floor(float(off)))
        i = max(0, min(i, len(self.days) - 1))
        return self.days[i]

    def index_of(self, d):
        for i, x in enumerate(self.days):
            if x >= d:
                return i
        return len(self.days) - 1


def month_key(d):
    return f"{d.year}-{d.month:02d}"


def month_range(start, end):
    out = []
    y, m = start.year, start.month
    while (y, m) <= (end.year, end.month):
        out.append(f"{y}-{m:02d}")
        m += 1
        if m > 12:
            y, m = y + 1, 1
    return out


# ---------------------------------------------------------------- 任务构建

def load_template(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


# 工程量单位与 qty_key 绑定：键就决定了量的物理含义，单位不该另填一遍，
# 否则同一份量在台账里是"600"，看不出是 600m³ 还是 600m²。
# 依据：GB 50854 房屋建筑与装饰工程计量规范的项目单位。
QTY_UNITS = {
    "earthwork_m3": "m³",
    "concrete_basement_m3": "m³",
    "concrete_upper_m3": "m³",
    "masonry_m3": "m³",
    "facade_m2": "m²",
    "plaster_m2": "m²",
    "pile_root": "根",
    "roof_m2": "m²",
    "mep_m": "m",
    "finish_m2": "m²",
    "pipe_m": "m",
    "road_m2": "m²",
    "elevator_unit": "台",
    "equip_unit": "台",
}


def unit_of(t):
    """任务工程量的单位。qty_key 优先，其次模板显式 unit，都没有就留空——
    不猜。空单位会进自检清单，逼着把 qty_key 补齐。"""
    return t.get("unit") or QTY_UNITS.get(t.get("qty_key") or "", "")


def fmt_qty(t):
    """工程量显示成"45000m³"，不是裸数字——裸数字看不出是方还是平方，报量时报错。"""
    q = t.get("qty")
    return f"{q:g}{t.get('unit') or ''}" if isinstance(q, (int, float)) else ""


def labor_check(tasks):
    """按《劳动力配置》§三 校核式反算所需人数：

        所需人数 = 工程量 ÷ (单人日工效 × 计划工期 × 0.9)

    结果写回 need_crew / crew_gap。只在"有量、有工效、有工期"三者齐全时算，
    缺任一项就留空，不拿默认值凑数。
    """
    for t in tasks:
        qty, prod, dur = t.get("qty"), t.get("prod"), t.get("dur")
        t["need_crew"] = None
        t["crew_gap"] = None
        # 机械产能（如挖机 800m³/台班）不能除出"人数"，两者量纲不同
        if t.get("prod_basis") == "机":
            continue
        if qty and prod and dur:
            need = float(qty) / (float(prod) * float(dur) * 0.9)
            t["need_crew"] = round(need, 1)
            crew = t.get("crew")
            t["crew_gap"] = round(float(crew) - need, 1) if crew else None
    return tasks


def resolve_dur(t, qty, floors):
    """确定任务持续时间（工作日）。工程量优先，其次基准天数。"""
    if "floor_rate" in t:
        return float(t["floor_rate"]) * floors
    if "dur" in t:
        base = float(t["dur"])
        key = t.get("qty_key")
        if key and qty.get(key) and t.get("prod"):
            crew = float(t.get("crew") or 1)
            calc = float(qty[key]) / (float(t["prod"]) * crew * 0.9)
            # 工程量法只作为校验，不推翻基准值；偏差超 30% 记提示
            t["_qty_days"] = calc
            t["_qty_flag"] = abs(calc - base) / base > 0.3
        return base
    key = t.get("qty_key")
    if key and qty.get(key) and t.get("prod"):
        crew = float(t.get("crew", 1))
        return max(1.0, float(qty[key]) / (float(t["prod"]) * crew * 0.9))
    return 1.0


SYSTEM_RATE = {
    # 结构体系 → 该体系下的标准层节拍（天/层）。取值依据 references/工期定额与算法.md 第八节。
    "cast_al": "现浇-铝模+爬架（5 天/层）",
    "cast_wood": "现浇-木模+悬挑架（6 天/层）",
    "precast_frame": "装配式框架-叠合板+预制楼梯（12-13 天/层）",
    "precast_wall": "装配式剪力墙-预制墙+叠合板（8-9 天/层）",
}


ALC_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "..", "assets", "alc-params.json")
_ALC_CACHE = {}


def load_alc(path=None):
    """读 ALC 工艺参数库。缺文件返回空字典，不阻断出表。"""
    p = path or ALC_PATH
    if p in _ALC_CACHE:
        return _ALC_CACHE[p]
    d = {}
    if os.path.exists(p):
        try:
            with open(p, encoding="utf-8") as f:
                d = json.load(f) or {}
        except (ValueError, OSError):
            d = {}
    _ALC_CACHE[p] = d
    return d


def alc_lag(key, default=None):
    """取 ALC 强制间隔天数，如 alc_lag('安装到开槽')。"""
    node = (load_alc().get("强制间隔") or {}).get(key) or {}
    v = node.get("days")
    return float(v) if isinstance(v, (int, float)) else default


QUOTA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                          "..", "assets", "quota-rates.json")
_QUOTA_CACHE = {}


def load_quota(path=None):
    """读定额工效库。缺文件返回空字典，不阻断出表。"""
    p = path or QUOTA_PATH
    if p in _QUOTA_CACHE:
        return _QUOTA_CACHE[p]
    d = {}
    if os.path.exists(p):
        try:
            with open(p, encoding="utf-8") as f:
                d = json.load(f) or {}
        except (ValueError, OSError):
            d = {}
    _QUOTA_CACHE[p] = d
    return d


def quota_days(qty, key, crew=1.0, shift=1.0, pick="mid", basis="field"):
    """按定额/产量反算工期（日历天，未扣节假日）。

    basis="field"（默认，排工期用）：工期 = 工程量 ÷ (单工日产量 × 人数 × 班次)
    basis="quota"（校核上限用）：工期 = 工程量 × 单位工日消耗 ÷ (人数 × 班次)

    两口径差 1.5-2.5 倍，原因见 assets/quota-rates.json 的「两口径差异」。
    没有该子目或没有工程量时返回 None——不拿默认值凑数。
    """
    node = (load_quota().get("工效_定额工日") or {}).get(key) or {}
    if not qty:
        return None
    rng = node.get("prod") if basis == "field" else node.get("workdays")
    if not rng or len(rng) != 2:
        rng = node.get("workdays")
        if not rng or len(rng) != 2:
            return None
    lo, hi = float(rng[0]), float(rng[1])
    rate = {"lo": lo, "hi": hi}.get(pick)
    if rate is None:
        rate = (lo + hi) / 2.0
    if rate <= 0:
        return None
    denom = max(float(crew or 1), 1e-9) * max(float(shift or 1), 1e-9)
    if basis == "field":
        # 产量取下限=最慢，工期最长；与 workdays 的"下限=最省工"方向相反，故取倒数关系
        days = float(qty) / (rate * denom)
    else:
        days = float(qty) * rate / denom
    return days


def quota_check(tasks, qty=None):
    """用定额工日校核计划工期是否低于定额下限。

    定额工日含制作、运输、周转摊销，反算出的工期是"上限"意义上的慢值，
    因此只在下限（pick="lo"，即最省工的情形）仍明显长于计划时才提示：
      计划 < 定额最省工情形 × 0.7 → 标记 _quota_flag=True
    只做提示，不改计划值——计划工期由方案/合同定，定额只当校核尺。
    返回提示行列表。
    """
    qty = qty or {}
    notes = []
    for t in tasks:
        key = t.get("quota_key")
        if not key:
            continue
        q = t.get("qty") or qty.get(t.get("qty_key") or "")
        if not q:
            continue
        crew = t.get("crew") or t.get("need_crew") or 0
        if not crew:
            continue
        lo_days = quota_days(q, key, crew=crew, shift=t.get("shift", 1),
                             pick="lo", basis="quota")
        dur = t.get("dur")
        if not lo_days or not dur:
            continue
        t["_quota_days_lo"] = round(lo_days, 1)
        if float(dur) < lo_days * 0.7:
            t["_quota_flag"] = True
            notes.append("%s：计划 %g 天，定额最省工情形 %0.1f 天（%g 人），偏紧"
                         % (t.get("name"), float(dur), lo_days, crew))
    return notes


def apply_system(cfg, tpl):
    """按结构体系与墙体做法覆盖模板里的标准层节拍。

    模板给的 floor_rate 是单一值，套到装配式项目上会少算吊装工期；
    套到铝模项目上又可能沿用了抢工值。这里统一按体系取值，并留痕说明来源。
    返回提示行，供 CLI 打印，让人看得见"这次按什么体系排的"。
    """
    sysname = str(cfg.get("structure_system") or "cast_al").lower()
    wall = str(cfg.get("wall_system") or "masonry").lower()
    notes = []
    # 模板在同一进程内可能被多次实例化。先把紧前关系还原到模板原样，
    # 否则上一次 ALC 加的 FS+7 会残留到下一次砌体，变成幂等性错误。
    for t in tpl["tasks"]:
        if "_preds_orig" in t:
            t["preds"] = [list(p) for p in t["_preds_orig"]]
        elif t.get("preds") is not None:
            t["_preds_orig"] = [list(p) for p in t["preds"]]
    if sysname not in SYSTEM_RATE:
        notes.append("结构体系「%s」不认识，按 cast_al 处理；可选：%s"
                     % (sysname, "、".join(SYSTEM_RATE)))
        sysname = "cast_al"
    for t in tpl["tasks"]:
        m = t.get("floor_rate_by_system") or {}
        if m:
            v = m.get(sysname) or m.get("default")
            if v:
                old = t.get("floor_rate")
                t["floor_rate"] = float(v)
                t["prod_basis"] = SYSTEM_RATE.get(sysname, "")
                t["note"] = ((t.get("note") or "") +
                             "｜按%s取 %.1f 天/层" % (SYSTEM_RATE[sysname], float(v))).strip("｜")
                if old and abs(float(old) - float(v)) > 1e-9:
                    notes.append("%s：%s → %.1f 天/层" % (t["name"], old, float(v)))
        mw = t.get("floor_rate_by_wall") or {}
        if mw:
            v = mw.get(wall) or mw.get("default")
            if v:
                t["floor_rate"] = float(v)
        # ALC 条板：安装后须满 7 天（嵌缝砂浆达设计强度、常温不少于 7d）才允许水电开槽
        if wall == "alc" and t.get("id") == "E08":
            lag = alc_lag("安装到开槽", 7.0)
            t["preds"] = [[p[0], p[1], lag] if p[0] == "E05" else p
                          for p in t.get("preds", [])]
            basis = ((load_alc().get("强制间隔") or {}).get("安装到开槽") or {}).get("依据") or ""
            t["note"] = ((t.get("note") or "") +
                         "｜ALC 条板安装后 %g 天方可开槽，已按 FS+%g 挂接" % (lag, lag)).strip("｜")
            notes.append("墙体做法 ALC：机电开槽与二次结构之间留 %g 天（%s）"
                         % (lag, basis[:40] if basis else "方案原文"))
            eff = (load_alc().get("安装工效") or {}).get("value")
            if not isinstance(eff, (int, float)):
                notes.append("ALC 安装工效库内为空（三份方案只给人数不给单位工效），"
                             "现按 %.1f 天/层估算，须用劳务报价或首两层实测替换"
                             % float(t.get("floor_rate") or 0))
    e04 = next((t for t in tpl["tasks"] if t.get("id") == "E04" and "floor_rate" in t), None)
    head = "主体结构按 %s" % SYSTEM_RATE[sysname]
    if e04:
        head += "，%.1f 天/层" % float(e04["floor_rate"])
    notes.insert(0, head)
    return notes


def build_tasks(cfg, tpl):
    """实例化模板：算工期、按栋复制、按层展开、解析紧前关系。

    复制规则：
      - 实体类任务按楼栋复制（模板可写 "per_building": false 关闭，如室外工程）；
      - 楼栋内按层展开（expand=floor）；
      - 紧前关系跟随同栋下标；跨到未复制任务时保留原 id。
    """
    floors = int(cfg.get("floors", 26))
    qty = cfg.get("quantities", {}) or {}
    buildings = cfg.get("buildings") or [{"name": ""}]
    multi = len(buildings) > 1
    b_lag = float(cfg.get("building_lag", 0))
    pins = cfg.get("pins") or {}          # 任务级固定开始日：{"E05": "2027-03-01"}

    # 0) 按项目条件剔除不适用工作（如无裙房项目剔除裙房移交）
    has_podium = bool(cfg.get("has_podium"))
    tpl = dict(tpl)
    tpl["tasks"] = [t for t in tpl["tasks"]
                    if not (t.get("requires") == "podium" and not has_podium)]
    # 结构体系与墙体做法决定标准层节拍与工序间隔，先覆盖模板值再算工期。
    # 只有按层展开的骨架才有"标准层节拍"，道路/管网/装修骨架套这条会写出
    # "主体结构按现浇-铝模"这种与实际无关的说明，反而误导。
    if any(t.get("expand") == "floor" for t in tpl["tasks"]):
        cfg["_system_notes"] = apply_system(cfg, tpl)
    else:
        cfg["_system_notes"] = []

    # 1) 判定哪些模板任务按栋复制
    copy_set = set()
    if multi:
        for t in tpl["tasks"]:
            if t.get("expand") == "floor":
                copy_set.add(t["id"])
            elif t.get("per_building") is True:
                copy_set.add(t["id"])
            elif t.get("cat") == "实体" and t.get("per_building", True):
                copy_set.add(t["id"])

    def inst_id(tid, bi):
        return f"{tid}_{bi + 1}" if tid in copy_set else tid

    # 2) 生成实例（暂不含楼层展开）
    raw = []
    for t in tpl["tasks"]:
        targets = list(enumerate(buildings)) if t["id"] in copy_set else [(None, buildings[0])]
        for bi, b in targets:
            bn = b.get("name", "") if bi is not None else ""
            bf = int(b.get("floors", floors)) if bi is not None else floors
            iid = inst_id(t["id"], bi if bi is not None else 0)
            raw.append(
                {
                    "tpl": t,
                    "tpl_id": t["id"],
                    "id": iid,
                    "bi": bi,
                    # 不按栋复制的任务（竣工验收、室外管网、泵房设备…）是全场口径，
                    # 楼栋列留空会让现场按楼栋筛选时整条漏掉。显式写「全场」。
                    "building": bn or "全场",
                    "floors": bf,
                    "name": (f"{bn} {t['name']}".strip() if bn and t["id"] in copy_set else t["name"]),
                }
            )

    # 3) 解析紧前（按同栋下标重定向，未复制任务保持原 id）
    def map_pred(pid, bi):
        if pid in copy_set:
            # 未复制任务引用按栋复制任务时，挂到末栋（最晚完成），避免悬空
            return f"{pid}_{(bi + 1) if bi is not None else len(buildings)}"
        return pid

    def map_preds(pid, bi):
        """支持 pid 末尾写 * —— 表示"所有栋"，如 V01* 即 V01_1、V01_2 …
        竣工验收必须等每一栋都完成，不能只挂最后一栋。"""
        if str(pid).endswith("*"):
            base = pid[:-1]
            if base in copy_set:
                return [f"{base}_{k + 1}" for k in range(len(buildings))]
            return [base]
        return [map_pred(pid, bi)]

    # 哪些模板任务按层展开——用于识别"层间穿插"的前置工序
    floor_set = {t["id"] for t in tpl["tasks"] if t.get("expand") == "floor"}

    def tpl_of(inst_id):
        """把实例 id 还原为模板 id（E04_1@F3 → E04）。"""
        base = str(inst_id).split("@")[0]
        m = re.match(r"^(.*)_(\d+)$", base)
        if m and m.group(1) in floor_set:
            return m.group(1)
        return base

    tasks = []
    for r in raw:
        t = r["tpl"]
        dur = resolve_dur(t, qty, r["floors"])
        preds = []
        for pid, typ, lag in t.get("preds", []):
            for q in map_preds(pid, r["bi"]):
                preds.append([q, typ, lag])
        base = {
            "id": r["id"],
            "tpl_id": t["id"],          # 实例→模板的对应关系，节点清单靠它挂接
            "wbs": t.get("wbs", ""),
            "name": r["name"],
            "cat": t.get("cat", "实体"),
            "level": int(t.get("level", 0)),
            "resp": t.get("resp", ""),
            "dur": dur,
            "preds": preds,
            "qty": qty.get(t["qty_key"]) if t.get("qty_key") else None,
            "unit": unit_of(t),
            "prod": t.get("prod"),
            "prod_basis": t.get("prod_basis"),
            "crew": t.get("crew"),
            "note": "",
            "floor": None,
            "building": r["building"],
            "pin_date": pins.get(iid) or pins.get(t["id"]),
            "_qty_days": t.get("_qty_days"),
            "_qty_flag": t.get("_qty_flag", False),
        }

        if t.get("expand") == "floor" and r["floors"] > 1:
            rate = float(t["floor_rate"])
            n_lead = int(t.get("interleave") or 0)
            # 层间穿插：本工序第 i 层，在前置工序第 (i+n_lead-1) 层完成后开始。
            # n_lead=0 时退化为"前置全部完成"（原行为）；>0 即真实流水穿插。
            leads, others = [], []
            for pid, typ, lag in preds:
                if n_lead and tpl_of(pid) in floor_set and tpl_of(pid) != r["tpl_id"]:
                    leads.append((pid, lag))     # 穿插也要带搭接天数，如 ALC 的 7 天间隔
                else:
                    others.append([pid, typ, lag])
            prev = None
            for i in range(1, r["floors"] + 1):
                fid = f"{r['id']}@F{i}"
                p = []
                if i == 1:
                    p.extend([list(x) for x in others])
                    for lid, lag in leads:
                        k = min(n_lead, r["floors"])          # 第 1 层 ← 前置第 n_lead 层
                        p.append([f"{lid}@F{k}", "FS", lag])
                else:
                    p.append([prev, "FS", 0])                  # 同工序上下层串联
                    for lid, lag in leads:
                        k = min(i + n_lead - 1, r["floors"])   # 随前置往上追，封顶后钉住
                        p.append([f"{lid}@F{k}", "FS", lag])
                tasks.append(
                    dict(
                        base,
                        id=fid,
                        name=f"{r['name']} {i}层",
                        dur=rate,
                        preds=p,
                        floor=i,
                        qty=(round(base["qty"] / r["floors"], 3) if base["qty"] else None),
                    )
                )
                prev = fid
        else:
            tasks.append(base)

    # 4) 把指向"已展开父任务"的紧前关系，重定向到首层（SS/SF）或末层（FS/FF）
    ids = {t["id"] for t in tasks}
    first, last = {}, {}
    for t in tasks:
        if "@F" in t["id"]:
            p, f = t["id"].split("@F")
            if p not in first:
                first[p] = t["id"]
            if int(f) > int(last.get(p, f"{p}@F0").split("@F")[1]):
                last[p] = t["id"]
    for t in tasks:
        newp = []
        for pid, typ, lag in t["preds"]:
            if pid in first:
                pid = first[pid] if typ in ("SS", "SF") else last[pid]
            newp.append([pid, typ, lag])
        t["preds"] = newp

    # 5) 多栋梯队：第 k 栋首层 SS 于第 1 栋首层
    if multi and b_lag:
        by_id = {t["id"]: t for t in tasks}
        for bi in range(2, len(buildings) + 1):
            for r in raw:
                if r["bi"] != bi - 1:
                    continue
                anchor = f"{r['id']}@F1" if f"{r['id']}@F1" in ids else r["id"]
                ref = f"{r['tpl_id']}_1@F1"
                if ref not in ids:
                    ref = f"{r['tpl_id']}_1"
                if ref in ids and anchor in by_id:
                    by_id[anchor]["preds"].append([ref, "SS", b_lag * (bi - 1)])
    return tasks


# ---------------------------------------------------------------- 统一入口

DEFAULT_TPL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                           "assets", "wbs-template-residential.json")
DEFAULT_NODES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                             "assets", "nodes-residential.json")


def trim_before(tasks, tpl, start_key):
    """按模板顺序剔除 start_key 之前的工作，支持"从中间任意一道工序起排"。

    场景：接手已开工项目、只排剩余阶段、或业主指定某道工序进场日。
    模板数组顺序即 WBS 顺序，所以"之前"有确定含义，不靠猜。

    start_key 依次尝试：模板 id（E05）→ 实例 id（E05_1）→ 名称关键词（二次结构）。
    返回 (kept, dropped_tpl_ids, start_name, cut, orphans)。
    cut     被剔除工作仍被保留工作引用、因而断开的约束条数——必须报出来，
            否则用户会以为"前面那些工作还在约束我"。
    orphans 因剪枝而一条约束都不剩、只能从起排日起算的工作。这些工作里，
            实体类从起点开工通常是对的（主体封顶→屋面可上），但验收/移交类
            往往是前序阶段的收尾（地基验收、主体分部验收），本就该已完成，
            不该出现在剩余计划里。不猜，交给用户按 --exclude 处理。
    """
    order = [t["id"] for t in tpl["tasks"]]
    idx = None
    start_name = ""
    if start_key in order:
        idx = order.index(start_key)
    else:
        hit = next((t for t in tasks if t["id"] == start_key), None)
        if hit and hit.get("tpl_id") in order:
            idx = order.index(hit["tpl_id"])
            start_name = hit["name"]
    if idx is None:
        for i, tid in enumerate(order):
            t = next((x for x in tpl["tasks"] if x["id"] == tid), None)
            if t and start_key in t["name"]:
                idx = i
                start_name = t["name"]
                break
    if idx is None:
        raise ValueError(f"找不到起始工作「{start_key}」。可选："
                         + "、".join(f"{t['id']} {t['name']}" for t in tpl["tasks"]))
    drop = set(order[:idx])
    if not start_name:
        start_name = next(t["name"] for t in tpl["tasks"] if t["id"] == order[idx])
    kept = [t for t in tasks if t.get("tpl_id") not in drop]
    kept_ids = {t["id"] for t in kept}
    cut = 0
    orphans = []
    for t in kept:
        before = len(t["preds"])
        t["preds"] = [p for p in t["preds"] if p[0] in kept_ids]
        cut += before - len(t["preds"])
        if before and not t["preds"] and t.get("cat") in ("验收", "移交"):
            orphans.append(t)
    return kept, drop, start_name, cut, orphans


def match_task_keys(tasks, keys):
    """按 实例id / 模板id / 名称关键词 找出要排除的工作实例。"""
    ids = set()
    for k in keys:
        k = str(k).strip()
        if not k:
            continue
        ids.update(t["id"] for t in tasks
                   if t["id"] == k or t.get("tpl_id") == k or k in t["name"])
    return ids


def drop_tasks(tasks, ids):
    """剔除指定工作并把指向它们的紧前关系一并断开。返回 (kept, 断开条数)。"""
    kept = [t for t in tasks if t["id"] not in ids]
    kept_ids = {t["id"] for t in kept}
    cut = 0
    for t in kept:
        b = len(t["preds"])
        t["preds"] = [p for p in t["preds"] if p[0] in kept_ids]
        cut += b - len(t["preds"])
    return kept, cut


def resolve_template(cfg, tpl_path=None):
    """定骨架文件：命令行 --template > 配置里的 template > 住宅默认。

    配置里写 `"template": "road-tpl.json"`（相对配置文件所在目录），
    这份配置就自带骨架了——否则换个入口（plan_adapter、export_formats）
    忘了带 --template，就会静默按住宅骨架排一遍，出来的日期全是错的。
    """
    if tpl_path:
        return tpl_path
    v = (cfg or {}).get("template")
    if v:
        p = str(v)
        if not os.path.isabs(p):
            base = (cfg or {}).get("_cfg_dir") or os.getcwd()
            p = os.path.join(base, p)
        if os.path.exists(p):
            return p
        raise ValueError(f"配置里指定的骨架不存在：{v}（解析为 {p}）")
    return DEFAULT_TPL


def prepare(cfg, tpl_path=None, node_path=None, strict=True,
            from_key=None, from_date=None, exclude=None):
    """模板 → 实例 → CPM → 日历 → 三级节点级别。所有脚本都必须走这里。

    以前各脚本各自 build_tasks + cpm + 建日历，节点级别由模板手写，
    改了模板不去改节点清单就对不上。现在只有这一个入口：
    节点日期取自 CPM 结果，级别取自节点清单，两边永远同源。

    from_key / from_date —— 从中间任意一道工序起排：
      剔除该工序之前的全部工作，剩余工作一律不早于 from_date。
      不给 from_date 时用配置里的 start_date。

    返回 (tasks, cal, tc, tp, issues, node_rows)。
    """
    import nodes as _N

    tpl_file = resolve_template(cfg, tpl_path)
    tpl = load_template(tpl_file)
    try:
        validate_cfg(cfg, tpl)             # 缺项就停，不猜（模板决定 buildings 能否省）
    except CfgError as e:
        print(f"✗ 配置不完整：{e}", file=sys.stderr)
        print("  请修正配置文件后重跑。缺什么补什么，不要用空值跑通流程。",
              file=sys.stderr)
        raise SystemExit(2)
    if cfg.get("_buildings_auto"):
        print("  · 楼栋：" + cfg["_buildings_auto"])
    tasks = build_tasks(cfg, tpl)
    for _n in cfg.get("_system_notes") or []:
        print("  · 体系：%s" % _n)
    req_cal = float(cfg["contract_days"]) if cfg.get("contract_days") else None
    sd = parse_date(cfg.get("start_date", "2026-01-01"))
    # 任务级固定开始日（已开工、业主指定进场日）
    hol = list(cfg.get("holidays") or [])          # 项目自定停工区间（春节、雨季、疫情）
    wrk, missing = [], []
    policy = str(cfg.get("holiday_policy") or "spring_festival_only").strip().lower()
    if cfg.get("use_national_calendar", True):
        h2, wrk, missing = load_cn_calendar(sd, sd + timedelta(days=365 * 5),
                                            policy=policy)
        hol = hol + h2                             # 国家节假日（按策略过滤）与项目停工区间取并集
        print("  · 节假日口径：%s" % POLICY_LABEL[policy])
    else:
        print("  · 节假日口径：不启用国家节假日日历，只扣项目自定停工区间")
    if missing:
        print("  · 注意：%s 年国家放假安排未录入，该年只扣项目停工区间，"
              "工期偏乐观。可在 assets/calendar-cn.json 补录。"
              % "、".join(str(x) for x in missing))
    cal = Cal(sd, hol, cfg.get("rest_weekdays"), workdays=wrk)
    # 合同工期是日历天，CPM 算的是工作日偏移——必须换算到同一把尺子再比。
    # 以前直接拿 497 个工作日去比 540 个日历天，557 日历天的计划照样报"✓ 满足"。
    req = (float(cal.index_of(sd + timedelta(days=int(req_cal) - 1)))
           if req_cal else None)

    # 从中间工序起排：先剪枝再正推，剪掉的紧前关系不能留着当约束
    floor = 0.0
    dropped = set()
    if from_key:
        tasks, dropped, start_name, cut, orphans = trim_before(tasks, tpl, from_key)
        fd = parse_date(from_date) if from_date else sd
        if fd < sd:
            raise ValueError(f"起点日期 {fmt(fd)} 早于开工日 {fmt(sd)}，"
                             f"那样前面那些工作不该被剔除")
        floor = float(cal.index_of(fd))
        print(f"  · 起排工序：{start_name}｜起点 {fmt(fd)}")
        print(f"  · 已剔除该工序之前 {len(dropped)} 项模板工作"
              f"（实例剩 {len(tasks)} 项），断开跨阶段紧前 {cut} 条")
        if orphans:
            uniq = {}
            for t in orphans:
                uniq.setdefault(t.get("tpl_id"), t)
            print(f"  · 注意：{len(orphans)} 项验收/移交因前序被剔而失去约束，"
                  f"从起点日起算，通常本应已完成：")
            for t in list(uniq.values())[:8]:
                print(f"      {t['id']} {t['name']}")
            print(f"    如不该出现在剩余计划里，加 --exclude "
                  f"{','.join(x['tpl_id'] for x in list(uniq.values())[:3])} 排除")

    if exclude:
        ex_ids = match_task_keys(tasks, exclude)
        if not ex_ids:
            raise ValueError(f"要排除的工作一个都没匹配上：{exclude}")
        names = [t["name"] for t in tasks if t["id"] in ex_ids]
        dropped |= {t.get("tpl_id") for t in tasks
                    if t["id"] in ex_ids and t.get("tpl_id")}
        tasks, cut2 = drop_tasks(tasks, ex_ids)
        print(f"  · 已排除 {len(ex_ids)} 项："
              + "、".join(names[:6]) + ("…" if len(names) > 6 else "")
              + f"（断开紧前 {cut2} 条）")

    # 任务级固定开始日（已开工、业主指定进场日）
    for t in tasks:
        pd = t.pop("pin_date", None)
        if pd:
            t["pin"] = float(cal.index_of(parse_date(pd)))
    tc, tp, issues = cpm(tasks, req, floor=floor)
    for t in tasks:
        t["s"] = cal.date(t["es"])
        t["e"] = cal.date(max(t["ef"] - 1e-9, t["es"]))

    # 三级节点清单是"住宅那一套"的参考，不是所有骨架都必须套。
    # 用户自带骨架（道路、管网、装修、专项工程）时默认不套，避免一次刷 44 条
    # "模板里没有工作 E03"这种噪音——那不是错误，是骨架本来就不一样。
    is_res_tpl = os.path.abspath(tpl_file) == os.path.abspath(DEFAULT_TPL)
    if node_path is None and not is_res_tpl:
        nrows = []
        nissues = []
        print("  · 三级节点：自带骨架，未套住宅节点清单（要套就加 --nodes 你的节点.json，"
              "格式见 assets/nodes-residential.json）")
    else:
        ndef = _N.load(node_path or DEFAULT_NODES)
        # 与工作同一套适用性判断：无裙房项目，裙房移交节点也不该出现
        if not cfg.get("has_podium"):
            ndef = [n for n in ndef if n.get("requires") != "podium"]
        nrows, nissues = _N.expand(ndef, tasks, cal)
        if dropped:
            # 被剔除工作对应的节点必然锚不上，那是剪枝的结果不是缺陷，静默
            nissues = [x for x in nissues
                       if not any(f"工作 {d}" in x for d in dropped)]
        if nissues:
            # 44 条一条条刷会把真正的工期问题淹掉。缺锚点的先汇总，其余照报。
            miss = [x for x in nissues if "模板里没有工作" in x]
            rest = [x for x in nissues if "模板里没有工作" not in x]
            if miss:
                print(f"  · 节点清单里 {len(miss)} 个锚点在本骨架中不存在（自定义骨架常见），"
                      f"已跳过：")
                print("      " + "；".join(x.split("：")[0] for x in miss[:6])
                      + ("…" if len(miss) > 6 else ""))
            nissues = rest
        if nrows:
            _N.apply_levels(tasks, nrows)
        else:
            for t in tasks:
                t["nodes"] = []          # 保留模板自带的 level（用户自己标的一/二/三级）
        for iss in nissues[:5]:
            issues.append(iss)
    labor_check(tasks)          # 工效反算放在最后：此时 dur 已是最终值
    # 有量无单位＝数出来了却不知道是什么量，台账里没法用于配人、报量、结算
    nounit = [t for t in tasks if isinstance(t.get("qty"), (int, float)) and not t.get("unit")]
    if nounit:
        issues.append(f"有工程量但无单位：{len(nounit)} 条（如 {nounit[0]['id']}）"
                      f"——须在 QTY_UNITS 里补该 qty_key 的单位")

    # 负总时差 = 计划已突破要求工期。必须阻断：竣工日期本身就违约的计划
    # 不能生成交付物。以前只提示不拦，5 栋时最负 -201 天照样出表、退出码 0。
    neg = [t for t in tasks if t.get("tf") is not None and t["tf"] < -1e-6]
    if neg and strict:
        worst = min(neg, key=lambda t: t["tf"])
        finish = max((t.get("e") for t in tasks if t.get("e")), default=None)
        over = ""
        if req_cal and finish:
            span = (finish - cal.date(0)).days + 1
            over = (f"\n  计算工期 {span} 日历天，竣工 {fmt(finish)}，"
                    f"比合同工期 {req_cal:g} 天多 {span - req_cal:.0f} 天。")
        raise PlanInfeasible(
            f"✗ 计划不可行：{len(neg)} 条任务总时差为负，最负 {worst['tf']:.1f} 天"
            f"（{worst['name']}）。{over}\n"
            "  这不是提示，是拒绝出交付物。常见原因是并行施工的楼栋数超出"
            "资源配置（塔吊、模板、劳动力班组）或 building_lag 错开天数不足。\n"
            "  处理办法：减并行楼栋数、加资源配置、或按合同顺延合同工期。\n"
            "  确需查看数据而不阻断时，调 prepare(cfg, strict=False)。")
    return tasks, cal, tc, tp, issues + nissues, nrows


# ---------------------------------------------------------------- CPM

def cpm(tasks, requirement=None, floor=0.0):
    """六参数计算。返回 (计算工期, 问题清单)。

    floor —— 全局起点下界（工作日偏移）。从中间工序起排时，被剔除的前序任务
             不再提供紧前约束，靠这个下界保证剩余任务不早于指定起点。
    pin   —— 任务级固定开始（t["pin"]，工作日偏移）。已有实际开始日或甲方
             定死某道工序进场日时用：正推值更晚则取更晚者，并记一条问题。
    """
    ids = {t["id"]: t for t in tasks}
    issues = []
    for t in tasks:
        t["es"], t["ef"] = float(floor), float(floor) + float(t["dur"])
    floor = float(floor or 0.0)
    for t in tasks:
        for pid, typ, lag in t["preds"]:
            if pid not in ids:
                issues.append(f"{t['name']}：紧前 {pid} 不存在，已忽略")

    for _ in range(len(tasks) * 3 + 5):
        changed = False
        for t in tasks:
            es = floor
            for pid, typ, lag in t["preds"]:
                p = ids.get(pid)
                if not p:
                    continue
                if typ == "FS":
                    v = p["ef"] + lag
                elif typ == "SS":
                    v = p["es"] + lag
                elif typ == "FF":
                    v = p["ef"] + lag - t["dur"]
                else:
                    v = p["es"] + lag - t["dur"]
                es = max(es, v)
            pin = t.get("pin")
            if pin is not None:
                if pin > es + 1e-6:
                    es = float(pin)
                elif es > pin + 1e-6:
                    issues.append(
                        f"{t['name']}：锚定日 {pin:.0f} 早于紧前推算 {es:.0f}，"
                        f"按紧前推算（锚定日不可行）")
            if es < 0:
                es = 0.0
            if abs(es - t["es"]) > 1e-9:
                t["es"] = es
                t["ef"] = es + t["dur"]
                changed = True
        if not changed:
            break
    else:
        issues.append("⚠ 逻辑关系存在回路，正推未收敛，请检查紧前关系")

    tc = max(t["ef"] for t in tasks)
    tp = requirement if requirement else tc
    # 逆推基准：要求工期不紧于计算工期时按计算工期逆推（否则全部任务都有富余时差，
    # 关键线路无法按 TF=0 判定）；要求工期更紧时按要求工期逆推，暴露负时差。
    base = tc if (not requirement or requirement >= tc - 1e-6) else requirement
    if requirement and tc > requirement + 1e-6:
        issues.append(
            f"⚠ 计算工期 {tc:.0f} 个工作日 超要求工期 {requirement:.0f} 个工作日，"
            f"超出 {tc - requirement:.0f} 个工作日，须压缩关键线路"
        )

    succ = {t["id"]: [] for t in tasks}
    for t in tasks:
        for pid, typ, lag in t["preds"]:
            if pid in succ:
                succ[pid].append((t["id"], typ, lag))

    for t in tasks:
        t["lf"] = base
        t["ls"] = base - t["dur"]
    for _ in range(len(tasks) * 3 + 5):
        changed = False
        for t in tasks:
            cand = []
            for sid, typ, lag in succ[t["id"]]:
                s = ids[sid]
                if typ == "FS":
                    cand.append(s["ls"] - lag)
                elif typ == "SS":
                    cand.append(s["ls"] - lag + t["dur"])
                elif typ == "FF":
                    cand.append(s["lf"] - lag)
                else:
                    cand.append(s["ls"] - lag)
            lf = min(cand) if cand else base
            if abs(lf - t["lf"]) > 1e-9:
                t["lf"] = lf
                t["ls"] = lf - t["dur"]
                changed = True
        if not changed:
            break

    for t in tasks:
        t["tf"] = t["lf"] - t["ef"]
        cand = []
        for sid, typ, lag in succ[t["id"]]:
            s = ids[sid]
            cand.append(s["es"] - (lag if typ in ("FS",) else lag))
        t["ff"] = (min(cand) - t["ef"]) if cand else (base - t["ef"])
        t["critical"] = t["tf"] <= 1e-6
        if t["tf"] < -1e-6:
            issues.append(f"{t['name']}：总时差 {t['tf']:.1f} 天（负值，已突破要求工期）")
    return tc, tp, issues


def finish_date(tasks, cal=None):
    """实际完工日：最后一项工作的完成日。

    不要用 cal.date(tc)：tc 是 ef 的最大值，ef 是"排外终点"（第 ef 个工作日的 0 点），
    cal.date(tc) 会比真实完工日晚一天。557 天与 556 天对不上就是这么来的。

    folded（折叠汇总）任务只有 es/ef 没有日历字段，用 cal 现折算。
    """
    out = []
    for t in tasks:
        if t.get("e") is not None:
            out.append(t["e"])
        elif cal is not None:
            out.append(cal.date(max(t["ef"] - 1e-9, t["es"])))
    return max(out)


def critical_path(tasks):
    """回溯一条主关键线路（节点序列）。"""
    ids = {t["id"]: t for t in tasks}
    ends = [t for t in tasks if t["critical"]]
    if not ends:
        return []
    cur = max(ends, key=lambda t: t["ef"])
    path = [cur]
    seen = set()
    while True:
        best = None
        for pid, typ, lag in cur["preds"]:
            p = ids.get(pid)
            if not p or not p["critical"]:
                continue
            if typ == "FS" and abs(p["ef"] + lag - cur["es"]) < 1e-6:
                best = p
            elif typ == "SS" and abs(p["es"] + lag - cur["es"]) < 1e-6:
                best = p
            elif typ == "FF" and abs(p["ef"] + lag - cur["ef"]) < 1e-6:
                best = p
            elif typ == "SF" and abs(p["es"] + lag - cur["ef"]) < 1e-6:
                best = p
            if best:
                break
        if not best or best["id"] in seen:
            break
        seen.add(best["id"])
        path.append(best)
        cur = best
    return list(reversed(path))


def compress_path(path):
    """把连续的同名楼层任务折叠为「X 1-n层」，便于图下注释。"""
    out, buf = [], []
    for t in path:
        if t.get("floor"):
            base = t["name"].rsplit(" ", 1)[0]
            if buf and buf[0]["name"].rsplit(" ", 1)[0] != base:
                out.append(_fold(buf))
                buf = []
            buf.append(t)
            continue
        if buf:
            out.append(_fold(buf))
            buf = []
        out.append(t["name"])
    if buf:
        out.append(_fold(buf))
    return out


def _fold(buf):
    base = buf[0]["name"].rsplit(" ", 1)[0]
    if len(buf) == 1:
        return buf[0]["name"]
    return f"{base} {buf[0]['floor']}-{buf[-1]['floor']}层"


# ---------------------------------------------------------------- 写表
def print_setup(ws, title_row=None, paper="A3", orient="landscape", margin=0.6,
                fit_w=None, fit_h=0):
    """打印版式：纸张、方向、缩放、表头重复、页脚页码。

    v7 之前所有 Excel 表都没设过打印参数——屏幕上看着满，一按打印就散成好几页，
    表头只在第一页出现，后面几页全是没头的数据。这里统一收口：
      · 纸张与方向按表定（总计划/横道 A3 横向，日报 A4 横向）；
      · fitToWidth 按表宽自动算，不硬写 1，否则几十个月的甘特图会被压成 4 号字；
      · 表头行设 print_title_rows，跨页自动重复；
      · 页脚「第 X 页 / 共 Y 页」。
    """
    from openpyxl.worksheet.properties import PageSetupProperties
    from openpyxl.worksheet.page import PageMargins

    ws.page_setup.paperSize = {"A3": 8, "A4": 9, "A2": 66}.get(paper, 8)
    ws.page_setup.orientation = orient
    ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)

    # 表宽（字符 → 约 cm）：1 字符 ≈ 7px ≈ 0.185 cm，留 4% 余量
    total = 0.0
    for k, d in ws.column_dimensions.items():
        if d.width:
            total += d.width
    # 纸宽按纵向基准给，横向时取长边
    pw, ph = {"A3": (29.7, 42.0), "A4": (21.0, 29.7), "A2": (42.0, 59.4)}.get(paper, (21.0, 29.7))
    if orient == "landscape":
        pw, ph = ph, pw
    usable_cm = pw - 2 * margin
    need = max(1, math.ceil(total * 0.185 * 1.04 / max(usable_cm, 1)))
    ws.page_setup.fitToWidth = int(fit_w or min(need, 4))
    ws.page_setup.fitToHeight = int(fit_h)

    ws.print_options.horizontalCentered = True
    ws.page_margins = PageMargins(left=margin, right=margin, top=margin,
                                  bottom=margin + 0.2, header=0.3, footer=0.3)
    if title_row:
        row = title_row
        if isinstance(title_row, str):      # 形如 "4:5"，多行表头
            ws.print_title_rows = title_row
            row = None
        elif title_row is True:            # 自动找「序号」所在行作表头
            row = None
            # 用"包含"而不是"等于"：各表首列写法不一（序号／节点序号／任务编号／编号），
            # 精确匹配会让整张表找不到表头，跨页后每页都没表头。
            KEYS = ("序号", "任务编号", "工作名称", "工作内容", "施工段/楼层",
                    "作业面/楼层", "节点名称", "业务事项", "编号")
            for r in range(1, min(ws.max_row, 30) + 1):    # 日报的表头在人员/天气段之后，扫描放宽到 30 行
                if any(k in str(ws.cell(r, c).value or "").strip()
                       for c in range(1, 4) for k in KEYS):
                    row = r
                    break
        if row and not isinstance(title_row, str):
            ws.print_title_rows = f"{row}:{row}"
    ws.oddFooter.center.text = "第 &P 页 / 共 &N 页"
    ws.oddFooter.center.size = 8
    return ws


def style_header(ws, row, ncol, height=30):
    for c in range(1, ncol + 1):
        cell = ws.cell(row, c)
        cell.font = Font(bold=True, size=10)
        cell.fill = HEAD_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = BD
    ws.row_dimensions[row].height = height


def title_bar(ws, text, ncol, sub=""):
    ws.cell(1, 1, text).font = Font(bold=True, size=14)
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=max(ncol, 6))
    ws.cell(1, 1).alignment = Alignment(horizontal="center")
    if sub:
        ws.cell(2, 1, sub).font = Font(size=9, color="595959")
        ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=max(ncol, 6))


def gantt_header(ws, row, col0, periods, label="时间轴", width=9):
    cell = ws.cell(row, col0, label)
    cell.font = Font(bold=True, size=9)
    cell.fill = HEAD_FILL
    cell.border = BD
    cell.alignment = Alignment(horizontal="center", wrap_text=True)
    ws.column_dimensions[get_column_letter(col0)].width = max(width, 8)
    for i, p in enumerate(periods):
        c = ws.cell(row, col0 + 1 + i, p)
        c.font = Font(bold=True, size=8)
        c.fill = HEAD_FILL
        c.border = BD
        c.alignment = Alignment(horizontal="center", text_rotation=90 if len(periods) > 14 else 0)
        ws.column_dimensions[get_column_letter(col0 + 1 + i)].width = width


def paint(ws, row, col0, periods, s_idx, e_idx, level=0, crit=False, done=False):
    """画甘特条。

    颜色只表达节点级别（一级深红／二级蓝／三级浅蓝／无节点灰蓝），
    关键线路改用「★」列 + 条下中粗边框表达——两个信息各占一个视觉通道，
    不再像上一版那样都压在颜色和加粗上，最后谁也看不出来。
    """
    fill = PatternFill("solid", fgColor="A6A6A6" if done else LEVEL_BAR.get(level or 0, "4472C4"))
    bos = Side(style="medium", color="000000") if crit else THIN
    for i in range(s_idx, min(e_idx, len(periods) - 1) + 1):
        c = ws.cell(row, col0 + 1 + i)
        c.fill = fill
        c.border = Border(left=THIN, right=THIN, top=THIN, bottom=bos)


def fold_tasks(tasks):
    """把楼层级任务折叠为分部级，用于总计划与年计划（手册要求总计划到分部）。

    es 取最早、ef 取最晚、dur = ef - es；紧前关系去重合并；
    任一子任务为关键工作，则折叠后的分部标为关键（保守口径）。
    """
    groups, order = {}, []
    for t in tasks:
        base = t["id"].split("@F")[0]
        if base not in groups:
            groups[base] = []
            order.append(base)
        groups[base].append(t)

    out = []
    for base in order:
        items = groups[base]
        first = items[0]
        es = min(x["es"] for x in items)
        ef = max(x["ef"] for x in items)
        preds = []
        for x in items:
            for pid, typ, lag in x["preds"]:
                pb = pid.split("@F")[0]
                if pb == base:
                    continue
                if (pb, typ, lag) not in preds:
                    preds.append((pb, typ, lag))
        out.append(
            {
                "id": base,
                "wbs": first.get("wbs", ""),
                "name": (first["name"].rsplit(" ", 1)[0] if first.get("floor") else first["name"]),
                "cat": first["cat"],
                # 折叠行的级别＝该分部名下所有节点里最高的一级（0 表示没有节点）。
                # 不能取 first["level"]：首层那行通常不带节点，会把一级分部降成无级别。
                "level": min([x.get("level") or 0 for x in items if x.get("level")] or [0]),
                "nodes": sorted({n for x in items for n in (x.get("nodes") or [])}),
                "resp": first.get("resp", ""),
                "dur": max(ef - es, 1e-9),
                "es": es,
                "ef": ef,
                "ls": min(x["ls"] for x in items),
                "lf": max(x["lf"] for x in items),
                "tf": min(x["tf"] for x in items),
                "ff": min(x["ff"] for x in items),
                "critical": any(x["critical"] for x in items),
                "preds": preds,
                "qty": first.get("qty") if not first.get("floor") else sum(x["qty"] or 0 for x in items) or None,
                "unit": first.get("unit", ""),
                "prod": first.get("prod"),
                "prod_basis": first.get("prod_basis"),
                "crew": first.get("crew"),
                "building": first.get("building", ""),
                "floor": None,
                "_qty_days": None,
                "_qty_flag": first.get("_qty_flag", False),
            }
        )
    # 补楼层数，便于总计划表显示
    for o in out:
        o["floors"] = len(groups[o["id"]])
    # 折叠层面：子任务穿插后，两个分部的时间区间本来就重叠。
    # 若仍按 FS 表达，图上会出现"前驱未完成、后继已开工"的倒挂箭线。
    # 如实改写为 SS＋搭接时距——这才是穿插施工在网络图上的正确画法。
    by = {o["id"]: o for o in out}
    for o in out:
        fixed = []
        for pb, typ, lag in o["preds"]:
            p = by.get(pb)
            if p and typ == "FS" and p["ef"] > o["es"] + 1e-6:
                fixed.append((pb, "SS", round(o["es"] - p["es"], 2)))
            else:
                fixed.append((pb, typ, lag))
        o["preds"] = fixed
    out.sort(key=lambda x: (x["es"], x["cat"]))
    return out


def wbs_sort(tasks):
    """按 WBS 编码排序（3.2 在 3.10 之前），保证总计划按章节列示，
    与 Word / Project 导出的行序一致。"""
    def key(t):
        code = str(t.get("wbs") or "0")
        return (tuple(int(x) if x.isdigit() else 0 for x in code.split(".")), str(t.get("id", "")))
    return sorted(tasks, key=key)


def write_master(wb, cfg, tasks, cal, tc, tp, issues, cpath, nrows=None):
    ws = wb.create_sheet("总进度计划")
    # 时间轴从实际起排日开始：从中间工序起排时，画 2026-12 到 2027-10 会白出一整段空白
    # folded（折叠汇总）任务没有日历字段，用 cal 现折算
    start = min(t["s"] if t.get("s") is not None else cal.date(t["es"]) for t in tasks)
    end = finish_date(tasks, cal)
    periods = month_range(start, end)
    head = ["序号", "任务编号", "工作名称", "类别", "节点级别", "关键", "开始", "结束", "持续(天)",
            "责任人", "工程量", "劳动力"]
    width = [6, 14, 32, 9, 8, 5, 11, 11, 8, 11, 12, 7]
    for i, (h, w) in enumerate(zip(head, width), 1):
        ws.cell(3, i, h)
        ws.column_dimensions[get_column_letter(i)].width = w
    col0 = len(head) + 1
    gantt_header(ws, 3, col0, periods, "时间轴（月）", 9)
    style_header(ws, 3, col0 + len(periods))

    ws.cell(1, 1, f"{cfg.get('project', '')} 总进度计划（横道图）").font = Font(bold=True, size=14)
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=col0 + len(periods))
    ws.cell(1, 1).alignment = Alignment(horizontal="center")
    sub = (
        f"起排 {fmt(start)}｜计算工期 {(end - start).days + 1} 日历天"
        f"｜合同工期 {cfg.get('contract_days', '-')} 日历天｜竣工 {fmt(end)}"
    )
    ws.cell(2, 1, sub).font = Font(size=9, color="595959")
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=col0 + len(periods))

    r = 4
    for i, t in enumerate(wbs_sort(tasks), 1):
        s, e = cal.date(t["es"]), cal.date(t["ef"] - 1e-9)
        lv = t.get("level") or 0
        vals = [
            i, t["id"], t["name"], t["cat"], LEVEL_STYLE[lv]["txt"],
            "★" if t["critical"] else "",
            fmt(s), fmt(e), f"{t['dur']:.1f}".rstrip("0").rstrip("."), t["resp"],
            fmt_qty(t), t["crew"] or "",
        ]
        lf = level_fill(lv)
        for c, v in enumerate(vals, 1):
            cell = ws.cell(r, c, v)
            cell.border = BD
            # 加粗与字色只由节点级别决定（手册 3.4.3.1「一级节点加粗」）
            cell.font = Font(size=9, bold=LEVEL_STYLE[lv]["bold"],
                             color=("C00000" if c == 6 else LEVEL_STYLE[lv]["color"]))
            cell.alignment = Alignment(vertical="center",
                                       horizontal="center" if c in (1, 4, 5, 6, 7, 8, 9) else "left",
                                       wrap_text=(c == 3))
            if lf and c == 5:          # 只在「节点级别」格加底纹，整行铺色会糊成一片
                cell.fill = lf
        si = periods.index(month_key(s)) if month_key(s) in periods else 0
        ei = periods.index(month_key(e)) if month_key(e) in periods else len(periods) - 1
        paint(ws, r, col0, periods, si, ei, level=lv, crit=t["critical"])
        r += 1

    r += 1
    ws.cell(r, 1, "关键线路").font = Font(bold=True, color="C00000")
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=col0 - 1)
    ws.cell(r, col0, " → ".join(compress_path(cpath))).font = Font(size=9, color="C00000")
    ws.merge_cells(start_row=r, start_column=col0, end_row=r, end_column=col0 + len(periods))

    # 三级节点：总计划折叠到分部层后，三级节点（降水开始、底板垫层、拆架、机房移交）
    # 不会单独占行，但手册要求总计划"明确体现一、二、三级节点"，故在表下列全。
    three = [x for x in (nrows or []) if x["level"] == 3]
    if three:
        r += 2
        ws.cell(r, 1, "三级节点（随对应工作同步，不单列甘特行）").font = Font(bold=True, size=10, color="595959")
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=col0 - 1)
        r += 1
        for c, h in enumerate(["序号", "节点名称", "计划分类", "节点日期", "对应工作"], 1):
            cell = ws.cell(r, c, h)
            cell.font = Font(bold=True, size=9)
            cell.fill = HEAD_FILL
            cell.border = BD
        for i, x in enumerate(three, 1):
            r += 1
            for c, v in enumerate([i, x["name"], x["cat"], x["date"], x["tid"]], 1):
                cell = ws.cell(r, c, v)
                cell.border = BD
                cell.font = Font(size=9, color="595959")
                cell.alignment = Alignment(vertical="center",
                                           horizontal="center" if c in (1, 4) else "left")

    r += 2
    ws.cell(r, 1, "图例").font = Font(bold=True)
    items = [("一级节点", "C00000", "C00000", True),
             ("二级节点", "2E75B6", "1F4E79", True),
             ("三级节点", "9DC3E6", "595959", False),
             ("非节点工作", "4472C4", "000000", False)]
    for i, (txt, bar, fg, bold) in enumerate(items):
        c = ws.cell(r, 2 + i * 2, txt)
        c.fill = PatternFill("solid", fgColor=bar)
        c.font = Font(size=9, bold=bold, color="FFFFFF" if bar in ("C00000", "2E75B6") else "000000")
        c.border = BD
    note = ("★＝关键线路工作（条下加中粗边框）；节点级别依据 施工管理手册 2024 版 手册 3.4.3.2："
            "一级＝十大分部/分部招采/施工图设计/验收/合同节点，二级＝子分部/子分部分包/深化设计/前期手续及机械安拆，"
            "三级＝关键工序控制点、深化设计、机房移交等。")
    ws.cell(r + 1, 1, note).font = Font(size=8, color="808080")
    ws.merge_cells(start_row=r + 1, start_column=1, end_row=r + 1, end_column=col0 + len(periods))
    ws.freeze_panes = "D4"
    print_setup(ws, title_row=True)
    return ws


def write_year(wb, cfg, tasks, cal, year):
    ws = wb.create_sheet("年度计划")
    y0, y1 = date(year, 1, 1), date(year, 12, 31)
    sel = [t for t in tasks if cal.date(t["es"]) <= y1 and cal.date(t["ef"]) >= y0]
    head = ["序号", "任务编号", "工作名称", "类别", "节点级别", "计划开始", "计划结束", "持续(天)",
            "责任人", "年末形象进度"]
    for i, (h, w) in enumerate(zip(head, [6, 14, 34, 9, 8, 12, 12, 8, 11, 30]), 1):
        ws.cell(3, i, h)
        ws.column_dimensions[get_column_letter(i)].width = w
    style_header(ws, 3, len(head))
    ws.cell(1, 1, f"{cfg.get('project', '')} {year} 年度进度计划").font = Font(bold=True, size=14)
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(head))
    ws.cell(1, 1).alignment = Alignment(horizontal="center")
    ws.cell(2, 1, f"编制人：项目总工程师｜口径：当年分部（重要子分部）+ 年末形象进度").font = Font(size=9, color="595959")
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=len(head))

    r = 4
    for i, t in enumerate(sel, 1):
        s, e = cal.date(t["es"]), cal.date(t["ef"])
        if e < y1:
            image = "已完成"
        elif s > y0:
            image = "未开始"
        else:
            done = max(0.0, min(1.0, (cal.index_of(y1) - t["es"]) / max(t["dur"], 1e-9)))
            image = f"进行至约 {done * 100:.0f}%"
        vals = [i, t["id"], t["name"], t["cat"], LEVEL_STYLE[t.get("level") or 0]["txt"],
                fmt(s), fmt(e), f"{t['dur']:.0f}", t["resp"], image]
        lv = t.get("level") or 0
        lf = level_fill(lv)
        for c, v in enumerate(vals, 1):
            cell = ws.cell(r, c, v)
            cell.border = BD
            cell.font = level_font(lv)
            cell.alignment = Alignment(vertical="center",
                                       horizontal="center" if c in (1, 4, 5, 6, 7, 8) else "left",
                                       wrap_text=(c in (3, 10)))
            if lf:
                cell.fill = lf
        r += 1
    ws.freeze_panes = "D4"
    print_setup(ws, title_row=True)
    return ws


def write_month(wb, cfg, tasks, cal, y, m):
    ws = wb.create_sheet("月度计划")
    first = date(y, m, 1)
    last = date(y + (m == 12), (m % 12) + 1, 1) - timedelta(days=1)
    sel = [t for t in tasks if cal.date(t["es"]) <= last and cal.date(t["ef"]) >= first]
    days = [first + timedelta(days=i) for i in range((last - first).days + 1)]
    head = ["序号", "任务编号", "施工段/楼层", "工作内容", "节点级别", "计划开始", "计划结束", "持续", "工程量", "劳动力", "责任人"]
    for i, (h, w) in enumerate(zip(head, [6, 14, 18, 28, 8, 11, 11, 7, 11, 7, 10]), 1):
        ws.cell(4, i, h)
        ws.column_dimensions[get_column_letter(i)].width = w
    col0 = len(head) + 1
    gantt_header(ws, 4, col0, [d.strftime("%d") for d in days], f"{y}-{m:02d}", 3.2)
    style_header(ws, 4, col0 + len(days))

    ws.cell(1, 1, f"{cfg.get('project', '')} {y}年{m}月度进度计划").font = Font(bold=True, size=14)
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=col0 + len(days))
    ws.cell(1, 1).alignment = Alignment(horizontal="center")
    ws.cell(2, 1, "编制人：项目副经理｜口径：各施工段 + 月末形象进度 + 准备/验收计划"
                  "｜加粗深红＝一级节点、加粗深蓝＝二级节点（手册 3.4.3.1）").font = Font(size=9, color="595959")
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=col0 + len(days))
    ws.cell(3, 1, f"月末形象进度目标：{month_image(sel, cal, last)}").font = Font(size=9, bold=True, color="C00000")
    ws.merge_cells(start_row=3, start_column=1, end_row=3, end_column=col0 + len(days))

    r = 5
    for i, t in enumerate(sel, 1):
        s, e = cal.date(t["es"]), cal.date(t["ef"])
        seg = t["building"] or ""
        if t.get("floor"):
            seg = f"{seg} {t['floor']}层".strip()
        lv = t.get("level") or 0
        vals = [i, t["id"], seg or "全场", t["name"], LEVEL_STYLE[lv]["txt"], fmt(s), fmt(e),
                f"{t['dur']:.0f}", fmt_qty(t), t["crew"] or "", t["resp"]]
        lf = level_fill(lv)
        for c, v in enumerate(vals, 1):
            cell = ws.cell(r, c, v)
            cell.border = BD
            # 手册 3.4.3.1 对月计划有明文要求：一级节点加粗
            cell.font = Font(size=9, bold=LEVEL_STYLE[lv]["bold"], color=LEVEL_STYLE[lv]["color"])
            cell.alignment = Alignment(vertical="center",
                                       horizontal="center" if c in (1, 5, 6, 7, 8) else "left",
                                       wrap_text=(c == 4))
            if lf:
                cell.fill = lf
        si = max(0, (s - first).days)
        ei = min(len(days) - 1, (e - first).days)
        paint(ws, r, col0, days, si, ei, level=lv, crit=t["critical"])
        r += 1

    r += 2
    ws.cell(r, 1, "本月准备计划（人、材、机、工作面、资源）").font = Font(bold=True, size=11)
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=len(head))
    r += 1
    for h, w in zip(["序号", "准备事项", "责任方", "最晚完成"], [6, 40, 16, 14]):
        pass
    # 小表借用主表列宽：事项跨 B:D、责任方跨 E:F、最晚完成跨 G:H，
    # 否则挤在 14 字符宽的任务编号列里，两三个字就换行。
    spans = [(1, 1), (2, 4), (5, 6), (7, 8)]
    for (c1, c2), h in zip(spans, ["序号", "准备事项", "责任方", "最晚完成"]):
        cell = ws.cell(r, c1, h)
        cell.font = Font(bold=True, size=9)
        cell.fill = HEAD_FILL
        cell.border = BD
        if c2 > c1:
            ws.merge_cells(start_row=r, start_column=c1, end_row=r, end_column=c2)
            for cc in range(c1 + 1, c2 + 1):
                ws.cell(r, cc).border = BD
                ws.cell(r, cc).fill = HEAD_FILL
    prep = [
        ("本月劳动力进场及班组交接", "项目副经理", fmt(first)),
        ("主要材料/设备到场（按本月工程量）", "物资主管", fmt(first + timedelta(days=7))),
        ("机械设备进场及验收", "项目副经理", fmt(first + timedelta(days=5))),
        ("上月滞后工序纠偏措施落实", "责任工程师", fmt(first + timedelta(days=3))),
        ("本月验收节点资料准备", "项目总工程师", fmt(first + timedelta(days=10))),
    ]
    for i, (a, b, c) in enumerate(prep, 1):
        r += 1
        for (c1, c2), v in zip(spans, [i, a, b, c]):
            cell = ws.cell(r, c1, v)
            cell.font = Font(size=9)
            cell.alignment = Alignment(vertical="center", wrap_text=(c1 == 2))
            for cc in range(c1, c2 + 1):
                ws.cell(r, cc).border = BD
            if c2 > c1:
                ws.merge_cells(start_row=r, start_column=c1, end_row=r, end_column=c2)

    r += 2
    ws.cell(r, 1, "本月验收计划").font = Font(bold=True, size=11)
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=len(head))
    r += 1
    for (c1, c2), h in zip(spans, ["序号", "验收节点", "计划日期", "责任人"]):
        cell = ws.cell(r, c1, h)
        cell.font = Font(bold=True, size=9)
        cell.fill = HEAD_FILL
        cell.border = BD
        if c2 > c1:
            ws.merge_cells(start_row=r, start_column=c1, end_row=r, end_column=c2)
            for cc in range(c1 + 1, c2 + 1):
                ws.cell(r, cc).border = BD
                ws.cell(r, cc).fill = HEAD_FILL
    vs = [t for t in tasks if t["cat"] == "验收" and cal.date(t["es"]) <= last and cal.date(t["ef"]) >= first]
    for i, t in enumerate(vs, 1):
        r += 1
        for (c1, c2), v in zip(spans, [i, t["name"], fmt(cal.date(t["es"])), t["resp"]]):
            cell = ws.cell(r, c1, v)
            cell.font = Font(size=9)
            cell.alignment = Alignment(vertical="center", wrap_text=(c1 == 2))
            for cc in range(c1, c2 + 1):
                ws.cell(r, cc).border = BD
            if c2 > c1:
                ws.merge_cells(start_row=r, start_column=c1, end_row=r, end_column=c2)
    if not vs:
        r += 1
        ws.cell(r, 1, "本月无验收节点")
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=8)
        ws.cell(r, 1).font = Font(size=9, color="808080")
    ws.freeze_panes = "E5"
    print_setup(ws, title_row=True)
    return ws


def month_image(sel, cal, last):
    items = []
    for t in sel:
        e = cal.date(t["ef"])
        if e <= last:
            items.append(f"{t['name']}完成")
    if not items:
        items = [f"{t['name']}进行中" for t in sel[:3]]
    return "；".join(items[:4]) if items else "本月无计划任务"


def write_week(wb, cfg, tasks, cal, asof):
    ws = wb.create_sheet("周计划")
    wd = asof.weekday()
    monday = asof - timedelta(days=wd)
    days = [monday + timedelta(days=i) for i in range(7)]
    sel = [t for t in tasks if cal.date(t["es"]) <= days[-1] and cal.date(t["ef"]) >= days[0]]
    sel.sort(key=lambda t: (t["es"], t["level"] or 9))
    head = ["序号", "任务编号", "施工段/楼层", "分项工程（至检验批）", "开始", "结束", "工程量", "人数", "责任人"]
    for i, (h, w) in enumerate(zip(head, [6, 14, 16, 28, 11, 11, 9, 6, 10]), 1):
        ws.cell(4, i, h)
        ws.column_dimensions[get_column_letter(i)].width = w
    col0 = len(head) + 1
    wk = [f"{d.strftime('%m-%d')}\n{'一二三四五六日'[d.weekday()]}" for d in days]
    gantt_header(ws, 4, col0, wk, "本周", 6)
    style_header(ws, 4, col0 + 7, 40)

    ws.cell(1, 1, f"{cfg.get('project', '')} 第{week_no(monday)}周进度计划（{fmt(monday)}~{fmt(days[-1])}）").font = Font(bold=True, size=14)
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=col0 + 7)
    ws.cell(1, 1).alignment = Alignment(horizontal="center")
    ws.cell(2, 1, "编制人：责任工程师｜执行：专业工程师｜口径：各楼层分项，编制到检验批").font = Font(size=9, color="595959")
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=col0 + 7)
    ws.cell(3, 1, f"周末形象进度目标：{month_image(sel, cal, days[-1])}").font = Font(size=9, bold=True, color="C00000")
    ws.merge_cells(start_row=3, start_column=1, end_row=3, end_column=col0 + 7)

    r = 5
    for i, t in enumerate(sel, 1):
        s, e = cal.date(t["es"]), cal.date(t["ef"])
        seg = t["building"] or ""
        if t.get("floor"):
            seg = f"{seg} {t['floor']}层".strip()
        lv = t.get("level") or 0
        vals = [i, t["id"], seg or "全场", t["name"], fmt(s), fmt(e),
                fmt_qty(t), t["crew"] or "", t["resp"]]
        lf = level_fill(lv)
        for c, v in enumerate(vals, 1):
            cell = ws.cell(r, c, v)
            cell.border = BD
            cell.font = Font(size=9, bold=LEVEL_STYLE[lv]["bold"], color=LEVEL_STYLE[lv]["color"])
            if lf:
                cell.fill = lf
        for k, d in enumerate(days):
            c = ws.cell(r, col0 + 1 + k)
            c.border = BD
            if s <= d <= e:
                c.fill = CRIT_FILL if t["critical"] else BAR_FILL
        r += 1
    ws.freeze_panes = "E5"
    print_setup(ws, title_row=True)
    return ws


def week_no(d):
    return d.isocalendar()[1]


def write_day(wb, cfg, tasks, cal, asof):
    ws = wb.create_sheet("日报")
    sel = [t for t in tasks if cal.date(t["es"]) <= asof <= cal.date(t["ef"])]
    sel.sort(key=lambda t: (t["building"], t.get("floor") or 0))

    ws.cell(1, 1, f"{cfg.get('project', '')} 项目每日情况报告").font = Font(bold=True, size=14)
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=10)
    ws.cell(1, 1).alignment = Alignment(horizontal="center")
    ws.cell(2, 1, "表格编号 F30204").font = Font(size=9)
    ws.cell(2, 6, f"日期：{fmt(asof)}　星期{'一二三四五六日'[asof.weekday()]}").font = Font(size=9)
    ws.merge_cells(start_row=2, start_column=6, end_row=2, end_column=10)

    r = 3
    info = [("天气", "□非常晴朗 □晴朗 □多云 □雨 □雪 □冰冻"), ("温度", "□≤0℃ □0~10℃ □10~21℃ □21~30℃ □≥30℃"),
            ("风力", "□静风 □中等 □大风 □台风"), ("湿度", "□干燥 □中等 □湿润")]
    for k, v in info:
        ws.cell(r, 1, k).font = Font(bold=True, size=9)
        ws.cell(r, 2, v).font = Font(size=9)
        ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=10)
        r += 1

    r += 1
    ws.cell(r, 1, "一、现场人员情况").font = Font(bold=True, size=10)
    r += 1
    for c, h in enumerate(["单位名称", "管理人员(日/夜)", "作业工人(日/夜)", "主要工作内容"], 1):
        cell = ws.cell(r, c, h)
        cell.font = Font(bold=True, size=9)
        cell.fill = HEAD_FILL
        cell.border = BD
    ws.merge_cells(start_row=r, start_column=4, end_row=r, end_column=10)
    for _ in range(6):
        r += 1
        for c in range(1, 11):
            ws.cell(r, c).border = BD

    r += 2
    ws.cell(r, 1, "二、进度完成情况（当日作业面）").font = Font(bold=True, size=10)
    r += 1
    for c, h in enumerate(["序号", "任务编号", "作业面/楼层", "施工内容", "计划完成",
                           "计划人数", "实际人数", "完成情况", "滞后天数", "制约因素"], 1):
        cell = ws.cell(r, c, h)
        cell.font = Font(bold=True, size=9)
        cell.fill = HEAD_FILL
        cell.border = BD
    for i, t in enumerate(sel, 1):
        r += 1
        seg = ((t["building"] or "") + (f" {t['floor']}层" if t.get("floor") else "")).strip() or "全场"
        vals = [i, t["id"], seg, t["name"], fmt(cal.date(t["ef"])),
                t["crew"] or "", "", "□完成 □部分完成 □未完成", "", ""]
        for c, v in enumerate(vals, 1):
            cell = ws.cell(r, c, v)
            cell.border = BD
            cell.font = Font(size=9)
            cell.alignment = Alignment(vertical="center", wrap_text=(c in (3, 4)))

    r += 2
    ws.cell(r, 1, "三、主要物资（设备）进场情况").font = Font(bold=True, size=10)
    r += 1
    for c, h in enumerate(["物资名称", "规格", "数量", "检验情况", "试验情况", "备注"], 1):
        cell = ws.cell(r, c, h)
        cell.font = Font(bold=True, size=9)
        cell.fill = HEAD_FILL
        cell.border = BD
    for _ in range(4):
        r += 1
        for c in range(1, 7):
            ws.cell(r, c).border = BD

    r += 2
    for h in ["四、机械与人员出勤汇总", "五、业主监理指令", "六、安全管理情况", "七、技术质量管理情况", "八、关键问题来往文件", "九、本日重大事项"]:
        ws.cell(r, 1, h).font = Font(bold=True, size=10)
        r += 1
        ws.cell(r, 1, "（另附页）").font = Font(size=9, color="808080")
        r += 1
    for w, col in zip([14, 15, 13, 26, 8, 8, 12, 7, 15, 22], "ABCDEFGHIJ"):
        ws.column_dimensions[col].width = w
    print_setup(ws, title_row=True, paper="A4", orient="landscape")
    return ws


def write_milestone(wb, cfg, nrows):
    """里程碑节点计划（F30218）：只列一、二级节点，按手册 3.4.3.2 定级。"""
    ws = wb.create_sheet("里程碑节点")
    head = ["序号", "节点类别", "节点级别", "节点名称", "所属楼栋", "计划完成", "责任岗位", "备注"]
    for i, (h, w) in enumerate(zip(head, [6, 10, 9, 44, 10, 12, 11, 20]), 1):
        ws.cell(3, i, h)
        ws.column_dimensions[get_column_letter(i)].width = w
    style_header(ws, 3, len(head))
    ws.cell(1, 1, f"{cfg.get('project', '')} 里程碑节点计划（F30218）").font = Font(bold=True, size=14)
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(head))
    ws.cell(1, 1).alignment = Alignment(horizontal="center")
    ws.cell(2, 1, "定级依据 施工管理手册 2024 版 手册 3.4.3.2；节点日期与总进度计划同源，改计划即改节点").font = Font(size=9, color="595959")
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=len(head))

    nodes = [x for x in nrows if x["level"] in (1, 2)]
    r = 4
    for i, x in enumerate(nodes, 1):
        lv = x["level"]
        vals = [i, x["cat"], LEVEL_STYLE[lv]["txt"], x["name"], x["building"] or "全场",
                x["date"] or "【待补充】", x["resp"], "关键线路" if x["critical"] else ""]
        lf = level_fill(lv)
        for c, v in enumerate(vals, 1):
            cell = ws.cell(r, c, v)
            cell.border = BD
            cell.font = level_font(lv)
            cell.alignment = Alignment(horizontal="center" if c in (1, 2, 3, 5, 6) else "left",
                                       vertical="center", wrap_text=(c == 4))
            if lf:
                cell.fill = lf
        r += 1
    r += 1
    ws.cell(r, 1, "注：公司控节点为项目开工、桩基完成、土方完成、底板完成、地下室封顶、主体结构封顶、"
                  "二次结构完成、机电完成、精装完成、竣工验收共 10 类，须逐项核对（本表应全部可对应）。").font = Font(size=9, color="808080")
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=len(head))
    print_setup(ws, title_row=True)
    return ws


def write_levels(wb, cfg, nrows):
    """工期计划分解表（F30111）：按五类 + 移交分组，逐节点标级别。"""
    ws = wb.create_sheet("节点分级")
    head = ["序号", "计划分类（五类）", "节点名称", "一级", "二级", "三级", "节点日期", "对应任务编号"]
    for i, (h, w) in enumerate(zip(head, [6, 14, 40, 6, 6, 6, 12, 15]), 1):
        ws.cell(3, i, h)
        ws.column_dimensions[get_column_letter(i)].width = w
    style_header(ws, 3, len(head))
    ws.cell(1, 1, f"{cfg.get('project', '')} 工期计划分解表（F30111）").font = Font(bold=True, size=14)
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(head))
    ws.cell(1, 1).alignment = Alignment(horizontal="center")

    r, idx = 4, 1
    for cat in CATS:
        group = [x for x in nrows if x["cat"] == cat]
        if not group:
            vals = ["⚠", cat, "【缺类】本类节点缺失，总计划不合格", "", "", "", "", ""]
            for c, v in enumerate(vals, 1):
                cell = ws.cell(r, c, v)
                cell.border = BD
                cell.fill = WARN_FILL
                cell.font = Font(size=9)
            r += 1
            continue
        for x in group:
            lv = x["level"]
            vals = [idx, cat, x["name"],
                    "●" if lv == 1 else "", "●" if lv == 2 else "", "●" if lv == 3 else "",
                    x["date"] or "【待补充】", x["tid"]]
            lf = level_fill(lv)
            for c, v in enumerate(vals, 1):
                cell = ws.cell(r, c, v)
                cell.border = BD
                cell.font = level_font(lv)
                cell.alignment = Alignment(horizontal="center" if c in (1, 4, 5, 6, 7, 8) else "left",
                                           vertical="center", wrap_text=(c == 3))
                if lf:
                    cell.fill = lf
            r += 1
            idx += 1
    r += 1
    ws.cell(r, 1, "注：级别依据 3.4.3.2——一级＝十大分部/分部招采/施工图设计/验收/合同节点；"
                  "二级＝子分部/子分部分包与大型设备招采/深化设计及图审/前期手续、方案论证、样板确认、机械安拆；"
                  "三级＝关键工序控制点、深化设计类、机房与人防门等一二类以外节点。").font = Font(size=8, color="808080")
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=len(head))
    print_setup(ws, title_row=True)
    return ws


def write_check(wb, cfg, tasks, cal, tc, tp, issues, cpath):
    ws = wb.create_sheet("校核")
    ws.column_dimensions["A"].width = 100
    ws.cell(1, 1, "计划校核与缺口").font = Font(bold=True, size=13)
    # 口径：合同工期是日历天，CPM 的 tc 是工作日偏移。这里统一换成日历天再摆出来，
    # 否则"计算工期 497 天 / 合同工期 540 天"看着满足，实际是 557 日历天。
    start = min(t["s"] for t in tasks)
    end = finish_date(tasks, cal)
    span = (end - start).days + 1
    cd = cfg.get("contract_days")
    deadline = cal.date(0) + timedelta(days=int(cd) - 1) if cd else None
    left = (deadline - end).days if deadline else None
    lines = [
        ("项目", cfg.get("project", "")),
        ("起排日期" if start != cal.date(0) else "开工日期", fmt(start)),
        ("计算工期", f"{span} 日历天（至 {fmt(end)}）"),
        ("合同工期", f"{cd} 日历天（合同竣工 {fmt(deadline)}）" if cd else "【未提供】"),
        ("工期偏差", (f"余 {left} 天" if left >= 0 else f"超 {-left} 天") if cd
                     else "无法比对（未提供合同工期）"),
        ("关键线路", " → ".join(compress_path(cpath)) or "未识别"),
        ("任务数", len(tasks)),
    ]
    r = 3
    for k, v in lines:
        ws.cell(r, 1, k).font = Font(bold=True, size=10)
        ws.cell(r, 2, v).font = Font(size=10)
        r += 1

    r += 1
    miss_cat = [c for c in CATS if not any(t["cat"] == c for t in tasks)]
    ws.cell(r, 1, "① 五类节点完整性").font = Font(bold=True, size=11)
    r += 1
    ws.cell(r, 1, "缺类：" + ("、".join(miss_cat) if miss_cat else "无，五类节点齐全")).font = Font(
        size=10, color="C00000" if miss_cat else "006100")

    r += 2
    ws.cell(r, 1, f"② 计算问题（{len(issues)} 条）").font = Font(bold=True, size=11)
    r += 1
    if issues:
        for msg in issues:
            ws.cell(r, 1, msg).font = Font(size=9, color="C00000")
            r += 1
    else:
        ws.cell(r, 1, "无超期、无逻辑断裂、无负时差。").font = Font(size=9, color="006100")
        r += 1

    r += 1
    ws.cell(r, 1, "③ 工程量校验（与基准工期偏差 >30% 的分项）").font = Font(bold=True, size=11)
    r += 1
    flagged = [t for t in tasks if t.get("_qty_flag")]
    if flagged:
        for t in flagged:
            d = t["_qty_days"]
            tag = "计划偏保守，可压缩" if d < t["dur"] else "资源可能不足，需加人或加面"
            ws.cell(r, 1, f"{t['name']}：按量与工效需 {d:.0f} 天，计划 {t['dur']:.0f} 天（{tag}）").font = Font(size=9, color="ED7D31")
            r += 1
    else:
        ws.cell(r, 1, "无（或未提供工程量）").font = Font(size=9, color="006100")
        r += 1

    r += 1
    ws.cell(r, 1, "④ 交付前必检").font = Font(bold=True, size=11)
    checks = [
        "总进度计划已含设计/招采/施工准备/实体/验收五类节点及移交节点",
        "已编制到分部（重要子分部），室外编制到子单位工程",
        "已明确关键线路（见「总进度计划」页）",
        "一二三级节点已标注（见「节点分级」页）",
        "横道图与网络图由同一任务表生成，日期一致",
        "年计划含年末形象进度、月计划含月末形象进度、周计划编制到检验批",
        "无工序结束晚于要求竣工日；若有，已单列超期清单与补救",
        "劳动力按施工段/楼层配置，未出现整栋一个数",
        "制约因素无进度描述，均有最晚解决时间",
    ]
    for i, c in enumerate(checks, 1):
        r += 1
        ws.cell(r, 1, f"{i}. □ {c}").font = Font(size=9)
    print_setup(ws, title_row=True, paper="A4", orient="landscape")
    return ws


def dump_plan_json(tasks, cfg, path):
    """把算好的计划写成 plan.json。

    为什么要这一步：gantt_excel / fill_gantt / progress_front / resource_plan /
    aon_diagram 都要 plan.json，而引擎原先只出 .xlsx，用户拿不到中间件，
    只能靠 import_plan 把自家 Excel 再读回来——那条路会丢任务和紧前关系。
    这里直接吐结构化结果，任务、日期、逻辑关系都不经过 Excel。
    """
    out = []
    for t in tasks:
        s, e = t.get("s"), t.get("e")
        if not s or not e:
            continue
        out.append({
            "id": str(t.get("id")),
            "name": t.get("name"),
            "start": s.isoformat() if hasattr(s, "isoformat") else str(s),
            "end": e.isoformat() if hasattr(e, "isoformat") else str(e),
            "dur": t.get("dur"),
            "pred": [[p[0], p[1] if len(p) > 1 else "FS", p[2] if len(p) > 2 else 0]
                     for p in (t.get("preds") or [])],
            "wbs": t.get("wbs"),
            "level": t.get("level"),
            "cat": t.get("cat"),
            "building": t.get("building"),
            "floor": t.get("floor"),
            "resp": t.get("resp"),
            "qty": t.get("qty"),
            "unit": t.get("unit") or "",
            "crew": t.get("crew"),
            "prod": t.get("prod"),
            "critical": bool(t.get("critical")),
            "tf": t.get("tf"),
        })
    doc = {
        "meta": {
            "source": "plan_engine",
            "project": cfg.get("project"),
            "start_date": (cfg.get("start_date") or "")[:10],
            "contract_days": cfg.get("contract_days"),
            "task_count": len(out),
        },
        "tasks": out,
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    return len(out)


def main():
    ap = argparse.ArgumentParser(description="工期计划引擎：生成总/年/月/周四级计划＋日报")
    ap.add_argument("config", help="项目配置 JSON")
    ap.add_argument("-o", "--output", default="工期计划.xlsx",
                    help="输出路径；以 .json 结尾时只出 plan.json（供横道图/网络图/前锋线用）")
    ap.add_argument("--json", dest="json_out", default=None,
                    help="另存一份 plan.json（可与 -o 的 Excel 同时出）")
    ap.add_argument("--template", default=None,
                    help="WBS 骨架路径，默认 assets/wbs-template-residential.json。"
                         "可指向任意自编骨架（道路、管网、装修、专项工程），字段见 "
                         "references/自定义骨架与任意输入.md")
    ap.add_argument("--nodes", default=None,
                    help="三级节点清单 json，默认 assets/nodes-residential.json。"
                         "自带骨架时可指向自己的节点清单；不给且骨架非住宅时不套节点")
    ap.add_argument("--asof", default=None, help="计划编制时点 YYYY-MM-DD，默认开工日")
    ap.add_argument("--from", dest="from_key", default=None,
                    help="从中间任意一道工序起排：模板id(E05)/实例id(E05_1)/名称关键词(二次结构)。"
                         "该工序之前的全部工作剔除，剩余工作不早于 --from-date")
    ap.add_argument("--from-date", default=None,
                    help="起排日期 YYYY-MM-DD，默认取配置 start_date")
    ap.add_argument("--exclude", default=None,
                    help="排除工作（逗号分隔）：实例id/模板id/名称关键词，"
                         "如 --exclude V01,V02 或 --exclude 地基与基础分部验收")
    ap.add_argument("--level", default="all", choices=["all", "master", "year", "month", "week", "day"])
    args = ap.parse_args()

    with open(args.config, encoding="utf-8") as f:
        cfg = json.load(f)
    cfg.setdefault("_cfg_dir", os.path.dirname(os.path.abspath(args.config)))
    tpl_path = resolve_template(cfg, args.template)
    is_res_tpl = os.path.abspath(tpl_path) == os.path.abspath(DEFAULT_TPL)
    ex = [x.strip() for x in (args.exclude or "").split(",") if x.strip()] or None
    tasks, cal, tc, tp, issues, nrows = prepare(
        cfg, tpl_path, node_path=args.nodes, from_key=args.from_key,
        from_date=args.from_date, exclude=ex)
    req = float(cfg["contract_days"]) if cfg.get("contract_days") else None
    cpath = critical_path(tasks)
    start = min(t["s"] for t in tasks)          # 从中间起排时起点晚于配置开工日
    finish = finish_date(tasks, cal)
    span = (finish - start).days + 1
    asof = parse_date(args.asof) if args.asof else start

    wb = Workbook()
    wb.remove(wb.active)
    folded = fold_tasks(tasks)
    if args.level in ("all", "master"):
        write_master(wb, cfg, folded, cal, tc, tp, issues, cpath, nrows)
        if nrows:
            write_milestone(wb, cfg, nrows)
            write_levels(wb, cfg, nrows)
            import nodes as _N
            _N.write_sheet(wb, cfg, nrows, args.asof)
    if args.level in ("all", "year"):
        write_year(wb, cfg, folded, cal, asof.year)
    if args.level in ("all", "month"):
        write_month(wb, cfg, tasks, cal, asof.year, asof.month)
    if args.level in ("all", "week"):
        write_week(wb, cfg, tasks, cal, asof)
    if args.level in ("all", "day"):
        write_day(wb, cfg, tasks, cal, asof)
    if args.level in ("all", "master"):
        write_check(wb, cfg, tasks, cal, tc, tp, issues, cpath)

    want_json = str(args.output).lower().endswith(".json")
    if not want_json:
        wb.save(args.output)
        print(f"已生成 {args.output}")
    if want_json or args.json_out:
        jp = args.output if want_json else args.json_out
        cnt = dump_plan_json(tasks, cfg, jp)
        print(f"已生成 {jp}（{cnt} 项任务，可直接喂 gantt_excel / progress_front / resource_plan / aon_diagram）")
    print(f"{'起排' if args.from_key else '开工'} {start}｜"
          f"{'自起点工期' if args.from_key else '计算工期'} {span} 天｜"
          f"竣工 {finish}｜任务 {len(tasks)} 项")
    import nodes as _N
    if nrows:
        print("三级节点：" + _N.summary(nrows))
    # 业态提示只在用住宅骨架时才有意义：它的意思是"你选了医院但排的是住宅工序"。
    # 自带骨架（--template 指向自己的文件）时工序本来就是用户给的，
    # 再提示"仍是住宅模板"就是错的。
    biz = str(cfg.get("type") or "住宅").strip()
    if is_res_tpl and biz not in ("住宅", "居住", "residential", ""):
        print(f"⚠ 业态 type={biz}：本次用的是住宅骨架（土方→基础→主体→装饰→机电→验收），"
              f"业态专属工序未生成。")
        print(f"    两条路：① --template 指向你的业态骨架；② 参考节点清单核对缺项：")
        print(f"    python3 scripts/modules.py --biz {biz} -o 输出目录 --format xlsx")
        print(f"    改法见 references/业态适配.md、references/自定义骨架与任意输入.md")
    if req:
        # 按竣工日比，不按工期相减：从中间起排时"自起点 236 天"和"合同 570 天"
        # 起点不同，相减没有意义，还会永远判满足。
        deadline = cal.date(0) + timedelta(days=int(req) - 1)
        left = (deadline - finish).days
        print(f"合同竣工 {deadline}（{req:.0f} 日历天，自 {cal.date(0)}），"
              + (f"✓ 计划竣工 {finish}，余 {left} 天" if left >= 0
                 else f"✗ 计划竣工 {finish}，超 {-left} 天"))
    if issues:
        print(f"⚠ {len(issues)} 条问题：")
        for m in issues[:8]:
            print("  -", m)
    else:
        print("✓ 无超期、无逻辑断裂")
    print("关键线路：" + " → ".join(compress_path(cpath)))


if __name__ == "__main__":
    import cli
    import sys
    sys.exit(cli.run(main))
