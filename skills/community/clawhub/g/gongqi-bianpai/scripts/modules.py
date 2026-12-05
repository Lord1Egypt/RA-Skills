#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""13 类业态移交节点模块——按业态取模板、与项目台账做对照。

为什么要有这个脚本：
    公司《施工管理手册》3.4.3 附了 13 张"业态移交节点模块"表，合计 2140 条节点，
    每种业态的节点清单、管控级别、完成标准、验证资料都不同（住宅 87 条、
    医疗卫生 182 条、机场 167 条……）。此前本 skill 只有一套按住宅自拟的
    73 个节点，换业态（医院、厂房、商业）就得手改，等于没编。

    本脚本把 13 张表解析成 assets/modules/*.json（由 parse_modules.py 生成），
    提供三件事：列清单、按业态导出节点表、与项目台账做覆盖对照。

用法：
    python3 modules.py --list
    python3 modules.py --biz 住宅 -o 交付目录 --format xlsx,docx
    python3 modules.py --biz medical --audit 项目配置.json --ledger 任务台账.json -o 对照.xlsx

注意：对照结果是"疑似"，不是判定。手册给的是节点清单与验收标准，不是任务分解，
名称不会逐字相同；最终是否覆盖须项目总工确认。脚本只把可疑的挑出来看。
"""

import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(os.path.dirname(HERE), "assets", "modules")
INDEX = os.path.join(ASSETS, "_index.json")

LEVEL_CN = {"1": "一级", "2": "二级", "3": "三级", "移交节点": "移交"}


def load_index():
    if not os.path.exists(INDEX):
        raise FileNotFoundError(f"业态资产未生成：{INDEX}\n"
                                f"  先跑 python3 scripts/parse_modules.py 解析知识库源表。")
    return json.load(open(INDEX, encoding="utf-8"))


def resolve(biz):
    """业态支持三种写法：英文键（medical）、中文名（医疗卫生）、文件名（03-medical）。"""
    idx = load_index()
    q = (biz or "").strip()
    for x in idx["index"]:
        if q in (x["biz"], x["label"], x["file"], x["file"].replace(".json", "")):
            return x
    for x in idx["index"]:                       # 再试包含关系，"医院"→医疗卫生
        if q and (q in x["label"] or q in x["biz"]):
            return x
    names = "、".join(f"{x['label']}({x['biz']})" for x in idx["index"])
    raise ValueError(f"未知业态：{biz}\n  可选：{names}")


def load_biz(x):
    return json.load(open(os.path.join(ASSETS, x["file"]), encoding="utf-8"))


# ---------------------------------------------------------------- 导出
def export(x, outdir, fmts=("xlsx",)):
    d = load_biz(x)
    os.makedirs(outdir, exist_ok=True)
    made = []

    if "xlsx" in fmts:
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
        from openpyxl.utils import get_column_letter
        import plan_engine as pe

        thin = Side(style="thin", color="808080")
        bd = Border(left=thin, right=thin, top=thin, bottom=thin)
        wb = Workbook()
        ws = wb.active
        ws.title = f"{x['label']}移交节点"

        ws.merge_cells("A1:G1")
        c = ws.cell(1, 1, f"{x['label']}业态移交节点模块（{d['count']} 个节点）")
        c.font = Font(name="黑体", size=14, bold=True)
        c.alignment = Alignment(horizontal="center", vertical="center")
        ws.row_dimensions[1].height = 28

        ws.merge_cells("A2:G2")
        c = ws.cell(2, 1, f"来源：施工管理手册 2022 版《施工管理手册》表单模板｜"
                          f"{d['source']}｜管控级别 1/2/3 由公司统一定义，移交节点单列")
        c.font = Font(name="宋体", size=8)
        c.alignment = Alignment(wrap_text=True, vertical="center")
        ws.row_dimensions[2].height = 26

        heads = ["序号", "阶段", "二级类别", "管控级别", "业务事项", "节点类别",
                 "完成标准", "验证资料"]
        width = [6, 10, 14, 10, 40, 10, 52, 34]
        for j, h in enumerate(heads, 1):
            cell = ws.cell(3, j, h)
            cell.font = Font(name="黑体", size=9, bold=True)
            cell.fill = PatternFill("solid", fgColor="D9E2F3")
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            cell.border = bd
            ws.column_dimensions[get_column_letter(j)].width = width[j - 1]
        ws.row_dimensions[3].height = 30

        for i, n in enumerate(d["nodes"], 4):
            vals = [n["no"], n["stage"], n["sub"], LEVEL_CN.get(n["level"], n["level"]),
                    n["name"], n["cat"], n["standard"], n["evidence"]]
            for j, v in enumerate(vals, 1):
                cell = ws.cell(i, j, v)
                cell.font = Font(name="宋体", size=9)
                cell.border = bd
                cell.alignment = Alignment(horizontal="center" if j in (1, 4, 6) else "left",
                                           vertical="center", wrap_text=j >= 5)
        ws.freeze_panes = "E4"
        ws.auto_filter.ref = f"A3:H{3 + len(d['nodes'])}"
        pe.print_setup(ws, title_row=True, paper="A3", orient="landscape", margin=0.5)
        p = os.path.join(outdir, f"{x['label']}业态-移交节点模块.xlsx")
        wb.save(p)
        made.append(p)

    if "docx" in fmts:
        from docx_writer import Docx
        doc = Docx(page="A3", orient="landscape")
        doc.title(f"{x['label']}业态移交节点模块", size=15,
                  sub=f"共 {d['count']} 个节点｜来源 施工管理手册 2022 版《施工管理手册》表单模板")
        rows = [heads] + [[n["no"], n["stage"], n["sub"], LEVEL_CN.get(n["level"], n["level"]),
                           n["name"], n["cat"], n["standard"], n["evidence"]] for n in d["nodes"]]
        doc.table(rows, widths_cm=[1.2, 2.0, 3.0, 1.8, 8.6, 1.9, 10.6, 7.0],
                  font_pt=7.5, header_rows=1)
        p = os.path.join(outdir, f"{x['label']}业态-移交节点模块.docx")
        doc.save(p)
        made.append(p)
    return made


# ---------------------------------------------------------------- 对照
def _bg(s):
    s = "".join(ch for ch in (s or "") if "\u4e00" <= ch <= "\u9fff" or ch.isalnum())
    return {s[i:i + 2] for i in range(len(s) - 1)} or {s}


def _terms(name):
    """把一个节点名拆成可比的短词。

    "基坑工程（土方、桩基、支护、降水）" 与台账里的"1#楼 桩基工程"字面不同，
    但括号里的分项能对上。只比整串会全部判"未见"，把实际已覆盖的也算成漏项。
    """
    body = re.sub(r"[（(][^）)]*[）)]", "", name or "").strip()
    out = [body]
    for part in re.findall(r"[（(]([^）)]*)[）)]", name or ""):
        out += re.split(r"[、，,/；;]", part)
    out += re.split(r"[、，,/；;]", body)
    return [t.strip() for t in dict.fromkeys(out) if len(t.strip()) >= 3]


def _best(name, pool):
    """pool: [(label, bg_set)]。返回 (覆盖度, 命中项)。覆盖度=节点词被命中项覆盖的比例。"""
    top = (0.0, None)
    for term in _terms(name):
        A = _bg(term)
        for lab, B in pool:
            if not B:
                continue
            cov = len(A & B) / len(A)
            if cov > top[0]:
                top = (cov, lab)
    return top


def _read_node_names(path):
    """从三级节点台账 xlsx 里取节点名称列（表头含"节点"或"名称"的那列）。"""
    from openpyxl import load_workbook
    wb = load_workbook(path, read_only=True, data_only=True)
    ws = wb.worksheets[0]
    rows = list(ws.iter_rows(values_only=True))
    wb.close()
    if not rows:
        return []
    hdr_i, col = None, None
    for i, r in enumerate(rows[:12]):
        for j, v in enumerate(r or []):
            if isinstance(v, str) and ("节点" in v and "名称" in v or v.strip() == "节点名称"):
                hdr_i, col = i, j
                break
        if col is not None:
            break
    if col is None:                       # 兜底：取最长文本列
        col = max(range(len(rows[0])),
                  key=lambda j: sum(len(str(r[j])) for r in rows[:40] if j < len(r) and r[j]))
        hdr_i = 0
    return [str(r[col]).strip() for r in rows[hdr_i + 1:]
            if col < len(r) and isinstance(r[col], str) and r[col].strip()]


def audit(x, tasks, out, node_names=()):
    """模块节点 × (总计划任务 / 三级节点) 的落实对照。

    手册给的是节点清单与验收标准，不是任务分解；粒度天然不同（住宅模块 87 条，
    总计划 56 个分部）。所以判定分三层：总计划落实到、三级节点落实到、两处都没落实到。
    第三类才需要项目总工逐条确认——前两类不能算漏项。
    """
    d = load_biz(x)
    # 任务有两个来源：ledger 台账（主键 tid）与 plan_engine.prepare（键 id）。
    # audit 只把编号当显示前缀与对齐用，取到哪个都行；两处都不给才用占位符，
    # 不再让 KeyError 冒到 cli 里被翻成"配置里缺少必填项：tid"。
    tp = [(f"{t.get('tid') or t.get('id') or '?'}｜{t['name']}", _bg(t["name"])) for t in tasks]
    np_ = [(n, _bg(n)) for n in node_names]

    rows, cnt = [], {"plan": 0, "node": 0, "weak": 0, "miss": 0}
    for n in d["nodes"]:
        ct, tt = _best(n["name"], tp)
        cn, tn = _best(n["name"], np_) if np_ else (0.0, None)

        if ct >= 0.55:
            verdict, where, key = "总计划已落实", f"总计划：{tt}", "plan"
            ev, best = ct, tt
        elif cn >= 0.55:
            verdict, where, key = "三级节点已落实", f"三级节点：{tn}", "node"
            ev, best = cn, tn
        elif max(ct, cn) >= 0.3:
            verdict, where, key = "疑似落实，需确认", (tt if ct >= cn else tn) or "", "weak"
            ev, best = max(ct, cn), (tt if ct >= cn else tn)
        else:
            verdict, where, key = "两处均未见落实", "", "miss"
            ev, best = max(ct, cn), None
        cnt[key] += 1
        rows.append([n["no"], LEVEL_CN.get(n["level"], n["level"]), n["name"], n["cat"],
                     where, f"{ev:.0%}" if best else "", verdict])

    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
    import plan_engine as pe

    thin = Side(style="thin", color="808080")
    bd = Border(left=thin, right=thin, top=thin, bottom=thin)
    wb = Workbook()
    ws = wb.active
    ws.title = "业态落实对照"

    ws.merge_cells("A1:G1")
    c = ws.cell(1, 1, f"{x['label']}业态移交节点 × 项目计划 落实对照")
    c.font = Font(name="黑体", size=14, bold=True)
    c.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 28

    ws.merge_cells("A2:G2")
    c = ws.cell(2, 1,
                f"总计划已落实 {cnt['plan']}｜三级节点已落实 {cnt['node']}｜"
                f"疑似需确认 {cnt['weak']}｜两处均未见 {cnt['miss']}"
                f"（共 {len(rows)} 个节点）。名称相似度对照，不是判定："
                f"手册给的是节点与验收标准，粒度比总计划细（住宅 87 条对 56 个分部），"
                f"「两处均未见」须项目总工逐条确认，不得直接当漏项上报。")
    c.font = Font(name="宋体", size=8, color="C00000")
    c.alignment = Alignment(wrap_text=True, vertical="center")
    ws.row_dimensions[2].height = 34

    heads = ["节点序号", "管控级别", "业务事项", "节点类别", "承载位置", "相似度", "对照结论"]
    width = [9, 9, 42, 10, 40, 8, 18]
    for j, h in enumerate(heads, 1):
        cell = ws.cell(3, j, h)
        cell.font = Font(name="黑体", size=9, bold=True)
        cell.fill = PatternFill("solid", fgColor="D9E2F3")
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = bd
        ws.column_dimensions[get_column_letter(j)].width = width[j - 1]

    fill_miss = PatternFill("solid", fgColor="FCE4E4")
    fill_weak = PatternFill("solid", fgColor="FFF2CC")
    for i, r in enumerate(rows, 4):
        for j, v in enumerate(r, 1):
            cell = ws.cell(i, j, v)
            cell.font = Font(name="宋体", size=9)
            cell.border = bd
            cell.alignment = Alignment(horizontal="center" if j in (1, 2, 4, 6) else "left",
                                       vertical="center", wrap_text=j in (3, 5))
            if r[6] == "两处均未见落实":
                cell.fill = fill_miss
            elif r[6] == "疑似落实，需确认":
                cell.fill = fill_weak
    ws.freeze_panes = "D4"
    ws.auto_filter.ref = f"A3:G{3 + len(rows)}"
    pe.print_setup(ws, title_row=True, paper="A3", orient="landscape", margin=0.5)
    wb.save(out)
    return cnt, len(rows)


def main():
    ap = argparse.ArgumentParser(description="13 类业态移交节点模块")
    ap.add_argument("--list", action="store_true", help="列出 13 个业态及节点数")
    ap.add_argument("--biz", help="业态：中文名/英文键/文件名")
    ap.add_argument("--out", "-o", help="输出目录（导出）或文件（对照）")
    ap.add_argument("--format", default="xlsx", help="导出格式，逗号分隔：xlsx,docx")
    ap.add_argument("--audit", help="项目配置.json：与台账做覆盖对照")
    ap.add_argument("--ledger", help="任务台账.json（不给则按配置现算）")
    ap.add_argument("--nodes", help="三级节点台账.xlsx（给了就一并比，手册的三级节点本就靠它承载）")
    args = ap.parse_args()

    if args.list:
        idx = load_index()
        print(f"13 类业态移交节点模块｜合计 {idx['total']} 个节点")
        print(f"  来源：{idx['source']}\n")
        print(f"  {'业态':<8}{'键':<12}{'节点':>5}  按管控级别")
        for x in sorted(idx["index"], key=lambda y: -y["count"]):
            lv = x["levels"]
            det = "／".join(f"{LEVEL_CN.get(k, k)}{v}" for k, v in lv.items())
            print(f"  {x['label']:<8}{x['biz']:<12}{x['count']:>5}  {det}")
        print("\n  导出示例：python3 scripts/modules.py --biz 住宅 -o 交付 --format xlsx,docx")
        return 0

    if not args.biz:
        ap.error("要么 --list，要么给 --biz")

    x = resolve(args.biz)

    if args.audit:
        cfg_path = args.audit
        if args.ledger and os.path.exists(args.ledger):
            tasks = json.load(open(args.ledger, encoding="utf-8"))
        else:
            import plan_engine as pe
            cfg = json.load(open(cfg_path, encoding="utf-8"))
            tasks, _, _, _, _, _ = pe.prepare(cfg, strict=False)
        nodes = []
        if args.nodes:
            nodes = _read_node_names(args.nodes)
        out = args.out or f"{x['label']}业态-覆盖对照.xlsx"
        if os.path.isdir(out):
            out = os.path.join(out, f"{x['label']}业态-覆盖对照.xlsx")
        cnt, total = audit(x, tasks, out, nodes)
        print(f"{x['label']}业态 {total} 个节点 × 总计划 {len(tasks)} 条"
              + (f" × 三级节点 {len(nodes)} 条" if nodes else "（未给三级节点台账）"))
        print(f"  总计划已落实 {cnt['plan']}｜三级节点已落实 {cnt['node']}"
              f"｜疑似需确认 {cnt['weak']}｜两处均未见 {cnt['miss']}")
        print(f"→ {out}")
        print("  提醒：这是名称相似度对照，未见对应须人工确认，不得直接当漏项上报。")
        return 0

    if not args.out:
        ap.error("导出需要 -o 输出目录")
    fmts = tuple(s.strip().lower() for s in args.format.split(",") if s.strip())
    made = export(x, args.out, fmts)
    print(f"{x['label']}业态 {x['count']} 个节点已导出：")
    for p in made:
        print(f"  → {p}")
    return 0


if __name__ == "__main__":
    import cli
    import sys
    sys.exit(cli.run(main))
