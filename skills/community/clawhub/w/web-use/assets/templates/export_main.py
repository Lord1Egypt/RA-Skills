#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""__PROJECT_NAME__ — 配置驱动的 Web 数据导出（由 web-use skill 脚手架生成于 __GENERATED__）。

流程：读 config.json → 带 Cookie 的 Session → 分页拉取列表接口 → 本地筛选 → 写 xlsx。
通用能力（HTTP / xlsx / 去重状态）都在 lib/ 下，**优先复用，不要重写**。

常见改造点：
- 目标系统有"导出全部"按钮（异步任务）时，用 lib/web_client.py 的 AsyncExportTask 替换分页拉取，
  这样能拿到后端的计算列；做法见 references/ticket-export-example.md。
- 筛选条件不够时在 FILTERS 段扩展；输出列在 config.json 的 output.columns 配置。

用法：
    python3 export_main.py                       # 全量导出
    python3 export_main.py --check               # 只验证登录态
    python3 export_main.py --from 2026-09-01 --to 2026-09-17
    python3 export_main.py --field 状态=待回应 --dry-run
    python3 export_main.py --state               # 增量模式：只导出未导出过的 ID
    python3 export_main.py --full                # 只读核对接口与历史状态
    python3 export_main.py --full --state        # 核对并补导缺失 ID
