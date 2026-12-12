#!/usr/bin/env python3
"""
OpenClaw Security Guard - Main Entry Point

公共参数在顶层与子命令后均可使用：
    main.py --format json audit
    main.py audit --format json

退出码契约（0/1/2/3/4 语义互不重叠）：
    0 正常 / 1 发现风险 / 2 用法或输入错误 / 3 配置错误 / 4 检查不完整
"""

import argparse
import io
import json
import sys
from contextlib import redirect_stdout
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS_DIR))

from utils import (
    VERSION, EXIT_OK, EXIT_FINDINGS, EXIT_INCOMPLETE, EXIT_CONFIG_ERROR,
    EXIT_USAGE_ERROR, load_i18n, detect_language, print_header, eprint,
    check_openclaw_installed, has_incomplete, has_risk_finding, tr,
)
from audit import run_audit, print_audit_results
from scanner import scan_secrets, print_scan_results, list_rules
from access import list_access_info, print_access_info
from token_manager import get_token_info, rotate_token, print_token_status
from report import generate_report, format_json, format_markdown, print_table_report
from harden import apply_hardening, print_hardening_results
from recovery import list_backups, restore_config, doctor, print_doctor


class ToolArgumentParser(argparse.ArgumentParser):
    """argparse 用法/输入错误统一映射到退出码 2。

    契约：2 = 用法错误，4 = 检查不完整。二者不得混用。
    """

    def error(self, message):
        eprint(f"用法错误: {message}")
        eprint("请用 --help 查看正确用法。")
        raise SystemExit(EXIT_USAGE_ERROR)


def token_length(value: str) -> int:
    """token rotate --length 的输入校验；非法值由 argparse 以退出码 2 拒绝。"""
    try:
        length = int(value)
    except (TypeError, ValueError):
        raise argparse.ArgumentTypeError("令牌长度必须是整数")
    if length < 8:
        raise argparse.ArgumentTypeError("令牌长度必须 >= 8（避免生成空令牌或弱令牌）")
    return length


def _normalize(args) -> None:
    """父解析器使用 SUPPRESS，统一在这里补默认值。"""
    defaults = {
        "format": "table", "lang": None, "quiet": False,
        "verbose": False, "output": None,
    }
    for key, value in defaults.items():
        if not hasattr(args, key):
            setattr(args, key, value)


def _emit(args, text: str) -> None:
    """统一输出：写文件时诊断信息走 stderr，保证 stdout 干净。"""
    if args.output:
        target = Path(args.output)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        if not args.quiet:
            eprint(f"报告已保存: {target}")
    else:
        print(text)


def _render_table(fn) -> str:
    """把print型渲染函数捕获为字符串，便于统一落盘。"""
    buffer = io.StringIO()
    with redirect_stdout(buffer):
        fn()
    return buffer.getvalue()


def _header_enabled(args) -> bool:
    return not args.quiet and args.format == "table"


def _exit_for(results: dict) -> int:
    """按最高风险级别决定退出码；高分 + critical/high 也必须非 0。

    优先级：检查不完整(4) > 发现风险(1) > 正常(0)。
    只采用分数判断会让 CI 把「高分但有高危项」误判为安全。
    """
    findings = results.get("findings", []) + results.get("audit_findings", []) \
        + results.get("secrets_findings", [])
    if has_incomplete(findings) or results.get("incomplete"):
        return EXIT_INCOMPLETE
    if has_risk_finding(findings) or results.get("score", 100) < 50:
        return EXIT_FINDINGS
    return EXIT_OK


def cmd_audit(args, i18n: dict) -> int:
    print_header(tr(i18n, "ui.audit_title", "Security Audit"), i18n,
                 enabled=_header_enabled(args))
    results = run_audit(deep=args.deep, quiet=args.quiet)
    if args.fix:
        harden_results = apply_hardening(fix=True, dry_run=False)
        results["hardening"] = harden_results

    if args.format == "json":
        _emit(args, json.dumps(results, indent=2, ensure_ascii=False))
    elif args.format == "md":
        _emit(args, format_markdown(results, i18n))
    else:
        _emit(args, _render_table(
            lambda: print_audit_results(results, i18n, verbose=args.verbose)
        ))
    return _exit_for(results)


