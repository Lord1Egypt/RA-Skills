#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""小企业投资保本测算引擎（量本利 / CVP 模型）。

用法：
  python breakeven.py --json '{"equipment_investment": 300000, ...}'
  python breakeven.py --input params.json [--output report.md] [--json-out result.json]
  python breakeven.py --csv input-template.csv [--format html --output report.html]
  python breakeven.py --input params.json --format both --output report
  python breakeven.py --demo

输入金额支持纯数字、千分位逗号及「万/万元」后缀，例如 120万、1,200,000。
比率支持 25、25%、0.25 三种写法，统一折算为小数。
办公费与车辆交通外勤费用率默认营收 1.5%；物流运费率填 0 表示无此项，
留空或填「无法估计」时默认营收 3%。
品牌分成/销售提成率、年固定加盟费默认 0；年工作日数支持 1~366 天（全年营业门店可填 360/365）。
铺底流动资金可留空，脚本自动按「最低要求（稳健口径）」测算并标注来源。
"""

import argparse
import csv
import html
import json
import sys
from datetime import datetime
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# ---------------------------------------------------------------------------
# 字段定义与默认值
# ---------------------------------------------------------------------------

FIELD_LABELS = {
    "project_name": "项目名称",
    "equipment_investment": "设备投资金额",
    "depreciation_years": "设备预计折旧年限",
    "renovation_investment": "装修投资金额",
    "lease_years": "店铺/厂房租期",
    "working_capital": "铺底流动资金",
    "working_capital_source": "铺底流动资金来源",
    "monthly_rent": "月房租金额",
    "annual_fixed_utility": "年固定水电开支",
    "annual_fixed_franchise_fee": "年固定加盟/品牌管理费",
    "labor_cost_per_person": "人均用工成本",
    "labor_cost_period": "人均用工成本口径（月/年）",
    "avg_employees": "年均用工人数",
    "forecast_annual_sales": "预测年销售收入",
    "sales_basis": "预测收入口径（不含税/含税）",
    "vat_output_rate": "适用增值税销项税率",
    "gross_margin": "毛利率（单渠道或默认）",
    "channels": "销售渠道结构（JSON 或 占比/毛利率 列表）",
    "channel_names": "渠道名称列表",
    "channel_shares": "各渠道销售占比列表",
    "channel_margins": "各渠道毛利率列表",
    "channel_extra_rates": "各渠道额外变动费用率列表",
    "weighted_gross_margin": "加权毛利率",
    "channel_extra_rate": "渠道额外变动费用率合计",
    "vat_burden_rate": "增值税负率",
    "vat_burden_source": "增值税负率来源",
    "office_vehicle_rate": "办公费与车辆交通外勤费用率",
    "office_rate_source": "办公及车辆费用率来源",
    "royalty_rate": "品牌分成/销售提成率",
    "logistics_freight_rate": "物流运费率",
    "logistics_rate_source": "物流运费率来源",
    "income_tax_rate": "企业所得税率",
    "surtax_location": "城建税适用地区",
    "workdays_per_year": "年营业/工作日数",
    "target_profit": "目标年净利润（扩展测算）",
}

DEFAULTS = {
    "project_name": "投资项目",
    "labor_cost_period": "月",
    "sales_basis": "不含税",
    "vat_output_rate": 0.13,
    "vat_burden_source": "企业填报",
    "office_vehicle_rate": 0.015,
    "office_rate_source": "默认1.5%",
    "annual_fixed_franchise_fee": 0.0,
    "royalty_rate": 0.0,
    "logistics_rate_source": "企业填报",
    "surtax_location": "市区",
    "workdays_per_year": 250,
    "target_profit": 0.0,
}

# 城建税税率 + 教育费附加3% + 地方教育附加2%
CITY_SURTAX_RATES = {"市区": 0.12, "县城/镇": 0.10, "其他": 0.06}

# 财政部 税务总局公告2023年第12号：小型微利企业「六税两费」减半征收（至2027-12-31）
SMALL_MICRO_SURTAX_FACTOR = 0.5


# ---------------------------------------------------------------------------
# 解析工具
# ---------------------------------------------------------------------------

def parse_money(value, field="金额"):
    """解析金额，支持 120万 / 1,200,000 / 1200000。"""
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip().replace(",", "").replace("，", "").replace(" ", "")
    multiplier = 1.0
    if text.endswith("万元") or text.endswith("万"):
        multiplier = 10000.0
        text = text.rstrip("万元").rstrip("万")
    elif text.endswith("元"):
        text = text[:-1]
    try:
        return float(text) * multiplier
    except ValueError:
        raise ValueError(f"{field} 无法解析为金额：{value!r}")


def parse_rate(value, field="比率"):
    """解析比率：'25%' -> 0.25；25 -> 0.25；0.25 -> 0.25。"""
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        raise ValueError(f"{field} 不能是布尔值")
    if isinstance(value, (int, float)):
        number = float(value)
        return number / 100.0 if number > 1.0 else number
    text = str(value).strip().replace(" ", "")
    is_percent = text.endswith("%") or text.endswith("％")
    if is_percent:
        text = text.rstrip("%％")
    try:
        number = float(text)
    except ValueError:
        raise ValueError(f"{field} 无法解析为比率：{value!r}")
    return number / 100.0 if is_percent else (number / 100.0 if number > 1.0 else number)


def parse_number(value, field="数值"):
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    text = str(value).strip().replace(",", "").replace("，", "")
    try:
        return float(text)
    except ValueError:
        raise ValueError(f"{field} 无法解析为数值：{value!r}")


def _split_list(value):
    """将「70/10/20」「40%,20%,20%」或数组拆分为字符串列表。"""
    if value is None or value == "":
        return []
    if isinstance(value, (list, tuple)):
        return [str(x).strip() for x in value if str(x).strip()]
    text = str(value).strip()
    for sep in ("/", "，", ",", "|", ";", "；"):
        if sep in text:
            return [x.strip() for x in text.split(sep) if x.strip()]
    return [text]


def parse_channels(raw, default_margin):
    """解析多渠道结构；无渠道输入时返回 None，保持单渠道完全兼容。"""
    ch_raw = raw.get("channels")
    if ch_raw is not None and str(ch_raw).strip() not in ("", "无", "单渠道"):
        if isinstance(ch_raw, str):
            try:
                parsed = json.loads(ch_raw)
            except ValueError as exc:
                raise ValueError(f"channels 无法解析为 JSON：{ch_raw!r}") from exc
        else:
            parsed = ch_raw
        if not isinstance(parsed, list) or not parsed:
            raise ValueError("channels 须为非空数组")
        channels = []
        for idx, item in enumerate(parsed, 1):
            if not isinstance(item, dict):
                raise ValueError(f"channels 第 {idx} 项须为对象")
            name = str(item.get("name") or f"渠道{idx}")
            share = parse_rate(item.get("share"), f"{name}销售占比")
            margin = parse_rate(item.get("gross_margin", default_margin), f"{name}毛利率")
            extra = parse_rate(item.get("extra_variable_rate", 0), f"{name}额外变动费用率")
            channels.append({"name": name, "share": share, "gross_margin": margin,
                             "extra_variable_rate": extra or 0.0})
    elif raw.get("channel_shares") not in (None, ""):
        shares = _split_list(raw["channel_shares"])
        margins = _split_list(raw.get("channel_margins") or "")
        names = _split_list(raw.get("channel_names") or "")
        extras = _split_list(raw.get("channel_extra_rates") or "")
        if not margins or len(margins) != len(shares):
            raise ValueError("channel_margins 与 channel_shares 项数须一致")
        if names and len(names) != len(shares):
            raise ValueError("channel_names 与 channel_shares 项数须一致")
        if extras and len(extras) != len(shares):
            raise ValueError("channel_extra_rates 与 channel_shares 项数须一致")
        channels = []
        for idx, sh in enumerate(shares):
            name = names[idx] if names else f"渠道{idx + 1}"
            share = parse_rate(sh, f"{name}销售占比")
            margin = parse_rate(margins[idx], f"{name}毛利率")
            extra = parse_rate(extras[idx], f"{name}额外变动费用率") if extras else 0.0
            channels.append({"name": name, "share": share, "gross_margin": margin,
                             "extra_variable_rate": extra or 0.0})
    else:
        return None

    total_share = sum(c["share"] for c in channels)
    if abs(total_share - 1.0) > 0.005:
        raise ValueError(f"各渠道销售占比合计须为 100%，当前为 {fmt_pct(total_share)}")
    for c in channels:
        if not (0 <= c["share"] <= 1) or not (0 < c["gross_margin"] < 1) or not (0 <= c["extra_variable_rate"] <= 0.5):
            raise ValueError(f"渠道「{c['name']}」参数超出范围：占比 0~100%、毛利率 0~100%、额外变动费用率 0%~50%")
    return channels


def load_csv(path):
    """读取 assets/input-template.csv 风格的两列表格：字段,填写值。"""
    result = {}
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            key = (row.get("字段") or row.get("key") or "").strip()
            val = (row.get("填写值") or row.get("value") or "").strip()
            if key and val != "":
                result[key] = val
    return result


def fmt_money(value):
    return f"{value:,.2f}"


def fmt_wan(value):
    return f"{value / 10000:,.2f} 万元"


def fmt_pct(value):
    return f"{value * 100:.2f}%"


# ---------------------------------------------------------------------------
# 核心测算
# ---------------------------------------------------------------------------

def normalize_inputs(raw):
    """校验并标准化全部输入。"""
    data = dict(DEFAULTS)
    data.update({k: v for k, v in raw.items() if v is not None and v != ""})

    required = [
        "equipment_investment", "depreciation_years", "renovation_investment",
        "lease_years", "monthly_rent", "annual_fixed_utility",
        "labor_cost_per_person", "avg_employees", "forecast_annual_sales",
        "gross_margin",
    ]
    missing = [FIELD_LABELS.get(k, k) for k in required if k not in data]
    if missing:
        raise ValueError("缺少必填信息：" + "、".join(missing))

    # 铺底流动资金改为可选：留空时按最低要求自动测算并标注来源
    wc_raw = raw.get("working_capital")
    auto_wc = wc_raw is None or str(wc_raw).strip() == ""
    data["is_auto_working_capital"] = auto_wc
    data["working_capital_source"] = (
        "留空自动按最低要求测算（非企业填报）" if auto_wc else
        str(raw.get("working_capital_source") or "企业填报")
    )
    if auto_wc:
        data["working_capital"] = None

    money_fields = [
        "equipment_investment", "renovation_investment", "working_capital",
        "monthly_rent", "annual_fixed_utility", "annual_fixed_franchise_fee",
        "labor_cost_per_person", "forecast_annual_sales", "target_profit",
    ]
    for k in money_fields:
        if k == "working_capital" and auto_wc:
            continue
        data[k] = parse_money(data.get(k), FIELD_LABELS.get(k, k))
        if data[k] is None:
            data[k] = 0.0
        if data[k] < 0:
            raise ValueError(f"{FIELD_LABELS.get(k, k)} 不得为负数")

    for k in ["depreciation_years", "lease_years", "avg_employees", "workdays_per_year"]:
        data[k] = parse_number(data[k], FIELD_LABELS.get(k, k))

    if data["depreciation_years"] <= 0:
        raise ValueError("设备预计折旧年限必须大于 0 年")
    if data["depreciation_years"] > 30:
        raise ValueError("设备预计折旧年限不得超过 30 年，请核实")
    if data["lease_years"] <= 0:
        raise ValueError("店铺/厂房租期必须大于 0 年")
    if data["workdays_per_year"] < 1 or data["workdays_per_year"] > 366:
        raise ValueError("年营业/工作日数须在 1~366 天之间（默认 250 天，全年营业门店可填 360/365 天）")
    if not (0 < data["avg_employees"] or data["avg_employees"] == 0):
        raise ValueError("年均用工人数不得为负数")

    for k in ["gross_margin", "vat_burden_rate", "income_tax_rate", "vat_output_rate",
              "office_vehicle_rate", "royalty_rate"]:
        if k in data:
            data[k] = parse_rate(data[k], FIELD_LABELS.get(k, k))
    if "vat_burden_rate" not in data:
        raise ValueError("缺少增值税负率；若企业无法提供，请先选定行业采用行业参考税负（详见 references/industry-vat-reference.md）")

    # 办公费与车辆交通外勤费用率：企业自填，未填时默认营收的 1.5%
    if "office_vehicle_rate" in raw and str(raw["office_vehicle_rate"]).strip() not in ("", "默认", "无法估计"):
        data["office_rate_source"] = "企业填报"
    else:
        data["office_vehicle_rate"] = 0.015
        data["office_rate_source"] = "默认1.5%"

    # 物流运费率：明确填 0 表示无此项；留空或填「无法估计」时默认营收的 3%
    unknown_tokens = {"", "无法估计", "不能估计", "无法估算", "不确定", "不知道", "估算不出", "默认", "无法提供"}
    raw_log = raw.get("logistics_freight_rate")
    if raw_log is None or str(raw_log).strip() in unknown_tokens:
        data["logistics_freight_rate"] = 0.03
        data["logistics_rate_source"] = "企业无法估计，默认3%"
    else:
        data["logistics_freight_rate"] = parse_rate(raw_log, FIELD_LABELS["logistics_freight_rate"])
        data["logistics_rate_source"] = "企业填报"

    if not (0 < data["gross_margin"] < 1):
        raise ValueError("毛利率必须大于 0% 且小于 100%")

    channels = parse_channels(raw, data["gross_margin"])
    if channels is None:
        channels = [{"name": "全部销售（单渠道）", "share": 1.0,
                     "gross_margin": data["gross_margin"], "extra_variable_rate": 0.0}]
    data["channels"] = channels
    data["weighted_gross_margin"] = sum(c["share"] * c["gross_margin"] for c in channels)
    data["channel_extra_rate"] = sum(c["share"] * c["extra_variable_rate"] for c in channels)
    for k in ("channel_names", "channel_shares", "channel_margins", "channel_extra_rates"):
        data.pop(k, None)

    if not (0 <= data["vat_burden_rate"] <= 0.30):
        raise ValueError("增值税负率须在 0%~30% 之间，请核实口径")
    if not (0 <= data["office_vehicle_rate"] <= 0.50):
        raise ValueError("办公费与车辆交通外勤费用率须在 0%~50% 之间，请核实口径")
    if not (0 <= data["royalty_rate"] <= 0.50):
        raise ValueError("品牌分成/销售提成率须在 0%~50% 之间，请核实口径")
    if not (0 <= data["logistics_freight_rate"] <= 0.50):
        raise ValueError("物流运费率须在 0%~50% 之间；无此项请填 0，无法估计请填「无法估计」")
    if "income_tax_rate" not in data:
        raise ValueError("缺少企业所得税率：一般企业 25%，小型微利企业 5%")
    if data["income_tax_rate"] not in (0.05, 0.25):
        raise ValueError("企业所得税率仅支持 25%（一般企业）或 5%（小型微利企业）")
    if not (0 <= data["vat_output_rate"] <= 1):
        raise ValueError("适用增值税销项税率须在 0%~100% 之间")

    if data["labor_cost_period"] not in ("月", "年"):
        raise ValueError("人均用工成本口径仅支持「月」或「年」")
    if data["sales_basis"] not in ("不含税", "含税"):
        raise ValueError("预测收入口径仅支持「不含税」或「含税」")
    if data["surtax_location"] not in CITY_SURTAX_RATES:
        raise ValueError("城建税适用地区仅支持：市区 / 县城/镇 / 其他")

    data["is_small_micro"] = (data["income_tax_rate"] == 0.05)
    return data


def calculate(data):
    """按量本利模型测算，返回结构化结果。"""
    d = data
    is_sm = d["is_small_micro"]

    # 1. 统一收入口径为不含税
    if d["sales_basis"] == "含税":
        forecast_sales = d["forecast_annual_sales"] / (1 + d["vat_output_rate"])
    else:
        forecast_sales = d["forecast_annual_sales"]

    # 2. 月用工支出与年人工成本
    monthly_labor = (d["labor_cost_per_person"] * d["avg_employees"]
                     if d["labor_cost_period"] == "月"
                     else d["labor_cost_per_person"] * d["avg_employees"] / 12)
    annual_labor = monthly_labor * 12
    annual_rent = d["monthly_rent"] * 12
    annual_utility = d["annual_fixed_utility"]
    annual_franchise_fee = d["annual_fixed_franchise_fee"]
    fixed_cash = annual_labor + annual_rent + annual_utility + annual_franchise_fee

    # 3. 折旧与装修摊销（直线法，残值按 0）
    annual_depreciation = d["equipment_investment"] / d["depreciation_years"]
    annual_amortization = d["renovation_investment"] / d["lease_years"]
    fixed_noncash = annual_depreciation + annual_amortization
    fixed_total = fixed_cash + fixed_noncash

    # 4. 有效边际贡献率：按渠道加权毛利率，扣除随收入变动的税金及附加、办公及车辆外勤、
    #    品牌分成/提成、渠道额外变动费用（如平台佣金/配送）与物流运费
    surtax_base_rate = CITY_SURTAX_RATES[d["surtax_location"]]
    surtax_effective_rate = surtax_base_rate * (SMALL_MICRO_SURTAX_FACTOR if is_sm else 1.0)
    surtax_to_sales = d["vat_burden_rate"] * surtax_effective_rate
    variable_expense_ratio = (d["office_vehicle_rate"] + d["royalty_rate"]
                              + d["channel_extra_rate"] + d["logistics_freight_rate"])
    total_deduction_ratio = surtax_to_sales + variable_expense_ratio
    weighted_gm = d["weighted_gross_margin"]
    effective_cm_ratio = weighted_gm - total_deduction_ratio

    if effective_cm_ratio <= 0:
        raise ValueError(
            f"加权毛利率 {fmt_pct(weighted_gm)} 低于随收入变动的税费与费用合计 "
            f"{fmt_pct(total_deduction_ratio)}（附加税 {fmt_pct(surtax_to_sales)} + "
            f"办公车辆外勤 {fmt_pct(d['office_vehicle_rate'])} + "
            f"品牌分成/提成 {fmt_pct(d['royalty_rate'])} + "
            f"渠道额外变动费用 {fmt_pct(d['channel_extra_rate'])} + "
            f"物流运费 {fmt_pct(d['logistics_freight_rate'])}），"
            "有效边际贡献率≤0，项目无论如何销售都无法保本"
        )

    # 5. 保本销售额（净利润=0 → 所得税=0）
    breakeven_sales = fixed_total / effective_cm_ratio
    breakeven_sales_incl_vat = breakeven_sales * (1 + d["vat_burden_rate"])
    daily_breakeven = breakeven_sales / d["workdays_per_year"]
    daily_breakeven_incl_vat = breakeven_sales_incl_vat / d["workdays_per_year"]
    monthly_breakeven = breakeven_sales / 12

    # 6. 预测情景损益
    ebit = forecast_sales * effective_cm_ratio - fixed_total
    income_tax = max(0.0, ebit) * d["income_tax_rate"]
    net_profit = ebit - income_tax
    safety_margin = (forecast_sales - breakeven_sales) / forecast_sales
    safety_margin_amount = forecast_sales - breakeven_sales

    # 7. 目标净利润反推销售额（所得税率在此发挥作用）
    tax_rate = d["income_tax_rate"]
    target_profit = d["target_profit"]
    target_sales = (fixed_total + target_profit / (1 - tax_rate)) / effective_cm_ratio
    target_daily_sales = target_sales / d["workdays_per_year"]

    # 8. 铺底流动资金校验（稳健口径取预测与保本两者较大值）
    monthly_sales_cost_fc = forecast_sales * (1 - weighted_gm) / 12
    min_working_capital_fc = 2 * monthly_labor + 3 * d["monthly_rent"] + 2 * monthly_sales_cost_fc
    monthly_sales_cost_be = breakeven_sales * (1 - weighted_gm) / 12
    min_working_capital_be = 2 * monthly_labor + 3 * d["monthly_rent"] + 2 * monthly_sales_cost_be
    min_working_capital = max(min_working_capital_fc, min_working_capital_be)
    working_capital = min_working_capital if d["is_auto_working_capital"] else d["working_capital"]
    wc_gap = working_capital - min_working_capital

    # 9. 总投资与静态投资回收期（简化口径）
    fixed_investment = d["equipment_investment"] + d["renovation_investment"]
    total_investment = fixed_investment + working_capital
    operating_cashflow = net_profit + fixed_noncash
    payback_years = total_investment / operating_cashflow if operating_cashflow > 0 else None
    payback_at_breakeven = total_investment / fixed_noncash if fixed_noncash > 0 else None

    result = {
        "project_name": d["project_name"],
        "inputs": d,
        "channels": d["channels"],
        "weighted_gross_margin": weighted_gm,
        "channel_extra_rate": d["channel_extra_rate"],
        "forecast_sales_excl_vat": forecast_sales,
        "monthly_labor": monthly_labor,
        "annual_labor": annual_labor,
        "annual_rent": annual_rent,
        "annual_utility": annual_utility,
        "annual_franchise_fee": annual_franchise_fee,
        "fixed_cash": fixed_cash,
        "annual_depreciation": annual_depreciation,
        "annual_amortization": annual_amortization,
        "fixed_noncash": fixed_noncash,
        "fixed_total": fixed_total,
        "surtax_base_rate": surtax_base_rate,
        "surtax_effective_rate": surtax_effective_rate,
        "surtax_to_sales": surtax_to_sales,
        "office_vehicle_rate": d["office_vehicle_rate"],
        "office_rate_source": d["office_rate_source"],
        "royalty_rate": d["royalty_rate"],
        "logistics_freight_rate": d["logistics_freight_rate"],
        "logistics_rate_source": d["logistics_rate_source"],
        "variable_expense_ratio": variable_expense_ratio,
        "total_deduction_ratio": total_deduction_ratio,
        "effective_cm_ratio": effective_cm_ratio,
        "breakeven_sales": breakeven_sales,
        "breakeven_sales_incl_vat": breakeven_sales_incl_vat,
        "monthly_breakeven": monthly_breakeven,
        "daily_breakeven": daily_breakeven,
        "daily_breakeven_incl_vat": daily_breakeven_incl_vat,
        "ebit": ebit,
        "income_tax": income_tax,
        "net_profit": net_profit,
        "safety_margin": safety_margin,
        "safety_margin_amount": safety_margin_amount,
        "target_profit": target_profit,
        "target_sales": target_sales,
        "target_daily_sales": target_daily_sales,
        "monthly_sales_cost_fc": monthly_sales_cost_fc,
        "min_working_capital_fc": min_working_capital_fc,
        "monthly_sales_cost_be": monthly_sales_cost_be,
        "min_working_capital_be": min_working_capital_be,
        "min_working_capital": min_working_capital,
        "working_capital": working_capital,
        "working_capital_source": d["working_capital_source"],
        "is_auto_working_capital": d["is_auto_working_capital"],
        "wc_gap": wc_gap,
        "fixed_investment": fixed_investment,
        "total_investment": total_investment,
        "operating_cashflow": operating_cashflow,
        "payback_years": payback_years,
        "payback_at_breakeven": payback_at_breakeven,
    }
    result["inputs"]["working_capital"] = working_capital
    return result


# ---------------------------------------------------------------------------
# Markdown 报告
# ---------------------------------------------------------------------------

def render_report(r):
    """生成结构化 Markdown 测算报告。"""
    d = r["inputs"]
    lines = []
    a = lines.append

    a(f"# {r['project_name']}｜投资保本测算报告")
    a("")
    a("> 测算模型：量本利（CVP）模型；金额单位：人民币元；收入口径：不含税（另有说明除外）。")
    a("")

    a("## 一、核心结论")
    a("")
    a("| 指标 | 金额（元） | 折合（万元） | 说明 |")
    a("| --- | ---: | ---: | --- |")
    a(f"| **年保本销售额（不含税）** | **{fmt_money(r['breakeven_sales'])}** | {fmt_wan(r['breakeven_sales'])} | 净利润 = 0 时的年度不含税收入 |")
    a(f"| **日保本销售额（不含税）** | **{fmt_money(r['daily_breakeven'])}** | {fmt_wan(r['daily_breakeven'])} | 按 {d['workdays_per_year']:.0f} 个营业/工作日平均 |")
    a(f"| 月保本销售额（不含税） | {fmt_money(r['monthly_breakeven'])} | {fmt_wan(r['monthly_breakeven'])} | 年保本 ÷ 12 |")
    a(f"| 年保本含税流水（参考） | {fmt_money(r['breakeven_sales_incl_vat'])} | {fmt_wan(r['breakeven_sales_incl_vat'])} | 按增值税负率 {fmt_pct(d['vat_burden_rate'])} 折算，供门店收银对账 |")
    a(f"| 日保本含税流水（参考） | {fmt_money(r['daily_breakeven_incl_vat'])} | {fmt_wan(r['daily_breakeven_incl_vat'])} | 年保本含税流水 ÷ {d['workdays_per_year']:.0f} 天 |")
    a("")

    a("## 二、固定成本与边际贡献拆分")
    a("")
    a("| 项目 | 年金额（元） | 计算依据 |")
    a("| --- | ---: | --- |")
    a(f"| 人工成本 | {fmt_money(r['annual_labor'])} | {'月' if d['labor_cost_period']=='月' else '年'}人均 {fmt_money(d['labor_cost_per_person'])} × {d['avg_employees']:.0f} 人{' × 12' if d['labor_cost_period']=='月' else ''} |")
    a(f"| 房租 | {fmt_money(r['annual_rent'])} | 月租 {fmt_money(d['monthly_rent'])} × 12 |")
    a(f"| 固定水电 | {fmt_money(r['annual_utility'])} | 企业填报年固定开支 |")
    if r["annual_franchise_fee"] > 0:
        a(f"| 加盟/品牌管理费（固定） | {fmt_money(r['annual_franchise_fee'])} | 企业填报年固定加盟费 |")
    cash_items = "人工 + 房租 + 固定水电" + (" + 加盟固定费" if r["annual_franchise_fee"] > 0 else "")
    a(f"| **固定付现成本小计** | **{fmt_money(r['fixed_cash'])}** | {cash_items} |")
    a(f"| 设备折旧 | {fmt_money(r['annual_depreciation'])} | 设备投资 {fmt_money(d['equipment_investment'])} ÷ {d['depreciation_years']:g} 年（直线法，残值按 0） |")
    a(f"| 装修摊销 | {fmt_money(r['annual_amortization'])} | 装修投资 {fmt_money(d['renovation_investment'])} ÷ 租期 {d['lease_years']:g} 年 |")
    a(f"| **固定非付现成本小计** | **{fmt_money(r['fixed_noncash'])}** | 折旧 + 摊销 |")
    a(f"| **年度固定成本合计（FC）** | **{fmt_money(r['fixed_total'])}** | 付现 + 非付现 |")
    a("")
    if len(r["channels"]) > 1:
        a("### 渠道结构与加权毛利率")
        a("")
        a("| 渠道 | 销售占比 | 渠道毛利率 | 额外变动费用率 | 加权毛利率贡献 |")
        a("| --- | ---: | ---: | ---: | ---: |")
        for c in r["channels"]:
            a(f"| {c['name']} | {fmt_pct(c['share'])} | {fmt_pct(c['gross_margin'])} | "
              f"{fmt_pct(c['extra_variable_rate'])} | {fmt_pct(c['share'] * c['gross_margin'])} |")
        a(f"| **合计 / 加权** | **{fmt_pct(sum(c['share'] for c in r['channels']))}** | "
          f"**{fmt_pct(r['weighted_gross_margin'])}** | **{fmt_pct(r['channel_extra_rate'])}** | "
          f"**{fmt_pct(r['weighted_gross_margin'])}** |")
        a("")

    a("### 变动费用率与有效边际贡献率")
    a("")
    a("| 项目 | 占收入比 | 来源 / 说明 |")
    a("| --- | ---: | --- |")
    gm_note = ("按各渠道销售占比加权，渠道毛利率须为不含品牌分成/平台佣金等变动费用的口径"
               if len(r["channels"]) > 1 else "销售成本率随收入同比例变动")
    a(f"| 毛利率{'(加权)' if len(r['channels']) > 1 else ''} | +{fmt_pct(r['weighted_gross_margin'])} | {gm_note}；销售成本率 {fmt_pct(1 - r['weighted_gross_margin'])} |")
    a(f"| 减：税金及附加（随增值税变动） | −{fmt_pct(r['surtax_to_sales'])} | 增值税负率 {fmt_pct(d['vat_burden_rate'])}（{d['vat_burden_source']}）× "
      f"附加税率 {fmt_pct(r['surtax_base_rate'])}（{d['surtax_location']}）"
      + (" × 50%（小型微利企业「六税两费」减半，财政部 税务总局公告2023年第12号）" if d["is_small_micro"] else "")
      + "；增值税属价外税，不进损益 |")
    a(f"| 减：办公费与车辆交通外勤费用率 | −{fmt_pct(r['office_vehicle_rate'])} | {r['office_rate_source']} |")
    if r["royalty_rate"] > 0:
        a(f"| 减：品牌分成/销售提成率 | −{fmt_pct(r['royalty_rate'])} | 按销售额比例支付的加盟分成、销售提成或平台佣金 |")
    if r["channel_extra_rate"] > 0:
        a(f"| 减：渠道额外变动费用率（加权） | −{fmt_pct(r['channel_extra_rate'])} | 各渠道平台佣金、配送费等按渠道占比加权 |")
    a(f"| 减：物流运费率 | −{fmt_pct(r['logistics_freight_rate'])} | {r['logistics_rate_source']} |")
    a(f"| **有效边际贡献率** | **{fmt_pct(r['effective_cm_ratio'])}** | 加权毛利率 − 附加税占收入比 − 办公车辆外勤费用率 − 品牌分成/提成率 − 渠道额外变动费用率 − 物流运费率 |")
    a("")
    a(f"- **年保本销售额 = 年度固定成本 {fmt_money(r['fixed_total'])} ÷ 有效边际贡献率 {fmt_pct(r['effective_cm_ratio'])} = {fmt_money(r['breakeven_sales'])} 元**。")
    a("")

    a("## 三、铺底流动资金校验")
    a("")
    a("| 项目 | 金额（元） | 说明 |")
    a("| --- | ---: | --- |")
    a(f"| 2 个月人工支出 | {fmt_money(2 * r['monthly_labor'])} | 月人工 {fmt_money(r['monthly_labor'])} × 2 |")
    a(f"| 3 个月租金 | {fmt_money(3 * d['monthly_rent'])} | 月租 {fmt_money(d['monthly_rent'])} × 3 |")
    a(f"| 2 个月销售成本（按预测收入） | {fmt_money(2 * r['monthly_sales_cost_fc'])} | 月销售成本 {fmt_money(r['monthly_sales_cost_fc'])} × 2 |")
    a(f"| 最低铺底流动资金（预测口径） | {fmt_money(r['min_working_capital_fc'])} | 上述三项之和 |")
    a(f"| 最低铺底流动资金（保本口径） | {fmt_money(r['min_working_capital_be'])} | 按保本销售额对应的销售成本计算 |")
    a(f"| **最低铺底流动资金（稳健口径）** | **{fmt_money(r['min_working_capital'])}** | 取预测口径与保本口径较大者 |")
    a(f"| 铺底流动资金（{r['working_capital_source']}） | {fmt_money(r['working_capital'])} | — |")
    a(f"| **差额（配置 − 最低要求）** | **{fmt_money(r['wc_gap'])}** | {'满足最低要求' if r['wc_gap'] >= -0.005 else '**低于最低要求，需补足**'} |")
    a("")
    a("> 铺底流动资金属资金占用，不计入损益，因此不影响保本销售额，但决定项目启动所需总资金。")
    a("")

    a("## 四、预测情景与投资回收参考")
    a("")
    a("| 项目 | 金额（元） | 说明 |")
    a("| --- | ---: | --- |")
    a(f"| 预测年销售收入（不含税） | {fmt_money(r['forecast_sales_excl_vat'])} | " + ("含税收入已按适用税率价税分离" if d["sales_basis"] == "含税" else "企业填报不含税口径") + " |")
    a(f"| 息税前利润（EBIT） | {fmt_money(r['ebit'])} | 预测收入 × 有效边际贡献率 − 年度固定成本 |")
    a(f"| 企业所得税（{fmt_pct(d['income_tax_rate'])}） | {fmt_money(r['income_tax'])} | 亏损时按 0 计 |")
    a(f"| 预测年净利润 | {fmt_money(r['net_profit'])} | — |")
    a(f"| 安全边际额 | {fmt_money(r['safety_margin_amount'])} | 预测收入 − 保本销售额 |")
    a(f"| 安全边际率 | {fmt_pct(r['safety_margin'])} | 安全边际额 ÷ 预测收入；低于 20% 需谨慎 |")
    a(f"| 固定投资 | {fmt_money(r['fixed_investment'])} | 设备投资 {fmt_money(d['equipment_investment'])} + 装修投资 {fmt_money(d['renovation_investment'])} |")
    a(f"| 铺底流动资金（参照） | {fmt_money(r['working_capital'])} | {r['working_capital_source']}；属资金占用、不进损益 |")
    a(f"| **总投资额（固定投资 + 铺底流动资金）** | **{fmt_money(r['total_investment'])}** | 项目启动所需全部资金，亦为静态回收期分子 |")
    a(f"| 年经营现金流（简化） | {fmt_money(r['operating_cashflow'])} | 净利润 + 折旧 + 摊销 |")
    payback_text = f"{r['payback_years']:.2f} 年" if r["payback_years"] else "预测情景下无法回收"
    a(f"| 静态投资回收期 | {payback_text} | 总投资额 ÷ 年经营现金流（未折现） |")
    a("")

    a("## 五、所得税率说明与目标利润反推")
    a("")
    a(f"- 本次选用所得税率 **{fmt_pct(d['income_tax_rate'])}**"
      + ("（小型微利企业：减按25%计入应纳税所得额、按20%税率，实际税负5%，政策执行至 2027-12-31；依据：财政部 税务总局公告2023年第12号）"
         if d["is_small_micro"] else "（一般企业所得税法定税率 25%）") + "。")
    a("- **保本点（净利润 = 0）时应纳税所得额为 0，所得税亦为 0，因此所得税率不改变年保本销售额**；所得税率用于预测损益及目标净利润反推。")
    if d["is_small_micro"]:
        a("- 小微资格提示：须同时满足「从事国家非限制和禁止行业 + 年应纳税所得额 ≤300 万元 + 从业人数 ≤300 人 + 资产总额 ≤5000 万元」，且以年度汇算清缴结果为准；一旦年应纳税所得额超过 300 万元，将全额按 25% 计税，不再享受 5% 优惠。")
    a(f"- 若要实现年净利润 **{fmt_money(r['target_profit'])}**，所需年不含税销售额 = "
      f"（固定成本 {fmt_money(r['fixed_total'])} + 目标净利 ÷ (1 − {fmt_pct(d['income_tax_rate'])})）÷ "
      f"{fmt_pct(r['effective_cm_ratio'])} = **{fmt_money(r['target_sales'])} 元**，"
      f"折合日均 **{fmt_money(r['target_daily_sales'])} 元**（按 {d['workdays_per_year']:.0f} 个营业/工作日）。")
    a("")

    a("## 六、模型假设与风险提示")
    a("")
    a(f"1. 毛利率（多渠道时为各渠道加权毛利率）须为「不含办公费、车辆交通外勤费、品牌分成/销售提成、渠道额外变动费用与物流运费」口径，避免重复扣减；若某渠道毛利率已包含平台佣金或品牌分成，请将该渠道 `extra_variable_rate` 或全局 `royalty_rate` 填 0。")
    a("2. 办公费与车辆交通外勤费用率未填时默认营收 1.5%；物流运费率填 0 表示无此项，填「无法估计」或留空时默认营收 3%；品牌分成/销售提成率与年固定加盟费默认 0。")
    a("3. 「年固定水电开支」仅填不随收入变动的基础部分；随产量或营收变动的水电应并入毛利率或变动费用率。")
    a("4. 折旧与装修摊销采用直线法、残值按 0；装修费按租期摊销，若租期短于折旧年限须以租期为准。")
    a("5. 未计入借款利息、其他固定管理费用、资产残值处置、以前年度亏损弥补及纳税调整；若存在，应计入固定成本后重算。")
    a("6. 增值税负率如采用行业参考值，属经验估算而非法定标准，应以主管税务机关口径或本企业实际税负校验。")
    a(f"7. 日保本销售额按 {d['workdays_per_year']:.0f} 天年度平均值折算，未考虑淡旺季波动；实际经营应按淡季峰值预留现金流。")
    a("")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# HTML 报告
# ---------------------------------------------------------------------------

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>__TITLE__｜投资保本测算报告</title>
<style>
:root{
  --bg:#f4f7fb; --surface:#ffffff; --ink:#16233b; --muted:#5b6b84; --line:#e2e8f2;
  --brand:#1d4ed8; --brand-deep:#17306b; --brand-soft:#eaf1ff;
  --pos:#0f766e; --pos-soft:#e6f7f3; --neg:#c2410c; --neg-soft:#fff2e8;
  --shadow:0 6px 24px rgba(23,48,107,.07);
}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);
  font-family:"PingFang SC","Microsoft YaHei","Segoe UI",system-ui,sans-serif;
  line-height:1.6;-webkit-font-smoothing:antialiased}
.wrap{max-width:1080px;margin:0 auto;padding:28px 20px 56px}
.hero{background:linear-gradient(135deg,#17306b 0%,#1d4ed8 62%,#3b82f6 100%);
  color:#fff;border-radius:18px;padding:30px 34px;box-shadow:var(--shadow);position:relative;overflow:hidden}
.hero:after{content:"";position:absolute;right:-70px;top:-90px;width:280px;height:280px;
  border-radius:50%;background:rgba(255,255,255,.08)}
.hero h1{margin:0 0 8px;font-size:25px;letter-spacing:.3px}
.hero .sub{opacity:.86;font-size:13px}
.print-btn{position:absolute;right:26px;top:26px;z-index:2;background:rgba(255,255,255,.16);
  color:#fff;border:1px solid rgba(255,255,255,.35);border-radius:8px;padding:7px 14px;
  font-size:13px;cursor:pointer;transition:.2s}
.print-btn:hover{background:rgba(255,255,255,.28)}
.verdict{margin-top:22px;background:var(--surface);border-radius:14px;padding:18px 22px;
  border-left:5px solid var(--brand);box-shadow:var(--shadow);display:flex;
  align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap}
.verdict.bad{border-left-color:var(--neg)}
.verdict.good{border-left-color:var(--pos)}
.verdict .label{font-size:13px;color:var(--muted);margin-bottom:4px}
.verdict .main{font-size:19px;font-weight:700}
.verdict .delta{font-size:14px;font-weight:600;padding:8px 14px;border-radius:9px;white-space:nowrap}
.verdict.bad .delta{background:var(--neg-soft);color:var(--neg)}
.verdict.good .delta{background:var(--pos-soft);color:var(--pos)}
.kpis{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin-top:18px}
.kpi{background:var(--surface);border:1px solid var(--line);border-radius:13px;padding:18px 18px 16px;
  box-shadow:var(--shadow);position:relative;overflow:hidden}
.kpi:before{content:"";position:absolute;left:0;top:0;bottom:0;width:3px;background:var(--brand)}
.kpi .k-label{font-size:12px;color:var(--muted);margin-bottom:8px}
.kpi .k-value{font-size:22px;font-weight:750;letter-spacing:-.3px;font-variant-numeric:tabular-nums}
.kpi .k-unit{font-size:12px;color:var(--muted);margin-top:4px}
section{background:var(--surface);border:1px solid var(--line);border-radius:14px;
  padding:22px 24px;margin-top:18px;box-shadow:var(--shadow)}
h2{margin:0 0 14px;font-size:17px;color:var(--brand-deep);display:flex;align-items:center;gap:9px}
h2 .num{display:inline-flex;align-items:center;justify-content:center;width:25px;height:25px;
  border-radius:7px;background:var(--brand-soft);color:var(--brand);font-size:13px;font-weight:700}
h3{margin:20px 0 10px;font-size:14px;color:var(--brand-deep)}
.table-wrap{overflow-x:auto}
table{width:100%;border-collapse:collapse;font-size:13.5px}
th,td{padding:10px 12px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
th{background:#f7f9fd;color:var(--muted);font-weight:600;font-size:12.5px;white-space:nowrap}
td.num,th.num{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
tr.total td{background:var(--brand-soft);font-weight:700;color:var(--brand-deep)}
tr.sub td{font-weight:600;background:#fafbfe}
tbody tr:last-child td{border-bottom:none}
.note{background:#f7f9fd;border-radius:9px;padding:11px 14px;color:var(--muted);font-size:12.5px;margin-top:12px}
ul.notes{margin:0;padding-left:20px;font-size:13.5px;color:#31425d}
ul.notes li{margin-bottom:8px}
ul.notes li:last-child{margin-bottom:0}
.pill{display:inline-block;padding:2px 9px;border-radius:99px;font-size:12px;font-weight:600;
  background:var(--brand-soft);color:var(--brand)}
.neg{color:var(--neg);font-weight:600}
.pos{color:var(--pos);font-weight:600}
footer{text-align:center;color:var(--muted);font-size:12px;margin-top:24px}
@media(max-width:820px){.kpis{grid-template-columns:repeat(2,1fr)}}
@media(max-width:560px){.wrap{padding:16px 12px 36px}.hero{padding:22px 18px}.print-btn{right:14px;top:14px}
  .kpis{grid-template-columns:1fr}section{padding:18px 16px}.verdict .main{font-size:17px}}
@media print{body{background:#fff}.wrap{max-width:none;padding:0}.print-btn{display:none}
  .hero,.kpi,section,.verdict{box-shadow:none;break-inside:avoid}.hero{-webkit-print-color-adjust:exact;print-color-adjust:exact}}
</style>
</head>
<body>
<div class="wrap">
  <div class="hero">
    <button class="print-btn" onclick="window.print()">打印 / 存为 PDF</button>
    <h1>__TITLE__｜投资保本测算报告</h1>
    <div class="sub">量本利（CVP）模型 · 金额单位：人民币元 · 收入口径：不含税（另有说明除外） · 生成时间：__GENERATED__</div>
  </div>
  __VERDICT__
  <div class="kpis">__KPIS__</div>
  __SECTIONS__
  <footer>本报告由 investment-breakeven-calc 确定性测算引擎生成，仅供经营决策参考，不构成税务筹划或审计意见。</footer>
</div>
</body>
</html>
"""


