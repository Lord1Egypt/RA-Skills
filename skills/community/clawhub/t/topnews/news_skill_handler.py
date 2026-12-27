# -*- coding: utf-8 -*-
"""topnews 舆情分析技能入口。

Actions:
  run_now       - 完整执行：采集→分析→生成简报→推送（按当前时间自动选择时段）
  pre_market    - 盘前分析（05:00-09:30）
  intraday      - 盘中分析（09:30-15:00）
  midday        - 午盘分析（11:30-13:00）
  after_market  - 盘后分析（15:00-次日盘前）
  weekend       - 周末分析
  holiday       - 假日分析
  collect       - 仅采集原始数据，返回 JSON
  help          - 返回可用 actions 列表
"""
from __future__ import annotations

import argparse
import asyncio
import importlib
import json
import logging
import os
import re
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

SKILL_ROOT = os.path.dirname(os.path.abspath(__file__))
if SKILL_ROOT not in sys.path:
    sys.path.insert(0, SKILL_ROOT)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    stream=sys.stderr,
)
logger = logging.getLogger("topnews.skill")

VERSION = "10.3.0"

# 版本单一事实源：新增版本时只需改此处，--version 会比对其余文件并在必要时报告不一致
VERSION_FILES = ("SKILL.md", "skill.json", "_meta.json", "_skillhub_meta.json")

# 依赖自检清单：(模块, pip 名, 版本约束, 是否必需)。
# apscheduler 仅 `--schedule` 定时模式使用，普通 --now/--period 运行不需要，标为可选，
# 避免缺它时把 ready 误判为 False。
REQUIRED_DEPS = [
    ("httpx", "httpx", "httpx>=0.27.0", True),
    ("dotenv", "python-dotenv", "python-dotenv>=1.0.1", True),
    ("apscheduler", "apscheduler", "apscheduler>=3.10.4", False),
]


def _audit_versions() -> dict:
    """读取磁盘上所有版本源，与内存 VERSION 比对，返回一致性报告。

    某些版本文件（如 _skillhub_meta.json）为平台专有，源目录中不存在属正常情况，
    视为"跳过"而非"不一致"；仅对实际存在的文件判定一致性。
    """
    sources = {"news_skill_handler.py": VERSION}
    skipped = []
    for name in VERSION_FILES:
        path = os.path.join(SKILL_ROOT, name)
        if not os.path.exists(path):
            skipped.append(name)
            continue
        try:
            with open(path, "r", encoding="utf-8") as fh:
                text = fh.read()
            if name == "SKILL.md":
                m = re.search(r'^version:\s*["\']?([0-9][^"\'\s]*)', text, re.MULTILINE)
                found = m.group(1) if m else None
            else:
                found = json.loads(text).get("version")
        except Exception as exc:  # noqa: BLE001
            found = f"<读取失败: {exc}>"
        sources[name] = found
    mismatches = {k: v for k, v in sources.items() if v != VERSION}
    # 文档漂移检查：版本号一致但说明文字陈旧时同样计入不一致
    doc_checks = {}
    skill_md = os.path.join(SKILL_ROOT, "SKILL.md")
    if os.path.exists(skill_md):
        with open(skill_md, "r", encoding="utf-8") as fh:
            md_text = fh.read()
        expected_header = f"## 简报结构（{VERSION}）"
        doc_checks["SKILL.md#简报结构"] = (
            "OK" if expected_header in md_text else f"期望包含：{expected_header}"
        )
    import ast

    with open(__file__, "r", encoding="utf-8") as fh:
        src_text = fh.read()
    module_doc = ast.get_docstring(ast.parse(src_text)) or ""
    doc_checks["news_skill_handler.py#盘前时段注释"] = (
        "OK"
        if "pre_market    - 盘前分析（05:00-09:30）" in module_doc
        else "期望：pre_market 注释为 05:00-09:30"
    )
    mismatches.update({k: v for k, v in doc_checks.items() if v != "OK"})
    return {
        "authoritative": VERSION,
        "sources": sources,
        "skipped": skipped,
        "doc_checks": doc_checks,
        "consistent": not mismatches,
        "mismatches": mismatches,
    }


