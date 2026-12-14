#!/usr/bin/env python3
"""个人主体微信小程序过审安检器（wxmp-personal-audit-guard）纯本地静态扫描 CLI。

100% 离线运行、零外部依赖、不上传源码、不发起任何网络请求。
四大核心能力：
1. 工程与打包防呆安检（touristappid / packOptions.ignore / app.json 页面一致性）；
2. 个人主体拒审敏感词扫描 + 1 对 1 安全替代词建议 + 外部 AI 接口与强制登录反模式检测；
3. 《小程序用户隐私保护指引》源码反推器（精准列出后台该勾哪几项、不该勾哪几项 + 用途话术）；
4. 输出可直接粘贴给 AI 编程助手的一键去敏修复指令包。
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

COMMENT_LINE_RE = re.compile(r"^\s*(?://|/\*|\*|<!--)")
WX_REQUEST_RE = re.compile(r"\bwx\.(?:request|connectSocket|uploadFile)\s*\(")
FORCED_LOGIN_API_RE = re.compile(
    r"(?:\bwx\.(?:login|getUserProfile)\s*\(|open-type\s*=\s*['\"]getPhoneNumber['\"]|/pages/login\b)"
)
LIFECYCLE_ENTRY_RE = re.compile(r"\b(?:onLaunch|onLoad|onShow)\s*(?:\(|:\s*function)")
IGNORE_MARKER_RE = re.compile(r"wxmp-guard:\s*ignore\b", re.IGNORECASE)

SEVERITY_RANK = {"blocker": 2, "warning": 1}

CATEGORY_LABELS = {
    "ai_deep_synthesis": "深度合成 / AI 误判高危词",
    "commerce_payment": "个人主体禁用收费与支付",
    "ugc_social": "个人主体禁用 UGC 社交",
    "regulated_industry": "强监管金融与医疗红线",
    "network_external": "外部网络与大模型接口调用",
    "project_config": "工程配置与打包防呆",
    "ux_forced_login": "强制登录体验驳回风险",
    "privacy_blocked": "个人主体禁用隐私组件",
}


@dataclasses.dataclass
class AuditFinding:
    """单条小程序过审风险命中项。"""

    rule_id: str
    category: str
    severity: str  # blocker | warning
    title: str
    file: str
    line: int
    snippet: str
    why: str
    suggestion: str

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def resolve_miniprogram_root(project_dir: Path) -> tuple[Path, dict[str, Any] | None]:
    """定位小程序源码根目录（兼容 project.config.json 中配置了 miniprogramRoot 的工程）。"""
    cfg_path = project_dir / "project.config.json"
    cfg_data: dict[str, Any] | None = None
    if cfg_path.is_file():
        try:
            cfg_data = load_json(cfg_path)
        except (OSError, json.JSONDecodeError):
            cfg_data = None

    if cfg_data and isinstance(cfg_data.get("miniprogramRoot"), str):
        sub = (project_dir / cfg_data["miniprogramRoot"]).resolve()
        if sub.is_dir():
            return sub, cfg_data
    return project_dir.resolve(), cfg_data


def check_project_and_app_config(
    project_dir: Path,
    mp_root: Path,
    cfg_data: dict[str, Any] | None,
) -> tuple[list[AuditFinding], str | None, list[str]]:
    """检查 project.config.json 与 app.json 工程配置防呆，返回 (命中列表, 首页路径, 全部注册页面)。"""
    findings: list[AuditFinding] = []
    home_page: str | None = None
    registered_pages: list[str] = []

    cfg_path = project_dir / "project.config.json"
    if not cfg_path.is_file():
        findings.append(
            AuditFinding(
                rule_id="CFG-000",
                category="project_config",
                severity="warning",
                title="根目录缺少 project.config.json",
                file="project.config.json",
                line=1,
                snippet="(missing file)",
                why="缺少工程配置文件可能导致开发者工具上传时未应用 packOptions.ignore 或编译设置不一致。",
                suggestion="在项目根目录补充标准 project.config.json，并配置 packOptions.ignore 排除测试与内部文档。",
            )
        )
    elif cfg_data is None:
        findings.append(
            AuditFinding(
                rule_id="CFG-000",
                category="project_config",
                severity="blocker",
                title="project.config.json JSON 语法解析失败",
                file="project.config.json",
                line=1,
                snippet="(invalid json)",
                why="配置文件损坏会导致微信开发者工具无法正常加载或上传代码包。",
                suggestion="修复 project.config.json 的 JSON 格式错误（检查多余逗号或引号）。",
            )
        )
    else:
        appid = str(cfg_data.get("appid", "")).strip()
        if not appid or appid.lower() == "touristappid":
            findings.append(
                AuditFinding(
                    rule_id="CFG-001",
                    category="project_config",
                    severity="blocker",
                    title="project.config.json 仍为游客模式 AppID（touristappid）或为空",
                    file="project.config.json",
                    line=1,
                    snippet=f'"appid": "{appid}"',
                    why="游客 AppID 无法上传代码包提审，且部分真机预览能力受限。",
                    suggestion="在微信公众平台复制您的正式小程序 AppID 填入 project.config.json（切勿把真实 AppID 泄露到公开教程或开源模板）。",
                )
            )

        # 检查是否存在可能误打包的测试/文档文件，而 packOptions.ignore 未覆盖
        pack_ignore = cfg_data.get("packOptions", {}).get("ignore", [])
        ignore_values = {
            str(item.get("value", "")).strip().rstrip("/")
            for item in pack_ignore
            if isinstance(item, dict)
        }
        leaky_candidates = []
        for name in ("tests", "test", "__tests__", "scripts", "docs", "README.md"):
            if (mp_root / name).exists() and name not in ignore_values:
                # 若存在通配 *.md 规则则不报 README.md
                if name.endswith(".md") and any("md" in v.lower() for v in ignore_values):
                    continue
                leaky_candidates.append(name)
        if leaky_candidates:
            findings.append(
                AuditFinding(
                    rule_id="CFG-002",
                    category="project_config",
                    severity="blocker",
                    title=f"packOptions.ignore 未排除非发布目录/文档：{', '.join(leaky_candidates)}",
                    file="project.config.json",
                    line=1,
                    snippet=f"unignored: {leaky_candidates}",
                    why="把测试脚本、Markdown 说明或内部笔记打包上传不仅增大体积，还可能因说明文本里出现 AI/测试字样触发机审误拒！",
                    suggestion="在 project.config.json 的 packOptions.ignore 中为上述目录/文件补齐忽略规则（type: folder / glob / file）。",
                )
            )

    app_json_path = mp_root / "app.json"
    if not app_json_path.is_file():
        findings.append(
            AuditFinding(
                rule_id="CFG-003",
                category="project_config",
                severity="blocker",
                title="缺少核心入口文件 app.json",
                file="app.json",
                line=1,
                snippet="(missing app.json)",
                why="微信小程序必须包含有效的 app.json 声明页面路径与全局窗口配置。",
                suggestion="确认传入的 --project 目录指向小程序根目录，并补齐 app.json。",
            )
        )
        return findings, home_page, registered_pages

    try:
        app_cfg = load_json(app_json_path)
    except (OSError, json.JSONDecodeError):
        findings.append(
            AuditFinding(
                rule_id="CFG-003",
                category="project_config",
                severity="blocker",
                title="app.json JSON 格式错误",
                file="app.json",
                line=1,
                snippet="(invalid json)",
                why="app.json 无法解析会导致编译直接失败。",
                suggestion="修复 app.json 的合法 JSON 格式。",
            )
        )
        return findings, home_page, registered_pages

    pages = app_cfg.get("pages", [])
    if not isinstance(pages, list) or not pages:
        findings.append(
            AuditFinding(
                rule_id="CFG-003",
                category="project_config",
                severity="blocker",
                title="app.json 中未注册任何 pages 页面",
                file="app.json",
                line=1,
                snippet='"pages": []',
                why="空页面配置无法通过编译与审核。",
                suggestion="至少注册 1 个具备完整功能的有效首页路径。",
            )
        )
    else:
        registered_pages = [str(p).strip().lstrip("/") for p in pages if str(p).strip()]
        home_page = registered_pages[0]
        for p in registered_pages:
            wxml_ok = (mp_root / f"{p}.wxml").is_file() or (mp_root / f"{p}.xml").is_file()
            js_ok = (mp_root / f"{p}.js").is_file() or (mp_root / f"{p}.ts").is_file()
            if not (wxml_ok and js_ok):
                findings.append(
                    AuditFinding(
                        rule_id="CFG-003",
                        category="project_config",
                        severity="blocker",
                        title=f"app.json 注册页面缺少实体文件：{p}",
                        file="app.json",
                        line=1,
                        snippet=f'missing .wxml or .js for "{p}"',
                        why="缺失页面文件会导致编译报错或审核员点击白屏直接驳回。",
                        suggestion=f"补齐 {p}.wxml / {p}.js，或从 app.json 的 pages 列表中删除无效页面路径。",
                    )
                )

        # 检查 pages/ 目录下是否存在未注册的孤儿页面目录
        pages_dir = mp_root / "pages"
        if pages_dir.is_dir():
            reg_dirs = {str(Path(p).parent.as_posix()) for p in registered_pages}
            for child in sorted(pages_dir.iterdir()):
                if child.is_dir():
                    rel_child = f"pages/{child.name}"
                    has_wxml = any(child.glob("*.wxml"))
                    if has_wxml and rel_child not in reg_dirs:
                        findings.append(
                            AuditFinding(
                                rule_id="CFG-004",
                                category="project_config",
                                severity="warning",
                                title=f"存在未在 app.json 注册的孤儿页面目录：{rel_child}",
                                file=rel_child,
                                line=1,
                                snippet=f"unregistered page dir: {rel_child}",
                                why="残留废弃页面目录不仅占包体积，如果其中保留了旧版敏感词仍可能被机审静态扫描命中。",
                                suggestion=f"若 {rel_child} 已废弃请删除或加入 packOptions.ignore；若需上线请注册进 app.json。",
                            )
                        )

        # 校验 tabBar 路径是否均存在于 pages 中
        tab_list = app_cfg.get("tabBar", {}).get("list", [])
        if isinstance(tab_list, list):
            for tab in tab_list:
                tp = str(tab.get("pagePath", "")).strip().lstrip("/")
                if tp and tp not in registered_pages:
                    findings.append(
                        AuditFinding(
                            rule_id="CFG-005",
                            category="project_config",
                            severity="blocker",
                            title=f"tabBar 页面路径未在 app.json.pages 中注册：{tp}",
                            file="app.json",
                            line=1,
                            snippet=f'tabBar pagePath "{tp}" not in pages',
                            why="未注册的 tabBar 路径会导致小程序启动失败。",
                            suggestion=f"将 {tp} 加入 app.json 的 pages 数组，或修正 tabBar.list 配置。",
                        )
                    )

    return findings, home_page, registered_pages


def scan_source_and_privacy(
    mp_root: Path,
    word_rules_cfg: dict[str, Any],
    privacy_cfg: dict[str, Any],
    home_page: str | None,
) -> tuple[list[AuditFinding], dict[str, list[str]], int, int]:
    """扫描小程序源码敏感词、外部接口、强制登录反模式与 wx.* 隐私 API 调用。"""
    ignored_dirs = set(word_rules_cfg.get("ignored_dirs", []))
    scan_exts = {e.lower() for e in word_rules_cfg.get("scan_extensions", [])}
    ext_ai_domains = [d.lower() for d in word_rules_cfg.get("external_ai_domains", [])]
    compiled_word_rules = [(r, re.compile(r["pattern"])) for r in word_rules_cfg.get("word_rules", [])]

    privacy_apis = privacy_cfg.get("privacy_apis", [])
    privacy_patterns = [
        (item, re.compile(r"\b" + re.escape(item["api"]) + r"\s*\("))
        for item in privacy_apis
    ]
    # 额外匹配 WXML 中的 open-type="getPhoneNumber" / chooseAvatar
    wxml_phone_re = re.compile(r"open-type\s*=\s*['\"]getPhoneNumber['\"]")
    wxml_avatar_re = re.compile(r"open-type\s*=\s*['\"]chooseAvatar['\"]")

    findings: list[AuditFinding] = []
    detected_privacy: dict[str, list[str]] = {}
    scanned_files = 0
    ignored_markers = 0

    for full_path in sorted(mp_root.rglob("*")):
        if not full_path.is_file():
            continue
        rel_path = full_path.relative_to(mp_root)
        if set(rel_path.parts[:-1]) & ignored_dirs:
            continue
        if rel_path.name == "project.config.json" or rel_path.name == "project.private.config.json":
            continue
        if rel_path.suffix.lower() not in scan_exts:
            continue

        text = full_path.read_text(encoding="utf-8", errors="replace")
        lines = text.splitlines()
        rel_str = rel_path.as_posix()
        scanned_files += 1

        is_entry_or_home = rel_str in {"app.js", "app.ts"} or (
            home_page is not None and rel_str in {f"{home_page}.js", f"{home_page}.ts", f"{home_page}.wxml", f"{home_page}.xml"}
        )

        # 1. 逐行扫描敏感词、外部网络调用与隐私 API
        for idx, raw_line in enumerate(lines, start=1):
            if IGNORE_MARKER_RE.search(raw_line):
                ignored_markers += 1
                continue
            stripped = raw_line.strip()
            if not stripped:
                continue

            # 跳过纯注释行
            is_comment = bool(COMMENT_LINE_RE.match(raw_line))
            if not is_comment:
                for rule, rx in compiled_word_rules:
                    if rx.search(raw_line):
                        findings.append(
                            AuditFinding(
                                rule_id=rule["id"],
                                category=rule["category"],
                                severity=rule["severity"],
                                title=rule["title"],
                                file=rel_str,
                                line=idx,
                                snippet=stripped[:150],
                                why=rule["why"],
                                suggestion=rule["replacement_suggestion"],
                            )
                        )

                # 检测外部 AI 域名直连
                lower_line = raw_line.lower()
                matched_domain = next((d for d in ext_ai_domains if d in lower_line), None)
                if matched_domain:
                    findings.append(
                        AuditFinding(
                            rule_id="WX-NET-001",
                            category="network_external",
                            severity="blocker",
                            title=f"检测到外部大模型 API 域名调用（{matched_domain}）",
                            file=rel_str,
                            line=idx,
                            snippet=stripped[:150],
                            why="个人主体小程序直连外部大模型接口既无法通过微信合法域名校验，也必然触发深度合成/AI 服务资质拒审。",
                            suggestion="个人主体工具建议改为 100% 纯本地离线公式计算（has_ai: false），移除外部大模型请求。",
                        )
                    )
                elif WX_REQUEST_RE.search(raw_line):
                    findings.append(
                        AuditFinding(
                            rule_id="WX-NET-002",
                            category="network_external",
                            severity="warning",
                            title="检测到 wx.request / 网络请求调用（需核对 HTTPS 合法域名备案）",
                            file=rel_str,
                            line=idx,
                            snippet=stripped[:150],
                            why="未在微信公众平台配置已备案 HTTPS request 合法域名会导致真机请求失败，且需确保未上传用户隐私数据。",
                            suggestion="若仅做本地算账/查询工具，强烈建议移除外部网络请求保持纯离线；若确需联网，请提前配齐已备案 HTTPS 域名并在隐私指引如实说明。",
                        )
                    )

                # 扫描 wx.* 隐私 API 调用
                for p_item, p_rx in privacy_patterns:
                    if p_rx.search(raw_line):
                        api_name = p_item["api"]
                        detected_privacy.setdefault(api_name, []).append(f"{rel_str}:{idx}")
                        if p_item.get("friction_level") == "blocked_personal":
                            findings.append(
                                AuditFinding(
                                    rule_id="WX-PRV-001",
                                    category="privacy_blocked",
                                    severity="blocker",
                                    title=f"个人主体禁用隐私接口：{api_name}",
                                    file=rel_str,
                                    line=idx,
                                    snippet=stripped[:150],
                                    why="个人主体小程序不支持获取用户手机号等企业专属能力，保留调用会导致功能异常或直接拒审。",
                                    suggestion=p_item.get("better_alternative") or "请移除该接口调用。",
                                )
                            )

                if rel_path.suffix.lower() in {".wxml", ".xml"}:
                    if wxml_phone_re.search(raw_line):
                        detected_privacy.setdefault("wx.getPhoneNumber", []).append(f"{rel_str}:{idx}")
                        findings.append(
                            AuditFinding(
                                rule_id="WX-PRV-001",
                                category="privacy_blocked",
                                severity="blocker",
                                title="WXML 中包含个人主体禁用的 open-type='getPhoneNumber' 按钮",
                                file=rel_str,
                                line=idx,
                                snippet=stripped[:150],
                                why="个人主体不支持手机号快速验证组件，提审必拒或真机报错。",
                                suggestion="删除 getPhoneNumber 按钮，纯工具类小程序建议完全零登录即开即用。",
                            )
                        )
                    if wxml_avatar_re.search(raw_line):
                        detected_privacy.setdefault("wx.chooseAvatar", []).append(f"{rel_str}:{idx}")

        # 2. 首页/入口强制登录反模式检查
        if is_entry_or_home:
            if rel_path.suffix.lower() in {".js", ".ts"} and LIFECYCLE_ENTRY_RE.search(text):
                for idx, raw_line in enumerate(lines, start=1):
                    if COMMENT_LINE_RE.match(raw_line) or IGNORE_MARKER_RE.search(raw_line):
                        continue
                    if FORCED_LOGIN_API_RE.search(raw_line):
                        findings.append(
                            AuditFinding(
                                rule_id="WX-UX-001",
                                category="ux_forced_login",
                                severity="blocker",
                                title="入口或首页疑似存在「未体验核心功能前强制登录/索权」反模式",
                                file=rel_str,
                                line=idx,
                                snippet=raw_line.strip()[:150],
                                why="微信审核规范明确禁止小程序一打开就强制要求用户登录、授权头像或跳转登录页才能体验核心工具功能。",
                                suggestion="移除 app.js/首页 onLoad 中的强制登录弹窗；让用户免登录直接使用核心功能，或完全去掉登录体系。",
                            )
                        )

    return findings, detected_privacy, scanned_files, ignored_markers


def build_report(
    project_dir: Path,
    mp_root: Path,
    findings: list[AuditFinding],
    detected_privacy: dict[str, list[str]],
    privacy_cfg: dict[str, Any],
    cat_cfg: dict[str, Any],
    scanned_files: int,
    ignored_markers: int,
    registered_pages: list[str],
) -> dict[str, Any]:
    """组装结构化体检报告与《用户隐私保护指引》官方勾选对照单。"""
    findings.sort(key=lambda f: (-SEVERITY_RANK.get(f.severity, 0), f.file, f.line, f.rule_id))
    blockers = [f for f in findings if f.severity == "blocker"]
    warnings = [f for f in findings if f.severity == "warning"]

    if blockers:
        verdict = "BLOCKED"
        verdict_zh = "红灯阻断（提审前必须先处理全部 Blocker 拒审高危项）"
    elif warnings:
        verdict = "WARNING"
        verdict_zh = "黄灯提示（0 硬红灯，建议确认黄灯项与隐私勾选表后再提审）"
    else:
        verdict = "PASS"
        verdict_zh = "绿灯就绪（静态排雷 0 命中，可按隐私反推表核对后台后提审）"

    # 预判是否满足个人主体去敏零 AI 状态（has_ai: false）
    ai_blockers = [f for f in findings if f.category in {"ai_deep_synthesis"} or f.rule_id == "WX-NET-001"]
    estimated_has_ai = len(ai_blockers) > 0

    # 生成《用户隐私保护指引》反推勾选单
    must_check_items: list[dict[str, Any]] = []
    optimization_tips: list[dict[str, Any]] = []
    seen_privacy_labels: set[str] = set()

    for api_def in privacy_cfg.get("privacy_apis", []):
        api_name = api_def["api"]
        if api_name in detected_privacy:
            locs = detected_privacy[api_name]
            if api_def.get("must_declare"):
                seen_privacy_labels.add(api_def["privacy_item"])
                must_check_items.append(
                    {
                        "privacy_item": api_def["privacy_item"],
                        "api": api_name,
                        "locations": locs,
                        "purpose_template": api_def["purpose_template"],
                        "friction_level": api_def["friction_level"],
                    }
                )
            if api_def.get("better_alternative"):
                optimization_tips.append(
                    {
                        "api": api_name,
                        "locations": locs,
                        "alternative": api_def["better_alternative"],
                    }
                )

    all_privacy_labels = sorted(
        {a["privacy_item"] for a in privacy_cfg.get("privacy_apis", []) if a.get("must_declare")}
    )
    do_not_check_items = [lbl for lbl in all_privacy_labels if lbl not in seen_privacy_labels]

    # 生成可直接喂给 AI 的去敏整改指令包
    ai_fix_prompts = [
        {
            "index": i,
            "severity": f.severity,
            "rule_id": f.rule_id,
            "location": f"{f.file}:{f.line}",
            "prompt": f"请修改 {f.file} 第 {f.line} 行（命中 {f.rule_id}：{f.title}）。处理方案：{f.suggestion}",
        }
        for i, f in enumerate(findings, start=1)
    ]

    return {
        "schema_version": "1.0.0",
        "tool": "wxmp-personal-audit-guard",
        "generated_at": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "project_name": project_dir.name,
        "miniprogram_root_rel": mp_root.relative_to(project_dir.resolve()).as_posix()
        if mp_root != project_dir.resolve()
        else ".",
        "verdict": verdict,
        "verdict_zh": verdict_zh,
        "estimated_has_ai": estimated_has_ai,
        "summary": {
            "scanned_source_files": scanned_files,
            "registered_pages_count": len(registered_pages),
            "blocker_count": len(blockers),
            "warning_count": len(warnings),
            "total_findings": len(findings),
            "inline_ignore_markers": ignored_markers,
            "privacy_items_to_declare": len(must_check_items),
        },
        "privacy_guide_reverse_map": {
            "must_check_in_mp_console": must_check_items,
            "do_not_check_unused": do_not_check_items,
            "zero_friction_optimizations": optimization_tips,
            "safe_non_privacy_apis_note": privacy_cfg.get("safe_non_privacy_apis_note", []),
        },
        "recommended_personal_categories": {
            "best_practice_tip": cat_cfg.get("best_practice_tip", ""),
            "recommended": cat_cfg.get("recommended_free_categories", [])[:4],
        },
        "findings": [f.to_dict() for f in findings],
        "ai_fix_prompts": ai_fix_prompts,
        "disclaimer": "本工具基于公开合规规范与一线个人主体实操经验做提审前静态排雷与隐私勾选反推辅助，不发起任何网络请求，最终审核结果以微信公众平台官方审核为准，不承诺必然过审，不提供任何绕过审核或伪造资质能力。",
    }


def render_markdown(report: dict[str, Any]) -> str:
    """渲染高可读性 Markdown 提审安检单与隐私反推勾选表。"""
    s = report["summary"]
    icon = {"BLOCKED": "🔴", "WARNING": "🟡", "PASS": "🟢"}.get(report["verdict"], "⚪")
    ai_flag = "⚠️ `true`（检出深度合成/AI 触发词或外部大模型调用，个人主体高危！）" if report["estimated_has_ai"] else "✅ `false`（纯本地无敏工具，契合个人主体快速过审特征）"

    lines: list[str] = [
        "# 个人主体微信小程序提审前安检报告（`wxmp-personal-audit-guard`）",
        "",
        f"- **最终裁定**：{icon} **`{report['verdict']}`** — {report['verdict_zh']}",
        f"- **被检工程**：`{report['project_name']}` | **扫描源码**：`{s['scanned_source_files']}` 个 | **注册页面**：`{s['registered_pages_count']}` 个",
        f"- **去敏深度合成预判（`estimated_has_ai`）**：{ai_flag}",
        f"- **问题统计**：红灯 **`{s['blocker_count']}`** / 黄灯 **`{s['warning_count']}`** | 需申报隐私项 **`{s['privacy_items_to_declare']}`** 项 | 行内豁免 `{s['inline_ignore_markers']}` 处",
        "",
        "## 一、《用户隐私保护指引》源码反推勾选单（照抄填后台）",
        "",
    ]

    prv = report["privacy_guide_reverse_map"]
    if not prv["must_check_in_mp_console"]:
        lines.append("✅ 全仓未检出需要申报的 `wx.*` 隐私采集接口！后台《用户隐私保护指引》选择「本小程序不收集用户隐私信息」即可（纯本机 `wx.setStorageSync` / `wx.showShareImageMenu` 无需申报）。")
    else:
        lines.extend(
            [
                "### ✅ 后台【必须勾选】的隐私条目与现成用途话术",
                "",
                "| 后台隐私勾选条目 | 源码命中 API | 源码定位 | 可直接复制的合规用途说明 |",
                "|---|---|---|---|",
            ]
        )
        for item in prv["must_check_in_mp_console"]:
            locs = ", ".join(item["locations"][:3]) + (f" 等 {len(item['locations'])} 处" if len(item["locations"]) > 3 else "")
            lines.append(f"| **{item['privacy_item']}** | `{item['api']}` | `{locs}` | {item['purpose_template']} |")

    lines.extend(
        [
            "",
            "### ❌ 后台【不要乱勾】的未调用隐私项（防止错报卡单）",
            "",
            "- 以下隐私项在源码中 **0 调用**，切勿在后台多余勾选："
            + "、".join(f"`{x}`" for x in prv["do_not_check_unused"]),
            "",
        ]
    )

    if prv["zero_friction_optimizations"]:
        lines.append("### 💡 降摩擦与免弹窗提速建议")
        lines.append("")
        for tip in prv["zero_friction_optimizations"]:
            lines.append(f"- **`{tip['api']}`**（`{', '.join(tip['locations'][:2])}`）：{tip['alternative']}")
        lines.append("")

    lines.extend(
        [
            "## 二、个人主体免资质类目组合建议（2026 实操）",
            "",
            f"> {report['recommended_personal_categories']['best_practice_tip']}",
            "",
            "| 推荐免资质类目 | 适配工具场景 |",
            "|---|---|",
        ]
    )
    for cat in report["recommended_personal_categories"]["recommended"]:
        lines.append(f"| **`{cat['primary']} > {cat['secondary']}`** | {' / '.join(cat['fit_scenarios'])} |")

    lines.extend(["", "## 三、拒审雷区与工程防呆明细", ""])
    if not report["findings"]:
        lines.append("🟢 全部静态过审安检项 0 命中！建议对照上方隐私反推表与《提审备注模板》直接提交审核。")
    else:
        for idx, f in enumerate(report["findings"], start=1):
            badge = "🔴 BLOCKER" if f["severity"] == "blocker" else "🟡 WARNING"
            lines.extend(
                [
                    f"### {idx}. [{badge}] `{f['rule_id']}` {f['title']}",
                    f"- **位置**：`{f['file']}:{f['line']}`",
                    f"- **命中片段**：`{f['snippet']}`",
                    f"- **拒审原因**：{f['why']}",
                    f"- **整改与替换方案**：{f['suggestion']}",
                    "",
                ]
            )

    if report["ai_fix_prompts"]:
        lines.extend(
            [
                "## 四、可直接复制喂给 AI 编程助手的一键去敏修复指令包",
                "",
                "```text",
                "请按以下个人主体微信小程序过审安检清单逐项整改代码与配置。要求：",
                "1) 保持核心计算/查询功能完整可用，严禁删除功能敷衍；",
                "2) 完成后重新运行 wxmp_audit_guard.py 确认红灯归零且 estimated_has_ai 为 false。",
                "",
            ]
        )
        for p in report["ai_fix_prompts"]:
            tag = "红灯必改" if p["severity"] == "blocker" else "黄灯确认"
            lines.append(f"[{p['index']}][{tag}][{p['rule_id']}] {p['prompt']}")
        lines.extend(["```", ""])

    lines.extend(
        [
            "---",
            f"> **合规免责声明**：{report['disclaimer']}",
            "",
        ]
    )
    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    base_rules = Path(__file__).resolve().parent.parent / "rules"
    parser = argparse.ArgumentParser(
        prog="wxmp_audit_guard.py",
        description="个人主体微信小程序提审前纯本地静态安检与《用户隐私保护指引》反推工具。",
    )
    parser.add_argument("--project", required=True, help="微信小程序本地工程根目录路径")
    parser.add_argument("--words-rules", default=str(base_rules / "sensitive_words_replace.json"))
    parser.add_argument("--privacy-rules", default=str(base_rules / "wx_privacy_api_map.json"))
    parser.add_argument("--category-rules", default=str(base_rules / "personal_categories_2026.json"))
    parser.add_argument("--format", choices=["markdown", "md", "json"], default="markdown")
    parser.add_argument("--output", default=None, help="可选：将报告写入本地文件")
    parser.add_argument("--fail-on", choices=["blocker", "warning", "none"], default="blocker")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    project_dir = Path(args.project).resolve()
    if not project_dir.is_dir():
        print(f"错误：小程序工程目录不存在：{project_dir}", file=sys.stderr)
        return 1

    word_rules_cfg = load_json(Path(args.words_rules).resolve())
    privacy_cfg = load_json(Path(args.privacy_rules).resolve())
    cat_cfg = load_json(Path(args.category_rules).resolve())

    mp_root, cfg_data = resolve_miniprogram_root(project_dir)
    cfg_findings, home_page, reg_pages = check_project_and_app_config(project_dir, mp_root, cfg_data)
    src_findings, detected_privacy, scanned_files, ignored_markers = scan_source_and_privacy(
        mp_root=mp_root,
        word_rules_cfg=word_rules_cfg,
        privacy_cfg=privacy_cfg,
        home_page=home_page,
    )

    report = build_report(
        project_dir=project_dir,
        mp_root=mp_root,
        findings=cfg_findings + src_findings,
        detected_privacy=detected_privacy,
        privacy_cfg=privacy_cfg,
        cat_cfg=cat_cfg,
        scanned_files=scanned_files,
        ignored_markers=ignored_markers,
        registered_pages=reg_pages,
    )

    rendered = json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json" else render_markdown(report)
    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(rendered + "\n", encoding="utf-8")

    print(rendered)

    if args.fail_on == "blocker" and report["summary"]["blocker_count"] > 0:
        return 2
    if args.fail_on == "warning" and report["summary"]["total_findings"] > 0:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
