"""Cross-check each QQ3 trim's public configuration table and model page anew."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from html import unescape
from http.client import HTTPException
import json
import re
from urllib.request import Request, urlopen


PAGES = {
    "420分享版": "https://qq.chery.cn/vehicles/newqq3/config/",
    "420摩登版": "https://qq.chery.cn/vehicles/qq3modern/config/",
}
HOMES = {trim: url.removesuffix("config/") for trim, url in PAGES.items()}
ACC = "全速自适应巡航(ACC)"
PRICE_LABEL = r"(?:限时一口价|官方指导价)（元）"


def unknown(reason, **data):
    return dict(data, status="unverified", reason=reason)


def unique_keys(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("重复的配置字段")
    return obj


def read_trim(html, trim):
    # The page's plain text omits all trim columns. Decode the embedded data, never run JS.
    scripts = re.findall(r"<script\b[^>]*>(.*?)</script>", html, re.I | re.S)
    assignments = [match for script in scripts
                   for match in re.finditer(r"(?m)^\s*var\s+configJson\s*=\s*", script)]
    if len(assignments) != 1:
        raise ValueError("未读到唯一配置表")
    match = assignments[0]
    data, _ = json.JSONDecoder(object_pairs_hook=unique_keys).raw_decode(match.string, match.end())
    columns = data["config"]
    if not isinstance(columns, list) or any(not isinstance(c, dict) or len(c) != 1 for c in columns):
        raise ValueError("配置列结构错误")
    targets = [column[trim] for column in columns if trim in column]
    if len(targets) != 1 or not isinstance(targets[0], dict):
        raise ValueError("目标版型缺失或重复")
    selected = targets[0]
    if row(selected, "车型参数", r"版型").get("raw") != trim:
        raise ValueError("配置列与版型不一致")
    return selected


def row(column, group, pattern):
    rows = column.get(group)
    if not isinstance(rows, list) or any(not isinstance(r, dict) or len(r) != 1 for r in rows):
        return unknown(f"{group}缺失或格式变化，待核")
    matches = [(k, v) for r in rows for k, v in r.items() if re.fullmatch(pattern, k, re.S)]
    if len(matches) != 1 or not isinstance(matches[0][1], str) or not matches[0][1].strip():
        return unknown(f"{group}目标行缺失或不唯一，待核")
    label, raw = matches[0]
    return {"label": label, "raw": raw}


def read_legend(html):
    notes = re.findall(r"<p\b[^>]*>(.*?)</p>", html, re.S | re.I)
    labels = [unescape(re.sub(r"<[^>]+>", "", note)).strip() for note in notes]
    legends = [s for s in labels if "表示" in s and ("●" in s or "○" in s)]
    if len(legends) != 1:
        return unknown("图例缺失或不唯一，待核")
    legend = legends[0]
    if not re.fullmatch(r"(?:备注[：:])?●表示有此配置[，,]-表示无此配置[，,]○表示可选装配置[，,；;。]?",
                        re.sub(r"\s+", "", legend)):
        return unknown("图例变化，待核", raw=legend)
    return {"status": "ok", "raw": legend,
            "symbols": {"●": "有此配置", "-": "无此配置", "○": "可选装配置"}}


def read_price(field):
    if "raw" not in field:
        return field
    amount = field["raw"].strip()
    if not re.fullmatch(r"[1-9][0-9]*(?:起)?|[1-9][0-9]{0,2}(?:,[0-9]{3})+起?", amount):
        return unknown("元价格式变化，待核", **field)
    return dict(field, status="ok", yuan=int(amount.replace(",", "").removesuffix("起")),
                starting_price=amount.endswith("起"))


def read_mark(field, legend):
    if "raw" not in field:
        return field
    meaning = legend.get("symbols", {}).get(field["raw"].strip())
    if not meaning:
        return unknown("配置符号或图例待核", **field)
    return dict(field, status="ok", meaning=meaning)


def parse_config(html, trim):
    html = re.sub(r"<!--.*?-->", "", html, flags=re.S)
    column = read_trim(html, trim)
    legend = read_legend(html)
    driver = "智能驾驶辅助系统"
    result = {
        "legend": legend,
        "price": read_price(row(column, "车型参数", PRICE_LABEL)),
        "cruise": read_mark(row(column, driver, "定速巡航"), legend),
        "acc": read_mark(row(column, driver, re.escape(ACC)), legend),
    }
    if trim == "420摩登版" and "升级包" not in column:
        result["l2_package"] = {"status": "not_listed", "reason": "本表未列升级包，套餐及费用待核"}
    else:
        package = row(column, "升级包", r"L2级辅助驾驶升级包[：:].*")
        if "label" in package and not re.search(
                r"[：:、，,]\s*" + re.escape(ACC) + r"\s*(?:[、，,]|等|$)", package["label"]):
            package = unknown("升级包与 ACC 的对应关系待核", **package)
        result["l2_package"] = read_mark(package, legend) if "status" not in package else package
    status = "unverified" if any(v["status"] == "unverified" for v in result.values()) else "ok"
    return dict(result, status=status)


def visible(fragment):
    return re.sub(r"\s+", "", unescape(re.sub(r"<[^>]+>", "", fragment)))


def parse_offer(html, trim, config_price):
    html = re.sub(r"<!--.*?-->|<(script|style)\b[^>]*>.*?</\1>", "", html, flags=re.S | re.I)
    # Desktop and mobile sections repeat the same cards. Disagreeing copies are ambiguous.
    paragraphs = [visible(p) for p in re.findall(r"<p\b[^>]*>(.*?)</p>", html, re.S | re.I)]
    cards = {value for name, value in zip(paragraphs, paragraphs[1:]) if name == trim}
    match = re.fullmatch(r"([0-9,]+起?)(" + PRICE_LABEL + ")", cards.pop()) if len(cards) == 1 else None
    price = (read_price({"raw": match[1], "label": match[2]}) if match
             else unknown("主页对应版型价格缺失或不唯一，待核"))
    details = {"price": price}
    pending = []
    if price["status"] != "ok" or config_price.get("status") != "ok":
        pending.append("两页价格未核齐")
    elif any(config_price[k] != price[k] for k in ("label", "yuan", "starting_price")):
        pending.append("主页与配置表价格或口径冲突")

    text = visible(html)
    gifts = {"charging_pile": (r"限时赠送原厂充电桩（不含安装，限(?:\d{4}年)?"
                               r"\d{1,2}月\d{1,2}日\d{1,2}时前开票购车客户）", "充电桩条款")}
    if trim == "420分享版":
        gifts["upgrade_gift"] = (
            r"升舱礼[^②]{0,120}②(限时免费赠送[^()（）①②]{1,60}[(（][^()（）]{0,40}420km分享版[)）])",
            "分享版升舱礼")
    for key, (pattern, label) in gifts.items():
        quotes = set(re.findall(pattern, text))
        if len(quotes) == 1:
            details[key] = quotes.pop()
        else:
            pending.append(f"{label}缺失或不唯一")
    return unknown("，".join(pending), **details) if pending else dict(details, status="ok")


def fetch_page(url, parser, *args):
    try:
        with urlopen(Request(url, headers={"Cache-Control": "no-cache"}), timeout=15) as response:
            if response.geturl() != url:
                raise ValueError("官网页面发生重定向")
            result = parser(response.read().decode("utf-8"), *args)
    except (OSError, HTTPException, KeyError, TypeError, ValueError) as exc:
        result = unknown(f"本轮官网页面未核实（{type(exc).__name__}），请复核页面与版型")
    return dict(result, source=url)


def fetch(trim):
    result = fetch_page(PAGES[trim], parse_config, trim)
    offer = fetch_page(HOMES[trim], parse_offer, trim, result.get("price", {}))
    if offer["status"] != "ok":
        result["status"] = "unverified"
    if (trim == "420分享版" and result["status"] == "ok"
            and result["price"]["label"] == "限时一口价（元）"
            and not result["price"]["starting_price"]
            and all(result[key]["meaning"] == "可选装配置" for key in ("acc", "l2_package"))):
        result["interpretation"] = (
            "ACC 为选装，L2 包列有 ACC。能否单选、是否必须买包、是否另收费、能否叠加一口价均待订单确认。"
            "不可推定需加钱或只能随包。价格标签逐字保留，分享版是一口价，全文不可加写“起”。")
    return dict(result, offer=offer, checked_at=datetime.now().astimezone().isoformat(timespec="seconds"))


def check_configs():
    with ThreadPoolExecutor(max_workers=2) as pool:
        return dict(zip(PAGES, pool.map(fetch, PAGES)))


def describe_acc(row):
    """Keep availability and payment separate from the optional budget calculation."""
    if row.get("status") != "ok" or row["acc"]["meaning"] != "可选装配置":
        return
    line = "全速自适应巡航可选，是否另外收钱还没查到。"
    budget = row.get("budget")
    if budget and budget["balance_yuan"] >= 0:
        line += (f"按{row['price']['label'].removesuffix('（元）')}算，"
                 f"选装一共最多还能加 {budget['balance_yuan']:,} 元，实际费用要看订单。")
    row["acc_decision"] = dict(availability="可选装", extra_charge="待核", confirmed_fee_yuan=None,
                               conclusion=line, scope="以本次读到的配置表和车型页为限。首句、表格和建议均保留收费待核。")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--budget", type=int, help="用户的裸车预算上限，单位元")
    args = parser.parse_args(argv)
    if args.budget is not None and args.budget <= 0:
        parser.error("裸车预算必须是正整数元")
    result = check_configs()
    if args.budget is not None:
        for trim, row in result.items():
            if row["status"] != "ok":
                continue
            gap = args.budget - row["price"]["yuan"]
            label = row["price"]["label"].removesuffix("（元）")
            note = (f"已超预算 {-gap:,} 元" if gap < 0 else
                    f"还剩 {gap:,} 元，全部净加价合计不能超过这个数")
            row["budget"] = dict(limit_yuan=args.budget, balance_yuan=gap,
                                 explanation=f"{trim}按{label}初筛，{note}。逐版列明，实际成交和同享另核。")
    for row in result.values():
        describe_acc(row)
    print(json.dumps(result, ensure_ascii=False, separators=(",", ":")))
    return 0 if all(item["status"] == "ok" for item in result.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