def cmd_scan(args, i18n: dict) -> int:
    print_header(tr(i18n, "ui.scan_title", "Secret Scan Results"), i18n,
                 enabled=_header_enabled(args))

    custom_patterns = []
    if args.pattern:
        custom_patterns.append({
            "id": "CUS001",
            "name": f"自定义规则: {args.pattern}",
            "pattern": args.pattern,
            "severity": "high",
            "description": "用户提供的自定义正则；请自行确认无灾难性回溯风险",
        })

    paths = [Path(p).expanduser() for p in args.path] if args.path else None
    results = scan_secrets(
        custom_patterns=custom_patterns,
        deep=args.deep,
        quiet=args.quiet,
        paths=paths,
    )

    if args.format == "json":
        _emit(args, json.dumps(results, indent=2, ensure_ascii=False))
    elif args.format == "md":
        lines = [f"# {tr(i18n, 'ui.scan_title', '密钥扫描结果')}", ""]
        if results.get("skipped"):
            lines += [f"> ⚠️ {tr(i18n, 'ui.skipped', '已跳过（触及上限）')}: "
                      f"{len(results['skipped'])}", ""]
        for f in results["findings"]:
            if f.get("incomplete"):
                lines.append(f"- ⚠️ {tr(i18n, 'ui.incomplete', '检查未完成')}: {f['description']}")
            else:
                lines.append(
                    f"- `{f['file']}:{f['line']}` - {f['name']} "
                    f"[{f['severity']}] {tr(i18n, 'ui.masked', '掩码')} {f['matched']}"
                )
        _emit(args, "\n".join(lines))
    else:
        _emit(args, _render_table(
            lambda: print_scan_results(results, i18n, verbose=args.verbose)
        ))

    if results["summary"].get("incomplete"):
        return EXIT_INCOMPLETE
    return EXIT_FINDINGS if has_risk_finding(results["findings"]) else EXIT_OK


def cmd_access(args, i18n: dict) -> int:
    print_header(i18n.get("title", "OpenClaw Security Guard"), i18n,
                 enabled=_header_enabled(args))
    section = getattr(args, "access_command", "list") or "list"
    results = list_access_info(verbose=args.verbose, section=section)
    if args.format == "json":
        _emit(args, json.dumps(results, indent=2, ensure_ascii=False))
    elif args.format == "md":
        lines = [f"# {tr(i18n, 'ui.access_title', '访问控制清单')}", ""]
        for error in results.get("errors", []):
            lines.append(f"- ⚠️ {tr(i18n, 'ui.incomplete', '检查未完成')}: {error}")
        if "devices" in results:
            lines.append(f"## {tr(i18n, 'ui.access_devices', '已配对设备')}")
            for d in results["devices"]["paired"]:
                lines.append(f"- {d['client_id']} ({d['platform']})")
            for p in results["devices"]["pending"]:
                lines.append(f"- {tr(i18n, 'ui.access_pending', '待配对设备')}: {p}")
            lines.append("")
        if "channels" in results:
            lines.append(f"## {tr(i18n, 'ui.access_channels', '频道权限')}")
            for channel, users in results["channels"].items():
                lines.append(f"- {channel}: {len(users)}")
            lines.append("")
        _emit(args, "\n".join(lines))
    else:
        _emit(args, _render_table(
            lambda: print_access_info(results, i18n, verbose=args.verbose)
        ))
    # 读取失败不得静默成功：给出明确错误并以「检查不完整」退出。
    return EXIT_INCOMPLETE if results.get("incomplete") else EXIT_OK


def cmd_token(args, i18n: dict) -> int:
    print_header(i18n.get("title", "OpenClaw Security Guard"), i18n,
                 enabled=_header_enabled(args))

    if args.token_command == "rotate":
        if not args.yes:
            eprint("警告：此操作会更换认证令牌并写入配置文件。")
            eprint("确认请加 --yes（会自动备份原配置）。")
            return EXIT_USAGE_ERROR
        result = rotate_token(length=args.length)
        if args.format == "json":
            _emit(args, json.dumps(result, indent=2, ensure_ascii=False))
        elif result.get("success"):
            _emit(args, (
                f"✅ 令牌已轮换: {result['new_token_masked']} "
                f"(长度 {result['new_token_length']})\n"
                f"备份: {result.get('backup_path')}\n"
                f"回滚: {result.get('rollback')}\n"
                f"请执行 openclaw gateway restart 使更改生效。"
            ))
        else:
            eprint(f"❌ 令牌轮换失败: {result.get('error')}")
            return EXIT_CONFIG_ERROR
        return EXIT_OK

    info = get_token_info()
    if args.format == "json":
        _emit(args, json.dumps(info, indent=2, ensure_ascii=False))
    else:
        _emit(args, _render_table(lambda: print_token_status(info, i18n)))
    return EXIT_OK if info.get("exists") else EXIT_FINDINGS


