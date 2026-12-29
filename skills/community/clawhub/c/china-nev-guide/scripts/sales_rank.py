"""Read a specified month of national vehicle-series retail rankings."""

import argparse
import json
from urllib.parse import urlencode
from urllib.request import urlopen

URL = "https://autolink.sae-china.org/api/rankings/series"
PAGE_SIZE = 100


def rankings(year, month):
    rows = []
    page = 1
    total = None
    while total is None or len(rows) < total:
        query = urlencode({"year": year, "month": month, "sale_type": "retail",
                           "page": page, "page_size": PAGE_SIZE})
        with urlopen(f"{URL}?{query}", timeout=15) as response:
            result = json.load(response)
        if result["code"] != 1 or result["page"] != page or (total is not None and total != result["total"]):
            raise ValueError("榜单请求失败或分页数据发生变化")
        total = result["total"]
        items = result["data"]
        if len(items) != min(PAGE_SIZE, total - len(rows)):
            raise ValueError("榜单分页不完整")
        if any(row["year"] != year or row["month"] != month for row in items):
            raise ValueError("榜单月份与查询不一致")
        rows.extend(items)
        page += 1

    if len({row["series_id"] for row in rows}) != total:
        raise ValueError("榜单含重复车系")
    fields = ("rank", "series_id", "series_name", "brand_name", "retail_sales", "energy_type")
    return {
        "source": URL,
        "year": year,
        "month": month,
        "sale_type": "retail",
        "total": total,
        "rows": [{field: row[field] for field in fields} for row in rows],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("year", type=int)
    parser.add_argument("month", type=int, choices=range(1, 13))
    args = parser.parse_args()
    print(json.dumps(rankings(args.year, args.month), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
