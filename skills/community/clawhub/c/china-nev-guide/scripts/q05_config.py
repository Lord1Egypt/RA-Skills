"""Read the public Changan Qiyuan Q05New catalog and one named, rendered configuration table."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory


CATALOG = "https://www.changan.com.cn/qiyuan/"
ROUTE = "#/Q05New"
SOURCE = CATALOG + ROUTE
NAME = "长安启源Q05"
TARGETS = ("2026款 405Air", "2027款 405畅享版", "2027款 506乐享版", "2027款 506舒享版",
           "2027款 506畅享版", "2026款 405激光极智版", "2026款 506激光极智版")
FEATURES = {"panorama": "540°高清全景影像（含透明底盘）", "heat_pump": "热泵空调"}
SYMBOLS = {"●": "标配", "-": "无此配置", "○": "选配"}
LEGEND = "；".join(f"“{symbol}”代表{meaning}" for symbol, meaning in SYMBOLS.items())
NOTE = "备注：1、“●”表示有此配置，“―”表示无此配置，“o”表示为选装配置；2.以上参数配置信息仅供参考，实际参数配置以店内销售车辆为准，最终解释权归厂家所有。"
SCOPE = ("全新纯电Q05。按车型行从1起计列，指导价单位为元，CLTC纯电续航单位为公里。"
         "目录展示和参数配置不证明可订。实际配置、接单、选装、成交及权益另核。")
ORDER = {"source": None, "status": "unverified", "reason": "未核到具名版型订单，预约试驾不能证明接单"}


def browser():
    """Only known system installations. Never search a user's PATH or reuse a profile."""
    if sys.platform == "win32":
        paths = [root + app for app in ("/Google/Chrome/Application/chrome.exe",
                                        "/Microsoft/Edge/Application/msedge.exe")
                 for root in ("C:/Program Files", "C:/Program Files (x86)")]
    elif sys.platform == "darwin":
        paths = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                 "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"]
    else:
        paths = ["/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser"]
    return next((name for name in paths if Path(name).is_file()), None)