def _check_dependencies() -> dict:
    """逐项检测运行时依赖与 westock CLI，缺项返回具体安装命令而非崩溃。

    必需依赖（httpx / python-dotenv）缺失 → ready=False；
    可选依赖（apscheduler，仅 --schedule 定时模式需要）缺失 → ready 仍为 True，
    单独列入 missing_optional 并附安装命令。
    """
    items = []
    required_specs = [spec for _, _, spec, req in REQUIRED_DEPS if req]
    pip_required = "py -3 -m pip install httpx python-dotenv"
    pip_optional = "py -3 -m pip install apscheduler"
    for module, pip_name, spec, required in REQUIRED_DEPS:
        try:
            mod = importlib.import_module(module)
            ver = getattr(mod, "__version__", None)
            if ver is None:
                try:
                    from importlib.metadata import version as dist_version

                    ver = dist_version(pip_name)
                except Exception:  # noqa: BLE001
                    ver = "已安装"
            items.append({"name": module, "ok": True, "required": required, "detail": str(ver), "install": None})
        except Exception as exc:  # noqa: BLE001
            hint_cmd = pip_required if required else pip_optional
            note = "" if required else "（仅 py -3 main.py --schedule 定时模式需要）"
            items.append({
                "name": module,
                "ok": False,
                "required": required,
                "detail": f"缺失或无法导入：{exc}",
                "install": f"{hint_cmd}   # 需要 {spec}{note}",
            })
    westock = shutil.which("westock")
    items.append({
        "name": "westock",
        "ok": bool(westock),
        "required": False,
        "detail": westock or "未找到；免费微结构源将自动跳过（不影响核心简报）",
        "install": "下载 westock CLI 并加入 PATH（可选）",
    })
    missing_required = [i["name"] for i in items if i.get("required") and not i["ok"]]
    missing_optional = [i["name"] for i in items if not i.get("required") and not i["ok"] and i["name"] != "westock"]
    hint = None
    if missing_required:
        hint = f"{pip_required}   # 必需，满足 {', '.join(required_specs)}"
    elif missing_optional:
        hint = f"{pip_optional}   # 可选，仅 --schedule 定时模式需要"
    try:
        from trade_calendar import coverage_status

        calendar = coverage_status()
    except Exception as exc:  # noqa: BLE001 - 日历检查失败不影响依赖结论
        calendar = {"needs_update": False, "message": f"交易日历模块不可用：{exc}"}
    return {
        "ready": not missing_required,
        "items": items,
        "missing_required": missing_required,
        "missing_optional": missing_optional,
        "install_hint": hint,
        "calendar": calendar,
    }


PERIOD_MAP = {
    "run_now": "auto",
    "pre_market": "pre_market",
    "intraday": "intraday",
    "midday": "midday",
    "after_market": "after_market",
    "weekend": "weekend",
    "holiday": "holiday",
}

PERIOD_INFO = {
    "pre_market": {"name": "盘前", "time": "05:00-09:30", "focus": "开盘预测、隔夜消息消化"},
    "intraday": {"name": "盘中", "time": "09:30-11:30 / 13:00-15:00", "focus": "实时舆情、盘中动态"},
    "midday": {"name": "午盘", "time": "11:30-13:00", "focus": "上午复盘、下午前瞻"},
    "after_market": {"name": "盘后", "time": "15:00-次日05:00", "focus": "次日预判、龙虎榜"},
    "weekend": {"name": "周末", "time": "周六周日（自动识别）", "focus": "下周策略制定"},
    "holiday": {"name": "节假日复盘", "time": "法定节假日自动识别 / 可手动指定", "focus": "节前持仓管理、节后首日观察"},
}


def _run_async(coro):
    """兼容「已有事件循环」与「无事件循环」两种运行环境。"""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    with ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coro).result()


async def _collect_all(period: str = "auto") -> dict:
    from config import WESTOCK_ENABLED, WATCHLIST
    from collectors import (
        CapitalFlowCollector,
        CLSNewsCollector,
        FuturesCollector,
        MacroNewsCollector,
        USStockCollector,
        WestockMarketCollector,
        WestockWatchlistCollector,
    )
    from report.generator import detect_period

    if period == "auto":
        period = detect_period()

    collectors = [
        USStockCollector(),
        FuturesCollector(),
        CLSNewsCollector(),
        MacroNewsCollector(),
        CapitalFlowCollector(),
    ]
    # 免费微结构源：涨跌分布/三大指数/板块榜/龙虎榜（盘后）
    if WESTOCK_ENABLED:
        collectors.append(WestockMarketCollector(period=period))
        # 自选股监控（需配置 WATCHLIST）
        if WATCHLIST:
            collectors.append(WestockWatchlistCollector(period=period))
    all_data = {}
    errors = {}
    results = await asyncio.gather(*(c.collect() for c in collectors), return_exceptions=True)
    for collector, result in zip(collectors, results):
        if isinstance(result, Exception):
            logger.error("[%s] 采集异常: %s", collector.category, result)
            all_data[collector.category] = []
            errors[collector.category] = str(result)
        else:
            all_data[collector.category] = result.items
            if result.error:
                errors[collector.category] = result.error
            logger.info("[%s] 采集完成, %d 条数据", collector.category, len(result.items))
    for collector in collectors:
        await collector.close()
    all_data["_errors"] = errors
    return all_data