"""
import argparse
import json
import math
import os
import sys
from datetime import datetime, timedelta

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BASE_DIR, "lib"))

import web_client as wc          # noqa: E402  会话 / 分页 / 容错请求
import credentials
from export_state import (ColumnSnapshot, ExportState, append_log,
                          index_rows, write_verified)

CONFIG_PATH = os.path.join(BASE_DIR, "config.json")
STATE_FILE = os.path.join(BASE_DIR, ".export_state.json")
SNAPSHOT_FILE = os.path.join(BASE_DIR, ".column_snapshot.json")
LOG_FILE = os.path.join(BASE_DIR, "export.log")


def load_config(path=CONFIG_PATH):
    if not os.path.exists(path):
        sys.exit("缺少配置文件 %s（脚手架生成时会自动创建）" % path)
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def parse_date(s):
    s = str(s or "").strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            pass
    return None


def row_value(row, key):
    """取值：支持 a.b 形式的嵌套字段。"""
    if not key:
        return ""
    cur = row
    for part in str(key).split("."):
        if isinstance(cur, dict):
            cur = cur.get(part)
        else:
            return ""
    return wc.strip_html(cur) if cur is not None else ""


def match_filters(row, args, fk):
    """本地筛选（AND 组合）。按需扩展。"""
    if args.ids:
        cands = [x.strip() for x in args.ids.replace("，", ",").split(",") if x.strip()]
        v = row_value(row, fk.get("id"))
        if not any(c == v or c in v for c in cands):
            return False
    if args.keyword:
        if args.keyword.lower() not in row_value(row, fk.get("title")).lower():
            return False
    if args.status:
        if row_value(row, fk.get("status")) != args.status:
            return False
    if args.field:
        for kv in args.field:
            if "=" not in kv:
                continue
            k, v = kv.split("=", 1)
            if v.strip().lower() not in row_value(row, k.strip()).lower():
                return False
    if args.from_date or args.to_date:
        cd = parse_date(row_value(row, fk.get("created")))
        if cd is None:
            return False
        if args.from_date and parse_date(args.from_date) and cd < parse_date(args.from_date):
            return False
        if args.to_date:
            to = parse_date(args.to_date)
            if to and cd > to + timedelta(days=1):  # 含当天
                return False
    return True


def resolve_columns(cfg, sample_row):
    """决定输出列：config.output.columns（[{key,title}]）优先，否则按首行键顺序全取。"""
    cols = cfg.get("output", {}).get("columns") or []
    if cols:
        return [(c["key"], c.get("title", c["key"])) for c in cols if c.get("key")]
    keys = []
    for row in (sample_row,):
        if isinstance(row, dict):
            keys = list(row.keys())
    return [(k, k) for k in keys]


def main():
    ap = argparse.ArgumentParser(description="__PROJECT_NAME__ 数据导出")
    ap.add_argument("--config", default=CONFIG_PATH, help="配置文件路径")
    ap.add_argument("--ids", help="按唯一标识筛选（逗号分隔）")
    ap.add_argument("--keyword", help="标题关键字（包含）")
    ap.add_argument("--status", help="状态（精确）")
    ap.add_argument("--field", action="append", help="任意字段 键=值（可多次）")
    ap.add_argument("--from", dest="from_date", help="创建时间起 YYYY-MM-DD")
    ap.add_argument("--to", dest="to_date", help="创建时间止 YYYY-MM-DD（含当天）")
    ap.add_argument("-o", "--output", help="输出文件（默认按 config 的模板命名）")
    ap.add_argument("--limit", type=int, help="最多拉取条数（调试）")
    ap.add_argument("--max-pages", type=int, help="分页安全上限，未确认结束时中止，不写部分结果")
    ap.add_argument("--delay", type=float, help="页间隔秒数，至少 0.3")
    ap.add_argument("--full", action="store_true",
                    help="完整扫描配置的接口并核对 ID，默认只读；加 --state 才补导缺失 ID")
    ap.add_argument("--state", action="store_true", help="增量模式：跳过已导出的 ID")
    ap.add_argument("--dry-run", action="store_true", help="只统计不写文件")
    ap.add_argument("--check", action="store_true", help="只验证登录态后退出")
    ap.add_argument("--approve-write", action="store_true", help="已授权配置的非 GET 接口请求")
    credentials.add_options(ap)
    args = ap.parse_args()

    if args.full and (args.check or args.limit is not None or args.ids or args.field
                      or args.status or args.keyword or args.from_date or args.to_date):
        ap.error("--full 不能与 --check、--limit 或本地筛选条件同用")
    if args.full and args.output and not args.state:
        ap.error("--full 默认只读，补导到指定文件需同时使用 --state")
    if args.limit is not None and args.limit <= 0:
        ap.error("--limit 必须为正整数")
    cfg = load_config(args.config)
    syscfg, listcfg = cfg.get("system", {}), cfg.get("list", {})
    fk, outcfg = cfg.get("fields", {}), cfg.get("output", {})

    source = cfg.get("source", {})
    timeout = source.get("timeout", 60)
    if type(timeout) not in (int, float) or not math.isfinite(timeout) or timeout <= 0:
        ap.error("source.timeout 必须是有限正数，单位为秒")
    max_pages = args.max_pages
    if max_pages is None:
        max_pages = listcfg.get("max_pages", source.get("max_pages", 10000))
    delay = args.delay
    if delay is None:
        delay = listcfg.get("delay", source.get("delay", 0.3))
    paging = listcfg.get("paging", "offset")
    if paging not in ("offset", "page"):
        ap.error("list.paging 仅支持 offset 或 page")
    if (args.full or args.state) and not fk.get("id"):
        ap.error("核对和增量导出需配置 fields.id")
    method = listcfg.get("method", "get").lower()
    if method not in ("get", "post"):
        sys.exit("导出列表仅支持 GET 和 POST")
    if method == "post" and not args.approve_write:
        sys.exit("非 GET 接口请核实请求内容后使用 --approve-write")
    cookie, _ = credentials.for_cli(args, syscfg, BASE_DIR)
    session = wc.make_session(cookie, referer=syscfg.get("referer") or syscfg.get("base_url"),
                              target=listcfg["url"])

    page_options = dict(
        params=dict(listcfg.get("params") or {}), method=method, timeout=timeout,
        rows_key=listcfg.get("rows_key", "rows"), total_key=listcfg.get("total_key", "total"),
        offset_key=listcfg.get("offset_key", "offset") if paging == "offset" else None,
        limit_key=listcfg.get("limit_key", "limit"),
        page_key=listcfg.get("page_key", "page") if paging == "page" else None)
    if args.check:
        ok, msg = wc.check_login(session, listcfg["url"], **page_options)
        print("登录态: %s" % msg)
        sys.exit(0 if ok else 1)

    print("=" * 60)
    print("  %s 导出 | %s" % (syscfg.get("name", "导出"), datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    print("=" * 60)

    # ---- 拉取 + 筛选 ----
    state = ExportState(STATE_FILE, strict=True) if args.state or args.full else None
    matched, scanned = [], 0
    for row in wc.iter_paged(
            session, listcfg["url"], page_size=listcfg.get("page_size", 1000),
            max_items=args.limit,
            sleep=delay, max_pages=max_pages, require_empty=args.full, **page_options):
        scanned += 1
        if not isinstance(row, dict):
            raise ValueError("第 %d 条记录不是对象" % scanned)
        if match_filters(row, args, fk):
            matched.append(row)
    print("扫描 %d 条，命中 %d 条" % (scanned, len(matched)))

    if not matched:
        if args.full:
            print("全量核对：唯一 0，已导 0，待补 0，仅历史 %d" % len(state))
        print("无命中数据，未生成文件。")
        return
    key_title = resolve_columns(cfg, matched[0])
    headers = [t for _k, t in key_title]
    rows = [[row_value(r, k) for k, _t in key_title] for r in matched]
    id_index = None
    if state is not None:
        unique, id_index = index_rows(rows, [k for k, _ in key_title], fk["id"])
        before = len(rows)
        rows = [row for key, row in unique.items() if key not in state]
        if args.full:
            known = len(unique) - len(rows)
            print("全量核对：唯一 %d，已导 %d，待补 %d，仅历史 %d" %
                  (len(unique), known, len(rows), len(state) - known))
            if not args.state:
                print("只读核对完成，未写工作簿或状态。")
                return
        print("增量去重: 跳过 %d 条，剩余 %d 条" % (before - len(rows), len(rows)))
        if not rows:
            return
    if args.dry_run:
        print("[dry-run] 不写文件。")
        return

    now = datetime.now()
    if args.output:
        out = os.path.expanduser(args.output)
    else:
        directory = os.path.expanduser(outcfg.get("dir") or ".")
        filename = outcfg.get("file_template", "{name}_{date}.xlsx").format(
            name=syscfg.get("name", "export"), date=now.strftime("%Y%m%d"))
        out = os.path.join(BASE_DIR, directory, filename)
        # 同一天多次增量时保留此前批次，否则历史状态仍在但原工作簿已丢失。
        if args.state and os.path.exists(out):
            stem, ext = os.path.splitext(out)
            out = stem + now.strftime("_%H%M%S_%f") + ext
    write_verified(out, headers, rows, outcfg.get("sheet_name", "Sheet1"),
                   state=state, id_index=id_index)
    print("已写出: %s (%d 行 x %d 列)" % (out, len(rows), len(headers)))

    # ---- 状态 / 快照 / 日志 ----
    snapshot = ColumnSnapshot(SNAPSHOT_FILE)
    drift = snapshot.detect(syscfg.get("name", "default"), [k for k, _t in key_title])
    print(snapshot.describe(syscfg.get("name", "default"), drift))
    if not drift.changed:
        snapshot.update(syscfg.get("name", "default"), [k for k, _t in key_title])
    append_log(LOG_FILE, "scanned=%d matched=%d file=%s" % (scanned, len(rows), os.path.basename(out)))


if __name__ == "__main__":
    try:
        main()
    except (wc.ApiError, ValueError, OSError) as exc:
        sys.exit("导出中止：%s" % exc)
