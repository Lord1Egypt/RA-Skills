#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""计划适配器：任意输入 → 任意输出类型。

用户给的东西可能长这样：
    · 一份项目配置（JSON）
    · 一份标准计划（plan.json）
    · 一张从没见过的计划表（xlsx/csv/docx，列名各写各的，甚至没有表头）

用户要的东西也可能各不相同：
    · 四级计划（总/年/月/周）
    · Excel 横道图
    · 双代号 / 单代号网络图
    · 前锋线、资源直方图
    · 报建设单位的简表（每单体一页，五列）

以前要用户自己判断"先 import_plan 再 gantt_excel"，选错入口就报些看不懂的错。
这里只留一个入口：认输入、归一成标准计划、再按 --as 分发。

识别规则（不猜，认不出就停）：
    .json 里有 tasks 键        → 标准计划
    .json 里有 start_date 键   → 项目配置（走 plan_engine）
    其它 xlsx/xlsm/csv/docx/xml → 用 import_plan 解析

用法：
    python3 plan_adapter.py 任意输入 --as gantt  -o 横道图.xlsx
    python3 plan_adapter.py 任意输入 --as network -o 网络图.svg
    python3 plan_adapter.py 任意输入 --as owner  -o 报建设单位.xlsx
    python3 plan_adapter.py 表.xlsx --map name=工作描述,start=起,end=止 --as json -o plan.json
    python3 plan_adapter.py 配置.json --as master -o 工期计划.xlsx --from E05 --from-date 2027-03-01
