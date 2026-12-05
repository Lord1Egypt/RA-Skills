#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""品茗进度计划 .spt 文件探针（只读、无损、可复核）

背景
----
品茗施工进度计划软件（网络图/横道图）保存的工程文件扩展名 .spt，
无公开格式说明。实测结构（2022 版，v00.0000.0007）：

  0x00  0x0f 'spt' + 12 字节版本号 "00.0000.0007"
  0x10  uint32 偏移表（指向各数据段），段数不固定
  段0   [len][GBK 项目名] \\n [YYYY-MM-DD 开工] \\n [YYYY-MM-DD 完工]
  其后  图签模板段：每格 = 标签 + 占位符，如
            b'\\x08' 工程名称  b'\\x20\\x0d' {ProjectName}
            b'\\x06' 总工期    b'\\x09' {RunTime}
            b'\\x08' 关键工作  b'\\x09' {KeyWork}
         占位符说明该格是"表头/图签"，真实数值在数据段另行填充。
  任务段 每条任务：[len][GBK 名称] + 定长二进制字段（工期/日期为二进制，
          非文本；未见公开规范）。

本脚本只做**可确证**的部分：
  1. 项目名称、开工日、完工日（文本段，GBK 可解）
  2. 图签标签清单（证明这是网络图版式，含关键工作/虚工作/时差三栏）
  3. 任务名称序列（含分部/分项两级，按出现顺序）
  4. 未解字段如实列出，不猜。

用法
----
  python3 spt_probe.py 文件.spt [更多.spt ...] [--json 输出.json] [--csv 输出.csv]
  python3 spt_probe.py DIR --recursive            # 目录批量
  python3 spt_probe.py 文件.spt --xlsx 输出.xlsx   # 需要 openpyxl

退出码：0 全部可读；1 有文件不可读（不是 spt 或已加密）。
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import struct
import sys

MAGIC = b"\x0fspt"
FONT_NAMES = {"宋体", "楷体", "黑体", "仿宋", "仿宋_GB2312", "微软雅黑", "隶书", "幼圆", "宋体-方正超大字符集"}
# 图签标签：出现在模板段，说明文件是网络图版式
TEMPLATE_LABELS = {
    "工程名称", "项目负责人", "文件名", "绘图人", "总工期", "审核人", "校对人",
    "起始时间", "结束时间", "关键工作", "一般工作", "虚工作", "时差", "品茗软件",
    "编制人", "编制日期", "施工单位", "建设单位",
}
# 已知未解字段（写进报告，避免使用者误以为已全部解析）
UNDECODED = [
    "每条任务的工期天数（二进制字段，未公开规范）",
    "任务起止日期（同上，文件内只有项目级起止为文本）",
    "逻辑关系/紧前紧后（二进制关系表，仅能确证存在，未解编码）",
    "关键线路标记（图签有 KeyWork 栏，标记位未解）",
]


def _gbk_char(b1: int, b2: int) -> str | None:
    if not (0x81 <= b1 <= 0xFE and 0x40 <= b2 <= 0xFE):
        return None
    try:
        return bytes([b1, b2]).decode("gbk")
    except UnicodeDecodeError:
        return None


def _read_str(buf: bytes, i: int, allow_ascii: bool = False) -> tuple[str | None, int]:
    """读 [len][GBK] 记录。返回 (字符串, 新位置)。"""
    if i >= len(buf):
        return None, i
    n = buf[i]
    if n == 0 or i + 1 + n > len(buf):
        return None, i
    seg = buf[i + 1:i + 1 + n]
    if any(b < 0x20 and b not in (0x09, 0x0A, 0x0D) for b in seg):
        return None, i
    try:
        s = seg.decode("gbk")
    except UnicodeDecodeError:
        return None, i
    if not s.strip():
        return None, i
    if not allow_ascii and not any("\u4e00" <= c <= "\u9fff" for c in s):
        return None, i
    if "\n" in s:
        return None, i
    return s, i + 1 + n


def _scan_tokens(buf: bytes) -> list[tuple[int, str]]:
    """顺序扫出所有 [len][GBK] 串（含项目名与任务名）。"""
    out: list[tuple[int, str]] = []
    i = 0
    while i < len(buf) - 2:
        s, nxt = _read_str(buf, i)
        if s is not None:
            out.append((i, s))
            i = nxt
        else:
            i += 1
    return out


def _project_meta(buf: bytes, offs: list[int]) -> dict:
    meta = {"name": None, "start": None, "finish": None}
    if not offs:
        return meta
    a = offs[0]
    s, nxt = _read_str(buf, a, allow_ascii=False)
    if s is None:
        return meta
    meta["name"] = s
    tail = buf[nxt:nxt + 80].decode("gbk", "ignore")
    import re
    dates = re.findall(r"20\d{2}-\d{2}-\d{2}", tail)
    if dates:
        meta["start"] = dates[0]
    if len(dates) > 1:
        meta["finish"] = dates[1]
    return meta


