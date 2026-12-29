"""Check one exact city and branch in the currently rendered Leapmotor directory."""
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
import json
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

if __package__:
    from .q05_config import browser
else:
    from q05_config import browser


SOURCE = "https://www.leapmotor.cn/expreience/expreienceStore.html"
LABELS = ("体验中心", "服务中心", "交付中心")
SCOPE = ("官网证据仅限本轮同城同名的唯一分店、标签和联系栏，号码有效性未核。"
         "service_status 和 appointment_status 是工具判断。unverified 表示本次未核到车型受理或预约，不能当作官网声明。建议在官方 App 逐店确认。")
USAGE = "用法  python -X utf8 scripts/leapmotor_store.py 城市 门店全称\n" + SCOPE


def render(executable):
    """Fresh system browser. No query, user values, profile or location permissions are supplied."""
    with TemporaryDirectory(prefix="leapmotor-public-") as profile:
        command = [executable, "--headless", "--no-first-run", "--disable-extensions",
                   "--disable-background-networking", "--disable-sync", "--disable-default-apps",
                   "--window-size=1440,1040", "--lang=zh-CN", "--user-data-dir=" + profile,
                   "--virtual-time-budget=15000", "--dump-dom", SOURCE]
        result = subprocess.run(command, check=True, timeout=45, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return result.stdout.decode("utf-8")


def valid_names(city, store):
    return bool(isinstance(city, str) and isinstance(store, str)
                and re.fullmatch(r"[\u3400-\u9fff]{2,16}", city)
                and re.fullmatch(r"[\u3400-\u9fffA-Za-z0-9·（）()]{4,50}店", store)
                and not re.search(r"\d{5}", store)
                and store.startswith(city.removesuffix("市")))


def require(condition):
    if not condition:
        raise ValueError("门店卡片或城市依据不完整")


class Directory(HTMLParser):
    """Extract only approved fields. Neither street nor contact text is kept in rows."""
    VOID = frozenset("area base br col embed hr img input link meta param source track wbr".split())
    FIELDS = ("page", "city", "name", "label", "value")

    def __init__(self, html, city, store):
        super().__init__()
        self.city, self.store = city.removesuffix("市"), store
        self.stack, self.matches, self.cities, self.titles = [], [], [], []
        self.lists = self.boxes = 0
        self.parts = None
        self.card = self.row = None
        self.feed(html)
        self.close()
        require(not self.stack and self.titles == ["零跑汽车"] and self.lists == self.boxes == 1)
        require(self.cities == [self.city] and len(self.matches) == 1)

    def handle_starttag(self, tag, attrs):
        if tag in self.VOID:
            return
        attr = dict(attrs)
        classes = (attr.get("class") or "").split()
        style = "".join((attr.get("style") or "").lower().split())
        hidden = ("hidden" in attr or (attr.get("aria-hidden") or "").strip().lower() == "true"
                  or "display:none" in style or "visibility:hidden" in style
                  or tag in ("template", "noscript", "script", "style"))
        roles = [r for _, r in self.stack]
        role = ""
        if hidden or "hidden" in roles:
            role = "hidden"
        elif self.parts is not None:
            # Join inline text within this field, never across directory boundaries.
            require(not {"b-address-list", "b-address-box", "b-address-item", "rate-item"}.intersection(classes))
        elif tag == "title":
            role = "page"
        elif tag == "div":
            if "b-address-list" in classes:
                self.lists += 1
                role = "list"
            elif "list" in roles and "choosePrivice" in classes:
                role = "city"
            elif "list" in roles and "b-address-box" in classes:
                self.boxes += 1
                role = "box"
            elif "box" in roles and "b-address-item" in classes:
                require(self.card is None)
                role, self.card = "card", {}
            elif self.card is not None:
                if "title" in classes:
                    role = "heading"
                elif "heading" in roles and "store" in classes:
                    role = "name"
                elif "rate-item" in classes:
                    require(self.row is None)
                    role, self.row = "row", {}
        elif tag == "span" and self.row is not None and roles[-1:] == ["row"]:
            role = "label" if "item-left" in classes else "value"
        if role in self.FIELDS:
            self.parts = []
        self.stack.append((tag, role))

    def handle_endtag(self, tag):
        if tag in self.VOID:
            return
        require(self.stack and self.stack[-1][0] == tag)
        _, role = self.stack.pop()
        if role in self.FIELDS:
            text = "".join(self.parts).strip()
            self.parts = None
            self.finish_field(role, text)
        elif role == "row":
            key = self.row.get("label")
            if key in ("门店类型", "营业时间", "门店地址", "销售热线", "服务热线"):
                self.card[key] = self.row.get("value") if key not in self.card else None
            self.row = None
        elif role == "card":
            require(self.row is None)
            if self.card.get("match"):
                self.matches.append(self.card)
            self.card = None

    def handle_data(self, data):
        if self.parts is not None and self.stack and self.stack[-1][1] != "hidden":
            self.parts.append(data)

    def finish_field(self, role, text):
        if role == "page":
            self.titles.append(text)
        elif role == "city":
            self.cities.append(text.removesuffix("市"))
        elif role == "label":
            require("label" not in self.row)
            self.row["label"] = text.rstrip("：:").strip()
        elif role == "value":
            key = self.row.get("label")
            require(key and "value" not in self.row)
            if key == "门店类型":
                self.row["value"] = [item.strip() for item in text.split("|")]
            elif key == "门店地址":
                # Only keep a city match bit. Never output the address.
                self.row["value"] = bool(re.match(r"(?:[^市]{2,12}省)?" + re.escape(self.city) + "市", text))
            elif key in ("销售热线", "服务热线"):
                # A stray digit or update year alone is not contact information.
                self.row["value"] = bool(re.search(r"[0-9](?:[\s()（）-]*[0-9]){6}", text))
            else:
                self.row["value"] = bool(text)
        elif role == "name":
            require("match" not in self.card)
            self.card["match"] = text == self.store


def empty_report():
    return dict(source=SOURCE, status="unverified", city="", store="", labels=[],
                sales_contact_listed=False, service_contact_listed=False,
                service_status="unverified", appointment_status="unverified", scope=SCOPE)


def valid_report(page):
    """Validate a redacted card, never a claim of model eligibility or booking success."""
    try:
        labels = page["labels"]
        return (set(page) == set(empty_report()) | {"checked_at"} and page["status"] == "ok"
                and page["source"] == SOURCE and page["scope"] == SCOPE
                and valid_names(page["city"], page["store"])
                and datetime.fromisoformat(page["checked_at"]).tzinfo is not None
                and type(labels) is list and 0 < len(labels) == len(set(labels))
                and all(x in LABELS for x in labels)
                and type(page["sales_contact_listed"]) is type(page["service_contact_listed"]) is bool
                and (page["sales_contact_listed"] or page["service_contact_listed"])
                and page["service_status"] == page["appointment_status"] == "unverified")
    except (AttributeError, ValueError, KeyError, TypeError):
        return False


def check_store(city, store):
    report = empty_report()
    try:
        require(valid_names(city, store))
        exe = browser()
        require(exe)
        card, = Directory(render(exe), city, store).matches
        require(card["门店地址"] and card["营业时间"] and all(card.values()))
        report.update(status="ok", city=city, store=store, labels=card["门店类型"],
                      sales_contact_listed="销售热线" in card, service_contact_listed="服务热线" in card)
    except (OSError, subprocess.SubprocessError, AssertionError, KeyError, ValueError, TypeError):
        report = empty_report()
    report["checked_at"] = datetime.now(timezone(timedelta(hours=8))).isoformat(timespec="seconds")
    if valid_report(report):
        return report
    return dict(empty_report(), checked_at=report["checked_at"],
                reason="本轮未核到所选城市唯一完整的同名门店卡片，请在官网手动选城市和分店，不能据此判断该店是否存在。")


def main(argv=None):
    args = sys.argv[1:] if argv is None else list(argv)
    if len(args) != 2 or any(v.startswith("-") for v in args):
        print(USAGE)
        return 0 if args in (["-h"], ["--help"]) else 2
    report = check_store(*args)
    print(json.dumps(report, ensure_ascii=False, separators=(",", ":")))
    return 0 if report["status"] == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())
