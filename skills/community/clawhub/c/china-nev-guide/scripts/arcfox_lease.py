"""Read the Arcfox T1 530 PRO battery lease offer and compare conditional costs in yuan."""
import argparse
from datetime import datetime
from decimal import Decimal
from html.parser import HTMLParser
from http.client import HTTPException
import json
import re
from urllib.request import Request, urlopen


URL = "https://www.arcfox.com.cn/T1/index.html"


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        if self.lasttag not in ("script", "style"):
            self.parts.append(data)


def one(pattern, text):
    matches = list(re.finditer(pattern, text))
    if len(matches) != 1:
        raise ValueError("未读到唯一匹配的换电版价格、租用方案或限制条款")
    return matches[0]


def parse_offer(html):
    page = Page()
    page.feed(html)
    page.close()
    text = re.sub(r"\s+", "", "".join(page.parts))
    if not text.startswith("极狐贝塔T1预约体验"):
        raise ValueError("车型身份待核")
    prices = one("上市价格换电版指导价限时补贴价(.*?)充电版指导价", text)[1]
    plans = one("上新权益电池租用方案(.*?)换电版权益", text)[1]
    general = one("备注：(.*?)【充电版】", text)[1]
    swap = one("【换电版】(.*?)即刻预约", text)[1]

    def price(kind):
        pair = one(r"(?<![A-Z0-9])530PRO" + kind + r"(\d{1,3}\.\d{2})万元(\d{1,3}\.\d{2})万元", prices)
        guide, limited = (int(Decimal(v) * 10000) for v in pair.groups())
        if not 0 < limited <= guide:
            raise ValueError("价格口径待核")
        return guide, limited

    lease_guide, lease = price("电池租用")
    buy_guide, buy = price("整车购买")
    family = one(r"电池租用-家庭尊享礼电池月租金优惠至([1-9]\d*)元/月月里程额度升级为"
                 r"([1-9]\d*(?:,\d{3})?)公里", plans)
    unlimited = one(r"电池租用-畅行尊享礼电池月租金([1-9]\d*)元/月月里程额度不限里程", plans)
    included = one(r"(\d+)元限时整车购买礼遇已包含在530PRO及530MAX整车购买限时补贴价中", swap)
    if int(included[1]) != buy_guide - buy:
        raise ValueError("整车礼遇与限时补贴价不一致")

    notes = {
        "purchase": included[0],
        "family": one(r"电池月租金为促销优惠价[^；]+；.*?月里程额度原为[^；]+；", swap)[0],
        "swap": one(r"\d+万公里免费换电即.*?日前锁单.*?日前加入.*?日前可领取.*?卡券有效期\d+天[^；]*；", swap)[0],
        "warranty": one(r"整车质保：.*?《用户权益告知书》；", general)[0],
        "maintenance": one(r"限时终身免费保养：.*?日前下定可享；", general)[0],
    }
    limits = {key: int(one(r"每12个月为一个周期，每任意一个周期内行驶里程不超过(\d+)万公里",
                           notes[key])[1]) * 10000 for key in ("warranty", "maintenance")}
    family_km = int(family[2].replace(",", ""))
    if f"升级为{family_km}公里" not in notes["family"].replace(",", ""):
        raise ValueError("家庭里程额度与脚注不一致")
    displays = re.findall(r"家庭包(\d+)元/月\(里程额度(\d+)公里\)", text.replace(",", ""))
    if any((int(fee), int(quota)) != (int(family[1]), family_km) for fee, quota in displays):
        raise ValueError("家庭价格或里程额度在官网存在冲突")
    return dict(model="极狐贝塔T1 换电版 530 PRO", lease_guide_yuan=lease_guide, lease_yuan=lease,
                buy_guide_yuan=buy_guide, buy_yuan=buy, family_monthly_yuan=int(family[1]),
                family_km=family_km, unlimited_monthly_yuan=int(unlimited[1]), unlimited_mileage=True,
                km_limits_per_12_months=limits, notes=notes)


def check_offer():
    try:
        with urlopen(Request(URL, headers={"Cache-Control": "no-cache"}), timeout=15) as response:
            if response.geturl() != URL:
                raise ValueError("车型页发生重定向")
            result = dict(status="ok", **parse_offer(response.read().decode("utf-8")))
    except (OSError, HTTPException, ValueError) as exc:
        result = dict(status="unverified", reason=f"本轮页面、价格或权益条件待核（{type(exc).__name__}）")
    return dict(result, source=URL, checked_at=datetime.now().astimezone().isoformat(timespec="seconds"))


def estimate(offer, months, km):
    if offer["status"] != "ok" or months <= 0 or km < 0:
        raise ValueError("须核实本轮条款并提供正月数和非负月里程")
    family = offer["lease_yuan"] + months * offer["family_monthly_yuan"]
    unlimited = offer["lease_yuan"] + months * offer["unlimited_monthly_yuan"]
    excess = max(km - offer["family_km"], 0)
    monthly_gap = offer["unlimited_monthly_yuan"] - offer["family_monthly_yuan"]
    purchase = offer["buy_yuan"]
    included = offer["buy_guide_yuan"] - purchase
    return dict(months=months, monthly_km=km, annualized_km=km * 12,
                comparison=(f"按公示条件持续{months}个月，只计车款和基础租金，家庭{family:,}元（超额另计），"
                            f"畅行{unlimited:,}元，同款整车限时买断{purchase:,}元（已含{included:,}元礼遇）。"
                            "三项一起列明，不能把基础差额当作实际节省。"),
                buy_yuan=purchase, included_purchase_discount_yuan=included,
                over_12_month_limit={k: km * 12 > limit for k, limit in offer["km_limits_per_12_months"].items()},
                family_base_yuan=family, unlimited_base_yuan=unlimited,
                buy_minus_family_base_yuan=offer["buy_yuan"] - family,
                buy_minus_unlimited_base_yuan=offer["buy_yuan"] - unlimited,
                family_excess_km_monthly=excess, family_excess_km_total=excess * months,
                family_extra_to_equal_unlimited_monthly_yuan=monthly_gap,
                family_extra_to_equal_unlimited_total_yuan=unlimited - family,
                scope="假设公示价格与额度全期不变，仅计车款和月租。差额为两档持平条件，实际超额费、优惠期限、退出和权属待核，不含补能、融资与残值。")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--months", type=int)
    parser.add_argument("--km", type=int, help="每月行驶公里数")
    args = parser.parse_args()
    if (args.months is None) != (args.km is None) or (
            args.months is not None and (args.months <= 0 or args.km < 0)):
        parser.error("同时指定 --months 正月数和 --km 非负月里程")
    result = check_offer()
    if args.months is not None and result["status"] == "ok":
        result["estimate"] = estimate(result, args.months, args.km)
    print(json.dumps(result, ensure_ascii=False, separators=(",", ":")))
    return 0 if result["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
