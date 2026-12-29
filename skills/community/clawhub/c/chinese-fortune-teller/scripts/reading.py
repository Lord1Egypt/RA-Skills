#!/usr/bin/env python3
"""Print the Qimen chart and the values the reading templates need. Runs offline."""
import argparse
import asyncio
import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "engine"))

try:
    import sxtwl  # noqa: F401  (calendar library the chart is built on)
except ImportError:
    sys.exit("Missing dependency. Install it with: pip install sxtwl")

from bazi_compat import day_master_element
from flat_pan import flat_pan
from formatting import _format_pan_for_detailed_analysis, _generate_luck_cycle_mapping, _zodiac_for_branch
from palace_facts import Chart, luck_start
from qimen_scorer import compute_energy_scores
from utils.plum_blossom import calculate_hexagrams

YANG_STEMS = "甲丙戊庚壬"


def build(at: datetime, gender: str | None, lang: str, from_year: int | None = None) -> dict:
    pan = asyncio.run(flat_pan(at))
    is_zh = lang == "zh"
    year, month, day, hour = pan["干支"].split()
    scores = compute_energy_scores(pan)
    chart = Chart(pan, is_zh)
    values = {
        "time": at.strftime("%Y-%m-%d %H:%M"),
        "bazi": f"年柱〔{year}〕、月柱〔{month}〕、日柱〔{day}〕、時柱〔{hour}〕",
        "zodiac": _zodiac_for_branch(year[1], is_zh),
        "element": day_master_element(pan["干支"]),
        "pan_summary": f"{pan['排局']} · {pan['節氣']}",
        "palace_scores": [
            {**{k: s[k] for k in ("palace", "direction", "score", "door", "star", "god", "patterns")},
             **chart.status.get(s["palace"], {})} for s in scores
        ],
        "key_palaces": chart.key_palaces(),
        "hexagrams": calculate_hexagrams(at),
        "pan_details": _format_pan_for_detailed_analysis(pan),
    }
    if gender:
        yang = year[0] in YANG_STEMS
        forward = yang == (gender == "male")  # 陽男陰女順行，陰男陽女逆行
        start_age, start_month = luck_start(at, forward)
        kind = ("陽" if yang else "陰") + ("男" if gender == "male" else "女")
        values.update(
            gender=gender if not is_zh else {"male": "男", "female": "女"}[gender],
            birth_year=at.year,
            year_yin_yang=f"{year[0]}（{kind}）",
            start_age=start_age,
            luck_start=start_month,
            luck_direction=("順行" if forward else "逆行") if is_zh else ("forward (順行)" if forward else "backward (逆行)"),
            age_stages=chart.age_stages(),
            luck_pillars=chart.luck_pillars(forward, at.year, max(1, round(start_age))),
            annual=chart.annual(from_year or datetime.now().year),
            year_mapping=_generate_luck_cycle_mapping(
                birth_year=at.year, birth_branch=year[1], start_age=start_age, is_zh=is_zh),
        )
    return values


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--at", help='"YYYY-MM-DD HH:MM" local time; a birth time or a moment. Default: now.')
    parser.add_argument("--gender", choices=("male", "female"), help="Adds the life-cycle values for birth charts.")
    parser.add_argument("--from-year", type=int, help="First of the ten years in `annual`. Default: this year.")
    parser.add_argument("--lang", choices=("zh", "en"), default="en")
    args = parser.parse_args()
    try:
        at = datetime.strptime(args.at, "%Y-%m-%d %H:%M") if args.at else datetime.now()
    except ValueError:
        parser.error('--at must look like "1990-05-15 14:30"')
    print(json.dumps(build(at, args.gender, args.lang, args.from_year), ensure_ascii=False, indent=1, default=str))


if __name__ == "__main__":
    main()