def parse_spt(path: str) -> dict:
    with open(path, "rb") as f:
        buf = f.read()
    res: dict = {"file": os.path.basename(path), "path": path, "size": len(buf), "ok": False}
    if not buf.startswith(MAGIC):
        res["error"] = "不是品茗 spt 文件（魔数不符）"
        return res
    res["version"] = buf[3:15].decode("ascii", "replace").strip("\x00")
    offs: list[int] = []
    p = 0x10
    while p + 4 <= min(len(buf), 0x80):
        v = struct.unpack_from("<I", buf, p)[0]
        if v == 0 or v >= len(buf):
            break
        offs.append(v)
        p += 4
    res["sections"] = len(offs)
    res["meta"] = _project_meta(buf, offs)

    tokens = _scan_tokens(buf)
    # 图签标签用直接字节检索（顺序扫描会被误命中打乱对齐，漏掉标签）
    labels = [lb for lb in TEMPLATE_LABELS if lb.encode("gbk") in buf]
    labels.sort(key=lambda lb: buf.find(lb.encode("gbk")))
    tasks: list[str] = []
    for _, s in tokens:
        if s in FONT_NAMES or s in TEMPLATE_LABELS:
            continue
        if s.startswith("{") and s.endswith("}"):
            continue
        tasks.append(s)
    # 第一项是项目/单位工程名，与段0重复则去掉
    if tasks and tasks[0] == res["meta"].get("name"):
        tasks = tasks[1:]
    res["template_labels"] = labels
    res["is_network_layout"] = "关键工作" in labels and "虚工作" in labels
    # 品茗表格是两列：左列（分部/子项）在每行重复，右列才是任务名
    from collections import Counter
    cnt = Counter(tasks)
    col1 = {k for k, v in cnt.items() if len(tasks) >= 4 and v >= max(2, len(tasks) // 3)}
    rows: list[dict] = []
    buf_row: str | None = None
    for s in tasks:
        if s in col1:
            buf_row = s
            continue
        rows.append({"col1": buf_row, "task": s})
    res["rows"] = rows if rows else [{"col1": None, "task": t} for t in tasks]
    res["task_sequence"] = [r["task"] for r in res["rows"]] or tasks
    res["col1_values"] = sorted(col1)
    res["repeated_tokens"] = {k: v for k, v in cnt.most_common(8) if v >= 2}
    res["undecoded"] = UNDECODED
    res["ok"] = bool(res["meta"]["name"] and res["task_sequence"])
    return res


def write_csv(rows: list[dict], path: str) -> None:
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["序号", "项目名称", "开工", "完工", "网络图版式", "任务数", "任务序列"])
        for k, r in enumerate(rows, 1):
            m = r.get("meta", {})
            w.writerow([k, m.get("name"), m.get("start"), m.get("finish"),
                        "是" if r.get("is_network_layout") else "否",
                        len(r.get("task_sequence", [])),
                        " / ".join(r.get("task_sequence", []))])


def write_xlsx(rows: list[dict], path: str) -> None:
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Font
    except ImportError:
        raise SystemExit("需要 openpyxl：python3 -m pip install openpyxl")
    wb = Workbook()
    ws = wb.active
    ws.title = "品茗spt清单"
    head = ["序号", "项目名称", "开工", "完工", "网络图版式", "任务数", "任务序列"]
    ws.append(head)
    for k, r in enumerate(rows, 1):
        m = r.get("meta", {})
        ws.append([k, m.get("name"), m.get("start"), m.get("finish"),
                   "是" if r.get("is_network_layout") else "否",
                   len(r.get("task_sequence", [])), " / ".join(r.get("task_sequence", []))])
    for c in ws[1]:
        c.font = Font(bold=True)
    widths = [6, 34, 12, 12, 10, 8, 120]
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[chr(64 + i)].width = w
    for row in ws.iter_rows(min_row=2):
        row[6].alignment = Alignment(wrap_text=True, vertical="top")
    ws2 = wb.create_sheet("任务明细")
    ws2.append(["项目名称", "序号", "任务/分部名称"])
    for r in rows:
        for k, t in enumerate(r.get("task_sequence", []), 1):
            ws2.append([r.get("meta", {}).get("name"), k, t])
    ws2.column_dimensions["A"].width = 34
    ws2.column_dimensions["C"].width = 40
    ws3 = wb.create_sheet("解析限制")
    ws3.append(["字段", "状态"])
    for u in UNDECODED:
        ws3.append([u, "未解（不猜）"])
    ws3.column_dimensions["A"].width = 60
    wb.save(path)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="品茗 .spt 进度文件探针")
    ap.add_argument("targets", nargs="+", help="文件或目录")
    ap.add_argument("--recursive", action="store_true", help="目录递归")
    ap.add_argument("--json", help="输出 JSON")
    ap.add_argument("--csv", help="输出 CSV")
    ap.add_argument("--xlsx", help="输出 Excel")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args(argv)

    files: list[str] = []
    for t in a.targets:
        if os.path.isdir(t):
            if a.recursive:
                for root, _, fs in os.walk(t):
                    files += [os.path.join(root, f) for f in fs if f.lower().endswith(".spt") and not f.startswith("._")]
            else:
                files += [os.path.join(t, f) for f in os.listdir(t)
                          if f.lower().endswith(".spt") and not f.startswith("._")]
        else:
            files.append(t)
    files.sort()
    if not files:
        print("未找到 .spt 文件")
        return 1

    rows = [parse_spt(f) for f in files]
    bad = [r for r in rows if not r.get("ok")]
    if not a.quiet:
        print(f"共 {len(rows)} 个文件，可解析 {len(rows) - len(bad)}，异常 {len(bad)}")
        for r in rows:
            m = r.get("meta", {})
            flag = "OK " if r.get("ok") else "ERR"
            net = "网络图" if r.get("is_network_layout") else "横道图/其他"
            print(f"[{flag}] {r['file']:<28} {m.get('start')}~{m.get('finish')} {net} 任务{len(r.get('task_sequence', []))}项  {m.get('name')}")
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(rows, f, ensure_ascii=False, indent=2)
        if not a.quiet:
            print("JSON ->", a.json)
    if a.csv:
        write_csv(rows, a.csv)
        if not a.quiet:
            print("CSV  ->", a.csv)
    if a.xlsx:
        write_xlsx(rows, a.xlsx)
        if not a.quiet:
            print("XLSX ->", a.xlsx)
    return 0 if not bad else 1


if __name__ == "__main__":
    import cli
    sys.exit(cli.run(main))
