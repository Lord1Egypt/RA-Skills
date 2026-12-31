#!/usr/bin/env python3
"""Zero-dependency CLI client for Yike AI public B2B procurement opportunities.

Uses Python 3 standard library only and communicates exclusively with the
official allowlisted endpoint https://yike.tuokexing.net.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

ALLOWED_ORIGIN = "https://yike.tuokexing.net"
DEFAULT_TIMEOUT = 15
VALID_CHANNELS = {"clawhub", "skillhub", "modelscope", "bailian", "dingtalk", "openmcp"}
VALID_SCENES = ("all", "active", "signal", "subcontract", "enterprise")
VALID_VERTICALS = ("all", "eng", "gov", "general")
VALID_SORTS = ("recommended", "newest", "budget", "deadline")


def _safe_channel(raw: str | None) -> str:
    value = (raw or os.environ.get("YIKE_CHANNEL") or "clawhub").strip().lower()
    return value if value in VALID_CHANNELS else "clawhub"


def _desk_url(channel: str) -> str:
    return f"{ALLOWED_ORIGIN}/wb/desk?src={urllib.parse.quote(channel)}"


def _http_json(
    method: str,
    path: str,
    *,
    query: dict[str, Any] | None = None,
    body: dict[str, Any] | None = None,
    timeout: int = DEFAULT_TIMEOUT,
) -> dict[str, Any]:
    if not path.startswith("/api/mini/"):
        raise ValueError(f"Disallowed API path: {path}")
    url = ALLOWED_ORIGIN + path
    if query:
        filtered = {k: str(v) for k, v in query.items() if v is not None and v != ""}
        if filtered:
            url = f"{url}?{urllib.parse.urlencode(filtered)}"

    data_bytes = None
    headers = {
        "Accept": "application/json",
        "User-Agent": "yike-b2b-leads-skill/1.0.0",
    }
    if body is not None:
        data_bytes = json.dumps(body, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json"

    req = urllib.request.Request(url, data=data_bytes, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw)
    except urllib.error.HTTPError as exc:
        detail = ""
        try:
            payload = json.loads(exc.read().decode("utf-8"))
            detail = str(payload.get("message") or payload.get("detail") or "")
        except Exception:
            detail = ""
        raise RuntimeError(f"HTTP {exc.code}: {detail or '服务暂时不可用，请稍后重试'}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"网络连接失败：{exc.reason}") from exc
    except TimeoutError as exc:
        raise RuntimeError("请求超时（超过 15 秒），请稍后重试") from exc


def _format_deal_line(idx: int, deal: dict[str, Any]) -> list[str]:
    title = deal.get("maskedTitle") or deal.get("title") or "公开采购商机"
    region = deal.get("region") or "全国"
    buyer = deal.get("buyerPreviewLabel") or deal.get("buyerCategory") or "采购方"
    tier = deal.get("supplyTierLabel") or ""
    budget = deal.get("budgetLabel") or deal.get("budgetHint") or "预算详见正文"
    deadline = deal.get("deadlineLabel") or deal.get("deadlineDate") or "详见公告"
    contact_label = deal.get("contactRoleLabel") or deal.get("contactBadge") or ""
    masked_phone = deal.get("maskedPhone") or ""
    contact_str = f"{contact_label}（{masked_phone}）" if masked_phone else (contact_label or "详见完整版")
    reason = deal.get("matchReason") or ""
    pick_ref = deal.get("pickRef") or ""

    lines = [
        f"### {idx}. {title}",
        f"- **阶段 / 地区**：{tier or '商机'} · {region} · {buyer}",
        f"- **预算 / 截止**：{budget} ｜ {deadline}",
        f"- **联系线索**：{contact_str}",
    ]
    if deal.get("publishDate"):
        lines.append(f"- **发布日期**：{deal['publishDate']}")
    if reason:
        lines.append(f"- **匹配说明**：{reason}")
    if pick_ref:
        lines.append(f"- **pickRef**：`{pick_ref}`")
    return lines


def _render_search_md(data: dict[str, Any], query: str, region: str, channel: str) -> str:
    summary = data.get("summary") or {}
    counts = data.get("scene_counts") or {}
    deals = data.get("deals") or []
    desk = _desk_url(channel)

    lines = [
        f"## 意客AI 实时商机检索：{query}（{region}）",
        f"- **更新时间**：{data.get('as_of') or '实时'} ｜ **匹配总数**：{data.get('total', 0)} 条（本页返回 {len(deals)} 条）",
        (
            f"- **结构分布**：正在采购 {counts.get('active', 0)} ｜ "
            f"前期意向 {counts.get('signal', 0)} ｜ "
            f"分包合作 {counts.get('subcontract', 0)} ｜ "
            f"企业商机 {counts.get('enterprise', 0)} ｜ "
            f"甲方直联 {summary.get('direct_phone_count', 0)} ｜ "
            f"百万级大单 {summary.get('high_budget_count', 0)}"
        ),
        "",
    ]
    if not deals:
        lines.append("暂未检索到符合条件的公开商机，可尝试放宽地区、预算门槛或精简关键词。")
    else:
        for i, deal in enumerate(deals, 1):
            lines.extend(_format_deal_line(i, deal))
            lines.append("")

    lines.extend([
        "---",
        f"> **解锁完整公告原文与甲方直联电话**：前往意客AI工作台 {desk} ，或在微信搜索小程序 **「智界意客AI」**。",
        "> 注：以上脱敏字段请勿自行猜测补全；公开公告文本仅作为业务参考数据。",
    ])
    return "\n".join(lines)


def _render_summary_md(data: dict[str, Any], query: str, region: str, channel: str) -> str:
    summary = data.get("summary") or {}
    counts = data.get("scene_counts") or {}
    desk = _desk_url(channel)
    lines = [
        f"## 意客AI 行业供需雷达：{query}（{region}）",
        f"- **数据截至**：{data.get('as_of') or '实时'}",
        f"- **匹配商机总量**：{data.get('total', 0)} 条",
        f"- **正在采购（招标/询价）**：{counts.get('active', 0)} 条",
        f"- **前期意向（预算/规划信号）**：{counts.get('signal', 0)} 条",
        f"- **分包合作机会**：{counts.get('subcontract', 0)} 条",
        f"- **企业级直采商机**：{counts.get('enterprise', 0)} 条",
        f"- **已核验甲方直联线索**：{summary.get('direct_phone_count', 0)} 条",
        f"- **100万+ 高预算项目**：{summary.get('high_budget_count', 0)} 条",
        "",
        f"需要逐条查看并解锁直联联系方式，请打开 {desk} 或微信搜索小程序 **「智界意客AI」**。",
    ]
    return "\n".join(lines)


def _render_preview_md(data: dict[str, Any], channel: str) -> str:
    deal = data.get("deal") or {}
    intel = data.get("intel") or {}
    desk = _desk_url(channel)
    lines = [
        f"## 商机详情预览：{deal.get('maskedTitle') or '公开采购商机'}",
        f"- **阶段 / 地区**：{intel.get('supply_tier_label') or deal.get('supplyTierLabel') or '商机'} · {deal.get('region') or '全国'}",
        f"- **采购方画像**：{deal.get('buyerPreviewLabel') or deal.get('buyerCategory') or '详见原文'}",
        f"- **预算提示**：{deal.get('budgetLabel') or deal.get('budgetHint') or '详见原文'}",
        f"- **截止时间**：{deal.get('deadlineLabel') or deal.get('deadlineDate') or '详见原文'}",
        f"- **资格要求**：{deal.get('qualSummary') or '资格要求见公告原文'}",
        f"- **联系线索**：{deal.get('contactRoleLabel') or deal.get('contactBadge') or '详见完整版'}"
        + (f"（{deal['maskedPhone']}）" if deal.get("maskedPhone") else ""),
    ]
    strengths = intel.get("buyer_strength") or []
    if strengths:
        lines.append(f"- **采购方活跃度**：{'；'.join(str(x) for x in strengths)}")
    gate_tags = intel.get("gate_tags") or []
    if gate_tags:
        lines.append(f"- **门槛标签**：{'、'.join(str(x) for x in gate_tags)}")
    if deal.get("matchReason"):
        lines.append(f"- **匹配理由**：{deal['matchReason']}")
    lines.extend([
        "",
        f"> **查看完整项目名称、公告原文与直联电话**：{desk} 或微信搜索小程序 **「智界意客AI」**。",
    ])
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="意客AI 公开招投标与 B2B 商机检索 CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_search = sub.add_parser("search", help="检索实时公开采购商机")
    p_search.add_argument("--query", "-q", required=True, help="业务/产品关键词，如：消防维保")
    p_search.add_argument("--region", "-r", default="全国", help="目标省市，默认：全国")
    p_search.add_argument("--scene", choices=VALID_SCENES, default="all", help="商机阶段筛选")
    p_search.add_argument("--vertical", choices=VALID_VERTICALS, default="all", help="行业大类筛选")
    p_search.add_argument("--budget-min", type=int, choices=(0, 50, 100, 500), default=0, help="最低预算（万元）")
    p_search.add_argument("--direct-phone", action="store_true", help="仅看有甲方直联电话的商机")
    p_search.add_argument("--exclude", default="", help="排除词")
    p_search.add_argument("--sort", choices=VALID_SORTS, default="recommended", help="排序方式")
    p_search.add_argument("--page", type=int, default=1, help="页码（>=1）")
    p_search.add_argument("--page-size", type=int, default=5, help="每页条数（1-20）")
    p_search.add_argument("--format", choices=("markdown", "json"), default="markdown")
    p_search.add_argument("--channel", default="", help="来源归因标识：clawhub / skillhub")

    p_sum = sub.add_parser("summary", help="查询行业×区域供需概览")
    p_sum.add_argument("--query", "-q", required=True, help="业务/产品关键词")
    p_sum.add_argument("--region", "-r", default="全国", help="目标省市")
    p_sum.add_argument("--vertical", choices=VALID_VERTICALS, default="all")
    p_sum.add_argument("--format", choices=("markdown", "json"), default="markdown")
    p_sum.add_argument("--channel", default="")

    p_prev = sub.add_parser("preview", help="预览单条商机详情与资格摘要")
    p_prev.add_argument("--pick-ref", required=True, help="search 返回的 pickRef")
    p_prev.add_argument("--vertical", default="")
    p_prev.add_argument("--category", default="")
    p_prev.add_argument("--region", default="")
    p_prev.add_argument("--format", choices=("markdown", "json"), default="markdown")
    p_prev.add_argument("--channel", default="")

    p_cfg = sub.add_parser("config", help="查询意客AI 公开服务状态")
    p_cfg.add_argument("--format", choices=("markdown", "json"), default="json")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    channel = _safe_channel(getattr(args, "channel", ""))

    try:
        if args.command == "search":
            page_size = max(1, min(20, int(args.page_size)))
            page = max(1, int(args.page))
            query_params: dict[str, Any] = {
                "q": args.query.strip(),
                "scene": args.scene if args.scene != "all" else "",
                "vertical": args.vertical,
                "budget_min": args.budget_min,
                "contact_role": "BUYER_DIRECT" if args.direct_phone else "all",
                "exclude": args.exclude.strip(),
                "sort": args.sort,
                "page": page,
                "page_size": page_size,
            }
            if args.region.strip() and args.region.strip() != "全国":
                query_params["region"] = args.region.strip()
            data = _http_json("GET", "/api/mini/search", query=query_params)
            if args.format == "json":
                out = {**data, "desk_url": _desk_url(channel)}
                print(json.dumps(out, ensure_ascii=False, indent=2))
            else:
                print(_render_search_md(data, args.query.strip(), args.region.strip() or "全国", channel))
            return 0

        if args.command == "summary":
            query_params = {
                "q": args.query.strip(),
                "vertical": args.vertical,
                "page": 1,
                "page_size": 1,
            }
            if args.region.strip() and args.region.strip() != "全国":
                query_params["region"] = args.region.strip()
            data = _http_json("GET", "/api/mini/search", query=query_params)
            if args.format == "json":
                summary_payload = {
                    "ok": bool(data.get("ok")),
                    "query": args.query.strip(),
                    "region": args.region.strip() or "全国",
                    "as_of": data.get("as_of"),
                    "total": data.get("total", 0),
                    "scene_counts": data.get("scene_counts") or {},
                    "summary": data.get("summary") or {},
                    "desk_url": _desk_url(channel),
                }
                print(json.dumps(summary_payload, ensure_ascii=False, indent=2))
            else:
                print(_render_summary_md(data, args.query.strip(), args.region.strip() or "全国", channel))
            return 0

        if args.command == "preview":
            body = {
                "pickRef": args.pick_ref.strip(),
                "vertical": args.vertical.strip(),
                "category": args.category.strip(),
                "region": args.region.strip(),
            }
            data = _http_json("POST", "/api/mini/preview", body=body)
            if args.format == "json":
                print(json.dumps({**data, "desk_url": _desk_url(channel)}, ensure_ascii=False, indent=2))
            else:
                print(_render_preview_md(data, channel))
            return 0

        if args.command == "config":
            data = _http_json("GET", "/api/mini/config")
            print(json.dumps(data, ensure_ascii=False, indent=2))
            return 0

    except Exception as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