def render(executable, url):
    if url not in (CATALOG, SOURCE):
        raise ValueError("非固定官网入口")
    with TemporaryDirectory(prefix="q05-public-") as profile:
        cmd = [executable, "--headless", "--no-first-run", "--disable-extensions",
               "--disable-background-networking", "--disable-sync", "--disable-default-apps",
               "--window-size=1440,1040", "--lang=zh-CN", "--user-data-dir=" + profile,
               "--virtual-time-budget=13500", "--dump-dom", url]
        result = subprocess.run(cmd, check=True, timeout=45, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return result.stdout.decode("utf-8")


def require(valid):
    if not valid:
        raise ValueError("Q05官网版型或配置表依据不完整")


class Page(HTMLParser):
    """Keep only route labels and the fields needed from the configuration section."""

    def __init__(self, html):
        super().__init__()
        self.links, self.titles, self.notes, self.legends = [], [], [], []
        self.boxes = self.tables = self.box = self.divs = 0
        self.table = self.header = False
        self.row = self.capture = None
        self.rows = {}
        self.electric = False
        self.feed(html)
        self.close()
        require(self.titles == ["长安启源"] and not self.table and self.capture is None)

    def handle_starttag(self, tag, attrs):
        attr = dict(attrs)
        classes = attr.get("class", "").split()
        if tag == "div":
            self.divs += 1
            if "car_peizhi_box" in classes:
                self.boxes += 1
                self.box = self.divs
        if tag == "title" or (tag == "a" and attr.get("href") == ROUTE):
            self.capture = (tag, attr, [])
        if not self.box:
            return
        if tag == "table":
            require(not self.table)
            self.tables += 1
            self.table = True
        elif tag == "p" and "pz_tips" in classes:
            self.capture = (tag, attr, [])
        elif tag == "span" and not self.table:
            self.capture = (tag, attr, [])
        elif self.table:
            if tag == "thead":
                self.header = True
            elif tag == "tr":
                require(self.row is None)
                self.row = []
            elif tag in ("td", "th"):
                require(self.row is not None and self.capture is None)
                self.capture = (tag, attr, [])

    def handle_data(self, data):
        if self.capture:
            self.capture[2].append(data)
        if "全球都市精品纯电SUV" in data and self.lasttag not in ("script", "style"):
            self.electric = True

    def handle_endtag(self, tag):
        if self.capture and tag == self.capture[0]:
            _, attr, parts = self.capture
            self.capture = None
            value = " ".join("".join(parts).split())
            if tag == "title":
                self.titles.append(value)
            elif tag == "a":
                self.links.append((value, attr.get("aria-current") == "page"))
            elif tag == "span" and "代表" in value:
                self.legends.append(value)
            elif tag == "p":
                self.notes.append(value)
            elif tag in ("td", "th"):
                self.row.append((tag, value, attr))
        if tag == "div":
            if self.box == self.divs:
                self.box = 0
            self.divs -= 1
        if self.table:
            if tag == "thead":
                self.header = False
            elif tag == "tr":
                require(self.row is not None)
                self.consume_row()
                self.row = None
            elif tag == "table":
                require(self.row is None and not self.header)
                self.table = False

    def consume_row(self):
        headings = [v for tag, v, _ in self.row if tag == "th"]
        if not headings:
            return
        key = headings[-1]
        if key not in ("车型", "官方指导价", "CLTC纯电续航里程（km）", *FEATURES.values()):
            return
        require(key not in self.rows and self.header == (key in ("车型", "官方指导价")))
        require([tag for tag, _, _ in self.row] == ["th"] * len(headings) + ["td"] * len(TARGETS))
        for _, _, attrs in self.row[len(headings):]:
            require(attrs.get("colspan", "1") == attrs.get("rowspan", "1") == "1"
                    and "hidden" not in attrs and attrs.get("aria-hidden") != "true"
                    and "display:none" not in attrs.get("style", "").replace(" ", ""))
        self.rows[key] = [v for tag, v, _ in self.row if tag == "td"]


def parse_config(page):
    require(page.boxes == page.tables == 1 and page.electric and page.links.count((NAME, True)) == 1)
    require(page.legends == [LEGEND] and page.notes == [NOTE])
    rows = page.rows
    require(set(rows.get("车型", [])) == set(TARGETS))
    trims = {}
    for i, name in enumerate(rows["车型"]):
        price = re.fullmatch(r"([1-9]\d?(?:\.\d{1,4})?)万", rows["官方指导价"][i])
        km = rows["CLTC纯电续航里程（km）"][i]
        require(price and km == name.split()[1][:3])
        trim = {"column": i + 1, "price": {"label": "官方指导价", "yuan": int(Decimal(price[1]) * 10000)},
                "cltc_km": int(km)}
        for key, label in FEATURES.items():
            value = rows[label][i]
            trim[key] = SYMBOLS["-" if value in ("—", "―") else value]
        trims[name] = trim
    return trims


def valid_report(report):
    """Accept only a complete table, never infer current orders from its existence."""
    try:
        if (report["status"] != "ok" or report["source"] != SOURCE or report["legend"] != SYMBOLS
                or report["features"] != FEATURES or report["scope"] != SCOPE or report["order"] != ORDER
                or report["catalog"] != {"source": CATALOG, "status": "ok"}
                or datetime.fromisoformat(report["checked_at"]).tzinfo is None
                or set(report["trims"]) != set(TARGETS)):
            return False
        columns = set()
        for name, row in report["trims"].items():
            price = row["price"]
            if (set(row) != {"column", "cltc_km", "price", *FEATURES} or type(row["column"]) is not int
                    or type(row["cltc_km"]) is not int or row["cltc_km"] != int(name.split()[1][:3])
                    or set(price) != {"label", "yuan"} or price["label"] != "官方指导价"
                    or type(price["yuan"]) is not int or not 10000 <= price["yuan"] < 1000000
                    or any(row[key] not in SYMBOLS.values() for key in FEATURES)):
                return False
            columns.add(row["column"])
        return columns == set(range(1, len(TARGETS) + 1))
    except (AttributeError, TypeError, KeyError, ValueError):
        return False


def check_config():
    result = {"source": SOURCE, "status": "unverified", "trims": {}, "scope": SCOPE,
              "catalog": {"source": CATALOG, "status": "unverified"}, "order": ORDER.copy()}
    try:
        executable = browser()
        if not executable:
            result["reason"] = "未找到可用的系统浏览器，请手动回访官网具名参数表"
        else:
            with ThreadPoolExecutor(max_workers=2) as pool:
                directory, detail = (pool.submit(render, executable, url) for url in (CATALOG, SOURCE))
                links = Page(directory.result()).links
                require((NAME, False) in links and ("探索" + NAME, False) in links)
                result["catalog"]["status"] = "ok"
                trims = parse_config(Page(detail.result()))
                result.update(status="ok", trims=trims, legend=SYMBOLS.copy(), features=FEATURES.copy())
    except (OSError, subprocess.SubprocessError, KeyError, TypeError, ValueError, IndexError, AssertionError):
        result["reason"] = "本轮目录、纯电车型路由、同表具名列或图例未核全，逐版价格和配置待核"
    result["checked_at"] = datetime.now(timezone(timedelta(hours=8))).isoformat(timespec="seconds")
    return result


def main(argv=()):
    parser = argparse.ArgumentParser(
        description="不带参数时联网核对长安启源 Q05 纯电车型目录和配置表，输出一行 JSON。",
        epilog="查询命令：python -X utf8 scripts/q05_config.py",
        allow_abbrev=False,
    )
    # argparse normally exits on the first help flag, ignoring trailing tokens.
    if argv and (len(argv) != 1 or argv[0] not in ("-h", "--help")):
        parser.error("查询时不带参数。查看离线帮助请单独使用 --help。")
    parser.parse_args(argv)
    report = check_config()
    print(json.dumps(report, ensure_ascii=False, separators=(",", ":")))
    return 0 if report["status"] == "ok" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
