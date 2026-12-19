"""Build, correct and hand over a small offline precision-weighing example."""
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile


def main():
    runner = Path(__file__).resolve().parents[2] / "scripts" / "flow.py"

    def call(*args):
        subprocess.run([sys.executable, "-B", "-X", "utf8", *map(str, args)], cwd=root, check=True)

    with tempfile.TemporaryDirectory(prefix="weighing 称重 ") as folder:
        root = Path(folder)
        db = sqlite3.connect(root / "demo.db")
        db.executescript("""
            create table bins(id text primary key, unit text);
            create table measures(mid text primary key, bin text references bins(id), d text, grams integer);
            insert into bins values ('b1','X'), ('b2','Y');
            insert into measures values ('A','b1','2026-01-10',100),('B','b2','2026-02-06',75);
        """)
        db.close()
        (root / "owner.txt").write_text("按称重日归月，每箱除去包装 5 克，归料仓所属车间。\n二月起包装改为 7 克。", "utf8")
        spec = {
            "scope": "称重演练",
            "evidence": {"r1": ["owner.txt", "按称重日归月，每箱除去包装 5 克，归料仓所属车间。"]},
            "roles": {"owner": {"from": "measures.bin", "to": "bins.id", "definition": "料仓负责归属", "cite": ["r1"]}},
            "nodes": {
                "weighed": {"definition": "每月每箱净重克", "cite": ["r1"], "key": ["mid"],
                             "sql": "select mid,bin,grams-5 as net from measures where d>=:start and d<:end"},
                "allocated": {"definition": "按车间归属净重", "cite": ["r1"], "refs": ["owner"], "key": ["mid"],
                              "sql": "select mid,unit,net from weighed join bins on bin=id"}},
            "checks": {"negative": {"definition": "净重不能为负", "cite": ["r1"], "sql": "select * from allocated where net<0"}},
            "outputs": {"month": "$month", "units": {"from": "allocated", "by": "unit",
                                                       "fields": {"grams": "sum net", "boxes": {"by": "mid", "value": "net"}}}}
        }
        (root / "spec.json").write_text(json.dumps(spec), "utf8")
        call(runner, "build", "--db", "demo.db", "--file", "spec.json", "--months", "2026-01", "2026-02",
             "--dest", "v1", "--confirm")
        change = {
            "base": json.loads((root / "v1/model.json").read_text("utf8"))["revision"],
            "evidence": {"r2": ["owner.txt", "二月起包装改为 7 克。"]},
            "nodes": {"weighed": {"definition": "二月起扣七克，此前扣五克", "cite": ["r1", "r2"],
                                  "sql": """select mid,bin,grams-(case when d>='2026-02-01' then 7 else 5 end) as net
                                            from measures where d>=:start and d<:end"""}},
            "tests": {"2026-01": {"allow": [], "expect": [[["units", "X", "grams"], 95]]},
                      "2026-02": {"allow": ["units"], "expect": [[["units", "Y", "grams"], 68]]}}}
        (root / "change.json").write_text(json.dumps(change), "utf8")
        call("v1/run.py", "correct", "--db", "demo.db", "--file", "change.json", "--dest", "v2", "--confirm")
        call("v2/run.py", "--db", "demo.db", "--month", "2026-02", "--out", "new.json")
        assert json.loads((root / "new.json").read_text("utf8"))["units"]["Y"]["boxes"] == {"B": 68}


if __name__ == "__main__":
    main()