def _execute_report(action: str, period: str, console: bool = True, fmt: str = "md") -> dict:
    """console=False 时不在 stdout 打印简报（供 CLI 自行决定输出方式）。

    fmt="md"（默认）输出 Markdown 表格版；fmt="text" 保留旧纯文本版。
    """
    use_md = str(fmt).lower() != "text"
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        all_data = _run_async(_collect_all(period))
        errors = all_data.pop("_errors", {})
        from report import MarkdownReportGenerator, ReportGenerator, detect_period

        cal = None
        if period == "auto":
            from trade_calendar import calendar_status

            cal = calendar_status()
            if not cal["is_trading_day"]:
                errors["交易日历"] = cal["reason"]
            period = detect_period()
        generator = MarkdownReportGenerator() if use_md else ReportGenerator()
        report = generator.generate(all_data, period=period)
        if cal and cal.get("needs_update"):
            prefix = "> " if use_md else ""
            report += (
                f"\n\n{prefix}⚠️ 交易日历年度维护：{cal['coverage_message']}"
                f"（截止 {cal['deadline']}）"
            )

        from notifiers import ConsoleNotifier, FileNotifier

        async def _notify():
            if console:
                await ConsoleNotifier().send(report)
            return await FileNotifier(label=period, ext="md" if use_md else "txt").send(report)

        saved_path = _run_async(_notify())

        data_summary = {k: len(v) for k, v in all_data.items()}
        # 两种格式都含「市场定性」字样：纯文本为「🎯 市场定性：...」，Markdown 为「## 🎯 市场定性：...」
        verdict_line = next((line for line in report.split("\n") if "市场定性" in line), "")
        return {
            "success": True,
            "action": action,
            "period": period,
            "timestamp": timestamp,
            "format": "md" if use_md else "text",
            "report": report,
            "verdict": verdict_line,
            "data_summary": data_summary,
            "total_items": sum(data_summary.values()),
            "saved_to": saved_path,
            "warnings": errors,
        }
    except Exception as exc:  # noqa: BLE001
        logger.error("%s 执行失败: %s", action, exc, exc_info=True)
        error_text = str(exc)
        # 依赖缺失类错误附加可执行指引，避免开箱即用的裸 ImportError
        if isinstance(exc, ImportError) or "No module named" in error_text:
            error_text += "；请运行 `py -3 news_skill_handler.py --check` 查看缺失依赖及安装命令"
        return {
            "success": False,
            "action": action,
            "timestamp": timestamp,
            "error": error_text,
        }


