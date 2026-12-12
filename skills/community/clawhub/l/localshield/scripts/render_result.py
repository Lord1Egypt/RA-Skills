"""Render a LocalShield decision JSON as a self-contained HTML evidence panel."""

from __future__ import annotations

import argparse
import html
import json
import sys
import uuid
from pathlib import Path
from typing import Any


DECISION_STYLES = {
    "PASS": ("pass", "可继续"),
    "WARN": ("warn", "等待确认"),
    "BLOCK": ("block", "禁止原文件外发"),
    "REVIEW_REQUIRED": ("review", "转人工复核"),
    "AUDIT": ("audit", "仅审计"),
}

TYPE_LABELS = {
    "CN_PHONE": "中国大陆手机号",
    "EMAIL": "邮箱地址",
    "CN_ID_CARD": "居民身份证号",
    "BANK_ACCOUNT": "银行账户",
    "UNIFIED_SOCIAL_CREDIT_CODE": "统一社会信用代码",
    "CERTIFICATE_IDENTIFIER": "证书编号",
    "FINANCIAL_AMOUNT": "财务金额",
    "ORGANIZATION": "组织/公司名称",
    "CONTRACT_IDENTIFIER": "合同/报价编号",
    "SENSITIVE_DATE": "敏感日期",
    "CONFIDENTIAL_CONTEXT": "策略敏感上下文",
    "SEMANTIC_CONFIDENTIAL_CONTEXT": "语义敏感上下文",
}
CATEGORY_LABELS = {"credential": "凭据", "personal": "个人信息", "financial": "财务", "confidential": "机密业务", "unknown": "未知"}
SEVERITY_LABELS = {"critical": "严重", "high": "高", "medium": "中", "low": "低", "unknown": "未知"}
ENUM_LABELS = {
    "workbuddy": "WorkBuddy",
    "generic": "通用宿主",
    "qoder": "Qoder",
    "trae": "TRAE Work",
    "audit": "审计",
    "upload": "上传",
    "publish": "发布",
    "share": "共享",
    "send": "发送",
    "commit": "提交",
    "summarize": "摘要",
    "gate": "门禁",
    "sanitize": "脱敏",
    "external_partner": "外部合作方",
    "external_cloud": "外部云端",
    "public_web": "公开网站",
    "public_repo": "公开代码仓库",
    "internal": "内部系统",
    "local": "本机",
    "unknown": "未知目的地",
    "openvino-linear": "OpenVINO 线性模型",
    "python-linear": "Python 线性模型",
    "request_user_confirmation": "请求用户确认",
    "use_sanitized_copy_or_request_policy_exception": "使用脱敏副本或申请策略例外",
    "continue_with_original": "继续使用原文件",
    "manual_review": "人工复核",
}
LIMITATION_LABELS = {
    "image_text_ocr": "图片文字 OCR",
    "complex_embedded_objects": "复杂嵌入对象",
    "encrypted_documents": "加密文档",
    "unsupported_file_formats": "未支持文件格式",
    "input_not_scanned": "输入未完成扫描",
}


def _text(value: Any, default: str = "-") -> str:
    if value is None or value == "":
        return default
    return str(value)


def _escape(value: Any, default: str = "-") -> str:
    return html.escape(_text(value, default), quote=True)


def _basename(value: Any) -> str:
    if not value:
        return "-"
    # Paths are displayed by name only to avoid exposing local directory details.
    return Path(str(value)).name or "-"


def _short_hash(value: Any) -> str:
    value = _text(value, "-")
    return value if value == "-" or len(value) <= 20 else f"{value[:12]}...{value[-8:]}"


def _label(value: Any, labels: dict[str, str]) -> str:
    raw = _text(value, "unknown")
    return f"{labels.get(raw, raw)} ({raw})" if raw in labels else raw


def _list_text(value: Any) -> str:
    if isinstance(value, (list, tuple)):
        return ", ".join(_text(item) for item in value) if value else "-"
    return _text(value)


def _limitations_text(value: Any) -> str:
    if isinstance(value, (list, tuple)):
        return ", ".join(LIMITATION_LABELS.get(str(item), str(item)) for item in value) if value else "无"
    return LIMITATION_LABELS.get(str(value), _text(value))


def _location_text(location: dict[str, Any]) -> str:
    line = _text(location.get("line"), "-")
    page = location.get("page")
    part = location.get("part")
    if part:
        text = str(part)
    else:
        text = f"第 {line} 行"
    if page is not None:
        text += f" / 第 {page} 页"
    return text


