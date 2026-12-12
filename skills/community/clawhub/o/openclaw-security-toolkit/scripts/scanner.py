#!/usr/bin/env python3
"""
OpenClaw Security Guard - Secret Scanner

扫描暴露的 API Key、令牌、密码、私钥等敏感信息。

安全约束：
- 输出中绝不出现完整密钥，只保留掩码、长度和 SHA-256 指纹。
- 任何读取失败或规则错误都产出"检查未完成"条目，禁止静默返回空结果。
"""

import fnmatch
import hashlib
import json
import os
import re
from pathlib import Path
from typing import Dict, List, Optional

from utils import (
    OPENCLAW_DIR, CONFIG_FILE, SKILL_DIR, mask_secret, make_incomplete_check,
    Colors, print_severity, load_skill_config_ex, eprint, tr,
)

# 密钥检测规则。国内平台规则用于本土化适配。
SECRET_PATTERNS = [
    {
        "id": "SEC001",
        "name": "OpenAI API Key",
        "pattern": r"sk-(?:proj-|svcacct-)?[A-Za-z0-9_-]{20,}",
        "severity": "critical",
        "description": "检测到 OpenAI API Key（含 sk-proj- / sk-svcacct- 新格式）",
    },
    {
        "id": "SEC002",
        "name": "Feishu App Secret",
        "pattern": r'"appSecret"\s*:\s*"([A-Za-z0-9]{16,})"',
        "severity": "critical",
        "description": "检测到飞书应用密钥",
    },
    {
        "id": "SEC003",
        "name": "Feishu App ID",
        "pattern": r'"appId"\s*:\s*"(cli_[A-Za-z0-9]+)"',
        "severity": "medium",
        "description": "检测到飞书应用 ID",
    },
    {
        "id": "SEC007",
        "name": "Private Key",
        "pattern": r"-----BEGIN\s+[A-Z]+\s+PRIVATE\s+KEY-----",
        "severity": "critical",
        "description": "检测到私钥",
    },
    {
        "id": "SEC008",
        "name": "AWS Access Key",
        "pattern": r"(?:AKIA|ASIA)[0-9A-Z]{16}",
        "severity": "critical",
        "description": "检测到 AWS 长期或临时访问密钥",
    },
    {
        "id": "SEC010",
        "name": "Tavily API Key",
        "pattern": r"tvly-dev-[A-Za-z0-9]+",
        "severity": "high",
        "description": "检测到 Tavily API Key",
    },
    {
        "id": "SEC011",
        "name": "阿里云 AccessKey ID",
        "pattern": r"LTAI[A-Za-z0-9]{12,22}",
        "severity": "critical",
        "description": "检测到阿里云 AccessKey ID，建议立即轮换并改用 RAM 角色",
    },
    {
        "id": "SEC012",
        "name": "腾讯云 SecretId",
        "pattern": r"AKID[A-Za-z0-9]{20,40}",
        "severity": "critical",
        "description": "检测到腾讯云 SecretId，建议立即轮换并改用 CAM 角色",
    },
    {
        "id": "SEC013",
        "name": "国内模型服务密钥",
        "pattern": r"(?:DEEPSEEK|ZHIPU|DASHSCOPE|QWEN|DOUBAO|ARK|MOONSHOT|BAIDU)_(?:API_KEY|TOKEN|SECRET)\s*[:=]\s*[\"']?([A-Za-z0-9_\-]{16,})",
        "severity": "high",
        "description": "检测到 DeepSeek/通义/豆包/智谱等国内模型服务密钥",
    },
    {
        "id": "SEC014",
        "name": "企业微信机器人 Key",
        "pattern": r"qyapi\.weixin\.qq\.com[^\s\"']*key=([A-Za-z0-9\-]{20,})",
        "severity": "high",
        "description": "检测到企业微信机器人 Webhook Key",
    },
    {
        "id": "SEC015",
        "name": "钉钉机器人 Token",
        "pattern": r"oapi\.dingtalk\.com[^\s\"']*access_token=([a-f0-9]{32,})",
        "severity": "high",
        "description": "检测到钉钉机器人 Webhook Token",
    },
    {
        "id": "SEC016",
        "name": "微信支付 API Key",
        "pattern": r"(?:wxpay|wechat)[_-]?(?:api|mch)[_-]?key[\"']?\s*[:=]\s*[\"']?([A-Za-z0-9]{32})",
        "severity": "critical",
        "description": "检测到微信支付 API Key",
    },
    {
        "id": "SEC017",
        "name": "飞书密钥（环境变量格式）",
        "pattern": r"FEISHU_APP_SECRET\s*[:=]\s*[\"']?([A-Za-z0-9]{16,})",
        "severity": "critical",
        "description": "检测到 .env 格式的飞书应用密钥",
    },
    {
        "id": "SEC004",
        "name": "API Key (generic)",
        "pattern": r"[aA]pi[Kk]ey[\"']?\s*[:=]\s*[\"']?([A-Za-z0-9_\-]{20,})",
        "severity": "high",
        "description": "检测到通用 API Key",
    },
    {
        "id": "SEC005",
        "name": "Token (generic)",
        "pattern": r"\"token\"\s*:\s*\"([A-Za-z0-9]{16,})\"",
        "severity": "high",
        "description": "检测到通用 Token",
    },
    {
        "id": "SEC006",
        "name": "Password in config",
        "pattern": r"[pP]assword[\"']?\s*[:=]\s*[\"']?([^\s\"']{8,})",
        "severity": "high",
        "description": "检测到配置中的明文密码",
    },
    {
        "id": "SEC009",
        "name": "Generic Secret",
        "pattern": r"\"secret\"\s*:\s*\"([A-Za-z0-9_\-]{16,})\"",
        "severity": "high",
        "description": "检测到通用 Secret",
    },
]

