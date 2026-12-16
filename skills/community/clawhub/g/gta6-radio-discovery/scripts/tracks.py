"""Filter GTABase radio tables from a Crawlora JSON response on stdin."""
import argparse
from html.parser import HTMLParser
import json
import sys
import unicodedata


def normalized(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


class Stations(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows = []
        self.station = ""
        self.row = self.field = None

    def handle_starttag(self, tag, attrs):
        classes = (dict(attrs).get("class") or "").split()
        if tag == "h3":
            self.station = ""
            self.field = "station" if "contentheading" in classes else None
        elif tag == "tr":
            self.row = {"title": "", "artist": ""}
        elif self.row is not None:
            if tag == "strong":
                self.field = "title"
            elif tag == "span" and "article-info" in classes:
                self.field = "artist"

    def handle_data(self, text):
        if self.field == "station":
            self.station += text
        elif self.field and self.row is not None:
            self.row[self.field] += text

    def handle_endtag(self, tag):
        if tag in ("h3", "span", "strong", "tr"):
            self.field = None
        if tag == "tr" and self.row is not None:
            entry = {k: v.strip() for k, v in self.row.items()}
            if self.station.strip() and all(entry.values()):
                self.rows.append(dict(station=self.station.strip(), **entry))
            self.row = None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--station", default="")
    parser.add_argument("--query", default="")
    args = parser.parse_args()
    stations = Stations()
    try:
        stations.feed(json.load(sys.stdin)["data"]["html"])
        stations.close()
    except (KeyError, ValueError, TypeError) as error:
        parser.error(f"invalid guide response: {error}")
    if not stations.rows:
        parser.error("no station rows parsed, check the source layout")
    for row in stations.rows:
        if normalized(args.station) in normalized(row["station"]) and all(
            word in normalized(row["title"] + " " + row["artist"])
            for word in normalized(args.query).split()
        ):
            print(json.dumps(row, ensure_ascii=False))


if __name__ == "__main__":
    main()