def _row(label: str, value: Any, css: str = "") -> str:
    return f'<div class="row"><span class="key">{html.escape(label)}</span><span class="value {css}">{_escape(value)}</span></div>'


def _decision(result: dict[str, Any]) -> str:
    return _text(result.get("effective_decision") or result.get("decision"), "REVIEW_REQUIRED").upper()


def render_result_html(result: dict[str, Any]) -> str:
    """Return a self-contained panel using only safe, masked result fields."""
    decision = _decision(result)
    style, decision_label = DECISION_STYLES.get(decision, ("review", "转人工复核"))
    request = result.get("request") if isinstance(result.get("request"), dict) else {}
    input_info = result.get("input") if isinstance(result.get("input"), dict) else {}
    model = result.get("model") if isinstance(result.get("model"), dict) else {}
    privacy = result.get("privacy") if isinstance(result.get("privacy"), dict) else {}
    artifacts = result.get("artifacts") if isinstance(result.get("artifacts"), dict) else {}
    findings = result.get("findings") if isinstance(result.get("findings"), list) else []
    warnings = result.get("warnings") if isinstance(result.get("warnings"), list) else []
    risk_level = _text(result.get("risk_level"), "unknown").upper()
    score = _text(result.get("risk_score"), "-")
    source_name = _basename(input_info.get("name") or input_info.get("path"))
    finding_rows: list[str] = []
    type_counts: dict[str, int] = {}
    category_counts: dict[str, int] = {}
    severity_counts: dict[str, int] = {}
    for index, finding in enumerate(findings, start=1):
        if not isinstance(finding, dict):
            continue
        location = finding.get("location") if isinstance(finding.get("location"), dict) else {}
        location_text = _location_text(location)
        severity = _text(finding.get("severity"), "unknown").lower()
        finding_type = _text(finding.get("type"), "unknown")
        category = _text(finding.get("category"), "unknown")
        type_counts[finding_type] = type_counts.get(finding_type, 0) + 1
        category_counts[category] = category_counts.get(category, 0) + 1
        severity_counts[severity] = severity_counts.get(severity, 0) + 1
        finding_rows.append(
            "<tr>"
            f"<td>{index}</td>"
            f"<td>{_escape(location_text)}</td>"
            f"<td class=mono>{_escape(_label(finding_type, TYPE_LABELS))}</td>"
            f"<td>{_escape(_label(category, CATEGORY_LABELS))}</td>"
            f"<td><span class=severity-{html.escape(severity, quote=True)}>{_escape(_label(severity, SEVERITY_LABELS))}</span></td>"
            f"<td class=mono>{_escape(finding.get('evidence_preview'))}</td>"
            "</tr>"
        )
    if not finding_rows:
        finding_rows.append('<tr><td colspan="6" class="empty">未发现风险项</td></tr>')
    warning_html = "".join(f"<li>{_escape(item)}</li>" for item in warnings if item)
    if not warning_html:
        warning_html = '<li class="muted">无</li>'
    sanitized = artifacts.get("sanitized_recheck") if isinstance(artifacts.get("sanitized_recheck"), dict) else {}
    usable = sanitized.get("usable")
    usable_text = "是" if usable is True else "否" if usable is False else "-"
    model_devices = _list_text(model.get("execution_devices") or model.get("selected_device") or "-")
    available_devices = _list_text(model.get("available_devices") or "-")
    coverage = result.get("coverage") if isinstance(result.get("coverage"), dict) else {}
    metrics = result.get("analysis_metrics") if isinstance(result.get("analysis_metrics"), dict) else {}
    consistency = sanitized.get("finding_output_consistency") if isinstance(sanitized.get("finding_output_consistency"), dict) else {}
    residual_currency = sanitized.get("residual_currency_check") if isinstance(sanitized.get("residual_currency_check"), dict) else {}
    def _count_chips(counts: dict[str, int], labels: dict[str, str]) -> str:
        return " ".join(
            f'<span class="chip">{_escape(labels.get(key, key))} {value}</span>'
            for key, value in sorted(counts.items())
        ) or '<span class="muted">无</span>'
    rendered_finding_count = len(finding_rows) if findings else 0
    return f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline';">