def cmd_report(args, i18n: dict) -> int:
    print_header(tr(i18n, "ui.report_title", "OpenClaw Security Report"), i18n,
                 enabled=_header_enabled(args))
    report = generate_report(format=args.format, deep=args.deep, include_secrets=True)
    if args.format == "json":
        output = format_json(report)
    elif args.format == "md":
        output = format_markdown(report, i18n)
    else:
        output = _render_table(lambda: print_table_report(report, i18n))
    _emit(args, output)
    return _exit_for(report)


def cmd_harden(args, i18n: dict) -> int:
    print_header(i18n.get("title", "OpenClaw Security Guard"), i18n,
                 enabled=_header_enabled(args))
    results = apply_hardening(fix=args.fix, dry_run=args.dry_run)
    if args.format == "json":
        _emit(args, json.dumps(results, indent=2, ensure_ascii=False))
    else:
        _emit(args, _render_table(lambda: print_hardening_results(results, i18n)))
    return EXIT_OK if not results.get("errors") else EXIT_CONFIG_ERROR


def cmd_restore(args, i18n: dict) -> int:
    if args.restore_command == "list":
        result = list_backups()
    else:
        result = restore_config(name=args.from_backup, latest=args.latest)
    if args.format == "json":
        _emit(args, json.dumps(result, indent=2, ensure_ascii=False))
    else:
        if args.restore_command == "list":
            lines = ["🔐 配置备份列表", ""]
            for item in result.get("backups", []):
                lines.append(f"  {item['name']}  {item.get('size', '?')} bytes  "
                             f"合法={item.get('valid_json')}")
            if not result.get("backups"):
                lines.append("  （暂无备份）")
            lines.append("")
            lines.append("  恢复：token restore --latest 或 --from <备份名>")
        else:
            lines = ([f"✅ {result['message']}", f"  来源: {result['restored_from']}"]
                     if result.get("success") else [f"❌ {result.get('error')}"])
        _emit(args, "\n".join(lines))
    if result.get("success") is False:
        return EXIT_CONFIG_ERROR
    return EXIT_OK


def cmd_doctor(args, i18n: dict) -> int:
    result = doctor()
    if args.format == "json":
        _emit(args, json.dumps(result, indent=2, ensure_ascii=False))
    else:
        _emit(args, _render_table(lambda: print_doctor(result)))
    return EXIT_OK if result["ok"] else EXIT_INCOMPLETE


