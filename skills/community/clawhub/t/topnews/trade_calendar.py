# -*- coding: utf-8 -*-
"""A 股休市日判定与年度维护：轻量本地日历，零网络、零额外依赖。

数据来自 trade_calendar.json，支持多年份（schema v2），兼容旧单年份格式。
关键口径：A 股周末休市，调休上班的周六/周日仍然不开市（交易所公告明确列为「周末休市」）。

年度维护规则（每年固定动作）：
  - 每年 12 月进入提醒窗口，12-31 为下一年度日历录入截止日；
  - 下一年缺失或为推导数据（provisional）时，needs_update=True，简报 warnings 会提示；
  - 拿到交易所正式公告后用 --upsert-year 覆盖，并把 provisional 去掉。

维护命令：
  py -3 trade_calendar.py --check
  py -3 trade_calendar.py --validate
  py -3 trade_calendar.py --upsert-year 2027 --holidays "2027-01-01,..." \
      --makeup "2027-01-31,..." --source "上交所公告..." --source-url "https://..."
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import date, datetime
from typing import Any, Dict, List, Optional

_SKILL_ROOT = os.path.dirname(os.path.abspath(__file__))
_CALENDAR_PATH = os.path.join(_SKILL_ROOT, "trade_calendar.json")

# 年度维护窗口：每年 12 月提醒，12-31 截止
UPDATE_MONTH = 12
UPDATE_DAY = 31
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _load_raw() -> Dict[str, Any]:
    """日历文件缺失/损坏时返回空表，调用方按星期规则降级。"""
    try:
        with open(_CALENDAR_PATH, "r", encoding="utf-8") as fh:
            data = json.load(fh)
            return data if isinstance(data, dict) else {}
    except Exception:  # noqa: BLE001 - 降级优先于中断简报
        return {}


def _save_raw(data: Dict[str, Any]) -> None:
    with open(_CALENDAR_PATH, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
        fh.write("\n")


def _year_entry(data: Dict[str, Any], year: int) -> Dict[str, Any]:
    """取指定年度条目；自动兼容旧单年份结构。"""
    years = data.get("years")
    if isinstance(years, dict):
        entry = years.get(str(year))
        return entry if isinstance(entry, dict) else {}
    if int(data.get("year") or 0) == year:
        return data
    return {}


def _all_years(data: Dict[str, Any]) -> List[int]:
    years = data.get("years")
    if isinstance(years, dict):
        out: List[int] = []
        for key, value in years.items():
            try:
                if isinstance(value, dict):
                    out.append(int(key))
            except (TypeError, ValueError):
                continue
        return sorted(out)
    value = data.get("year")
    return [int(value)] if value else []


def holidays_for(year: int) -> List[str]:
    return list(_year_entry(_load_raw(), year).get("holidays") or [])


def is_trading_day(now: Optional[datetime] = None) -> bool:
    """是否为 A 股交易日；该年日历不可用时仅按星期判断。"""
    day = now or datetime.now()
    if day.weekday() >= 5:
        return False  # 周末含调休上班日，交易所均不开市
    return day.strftime("%Y-%m-%d") not in set(holidays_for(day.year))


def coverage_status(now: Optional[datetime] = None) -> Dict[str, Any]:
    """年度覆盖状态：下一年是否已确认、是否进入维护窗口、剩余天数。"""
    day = now or datetime.now()
    data = _load_raw()
    next_year = day.year + 1
    entry = _year_entry(data, next_year)
    if entry:
        status = "provisional" if entry.get("provisional") else "confirmed"
    else:
        status = "missing"

    in_window = day.month >= UPDATE_MONTH
    deadline = date(day.year, UPDATE_MONTH, UPDATE_DAY)
    remaining = max(0, (deadline - date(day.year, day.month, day.day)).days)
    needs_update = in_window and status != "confirmed"

    if status == "missing":
        message = f"{next_year} 年休市安排未录入；请于 {UPDATE_MONTH:02d}-{UPDATE_DAY:02d} 前完成更新"
    elif status == "provisional":
        message = f"{next_year} 年为推导数据，待交易所正式公告确认后覆盖"
    else:
        message = f"{next_year} 年日历已确认，无需更新"

    return {
        "current_year": day.year,
        "covered_years": _all_years(data),
        "next_year": next_year,
        "next_year_status": status,
        "in_update_window": in_window,
        "deadline": deadline.isoformat(),
        "days_remaining": remaining,
        "needs_update": needs_update,
        "message": message,
        "updated_at": data.get("updated_at"),
    }


def calendar_status(now: Optional[datetime] = None) -> Dict[str, Any]:
    """返回日历可用性、交易日判定、可读原因及年度维护提示。"""
    day = now or datetime.now()
    data = _load_raw()
    entry = _year_entry(data, day.year)
    available = bool(entry)
    trading = is_trading_day(day)
    date_str = day.strftime("%Y-%m-%d")

    if day.weekday() >= 5:
        reason = "周末休市（含调休上班日，A股不开市），已按周末模板处理"
    elif not trading and available:
        reason = f"法定节假日休市（{date_str}），已切换为节假日复盘模板；数据截止节前最后交易日"
    elif not available:
        reason = f"{day.year} 年交易日历缺失，仅按星期判断（法定节假日可能漏判）；请尽快补录"
    else:
        reason = "交易日"

    cov = coverage_status(day)
    if cov["needs_update"]:
        reason += f"；年度维护提醒：{cov['message']}"

    return {
        "available": available,
        "date": date_str,
        "year": day.year,
        "is_trading_day": trading,
        "reason": reason,
        "source": entry.get("source"),
        "covered_years": cov["covered_years"],
        "next_year": cov["next_year"],
        "next_year_status": cov["next_year_status"],
        "needs_update": cov["needs_update"],
        "coverage_message": cov["message"],
        "deadline": cov["deadline"],
        "days_remaining": cov["days_remaining"],
    }


def validate_calendar(now: Optional[datetime] = None) -> Dict[str, Any]:
    """校验结构、年份归属、来源完整性与年度覆盖情况。"""
    data = _load_raw()
    issues: List[str] = []
    years = _all_years(data)
    if not years:
        issues.append("日历文件为空或无有效年度数据")
    for year in years:
        entry = _year_entry(data, year)
        holidays = entry.get("holidays") or []
        if not isinstance(holidays, list) or not holidays:
            issues.append(f"{year}: holidays 为空")
        else:
            for value in holidays:
                if not isinstance(value, str) or not _DATE_RE.match(value):
                    issues.append(f"{year}: 非法日期 {value!r}")
                elif not value.startswith(f"{year}-"):
                    issues.append(f"{year}: 日期跨年 {value}")
        if not entry.get("source"):
            issues.append(f"{year}: 缺少 source 来源说明")
        if entry.get("provisional"):
            issues.append(f"{year}: 推导数据，待交易所公告确认")

    cov = coverage_status(now)
    if cov["in_update_window"] and cov["next_year_status"] != "confirmed":
        issues.append(cov["message"])

    return {
        "ok": not issues,
        "schema_version": data.get("schema_version"),
        "years": years,
        "updated_at": data.get("updated_at"),
        "next_review": data.get("next_review"),
        "coverage": cov,
        "issues": issues,
    }


def upsert_year(
    year: int,
    holidays: List[str],
    makeup_workdays: Optional[List[str]] = None,
    source: str = "",
    source_url: str = "",
    note: str = "",
    provisional: bool = False,
) -> Dict[str, Any]:
    """写入或覆盖指定年度数据。正式公告确认后应传 provisional=False。"""
    if year < 2000 or year > 2100:
        raise ValueError(f"年份超出合理范围：{year}")
    bad = [d for d in holidays if not (isinstance(d, str) and _DATE_RE.match(d) and d.startswith(f"{year}-"))]
    if bad:
        raise ValueError(f"holidays 含非法或跨年日期：{bad}")
    if not source:
        raise ValueError("source 不能为空，必须标注公告来源")

    data = _load_raw()
    data.setdefault("years", {})[str(year)] = {
        "source": source,
        "source_url": source_url,
        "holidays": sorted(set(holidays)),
        "makeup_workdays_not_trading": sorted(set(makeup_workdays or [])),
        "provisional": provisional,
        "note": note,
    }
    data["schema_version"] = 2
    data["updated_at"] = datetime.now().strftime("%Y-%m-%d")
    data["next_review"] = f"{year + 1}-{UPDATE_MONTH:02d}-{UPDATE_DAY:02d}"
    _save_raw(data)
    return {"year": year, "holidays": len(set(holidays)), "provisional": provisional, "saved_to": _CALENDAR_PATH}


def _split_arg(value: Optional[str]) -> List[str]:
    if not value:
        return []
    return [item.strip() for item in value.split(",") if item.strip()]


def _main(argv: Optional[List[str]] = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    except Exception:  # noqa: BLE001
        pass

    parser = argparse.ArgumentParser(description="A 股交易日历：查询覆盖状态、校验、录入下一年度")
    parser.add_argument("--check", action="store_true", help="输出当前判定与年度覆盖状态（JSON）")
    parser.add_argument("--validate", action="store_true", help="校验日历结构与年度覆盖（JSON）")
    parser.add_argument("--upsert-year", type=int, metavar="YEAR", help="写入/覆盖指定年度休市安排")
    parser.add_argument("--holidays", help="休市日期，逗号分隔，格式 YYYY-MM-DD")
    parser.add_argument("--makeup", help="调休上班但 A 股休市的周末日期，逗号分隔")
    parser.add_argument("--source", help="公告来源说明（必填）")
    parser.add_argument("--source-url", help="公告链接")
    parser.add_argument("--note", help="备注")
    parser.add_argument("--provisional", action="store_true", help="标记为推导数据，待官方公告确认")
    args = parser.parse_args(argv)

    if args.upsert_year:
        try:
            result = upsert_year(
                args.upsert_year,
                _split_arg(args.holidays),
                _split_arg(args.makeup),
                args.source or "",
                args.source_url or "",
                args.note or "",
                args.provisional,
            )
        except ValueError as exc:
            print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2))
            return 2
        print(json.dumps({"ok": True, **result}, ensure_ascii=False, indent=2))
        return 0

    if args.validate:
        result = validate_calendar()
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result["ok"] else 1

    result = {
        "calendar": calendar_status(),
        "coverage": coverage_status(),
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