def skill_handler(params: dict) -> dict:
    action = params.get("action", "help")
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    console = bool(params.get("console", True))
    fmt = params.get("fmt", "md")  # md（默认，Markdown 表格版） / text（旧纯文本版）

    if action == "version":
        return {"success": True, "action": "version", "timestamp": timestamp, **_audit_versions()}

    if action == "check":
        report = _check_dependencies()
        return {"success": True, "action": "check", "timestamp": timestamp, **report}

    if action in PERIOD_MAP:
        return _execute_report(action, PERIOD_MAP[action], console=console, fmt=fmt)

    if action == "collect":
        try:
            all_data = _run_async(_collect_all("auto"))
            all_data.pop("_errors", None)
            from analysis import analyze

            news = (all_data.get("财联社新闻") or []) + (all_data.get("宏观与国际") or [])
            analyze(news)
            serialized = {k: [i.to_dict() for i in v] for k, v in all_data.items()}
            data_summary = {k: len(v) for k, v in serialized.items()}
            return {
                "success": True,
                "action": "collect",
                "timestamp": timestamp,
                "data": serialized,
                "data_summary": data_summary,
                "total_items": sum(data_summary.values()),
            }
        except Exception as exc:  # noqa: BLE001
            logger.error("collect 执行失败: %s", exc, exc_info=True)
            return {"success": False, "action": "collect", "timestamp": timestamp, "error": str(exc)}

    if action == "overseas":
        try:
            from overseas_brief import skill_handler as overseas_handler

            material = overseas_handler(
                {
                    "action": "overseas",
                    "focus": params.get("focus"),
                    "skip_social": bool(params.get("skip_social", False)),
                    "save": bool(params.get("save", True)),
                    "md_limit": int(params.get("md_limit", 12)),
                }
            )
            if console:
                print(material.get("material_md", ""))
            return material
        except Exception as exc:  # noqa: BLE001
            logger.error("overseas 执行失败: %s", exc, exc_info=True)
            return {"success": False, "action": "overseas", "timestamp": timestamp, "error": str(exc)}

    if action == "help":
        period_actions = [
            {"name": key, "description": f"{info['name']}分析（{info['time']}）- {info['focus']}", "params": []}
            for key, info in PERIOD_INFO.items()
        ]
        return {
            "success": True,
            "action": "help",
            "skill_name": "topnews",
            "version": VERSION,
            "description": "全时段 A 股舆情分析：量化情感评分 + 板块关联 + 市场定性 + 分风格操作建议",
            "available_actions": [{"name": "run_now", "description": "立即执行（按当前时间自动选择时段）", "params": []}]
            + period_actions
            + [
                {"name": "collect", "description": "仅采集原始数据并完成情感/重要性/板块标注，返回 JSON", "params": []},
                {"name": "overseas", "description": "外围环境研判：硬数据 + 海外软情绪双层材料（手动，零付费，聚焦 AI 硬件/芯片/PCB）", "params": ["focus", "skip_social"]},
                {"name": "version", "description": "版本自检：比对所有版本源是否一致", "params": []},
                {"name": "check", "description": "依赖自检：检测运行时依赖与 westock CLI，缺项给出安装命令", "params": []},
                {"name": "help", "description": "显示帮助信息", "params": []},
            ],
            "analysis_features": [
                "情感量化（连续量表 -1.0 ~ +1.0）",
                "重要性评估（1-10 分，事件级别 + 来源 + 热度）",
                "板块关联（自动映射利好/利空板块，并与实盘板块涨幅交叉验证）",
                "市场定性（偏多/偏空/震荡，新闻/美股/期货/资金/A股实盘 五维加权）",
                "操作建议（保守型/稳健型/激进型）",
            ],
            "data_sources": [
                "新浪财经 hq.sinajs.cn（美股/期货行情，东方财富备源）",
                "财联社 v1/roll/get_roll_list（7×24 电报，本地签名）",
                "东方财富快讯 + 新浪滚动财经（宏观与国际）",
                "东方财富 push2 / datacenter-web（主力资金、两融）",
                "westock CLI 免费源（涨跌分布、三大指数、板块行情榜、龙虎榜、自选股技术/筹码/资金）",
            ],
            "output_formats": {
                "md": "Markdown 表格版（默认）：结论前置、数据表格化、资讯分层、时效标签化",
                "text": "旧纯文本版：CLI 加 --text 或 skill_handler({'fmt': 'text'})",
            },
            "config_file": ".env",
            "config_options": {
                "WATCHLIST": "自选股监控池（westock 代码，逗号分隔，如 sh600519,sz300750）",
                "WESTOCK_ENABLED": "免费微结构源开关（默认开）",
                "REPORT_TIME": "定时推送时间（仅 --schedule 模式生效）",
            },
        }

    return {
        "success": False,
        "action": action,
        "timestamp": timestamp,
        "error": f"未知 action: {action}",
        "available_actions": list(PERIOD_MAP.keys()) + ["collect", "overseas", "version", "check", "help"],
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="全时段 A 股舆情分析技能")
    parser.add_argument("--now", action="store_true", help="立即执行（按当前时间自动选择时段）")
    parser.add_argument("--period", type=str, default=None, choices=list(PERIOD_INFO.keys()), help="指定分析时段")
    parser.add_argument("--collect", action="store_true", help="仅采集数据，输出 JSON")
    parser.add_argument("--overseas", action="store_true", help="外围环境研判：硬数据 + 海外软情绪双层材料")
    parser.add_argument("--focus", type=str, default=None, help="外围研判的聚焦主题（配合 --overseas）")
    parser.add_argument("--skip-social", action="store_true", help="外围研判跳过海外软情绪层")
    parser.add_argument("--version", action="store_true", help="版本自检：比对所有版本源是否一致")
    parser.add_argument("--check", action="store_true", help="依赖自检：检测运行时依赖，缺项给出安装命令")
    parser.add_argument("--json", action="store_true", help="以 JSON 格式输出完整结果（含 report 字段）")
    parser.add_argument("--text", action="store_true", help="输出旧纯文本版简报（默认输出 Markdown 表格版）")
    args = parser.parse_args(argv)

    if args.version:
        result = skill_handler({"action": "version"})
    elif args.check:
        result = skill_handler({"action": "check"})
    elif args.now:
        result = skill_handler({"action": "run_now", "console": False, "fmt": "text" if args.text else "md"})
    elif args.period:
        result = skill_handler({"action": args.period, "console": False, "fmt": "text" if args.text else "md"})
    elif args.collect:
        result = skill_handler({"action": "collect"})
    elif args.overseas:
        result = skill_handler(
            {"action": "overseas", "console": False, "focus": args.focus, "skip_social": args.skip_social}
        )
    else:
        result = skill_handler({"action": "help"})

    if args.json or args.collect or args.overseas or args.version or args.check or not (args.now or args.period) or not result.get("success"):
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(result.get("report", ""))
    return 0 if result.get("success") else 1


if __name__ == "__main__":
    sys.exit(main())