"""
import argparse
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable

AS_CHOICES = {
    "json": "标准计划 JSON（中间件，可喂任何下游）",
    "master": "四级计划 xlsx（总/年/月/周/日 + 三级节点），仅配置输入可出",
    "gantt": "Excel 横道图（真图表 + 条件格式）",
    "network": "双代号网络图 SVG",
    "aon": "单代号网络图 SVG",
    "front": "前锋线（需 --check 日期）",
    "resource": "资源直方图",
    "owner": "报建设单位简表（每单体一页，五列）",
}


def _die(msg, code=2):
    print(f"✗ {msg}", file=sys.stderr)
    raise SystemExit(code)


def _run(label, args, quiet=False):
    r = subprocess.run([PY] + args, capture_output=True, text=True)
    if r.returncode != 0:
        print(f"✗ {label} 失败（退出码 {r.returncode}）", file=sys.stderr)
        for line in (r.stdout + r.stderr).strip().splitlines()[-6:]:
            print("   " + line, file=sys.stderr)
        raise SystemExit(r.returncode)
    if not quiet:
        for line in r.stdout.strip().splitlines():
            print("   " + line)
    return r


def sniff(path):
    """判断输入是什么：plan / config / table。"""
    ext = os.path.splitext(path)[1].lower()
    if ext == ".json":
        try:
            d = json.load(open(path, encoding="utf-8"))
        except Exception as e:
            _die(f"读不了这个 JSON：{e}")
        if isinstance(d, dict) and "tasks" in d:
            return "plan"
        if isinstance(d, dict) and ("start_date" in d or "contract_days" in d):
            return "config"
        if isinstance(d, list):
            return "plan"
        _die("这个 JSON 既没有 tasks（计划）也没有 start_date（配置），不认。"
             "若是导出格式见 references/自定义骨架与任意输入.md")
    if ext in (".xlsx", ".xlsm", ".csv", ".docx", ".xml"):
        return "table"
    if ext == ".mpp":
        _die("Project .mpp 是私有二进制，不硬扒。三条路：Project 另存 XML、"
             "ProjectLibre 导 xlsx、MPXJ+JRE")
    _die(f"不认识的输入类型 {ext}，支持 .json/.xlsx/.xlsm/.csv/.docx/.xml")


def to_plan(src, out_plan, map_spec=None, sheet=None, year=None, infer=False):
    """把任意输入归一成标准计划，直接写到 out_plan。返回 (plan_path, kind, cfg_path)。

    config 输入时同时返回 cfg_path（master 用），plan 由 plan_engine 出。
    以前中间文件先写 outdir/plan.json 再复制，跑完会留一份多余的 plan.json；
    现在直接写目标路径，不留垃圾。
    """
    kind = sniff(src)
    if kind == "plan":
        return src, kind, None
    out = out_plan
    if kind == "table":
        args = [os.path.join(HERE, "import_plan.py"), src, "-o", out]
        if map_spec:
            args += ["--map", map_spec]
        if sheet:
            args += ["--sheet", str(sheet)]
        if year:
            args += ["--year", str(year)]
        if infer:
            args += ["--infer"]
        _run("解析计划表", args)
        return out, kind, None
    # config：先出计划，再把它当标准计划用
    args = [os.path.join(HERE, "plan_engine.py"), src, "-o", out]
    _run("按配置生成计划", args)
    return out, kind, src


# ---------------------------------------------------------------- 报建设单位简表
OWNER_COLS = ["任务名称", "工期(天)", "开始", "完成", "备注"]


def write_owner(plan_path, out_path, title=None):
    """报建设单位表式：每单体一页，五列，层级用前导空格缩进，日期用真日期。"""
    import datetime as dt

    import openpyxl
    from openpyxl.styles import Alignment, Border, Font, Side

    d = json.load(open(plan_path, encoding="utf-8"))
    tasks = d.get("tasks") or []
    if not tasks:
        _die("计划里没有任务，出不了报审表")
    meta = d.get("meta") or {}
    title = title or meta.get("project") or "进度计划"

    def as_date(v):
        if isinstance(v, (dt.date, dt.datetime)):
            return v.date() if isinstance(v, dt.datetime) else v
        s = str(v or "")[:10]
        try:
            return dt.date.fromisoformat(s)
        except Exception:
            return None

    groups = {}
    for t in tasks:
        groups.setdefault(t.get("building") or "全场", []).append(t)

    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    thin = Side(style="thin", color="B4B4B4")
    bd = Border(left=thin, right=thin, top=thin, bottom=thin)
    for bname, items in groups.items():
        ws = wb.create_sheet(bname[:28] or "全场")
        ws.cell(1, 1, f"{title} {bname} 进度计划").font = Font(bold=True, size=14)
        ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(OWNER_COLS))
        ws.cell(1, 1).alignment = Alignment(horizontal="center")
        for i, h in enumerate(OWNER_COLS, 1):
            c = ws.cell(2, i, h)
            c.font = Font(bold=True)
            c.alignment = Alignment(horizontal="center", vertical="center")
            c.border = bd
        ws.column_dimensions["A"].width = 46
        for col, w in zip("BCDE", (10, 12, 12, 18)):
            ws.column_dimensions[col].width = w
        r = 3
        for t in sorted(items, key=lambda x: (str(x.get("start") or ""),
                                              str(x.get("wbs") or ""))):
            lvl = int(t.get("level") or 0)
            nm = "    " * max(lvl - 1, 0) + str(t.get("name") or "")
            ws.cell(r, 1, nm)
            ws.cell(r, 2, t.get("dur"))
            s, e = as_date(t.get("start")), as_date(t.get("end"))
            c3, c4 = ws.cell(r, 3, s), ws.cell(r, 4, e)
            for cc in (c3, c4):
                cc.number_format = "yyyy-mm-dd"
            ws.cell(r, 5, t.get("note") or "")
            if lvl in (1, 2):
                for cc in range(1, 6):
                    ws.cell(r, cc).font = Font(bold=True)
            for cc in range(1, 6):
                ws.cell(r, cc).border = bd
            r += 1
        ws.freeze_panes = "A3"
    wb.save(out_path)
    print(f"   报建设单位简表：{len(groups)} 个单体 / {len(tasks)} 项 → {out_path}")


# ---------------------------------------------------------------- 入口
def main():
    ap = argparse.ArgumentParser(
        description="计划适配器：任意输入（配置 / 标准计划 / 任何计划表）→ 任意输出类型",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="可用的 --as：\n" + "\n".join(f"  {k:9}{v}" for k, v in AS_CHOICES.items()))
    ap.add_argument("src", help="输入：配置 json / plan.json / xlsx / csv / docx / MSPDI xml")
    ap.add_argument("--as", dest="target", default="gantt", choices=list(AS_CHOICES),
                    help="要输出成什么（默认 gantt）")
    ap.add_argument("-o", "--output", required=True, help="输出文件")
    ap.add_argument("--map", default=None,
                    help="表列名认不出时手工钉列：name=工作描述,start=起,end=止,pred=依赖")
    ap.add_argument("--sheet", default=None, help="Excel 工作表名或序号")
    ap.add_argument("--year", type=int, default=None, help="表里日期没年份时指定年份")
    ap.add_argument("--infer", action="store_true", help="表里没有紧前列时按顺序补 FS")
    ap.add_argument("--template", default=None, help="自编骨架 json（配置输入时用）")
    ap.add_argument("--from", dest="from_key", default=None, help="从任意工序起排")
    ap.add_argument("--from-date", default=None, help="起排日期 YYYY-MM-DD")
    ap.add_argument("--check", default=None, help="前锋线检查日期 YYYY-MM-DD")
    ap.add_argument("--title", default=None, help="标题（报建设单位表用）")
    ap.add_argument("--fold", action="store_true", help="单代号折叠成分部级")
    ap.add_argument("--keep", default=None,
                    help="保留中间产物 plan.json 到此路径（默认放临时目录，跑完删除）")
    args = ap.parse_args()

    src = os.path.abspath(args.src)
    if not os.path.exists(src):
        _die(f"找不到输入文件：{src}")

    tmpdir = os.path.dirname(os.path.abspath(args.output))
    os.makedirs(tmpdir, exist_ok=True)
    keep = args.keep or os.path.join(tmpdir, ".plan-adapter-plan.json")
    plan, kind, cfg_path = to_plan(src, keep, args.map, args.sheet,
                                   args.year, args.infer)
    if os.path.abspath(plan) != os.path.abspath(keep):
        # 统一落到输出目录，且用固定名，便于用户回查与二次使用
        import shutil
        shutil.copyfile(plan, keep)
        plan = keep

    tgt = args.target
    if tgt == "json":
        if os.path.abspath(args.output) != os.path.abspath(plan):
            import shutil
            shutil.copyfile(plan, args.output)
        else:
            print("   （--as json 的输出就是归一后的计划本身，未再复制）")
        print(f"✓ 标准计划：{args.output}")
    elif tgt == "master":
        if kind != "config":
            _die("四级计划（总/年/月/周/日 + 三级节点）需要项目配置：合同工期、楼栋、层数"
                 "只有配置里有，一张表给不出。请把这份计划配上配置，或改用 "
                 "--as gantt / network / owner")
        cmd = [os.path.join(HERE, "plan_engine.py"), cfg_path, "-o", args.output]
        if args.template:
            cmd += ["--template", args.template]
        if args.from_key:
            cmd += ["--from", args.from_key]
        if args.from_date:
            cmd += ["--from-date", args.from_date]
        _run("生成四级计划", cmd)
    elif tgt == "gantt":
        _run("生成横道图", [os.path.join(HERE, "gantt_excel.py"), plan,
                           "-o", args.output, "--style", "all"])
    elif tgt == "network":
        _run("生成双代号网络图", [os.path.join(HERE, "network_diagram.py"), plan,
                               "-o", args.output])
    elif tgt == "aon":
        cmd = [os.path.join(HERE, "aon_diagram.py"), plan, "-o", args.output]
        if args.fold:
            cmd.append("--fold")
        _run("生成单代号网络图", cmd)
    elif tgt == "front":
        if not args.check:
            _die("前锋线必须给检查日期：--check 2027-06-01")
        _run("生成前锋线", [os.path.join(HERE, "progress_front.py"), plan,
                          "--check", args.check, "-o", args.output])
    elif tgt == "resource":
        _run("生成资源直方图", [os.path.join(HERE, "resource_plan.py"), plan,
                             "-o", args.output])
    elif tgt == "owner":
        write_owner(plan, args.output, args.title)
    print(f"✓ 完成：{args.output}（输入识别为 {kind}）")


if __name__ == "__main__":
    sys.exit(main())
