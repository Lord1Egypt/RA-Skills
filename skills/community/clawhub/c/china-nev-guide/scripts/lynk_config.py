"""Read current public rows from the two official Lynk 10 configuration tables."""

import argparse
import json
import re
from urllib.request import Request, urlopen


ORIGIN = "https://www.lynkco.com.cn"
TABLES = {"em-p": "10", "10+": "10jia"}
CONFIG_REQUEST = re.compile(
    r"""axios\.post\(\s*['"](/api/geely/lynk/configurator)['"]\s*,
        \s*\{\s*name\s*:\s*['"](\d+)['"]\s*\}""",
    re.VERBOSE,
)


def read_table(model, field):
    url = f"{ORIGIN}/cars/{TABLES[model]}/10-configurator"
    with urlopen(url, timeout=15) as response:
        page = response.read().decode("utf-8")
    match = CONFIG_REQUEST.search(page)
    if match is None:
        raise ValueError("The official table no longer exposes the expected request")
    path, table_id = match.groups()
    request = Request(
        ORIGIN + path,
        data=json.dumps({"name": table_id}).encode("utf-8"),
        headers={"Content-Type": "application/json", "Referer": url},
    )
    with urlopen(request, timeout=15) as response:
        table = json.load(response)["data"]
    rows = []
    for group in table["groups"]:
        for row in group["rows"]:
            if field in row["name"]:
                rows.append({
                    "field": row["name"],
                    "trims": [
                        {**{key: trim[key] for key in ("name", "price")},
                         "grade": trim["displacement"]["name"], "value": cell["value"]}
                        for cell in row["cells"] for trim in cell["series"]
                    ],
                })
    return {"source": url, "price_unit": "CNY 10,000", "rows": rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", choices=TABLES)
    parser.add_argument("field", help="Chinese text to match in official row names")
    args = parser.parse_args()
    print(json.dumps(read_table(args.model, args.field), indent=2, ensure_ascii=True))
