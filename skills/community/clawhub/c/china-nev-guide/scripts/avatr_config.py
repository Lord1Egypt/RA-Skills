"""Read official AVATR per-trim configuration fields from the model page."""

import argparse
import json
import re
from urllib.parse import urlencode
from urllib.request import urlopen

URL = "https://www.avatr.com/configuration"


def parameters(groups):
    for group in groups or ():
        for param in group["paramVOList"] or ():
            yield group["groupName"], param
        yield from parameters(group["childrenGroupVOList"])


def read_configuration(html, car):
    match = re.search(r'<script\b[^>]*\bid="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    if not match:
        raise ValueError("未读取到官网配置数据")
    data = json.loads(match[1])["props"]["pageProps"]["initData"]
    config = data["carConfigVO"]
    if config["carTypeCode"] != car or not data["subCarVOList"]:
        raise ValueError("车型不匹配或官网未返回版型")
    trims = []
    for trim in data["subCarVOList"]:
        values = trim["paramValueVOMap"]
        trims.append(
            {
                "trim": trim["carSubTypeName"],
                "fields": [
                    {"group": group, "name": param["paramName"], "value": values[param["paramId"]]}
                    for group, param in parameters(data["paramGroupVOList"])
                    if param["paramId"] in values
                ],
            }
        )
    return {"model": config["configName"], "trims": trims}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("car", help="Exact car code from the official configuration link")
    args = parser.parse_args()
    with urlopen(f"{URL}?{urlencode({'car': args.car})}", timeout=15) as response:
        result = read_configuration(response.read().decode("utf-8"), args.car)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
