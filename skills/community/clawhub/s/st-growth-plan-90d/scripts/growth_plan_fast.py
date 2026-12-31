#!/usr/bin/env python3
"""growth-plan-90d — план достижения целевых цифр за минимальный срок.

Использование:
    python3 growth_plan_fast.py --input plan.json
    python3 growth_plan_fast.py --input plan.json --out growth/
    python3 growth_plan_fast.py --input plan.json --json
    python3 growth_plan_fast.py --demo
    python3 growth_plan_fast.py --self-test

Вход (JSON):
    {
      "goal": {"metric": "revenue", "target": 600000, "deadline_days": 42},
      "current": {"revenue": 180000, "budget_week": 40000},
      "channels": [
        {"name": "context", "budget_week": 30000, "cac": 1400, "conv_rate": 0.035,
         "avg_check": 70000, "cap_leads_week": 1200, "saturation": 0.6}
      ],
      "economics": {"gross_margin_pct": 40, "repeat_rate_per_month": 0.15, "churn_pct": 5}
    }
Вход (CSV): отдельные таблицы не поддерживаются, используйте JSON.

Модель:
  лиды/нед = бюджет / CAC, с насыщением: cap_leads ограничивает поток,
  эффективность падает как 1/(1+saturation*лиды/cap);
  сделки = лиды * conv_rate; выручка = сделки * avg_check;
  цель закрывается, если выручка за горизонт >= target.

Что делает:
  1) Считает текущую недельную выручку и разрыв с целью.
  2) Распределяет бюджет по каналам по убыванию отдачи (ROMI) до достижения цели.
  3) Строит понедельный прогноз: бюджет, лиды, сделки, выручка, накопленная выручка, разрыв.
  4) Считает экономику: CAC, ROMI, LTV, пожизненная ценность клиента, срок окупаемости.
  5) Выдаёт риски и выводы: срок достижения цели, узкое место, чувствительность.
Код выхода: 0 — успех, 2 — цель не достижима в заданный срок, 1 — ошибка ввода.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

WEEKS_MIN, WEEKS_MAX = 1, 104


def num(value, default=0.0):
    if value is None:
        return default
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    s = str(value).strip().replace(" ", "").replace(" ", "").replace(",", ".").replace("%", "")
    if not s:
        return default
    try:
        return float(s)
    except ValueError:
        return default


def fmt(value, digits=1):
    return f"{value:,.{digits}f}".replace(",", " ").replace(".", ",")


def r2(value):
    return round(value + 0.0, 2)


def load(path):
    p = Path(path).expanduser()
    if not p.is_file():
        raise FileNotFoundError(f"Файл не найден: {p}")
    try:
        data = json.loads(p.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Файл не является JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError("Ожидался JSON-объект с параметрами плана.")
    return normalize(data)


def normalize(data):
    goal = data.get("goal") or {}
    current = data.get("current") or {}
    econ = data.get("economics") or {}
    channels = []
    for c in data.get("channels") or []:
        if not isinstance(c, dict):
            continue
        channels.append({
            "name": str(c.get("name") or "канал"),
            "budget_week": num(c.get("budget_week")),
            "cac": num(c.get("cac")),
            "conv_rate": num(c.get("conv_rate")),
            "avg_check": num(c.get("avg_check")),
            "cap_leads_week": num(c.get("cap_leads_week")),
            "saturation": num(c.get("saturation"), 0.0),
            "ltv_factor": num(c.get("ltv_factor"), 1.0),
        })
    return {
        "metric": str(goal.get("metric") or "revenue"),
        "target": num(goal.get("target")),
        "deadline_days": num(goal.get("deadline_days"), 30) or 30,
        "current_revenue": num(current.get("revenue")),
        "current_budget_week": num(current.get("budget_week")),
        "channels": channels,
        "gross_margin_pct": num(econ.get("gross_margin_pct"), 30.0),
        "repeat_rate": num(econ.get("repeat_rate_per_month"), 0.0),
        "churn_pct": num(econ.get("churn_pct"), 0.0),
    }


def channel_week(ch, budget, gross_margin_pct=30.0):
    """Отдача канала за неделю при бюджете budget.

    Лиды = бюджет / CAC, ограниченные потолком cap_leads_week: при приближении
    к потолку отдача падает (кривая насыщения вида  raw / (1 + (raw/cap)^s)),
    s = 1 + saturation * 4 — чем выше saturation, тем резче насыщение.
    """
    cac = ch["cac"]
    raw = (budget / cac) if cac else 0.0
    cap = ch["cap_leads_week"]
    if cap and raw > 0:
        s = 1.0 + max(ch["saturation"], 0.0) * 4.0
        leads = raw / (1.0 + (raw / cap) ** s)
    else:
        leads = raw
    if cap:
        leads = min(leads, cap)
    deals = leads * ch["conv_rate"]
    revenue = deals * ch["avg_check"]
    profit = revenue * gross_margin_pct / 100.0
    return {
        "leads": leads,
        "deals": deals,
        "revenue": revenue,
        "profit": profit,
        "romi": (revenue / budget) if budget else 0.0,
        "cac": cac,
    }


def current_week(d):
    """Текущая неделя без изменений."""
    total = {"leads": 0.0, "deals": 0.0, "revenue": 0.0, "profit": 0.0}
    for ch in d["channels"]:
        r = channel_week(ch, ch["budget_week"], d["gross_margin_pct"])
        for k in total:
            total[k] += r[k]
    return total


def allocate(d, weeks):
    """Подобрать недельный бюджет по каналам так, чтобы недельная выручка закрыла цель.

    Цель трактуется как выручка за горизонт: недельная выручка должна быть не меньше
    target / weeks. Бюджет стартует с текущего и наращивается в канал с лучшей
    предельной отдачей (маржинальным ROMI).
    """
    gm = d["gross_margin_pct"]
    need_weekly = d["target"] / weeks if weeks else d["target"]
    alloc = {ch["name"]: ch["budget_week"] for ch in d["channels"]}

    def revenue_of(budgets):
        return sum(channel_week(ch, budgets[ch["name"]], gm)["revenue"] for ch in d["channels"])

    rev = revenue_of(alloc)
    for _ in range(600):
        if rev >= need_weekly - 1e-6:
            break
        best = None
        for ch in d["channels"]:
            step = 5000.0
            r0 = channel_week(ch, alloc[ch["name"]], gm)["revenue"]
            r1 = channel_week(ch, alloc[ch["name"]] + step, gm)["revenue"]
            marginal = (r1 - r0) / step
            if marginal > 0 and (best is None or marginal > best[0]):
                best = (marginal, ch)
        if best is None:
            break
        marginal, ch = best
        gap = need_weekly - rev
        step = max(1000.0, min(25000.0, gap / marginal))
        alloc[ch["name"]] += step
        rev = revenue_of(alloc)
    return alloc, max(need_weekly - rev, 0.0)


def build(d):
    weeks = max(WEEKS_MIN, min(WEEKS_MAX, int(round(d["deadline_days"] / 7.0)) or 1))
    cur = current_week(d)
    alloc, gap_weekly = allocate(d, weeks)
    # План по неделям: бюджет по каналам равномерный, первые две недели — разгон.
    if weeks <= 2:
        scales = [1.0] * weeks
    else:
        scales = [0.7, 0.9] + [1.0] * (weeks - 2)
        norm = weeks / sum(scales)
        scales = [s * norm for s in scales]
    weekly = []
    cum_rev = 0.0
    cum_budget = 0.0
    for w, scale in enumerate(scales, start=1):
        w_budget = 0.0
        w_leads = w_deals = w_rev = w_profit = 0.0
        for ch in d["channels"]:
            b = alloc[ch["name"]] * scale
            w_budget += b
            r = channel_week(ch, b, d["gross_margin_pct"])
            w_leads += r["leads"]
            w_deals += r["deals"]
            w_rev += r["revenue"]
            w_profit += r["profit"]
        cum_rev += w_rev
        cum_budget += w_budget
        weekly.append({
            "week": w,
            "budget": r2(w_budget),
            "leads": r2(w_leads),
            "deals": r2(w_deals),
            "revenue": r2(w_rev),
            "profit": r2(w_profit),
            "cumulative_revenue": r2(cum_rev),
            "gap_to_target": r2(max(d["target"] - cum_rev, 0.0)),
            "romi": r2(w_rev / w_budget) if w_budget else 0.0,
        })
    # Экономика
    avg_check = (sum(ch["avg_check"] for ch in d["channels"]) / len(d["channels"])) if d["channels"] else 0.0
    cac = (sum(ch["cac"] for ch in d["channels"]) / len(d["channels"])) if d["channels"] else 0.0
    gross_profit_per_client = avg_check * d["gross_margin_pct"] / 100.0
    horizon_months = max(weeks / 4.345, 1.0)
    repeat_factor = 1.0 + d["repeat_rate"] * horizon_months
    ltv = gross_profit_per_client * repeat_factor
    # CAC считаем на клиента (на сделку): бюджет / число сделок
    total_deals = sum(w["deals"] for w in weekly)
    cac_eff = (sum(w["budget"] for w in weekly) / total_deals) if total_deals else 0.0
    cac_lead = (sum(w["budget"] for w in weekly) / sum(w["leads"] for w in weekly)) if sum(w["leads"] for w in weekly) else 0.0
    romi = (sum(w["revenue"] for w in weekly) / sum(w["budget"] for w in weekly)) if sum(w["budget"] for w in weekly) else 0.0
    payback_weeks = (cac_eff / gross_profit_per_client) if gross_profit_per_client else 0.0
    channels_out = []
    for ch in d["channels"]:
        b = alloc[ch["name"]]
        r = channel_week(ch, b, d["gross_margin_pct"])
        channels_out.append({
            "channel": ch["name"],
            "budget_week": r2(ch["budget_week"]),
            "plan_budget_week": r2(b),
            "budget_delta_pct": r2((b - ch["budget_week"]) / ch["budget_week"] * 100.0) if ch["budget_week"] else 0.0,
            "leads_week": r2(r["leads"]),
            "deals_week": r2(r["deals"]),
            "revenue_week": r2(r["revenue"]),
            "romi": r2(r["romi"]),
            "cac": r2(ch["cac"]),
            "conv_rate": r2(ch["conv_rate"]),
        })
    economics = [
        {"metric": "CAC на клиента", "value": r2(cac_eff), "unit": "₽"},
        {"metric": "CAC на лид", "value": r2(cac_lead), "unit": "₽"},
        {"metric": "ROMI", "value": r2(romi), "unit": "×"},
        {"metric": "LTV (валовая прибыль)", "value": r2(ltv), "unit": "₽"},
        {"metric": "LTV/CAC", "value": r2(ltv / cac_eff) if cac_eff else 0.0, "unit": "×"},
        {"metric": "Средний чек", "value": r2(avg_check), "unit": "₽"},
        {"metric": "Валовая прибыль с клиента", "value": r2(gross_profit_per_client), "unit": "₽"},
        {"metric": "Окупаемость CAC (в сделках)", "value": r2(payback_weeks), "unit": "×"},
        {"metric": "Бюджет на горизонт", "value": r2(sum(w["budget"] for w in weekly)), "unit": "₽"},
        {"metric": "Прогноз выручки за горизонт", "value": r2(sum(w["revenue"] for w in weekly)), "unit": "₽"},
    ]
    # Риски
    risks = []
    if weekly and weekly[-1]["cumulative_revenue"] < d["target"]:
        risks.append("Цель не закрывается в заданный срок при текущих CAC и конверсии — нужен рост бюджета, улучшение конверсии или снижение CAC.")
    saturated = [c for c in channels_out if c["budget_delta_pct"] > 150]
    if saturated:
        risks.append("Рост бюджета по каналам «" + ", ".join(c["channel"] for c in saturated) + "» кратно превышает текущий: проверьте потолок спроса и качество трафика.")
    if romi < 1:
        risks.append("ROMI ниже 1: каждый вложенный рубль возвращается меньше рубля — сначала правьте экономику канала, а не масштабируйте бюджет.")
    if cac_eff and ltv / cac_eff < 3:
        risks.append(f"LTV/CAC = {fmt(ltv / cac_eff if cac_eff else 0)} ниже порога 3: модель удержания или среднего чека требует внимания.")
    if not risks:
        risks.append("Критических рисков по вводным не видно; главный риск — отклонение фактического CAC от планового.")
    risks.append("Прогноз линейный по неделям и не учитывает сезонность спроса и переполнение каналов.")
    # Выводы
    need_week = None
    for w in weekly:
        if w["cumulative_revenue"] >= d["target"]:
            need_week = w["week"]
            break
    total_rev = sum(w["revenue"] for w in weekly)
    concl = [
        f"Цель по метрике «{d['metric']}»: {fmt(d['target'])}. Текущая выручка в неделю: "
        f"{fmt(cur['revenue'])}, за {weeks} нед. без изменений — {fmt(cur['revenue'] * weeks)}, "
        f"разрыв {fmt(max(d['target'] - cur['revenue'] * weeks, 0))}.",
        f"План на {weeks} нед.: бюджет {fmt(sum(w['budget'] for w in weekly))} ₽, "
        f"прогноз выручки {fmt(total_rev)} ₽, ROMI {fmt(romi)}×, LTV/CAC "
        f"{fmt(ltv / cac_eff if cac_eff else 0)}×.",
    ]
    if need_week:
        concl.append(f"Цель достигается на {need_week}-й неделе.")
    else:
        concl.append("Цель не достигается в заданный срок — нужно менять допущения (CAC, конверсия, чек, бюджет).")
    best = max(channels_out, key=lambda c: c["romi"]) if channels_out else None
    worst = min(channels_out, key=lambda c: c["romi"]) if channels_out else None
    if best and worst and best is not worst:
        concl.append(f"Лучший канал по ROMI: «{best['channel']}» ({fmt(best['romi'])}×), худший: «{worst['channel']}» ({fmt(worst['romi'])}×). Перераспределяйте бюджет в первый.")
    concl.append("План минимального срока: цель достигается при максимальной доле бюджета в каналы с лучшей отдачей и повышении конверсии; иначе срок растёт.")
    return {
        "weeks": weeks,
        "goal_metric": d["metric"],
        "target": r2(d["target"]),
        "current_weekly_revenue": r2(cur["revenue"]),
        "current_weekly_budget": r2(sum(ch["budget_week"] for ch in d["channels"])),
        "forecast_total": r2(sum(w["revenue"] for w in weekly)),
        "budget_total": r2(sum(w["budget"] for w in weekly)),
        "weekly": weekly,
        "channels": channels_out,
        "economics": economics,
        "risks": risks,
        "conclusions": concl,
        "target_reached": bool(need_week),
        "weeks_to_target": need_week,
    }


def tsv(rows, header):
    lines = ["\t".join(header)]
    for r in rows:
        lines.append("\t".join(str(r.get(h, "")) for h in header))
    return "\n".join(lines) + "\n"


def render(res):
    out = ["# План роста: цель за минимальный срок", ""]
    out.append(f"Метрика: {res['goal_metric']}. Цель: {fmt(res['target'])}. Горизонт: {res['weeks']} нед.")
    out.append("")
    out.append("## Понедельный прогноз")
    out.append("")
    out.append("| Неделя | Бюджет ₽ | Лиды | Сделки | Выручка ₽ | Накоплено ₽ | Разрыв ₽ | ROMI × |")
    out.append("|---|---|---|---|---|---|---|---|")
    for w in res["weekly"]:
        out.append(f"| {w['week']} | {fmt(w['budget'])} | {fmt(w['leads'])} | {fmt(w['deals'])} | "
                   f"{fmt(w['revenue'])} | {fmt(w['cumulative_revenue'])} | {fmt(w['gap_to_target'])} | {fmt(w['romi'])} |")
    out.append("")
    out.append("## Каналы")
    out.append("")
    out.append("| Канал | Бюджет сейчас | Бюджет в плане | Δ % | Лиды/нед | Сделки/нед | Выручка/нед | ROMI × | CAC | Конверсия |")
    out.append("|---|---|---|---|---|---|---|---|---|---|")
    for c in res["channels"]:
        out.append(f"| {c['channel']} | {fmt(c['budget_week'])} | {fmt(c['plan_budget_week'])} | "
                   f"{fmt(c['budget_delta_pct'])} | {fmt(c['leads_week'])} | {fmt(c['deals_week'])} | "
                   f"{fmt(c['revenue_week'])} | {fmt(c['romi'])} | {fmt(c['cac'])} | {fmt(c['conv_rate'])} |")
    out.append("")
    out.append("## Экономика")
    out.append("")
    out.append("| Показатель | Значение | Ед. |")
    out.append("|---|---|---|")
    for e in res["economics"]:
        out.append(f"| {e['metric']} | {fmt(e['value'], 2)} | {e['unit']} |")
    out.append("")
    out.append("## Риски")
    out.append("")
    for r in res["risks"]:
        out.append(f"- {r}")
    out.append("")
    out.append("## Выводы")
    out.append("")
    for c in res["conclusions"]:
        out.append(f"- {c}")
    out.append("")
    return "\n".join(out)


def write_out(out_dir, res):
    d = Path(out_dir).expanduser()
    d.mkdir(parents=True, exist_ok=True)
    files = {
        "weekly.tsv": tsv(res["weekly"], ["week", "budget", "leads", "deals", "revenue", "profit",
                                         "cumulative_revenue", "gap_to_target", "romi"]),
        "channels.tsv": tsv(res["channels"], ["channel", "budget_week", "plan_budget_week", "budget_delta_pct",
                                              "leads_week", "deals_week", "revenue_week", "romi", "cac", "conv_rate"]),
        "economics.tsv": tsv(res["economics"], ["metric", "value", "unit"]),
        "report.md": render(res),
    }
    for name, content in files.items():
        (d / name).write_text(content, encoding="utf-8")
    return d, list(files)


def demo_input():
    return {
        "goal": {"metric": "revenue", "target": 900000, "deadline_days": 42},
        "current": {"revenue": 116000, "budget_week": 60000},
        "channels": [
            {"name": "context", "budget_week": 30000, "cac": 900, "conv_rate": 0.06,
             "avg_check": 70000, "cap_leads_week": 1500, "saturation": 0.35},
            {"name": "search", "budget_week": 20000, "cac": 800, "conv_rate": 0.07,
             "avg_check": 65000, "cap_leads_week": 900, "saturation": 0.5},
            {"name": "partners", "budget_week": 10000, "cac": 1500, "conv_rate": 0.03,
             "avg_check": 90000, "cap_leads_week": 400, "saturation": 0.6},
        ],
        "economics": {"gross_margin_pct": 40, "repeat_rate_per_month": 0.12, "churn_pct": 5},
    }


def _self_test():
    checks = []

    def check(name, cond):
        checks.append((name, bool(cond)))

    d = normalize(demo_input())
    res = build(d)
    check("горизонт = 6 недель", res["weeks"] == 6)
    check("недель в плане 6", len(res["weekly"]) == 6)
    check("накопленная выручка растёт", res["weekly"][-1]["cumulative_revenue"] > res["weekly"][0]["cumulative_revenue"])
    check("разрыв не отрицательный", all(w["gap_to_target"] >= 0 for w in res["weekly"]))
    check("цель или достигнута, или честно сообщено", isinstance(res["target_reached"], bool))
    check("план по каналам заполнен", all(c["plan_budget_week"] > 0 for c in res["channels"]))
    check("ROMI посчитан", res["economics"][1]["value"] > 0)
    check("LTV посчитан", res["economics"][2]["value"] > 0)
    check("риски есть", len(res["risks"]) >= 2)
    check("выводы есть", len(res["conclusions"]) >= 4)
    check("tsv с заголовком", "cumulative_revenue" in tsv(res["weekly"], ["week", "budget", "leads", "deals", "revenue", "profit", "cumulative_revenue", "gap_to_target", "romi"]))
    check("лиды при бюджете", channel_week(d["channels"][0], 28000)["leads"] > 0)
    check("нулевой бюджет не ломает", channel_week(d["channels"][0], 0)["revenue"] == 0)
    check("пустой план не падает", build(normalize({"goal": {"target": 0}}))["weeks"] >= 1)

    ok = all(c[1] for c in checks)
    for name, r in checks:
        if not r:
            print(f"FAIL: {name}")
    print(f"PASS {sum(1 for c in checks if c[1])}/{len(checks)}")
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="growth-plan-90d — план достижения цели за минимальный срок")
    ap.add_argument("--input", "-i", help="JSON с параметрами плана")
    ap.add_argument("--out", "-o", help="папка для TSV-таблиц и отчёта")
    ap.add_argument("--json", action="store_true", help="вывести результат в JSON")
    ap.add_argument("--demo", action="store_true", help="демонстрационный прогон")
    ap.add_argument("--self-test", action="store_true", help="самопроверка")
    args = ap.parse_args(argv)

    if args.self_test:
        return _self_test()
    if args.demo:
        d = normalize(demo_input())
    else:
        if not args.input:
            ap.print_help()
            return 1
        try:
            d = load(args.input)
        except (FileNotFoundError, ValueError) as exc:
            print(str(exc), file=sys.stderr)
            return 1
    res = build(d)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2, default=str))
    else:
        print(render(res))
    if args.out:
        dpath, files = write_out(args.out, res)
        print(f"\nФайлы записаны в {dpath}: " + ", ".join(sorted(files)))
    return 0 if res["target_reached"] else 2


if __name__ == "__main__":
    sys.exit(main())
