"""Locate likely source paragraphs. Local hits are navigation, never live evidence."""
import argparse
import json
from pathlib import Path
import re
import unicodedata

FILES = ("model-routes.md", "market-coverage.md", "leapmotor-examples.md",
         "official-buying-catalog.md", "official-trim-specs.md", "official-order-matrix.md",
         "ownership-and-order.md")
URL = re.compile(r"https?://[^\s)>\]）]+")
PUNCT = re.compile(r"[\s·._\-]+")
TOPICS = {"配置": "配置|参数|座位|标配|选装|可选", "订单": "订单|订购|下订|报价|在售",
          "权益": "权益|活动|开票|交付|置换", "分期": "金融|贷款|分期|免息|月供",
          "选装": "选装|选配|可选|配置|标配", "售后": "门店|售后|服务中心|保养|受理|电话"}


def normalize(value):
    return PUNCT.sub("", unicodedata.normalize("NFKC", value).casefold())


def locate(root, query, topic=None, limit=6):
    key = normalize(query)
    if not key:
        raise ValueError("请提供车系或车型名称")
    # A numeric model suffix must not match a longer number (e.g. T1 vs T10).
    pattern = re.compile(re.escape(key) + (r"(?!\d)" if key[-1].isdigit() else ""))
    hits = []
    for name in FILES:
        heading = ""
        for number, raw in enumerate((root / name).read_text(encoding="utf-8").splitlines(), 1):
            if raw.startswith("#"):
                heading = raw.lstrip("# ")
                continue
            line = URL.sub("", raw).strip()
            if not line:
                continue
            direct = bool(pattern.search(normalize(line)))
            title = bool(pattern.search(normalize(heading)))
            if not (direct or title):
                continue
            links = list(dict.fromkeys(URL.findall(raw)))
            relevant = bool(topic and re.search(TOPICS[topic], line))
            score = 4 * title + 3 * direct + 3 * relevant + 2 * bool(links)
            if topic == "售后" and name == "ownership-and-order.md" and relevant:
                score += 8
            hits.append((score, {"file": "references/" + name, "line": number,
                                 "heading": heading, "preview": line[:120],
                                 "links": links[:8], "link_count": len(links)}))
    if topic == "售后":
        # The service rules also apply when the store name is missing locally.
        name = "ownership-and-order.md"
        lines = (root / name).read_text(encoding="utf-8").splitlines()
        for n, raw in enumerate(lines, 1):
            if raw.startswith("### 电话冲突或询问能否保养"):
                intro = next((v for v in lines[n:] if v.strip()), "")
                # A brand-specific locator must not be used for another maker.
                if "零跑" in key or "leapmotor" in key:
                    intro = next((v for v in lines[n:] if "leapmotor_store.py" in v), intro)
                links = list(dict.fromkeys(URL.findall(intro)))
                hits.insert(0, (30, dict(file="references/" + name, line=n, heading=raw.lstrip("# "),
                                        preview=URL.sub("", intro)[:120], links=links, link_count=len(links))))
                break
    hits.sort(key=lambda item: -item[0])
    return {"scope": "仅供定位。逐个核对同名、年款、动力和版型，本次仍须访问车企官网。",
            "query": query, "matches": len(hits), "hits": [row for _, row in hits[:limit]]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model")
    parser.add_argument("--topic", choices=TOPICS)
    parser.add_argument("--limit", type=int, choices=range(1, 21), default=6)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    refs = root / "references"
    if not refs.is_dir():
        refs = root / "source/china-nev-guide/references"
    try:
        result = locate(refs, args.model, args.topic, args.limit)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