def _e(value):
    """HTML 转义，防止项目名等用户输入破坏结构。"""
    return html.escape(str(value), quote=True)


def _td(value, cls=""):
    return f'<td class="{cls}">{_e(value)}</td>' if cls else f"<td>{_e(value)}</td>"


def _table(headers, rows, total_rows=(), sub_rows=()):
    """headers: [(label, is_num)]；rows: list of list of str（已格式化）。"""
    out = ['<div class="table-wrap"><table><thead><tr>']
    for label, is_num in headers:
        out.append(f'<th class="{"num" if is_num else ""}">{_e(label)}</th>')
    out.append("</tr></thead><tbody>")
    for idx, row in enumerate(rows):
        cls = "total" if idx in total_rows else ("sub" if idx in sub_rows else "")
        out.append(f'<tr class="{cls}">' if cls else "<tr>")
        for col_i, cell in enumerate(row):
            is_num = headers[col_i][1] if col_i < len(headers) else False
            out.append(_td(cell, "num" if is_num else ""))
        out.append("</tr>")
    out.append("</tbody></table></div>")
    return "".join(out)


def _section(num, title, body):
    return (f'<section><h2><span class="num">{num}</span>{_e(title)}</h2>{body}</section>')


def render_html(r):
    """生成独立单文件、响应式、可打印的 HTML 测算报告。"""
    d = r["inputs"]
    e = lambda v: fmt_money(v)

    # 结论条
    forecast_incl = r["forecast_sales_excl_vat"] * (1 + d["vat_burden_rate"])
    gap_incl = forecast_incl - r["breakeven_sales_incl_vat"]
    feasible = gap_incl >= 0
    verdict_cls = "good" if feasible else "bad"
    verdict_main = ("按预测收入可以保本" if feasible else "按预测收入不能保本")
    delta_text = (f"含税流水余量 +{e(gap_incl)} 元" if feasible
                  else f"含税流水缺口 {e(abs(gap_incl))} 元 · 年净亏 {e(abs(r['net_profit']))} 元")
    delta_text += f" · 总投资额 {e(r['total_investment'])} 元"
    verdict = (
        f'<div class="verdict {verdict_cls}">'
        f'<div><div class="label">预测情景判定（预测含税 {e(forecast_incl)} 元 vs 年保本含税 {e(r["breakeven_sales_incl_vat"])} 元）</div>'
        f'<div class="main">{_e(verdict_main)}</div></div>'
        f'<div class="delta">{_e(delta_text)}</div></div>'
    )

    payback_kpi = f"{r['payback_years']:.2f} 年" if r["payback_years"] else "预测情景下无法回收"
    kpis = [
        ("年保本销售额（不含税）", f"{e(r['breakeven_sales'])} 元", fmt_wan(r["breakeven_sales"])),
        ("年保本含税流水（对账用）", f"{e(r['breakeven_sales_incl_vat'])} 元", f"按增值税负率 {fmt_pct(d['vat_burden_rate'])} 折算"),
        (f"日保本含税流水（{d['workdays_per_year']:.0f} 天）", f"{e(r['daily_breakeven_incl_vat'])} 元", f"不含税 {e(r['daily_breakeven'])} 元"),
        ("预测年净利润 / 安全边际", f"{e(r['net_profit'])} 元", f"安全边际率 {fmt_pct(r['safety_margin'])}"),
        ("总投资额（固定投资 + 铺底流动资金）", f"{e(r['total_investment'])} 元",
         f"固定投资 {e(r['fixed_investment'])} 元 + 铺底 {e(r['working_capital'])} 元（{fmt_wan(r['total_investment'])}）"),
        ("静态投资回收期（参照）", payback_kpi, f"总投资额 {e(r['total_investment'])} 元 ÷ 年经营现金流（未折现）"),
    ]
    kpi_html = "".join(
        f'<div class="kpi"><div class="k-label">{_e(k)}</div>'
        f'<div class="k-value {"pos" if i == 3 and r["net_profit"] > 0 else ("neg" if i == 3 and r["net_profit"] < 0 else "")}">{_e(v)}</div>'
        f'<div class="k-unit">{_e(u)}</div></div>'
        for i, (k, v, u) in enumerate(kpis)
    )

    sections = []

    # 一、核心结论
    rows = [
        ["年保本销售额（不含税）", e(r["breakeven_sales"]), fmt_wan(r["breakeven_sales"]), "净利润 = 0 时的年度不含税收入"],
        ["日保本销售额（不含税）", e(r["daily_breakeven"]), fmt_wan(r["daily_breakeven"]), f"按 {d['workdays_per_year']:.0f} 个营业/工作日平均"],
        ["月保本销售额（不含税）", e(r["monthly_breakeven"]), fmt_wan(r["monthly_breakeven"]), "年保本 ÷ 12"],
        ["年保本含税流水（参考）", e(r["breakeven_sales_incl_vat"]), fmt_wan(r["breakeven_sales_incl_vat"]), f"按增值税负率 {fmt_pct(d['vat_burden_rate'])} 折算，供门店收银对账"],
        ["日保本含税流水（参考）", e(r["daily_breakeven_incl_vat"]), fmt_wan(r["daily_breakeven_incl_vat"]), f"年保本含税流水 ÷ {d['workdays_per_year']:.0f} 天"],
    ]
    sections.append(_section("1", "核心结论", _table(
        [("指标", False), ("金额（元）", True), ("折合（万元）", True), ("说明", False)],
        rows, total_rows=(0, 1))))

    # 二、固定成本与边际贡献
    fr = [
        ["人工成本", e(r["annual_labor"]), f"{'月' if d['labor_cost_period']=='月' else '年'}人均 {e(d['labor_cost_per_person'])} × {d['avg_employees']:.0f} 人{' × 12' if d['labor_cost_period']=='月' else ''}"],
        ["房租", e(r["annual_rent"]), f"月租 {e(d['monthly_rent'])} × 12"],
        ["固定水电", e(r["annual_utility"]), "企业填报年固定开支"],
    ]
    if r["annual_franchise_fee"] > 0:
        fr.append(["加盟/品牌管理费（固定）", e(r["annual_franchise_fee"]), "企业填报年固定加盟费"])
    cash_items = "人工 + 房租 + 固定水电" + (" + 加盟固定费" if r["annual_franchise_fee"] > 0 else "")
    fr.append(["固定付现成本小计", e(r["fixed_cash"]), cash_items])
    fr.append(["设备折旧", e(r["annual_depreciation"]), f"设备投资 {e(d['equipment_investment'])} ÷ {d['depreciation_years']:g} 年（直线法，残值按 0）"])
    fr.append(["装修摊销", e(r["annual_amortization"]), f"装修投资 {e(d['renovation_investment'])} ÷ 租期 {d['lease_years']:g} 年"])
    fr.append(["固定非付现成本小计", e(r["fixed_noncash"]), "折旧 + 摊销"])
    fr.append(["年度固定成本合计（FC）", e(r["fixed_total"]), "付现 + 非付现"])

    surtax_note = (f"增值税负率 {fmt_pct(d['vat_burden_rate'])}（{d['vat_burden_source']}）× 附加税率 "
                   f"{fmt_pct(r['surtax_base_rate'])}（{d['surtax_location']}）"
                   + (" × 50%（小型微利企业「六税两费」减半，财政部 税务总局公告2023年第12号）" if d["is_small_micro"] else "")
                   + "；增值税属价外税，不进损益")
    mr = [
        ["毛利率（加权）" if len(r["channels"]) > 1 else "毛利率",
         "+" + fmt_pct(r["weighted_gross_margin"]),
         ("按各渠道销售占比加权，渠道毛利率须为不含品牌分成/平台佣金等变动费用的口径"
          if len(r["channels"]) > 1 else "销售成本率随收入同比例变动")
         + f"；销售成本率 {fmt_pct(1 - r['weighted_gross_margin'])}"],
        ["减：税金及附加（随增值税变动）", "−" + fmt_pct(r["surtax_to_sales"]), surtax_note],
        ["减：办公费与车辆交通外勤费用率", "−" + fmt_pct(r["office_vehicle_rate"]), r["office_rate_source"]],
    ]
    if r["royalty_rate"] > 0:
        mr.append(["减：品牌分成/销售提成率", "−" + fmt_pct(r["royalty_rate"]), "按销售额比例支付的加盟分成、销售提成或平台佣金"])
    if r["channel_extra_rate"] > 0:
        mr.append(["减：渠道额外变动费用率（加权）", "−" + fmt_pct(r["channel_extra_rate"]), "各渠道平台佣金、配送费等按渠道占比加权"])
    mr.append(["减：物流运费率", "−" + fmt_pct(r["logistics_freight_rate"]), r["logistics_rate_source"]])
    mr.append(["有效边际贡献率", fmt_pct(r["effective_cm_ratio"]),
               "加权毛利率 − 附加税占收入比 − 办公车辆外勤费用率 − 品牌分成/提成率 − 渠道额外变动费用率 − 物流运费率"])

    channel_html = ""
    if len(r["channels"]) > 1:
        cr = [[c["name"], fmt_pct(c["share"]), fmt_pct(c["gross_margin"]),
               fmt_pct(c["extra_variable_rate"]), fmt_pct(c["share"] * c["gross_margin"])]
              for c in r["channels"]]
        cr.append(["合计 / 加权", fmt_pct(sum(c["share"] for c in r["channels"])),
                   fmt_pct(r["weighted_gross_margin"]), fmt_pct(r["channel_extra_rate"]),
                   fmt_pct(r["weighted_gross_margin"])])
        channel_html = ("<h3>渠道结构与加权毛利率</h3>" + _table(
            [("渠道", False), ("销售占比", True), ("渠道毛利率", True), ("额外变动费用率", True), ("加权毛利率贡献", True)],
            cr, total_rows=(len(cr) - 1,)))

    body2 = (
        "<h3>年度固定成本构成</h3>" + _table([("项目", False), ("年金额（元）", True), ("计算依据", False)],
                                        fr, total_rows=(len(fr) - 1,), sub_rows=(3, len(fr) - 2)) +
        channel_html +
        "<h3>变动费用率与有效边际贡献率</h3>" + _table([("项目", False), ("占收入比", True), ("来源 / 说明", False)],
                                                 mr, total_rows=(len(mr) - 1,)) +
        f'<div class="note">年保本销售额 = 年度固定成本 <strong>{e(r["fixed_total"])}</strong> ÷ '
        f'有效边际贡献率 <strong>{fmt_pct(r["effective_cm_ratio"])}</strong> = '
        f'<strong>{e(r["breakeven_sales"])} 元</strong></div>'
    )
    sections.append(_section("2", "固定成本与边际贡献拆分", body2))

    # 三、铺底流动资金
    wr = [
        ["2 个月人工支出", e(2 * r["monthly_labor"]), f"月人工 {e(r['monthly_labor'])} × 2"],
        ["3 个月租金", e(3 * d["monthly_rent"]), f"月租 {e(d['monthly_rent'])} × 3"],
        ["2 个月销售成本（按预测收入）", e(2 * r["monthly_sales_cost_fc"]), f"月销售成本 {e(r['monthly_sales_cost_fc'])} × 2"],
        ["最低铺底流动资金（预测口径）", e(r["min_working_capital_fc"]), "上述三项之和"],
        ["最低铺底流动资金（保本口径）", e(r["min_working_capital_be"]), "按保本销售额对应的销售成本计算"],
        ["最低铺底流动资金（稳健口径）", e(r["min_working_capital"]), "取预测口径与保本口径较大者"],
        [f"铺底流动资金（{r['working_capital_source']}）", e(r["working_capital"]), "—"],
        ["差额（配置 − 最低要求）", e(r["wc_gap"]), "满足最低要求" if r["wc_gap"] >= -0.005 else "低于最低要求，需补足"],
    ]
    gap_ok = r["wc_gap"] >= -0.005
    wc_html = _table([("项目", False), ("金额（元）", True), ("说明", False)], wr,
                     total_rows=(5, 7), sub_rows=(3, 4))
    wc_html += ('<div class="note">铺底流动资金属资金占用，不计入损益，因此不影响保本销售额，但决定项目启动所需总资金。</div>')
    if not gap_ok:
        wc_html = wc_html.replace("<td class=\"num\">" + e(r["wc_gap"]) + "</td>",
                                  "<td class=\"num neg\">" + e(r["wc_gap"]) + "</td>")
    sections.append(_section("3", "铺底流动资金校验", wc_html))

    # 四、预测情景与投资回收
    payback_text = f"{r['payback_years']:.2f} 年" if r["payback_years"] else "预测情景下无法回收"
    pr = [
        ["预测年销售收入（不含税）", e(r["forecast_sales_excl_vat"]), "含税收入已按适用税率价税分离" if d["sales_basis"] == "含税" else "企业填报不含税口径"],
        ["息税前利润（EBIT）", e(r["ebit"]), "预测收入 × 有效边际贡献率 − 年度固定成本"],
        [f"企业所得税（{fmt_pct(d['income_tax_rate'])}）", e(r["income_tax"]), "亏损时按 0 计"],
        ["预测年净利润", e(r["net_profit"]), "—"],
        ["安全边际额", e(r["safety_margin_amount"]), "预测收入 − 保本销售额"],
        ["安全边际率", fmt_pct(r["safety_margin"]), "安全边际额 ÷ 预测收入；低于 20% 需谨慎"],
        ["固定投资", e(r["fixed_investment"]), f"设备投资 {e(d['equipment_investment'])} + 装修投资 {e(d['renovation_investment'])}"],
        ["铺底流动资金（参照）", e(r["working_capital"]), f"{r['working_capital_source']}；属资金占用、不进损益"],
        ["总投资额（固定投资 + 铺底流动资金）", e(r["total_investment"]), f"项目启动所需全部资金（{fmt_wan(r['total_investment'])}），亦为静态回收期分子"],
        ["年经营现金流（简化）", e(r["operating_cashflow"]), "净利润 + 折旧 + 摊销"],
        ["静态投资回收期", payback_text, "总投资额 ÷ 年经营现金流（未折现）"],
    ]
    sections.append(_section("4", "预测情景与投资回收参考", _table(
        [("项目", False), ("金额（元）", True), ("说明", False)], pr,
        total_rows=(3, 8), sub_rows=(6, 7))))

    # 五、所得税与目标利润
    tax_desc = ("（小型微利企业：减按25%计入应纳税所得额、按20%税率，实际税负5%，政策执行至 2027-12-31；依据：财政部 税务总局公告2023年第12号）"
                if d["is_small_micro"] else "（一般企业所得税法定税率 25%）")
    notes5 = [
        f"本次选用所得税率 <span class=\"pill\">{fmt_pct(d['income_tax_rate'])}</span>{_e(tax_desc)}。",
        "<strong>保本点（净利润 = 0）时应纳税所得额为 0，所得税亦为 0，因此所得税率不改变年保本销售额</strong>；所得税率用于预测损益及目标净利润反推。",
    ]
    if d["is_small_micro"]:
        notes5.append("小微资格提示：须同时满足「从事国家非限制和禁止行业 + 年应纳税所得额 ≤300 万元 + 从业人数 ≤300 人 + 资产总额 ≤5000 万元」，且以年度汇算清缴结果为准；一旦年应纳税所得额超过 300 万元，将全额按 25% 计税，不再享受 5% 优惠。")
    notes5.append(
        f"若要实现年净利润 <strong>{e(r['target_profit'])}</strong>，所需年不含税销售额 = "
        f"（固定成本 {e(r['fixed_total'])} + 目标净利 ÷ (1 − {fmt_pct(d['income_tax_rate'])})）÷ "
        f"{fmt_pct(r['effective_cm_ratio'])} = <strong>{e(r['target_sales'])} 元</strong>，"
        f"折合日均 <strong>{e(r['target_daily_sales'])} 元</strong>（按 {d['workdays_per_year']:.0f} 个营业/工作日）。"
    )
    sections.append(_section("5", "所得税率说明与目标利润反推", '<ul class="notes">' +
                             "".join(f"<li>{n}</li>" for n in notes5) + "</ul>"))

    # 六、模型假设与风险提示
    risks = [
        "毛利率（多渠道时为各渠道加权毛利率）须为「不含办公费、车辆交通外勤费、品牌分成/销售提成、渠道额外变动费用与物流运费」口径，避免重复扣减；若某渠道毛利率已包含平台佣金或品牌分成，请将该渠道 extra_variable_rate 或全局 royalty_rate 填 0。",
        "办公费与车辆交通外勤费用率未填时默认营收 1.5%；物流运费率填 0 表示无此项，填「无法估计」或留空时默认营收 3%；品牌分成/销售提成率与年固定加盟费默认 0。",
        "「年固定水电开支」仅填不随收入变动的基础部分；随产量或营收变动的水电应并入毛利率或变动费用率。",
        "折旧与装修摊销采用直线法、残值按 0；装修费按租期摊销，若租期短于折旧年限须以租期为准。",
        "未计入借款利息、其他固定管理费用、资产残值处置、以前年度亏损弥补及纳税调整；若存在，应计入固定成本后重算。",
        "增值税负率如采用行业参考值，属经验估算而非法定标准，应以主管税务机关口径或本企业实际税负校验。",
        f"日保本销售额按 {d['workdays_per_year']:.0f} 天年度平均值折算，未考虑淡旺季波动；实际经营应按淡季峰值预留现金流。",
    ]
    sections.append(_section("6", "模型假设与风险提示", '<ul class="notes">' +
                             "".join(f"<li>{_e(x)}</li>" for x in risks) + "</ul>"))

    return (HTML_TEMPLATE
            .replace("__TITLE__", _e(r["project_name"]))
            .replace("__GENERATED__", _e(datetime.now().strftime("%Y-%m-%d %H:%M")))
            .replace("__VERDICT__", verdict)
            .replace("__KPIS__", kpi_html)
            .replace("__SECTIONS__", "\n  ".join(sections)))


