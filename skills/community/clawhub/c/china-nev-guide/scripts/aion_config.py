"""Read an AION configuration table and align merged cells by trim."""

import argparse
import json
from urllib.parse import urlencode
from urllib.request import urlopen


CONFIG_URL = "https://www.aion.com.cn/Home/Api/getCarinfos"


def align_configuration(payload, expected_model):
    data = payload["data"]
    if data["carName"] != expected_model:
        raise ValueError(f"车型不匹配：官网返回 {data['carName']}")
    trims = data["tHead"]
    if not trims:
        raise ValueError("官网未返回版型")
    groups = []
    for group in data["tBody"]:
        rows = []
        unaligned = []
        for label, *cells in group["tdList"]:
            values = []
            for cell in cells:
                span = int(cell["colspan"])
                if not 1 <= span <= len(trims):
                    raise ValueError(f"配置表列跨度无效：{label['text']}")
                values.extend([cell["text"]] * span)
            if len(values) == len(trims):
                rows.append({"label": label["text"], "values": values})
            else:
                unaligned.append({"label": label["text"], "cells": cells})
        groups.append({"name": group["type"], "rows": rows, "unaligned": unaligned})
    return {"model": data["carName"], "trims": trims, "groups": groups}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cid", type=int, help="Numeric ID from the manufacturer configuration page")
    parser.add_argument("expected_model", help="Expected official table heading")
    args = parser.parse_args()
    body = urlencode({"cid": args.cid, "version": ""}).encode("ascii")
    with urlopen(CONFIG_URL, body, timeout=15) as response:
        payload = json.load(response)
    print(json.dumps(align_configuration(payload, args.expected_model), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
