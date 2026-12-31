#!/usr/bin/env python3
"""market-research-report — сборка итогового отчёта по рынку из результатов других навыков.

Использование:
    python3 market_report.py --competitors comp.json --sizing sizing.json \
        --trends trends.json --pricing pricing.json --plan plan.json --out report/
    python3 market_report.py --competitors comp.json --json
    python3 market_report.py --demo
    python3 market_report.py --self-test

Входы: JSON-выгрузки навыков competitor-deep-dive, market-sizing, demand-trends,
price-positioning, growth-plan-fast (те же структуры, что отдаёт --json).
Любой блок можно не передавать — отчёт соберётся по тому, что есть.

Что делает:
  1) Подтягивает цифры из каждого блока в единую сводную таблицу.
  2) Считает сквозные показатели: разрыв рынка, ценовая позиция, тренд,
     достижимость цели, срок достижения.
  3) Формирует блок выводов и блок рекомендаций с приоритетами.
  4) Пишет report.md (готов к конвертации в PDF) и сводные TSV.
Код выхода: 0 — успех, 1 — ошибка ввода, 3 — нечего собирать.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

BLOCKS = ("competitors", "sizing", "trends", "pricing", "plan")


def fmt(value, digits=0):
    if value is None:
        return "—"
    try:
        v = float(value)
    except (TypeError, ValueError):
        return str(value)
    return f"{v:,.{digits}f}".replace(",", " ").replace(".", ",")


def r2(value):
    try:
        return round(float(value) + 0.0, 2)
    except (TypeError, ValueError):
        return 0.0


def read_json(path):
    p = Path(path).expanduser()
    if not p.is_file():
        raise FileNotFoundError(f"Файл не найден: {p}")
    try:
        return json.loads(p.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"{p.name}: не является JSON — {exc}") from exc


def load_block(name, path):
    """Прочитать блок; вернуть (данные, флаг_ошибки)."""
    if not path:
        return None, None
    try:
        return read_json(path), None
    except (FileNotFoundError, ValueError) as exc:
        return None, str(exc)


def summarize(comp, sizing, trends, pricing, plan):
    """Сводная таблица: показатель | значение | источник."""
    rows = []

    def add(metric, value, unit, source):
        rows.append({"metric": metric, "value": value, "unit": unit, "source": source})

    if sizing:
        add("TAM (полный рынок)", r2(sizing.get("tam")), "₽/год", "market-sizing")
        add("SAM (достижимый рынок)", r2(sizing.get("sam")), "₽/год", "market-sizing")
        add("SOM (целевой объём)", r2(sizing.get("som")), "₽/год", "market-sizing")
        add("SOM в месяц", r2(sizing.get("som_month")), "₽/мес", "market-sizing")
    if comp:
        comps = comp.get("competitors") or []
        if comps:
            top = max(comps, key=lambda c: r2(c.get("revenue_total")))
            add("Конкурентов в анализе", len(comps), "шт", "competitor-deep-dive")
            add("Лидер по выручке", top.get("name", "—"), "", "competitor-deep-dive")
            add("Выручка лидера", r2(top.get("revenue_total")), "за период", "competitor-deep-dive")
            add("Доля лидера", r2(top.get("share_pct")), "%", "competitor-deep-dive")
            med = comp.get("medians") or {}
            add("Медиана рынка: выручка", r2(med.get("revenue")), "за период", "competitor-deep-dive")
            add("Медиана рынка: цена", r2(med.get("price")), "", "competitor-deep-dive")
    if trends:
        add("Направление тренда", trends.get("direction", "—"), "", "demand-trends")
        add("Изменение тренда за период", r2(trends.get("slope_per_period")), "за период", "demand-trends")
        add("Суммарный рост ряда", r2(trends.get("growth_total_pct")), "%", "demand-trends")
        add("Волатильность", r2(trends.get("volatility_pct")), "%", "demand-trends")
        if trends.get("forecast_next") is not None:
            add("Прогноз на след. период", r2(trends.get("forecast_next")), "", "demand-trends")
    if pricing:
        add("Медианная цена рынка", r2(pricing.get("median_price")), "", "price-positioning")
        add("Разброс цен", r2(pricing.get("price_spread_pct")), "%", "price-positioning")
        add("Наша цена", r2(pricing.get("our_price")), "", "price-positioning")
        add("Наш ценовой индекс (медиана=100)", r2(pricing.get("our_index")), "", "price-positioning")
        add("Рекомендуемая цена", r2(pricing.get("recommended_price")), "", "price-positioning")
    if plan:
        add("Цель", r2(plan.get("target")), plan.get("goal_metric", ""), "growth-plan-fast")
        add("Текущая выручка в неделю", r2(plan.get("current_weekly_revenue")), "₽/нед", "growth-plan-fast")
        add("Прогноз выручки за горизонт", r2(plan.get("forecast_total", plan.get("target"))), "₽", "growth-plan-fast")
        add("Бюджет на горизонт", r2(plan.get("budget_total")), "₽", "growth-plan-fast")
        econ = {e.get("metric"): e.get("value") for e in plan.get("economics") or []}
        add("ROMI", r2(econ.get("ROMI")), "×", "growth-plan-fast")
        add("LTV/CAC", r2(econ.get("LTV/CAC")), "×", "growth-plan-fast")
        add("Цель достигнута", "да" if plan.get("target_reached") else "нет", "", "growth-plan-fast")
    return rows


def findings(comp, sizing, trends, pricing, plan):
    out = []
    if sizing and comp:
        sam = r2(sizing.get("sam"))
        som = r2(sizing.get("som"))
        out.append(
            f"Слои рынка: TAM {fmt(r2(sizing.get('tam')))} ₽/год, SAM {fmt(sam)} ₽/год "
            f"({fmt(sam / r2(sizing.get('tam')) * 100 if r2(sizing.get('tam')) else 0, 1)}% от TAM), "
            f"SOM {fmt(som)} ₽/год ({fmt(som / sam * 100 if sam else 0, 2)}% от SAM)."
        )
        med_rev = r2((comp.get("medians") or {}).get("revenue"))
        if med_rev and som > 0:
            med_year = med_rev * 12
            if 0.05 <= med_year / som <= 20:
                ratio = som / med_year if med_year else 0
                out.append(
                    f"Целевой объём SOM ({fmt(som)} ₽/год) — это {fmt(ratio * 100, 1)}% от медианной "
                    f"годовой выручки одного игрока рынка ({fmt(med_year)} ₽). "
                    + ("Доля реалистична при текущей модели продаж." if ratio <= 1 else
                       "Доля требует кратного роста — либо снижения цели, либо усиления каналов.")
                )
            else:
                out.append("Масштаб выручки конкурентов и SOM из разных выгрузок несопоставим "
                           "(разные единицы и периоды) — сравнивайте их только внутри одного набора данных.")
    if trends:
        direction = trends.get("direction")
        vol = r2(trends.get("volatility_pct"))
        out.append(
            f"Спрос {direction}: изменение {fmt(trends.get('slope_per_period'), 2)} за период, "
            f"суммарно {fmt(trends.get('growth_total_pct'))}% при волатильности {fmt(vol)}%. "
            + ("Рынок растёт — масштабирование оправдано." if direction == "растёт" else
               "Рынок стагнирует — ставка на эффективность, а не на объём.")
        )
    if pricing:
        idx = r2(pricing.get("our_index"))
        rec = r2(pricing.get("recommended_price"))
        our = r2(pricing.get("our_price"))
        if our and rec:
            delta = (rec - our) / our * 100.0
            out.append(
                f"Ценовая позиция: индекс {fmt(idx)} (медиана = 100), маржа {fmt(pricing.get('our_margin_pct'))}%. "
                f"Рекомендуемая цена {fmt(rec)} — это {fmt(delta)}% к текущей. "
                + ("Подъём цены не требует падения объёма." if delta <= 10 else
                   "Подъём выше 10% потребует подтверждения спросом.")
            )
    if plan:
        reached = plan.get("target_reached")
        week = plan.get("weeks_to_target")
        concl = plan.get("conclusions") or []
        if reached:
            out.append(f"Цель достигается на {week}-й неделе при бюджете "
                       f"{fmt(sum(w.get('budget', 0) for w in plan.get('weekly') or []))} ₽.")
        else:
            out.append("В заданный срок цель не закрывается при текущих CAC, конверсии и бюджете.")
        for c in concl[:2]:
            if c and c not in out:
                out.append(c)
    if not out:
        out.append("Сведённых данных пока недостаточно: добавьте блоки конкурентов, объёма рынка и плана.")
    return out


def recommendations(comp, sizing, trends, pricing, plan):
    recs = []

    def add(priority, action, why):
        recs.append({"priority": priority, "action": action, "why": why})

    p = 1
    if plan and not plan.get("target_reached"):
        add(p, "Сократить срок достижения цели: сначала перераспределить бюджет в канал с лучшим ROMI, "
               "параллельно поднять конверсию воронки; бюджет наращивать только после проверки окупаемости.",
            "Прогноз не закрывает цель в заданный срок.")
        p += 1
    if pricing:
        rec = r2(pricing.get("recommended_price"))
        our = r2(pricing.get("our_price"))
        if rec and our and abs(rec - our) / our > 0.02:
            add(p, f"Скорректировать цену с {fmt(our)} до {fmt(rec)}: индекс к медиане рынка "
                   f"{fmt(pricing.get('our_index'))} при марже {fmt(pricing.get('our_margin_pct'))}%.",
                "Цена отличается от расчётной по марже.")
            p += 1
        gaps = pricing.get("gaps") or []
        wide = max(gaps, key=lambda g: r2(g.get("width_pct"))) if gaps else None
        if wide and r2(wide.get("width_pct")) > 15:
            add(p, f"Использовать ценовую дыру {fmt(wide.get('from'))}–{fmt(wide.get('to'))}: "
                   f"в этом интервале нет конкурентов, вход дешевле.",
                "Пустой ценовой сегмент — окно возможности.")
            p += 1
    if trends:
        direction = trends.get("direction")
        if direction == "растёт":
            add(p, "Закрепить рост: зафиксировать бюджет на 4–6 недель вперёд и мониторить "
                   "фактический спрос против прогноза тренда.",
                "Тренд положительный — спрос опережает предложение.")
            p += 1
        else:
            add(p, "Сделать ставку на конверсию и средний чек вместо расширения охвата: рынок не растёт.",
                "Тренд не даёт роста объёма за счёт бюджета.")
            p += 1
    if comp:
        comps = comp.get("competitors") or []
        weak = [c for c in comps if r2(c.get("dev_revenue_pct")) < -20]
        if weak:
            add(p, "Закрыть разрыв с рынком по слабым игрокам: их выручка ниже медианы более чем на 20% — "
                   "там свободный объём при вашем уровне бюджета.",
                "Свободная доля рынка.")
            p += 1
    if sizing:
        add(p, f"Держать SOM {fmt(sizing.get('som'))} ₽/год как рабочую цель и декомпозировать по каналам "
               f"ежемесячно: SOM/мес = {fmt(sizing.get('som_month'))} ₽.",
            "Цель без декомпозиции не контролируется.")
        p += 1
    add(p, "Пересчитать план на свежих данных через 4 недели: CAC и конверсия — самые быстро меняющиеся "
           "допущения модели.", "Модель чувствительна к стоимости лида.")
    return recs


def risks(comp, sizing, trends, pricing, plan):
    out = []
    if plan:
        out.extend(plan.get("risks") or [])
    if pricing and r2(pricing.get("price_spread_pct")) > 60:
        out.append("Широкий разброс цен (>60%) означает слабое позиционирование рынка: "
                   "клиент выбирает по цене и скорости, а не по продукту.")
    if trends and r2(trends.get("volatility_pct")) > 25:
        out.append("Высокая волатильность спроса (>25%): плановые цифры стоит закладывать с запасом 20–30%.")
    if sizing and not sizing:
        out.append("Объём рынка не рассчитан — решения по доле принимаются без базы.")
    if not out:
        out.append("Явных рисков по вводным не выявлено; остаточная неопределённость — в допущениях моделей.")
    return out


def build(comp, sizing, trends, pricing, plan, meta):
    summary = summarize(comp, sizing, trends, pricing, plan)
    concl = findings(comp, sizing, trends, pricing, plan)
    recs = recommendations(comp, sizing, trends, pricing, plan)
    rsk = risks(comp, sizing, trends, pricing, plan)
    title = meta.get("title") or (sizing.get("market") if sizing else "Анализ рынка")
    return {
        "title": title,
        "meta": meta,
        "summary": summary,
        "findings": concl,
        "recommendations": recs,
        "risks": rsk,
        "blocks_present": [b for b, v in (("competitors", comp), ("sizing", sizing), ("trends", trends),
                                          ("pricing", pricing), ("plan", plan)) if v],
    }


def render(res):
    out = [f"# {res['title']}", ""]
    out.append("Отчёт по анализу рынка. Блоки: " + (", ".join(res["blocks_present"]) or "нет данных") + ".")
    out.append("")
    out.append("## Сводная таблица")
    out.append("")
    out.append("| Показатель | Значение | Ед. | Источник |")
    out.append("|---|---|---|---|")
    for r in res["summary"]:
        val = r["value"]
        out.append(f"| {r['metric']} | {fmt(val, 2) if isinstance(val, float) else val} | {r['unit']} | {r['source']} |")
    out.append("")
    out.append("## Выводы")
    out.append("")
    for c in res["findings"]:
        out.append(f"- {c}")
    out.append("")
    out.append("## Рекомендации")
    out.append("")
    out.append("| # | Действие | Почему |")
    out.append("|---|---|---|")
    for i, r in enumerate(res["recommendations"], start=1):
        out.append(f"| {i} | {r['action']} | {r['why']} |")
    out.append("")
    out.append("## Риски и допущения")
    out.append("")
    for r in res["risks"]:
        out.append(f"- {r}")
    out.append("")
    out.append("## Примечание о данных")
    out.append("")
    out.append("Все цифры получены из переданных выгрузок навыков анализа. "
               "Прогнозы линейны и не учитывают сезонность и насыщение каналов; "
               "перед внешним использованием проверьте допущения по свежим данным.")
    out.append("")
    return "\n".join(out)


def tsv(rows, header):
    lines = ["\t".join(header)]
    for r in rows:
        lines.append("\t".join(str(r.get(h, "")) for h in header))
    return "\n".join(lines) + "\n"


def write_out(out_dir, res):
    d = Path(out_dir).expanduser()
    d.mkdir(parents=True, exist_ok=True)
    files = {
        "summary.tsv": tsv(res["summary"], ["metric", "value", "unit", "source"]),
        "recommendations.tsv": tsv(res["recommendations"], ["priority", "action", "why"]),
        "findings.tsv": tsv([{"finding": c} for c in res["findings"]], ["finding"]),
        "risks.tsv": tsv([{"risk": r} for r in res["risks"]], ["risk"]),
        "report.md": render(res),
    }
    for name, content in files.items():
        (d / name).write_text(content, encoding="utf-8")
    return d, list(files)


def demo_blocks():
    comp = {
        "competitors": [
            {"name": "Альфа", "revenue_total": 1200, "share_pct": 28.4, "growth_pct": 12.0},
            {"name": "Бета", "revenue_total": 980, "share_pct": 19.1, "growth_pct": 3.0},
            {"name": "Гамма", "revenue_total": 760, "share_pct": 14.2, "growth_pct": 6.5},
        ],
        "medians": {"revenue": 980, "price": 140},
    }
    sizing = {"market": "сегмент услуг", "tam": 14280000000, "sam": 5355000000, "som": 160650000,
              "som_month": 13387500}
    trends = {"direction": "растёт", "slope_per_period": 9.4, "growth_total_pct": 118.3,
              "volatility_pct": 12.4, "forecast_next": 214.0}
    pricing = {"median_price": 132, "price_spread_pct": 44.0, "our_price": 128, "our_index": 96.9,
               "our_margin_pct": 25.0, "recommended_price": 128, "gaps": [{"from": 115, "to": 132, "width_pct": 12.9}]}
    plan = {
        "goal_metric": "revenue", "target": 900000, "target_reached": True, "weeks_to_target": 5,
        "current_weekly_revenue": 180000,
        "weekly": [{"week": 1, "budget": 45000, "revenue": 190000, "cumulative_revenue": 190000}],
        "economics": [{"metric": "ROMI", "value": 4.2}, {"metric": "LTV/CAC", "value": 5.6}],
        "conclusions": ["Цель закрывается на 5-й неделе при бюджете 245 000 ₽."],
        "risks": ["Фактический CAC может отличаться от планового."],
    }
    return comp, sizing, trends, pricing, plan


def _self_test():
    checks = []

    def check(name, cond):
        checks.append((name, bool(cond)))

    comp, sizing, trends, pricing, plan = demo_blocks()
    res = build(comp, sizing, trends, pricing, plan, {"title": "Тест"})
    check("сводная таблица не пуста", len(res["summary"]) > 8)
    check("выводы есть", len(res["findings"]) >= 3)
    check("рекомендации есть", len(res["recommendations"]) >= 3)
    check("риски есть", len(res["risks"]) >= 1)
    check("блоки отмечены", len(res["blocks_present"]) == 5)
    check("markdown не пуст", "# Тест" in render(res))
    check("tsv сводной есть", "metric" in tsv(res["summary"], ["metric", "value", "unit", "source"]))
    check("tsv рекомендаций есть", "action" in tsv(res["recommendations"], ["priority", "action", "why"]))
    check("частичный ввод работает", build(None, sizing, None, None, None, {})["blocks_present"] == ["sizing"])
    check("пустой ввод не падает", build(None, None, None, None, None, {})["recommendations"] != [])
    check("fmt числа", fmt(1234.5, 1) == "1 234,5")
    check("fmt None", fmt(None) == "—")
    check("r2 на мусоре", r2("нет") == 0.0)

    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp) / "rep"
        d2, files = write_out(str(d), res)
        check("файлы записаны", (d2 / "report.md").is_file() and "summary.tsv" in files)

    ok = all(c[1] for c in checks)
    for name, r in checks:
        if not r:
            print(f"FAIL: {name}")
    print(f"PASS {sum(1 for c in checks if c[1])}/{len(checks)}")
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="market-research-report — сборка итогового отчёта по рынку")
    ap.add_argument("--competitors", help="JSON выгрузки competitor-deep-dive")
    ap.add_argument("--sizing", help="JSON выгрузки market-sizing")
    ap.add_argument("--trends", help="JSON выгрузки demand-trends")
    ap.add_argument("--pricing", help="JSON выгрузки price-positioning")
    ap.add_argument("--plan", help="JSON выгрузки growth-plan-fast")
    ap.add_argument("--title", help="заголовок отчёта")
    ap.add_argument("--out", "-o", help="папка для отчёта и TSV")
    ap.add_argument("--json", action="store_true", help="вывести результат в JSON")
    ap.add_argument("--demo", action="store_true", help="демонстрационный прогон")
    ap.add_argument("--self-test", action="store_true", help="самопроверка")
    args = ap.parse_args(argv)

    if args.self_test:
        return _self_test()
    errors = []
    if args.demo:
        comp, sizing, trends, pricing, plan = demo_blocks()
    else:
        if not any([args.competitors, args.sizing, args.trends, args.pricing, args.plan]):
            ap.print_help()
            return 1
        comp, e = load_block("competitors", args.competitors)
        if e:
            errors.append(e)
        sizing, e = load_block("sizing", args.sizing)
        if e:
            errors.append(e)
        trends, e = load_block("trends", args.trends)
        if e:
            errors.append(e)
        pricing, e = load_block("pricing", args.pricing)
        if e:
            errors.append(e)
        plan, e = load_block("plan", args.plan)
        if e:
            errors.append(e)
        if not any([comp, sizing, trends, pricing, plan]):
            print("; ".join(errors) or "Нет данных для отчёта.", file=sys.stderr)
            return 3
    meta = {"title": args.title} if args.title else {}
    res = build(comp, sizing, trends, pricing, plan, meta)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2, default=str))
    else:
        print(render(res))
    if args.out:
        dpath, files = write_out(args.out, res)
        print(f"\nФайлы записаны в {dpath}: " + ", ".join(sorted(files)))
    for err in errors:
        print(f"Пропущен блок: {err}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