# ---------------------------------------------------------------------------
# 入口
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="小企业投资保本测算（量本利模型，支持 Markdown/HTML 输出）")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--json", dest="json_str", help="JSON 格式参数字符串")
    group.add_argument("--input", help="JSON 参数文件路径")
    group.add_argument("--csv", help="CSV 表格参数文件路径（字段,填写值）")
    group.add_argument("--demo", action="store_true", help="运行内置开店案例")
    parser.add_argument("--output", help="报告输出路径；.html 后缀自动输出 HTML，--format both 时作为文件基名")
    parser.add_argument("--format", choices=["md", "html", "both"], default=None,
                        help="输出格式：md（默认）/ html / both（同时生成 md 与 html）")
    parser.add_argument("--html-out", help="HTML 报告输出路径（可与 --output 并用，单独指定时直接输出 HTML）")
    parser.add_argument("--json-out", help="结构化测算结果 JSON 输出路径")
    args = parser.parse_args()

    if args.demo:
        raw = {
            "project_name": "社区餐饮小店（示例）",
            "equipment_investment": "30万",
            "depreciation_years": 5,
            "renovation_investment": "20万",
            "lease_years": 5,
            "working_capital": "23万",
            "monthly_rent": "1.5万",
            "annual_fixed_utility": "3.6万",
            "labor_cost_per_person": "6000",
            "labor_cost_period": "月",
            "avg_employees": 4,
            "forecast_annual_sales": "180万",
            "sales_basis": "不含税",
            "gross_margin": "55%",
            "vat_burden_rate": "3%",
            "vat_burden_source": "行业参考值（餐饮/服务业经验参考）",
            "office_vehicle_rate": "1.5%",
            "logistics_freight_rate": "无法估计",
            "income_tax_rate": "5%",
            "surtax_location": "市区",
            "workdays_per_year": 250,
            "target_profit": "20万",
        }
    elif args.json_str:
        raw = json.loads(args.json_str)
    elif args.input:
        raw = json.loads(Path(args.input).read_text(encoding="utf-8-sig"))
    elif args.csv:
        raw = load_csv(args.csv)
    else:
        raw = json.loads(sys.stdin.read())

    data = normalize_inputs(raw)
    result = calculate(data)
    md_report = render_report(result)
    html_report = render_html(result)

    out_fmt = args.format
    if out_fmt is None:
        out_fmt = "html" if (args.output and args.output.lower().endswith(".html")) or args.html_out else "md"

    md_path = html_path = None
    if args.output:
        out = Path(args.output)
        if out_fmt == "both":
            base = out.with_suffix("")
            md_path, html_path = Path(str(base) + ".md"), Path(args.html_out or str(base) + ".html")
        elif out_fmt == "html":
            html_path = out
        else:
            md_path = out
    if args.html_out:
        html_path = Path(args.html_out)
    if out_fmt == "both" and not args.output:
        raise ValueError("--format both 需配合 --output 指定文件基名")

    if md_path:
        md_path.parent.mkdir(parents=True, exist_ok=True)
        md_path.write_text(md_report, encoding="utf-8")
    if html_path:
        html_path.parent.mkdir(parents=True, exist_ok=True)
        html_path.write_text(html_report, encoding="utf-8")
    if not md_path and not html_path:
        print(html_report if out_fmt == "html" else md_report)

    if args.json_out:
        p = Path(args.json_out)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"测算失败：{exc}", file=sys.stderr)
        sys.exit(1)
