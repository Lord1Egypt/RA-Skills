"""Read the public order-page benefits for the Tai 7 DM long-range series."""

import json
from datetime import datetime
from html.parser import HTMLParser
from urllib.request import Request, urlopen


ORDER_URL = "https://www.fangchengbao.com/makeOrder?type=tai7DM"
MODEL = "钛7DM长续航版"


class OrderPage(HTMLParser):
    def __init__(self):
        super().__init__()
        self.matches = []

    def handle_starttag(self, tag, attrs):
        data = dict(attrs).get("data-json")
        if not data or '"benefits"' not in data or MODEL not in data:
            return
        for item in json.loads(data).get("benefits", []):
            if item.get("carModel") == MODEL:
                self.matches.append(item)


def main():
    request = Request(ORDER_URL, headers={"User-Agent": "Mozilla/5.0"})
    page = OrderPage()
    with urlopen(request, timeout=12) as response:
        page.feed(response.read().decode("utf-8"))
    if len(page.matches) != 1:
        raise ValueError(f"Expected one benefits object for {MODEL}, found {len(page.matches)}")
    evidence = {
        "source": ORDER_URL,
        "retrieved_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "car_model": MODEL,
        "benefits": page.matches[0]["content"],
    }
    print(json.dumps(evidence, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