SCANNABLE_SUFFIXES = (
    ".json", ".env", ".yaml", ".yml", ".conf", ".config",
    ".ini", ".txt", ".md", ".toml", ".properties",
)

RULES_FILE = SKILL_DIR / "config" / "rules.json"
DEFAULT_MAX_FILES = 10000
DEFAULT_MAX_FILE_SIZE = 20 * 1024 * 1024  # 20 MB


def load_rules() -> tuple:
    """加载生效规则：以内置 17 条为底，合并 config/rules.json。

    - 文件里已有的 ID：以内置规则为底逐键覆盖，缺键自动补齐。
    - 文件里的新 ID：作为追加规则生效（供用户自定义）。
    - 文件缺失/损坏：回退内置规则，并返回错误字符串由调用方显式暴露。

    返回 (规则列表, 错误信息或 None)。每条规则带 source 字段标明来源。
    """
    by_id = {r["id"]: dict(r, source="builtin") for r in SECRET_PATTERNS}
    order = [r["id"] for r in SECRET_PATTERNS]

    if not RULES_FILE.exists():
        return [by_id[i] for i in order], f"规则文件不存在: {RULES_FILE}"
    try:
        data = json.loads(RULES_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        return [by_id[i] for i in order], (
            f"规则文件读取或解析失败: {RULES_FILE} ({type(exc).__name__}: {exc})"
        )
    if not isinstance(data, dict):
        return [by_id[i] for i in order], f"规则文件根节点必须是 JSON 对象: {RULES_FILE}"

    file_rules = (data.get("rules") or {}).get("secrets") or []
    if not isinstance(file_rules, list):
        return [by_id[i] for i in order], f"规则文件 rules.secrets 必须是数组: {RULES_FILE}"

    for item in file_rules:
        if not isinstance(item, dict) or not item.get("id"):
            continue
        rid = item["id"]
        overrides = {k: v for k, v in item.items() if k != "source" and v is not None}
        if rid in by_id:
            merged = dict(by_id[rid])
            merged.update(overrides)
            merged["source"] = "builtin+config/rules.json"
            by_id[rid] = merged
        else:
            new_rule = {
                "id": rid,
                "name": item.get("name", rid),
                "pattern": item.get("pattern", ""),
                "severity": item.get("severity", "medium"),
                "description": item.get("description", ""),
                "source": "config/rules.json",
            }
            by_id[rid] = new_rule
            order.append(rid)

    return [by_id[i] for i in order], None


class ScanLimits:
    """深度扫描的规模上限：文件总数与单文件体积。被跳过的项显式记录。"""

    def __init__(self, max_files: int = DEFAULT_MAX_FILES,
                 max_file_size: int = DEFAULT_MAX_FILE_SIZE):
        self.max_files = max_files
        self.max_file_size = max_file_size
        self.count = 0
        self.skipped: List[Dict] = []

    def allow(self, filepath: Path) -> bool:
        try:
            size = filepath.stat().st_size
        except OSError:
            size = None
        if size is not None and size > self.max_file_size:
            self.skipped.append({
                "path": str(filepath), "type": "file_too_large", "size": size,
                "reason": f"文件 {size} 字节超过 {self.max_file_size} 字节上限",
            })
            return False
        if self.count >= self.max_files:
            self.skipped.append({
                "path": str(filepath), "type": "file_limit", "size": size,
                "reason": f"达到 {self.max_files} 个文件上限",
            })
            return False
        self.count += 1
        return True


def _fingerprint(value: str) -> str:
    """生成仅用于定位与去重的指纹，不可逆且不含原文。"""
    return hashlib.sha256(value.encode("utf-8", errors="replace")).hexdigest()[:12]


def scan_file(filepath: Path, custom_patterns: List[Dict] = None,
              limits: ScanLimits = None, rules: List[Dict] = None) -> List[Dict]:
    """扫描单个文件；失败时返回显式的检查未完成条目。"""
    if not filepath.exists() or not filepath.is_file():
        return []
    if limits is not None and not limits.allow(filepath):
        return []

    try:
        content = filepath.read_text(encoding="utf-8", errors="replace")
    except (OSError, UnicodeError) as exc:
        return [make_incomplete_check(
            "SCAN001", f"文件扫描 {filepath.name}",
            f"无法读取文件 {filepath}: {type(exc).__name__}: {exc}",
        )]

    patterns = list(rules if rules is not None else SECRET_PATTERNS) + list(custom_patterns or [])
    findings: List[Dict] = []
    for info in patterns:
        try:
            compiled = re.compile(info["pattern"])
        except re.error as exc:
            findings.append(make_incomplete_check(
                "SCAN002", f"规则 {info.get('id', 'unknown')}",
                f"正则表达式无效，该规则未执行: {exc}",
            ))
            continue

        for lineno, line in enumerate(content.splitlines(), 1):
            for match in compiled.finditer(line):
                groups = match.groups()
                value = groups[0] if groups and groups[0] else match.group(0)
                findings.append({
                    "id": info.get("id", "CUSTOM"),
                    "file": str(filepath),
                    "line": lineno,
                    "name": info.get("name", "Custom pattern"),
                    "severity": info.get("severity", "medium"),
                    "description": info.get("description", ""),
                    "matched": mask_secret(value),
                    "fingerprint": _fingerprint(value),
                    "matched_length": len(value),
                    "auto_fixable": False,
                })
    return findings


def scan_directory(
    dirpath: Path,
    ignore_patterns: List[str] = None,
    custom_patterns: List[Dict] = None,
    limits: ScanLimits = None,
    rules: List[Dict] = None,
) -> List[Dict]:
    """递归扫描目录；遍历失败同样产出检查未完成条目。"""
    findings: List[Dict] = []
    ignore_patterns = ignore_patterns or []

    if not dirpath.exists() or not dirpath.is_dir():
        return []

    walk_errors: List[str] = []

    def _on_error(exc: OSError) -> None:
        walk_errors.append(f"{getattr(exc, 'filename', dirpath)}: {exc}")

    for root, dirs, files in os.walk(dirpath, onerror=_on_error):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        for filename in files:
            if any(fnmatch.fnmatch(filename, p) for p in ignore_patterns):
                continue
            if not filename.endswith(SCANNABLE_SUFFIXES):
                continue
            findings.extend(scan_file(Path(root) / filename, custom_patterns,
                                      limits=limits, rules=rules))

    for err in walk_errors:
        findings.append(make_incomplete_check(
            "SCAN003", f"目录遍历 {dirpath.name}", f"部分目录无法遍历: {err}"
        ))
    return findings


def list_rules() -> List[Dict]:
    """输出当前生效规则清单（ID/名称/级别/来源），供 scan --list-rules 使用。"""
    rules, error = load_rules()
    if error:
        eprint(f"[warn] {error}；当前仅使用内置规则")
    return [
        {
            "id": r["id"],
            "name": r["name"],
            "severity": r["severity"],
            "source": r.get("source", "builtin"),
            "pattern": r["pattern"],
            "description": r["description"],
        }
        for r in rules
    ]


def scan_secrets(
    custom_patterns: List[Dict] = None,
    deep: bool = False,
    quiet: bool = False,
    paths: List[Path] = None,
    max_files: int = None,
    max_file_size: int = None,
) -> Dict:
    """
    扫描暴露的密钥。

    Args:
        custom_patterns: 追加的自定义规则
        deep: 包含 credentials/ 与 workspace/
        quiet: 保留参数以兼容调用方（输出控制由 CLI 层负责）
        paths: 覆盖默认扫描路径
    """
    skill_config, config_error = load_skill_config_ex()
    if config_error:
        eprint(f"[warn] {config_error}；使用内置默认配置")

    ignore_patterns = skill_config.get("scan", {}).get("ignore_patterns", ["*.log", "*.bak"])
    scan_cfg = skill_config.get("scan", {})
    if max_files is None:
        max_files = scan_cfg.get("max_files", DEFAULT_MAX_FILES)
    if max_file_size is None:
        max_file_size = int(scan_cfg.get("max_file_size_mb", 20)) * 1024 * 1024

    # 规则文件真正接通：内置规则为底，合并 config/rules.json，缺键补齐。
    rules, rules_error = load_rules()
    if rules_error:
        eprint(f"[warn] {rules_error}；回退内置规则")

    limits = ScanLimits(max_files=max_files, max_file_size=max_file_size)
    all_findings: List[Dict] = []
    scanned_files: List[str] = []

    if rules_error:
        all_findings.append(make_incomplete_check(
            "SCAN005", "扫描规则加载", rules_error
        ))

    scan_paths = list(paths) if paths else [CONFIG_FILE, OPENCLAW_DIR / ".env"]
    if deep and not paths:
        scan_paths.extend([
            OPENCLAW_DIR / "credentials",
            OPENCLAW_DIR / "workspace",
        ])

    for path in scan_paths:
        if path.is_file():
            all_findings.extend(scan_file(path, custom_patterns, limits=limits, rules=rules))
            scanned_files.append(str(path))
        elif path.is_dir():
            all_findings.extend(scan_directory(path, ignore_patterns, custom_patterns,
                                                limits=limits, rules=rules))
            scanned_files.append(str(path))
        else:
            all_findings.append(make_incomplete_check(
                "SCAN004", f"扫描路径 {path.name}",
                f"路径不存在或不可访问，该位置未被扫描: {path}",
            ))

    skipped = limits.skipped
    if skipped:
        reasons = "; ".join(f"{s['path']} ({s['reason']})" for s in skipped[:5])
        all_findings.append(make_incomplete_check(
            "SCAN006", "扫描规模上限",
            f"有 {len(skipped)} 个文件因规模上限被跳过，本次结果不完整: {reasons}",
        ))

    seen = set()
    unique_findings = []
    for f in all_findings:
        key = (
            f.get("file", ""), f.get("line", 0), f["id"],
            f.get("fingerprint", ""), f.get("description", ""),
        )
        if key not in seen:
            seen.add(key)
            unique_findings.append(f)

    return {
        "findings": unique_findings,
        "scanned_files": scanned_files,
        "skipped": skipped,
        "total": len(unique_findings),
        "summary": {
            "critical": sum(1 for f in unique_findings if f["severity"] == "critical"),
            "high": sum(1 for f in unique_findings if f["severity"] == "high"),
            "medium": sum(1 for f in unique_findings if f["severity"] == "medium"),
            "low": sum(1 for f in unique_findings if f["severity"] == "low"),
            "incomplete": sum(1 for f in unique_findings if f.get("incomplete")),
            "skipped": len(skipped),
        },
    }


def print_scan_results(results: Dict, i18n: Dict, verbose: bool = False) -> None:
    """打印扫描结果，未完成项永远单独突出显示。"""
    findings = results["findings"]
    summary = results["summary"]
    incomplete = [f for f in findings if f.get("incomplete")]
    real_findings = [f for f in findings if not f.get("incomplete")]

    if incomplete:
        warning = tr(i18n, "ui.incomplete_warning", "本次扫描不完整（{n} 项未完成）")
        print(f"\n{Colors.RED}{Colors.BOLD}⚠️ {warning.format(n=len(incomplete))}{Colors.RESET}")
        for f in incomplete:
            print(f"  {Colors.YELLOW}•{Colors.RESET} {f['description']}")
        print(f"  {Colors.RED}{tr(i18n, 'ui.cannot_conclude', '不能据此判定为安全。')}{Colors.RESET}\n")

    if not real_findings and not incomplete:
        print(f"{Colors.GREEN}✅ {tr(i18n, 'messages.no_issues', tr(i18n, 'ui.no_issues', 'No security issues found'))}{Colors.RESET}")
        return
    if not real_findings:
        return

    print(f"\n{Colors.BOLD}🔍 {tr(i18n, 'ui.scan_title', '密钥扫描结果')}{Colors.RESET}\n")
    for severity in ["critical", "high", "medium", "low"]:
        sev_findings = [f for f in real_findings if f["severity"] == severity]
        if not sev_findings:
            continue
        print(f"\n{print_severity(severity, i18n)}\n")
        for f in sev_findings:
            print(f"  {Colors.YELLOW}•{Colors.RESET} {f['name']}")
            print(f"    {Colors.CYAN}{tr(i18n, 'ui.location', '位置')}:{Colors.RESET} {f['file']}:{f['line']}")
            print(f"    {Colors.CYAN}{tr(i18n, 'ui.masked', '掩码')}:{Colors.RESET} {f['matched']} (长度 {f['matched_length']})")
            if verbose:
                print(f"    {Colors.CYAN}{tr(i18n, 'ui.fingerprint', '指纹')}:{Colors.RESET} sha256:{f['fingerprint']}")
            print(f"    {Colors.CYAN}{tr(i18n, 'ui.rule', '规则')}:{Colors.RESET} {f['id']}")
            print()

    print(f"\n{Colors.BOLD}📊 {tr(i18n, 'ui.summary', '汇总')}{Colors.RESET}")
    print(f"  {tr(i18n, 'ui.scanned_paths', '已扫描路径')}: {len(results['scanned_files'])}")
    for severity in ("critical", "high", "medium", "low"):
        label = tr(i18n, f"ui.{severity}", severity)
        print(f"  {label}: {summary[severity]}")
    if summary.get("skipped"):
        label = tr(i18n, "ui.skipped", "已跳过（触及上限）")
        print(f"  {Colors.YELLOW}{label}: {summary['skipped']}{Colors.RESET}")
    if summary["incomplete"]:
        label = tr(i18n, "ui.incomplete", "未完成")
        print(f"  {Colors.RED}{label}: {summary['incomplete']}{Colors.RESET}")


if __name__ == "__main__":
    print(json.dumps(scan_secrets(deep=True), indent=2, ensure_ascii=False))