<title>LocalShield 决策结果面板</title>
<style>
:root {{ --bg:#f4f7fb; --card:#fff; --ink:#172033; --muted:#667085; --line:#dfe5ee; --blue:#155eef; --green:#15803d; --amber:#b45309; --red:#b42318; }}
* {{ box-sizing:border-box; }} body {{ margin:0; padding:24px; background:var(--bg); color:var(--ink); font:14px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI","Microsoft YaHei",sans-serif; }}
.wrap {{ max-width:1120px; margin:auto; }} h1 {{ margin:0; font-size:22px; }} .sub {{ color:var(--muted); font-size:12px; margin:4px 0 18px; word-break:break-all; }}
.banner {{ display:flex; align-items:center; gap:18px; padding:16px 20px; color:#fff; border-radius:10px; margin-bottom:16px; background:#475467; }}
.banner.pass {{ background:var(--green); }} .banner.warn {{ background:var(--amber); }} .banner.block,.banner.review {{ background:var(--red); }} .banner.audit {{ background:var(--blue); }}
.decision {{ font-size:30px; font-weight:800; letter-spacing:.5px; }} .decision-note {{ opacity:.95; }}
.grid {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:12px; margin-bottom:16px; }} .card {{ background:var(--card); border:1px solid var(--line); border-radius:8px; padding:14px; min-width:0; }}
.card h2 {{ margin:0 0 8px; font-size:12px; color:var(--muted); text-transform:uppercase; letter-spacing:.3px; }} .row {{ display:flex; justify-content:space-between; gap:12px; padding:6px 0; border-bottom:1px dashed var(--line); }} .row:last-child {{ border:0; }} .key {{ color:var(--muted); }} .value {{ text-align:right; font-family:Consolas,ui-monospace,monospace; overflow-wrap:anywhere; }}
table {{ width:100%; border-collapse:collapse; background:var(--card); border:1px solid var(--line); border-radius:8px; overflow:hidden; }} th,td {{ padding:8px 10px; border-bottom:1px solid var(--line); text-align:left; vertical-align:top; }} th {{ color:var(--muted); background:#f8fafc; font-size:11px; }} tr:last-child td {{ border:0; }} .mono {{ font-family:Consolas,ui-monospace,monospace; font-size:12px; overflow-wrap:anywhere; }}
.severity-critical,.severity-high {{ color:var(--red); font-weight:700; }} .severity-medium {{ color:var(--amber); font-weight:700; }} .severity-low {{ color:var(--muted); }} .empty,.muted {{ color:var(--muted); }} ul {{ margin:0; padding-left:18px; }} .chips {{ display:flex; flex-wrap:wrap; gap:6px; margin:8px 0 14px; }} .chip {{ display:inline-block; padding:3px 7px; border:1px solid var(--line); border-radius:999px; color:var(--muted); font-size:11px; background:#f8fafc; }} .coverage-note {{ color:var(--amber); font-size:12px; margin-top:8px; }} .foot {{ color:var(--muted); font-size:11px; margin-top:14px; text-align:center; }}
@media (max-width:760px) {{ body {{ padding:14px; }} .grid {{ grid-template-columns:repeat(2,minmax(0,1fr)); }} .banner {{ align-items:flex-start; flex-direction:column; gap:4px; }} }}
</style>
</head>
<body><main class="wrap">
<h1>LocalShield 决策结果面板</h1>
<div class="sub">基于真实 JSON 结果生成的辅助展示页，不是宿主 Agent 原生界面 · request_id {_escape(result.get('request_id'))} · {_escape(result.get('created_at'))}</div>
<section class="banner {style}"><div class="decision">{_escape(decision)}</div><div class="decision-note">{_escape(decision_label)} · 输入风险等级 {_escape(risk_level)} · 输入风险评分 {_escape(metrics.get('input_risk_score', score))} · 输入发现 {_escape(metrics.get('input_finding_count', rendered_finding_count))} 项</div></section>
<section class="grid">
<div class="card"><h2>请求</h2>{_row('宿主', _label(request.get('host_profile'), ENUM_LABELS))}{_row('动作', _label(request.get('action'), ENUM_LABELS))}{_row('目的地', _label(request.get('destination'), ENUM_LABELS))}{_row('模式', _label(request.get('mode'), ENUM_LABELS))}</div>
<div class="card"><h2>输入</h2>{_row('文件', source_name)}{_row('格式', input_info.get('format'))}{_row('行数', input_info.get('line_count'))}{_row('SHA-256', _short_hash(input_info.get('sha256')))}</div>
<div class="card"><h2>本地 AI</h2>{_row('后端', _label(model.get('backend'), ENUM_LABELS))}{_row('请求设备', model.get('requested_device'))}{_row('执行设备', model_devices)}{_row('可用设备', available_devices)}</div>
<div class="card"><h2>隐私与副本</h2>{_row('网络调用', privacy.get('network_calls'))}{_row('原件覆盖', privacy.get('original_overwritten'))}{_row('副本复检结论', sanitized.get('decision'))}{_row('副本可用', usable_text)}{_row('需人工复核', '是' if sanitized.get('manual_review_required') else '否' if sanitized else '-')}</div>
</section>
<section class="grid">
<div class="card"><h2>输入风险</h2>{_row('输入发现项', metrics.get('input_finding_count'))}{_row('输入风险评分', metrics.get('input_risk_score'))}</div>
<div class="card"><h2>副本复检风险</h2>{_row('复检发现项', sanitized.get('post_sanitization_finding_count'))}{_row('复检风险评分', sanitized.get('post_sanitization_risk_score'))}{_row('复检风险等级', sanitized.get('post_sanitization_risk_level'))}{_row('独立金额复核', residual_currency.get('status'))}{_row('显式币种残留项', residual_currency.get('finding_count'))}<div class="coverage-note">独立金额复核仅覆盖带显式币种的文本，不代表所有敏感内容均已移除。</div></div>
<div class="card"><h2>未解决项</h2>{_row('需人工判断', sanitized.get('manual_review_finding_count'))}{_row('脱敏校验失败', sanitized.get('failed_redaction_finding_count'))}</div>
<div class="card"><h2>发现-输出一致性</h2>{_row('校验结论', consistency.get('status'))}{_row('目标发现项', consistency.get('redaction_target_finding_count'))}{_row('已验证移除', consistency.get('verified_removed_finding_count'))}</div>
</section>
<h2>风险位置（{rendered_finding_count} 项）</h2><div class="chips"><span class="key">按类型：</span>{_count_chips(type_counts, TYPE_LABELS)}</div><div class="chips"><span class="key">按类别：</span>{_count_chips(category_counts, CATEGORY_LABELS)}</div><div class="chips"><span class="key">按严重度：</span>{_count_chips(severity_counts, SEVERITY_LABELS)}</div><table><thead><tr><th>#</th><th>位置</th><th>类型</th><th>类别</th><th>严重度</th><th>掩码证据</th></tr></thead><tbody>{''.join(finding_rows)}</tbody></table>
<section class="grid" style="margin-top:16px"><div class="card"><h2>后续动作</h2>{_row('next_action', _label(result.get('next_action'), ENUM_LABELS))}</div><div class="card"><h2>脱敏产物</h2>{_row('文件', _basename(artifacts.get('sanitized_file')))}{_row('审计', _basename(artifacts.get('audit_file')))}</div><div class="card"><h2>扫描覆盖</h2>{_row('确定性规则', coverage.get('deterministic_findings'))}{_row('语义风险', coverage.get('semantic_findings'))}{_row('需人工复核', coverage.get('manual_review_findings'))}{_row('限制项', _limitations_text(coverage.get('unscanned_or_limited')))}<div class="coverage-note">{_escape(coverage.get('note'), '当前结果未提供覆盖说明。')}</div></div><div class="card"><h2>警告</h2><ul>{warning_html}</ul></div></section>
<div class="foot">LocalShield 只渲染 JSON 中的摘要和掩码证据；原始文件不会被修改，HTML 也不包含原文。</div>
</main></body></html>'''


def write_result_panel(result: dict[str, Any], output_path: Path) -> Path:
    output_path = output_path.expanduser().resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    temporary = output_path.with_name(f".{output_path.name}.{uuid.uuid4().hex}.tmp")
    try:
        temporary.write_text(render_result_html(result), encoding="utf-8", newline="\n")
        temporary.replace(output_path)
    finally:
        temporary.unlink(missing_ok=True)
    return output_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Render LocalShield decision JSON as an HTML panel")
    parser.add_argument("input_json", type=Path, help="LocalShield decision JSON file")
    parser.add_argument("-o", "--output", type=Path, help="HTML output path; defaults to a sibling .html file")
    args = parser.parse_args()
    try:
        result = json.loads(args.input_json.read_text(encoding="utf-8-sig"))
        if not isinstance(result, dict):
            raise ValueError("决策 JSON 必须是对象。")
        output = args.output or args.input_json.with_suffix(".html")
        print(write_result_panel(result, output))
        return 0
    except Exception as exc:
        print(f"LocalShield HTML 渲染失败：{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