def cmd_status(args, i18n: dict) -> int:
    if not check_openclaw_installed():
        error_payload = {"error": "未找到 OpenClaw 配置。请先安装并配置 OpenClaw。"}
        if args.format == "json":
            _emit(args, json.dumps(error_payload, indent=2, ensure_ascii=False))
        else:
            eprint(f"❌ {error_payload['error']}")
        return EXIT_CONFIG_ERROR

    results = run_audit()
    score = results["score"]
    if score >= 75:
        status = "Good"
    elif score >= 50:
        status = "Warning"
    else:
        status = "Needs Attention"

    summary = dict(results["summary"])
    summary["status"] = status
    summary["score"] = score
    if args.format == "json":
        _emit(args, json.dumps(summary, indent=2, ensure_ascii=False))
    else:
        status_key = {"Good": "good", "Warning": "warning",
                      "Needs Attention": "critical"}.get(status, "good")
        status_text = tr(i18n, f"status.{status_key}", status)
        lines = [
            f"🔐 {tr(i18n, 'ui.status_title', 'OpenClaw Security Status')}", "",
            f"  {tr(i18n, 'ui.security_score', 'Score')}: {score}/100  {status_text}", "",
        ]
        for key in ("critical", "high", "medium", "low"):
            lines.append(f"  {tr(i18n, f'ui.{key}', key.capitalize())}: {summary.get(key, 0)}")
        lines.append(f"  {tr(i18n, 'ui.incomplete', 'Incomplete')}: {summary.get('incomplete', 0)}")
        _emit(args, "\n".join(lines))
    return _exit_for(results)


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--format", "-f", choices=["json", "md", "table"],
                        default=argparse.SUPPRESS, help="输出格式 (默认 table)")
    common.add_argument("--lang", "-l", choices=["en", "zh"],
                        default=argparse.SUPPRESS, help="语言 (默认自动检测)")
    common.add_argument("--quiet", "-q", action="store_true",
                        default=argparse.SUPPRESS, help="安静模式")
    common.add_argument("--verbose", "-v", action="store_true",
                        default=argparse.SUPPRESS, help="详细输出")
    common.add_argument("--output", "-o", default=argparse.SUPPRESS,
                        help="输出文件路径")

    parser = ToolArgumentParser(
        prog="openclaw-security",
        description="OpenClaw Security Guard - 保护你的 AI 助手",
        parents=[common],
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  %(prog)s audit
  %(prog)s audit --format json          # 也可用 --format json audit
  %(prog)s scan --deep --pattern "AKIA"
  %(prog)s report --format md -o report.md
  %(prog)s token rotate --yes
  %(prog)s token restore --list
  %(prog)s token restore --latest
  %(prog)s doctor --format json
  %(prog)s harden --fix
  %(prog)s status
        """,
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {VERSION}")
    parser.add_argument("--list-rules", action="store_true",
                        help="列出内置密钥检测规则（JSON）")

    sub = parser.add_subparsers(dest="command", help="可用命令",
                                parser_class=ToolArgumentParser)

    p_audit = sub.add_parser("audit", parents=[common], help="运行安全审计")
    p_audit.add_argument("--deep", action="store_true", help="深度检查（含文件权限）")
    p_audit.add_argument("--fix", action="store_true", help="同时应用可自动修复项")

    p_scan = sub.add_parser("scan", parents=[common], help="扫描暴露的密钥")
    p_scan.add_argument("--deep", action="store_true", help="扫描 credentials 与 workspace")
    p_scan.add_argument("--pattern", help="追加自定义正则规则")
    p_scan.add_argument("--path", action="append", help="指定扫描路径，可重复")
    p_scan.add_argument("--list-rules", action="store_true", default=argparse.SUPPRESS,
                        help="列出当前生效规则（ID/名称/级别/来源，JSON）")

    p_access = sub.add_parser("access", parents=[common], help="查看访问控制状态")
    p_access.add_argument("access_command", nargs="?", choices=["list", "devices", "users"],
                          default="list")

    p_token = sub.add_parser("token", parents=[common], help="令牌管理")
    p_token.add_argument("token_command", nargs="?",
                         choices=["status", "rotate", "restore", "list-backups"],
                         default="status")
    p_token.add_argument("--length", type=token_length, default=32,
                         help="新令牌长度（最小 8，默认 32）")
    p_token.add_argument("--yes", "-y", action="store_true", help="确认轮换")
    p_token.add_argument("--from", dest="from_backup",
                         help="从指定备份文件恢复（文件名，非路径）")
    p_token.add_argument("--latest", action="store_true", help="恢复到最近一份备份")

    p_report = sub.add_parser("report", parents=[common], help="生成安全报告")
    p_report.add_argument("--deep", action="store_true", help="深度扫描")

    p_harden = sub.add_parser("harden", parents=[common], help="应用安全加固")
    p_harden.add_argument("--fix", action="store_true", help="实际写入修改")
    p_harden.add_argument("--dry-run", action="store_true", help="只显示将执行的动作")

    sub.add_parser("status", parents=[common], help="快速安全状态")
    sub.add_parser("doctor", parents=[common], help="运行环境自检（写操作前建议先跑）")
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    _normalize(args)

    if args.list_rules:
        print(json.dumps(list_rules(), indent=2, ensure_ascii=False))
        return EXIT_OK

    i18n = load_i18n(args.lang or detect_language())

    if args.command == "token" and args.token_command in ("restore", "list-backups"):
        args.restore_command = ("list" if args.token_command == "list-backups"
                                else "restore")
        return cmd_restore(args, i18n)

    dispatch = {
        "audit": cmd_audit,
        "scan": cmd_scan,
        "access": cmd_access,
        "token": cmd_token,
        "report": cmd_report,
        "harden": cmd_harden,
        "status": cmd_status,
        "doctor": cmd_doctor,
    }
    handler = dispatch.get(args.command)
    if not handler:
        parser.print_help()
        return EXIT_OK
    return handler(args, i18n)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        eprint("已中断")
        sys.exit(130)
    except Exception as exc:
        eprint(f"[fatal] 未预期错误: {type(exc).__name__}: {exc}")
        eprint("请检查配置与目标路径后重试；本次结果不可判定为安全。")
        sys.exit(EXIT_CONFIG_ERROR)
