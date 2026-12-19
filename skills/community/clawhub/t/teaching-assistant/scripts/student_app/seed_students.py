# -*- coding: utf-8 -*-
"""把 plan.py 产出的 plan_students.json 转成灌库 SQL（students 表）。

为什么不直接连库写：cloud-service 规定库操作只能走它的 MCP 工具，脚本不碰数据库。
本脚本只生成 SQL 文本，复制到 workbuddy_cloudservice_db_exec_sql(mode=write) 执行。
一次一条语句； students 表无 SELECT 策略，灌完只能靠 get_student() 精确读回验收。

用法：
  python seed_students.py <plan_students.json> [--out <sql文件>]
  # 默认打印到 stdout；--out 写文件方便整段复制
  python seed_students.py <plan_students.json> --upsert   # 用 ON CONFLICT 更新（重灌时用）

字段映射（plan_students.json -> students 表）：
  sid6 name avg min_score max_score submit complete sign sign_total level overall focus missing
"""
import json
import os
import sys


def esc(v):
    if v is None:
        return "NULL"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return str(v)
    s = str(v).replace("'", "''")
    return "'" + s + "'"


def gen(rows, upsert=False):
    cols = "sid6,name,avg,min_score,max_score,submit,complete,sign,sign_total,level,overall,focus,missing"
    sqls = []
    for r in rows:
        vals = [
            esc(r.get("sid6")), esc(r.get("name")), esc(r.get("avg")),
            esc(r.get("min_score")), esc(r.get("max_score")), esc(r.get("submit")),
            esc(r.get("complete")), esc(r.get("sign")), esc(r.get("sign_total")),
            esc(r.get("level")), esc(r.get("overall")),
            esc(json.dumps(r.get("focus") or [], ensure_ascii=False)) + "::jsonb",
            esc(json.dumps(r.get("missing") or [], ensure_ascii=False)) + "::jsonb",
        ]
        stmt = "INSERT INTO public.students (%s) VALUES (%s)" % (cols, ",".join(vals))
        if upsert:
            stmt += " ON CONFLICT (sid6) DO UPDATE SET " + ",".join(
                "%s=EXCLUDED.%s" % (c, c) for c in cols.split(",") if c != "sid6")
        sqls.append(stmt + ";")
    return sqls


def main(argv):
    if not argv:
        print(__doc__)
        return 1
    path = argv[0]
    d = json.load(open(path, encoding="utf-8"))
    rows = d.get("students") or []
    upsert = "--upsert" in argv
    sqls = gen(rows, upsert)
    txt = "\n".join(sqls)
    out = None
    if "--out" in argv:
        out = argv[argv.index("--out") + 1]
        with open(out, "w", encoding="utf-8") as f:
            f.write(txt + "\n")
    else:
        print(txt)
    sys.stderr.write("[seed] %d 名学生%s -> %s\n" %
                     (len(sqls), "（upsert）" if upsert else "", out or "stdout"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
